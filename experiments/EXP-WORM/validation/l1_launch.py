"""EXP-WORM-L1 — the GATED REAL launcher (ON-6 wiring of the sealed ON-5 manifest).

This completes the "one tiny wiring step" left by ON-5 (L1_RUN_READINESS.md §2 step 2): it wires
the two real plan-builders (target-marginal baseline + reach+receptor-sign model) and the three
matched nulls to the COMMITTED loaders, builds the real DANDI:001075 observations, seals the real
L1 manifest, and runs the leakage-guarded harness ONCE. It reuses — never reimplements — the
frozen split, the Cook graph, the receptor-sign table, the hop strata, and the degree-preserving
wiring shuffle.

Gate: the frozen receptor-sign eval is COMPLETE (RECEPTOR_SIGN_VERDICT.md = NO-GO), so L1 is
unlocked. CPU-only, numpy/torch-free math (torch only pulled transitively by MeasuredConstraint's
module; the drive here is pure-numpy signed reachability). Does NOT touch gpu/outputs/addprop/
(frozen receptor-sign fits, read-only) or the .22/.21 GPUs.

PRE-REGISTERED model drive (frozen BEFORE any held scoring, NOT tuned):
  * signed weight matrix M[i->j] = sign_ij * chem_norm[i,j]  (+ gap_norm, sign-neutral),
    chem_norm = chem / max_incoming_count, gap_norm = gap / max_gap_degree  (SignedForward conv.)
  * signed-reachability drive  Drive = sum_{k=1..KMAX} ALPHA^k M^k  ; score(A->r) = |Drive[A,r]|
  * ALPHA = 0.5, KMAX = 6 : fixed round constants, 0 fitted DOF, data-independent (like the
    frozen SIGN_THR_MEAS = 0.10). They are pre-registered here and are NOT varied or selected on
    any held outcome. Sign enters first-hop scores only through multi-hop interference, so the
    decisive sign-shuffle null is a genuine test (a pure |direct-weight| model would tie it).

The single PRIMARY decision rule is inherited verbatim from the sealed manifest
(exp_worm_l1.build_l1_manifest): per-source FIRST-HOP AP, model vs TARGET-MARGINAL baseline,
held-source paired CI excludes 0, AND model beats the MATCHED sign-shuffle null (p<=0.05).
A NULL (first-hop-small / deep-null) is the pre-registered, valid outcome.
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_WORM = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)                                   # harness.py, exp_worm_l1.py, _bootstrap
sys.path.insert(0, os.path.join(EXP_WORM, "gpu"))         # measured_constraint, worm_infer
sys.path.insert(0, os.path.normpath(os.path.join(EXP_WORM, "..", "EXP-CELEGANS01")))  # cc
sys.path.insert(0, os.path.normpath(os.path.join(EXP_WORM, "..", "EXP-SNSR")))        # hop_distances

import _bootstrap  # noqa: F401
from exp_worm_l1 import (SIGN_THR_MEAS, MIN_CANDIDATES, MIN_POSITIVES, average_precision,
                         build_l1_manifest, frozen_input_checksums)
from harness import ArmPlan, FixedObservations, NullPlan, ValidationHarness
from measured_constraint import MeasuredConstraint
import celegans_connectome as cc
from snsr02_hopstrat import hop_distances

# ---- frozen committed split constants (exp_celegans01.py:26-31), reproduced read-only --------- #
SEED = 0
HOLDOUT_FRAC = 0.20
MIN_RESP_PER_STIM = 5
MIN_ANIMALS_HOLDOUT = 2

# ---- PRE-REGISTERED drive hyper-constants (frozen; NOT fit, NOT selected on held) -------------- #
ALPHA = 0.5
KMAX = 6

COOK_HERM = os.path.join(EXP_WORM, "gpu", "outputs", "cook_herm.npz")
RST = os.path.join(EXP_WORM, "gpu", "receptor_sign_table.npz")
TRIALS = os.path.normpath(os.path.join(EXP_WORM, "..", "EXP-CELEGANS01", "cache", "trials.npz"))
OUTDIR = os.path.join(HERE, "outputs", "l1_run")


# ------------------------------------------------------------------ committed data (read-only) --- #
def load_pooled():
    """Reproduce exp_celegans01.load_pooled() from the committed cache (numpy-only; no network
    deps). dict[(stim,resp)] -> {dff(mean over trials/animals), n_trials, n_animals}."""
    z = np.load(TRIALS, allow_pickle=True)
    stim, resp, dff, animals = z["stim"], z["resp"], z["dff"], z["animals"]
    agg = {}
    for i in range(len(stim)):
        k = (str(stim[i]), str(resp[i]))
        a = agg.setdefault(k, {"dff": [], "an": set()})
        a["dff"].append(dff[i]); a["an"].add(str(animals[i]))
    return {k: {"dff": float(np.nanmean(v["dff"])), "n_trials": len(v["dff"]),
                "n_animals": len(v["an"])} for k, v in agg.items()}


def committed_split(pooled, cook_set):
    """Reproduce EXACTLY exp_celegans01.run()'s committed SEED=0 / HOLDOUT_FRAC=0.20 held-identity
    split (verified to yield 145 train / 29 held). Uses only the recorded pairs + Cook membership;
    reads NO held response into the split decision."""
    stim_ids = sorted({s for (s, r) in pooled})

    def cook_resps(s):
        return [(r, pooled[(s, r)]) for (ss, r) in pooled if ss == s and r in cook_set]

    n_an_max = {}
    for s in stim_ids:
        n_an_max[s] = max((pooled[(s, r)]["n_animals"] for (ss, r) in pooled if ss == s), default=0)
    eligible = [s for s in stim_ids if s in cook_set and len(cook_resps(s)) >= MIN_RESP_PER_STIM]
    eligible_2an = [s for s in eligible if n_an_max[s] >= MIN_ANIMALS_HOLDOUT]
    rng = np.random.default_rng(SEED)
    pool = sorted(eligible_2an) if len(eligible_2an) >= 10 else sorted(eligible)
    rng.shuffle(pool)
    n_hold = max(1, int(round(HOLDOUT_FRAC * len(pool))))
    held = sorted(pool[:n_hold])
    train = sorted(set(eligible) - set(held))
    return train, held, eligible


# ------------------------------------------------------------- signed-reachability drive --------- #
def signed_weight_matrix(names, chem, gap, edge_sign, pre, post):
    """M[i,j] = receptor-signed, incoming-normalized chem weight i->j  (+ sign-neutral gap).
    Normalization matches SignedForward (chem by max incoming count; gap by max gap degree)."""
    chem = np.asarray(chem, float); gap = np.asarray(gap, float)
    chem_scale = max(float(chem.sum(0).max()), 1.0)
    gap_scale = max(float(gap.sum(1).max()), 1.0)
    chem_n = chem / chem_scale
    signed_chem = np.zeros_like(chem_n)
    signed_chem[pre, post] = chem_n[pre, post] * edge_sign.astype(float)
    return signed_chem + gap / gap_scale


def drive_matrix(M, alpha=ALPHA, kmax=KMAX):
    """Signed reachability Drive = sum_{k=1..kmax} alpha^k M^k. Drive[A,r] = net signed drive to r
    from stimulating A; the participation score is |Drive[A,r]| (threshold-free rank)."""
    Mk = M.copy()
    Drive = alpha * Mk
    for k in range(2, kmax + 1):
        Mk = Mk @ M
        Drive = Drive + (alpha ** k) * Mk
    return Drive


# ------------------------------------------------------------------- per-source AP scoring -------- #
def _label(dff):
    return 1 if abs(float(dff)) > SIGN_THR_MEAS else 0


def _per_source_first_hop_ap(held_obs, score_lookup):
    """Per-source FIRST-HOP AP. label = |measured dff| > 0.10; candidates = recorded Cook-named
    r != A with hop==1 (the honest denominator incl. true non-responders); rank by
    score_lookup(A, r, payload); drop per-source < MIN_CANDIDATES or < MIN_POSITIVES (review m4)."""
    out = {}
    for A, table in held_obs.items():
        cand = [(r, p) for r, p in table.items() if int(p["hop"]) == 1]
        if len(cand) < MIN_CANDIDATES:
            continue
        y = np.array([_label(p["dff"]) for _, p in cand], float)
        if y.sum() < MIN_POSITIVES:
            continue
        s = np.array([score_lookup(A, r, p) for r, p in cand], float)
        ap = average_precision(y, s)
        if np.isfinite(ap):
            out[A] = ap
    return out


# ============================================================================================== #
def main():
    t0 = time.time()
    os.makedirs(OUTDIR, exist_ok=True)

    # ---- committed assets (frozen inputs) ----
    d = np.load(COOK_HERM, allow_pickle=True)
    names = [str(x) for x in d["names"]]
    chem, gap = d["chem"].astype(float), d["gap"].astype(float)
    idx = {n: i for i, n in enumerate(names)}
    cook_set = set(names)
    mc = MeasuredConstraint(RST)
    assert mc.names == names, "receptor-sign table / cook_herm neuron ordering mismatch"
    pre, post = mc.pre, mc.post

    pooled = load_pooled()
    train_ids, held_ids, eligible = committed_split(pooled, cook_set)
    dist = hop_distances(names, chem, gap)
    indeg = ((chem > 0).sum(0) + (gap > 0).sum(0)).astype(float)   # hubness proxy for proximity null

    # ---- build fixed, checksummed observations: per-source honest candidate table ----
    # candidate = recorded Cook-named r != A; payload = measured dff + anatomy-only hop + in-degree.
    def source_table(A):
        tbl = {}
        for (ss, r) in pooled:
            if ss != A or r == A or r not in cook_set:
                continue
            h = dist[idx[A], idx[r]]
            tbl[r] = {"dff": float(pooled[(A, r)]["dff"]),
                      "hop": int(h) if np.isfinite(h) else 99,
                      "indeg": float(indeg[idx[r]])}
        return tbl

    all_ids = sorted(set(train_ids) | set(held_ids))
    values = {A: source_table(A) for A in all_ids}
    obs = FixedObservations(values, name="DANDI001075-stim-participation")

    # ---- PRE-REGISTERED real model drive (observation-free: graph + receptor sign only) ----
    M_real = signed_weight_matrix(names, chem, gap, mc.edge_signs("receptor"), pre, post)
    Drive_real = drive_matrix(M_real)

    def model_score(A, r, p):
        return abs(float(Drive_real[idx[A], idx[r]]))

    # ---- ARM: target-marginal baseline (L1 analogue of stimulus_only; TRAIN rows only) ----
    def tm_make_targets(observations, train_ids_):
        tv = observations.train_view(train_ids_)            # held rows physically absent -> leak-safe
        acc = {}
        for A, table in tv.items():
            for r, p in table.items():
                if int(p["hop"]) == 1:
                    acc.setdefault(r, []).append(float(_label(p["dff"])))
        return {r: float(np.mean(v)) for r, v in acc.items()}

    def tm_held_metric(params, held_obs):
        return _per_source_first_hop_ap(held_obs, lambda A, r, p: params.get(r, 0.0))

    # ---- ARM: reach + receptor-sign model (rung ii; observation-free; 0 fitted DOF) ----
    def model_make_targets(observations, train_ids_):
        return {"drive": "signed_reachability(receptor); frozen graph+sign; alpha=0.5 k=6"}

    def model_held_metric(params, held_obs):
        return _per_source_first_hop_ap(held_obs, model_score)

    arms = {
        "target_marginal": ArmPlan(name="target_marginal", make_targets=tm_make_targets,
                                   fit=lambda t: t, held_metric=tm_held_metric, free_params=()),
        "reach_receptor_sign": ArmPlan(name="reach_receptor_sign", make_targets=model_make_targets,
                                       fit=lambda t: t, held_metric=model_held_metric, free_params=()),
    }

    # ---- NULLS (each perturbs the MECHANISM only) ----
    def sign_shuffle_null(seed, held_obs):              # DECISIVE: flip_matched receptor-sign shuffle
        es = mc.edge_signs("flip_matched", seed=seed)
        Drive = drive_matrix(signed_weight_matrix(names, chem, gap, es, pre, post))
        return _per_source_first_hop_ap(held_obs, lambda A, r, p: abs(float(Drive[idx[A], idx[r]])))

    def wiring_shuffle_null(seed, held_obs):            # degree-preserving config-model wiring shuffle
        rng = np.random.default_rng(seed + 100003)
        chem_s, gap_s = cc.degree_preserving_shuffle(chem, gap, rng)
        pre_s, post_s = np.nonzero(chem_s > 0)
        edge_sign_s = mc.signB[pre_s]                  # presyn-default sign on shuffled edges (B scheme)
        Drive = drive_matrix(signed_weight_matrix(names, chem_s, gap_s, edge_sign_s, pre_s, post_s))
        return _per_source_first_hop_ap(held_obs, lambda A, r, p: abs(float(Drive[idx[A], idx[r]])))

    def proximity_null(seed, held_obs):                # in-degree(hubness)-matched model-score permutation
        # NOTE: no soma coordinates are in the committed frozen inputs, so a physical-distance null
        # is not constructible; this permutes the MODEL drive among candidates matched on in-degree
        # (a hubness / global-responsiveness proxy for the spatial confound). Reported as a proxy.
        rng = np.random.default_rng(seed + 200003)

        def scored(held):
            out = {}
            for A, table in held.items():
                cand = [(r, p) for r, p in table.items() if int(p["hop"]) == 1]
                if len(cand) < MIN_CANDIDATES:
                    continue
                y = np.array([_label(p["dff"]) for _, p in cand], float)
                if y.sum() < MIN_POSITIVES:
                    continue
                base = np.array([abs(float(Drive_real[idx[A], idx[r]])) for r, _ in cand], float)
                deg = np.array([p["indeg"] for _, p in cand], float)
                order = np.argsort(deg, kind="stable")
                # permute scores within 3 in-degree bins (quantile), preserving the hubness pattern
                perm_scores = base.copy()
                bins = np.array_split(order, 3)
                for b in bins:
                    if len(b) > 1:
                        perm_scores[b] = base[b][rng.permutation(len(b))]
                ap = average_precision(y, perm_scores)
                if np.isfinite(ap):
                    out[A] = ap
            return out
        return scored(held_obs)

    K = 200
    nulls = [
        NullPlan(name="sign_shuffle", k=K, null_held_metric=sign_shuffle_null),
        NullPlan(name="wiring_shuffle", k=K, null_held_metric=wiring_shuffle_null),
        NullPlan(name="proximity", k=K, null_held_metric=proximity_null),
    ]

    # ---- seal the REAL manifest + run ONCE (held scored exactly once; GO -> review hook) ----
    manifest = build_l1_manifest(
        observations_checksum=obs.checksum, train_ids=train_ids, held_ids=held_ids,
        synthetic=False, observations_name=obs.name,
        frozen_checks=frozen_input_checksums(), experiment_id="EXP-WORM-L1")
    rec = ValidationHarness(manifest, obs).run(arms, nulls)

    # ---- descriptive readouts (SECONDARY; do not enter the GO rule): prevalence + deep/agg AP ----
    def strata_ap(which, score_lookup):
        held = obs.subset(held_ids)
        out = {}
        for A, table in held.items():
            if which == "first":
                cand = [(r, p) for r, p in table.items() if int(p["hop"]) == 1]
            elif which == "deep":
                cand = [(r, p) for r, p in table.items() if int(p["hop"]) >= 2 and int(p["hop"]) < 99]
            else:
                cand = [(r, p) for r, p in table.items() if int(p["hop"]) < 99]
            if len(cand) < MIN_CANDIDATES:
                continue
            y = np.array([_label(p["dff"]) for _, p in cand], float)
            if y.sum() < MIN_POSITIVES:
                continue
            s = np.array([score_lookup(A, r, p) for r, p in cand], float)
            ap = average_precision(y, s)
            if np.isfinite(ap):
                out[A] = ap
        return out

    tm_params = tm_make_targets(obs, train_ids)
    tm_lookup = lambda A, r, p: tm_params.get(r, 0.0)
    held_sub = obs.subset(held_ids)
    prevalence = {}
    for strat in ("first", "deep", "all"):
        ys = []
        for A, table in held_sub.items():
            for r, p in table.items():
                h = int(p["hop"])
                if (strat == "first" and h == 1) or (strat == "deep" and 2 <= h < 99) or \
                   (strat == "all" and h < 99):
                    ys.append(_label(p["dff"]))
        prevalence[strat] = float(np.mean(ys)) if ys else float("nan")
    secondary = {}
    for strat in ("first", "deep", "all"):
        m = strata_ap(strat, model_score); b = strata_ap(strat, tm_lookup)
        common = [k for k in m if k in b]
        secondary[strat] = dict(
            n_sources=len(common),
            model_AP=float(np.mean([m[k] for k in common])) if common else float("nan"),
            baseline_AP=float(np.mean([b[k] for k in common])) if common else float("nan"),
            delta=float(np.mean([m[k] - b[k] for k in common])) if common else float("nan"),
            prevalence=prevalence[strat])

    # ---- persist (gitignored outputs; no data commit) ----
    null_summ = {nr.name: dict(kind=nr.description, null_mean=nr.null_mean, null_std=nr.null_std,
                               nulls_ge_model=nr.nulls_ge_model, n=nr.n_shuffles,
                               p=((nr.nulls_ge_model / (nr.n_shuffles + 1))
                                  if nr.nulls_ge_model is not None and nr.n_shuffles else None),
                               beats=nr.model_beats_null) for nr in rec.nulls}
    result = dict(
        experiment="EXP-WORM-L1", decision=rec.decision, synthetic=rec.synthetic,
        manifest_checksum=rec.manifest_checksum, manifest_verified=rec.manifest_verified,
        observations_checksum=obs.checksum,
        leakage_guard=rec.leakage_guard, n_train=len(train_ids), n_held=len(held_ids),
        primary=dict(stratum="first_hop",
                     n_scored_sources=rec.benchmark.primary.model.n,
                     model_AP=rec.benchmark.primary.model.value,
                     baseline_AP=rec.benchmark.primary.baseline.value,
                     delta_mean=rec.benchmark.primary.delta_mean, ci=rec.ci,
                     ci_excludes_0=rec.ci_excludes_0, prevalence=prevalence["first"]),
        decisive_null="sign_shuffle", p_decisive_null=rec.p_decisive_null,
        nulls=null_summ, secondary_strata=secondary,
        prereg=dict(alpha=ALPHA, kmax=KMAX, drive="signed_reachability(receptor-sign)",
                    baseline="target_marginal(train first-hop participation rate)",
                    go_rule="first-hop: delta>0 AND CI excl 0 AND p(vs matched sign_shuffle)<=0.05"),
        requires_independent_review=getattr(rec, "requires_independent_review", False),
        provenance=rec.provenance, wall_s=round(time.time() - t0, 1))
    with open(os.path.join(OUTDIR, "l1_result.json"), "w") as f:
        json.dump(result, f, indent=2, default=float)

    # ---- console summary ----
    print("=" * 78)
    print("EXP-WORM-L1  REAL run (DANDI:001075, held-out identities)  — NOT synthetic")
    print("=" * 78)
    print(f"split: train={len(train_ids)} held={len(held_ids)} | leakage_guard="
          f"{rec.leakage_guard.get('train_objective_bit_identical_under_held_corruption')}")
    pr = result["primary"]
    print(f"PRIMARY first-hop: scored sources n={pr['n_scored_sources']} | prevalence(chance AP)="
          f"{pr['prevalence']:.4f}")
    print(f"  model AP      = {pr['model_AP']:.4f}")
    print(f"  baseline AP   = {pr['baseline_AP']:.4f}  (target-marginal)")
    print(f"  delta (M-B)   = {pr['delta_mean']:.4f}  CI={pr['ci']}  excl0={pr['ci_excludes_0']}")
    for n, s in null_summ.items():
        print(f"  null {n:15s} mean={s['null_mean']} p={s['p']} beats={s['beats']}")
    print(f"  p_decisive (vs MATCHED sign_shuffle) = {rec.p_decisive_null}")
    print(f"DECISION: {rec.decision}")
    print("secondary strata (NOT in GO rule):")
    for strat, s in secondary.items():
        print(f"  {strat:5s} n={s['n_sources']:2d} modelAP={s['model_AP']:.4f} "
              f"baseAP={s['baseline_AP']:.4f} delta={s['delta']:+.4f} prev={s['prevalence']:.4f}")
    print("=" * 78)
    print(f"result JSON: {os.path.join(OUTDIR, 'l1_result.json')}  (gitignored)")
    return rec


if __name__ == "__main__":
    main()
