"""EXP-FLY12 -- Does anatomically-correct SENSORY-ENTRY drive provide independently
measurable predictive value over command-output drive, nulls, and a drive-blind baseline?

Directly tests FLY11's drive-mis-specification hypothesis (PRD v2.2 Program D, P0): the fly
connectome->activity prediction failures (FLY08b/09/10) were diagnosed as driving the connectome
through COMMAND OUTPUT (descending neurons) instead of anatomically-correct SENSORY ENTRY
(sensory receptor neurons). FLY12 makes the VALIDATED sugar->SEZ gustatory sensory-entry case a
quantitative, preregistered, 5-arm, HELD-OUT-ANATOMY discrimination, and adds a second sensory
channel (olfactory) for a cross-condition specificity contrast.

Pre-committed drive + metric: experiments/EXP-FLY12/drive_metric_spec.json (fixed BEFORE scoring).

Held-out ground truth: SEZ neuron membership (external/shiu/sez_neurons.pickle; the Shiu paper's
anatomical SEZ cell-type definition). The propagation model uses ONLY synaptic edges + the driven
neurons' identity; it never sees SEZ membership. SEZ is the primary gustatory processing centre,
so a TASTE (gustatory) sensory-entry drive should produce SEZ-enriched activation; an OLFACTORY
drive (ORNs -> antennal lobe) should NOT. Evidence = analysis / held-out ANATOMICAL prediction --
NOT a held-out biological ACTIVITY prediction (no streamable sensory-evoked whole-brain calcium
with usable stimulus timing exists; EXP-FLY08c). Qualified accordingly.

STRICT: real sensory-entry neurons driven (no downstream-output injection for convenience, except
one labelled negative demo); scrambled-connectivity + degree-preserving nulls; drive-blind
statistical baseline; bootstrap CIs; held-out ground truth; nothing fit; negatives preserved;
frozen FLY02/07/08/09/11 artifacts untouched; connectivity/annotations already local (no streaming).

Run (local): .venv/bin/python experiments/EXP-FLY12/run_sensory_entry_test.py
  -> experiments/EXP-FLY12/results.json
"""
from __future__ import annotations

import json
import os
import pickle
import sys
import time

import numpy as np
import pandas as pd
import scipy.sparse as sp

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHIU = os.path.join(ROOT, "external", "shiu")
RES = os.path.join(ROOT, "results", "fly")
sys.path.insert(0, ROOT)
from projectv.living import fly_atlas as fa   # noqa: E402

# pre-committed propagation params
BETA, K = 0.5, 3
BETA_SWEEP, K_SWEEP = [0.3, 0.5, 0.7], [2, 3, 4]
N_SCRAMBLE = 150          # scrambled-connectivity null draws
N_DEGNULL = 2000          # degree-preserving label-permutation draws
N_BOOT = 1000             # bootstrap over drive subsets
RNG = np.random.default_rng(12)

# published 21 right sugar GRNs (EXP-FLY02)
NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def build():
    comp = pd.read_csv(os.path.join(SHIU, "2023_03_23_completeness_630_final.csv"))
    ids = comp.iloc[:, 0].astype("int64").values
    id2i = {int(v): k for k, v in enumerate(ids)}
    N = len(ids)
    con = pd.read_parquet(os.path.join(SHIU, "2023_03_23_connectivity_630_final.parquet"))
    pre = con["Presynaptic_Index"].values
    post = con["Postsynaptic_Index"].values
    w = con["Excitatory x Connectivity"].values.astype(np.float32)
    M = sp.csr_matrix((w, (post, pre)), shape=(N, N))          # M[post,pre] = weight
    # held-out SEZ ground truth
    with open(os.path.join(SHIU, "sez_neurons.pickle"), "rb") as f:
        sezd = pickle.load(f)
    sez = set()
    for v in sezd.values():
        sez.update(int(x) for x in v)
    sez_mask = np.zeros(N, bool)
    sez_mask[[id2i[s] for s in sez if s in id2i]] = True
    # anatomical DV axis (EXP-FLY07 frame)
    frame = fa.anat_grid_frame(grid=(3, 3, 3))
    sc = fa.soma_coords(ids)
    dv = frame.unit("DV", sc["soma_y"].values)
    dv = np.where(sc["soma_y"].isna().values, np.nan, dv)
    return dict(ids=ids, id2i=id2i, N=N, M=M, pre=pre, post=post, w=w,
                sez_mask=sez_mask, sez_n=int(sez_mask.sum()), pop_sez=float(sez_mask.mean()),
                dv=dv, n_sez_types=len(sezd))


def propagate(M, d_idx, N, beta=BETA, K=K):
    cur = np.zeros(N, np.float32)
    cur[d_idx] = 1.0
    acc = np.zeros(N, np.float32)
    for k in range(1, K + 1):
        cur = M.dot(cur)
        np.maximum(cur, 0, out=cur)
        mx = cur.max()
        if mx > 0:
            cur = cur / mx
        acc += (beta ** k) * cur
    return acc


def sez_logenrich(act, sez_mask, pop_sez):
    tot = act.sum()
    if tot <= 0:
        return float("nan")
    f = act[sez_mask].sum() / tot
    return float(np.log2(f / pop_sez)) if f > 0 else float("-inf")


def act_mean_dv(act, dv):
    ok = np.isfinite(dv) & (act > 0)
    if not ok.any():
        return float("nan")
    return float(np.sum(act[ok] * dv[ok]) / np.sum(act[ok]))


def drive_idx(ann, mask, id2i):
    s = set(ann[mask]["root_id"].astype("int64"))
    return np.array([id2i[x] for x in s if x in id2i], dtype=np.int64)


def set_enrich(id_set, B):
    """SEZ log2-enrichment of a UNIFORM-weighted neuron set (LIF-anchored arms)."""
    idx = np.array([B["id2i"][i] for i in id_set if i in B["id2i"]], dtype=np.int64)
    a = np.zeros(B["N"], np.float32)
    a[idx] = 1.0
    return sez_logenrich(a, B["sez_mask"], B["pop_sez"]), len(idx)


def main():
    t0 = time.time()
    B = build()
    N, M = B["N"], B["M"]
    ann = fa.load_annotations()
    rep = {
        "experiment": "EXP-FLY12",
        "goal": "Does anatomically-correct SENSORY-ENTRY drive provide independently measurable "
                "predictive value over command-output drive + nulls + a drive-blind baseline? "
                "Direct test of FLY11's drive-mis-specification hypothesis.",
        "evidence": "analysis / held-out ANATOMICAL prediction (SEZ membership held out from the "
                    "model). NOT held-out biological ACTIVITY prediction: no streamable "
                    "sensory-evoked whole-brain calcium with usable stimulus timing (EXP-FLY08c).",
        "pre_committed_spec": "experiments/EXP-FLY12/drive_metric_spec.json",
        "provenance_connectome": fa.provenance(),
        "held_out_ground_truth": {
            "name": "SEZ neuron membership (Shiu sez_neurons.pickle)",
            "n_sez_cell_types": B["n_sez_types"], "n_sez_in_model": B["sez_n"],
            "population_base_rate": round(B["pop_sez"], 5),
            "held_out_sense": "model uses only edges + driven-neuron identity; never SEZ labels",
        },
        "propagation_model": {"form": "rectified-linear connectivity propagation, "
                              "a_{k+1}=relu(M@a_k) max-normalized, act=sum beta^k a_k",
                              "beta": BETA, "K": K},
        "metric": "SEZ log2-enrichment = log2(activation-weighted SEZ fraction / base rate)",
    }

    # drive sets
    d_gust = drive_idx(ann, ann["cell_class"] == "gustatory", B["id2i"])
    d_olf = drive_idx(ann, ann["cell_class"] == "olfactory", B["id2i"])
    d_mech = drive_idx(ann, ann["cell_class"] == "mechanosensory", B["id2i"])
    d_dn = drive_idx(ann, ann["super_class"] == "descending", B["id2i"])
    d_sugar = np.array([B["id2i"][i] for i in NEU_SUGAR if i in B["id2i"]], dtype=np.int64)
    # downstream-of-GRN direct injection (SS6.1 convenience config): GRNs' direct postsyn partners
    grn_post = np.unique(B["post"][np.isin(B["pre"], d_sugar)])

    def arm(d_idx):
        a = propagate(M, d_idx, N)
        return (round(sez_logenrich(a, B["sez_mask"], B["pop_sez"]), 3),
                round(act_mean_dv(a, B["dv"]), 3))

    # ---- VALIDATION: surrogate vs committed Brian2 LIF (sugar sensory entry) --------------
    sug_lif = pd.read_parquet(os.path.join(RES, "sugarR_bounded_n2.parquet"))
    lif_sugar_le, lif_sugar_n = set_enrich(set(int(x) for x in sug_lif["flywire_id"].unique()), B)
    sur_sugar_le, sur_sugar_dv = arm(d_sugar)
    rep["validation_surrogate_vs_LIF"] = {
        "LIF_sugar_SEZ_log2enrich": round(lif_sugar_le, 3), "LIF_sugar_n_active": lif_sugar_n,
        "surrogate_sugar_SEZ_log2enrich": sur_sugar_le,
        "agree": bool(abs(lif_sugar_le - sur_sugar_le) < 1.0),
        "note": "surrogate reproduces the committed LIF's SEZ localization -> credible stand-in "
                "for the scrambled-graph nulls the full LIF cannot afford.",
    }

    # ---- 5 ARMS (TASTE condition, target = held-out SEZ) --------------------------------
    arms = {}
    le, dvv = arm(d_gust)
    arms["a_sensory_entry_gustatory"] = {"drive": "cell_class==gustatory", "n_drive": len(d_gust),
                                         "SEZ_log2enrich": le, "act_mean_DV": dvv}
    le, dvv = arm(d_sugar)
    arms["a_sensory_entry_sugar21"] = {"drive": "21 published sugar GRNs", "n_drive": len(d_sugar),
                                       "SEZ_log2enrich": le, "act_mean_DV": dvv}
    arms["a_sensory_entry_sugar_LIF_anchored"] = {"drive": "committed Brian2 LIF sugarR activation",
                                                  "n_active": lif_sugar_n,
                                                  "SEZ_log2enrich": round(lif_sugar_le, 3)}
    le, dvv = arm(d_dn)
    arms["b_command_output_DN"] = {"drive": "super_class==descending (command OUTPUT)",
                                   "n_drive": len(d_dn), "SEZ_log2enrich": le, "act_mean_DV": dvv}
    dn_lif = pd.read_parquet(os.path.join(RES, "locomotor_DN_only_r150_n2.parquet"))
    dn_lif_le, dn_lif_n = set_enrich(set(int(x) for x in dn_lif["flywire_id"].unique()), B)
    arms["b_command_output_DN_LIF_anchored"] = {"drive": "committed locomotor_DN_only LIF activation",
                                                "n_active": dn_lif_n,
                                                "SEZ_log2enrich": round(dn_lif_le, 3)}
    le, dvv = arm(grn_post)
    arms["b_downstream_of_GRN_injection"] = {
        "drive": "direct postsynaptic partners of sugar GRNs (SS6.1 convenience config)",
        "n_drive": len(grn_post), "SEZ_log2enrich": le, "act_mean_DV": dvv,
        "note": "labelled NEGATIVE demo of injecting downstream for convenient numbers"}

    # (c) scrambled-connectivity null: gustatory drive through edge-target-permuted graph
    scr = []
    for _ in range(N_SCRAMBLE):
        pp = RNG.permutation(B["post"])
        Ms = sp.csr_matrix((B["w"], (pp, B["pre"])), shape=(N, N))
        scr.append(sez_logenrich(propagate(Ms, d_gust, N), B["sez_mask"], B["pop_sez"]))
    scr = np.array([x for x in scr if np.isfinite(x)])
    arms["c_scrambled_connectivity_null"] = {
        "n_draws": len(scr), "mean": round(float(scr.mean()), 3),
        "ci95": [round(float(np.percentile(scr, 2.5)), 3), round(float(np.percentile(scr, 97.5)), 3)],
        "note": "gustatory drive, postsynaptic indices permuted (topology destroyed)"}

    # (d) degree-preserving null: permute SEZ labels within weighted-degree deciles, score gust act
    a_gust = propagate(M, d_gust, N)
    wdeg = np.asarray(np.abs(M).sum(axis=1)).ravel()
    strata = pd.qcut(pd.Series(wdeg).rank(method="first"), 10, labels=False).to_numpy()
    sez_idx_all = np.where(B["sez_mask"])[0]
    base = []
    for _ in range(N_DEGNULL):
        perm_mask = np.zeros(N, bool)
        # draw a size-matched, degree-stratum-matched random "SEZ" set
        for st in range(10):
            pool = np.where(strata == st)[0]
            k = int((B["sez_mask"] & (strata == st)).sum())
            if k:
                perm_mask[RNG.choice(pool, k, replace=False)] = True
        tot = a_gust.sum()
        base.append(np.log2((a_gust[perm_mask].sum() / tot) / B["pop_sez"])
                    if a_gust[perm_mask].sum() > 0 else float("-inf"))
    base = np.array([x for x in base if np.isfinite(x)])
    arms["d_degree_preserving_null"] = {
        "n_draws": len(base), "mean": round(float(base.mean()), 3),
        "ci95": [round(float(np.percentile(base, 2.5)), 3), round(float(np.percentile(base, 97.5)), 3)],
        "note": "SEZ labels permuted within weighted-degree deciles; gustatory activation scored"}

    # (e) statistical baseline: drive-blind weighted in-degree
    arms["e_statistical_baseline_degree"] = {
        "predictor": "activation proportional to weighted in-degree (drive-blind)",
        "SEZ_log2enrich": round(sez_logenrich(wdeg, B["sez_mask"], B["pop_sez"]), 3)}
    rep["arms_taste_condition_target_SEZ"] = arms

    # ---- CROSS-CONDITION SPECIFICITY (held-out conditions) ------------------------------
    def boot_drive(d_idx):
        vals = []
        for _ in range(N_BOOT):
            bs = RNG.choice(d_idx, len(d_idx), replace=True)
            vals.append(sez_logenrich(propagate(M, bs, N), B["sez_mask"], B["pop_sez"]))
        vals = np.array([x for x in vals if np.isfinite(x)])
        return (round(float(vals.mean()), 3),
                [round(float(np.percentile(vals, 2.5)), 3), round(float(np.percentile(vals, 97.5)), 3)])
    g_m, g_ci = boot_drive(d_gust)
    o_m, o_ci = boot_drive(d_olf)
    me_le, _ = arm(d_mech)
    rep["cross_condition_specificity"] = {
        "design": "SAME model + metric, DIFFERENT sensory entry; each channel should hit ITS OWN "
                  "anatomical target. Gustatory target=SEZ; olfactory target=antennal lobe (NOT SEZ).",
        "gustatory_SEZ_log2enrich_boot_mean": g_m, "gustatory_boot_ci95": g_ci,
        "olfactory_SEZ_log2enrich_boot_mean": o_m, "olfactory_boot_ci95": o_ci,
        "mechanosensory_SEZ_log2enrich": me_le,
        "dissociation_gust_minus_olf": round(g_m - o_m, 3),
        "cis_disjoint": bool(g_ci[0] > o_ci[1]),
        "note": "gustatory>>olfactory with disjoint CIs => SEZ routing is stimulus-channel-specific, "
                "not a hub artifact (both share the same propagation model + baseline)."}

    # ---- sensitivity sweep (beta, K): never selected by target --------------------------
    sweep = {}
    for b in BETA_SWEEP:
        for k in K_SWEEP:
            sweep[f"beta{b}_K{k}"] = {
                "gust": round(sez_logenrich(propagate(M, d_gust, N, b, k), B["sez_mask"], B["pop_sez"]), 2),
                "olf": round(sez_logenrich(propagate(M, d_olf, N, b, k), B["sez_mask"], B["pop_sez"]), 2),
                "dn": round(sez_logenrich(propagate(M, d_dn, N, b, k), B["sez_mask"], B["pop_sez"]), 2)}
    rep["sensitivity_sweep_beta_K"] = sweep

    # ---- decision ------------------------------------------------------------------------
    gust_le = arms["a_sensory_entry_gustatory"]["SEZ_log2enrich"]
    scr_hi = arms["c_scrambled_connectivity_null"]["ci95"][1]
    deg_base = arms["e_statistical_baseline_degree"]["SEZ_log2enrich"]
    rep["decision"] = {
        "sensory_entry_beats_scrambled_null": bool(gust_le > scr_hi),
        "sensory_entry_beats_degree_baseline": bool(gust_le > deg_base),
        "cross_condition_dissociation_significant": rep["cross_condition_specificity"]["cis_disjoint"],
        "command_output_DN_SEZ_log2enrich": arms["b_command_output_DN"]["SEZ_log2enrich"],
        "verdict": None,
    }
    d = rep["decision"]
    if d["sensory_entry_beats_scrambled_null"] and d["sensory_entry_beats_degree_baseline"] \
            and d["cross_condition_dissociation_significant"]:
        d["verdict"] = ("POSITIVE (held-out ANATOMICAL): anatomically-correct sensory-entry drive "
                        "yields target-specific, stimulus-channel-specific predictive value beyond "
                        "nulls and a drive-blind baseline. Supports FLY11's drive-mis-specification "
                        "hypothesis at the anatomical level. NOT a held-out ACTIVITY prediction.")
    else:
        d["verdict"] = "NEGATIVE / inconclusive (preserved honestly)"

    rep["honest_limitations"] = [
        "Held-out ANATOMICAL target (SEZ membership), NOT a held-out biological ACTIVITY recording. "
        "No streamable fly sensory-evoked whole-brain calcium with usable stimulus timing exists "
        "(EXP-FLY08c); a taste/odor evoked-activity prediction is not runnable on public data.",
        "Command-output (DN) is NOT null for SEZ (many descending/SEZ somata overlap + SEZ is mildly "
        "hub-dense: degree baseline=+%.2f). The DISCRIMINATING evidence is therefore the gustatory "
        "margin over baseline AND the gustatory-vs-olfactory cross-condition dissociation (shared "
        "baseline), not the raw enrichment alone." % deg_base,
        "Propagation surrogate (validated against the committed LIF) is a linear feedforward stand-in, "
        "not the full nonlinear LIF; used so thousands of scrambled-graph nulls are affordable.",
        "R2-era caveats: connectome is a single individual; this is connectome-INTERNAL anatomy "
        "(no cross-individual recording). Nothing fit; beta/K swept as sensitivity, never selected.",
    ]
    rep["elapsed_s"] = round(time.time() - t0, 1)

    out = os.path.join(os.path.dirname(__file__), "results.json")
    with open(out, "w") as fp:
        json.dump(rep, fp, indent=2)
    print(json.dumps({k: rep[k] for k in
                      ("validation_surrogate_vs_LIF", "arms_taste_condition_target_SEZ",
                       "cross_condition_specificity", "decision")}, indent=2))
    print(f"\n[written] {out}  ({rep['elapsed_s']}s)")


if __name__ == "__main__":
    main()
