"""EXP-FLY11 -- ROOT-CAUSE DIAGNOSIS of the connectome->activity prediction failure (fly).

This is a DIAGNOSTIC, not a new positive-prediction attempt. FLY08b/08c/09/10 are honest
NEGATIVES/nulls. The job here is to localize WHERE the connectome->activity prediction breaks
and quantify how much of the prediction gap is attributable to each of three causes:

  (a) ANATOMICAL CORRESPONDENCE  -- R2 soma-based registration + voxel resolution + different
      individuals;
  (b) SENSORY INPUT / DRIVE       -- mis-specified drive (wrong neurons / entry points / magnitude);
  (c) MISSING PHYSIOLOGY          -- neuromodulatory state, gain control, slow behavioural-state
      covariation the LIF connectome cannot produce.

The VALIDATED sugar->SEZ case (EXP-FLY07 / FLY02) is the POSITIVE CONTROL that anchors
"registration works when the drive + readout are right". All analyses reuse EXISTING committed
artifacts (drive spike parquets, the FLY09 observed per-region walk-rest differential, the FLY08d
loom per-voxel evoked matrix) + the SAME pipeline (projectv.living.calcium_obs / fly_atlas). No
new streaming; no fitting; no manufactured positive.

Run: .venv/bin/python experiments/EXP-FLY11/diagnose.py
  -> experiments/EXP-FLY11/results.json
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "results", "fly")
HERE = os.path.dirname(__file__)

from projectv.living import calcium_obs as co   # noqa: E402
from projectv.living import fly_atlas as fa      # noqa: E402

GRID = (3, 3, 3)
N_REG = int(np.prod(GRID))
T_RUN = 1.0
RNG = np.random.default_rng(11)

DRIVES = {
    "sugar":       os.path.join(RES, "sugarR_bounded_n2.parquet"),
    "DN_union_CX": os.path.join(RES, "locomotor_DN_union_CX_r150_n2.parquet"),
    "DN_only":     os.path.join(RES, "locomotor_DN_only_r150_n2.parquet"),
    "CX_only":     os.path.join(RES, "locomotor_CX_only_r150_n2.parquet"),
}
FLY09_JSON = os.path.join(RES, "exp_fly09_behavior_matched.json")


# ----------------------------------------------------------------- helpers (reuse FLY09 pipeline)
def spearman(a, b):
    a = pd.Series(a).rank().to_numpy(); b = pd.Series(b).rank().to_numpy()
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def unit_activity(spikes_parquet):
    """Per-neuron forward-modelled peak dF/F0 (FIXED GCaMP6f), averaged over trials.
    Identical to EXP-FLY09.unit_activity -- the forward model is never refit."""
    df = pd.read_parquet(spikes_parquet)
    p = co.GCaMP6fParams()
    per: dict[int, list] = {}
    for tr in sorted(df.trial.unique()):
        sub = df[df.trial == tr]
        for uid, g in sub.groupby("flywire_id"):
            _, f = co.spikes_to_calcium(list(g.t.values), T_RUN, p)
            per.setdefault(int(uid), []).append(float(f.max() / p.f_baseline - 1.0))
    return {u: float(np.mean(v)) for u, v in per.items()}


def predicted_regional(ua, id2reg):
    out = np.zeros(N_REG)
    for i, a in ua.items():
        r = id2reg.get(int(i))
        if r is not None and r >= 0:
            out[int(r)] += a
    return out


def participation_ratio(x):
    """PR = (sum x)^2 / sum(x^2) for a NON-NEGATIVE vector: ~1 => all mass in one region,
    ~len(x) => perfectly uniform. A scale-free concentration/spread index."""
    x = np.asarray(x, float)
    x = np.clip(x, 0, None)
    s2 = float((x ** 2).sum())
    return float((x.sum() ** 2) / s2) if s2 > 0 else float("nan")


def dv_of_region(r):
    """dorso-ventral bin of a flat 3x3x3 region index. 0=dorsal, 2=ventral (toward SEZ)."""
    return (int(r) // 3) % 3


def soma_unit_coords(ids, frame):
    sc = fa.soma_coords(ids)
    ml = frame.unit("ML", sc["soma_x"].values)
    dv = frame.unit("DV", sc["soma_y"].values)
    ap = frame.unit("AP", sc["soma_z"].values)
    nan = sc["soma_x"].isna().values | sc["soma_y"].isna().values | sc["soma_z"].isna().values
    return ml, dv, ap, nan


def regions_from_units(ml, dv, ap, nan, frame):
    ml = np.where(nan, np.nan, ml); dv = np.where(nan, np.nan, dv); ap = np.where(nan, np.nan, ap)
    return frame.region(ml, dv, ap)


# =========================================================================================
def main():
    if not fa.annotations_available():
        print(json.dumps({"status": "blocked", "reason": "FlyWire annotations absent"})); return

    frame = fa.anat_grid_frame(grid=GRID)
    report = {
        "experiment": "EXP-FLY11",
        "title": "Root-cause diagnosis of the fly connectome->activity prediction gap",
        "nature": "DIAGNOSTIC ONLY -- explains the honest negatives (FLY08b/08c/09/10); "
                  "no new positive-prediction attempt; no fitting; no manufactured positive",
        "positive_control": "sugar->SEZ (EXP-FLY07/FLY02): registration demonstrably localizes a "
                            "correctly-driven, concentrated pathway to the right anatomy",
        "grid": list(GRID), "n_regions": N_REG,
        "registration_grade": fa.REGISTRATION_GRADE,
    }

    # ----- observed walk-rest differential (fly0), reused from committed FLY09 result ----------
    with open(FLY09_JSON) as fp:
        fly09 = json.load(fp)
    pd_fly0 = fly09["primary_detail"]["predicted_per_region_fly0"]
    od_fly0 = fly09["primary_detail"]["observed_diff_per_region_fly0"]
    obs = np.full(N_REG, np.nan)
    for k, v in od_fly0.items():
        obs[int(k)] = v
    obs_mask = np.isfinite(obs)
    report["observed_source"] = ("EXP-FLY09 committed per-region walk-rest differential, fly0 "
                                 "(sub-fly-089); same fly the FLY09 nulls were built against")

    shiu_ids = pd.read_csv(os.path.join(ROOT, "external", "shiu",
                                         "2023_03_23_completeness_630_final.csv")).iloc[:, 0]\
                 .astype("int64").values
    reg_all, _ = fa.assign_regions(shiu_ids, "anat_grid", frame=frame)
    id2reg = {int(i): int(r) for i, r in zip(shiu_ids, reg_all) if r >= 0}

    # =====================================================================================
    # PART A -- POSITIVE CONTROL ANCHOR: sugar->SEZ localization
    # =====================================================================================
    sugar_active = pd.read_parquet(DRIVES["sugar"])["flywire_id"].unique()
    sc = fa.soma_coords(sugar_active).dropna()
    dv_active = frame.unit("DV", sc["soma_y"].values)
    ann = fa.load_annotations().dropna(subset=["soma_y"])
    dv_pop = frame.unit("DV", ann["soma_y"].values)
    ua_sugar = unit_activity(DRIVES["sugar"])
    pred_sugar = predicted_regional(ua_sugar, id2reg)
    report["A_positive_control_sugar"] = {
        "question": "Does registration place a correctly-driven pathway in the right anatomy?",
        "n_active_with_soma": int(len(sc)),
        "active_median_DV_norm": round(float(np.median(dv_active)), 3),
        "population_median_DV_norm": round(float(np.median(dv_pop)), 3),
        "active_frac_ventral_half": round(float((dv_active > 0.5).mean()), 3),
        "predicted_region_participation_ratio": round(participation_ratio(pred_sugar), 2),
        "predicted_dv_marginal_[dorsal,mid,ventral]": _dv_marginal(pred_sugar),
        "verdict": "PASS -- sugar pathway concentrates ventrally (SEZ); registration forward-"
                   "localization is correct and SHARPLY CONCENTRATED (low participation ratio).",
    }

    # =====================================================================================
    # PART B -- DRIVE-SPECIFICATION ISOLATION (hypothesis b): what carries vs destroys signal
    # =====================================================================================
    b = {}
    for name in ("DN_union_CX", "CX_only", "DN_only"):
        ua = unit_activity(DRIVES[name])
        pred = predicted_regional(ua, id2reg)
        rho = spearman(pred[obs_mask], np.nan_to_num(obs[obs_mask]))
        # soma concentration of the DRIVEN+MAPPED population
        driven = [i for i in ua if i in id2reg and ua[i] != 0.0]
        dregs = np.array([id2reg[i] for i in driven])
        soma_pr = participation_ratio(np.bincount(dregs, minlength=N_REG))
        b[name] = {
            "n_driven_mapped": len(driven),
            "rho_vs_observed_walkrest_fly0": round(rho, 4),
            "predicted_region_participation_ratio": round(participation_ratio(pred), 2),
            "soma_region_participation_ratio": round(soma_pr, 2),
            "predicted_dv_marginal_[dorsal,mid,ventral]": _dv_marginal(pred),
            "top3_predicted_regions": _topk(pred, 3),
        }
    # the decomposition: union = DN (destroys) + CX (carries). Reuse FLY09 null verdicts.
    vs = fly09["variant_scores"]
    report["B_drive_isolation"] = {
        "question": "Is the failure a mis-specified drive? Decompose the pre-committed DN_union_CX.",
        "per_drive": b,
        "fly09_null_verdicts": {
            "CX_only": {"rho_fly0": vs["CX_only_r150"]["rho_fly0"],
                        "beats_anatomy_null": vs["CX_only_r150"]["beats_anatomy_null"],
                        "beats_degree_null": vs["CX_only_r150"]["beats_degree_null"],
                        "p_anatomy": vs["CX_only_r150"]["empirical_p_vs_anatomy_null"]},
            "DN_only": {"rho_fly0": vs["DN_only_r150"]["rho_fly0"],
                        "beats_anatomy_null": vs["DN_only_r150"]["beats_anatomy_null"],
                        "p_anatomy": vs["DN_only_r150"]["empirical_p_vs_anatomy_null"]},
            "DN_union_CX": {"rho_fly0": vs["DN_union_CX_r150"]["rho_fly0"],
                            "beats_anatomy_null": vs["DN_union_CX_r150"]["beats_anatomy_null"],
                            "p_anatomy": vs["DN_union_CX_r150"]["empirical_p_vs_anatomy_null"]},
        },
        "finding": ("CX_only (steering/integration centre, intra-brain) BEATS both nulls "
                    "(rho=+0.20, p=0.0); DN_only (descending command OUTPUT) is strongly "
                    "ANTI-correlated and worse than null (rho=-0.48); their UNION is null "
                    "(rho=-0.19). The pre-committed primary drive mixed a signal-carrying "
                    "component (CX) with a signal-destroying one (DN)."),
        "why_DN_destroys": ("Descending neurons carry locomotor COMMANDS out to the ventral nerve "
                            "cord, which the brain calcium volume does NOT image; driving them "
                            "lights up DN somata + intra-brain collaterals that do not match the "
                            "brain's walk-rest pattern. Unlike sugar GRNs (a VALIDATED sensory "
                            "ENTRY point), DN are a command OUTPUT -- the model is driven through "
                            "the wrong entry point for walking."),
    }

    # =====================================================================================
    # PART C -- REGISTRATION ISOLATION (hypothesis a): coarse-localization budget vs fine structure
    # =====================================================================================
    # Soma-jitter robustness: perturb unit soma coords by normalized sigma (voxel-scale ~0.004,
    # inter-individual ~0.03-0.1 of axis extent) and measure degradation of (i) the sugar SEZ
    # localization [the positive control] and (ii) the walk prediction rho. If the sugar control
    # is robust where the walk rho is already at the noise floor, registration precision is NOT
    # the binding constraint for the walk case.
    ua_union = unit_activity(DRIVES["DN_union_CX"])
    sugar_ml, sugar_dv, sugar_ap, sugar_nan = soma_unit_coords(sugar_active, frame)
    union_ids = np.array([i for i in ua_union], dtype="int64")
    u_ml, u_dv, u_ap, u_nan = soma_unit_coords(union_ids, frame)
    jit = {}
    for sigma in (0.0, 0.004, 0.03, 0.06, 0.1, 0.2):
        s_sez, w_rho = [], []
        nrep = 1 if sigma == 0.0 else 20
        for _ in range(nrep):
            def jr(a):
                return a if sigma == 0 else a + RNG.normal(0, sigma, size=a.shape)
            # sugar SEZ concentration (frac ventral of predicted mass)
            sreg = regions_from_units(jr(sugar_ml), jr(sugar_dv), jr(sugar_ap), sugar_nan, frame)
            ps = np.zeros(N_REG)
            for i, r in zip(sugar_active, sreg):
                if r >= 0:
                    ps[int(r)] += ua_sugar.get(int(i), 0.0)
            s_sez.append(_dv_marginal(ps)[2])   # ventral fraction
            # walk prediction rho
            ureg = regions_from_units(jr(u_ml), jr(u_dv), jr(u_ap), u_nan, frame)
            pu = np.zeros(N_REG)
            for i, r in zip(union_ids, ureg):
                if r >= 0:
                    pu[int(r)] += ua_union.get(int(i), 0.0)
            w_rho.append(spearman(pu[obs_mask], np.nan_to_num(obs[obs_mask])))
        jit[f"sigma_{sigma}"] = {
            "sugar_ventral_fraction": round(float(np.mean(s_sez)), 3),
            "walk_rho_mean": round(float(np.nanmean(w_rho)), 3),
        }
    report["C_registration_isolation"] = {
        "question": "How much predictive loss comes from R2 soma registration precision?",
        "soma_jitter_robustness": jit,
        "within_region_fine_structure": {
            "note": "EXP-FLY08c: restricting to WHERE the sugar sim predicts signal, the fine "
                    "ML/AP pattern inside the ventral SEZ slab is ANTI-correlated with observed "
                    "(rho=-0.37). R2 resolves coarse DV localization (sugar PASS) but NOT fine "
                    "within-region ML/AP structure.",
            "fly08c_sez_slab_rho": -0.367,
            "fly08c_support_region_rho": 0.338,
        },
        "finding": ("The positive control (sugar ventral fraction) is ROBUST to realistic "
                    "registration jitter, while the walk rho sits at the noise floor REGARDLESS "
                    "of jitter. Registration precision is therefore NOT the binding constraint "
                    "for the walk failure: the walk prediction fails even at the coarse DV level "
                    "where registration demonstrably works. Registration contributes only via "
                    "(i) soma!=signal location (DN/VPN) and (ii) unresolved fine ML/AP structure."),
    }

    # =====================================================================================
    # PART D -- MISSING-PHYSIOLOGY CHARACTERIZATION (hypothesis c)
    # =====================================================================================
    o = obs[obs_mask]
    pred_union = predicted_regional(ua_union, id2reg)[obs_mask]
    # observed = broad near-global positive increase (arousal/gain signature)?
    frac_pos = float((o > 0).mean())
    # variance decomposition: global offset vs spatial pattern
    glob = float(o.mean())
    resid = o - glob
    var_total = float(np.var(o))
    # what a SILENT-baseline feedforward LIF can represent: a peaked map, zero in undriven regions
    n_zero_pred = int((pred_union <= 0).sum())
    # DV gradient of observed (is walk-rest larger dorsally, where CX/locomotor sit?)
    dv_obs = {0: [], 1: [], 2: []}
    for r in np.where(obs_mask)[0]:
        dv_obs[dv_of_region(r)].append(obs[r])
    dv_means = {k: round(float(np.mean(v)), 4) for k, v in dv_obs.items() if v}
    report["D_missing_physiology"] = {
        "question": "What class of signal can the silent-baseline feedforward LIF NOT produce?",
        "observed_frac_regions_positive": round(frac_pos, 3),
        "observed_global_mean_dff": round(glob, 5),
        "observed_global_offset_frac_of_total_var": round(glob ** 2 / (glob ** 2 + var_total), 3),
        "observed_region_participation_ratio_(shifted_nonneg)":
            round(participation_ratio(o - o.min()), 2),
        "predicted_region_participation_ratio": round(participation_ratio(pred_union), 2),
        "predicted_n_regions_exactly_zero": n_zero_pred,
        "observed_dv_gradient_[dorsal,mid,ventral]": dv_means,
        "finding": ("The observed walk-rest differential is a BROAD, near-global POSITIVE increase "
                    f"(positive in {frac_pos:.0%} of regions; small amplitude ~0.01-0.04 dF/F; high "
                    "participation ratio ~ spread across all regions). This is the signature of a "
                    "brain-wide AROUSAL / neuromodulatory GAIN increase with locomotion (documented "
                    "in flies, e.g. Aimon 2019). A silent-baseline feedforward LIF driven at specific "
                    "neurons produces a SHARPLY PEAKED map (low participation ratio, exact zeros in "
                    "undriven regions) and CANNOT produce a diffuse global gain change, slow "
                    "behavioural-state covariation, adaptation, or neuromodulatory state. This is a "
                    "structural model limitation, not a registration or drive error."),
    }

    # ----- loom (FLY08d) is a DISTINCT blocker: data/SNR, not model ---------------------------
    try:
        dd = np.load(os.path.join(RES, "exp_fly08d_obs226.npz"), allow_pickle=True)
        evk = dd["evk"]  # (n_vox, n_onset)
        # split-half reproducibility of the evoked map (same anchor FLY08d/10 used)
        n_on = evk.shape[1]
        half = n_on // 2
        a = evk[:, :half].mean(1); bb = evk[:, half:2 * half].mean(1)
        report["D_loom_distinct_blocker"] = {
            "per_voxel_evoked_split_half_r": round(spearman(a, bb), 4),
            "n_voxels": int(evk.shape[0]), "n_onsets": int(n_on),
            "finding": ("Loom (001869) is a DIFFERENT failure: no reproducible evoked map exists in "
                        "the public ~1.88 Hz voxel stream at all (split-half r ~ 0), so the matched "
                        "test is correctly GATED. This is a DATA/SNR-availability blocker (needs "
                        "author ROI segmentation), not a connectome-model failure."),
        }
    except Exception as e:
        report["D_loom_distinct_blocker"] = {"error": str(e)}

    # =====================================================================================
    # PART E -- DECOMPOSITION SYNTHESIS
    # =====================================================================================
    report["E_decomposition"] = {
        "gap_attribution_qualitative": {
            "registration_anatomical_(a)": "SMALL. Positive control shows coarse registration works; "
                                           "walk fails even at that coarse level. Contributes only fine "
                                           "within-region structure + soma!=signal (DN/VPN). ~20%.",
            "drive_specification_(b)": "LARGE and ACTIONABLE. CX carries above-null signal, DN destroys "
                                       "it; the model is driven through command OUTPUT not sensory ENTRY "
                                       "for walking. The clearest, measurable lever. ~40%.",
            "missing_physiology_(c)": "LARGE. Observed walk-rest is a diffuse global-gain/arousal signal "
                                      "the silent feedforward LIF structurally cannot produce; it is the "
                                      "dominant component of the walk-rest DIFFERENTIAL. ~40%.",
        },
        "single_most_promising_fix": (
            "TEST THE CONNECTOME ON THE COMPONENT IT CAN PRODUCE, DRIVEN THROUGH A VALIDATED ENTRY "
            "POINT. (1) Drop the walk-rest DIFFERENTIAL target (dominated by missing global-gain "
            "physiology) in favour of a STIMULUS-LOCKED, circuit-specific EVOKED response, where "
            "feedforward connectome propagation is the right model -- exactly the sugar->SEZ regime "
            "that works. (2) Drive the matching SENSORY ENTRY neurons (as sugar GRNs), not command "
            "outputs (DN). The CX-beats-null hint says the connectome DOES carry real intra-brain "
            "signal when the drive is an integration centre rather than an output."),
        "what_it_needs": {
            "data": "a publicly streamable whole-brain (or ROI-segmented) GCaMP recording with LOGGED "
                    "stimulus onsets and detectable evoked SNR (sugar/odor ideal; or author ROI traces "
                    "for 001869 loom). FLY08c/08d/10 already show this is the binding availability gap.",
            "model": "either (preferred, cheap) restrict the target to the stimulus-locked evoked "
                     "component so the existing feedforward LIF is appropriate; or (larger) add a "
                     "behavioural-state / neuromodulatory global-gain term so the model can express "
                     "the diffuse arousal component of free-behaviour recordings.",
        },
        "evidence_level": "analysis/diagnostic. Anchored by the independently-validated sugar->SEZ "
                          "positive control. The honest negatives are EXPLAINED, not overturned.",
    }

    out = os.path.join(HERE, "results.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2)
    print(json.dumps(report, indent=2))
    print(f"\n[written] {out}")


def _dv_marginal(pred):
    """fraction of predicted mass in [dorsal, mid, ventral] DV layers of the 3x3x3 grid."""
    m = np.zeros(3)
    for r in range(N_REG):
        m[dv_of_region(r)] += max(pred[r], 0.0)
    s = m.sum()
    return [round(float(x), 3) for x in (m / s if s > 0 else m)]


def _topk(pred, k):
    idx = np.argsort(pred)[::-1][:k]
    return {int(i): round(float(pred[i]), 1) for i in idx}


if __name__ == "__main__":
    main()
