#!/usr/bin/env python
"""EXP-BIORECON01 - Is MMCOMBO01's residual MISCALIBRATION a REPAIRABLE DISPERSION problem,
or an IRREDUCIBLE STRUCTURAL BIAS?  (OBRI Track B, REAL-data-first, bounded.)

================================================================================================
THE OPEN QUESTION (extends EXP-MMCOMBO01, directly answers its preserved negative)
------------------------------------------------------------------------------------------------
MMCOMBO01 established that COMBINING a within-synapse Pr-lever (Ca-sweep optically / STP
electrically) with the trial-to-trial variance channel REDUCES release-statistic uncertainty
(n: unbounded -> finite CI) and IMPROVES held-out coverage on REAL data -- but coverage stayed
SUB-NOMINAL (Durst optical+Ca 0.81, Allen electrical+STP 0.75, vs nominal 0.95).  MMCOMBO01
attributed the residual to "model mismatch" and recommended (MODIFY) pairing the Pr-lever with an
ORTHOGONAL n channel, reporting calibration not R2.  But it never DECOMPOSED that residual.

The decision-relevant question for the measurement spec is WHICH kind of miscalibration it is:

  (A) REPAIRABLE DISPERSION -- the binomial point predictions are ~unbiased, the prediction
      intervals are merely TOO NARROW.  If so, a scalar overdispersion correction learned on
      HELD-OUT REAL residuals (split-conformal) and CROSS-VALIDATED ACROSS SYNAPSES restores
      nominal coverage from the SAME measurements, at a known interval-WIDTH cost.  Then the
      MMCOMBO01 negative is an interval-honesty / efficiency issue, NOT a barrier requiring a new
      orthogonal measurement for CALIBRATION (an orthogonal channel would still NARROW the
      intervals / pin n, but is not required to be WELL-CALIBRATED).

  (B) STRUCTURAL BIAS -- the binomial parabola SYSTEMATICALLY mis-predicts the held-out state's
      MEASURED release-variance.  A symmetric interval inflation cannot fix a location error.  If
      a single GLOBAL recenter (learned on other synapses) fixes it, the bias is a SHARED model-
      form error (correctable within-channel by a better estimator).  If even recentering fails on
      held-out synapses, the bias is PER-SYNAPSE heterogeneity a scalar cannot capture -> a
      genuinely ORTHOGONAL per-synapse measurement is required.  This would strengthen MMCOMBO01's
      "pair with an orthogonal n channel" recommendation with a quantitative reason.

This is the EXACT question that decides whether an orthogonal real measurement is NEEDED for
calibration, or whether honest (wider) binomial intervals from the already-combined measurements
suffice.  It uses only REAL held-out MEASURED observations; no new data, no new deps, bounded.

------------------------------------------------------------------------------------------------
MEASURED vs INFERRED (hard owner constraint; SYNSNN02/MMCOMBO01 circularity lesson)
------------------------------------------------------------------------------------------------
  * MEASURED (the calibration target):  per-state mean amplitude M and noise-corrected trial-to-
    trial release-variance V on the SAME real synapses as MMCOMBO01.  Durst: per-trial iGluSnFR
    dF/F arrays (27 Schaffer-collateral boutons, 1 vs 4 mM Ca).  Allen: per-STP-state pulse-amp
    mean/std/n (cortical pairs).
  * INFERRED (the predictor BEING calibrated):  the binomial variance-mean point prediction V_pred
    of a HELD-OUT observation, from a parabola fit on the OTHER states.  V_pred is a model output
    treated ONLY as a predictor whose intervals we assess and repair against MEASURED V_obs.  It is
    NEVER treated as biological ground truth.
  * THE CONFORMAL CORRECTION is learned ENTIRELY from MEASURED residuals (V_obs - V_pred) on TRAIN
    synapses and tested on DISJOINT held-out synapses.  No model parameter is used as truth.  NO
    biological parameter recovery is claimed; the claim is purely about the CALIBRATION PROPERTIES
    (bias vs dispersion) of the predictive intervals on REAL held-out observations.

This REUSES MMCOMBO01's exact REAL-data loaders and multimodal held-out protocol (imported), so the
measured observations are identical; only the post-hoc calibration analysis is new.

Deterministic (SEED=0).  Data NOT committed (.research_data/ gitignored).  <=2 threads (numpy).
Run: .venv/bin/python experiments/EXP-BIORECON01/exp_biorecon01.py
"""
from __future__ import annotations
import json, os, sys
import numpy as np

# single-threaded numpy (shared 4-core box; <=2 threads directive)
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

SEED = 0
Z95 = 1.959963984540054
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_biorecon01.json")
MMDIR = os.path.join(ROOT, "experiments", "EXP-MMCOMBO01")
sys.path.insert(0, MMDIR)

# Reuse MMCOMBO01's exact REAL-data loaders + binomial core (identical measured observations).
import exp_mmcombo01 as MM  # noqa: E402

N_BOOT = 400      # match MMCOMBO01
KFOLDS = 5        # grouped (by synapse) CV folds for the conformal generalization test
NOMINAL = 0.95


# ============================================================ collect per-held-out-observation records
def _pi_from_boot(boot):
    """Raw 95% bootstrap prediction interval + a Gaussian-equivalent predictive SD."""
    boot = np.asarray(boot, float)
    boot = boot[np.isfinite(boot)]
    if boot.size < 20:
        return None
    lo, hi = np.percentile(boot, [2.5, 97.5])
    s = (hi - lo) / (2.0 * Z95)
    return dict(lo=float(lo), hi=float(hi), s=float(s), mu_point=float(np.mean(boot)))


def collect_durst(boutons, rng):
    """MMCOMBO01 Durst MULTIMODAL arm, but RETAIN each held-out observation's (group, V_obs,
    V_pred_point, bootstrap predictions).  Protocol identical to MM.durst_single_vs_multi (multi)."""
    recs = []
    for d in boutons:
        def split(a):
            idx = np.arange(a.size); rng.shuffle(idx); h = idx.size // 2
            return idx[:h], idx[h:]
        tr_l, te_l = split(d["low"]); tr_h, te_h = split(d["high"])
        M1_tr, V1_tr = MM._mv(d["low"][tr_l], d["noise_low"])
        M4_tr, V4_tr = MM._mv(d["high"][tr_h], d["noise_high"])
        M1_te, V1_te = MM._mv(d["low"][te_l], d["noise_low"])
        M4_te, V4_te = MM._mv(d["high"][te_h], d["noise_high"])
        fit_multi = MM.fit_parabola([M1_tr, M4_tr], [V1_tr, V4_tr])
        if fit_multi is None:
            continue
        boot = {"1mM": [], "4mM": []}
        for _ in range(N_BOOT):
            bl = rng.choice(tr_l, tr_l.size, replace=True)
            bh = rng.choice(tr_h, tr_h.size, replace=True)
            m1, v1 = MM._mv(d["low"][bl], d["noise_low"])
            m4, v4 = MM._mv(d["high"][bh], d["noise_high"])
            fb = MM.fit_parabola([m1, m4], [v1, v4])
            if fb is None:
                continue
            boot["1mM"].append(MM.predict_V_multi(fb, M1_te))
            boot["4mM"].append(MM.predict_V_multi(fb, M4_te))
        for cond, Mte, Vte in (("1mM", M1_te, V1_te), ("4mM", M4_te, V4_te)):
            pi = _pi_from_boot(boot[cond])
            if pi is None or pi["s"] <= 0:
                continue
            recs.append(dict(group=int(d["bouton"]), cond=cond,
                             V_obs=float(Vte),
                             V_pred=float(MM.predict_V_multi(fit_multi, Mte)),
                             s=pi["s"], lo=pi["lo"], hi=pi["hi"]))
    return recs


def collect_allen(pairs, rng):
    """MMCOMBO01 Allen MULTIMODAL arm (leave-one-STP-state-out), retaining per-held-out-state
    (group=pair, V_obs, V_pred_point, bootstrap predictions).  Identical protocol to MM."""
    recs = []
    for p in pairs:
        S = p["states"]; ns = len(S)
        for h in range(ns):
            held = S[h]; others = [S[j] for j in range(ns) if j != h]
            if len(others) < 2:
                continue
            fit_pt = MM.fit_parabola([o["M"] for o in others], [o["V"] for o in others])
            if fit_pt is None:
                continue
            boot = []
            for _ in range(N_BOOT):
                Mb, Vb = [], []
                for s in others:
                    mb = s["M"] + rng.standard_normal() * s["std"] / np.sqrt(s["n"])
                    chi = rng.chisquare(max(s["n"] - 1, 1)) / max(s["n"] - 1, 1)
                    Mb.append(abs(mb)); Vb.append((s["std"]**2) * chi - p["noise_std"]**2)
                fb = MM.fit_parabola(Mb, Vb)
                if fb:
                    boot.append(MM.predict_V_multi(fb, held["M"]))
            pi = _pi_from_boot(boot)
            if pi is None or pi["s"] <= 0:
                continue
            recs.append(dict(group=int(p["pair_id"]), cond=held["state"],
                             V_obs=float(held["V"]),
                             V_pred=float(MM.predict_V_multi(fit_pt, held["M"])),
                             s=pi["s"], lo=pi["lo"], hi=pi["hi"]))
    return recs


# ===================================================================== calibration decomposition tools
def _robust_scale(x):
    """MAD-based robust scale (1.4826*MAD); falls back to std."""
    x = np.asarray(x, float)
    med = np.median(x)
    mad = np.median(np.abs(x - med))
    s = 1.4826 * mad
    return float(s if s > 0 else np.std(x))


def _conformal_q(scores, level):
    """Finite-sample split-conformal quantile: the ceil((n+1)*level)/n empirical quantile."""
    scores = np.sort(np.asarray(scores, float))
    n = scores.size
    if n == 0:
        return np.inf
    k = int(np.ceil((n + 1) * level))
    if k > n:                      # not enough calibration points for finite coverage -> conservative
        return float(scores[-1]) * 1.0 + np.inf * 0.0 if False else np.inf
    return float(scores[k - 1])


def _grouped_folds(groups, k, rng):
    """Assign each UNIQUE group to one of k folds (grouped CV so train/test synapses are disjoint)."""
    uniq = sorted(set(groups))
    perm = list(uniq); rng.shuffle(perm)
    fold_of = {g: (i % k) for i, g in enumerate(perm)}
    return np.array([fold_of[g] for g in groups], int)


def decompose(recs, rng, k=KFOLDS):
    """Split-conformal calibration decomposition on REAL held-out observations.

    For each held-out obs i:  mu_i = V_pred (binomial point),  s_i = predictive SD,
                              V_obs_i MEASURED.  z_i = (V_obs - mu)/s.
    RAW coverage reproduces MMCOMBO01's sub-nominal number.
    Repair A (symmetric rescale, centered on model): conformity a_i=|V_obs-mu|/s; learn the 0.95
      conformal multiplier s* on TRAIN synapses; test interval mu +/- s*.s on HELD-OUT synapses.
      Fixes ONLY dispersion (keeps any bias).
    Repair B (recenter + rescale): subtract a learned GLOBAL bias b=median(V_obs-mu) (train) before
      the same symmetric conformal.  If A fails but B reaches nominal -> SHARED structural bias.  If
      B also fails -> per-synapse heterogeneity a scalar cannot capture (orthogonal info needed).
    Width cost = median(repaired interval width)/median(raw interval width).
    """
    V_obs = np.array([r["V_obs"] for r in recs], float)
    mu = np.array([r["V_pred"] for r in recs], float)
    s = np.array([r["s"] for r in recs], float)
    lo = np.array([r["lo"] for r in recs], float)
    hi = np.array([r["hi"] for r in recs], float)
    groups = np.array([r["group"] for r in recs], int)
    nobs = V_obs.size

    resid = V_obs - mu
    z = resid / s
    raw_cov = float(np.mean((V_obs >= lo) & (V_obs <= hi)))
    raw_width = hi - lo

    # --- diagnostics: bias vs dispersion ---
    med_z = float(np.median(z))
    disp_z = _robust_scale(z)                          # >1 => intervals too narrow
    # scale-free relative bias of the MEASURED residual (bias / typical magnitude)
    denom = np.median(np.abs(V_obs)) + np.median(np.abs(mu))
    rel_bias = float(np.median(resid) / denom) if denom > 0 else float("nan")
    # cluster-bootstrap (resample SYNAPSES) CI on median standardized residual (is bias != 0?)
    uniq = np.array(sorted(set(groups)))
    by_g = {g: np.where(groups == g)[0] for g in uniq}
    med_z_boot = []
    for _ in range(1000):
        gs = rng.choice(uniq, uniq.size, replace=True)
        idx = np.concatenate([by_g[g] for g in gs])
        med_z_boot.append(np.median(z[idx]))
    med_z_ci = [float(np.percentile(med_z_boot, 2.5)), float(np.percentile(med_z_boot, 97.5))]
    bias_sig = bool(med_z_ci[0] > 0 or med_z_ci[1] < 0)   # median std-resid CI excludes 0

    # --- grouped-CV conformal repairs (each obs tested exactly once, on held-out synapses) ---
    folds = _grouped_folds(groups, k, rng)
    covA = np.zeros(nobs, bool); covB = np.zeros(nobs, bool)
    wA = np.zeros(nobs); wB = np.zeros(nobs); tested = np.zeros(nobs, bool)
    for f in range(k):
        te = folds == f; tr = ~te
        if tr.sum() < 5 or te.sum() == 0:
            continue
        # Repair A: centered on model prediction, symmetric rescale
        aA = np.abs(resid[tr]) / s[tr]
        sA = _conformal_q(aA, NOMINAL)
        # Repair B: global recenter by train bias, then symmetric rescale
        b = float(np.median(resid[tr]))
        aB = np.abs(resid[tr] - b) / s[tr]
        sB = _conformal_q(aB, NOMINAL)
        covA[te] = np.abs(resid[te]) <= sA * s[te]
        covB[te] = np.abs(resid[te] - b) <= sB * s[te]
        wA[te] = 2.0 * sA * s[te]
        wB[te] = 2.0 * sB * s[te]
        tested[te] = True

    def _cov_ci(mask_cov, mask_tested):
        idx = np.where(mask_tested)[0]
        if idx.size == 0:
            return None, None
        c = float(np.mean(mask_cov[idx]))
        # cluster bootstrap over synapses
        g_here = groups[idx]
        uq = np.array(sorted(set(g_here)))
        bg = {g: idx[g_here == g] for g in uq}
        bs = []
        for _ in range(1000):
            gg = rng.choice(uq, uq.size, replace=True)
            ii = np.concatenate([bg[g] for g in gg])
            bs.append(np.mean(mask_cov[ii]))
        return c, [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

    covA_val, covA_ci = _cov_ci(covA, tested)
    covB_val, covB_ci = _cov_ci(covB, tested)
    widthA = float(np.median(wA[tested]) / np.median(raw_width[tested])) if tested.any() else None
    widthB = float(np.median(wB[tested]) / np.median(raw_width[tested])) if tested.any() else None

    # --- decision logic ---
    near = 0.93   # "reaches nominal" tolerance given CV/finite-sample noise around 0.95
    if covA_val is not None and covA_val >= near:
        verdict = "REPAIRABLE_DISPERSION"
        meaning = ("Residual miscalibration is DISPERSION (intervals too narrow): a scalar "
                   "overdispersion correction learned on held-out REAL residuals and cross-validated "
                   "ACROSS synapses restores ~nominal coverage WITHOUT recentering.  Calibrated "
                   "intervals ARE achievable from the SAME already-combined measurements (cost: wider "
                   "intervals).  An orthogonal channel is NOT required for CALIBRATION (it would still "
                   "NARROW the intervals / pin n).")
    elif covB_val is not None and covB_val >= near:
        verdict = "SHARED_STRUCTURAL_BIAS"
        meaning = ("A symmetric rescale (centered on the binomial prediction) does NOT reach nominal, "
                   "but a single GLOBAL recenter (learned on other synapses) does -> a SHARED model-"
                   "form BIAS in the binomial mean prediction, correctable within-channel by a better "
                   "estimator, not merely wider intervals.")
    else:
        verdict = "PER_SYNAPSE_HETEROGENEITY"
        meaning = ("Neither symmetric rescale nor a global recenter reaches nominal on held-out "
                   "synapses -> the miscalibration is PER-SYNAPSE (heterogeneous bias a scalar cannot "
                   "capture).  This is the quantitative case that a genuinely ORTHOGONAL per-synapse "
                   "measurement (not more of the same channel) is required to calibrate release "
                   "statistics -- strengthening MMCOMBO01's 'pair with an orthogonal n channel'.")

    return dict(
        n_obs=int(nobs), n_synapses=int(uniq.size), n_tested=int(tested.sum()),
        raw_coverage=raw_cov,
        diagnostics=dict(
            median_standardized_residual=med_z,
            median_std_resid_cluster_ci=med_z_ci,
            bias_significant_ci_excludes_0=bias_sig,
            relative_bias_measured=rel_bias,
            dispersion_of_standardized_residual=disp_z,
            dispersion_gt_1_means_intervals_too_narrow=bool(disp_z > 1.0),
        ),
        repair_A_dispersion_only=dict(coverage=covA_val, coverage_cluster_ci=covA_ci,
                                      median_width_vs_raw=widthA),
        repair_B_recenter_plus_rescale=dict(coverage=covB_val, coverage_cluster_ci=covB_ci,
                                            median_width_vs_raw=widthB),
        verdict=verdict, meaning=meaning,
    )


# =================================================================================================== run
def run():
    need = [MM.DURST_FIG6, MM.DURST_SRC, MM.SYNPHYS_DB]
    missing = [p for p in need if not os.path.exists(p)]
    if missing:
        out = dict(experiment="EXP-BIORECON01", status="DATA_ACCESS_LIMITATION",
                   missing=[os.path.basename(m) for m in missing],
                   note="Durst Zenodo 6997651 + Allen synphys_r2.1_small must be in .research_data/ "
                        "(gitignored, NEVER committed).")
        json.dump(out, open(RESULT, "w"), indent=2)
        print("DATA_ACCESS_LIMITATION ->", RESULT)
        return out

    rng = np.random.default_rng(SEED)
    boutons = MM.load_durst_boutons()
    pairs = MM.load_allen_pairs()

    durst_recs = collect_durst(boutons, rng)
    allen_recs = collect_allen(pairs, rng)

    durst = decompose(durst_recs, np.random.default_rng(SEED + 1))
    allen = decompose(allen_recs, np.random.default_rng(SEED + 2))

    out = dict(
        experiment="EXP-BIORECON01",
        title=("Is MMCOMBO01's residual synaptic-release miscalibration a REPAIRABLE DISPERSION "
               "problem or an IRREDUCIBLE STRUCTURAL BIAS?  Split-conformal decomposition on REAL "
               "held-out observations."),
        status="OK", seed=SEED, nominal_coverage=NOMINAL,
        question=("MMCOMBO01 combined a within-synapse Pr-lever with the variance channel and got "
                  "SUB-NOMINAL held-out coverage (Durst 0.81, Allen 0.75).  Is that residual "
                  "repairable dispersion (intervals too narrow -> honest wider intervals from the "
                  "SAME measurements calibrate) or structural bias (needs an orthogonal measurement)?"),
        method=("Grouped (by-synapse) split-conformal.  For each held-out observation: mu=binomial "
                "variance-mean POINT prediction from the other states (INFERRED), s=predictive SD; "
                "V_obs MEASURED.  Repair A = symmetric rescale centered on mu (dispersion only).  "
                "Repair B = global recenter (median residual) + rescale.  Conformal multiplier learned "
                "on TRAIN synapses, coverage tested on DISJOINT held-out synapses.  Cluster-bootstrap "
                "CIs over synapses.  Calibration learned ONLY from MEASURED residuals; NO parameter "
                "recovery claimed."),
        durst_optical_plus_Ca=durst,
        allen_electrical_plus_STP=allen,
        measured_vs_inferred=dict(
            measured=["per-state mean amplitude M", "noise-corrected release-variance V",
                      "held-out observation V_obs (the calibration target)"],
            inferred=["binomial variance-mean point prediction V_pred (predictor being calibrated)",
                      "predictive SD s from bootstrap"],
            calibration_source="MEASURED held-out residuals (V_obs - V_pred) on TRAIN synapses only",
            no_circularity=("conformal correction uses MEASURED residuals and is tested on DISJOINT "
                            "held-out synapses; no model parameter is ever treated as ground truth; "
                            "no biological parameter recovery is claimed."),
        ),
        provenance=dict(
            durst=("Durst et al. 2022 Nat Commun 10.1038/s41467-022-33565-6; Zenodo "
                   "10.5281/zenodo.6997651 (CC-BY-4.0); .research_data/durst/ (gitignored)"),
            allen=("Campagnola et al. 2022 Science 10.1126/science.abj5861; Allen Institute Synaptic "
                   "Physiology synphys_r2.1_small.sqlite (CC-BY); .research_data/synphys/ (gitignored)"),
            reuses=("EXP-MMCOMBO01 loaders + multimodal held-out protocol (identical measured "
                    "observations); only the post-hoc calibration decomposition is new."),
        ),
        honesty=("Re-analysis grade (Durst figure-level per-trial arrays; Allen small-tier summary "
                 "mean/std/n).  In-silico-free: no simulation here, only REAL held-out observations.  "
                 "The binomial point prediction is a model predictor, never biological ground truth.  "
                 "Claim is about CALIBRATION PROPERTIES (bias vs dispersion) of predictive intervals, "
                 "NOT parameter recovery.  Preserved: absolute n stays weakly pinned (MMCOMBO01)."),
    )
    json.dump(out, open(RESULT, "w"), indent=2, default=MM._san)
    print("wrote", RESULT)
    print("DURST : raw_cov=%.3f  A=%.3f  B=%.3f  -> %s"
          % (durst["raw_coverage"], durst["repair_A_dispersion_only"]["coverage"],
             durst["repair_B_recenter_plus_rescale"]["coverage"], durst["verdict"]))
    print("ALLEN : raw_cov=%.3f  A=%.3f  B=%.3f  -> %s"
          % (allen["raw_coverage"], allen["repair_A_dispersion_only"]["coverage"],
             allen["repair_B_recenter_plus_rescale"]["coverage"], allen["verdict"]))
    return out


if __name__ == "__main__":
    run()
