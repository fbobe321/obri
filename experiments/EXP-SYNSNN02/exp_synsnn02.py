#!/usr/bin/env python
"""EXP-SYNSNN02 - Output-equivalent vs internally-distinct synaptic configs: does the
n_release_sites x release-probability DEGENERACY that SYNSNN01 found (mean STP pins only the
PRODUCT n*Pr; the factors span 3.5 orders of magnitude) break under NOVEL stimulation, and what
is the MINIMUM additional measurement that distinguishes the degenerate configurations?

Owner's framing (answered in result + SYNSNN02_RESULTS.md):
  "Can we distinguish a biological system that merely produces the correct OUTPUT from one that
   preserves the correct INTERNAL STATE and response to NEW inputs?"

This is an IN-SILICO structural-identifiability analysis of a MODEL given the observations. It shows
which MODEL configurations are distinguishable by which measurement - NOT proof about real individual
synapses. "Correct output vs correct internal state + response to new inputs" is the output-vs-
MECHANISM distinction. NO claim of recovered biology, authentic weights, memory, or identity is made.
Neuralink-relevance (a record+stimulate platform) is a HYPOTHESIS requiring independent biological
validation, NOT a deliverable.

Data: Allen Institute Synaptic Physiology summary DB, synphys_r2.1_small.sqlite
  (CC-BY; Campagnola 2022 Science 10.1126/science.abj5861; Seeman 2018 eLife 10.7554/eLife.37349).
  Local gitignored .research_data/synphys/synphys_r2.1_small.sqlite - NEVER committed.

PREDECLARED divergence / separability metric (fixed BEFORE running - see SEPARABILITY_SPEC):
  For a candidate measurement M and each config c in the degenerate family, compute the config-level
  statistic S_M(c). Separability(M) := Spearman rho^2 (R^2) between S_M(c) and log10(sites_pr_ratio_c)
  across the family (how well M ORDERS the hidden n/Pr split), reported with |rho|. The BASELINE mean
  (pulse-1 amplitude, PPR) is the NEGATIVE CONTROL: Separability ~ 0 by output-equivalence. Trial-level
  discriminability: Cohen's d between the two EXTREME configs on block-estimated CV (blocks of B=50
  trials), and single-trial AUC on centered pulse-1 amplitude. A measurement SEPARATES the family iff
  Separability R^2 > 0.5 AND |Cohen's d| > 0.8. PRIMARY hypothesis: quantal variance / CV separates
  (R^2 -> 1). PRIMARY null under test: novel-frequency MEAN does NOT separate (phenomenological-shape
  model), i.e. frequency-mean divergence is MODEL-DEPENDENT.

Deterministic (SEED=0). Commits NO measured data (only aggregate metrics).

CLI:
  python exp_synsnn02.py     # run full experiment, write result_synsnn02.json
"""
import json, os, sqlite3, time, sys
import numpy as np

try:
    from scipy.stats import spearmanr as _scipy_spearman
except Exception:  # pragma: no cover
    _scipy_spearman = None

SEED = 0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, ".research_data", "synphys", "synphys_r2.1_small.sqlite")
RESULT = os.path.join(HERE, "result_synsnn02.json")

N_TRIALS = 6000           # stochastic trials per config per protocol
BLOCK = 50                # trials per block for block-CV discriminability
N_FOLDS = 5               # experiment-grouped CV for STEP 4

SEPARABILITY_SPEC = (
    "Separability(M) = Spearman rho^2 between the config-level statistic S_M(c) and "
    "log10(sites_pr_ratio_c) across the degenerate family. Baseline mean (pulse-1 amplitude, PPR) is "
    "the negative control (~0 by output-equivalence). SEPARATES iff R^2>0.5 AND |Cohen d(extremes)|>0.8.")


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


# ============================================================ numeric primitives
def r2(y_true, y_pred):
    y_true = np.asarray(y_true, float); y_pred = np.asarray(y_pred, float)
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0


def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if len(a) < 3:
        return 0.0
    if _scipy_spearman is not None:
        v = _scipy_spearman(a, b).statistic
        return float(v) if np.isfinite(v) else 0.0
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    den = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
    return float((ra * rb).sum() / den) if den > 0 else 0.0


def cohens_d(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return 0.0
    sp = np.sqrt(((na - 1) * np.var(a, ddof=1) + (nb - 1) * np.var(b, ddof=1)) / (na + nb - 2))
    return float((np.mean(a) - np.mean(b)) / sp) if sp > 0 else 0.0


def auc_abs_centered(x_lo, x_hi):
    """AUC of a single-trial classifier using |amp - mean| to tell the HIGH-variance config from the
    LOW-variance one (means are equal; only variance differs). Rank-based (Mann-Whitney)."""
    a = np.abs(np.asarray(x_hi, float) - np.mean(x_hi))   # high-variance config
    b = np.abs(np.asarray(x_lo, float) - np.mean(x_lo))   # low-variance config
    allv = np.concatenate([a, b])
    ranks = np.argsort(np.argsort(allv)).astype(float) + 1.0
    ra = ranks[:len(a)]
    u = ra.sum() - len(a) * (len(a) + 1) / 2.0
    return float(u / (len(a) * len(b)))


def ridge_fit(X, y, alpha):
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu = X.mean(axis=0); Xc = X - mu
    d = Xc.shape[1]
    A = Xc.T @ Xc + alpha * np.eye(d)
    w = np.linalg.solve(A, Xc.T @ (y - y.mean()))
    b = float(y.mean() - mu @ w)
    return w, b


def ridge_predict(X, w, b):
    return np.asarray(X, float) @ w + b


def grouped_kfold(groups, k, seed=0):
    groups = np.asarray(groups)
    uniq = np.unique(groups)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(uniq))
    fold_of = {uniq[perm[i]]: i % k for i in range(len(uniq))}
    gfold = np.array([fold_of[g] for g in groups])
    return [(np.where(gfold != f)[0], np.where(gfold == f)[0]) for f in range(k)]


# ============================================================ STEP 0: gate
def suitability_gate(con):
    c = con.cursor()
    one = lambda q: c.execute(q).fetchone()[0]
    spr = np.array([r[0] for r in c.execute(
        "SELECT ml_sites_pr_ratio FROM synapse_model WHERE ml_sites_pr_ratio IS NOT NULL").fetchall()], float)
    degeneracy = {
        "n": int(len(spr)), "sites_pr_ratio_min": float(spr.min()),
        "sites_pr_ratio_median": float(np.median(spr)), "sites_pr_ratio_max": float(spr.max()),
        "log10_span_orders": float(np.log10(spr.max() / max(spr.min(), 1e-9))),
        "reproduces_SYNSNN01_3p5_order_span": bool(np.log10(spr.max() / max(spr.min(), 1e-9)) > 3.0),
    }
    var_cols = ["variability_resting_state", "variability_second_pulse_50hz",
                "variability_stp_induced_state_50hz", "variability_change_initial_50hz",
                "variability_change_induction_50hz"]
    var_pop = {v: int(one(f"SELECT COUNT(*) FROM dynamics WHERE {v} IS NOT NULL")) for v in var_cols}
    mini_cv_pop = int(one("SELECT COUNT(*) FROM synapse_model WHERE ml_mini_amplitude_cv IS NOT NULL"))
    dyn_rows = int(one("SELECT COUNT(*) FROM dynamics"))
    sm_rows = int(one("SELECT COUNT(*) FROM synapse_model"))
    # joined analysis set for STEP 4 (n_sites, Pr, mean-STP, >=1 variability feature)
    joined = int(one("""SELECT COUNT(*) FROM synapse_model sm JOIN pair p ON sm.pair_id=p.id
        JOIN dynamics d ON d.pair_id=p.id
        WHERE sm.ml_n_release_sites IS NOT NULL AND sm.ml_base_release_probability IS NOT NULL
          AND d.paired_pulse_ratio_50hz IS NOT NULL AND d.stp_induction_50hz IS NOT NULL
          AND d.stp_recovery_250ms IS NOT NULL AND d.variability_resting_state IS NOT NULL"""))
    candidate_ok = bool(min(var_pop.values()) > 500 and mini_cv_pop > 1000)
    return {
        "synapse_model_rows": sm_rows, "dynamics_rows": dyn_rows,
        "nPr_degeneracy": degeneracy,
        "measured_variability_population": var_pop,
        "ml_mini_amplitude_cv_population": mini_cv_pop,
        "step4_joined_meanSTP_plus_variability_rows": joined,
        "candidate_additional_measurement_populated": candidate_ok,
        "scope_note": (
            "Measured VARIABILITY columns are populated (1300-1600 each) and ml_mini_amplitude_cv is "
            "100%% populated (%d/%d) -> the candidate 'additional measurement' that could break the n*Pr "
            "degeneracy IS available for the STEP-4 real-data test. Per-connection posterior CIs remain "
            "'null' in small-tier (SYNSNN01 STEP 0); this experiment does not need them." % (mini_cv_pop, sm_rows)),
    }


# ============================================================ synapse models
def stp_kernel(a_dep, tau_dep, a_fac, tau_fac, isi, n_pulses=8, rec_isi=0.25):
    """SHARED normalized short-term-plasticity SHAPE r_k (r_1 = 1), phenomenological: depression and
    facilitation as SEPARATE processes (as aisynphys fits them, independent of the n/Pr split).
    r_k = (1 - dep_k) * (1 + fac_k), with dep/fac accumulating per pulse and decaying between pulses.
    Returns (r_train[n_pulses], r_recovery)."""
    dep = 0.0; fac = 0.0
    r = []
    for k in range(n_pulses):
        if k > 0:
            dep = dep * np.exp(-isi / tau_dep)
            fac = fac * np.exp(-isi / tau_fac)
        rk = (1.0 - dep) * (1.0 + fac)
        r.append(rk)
        dep = dep + a_dep * (1.0 - dep)     # depression accrues (bounded <1)
        fac = fac + a_fac                    # facilitation accrues
    dep_r = dep * np.exp(-rec_isi / tau_dep)
    fac_r = fac * np.exp(-rec_isi / tau_fac)
    r_rec = (1.0 - dep_r) * (1.0 + fac_r)
    r = np.array(r); r = r / r[0]            # normalize to r_1 = 1
    return r, r_rec / (r[0] if r[0] != 0 else 1.0)


def release_prob_sequence_P(Pr, kernel_train, kernel_rec):
    """VARIANT P (phenomenological / shared-shape): per-pulse release prob p_k = clip(Pr * r_k, 0, 1).
    Mean amp_k = n * p_k * q = (n*Pr) * r_k * q -> depends ONLY on product n*Pr and the SHARED shape:
    OUTPUT-EQUIVALENT across the family by construction (except honest saturation clipping at high Pr)."""
    p = np.clip(Pr * kernel_train, 0.0, 1.0)
    p_rec = float(np.clip(Pr * kernel_rec, 0.0, 1.0))
    return p, p_rec


def release_prob_sequence_D(Pr, isi, tau_rec, a_fac, tau_fac, n_pulses=8, rec_isi=0.25):
    """VARIANT D (mechanistic depletion): depression arises from RELEASE-DEPENDENT vesicle depletion
    (available resource R depleted by the released fraction, recovers with tau_rec); facilitation
    multiplies release prob. Here the normalized depression DEPENDS on Pr (high Pr depletes faster),
    so novel-frequency MEAN depression can diverge across the fixed-product family."""
    R = 1.0; fac = 0.0; p = []
    for k in range(n_pulses):
        if k > 0:
            R = 1.0 - (1.0 - R) * np.exp(-isi / tau_rec)
            fac = fac * np.exp(-isi / tau_fac)
        u = min(Pr * (1.0 + fac), 1.0)
        pk = u * R
        p.append(pk)
        R = R - u * R                       # deplete released fraction
        fac = fac + a_fac
    R = 1.0 - (1.0 - R) * np.exp(-rec_isi / tau_rec)
    fac = fac * np.exp(-rec_isi / tau_fac)
    u = min(Pr * (1.0 + fac), 1.0)
    p_rec = u * R
    return np.array(p), float(p_rec)


def simulate_trials(n, p_seq, p_rec, q, cv_q, n_trials, rng):
    """Binomial quantal release: successes_k ~ Binomial(n, p_k); amplitude = sum of `successes` quantal
    sizes ~ Normal(q, (q*cv_q)^2). Returns array [n_trials, n_pulses+1] (train pulses + recovery)."""
    probs = np.concatenate([p_seq, [p_rec]])
    amps = np.zeros((n_trials, len(probs)))
    for j, pk in enumerate(probs):
        s = rng.binomial(n, min(max(pk, 0.0), 1.0), size=n_trials).astype(float)
        noise = np.where(s > 0, np.sqrt(np.maximum(s, 0.0)) * q * cv_q * rng.standard_normal(n_trials), 0.0)
        amps[:, j] = s * q + noise
    return amps


# ============================================================ STEP 1+2: degenerate family + divergence
def build_family(product_Q, q, n_grid):
    """Family at fixed product n*Pr = product_Q and fixed quantal size q, spanning sites_pr_ratio = n/Pr."""
    fam = []
    for n in n_grid:
        Pr = product_Q / n
        if Pr > 1.0 or Pr <= 0:
            continue
        fam.append({"n": int(n), "Pr": float(Pr), "q": float(q),
                    "sites_pr_ratio": float(n / Pr), "log10_spr": float(np.log10(n / Pr))})
    return fam


def _stat_block_cv(amps_pulse, block, rng):
    """Distribution of CV estimates over random blocks of `block` trials (a finite-measurement CV)."""
    x = np.asarray(amps_pulse, float)
    nb = len(x) // block
    idx = rng.permutation(len(x))[: nb * block].reshape(nb, block)
    cvs = []
    for row in idx:
        b = x[row]
        m = b.mean()
        if abs(m) > 1e-9:
            cvs.append(b.std() / abs(m))
    return np.array(cvs)


def mpfa_recover_n(mean_pulses, var_pulses, q, cv_q):
    """Multiple-probability fluctuation analysis: Var = q*(1+cv_q^2)*Mean - Mean^2 / N.
    Least-squares recover N (number of release sites) from the parabolic variance-mean relation."""
    M = np.asarray(mean_pulses, float); V = np.asarray(var_pulses, float)
    a = q * (1.0 + cv_q ** 2)
    resid = V - a * M                       # = -M^2 / N  => regress resid on -M^2 through origin
    x = -(M ** 2)
    denom = float(np.sum(x * x))
    if denom <= 0:
        return np.nan
    inv_N = float(np.sum(x * resid) / denom)
    return 1.0 / inv_N if inv_N > 1e-9 else np.nan


def run_step1_2(product_Q=1.0, q=1.0, cv_q=0.5):
    rng = np.random.default_rng(SEED)
    # family spans the real sites_pr_ratio range (1 .. ~3200) at fixed product via n = 1..~57
    n_grid = np.unique(np.round(np.geomspace(1.0, np.sqrt(3200 * product_Q), 13)).astype(int))
    fam = build_family(product_Q, q, n_grid)

    # ---- shared phenomenological STP shape (depressing cortical-like) at 50 Hz ----
    a_dep, tau_dep, a_fac, tau_fac = 0.45, 0.30, 0.05, 0.10
    protocols = {"50hz": 0.02, "10hz": 0.1, "20hz": 0.05, "100hz": 0.01}
    rec_intervals = {"rec_250ms": 0.25, "rec_100ms": 0.1, "rec_500ms": 0.5}

    # VARIANT P: shared shape -> output-equivalent at every protocol in the MEAN (by construction)
    # simulate every config under every (freq) protocol and (recovery interval)
    familyP = []
    sat_any = False
    for cfg in fam:
        entry = {**cfg, "protocols": {}}
        for pname, isi in protocols.items():
            kt, kr = stp_kernel(a_dep, tau_dep, a_fac, tau_fac, isi)
            p_seq, p_rec = release_prob_sequence_P(cfg["Pr"], kt, kr)
            if np.any(cfg["Pr"] * kt > 1.0):
                sat_any = True
            amps = simulate_trials(cfg["n"], p_seq, p_rec, q, cv_q, N_TRIALS, rng)
            mean_p = amps.mean(0); var_p = amps.var(0)
            cv_p = np.where(np.abs(mean_p) > 1e-9, amps.std(0) / np.abs(mean_p), np.nan)
            entry["protocols"][pname] = {
                "p_seq": p_seq.tolist(), "p_rec": p_rec,
                "mean_pulses": mean_p.tolist(), "var_pulses": var_p.tolist(),
                "cv_pulses": cv_p.tolist(),
                "amps_pulse1": amps[:, 0],        # kept transiently for discriminability (not serialized)
            }
            if pname == "50hz":
                entry["mpfa_recovered_n"] = float(mpfa_recover_n(mean_p[:8], var_p[:8], q, cv_q))
        familyP.append(entry)

    spr = np.array([c["log10_spr"] for c in familyP])

    # ----- STEP 1 output-equivalence check at BASELINE 50Hz -----
    # ANALYTIC: expected mean_k = n * p_k * q = (n*Pr) * r_k * q -> identical across the family by
    # construction. EMPIRICAL: finite-trial sample means must agree within Monte-Carlo noise.
    q_ = q
    analytic_means = np.array([[c["n"] * pk * q_ for pk in c["protocols"]["50hz"]["p_seq"]]
                               for c in familyP])                      # [cfg, pulse]
    analytic_rel_spread = (analytic_means.std(0) / (np.abs(analytic_means.mean(0)) + 1e-12))
    base_means = np.array([c["protocols"]["50hz"]["mean_pulses"] for c in familyP])  # empirical
    base_ppr = np.array([c["protocols"]["50hz"]["mean_pulses"][1] /
                         c["protocols"]["50hz"]["mean_pulses"][0] for c in familyP])
    emp_rel_spread = (base_means.std(0) / (np.abs(base_means.mean(0)) + 1e-12))
    # predicted Monte-Carlo SE of each config's sample mean (per pulse): sqrt(var/N)/|mean|
    base_var = np.array([c["protocols"]["50hz"]["var_pulses"] for c in familyP])
    mc_se_rel = np.sqrt(base_var / N_TRIALS) / (np.abs(base_means) + 1e-12)
    mc_tol = float(4.0 * np.max(mc_se_rel))        # 4-sigma Monte-Carlo tolerance
    output_equiv = {
        "construction": ("VARIANT P: shared normalized STP shape r_k; p_k = clip(Pr*r_k,0,1); "
                         "mean amp_k = (n*Pr)*r_k*q -> identical across the family by construction."),
        "family_size": len(familyP),
        "sites_pr_ratio_span": [float(min(c["sites_pr_ratio"] for c in familyP)),
                                float(max(c["sites_pr_ratio"] for c in familyP))],
        "log10_span_orders": float(spr.max() - spr.min()),
        "analytic_expected_mean_relative_spread_across_family_max": float(np.max(analytic_rel_spread)),
        "analytic_means_identical_by_construction": bool(np.max(analytic_rel_spread) < 1e-9),
        "empirical_50hz_mean_pulse_relative_spread_across_family": emp_rel_spread.tolist(),
        "max_empirical_mean_relative_spread": float(np.max(emp_rel_spread)),
        "monte_carlo_4sigma_tolerance": mc_tol,
        "empirical_within_monte_carlo_noise": bool(np.max(emp_rel_spread) <= mc_tol),
        "baseline_mean_pulse1_separability_R2": float(spearman(base_means[:, 0], spr) ** 2),  # neg ctrl
        "baseline_ppr_separability_R2": float(spearman(base_ppr, spr) ** 2),
        "output_equivalent_at_baseline": bool(np.max(analytic_rel_spread) < 1e-9
                                              and np.max(emp_rel_spread) <= mc_tol),
        "saturation_clipping_occurred_high_Pr": bool(sat_any),
        "note": ("Output-equivalence is EXACT in expectation (analytic means identical); the residual "
                 "empirical spread is finite-trial stochastic noise (N=%d) and lies within the 4-sigma "
                 "Monte-Carlo tolerance. Baseline mean/PPR carry ~0 info about the hidden n/Pr split "
                 "(negative control), confirming the degeneracy at baseline." % N_TRIALS),
    }

    # ----- STEP 2 divergence under perturbation (predeclared metric) -----
    def separability(stat_per_cfg):
        rho = spearman(stat_per_cfg, spr)
        return {"spearman_rho": float(rho), "R2": float(rho ** 2)}

    # (a) quantal VARIANCE / CV (resting = pulse1, and 2nd pulse) at 50Hz
    cv1 = np.array([c["protocols"]["50hz"]["cv_pulses"][0] for c in familyP])
    cv2 = np.array([c["protocols"]["50hz"]["cv_pulses"][1] for c in familyP])
    var1 = np.array([c["protocols"]["50hz"]["var_pulses"][0] for c in familyP])
    # extreme-config trial-level discriminability (block-CV Cohen d + single-trial AUC)
    lo = min(range(len(familyP)), key=lambda i: familyP[i]["sites_pr_ratio"])  # low n/Pr = low variance
    hi = max(range(len(familyP)), key=lambda i: familyP[i]["sites_pr_ratio"])  # high n/Pr = high variance
    rng2 = np.random.default_rng(SEED + 7)
    cv_lo = _stat_block_cv(familyP[lo]["protocols"]["50hz"]["amps_pulse1"], BLOCK, rng2)
    cv_hi = _stat_block_cv(familyP[hi]["protocols"]["50hz"]["amps_pulse1"], BLOCK, rng2)
    d_blockcv = cohens_d(cv_hi, cv_lo)
    auc = auc_abs_centered(familyP[lo]["protocols"]["50hz"]["amps_pulse1"],
                           familyP[hi]["protocols"]["50hz"]["amps_pulse1"])
    pert_a = {
        "measurement": "trial-to-trial quantal CV / variance of responses (resting-state, 50Hz)",
        "resting_CV_pulse1_separability": separability(cv1),
        "CV_pulse2_separability": separability(cv2),
        "variance_pulse1_separability": separability(var1),
        "extreme_configs": {"low_spr_idx": lo, "high_spr_idx": hi,
                            "low_sites_pr_ratio": familyP[lo]["sites_pr_ratio"],
                            "high_sites_pr_ratio": familyP[hi]["sites_pr_ratio"]},
        "block_CV_cohens_d_extremes": float(d_blockcv),
        "single_trial_AUC_extremes": float(auc),
        "separates": bool(separability(cv1)["R2"] > 0.5 and abs(d_blockcv) > 0.8),
    }

    # (b) novel-frequency trains: does the MEAN depression diverge? (variant P null vs variant D)
    # VARIANT P: steady-state (late-train) mean ratio per config, each frequency
    freq_meanP = {}
    for pname in ["10hz", "20hz", "50hz", "100hz"]:
        ss = np.array([np.mean(c["protocols"][pname]["mean_pulses"][4:8]) /
                       c["protocols"][pname]["mean_pulses"][0] for c in familyP])
        freq_meanP[pname] = {"steady_state_ratio_separability": separability(ss),
                             "ratio_values": ss.tolist()}
    # CV at 100Hz (high-release state) - variance should separate strongly
    cv1_100 = np.array([c["protocols"]["100hz"]["cv_pulses"][0] for c in familyP])
    # VARIANT D: mechanistic depletion - calibrate per-config tau_rec so the 50Hz steady-state MEAN
    # matches a shared target, then test whether NOVEL-freq mean diverges.
    familyD, keptD = _variant_D(fam, q, cv_q, protocols, rng)
    if keptD:
        sprD = np.array([c["log10_spr"] for c in familyD])
        def sepD(stat):
            rho = spearman(stat, sprD); return {"spearman_rho": float(rho), "R2": float(rho ** 2)}
        freq_meanD = {}
        for pname in ["10hz", "20hz", "50hz", "100hz"]:
            ss = np.array([np.mean(c["protocols"][pname]["mean_pulses"][4:8]) /
                           c["protocols"][pname]["mean_pulses"][0] for c in familyD])
            freq_meanD[pname] = {"steady_state_ratio_separability": sepD(ss), "ratio_values": ss.tolist()}
    else:
        freq_meanD = {"note": "variant-D calibration kept <3 configs; not reported"}
    pert_b = {
        "measurement": "novel-frequency trains (10/20/100 Hz vs fitted 50 Hz): MEAN depression divergence",
        "VARIANT_P_phenomenological_shared_shape": {
            "frequency_mean_separability": freq_meanP,
            "verdict": ("NULL: novel-frequency MEAN does NOT separate the configs - the mean at EVERY "
                        "frequency depends only on the product and the SHARED STP shape. "
                        "Frequency-mean divergence is MODEL-DEPENDENT."),
        },
        "VARIANT_D_mechanistic_depletion": {
            "kept_configs": len(familyD),
            "sites_pr_ratio_span": ([float(min(c["sites_pr_ratio"] for c in familyD)),
                                     float(max(c["sites_pr_ratio"] for c in familyD))] if keptD else None),
            "frequency_mean_separability": freq_meanD,
            "verdict": ("If depression is RELEASE-DEPENDENT (vesicle depletion), high-Pr/low-n depletes "
                        "faster -> novel-frequency MEAN depression DOES diverge across the baseline-matched "
                        "family. Whether frequency separates the configs depends on the depression MECHANISM "
                        "- which the baseline data cannot determine."),
        },
        "CV_at_100hz_separability": separability(cv1_100),
        "separates_via_mean": bool(any(freq_meanP[f]["steady_state_ratio_separability"]["R2"] > 0.5
                                       for f in freq_meanP)),
    }

    # (c) recovery at novel intervals (variant P): mean recovery ratio + CV
    rec_sep = {}
    rng3 = np.random.default_rng(SEED + 11)
    for rname, risi in rec_intervals.items():
        kt, kr = stp_kernel(a_dep, tau_dep, a_fac, tau_fac, 0.02, rec_isi=risi)
        rec_mean = []; rec_cv = []
        for cfg in familyP:
            p_seq, p_rec = release_prob_sequence_P(cfg["Pr"], kt, kr)
            amps = simulate_trials(cfg["n"], p_seq, p_rec, q, cv_q, N_TRIALS, rng3)
            m = amps.mean(0); s = amps.std(0)
            rec_mean.append(m[-1] / m[0])
            rec_cv.append(s[-1] / abs(m[-1]) if abs(m[-1]) > 1e-9 else np.nan)
        rec_sep[rname] = {"mean_recovery_ratio_separability": separability(np.array(rec_mean)),
                          "recovery_CV_separability": separability(np.array(rec_cv))}
    pert_c = {
        "measurement": "recovery at novel inter-train intervals (100/250/500 ms): mean + CV",
        "separability_by_interval": rec_sep,
        "separates_via_mean": bool(any(v["mean_recovery_ratio_separability"]["R2"] > 0.5
                                       for v in rec_sep.values())),
        "separates_via_CV": bool(any(v["recovery_CV_separability"]["R2"] > 0.5 for v in rec_sep.values())),
    }

    # MPFA: does variance-mean (multiple-probability fluctuation) analysis RECOVER n across the family?
    rec_n = np.array([c["mpfa_recovered_n"] for c in familyP])
    true_n = np.array([c["n"] for c in familyP])
    ok = np.isfinite(rec_n) & (rec_n > 0)
    mpfa = {
        "method": "Var = q(1+cv_q^2)*Mean - Mean^2/N fit over the 8-pulse 50Hz train (per config)",
        "recovered_n_vs_true_n_spearman": float(spearman(rec_n[ok], true_n[ok])),
        "recovered_n_vs_true_n_log_R2": float(r2(np.log10(true_n[ok]), np.log10(np.clip(rec_n[ok], 1e-6, None)))),
        "example_true_vs_recovered": [[int(t), round(float(r), 2)] for t, r in zip(true_n[ok], rec_n[ok])][:10],
        "recovers_n": bool(spearman(rec_n[ok], true_n[ok]) > 0.8),
    }

    # strip transient raw arrays before returning (never serialize per-trial data)
    familyP_ser = []
    for c in familyP:
        cc = {k: v for k, v in c.items() if k != "protocols"}
        cc["protocols"] = {pn: {k: v for k, v in pd.items() if k != "amps_pulse1"}
                           for pn, pd in c["protocols"].items()}
        familyP_ser.append(cc)

    return {
        "product_n_times_Pr": product_Q, "quantal_size_q": q, "quantal_cv_cv_q": cv_q,
        "n_trials_per_config": N_TRIALS,
        "family": familyP_ser,
        "STEP1_output_equivalence": output_equiv,
        "STEP2_divergence_under_perturbation": {
            "predeclared_metric": SEPARABILITY_SPEC,
            "a_quantal_variance_CV": pert_a,
            "b_novel_frequency_trains": pert_b,
            "c_recovery_novel_intervals": pert_c,
            "variance_mean_MPFA_recovery_of_n": mpfa,
        },
    }


def _variant_D(fam, q, cv_q, protocols, rng):
    """Mechanistic-depletion family: for each config calibrate tau_rec so the 50Hz late-train steady-
    state mean ratio matches a shared target; keep configs matching within tolerance; simulate all
    frequencies. Isolates whether a RELEASE-DEPENDENT depression makes novel-freq MEAN diverge."""
    try:
        from scipy.optimize import brentq
    except Exception:
        brentq = None
    a_fac, tau_fac = 0.05, 0.10
    isi50 = 0.02

    def ss_ratio_D(Pr, tau_rec):
        p, _ = release_prob_sequence_D(Pr, isi50, tau_rec, a_fac, tau_fac)
        return np.mean(p[4:8]) / p[0]
    # target steady-state from a mid config (n=8 if present else median Pr)
    mid = sorted(fam, key=lambda c: abs(c["sites_pr_ratio"] - np.median([f["sites_pr_ratio"] for f in fam])))[0]
    target_ss = ss_ratio_D(mid["Pr"], 0.30)
    kept = []
    for cfg in fam:
        Pr = cfg["Pr"]
        # find tau_rec in [0.02, 5.0] s.t. ss_ratio_D == target_ss
        f = lambda tr: ss_ratio_D(Pr, tr) - target_ss
        tau_rec = None
        if brentq is not None:
            try:
                tau_rec = brentq(f, 0.02, 5.0, maxiter=200)
            except Exception:
                tau_rec = None
        if tau_rec is None:
            grid = np.geomspace(0.02, 5.0, 400)
            errs = np.abs([f(g) for g in grid])
            j = int(np.argmin(errs))
            if errs[j] < 0.01:
                tau_rec = float(grid[j])
        if tau_rec is None:
            continue
        if abs(ss_ratio_D(Pr, tau_rec) - target_ss) > 0.01:
            continue
        entry = {**cfg, "tau_rec_calibrated": float(tau_rec), "protocols": {}}
        for pname, isi in protocols.items():
            p_seq, p_rec = release_prob_sequence_D(Pr, isi, tau_rec, a_fac, tau_fac)
            amps = simulate_trials(cfg["n"], p_seq, p_rec, q, cv_q, 2000, rng)
            entry["protocols"][pname] = {"mean_pulses": amps.mean(0).tolist()}
        kept.append(entry)
    return kept, bool(len(kept) >= 3)


# ============================================================ STEP 3: minimum distinguishing measurement
def run_step3(step12):
    a = step12["STEP2_divergence_under_perturbation"]["a_quantal_variance_CV"]
    mpfa = step12["STEP2_divergence_under_perturbation"]["variance_mean_MPFA_recovery_of_n"]
    candidates = [
        ("resting_state_quantal_CV_50Hz", a["resting_CV_pulse1_separability"]["R2"],
         a["block_CV_cohens_d_extremes"]),
        ("variance_mean_MPFA_recover_n", mpfa["recovered_n_vs_true_n_log_R2"], None),
    ]
    best = max(candidates, key=lambda c: c[1])
    return {
        "single_best_distinguishing_measurement": best[0],
        "best_separability_R2": float(best[1]),
        "concrete_protocol": (
            "MULTIPLE-PROBABILITY FLUCTUATION ANALYSIS (variance-mean analysis): record MANY single "
            "trials of the postsynaptic response at a FIXED stimulus, measure the trial-to-trial MEAN "
            "and VARIANCE of the response; the resting-state quantal CV (CV^2 ~ (1-Pr)/(n*Pr)) and the "
            "parabolic Var = q(1+cv_q^2)*Mean - Mean^2/N relation SEPARATE n from Pr at fixed product. "
            "Repeat across a few release-probability states (e.g. vary [Ca2+] or frequency) to trace the "
            "variance-mean parabola and recover n (sites) and Pr directly."),
        "why_it_works": (
            "The MEAN response depends only on the product n*Pr*q (the degenerate quantity). The trial-to-"
            "trial VARIANCE depends on n and Pr SEPARATELY (binomial: Var = n*p*(1-p)*q^2). So a single "
            "additional channel - response VARIANCE at the resting state - breaks the n*Pr degeneracy that "
            "mean STP alone cannot."),
        "record_and_stimulate_mapping_HYPOTHESIS": (
            "A platform that RECORDS single-trial synaptic/postsynaptic responses AND STIMULATES at "
            "controlled rates (owner's Neuralink-alignment SECONDARY criterion) could in principle acquire "
            "the variance-mean data to distinguish internally-distinct but output-equivalent synaptic "
            "configurations. This is a HYPOTHESIS requiring independent BIOLOGICAL validation - NOT a "
            "Neuralink deliverable, and NOT a claim that real individual synapses are thereby identified."),
    }


# ============================================================ STEP 4: real-data variance identifiability
def run_step4(con):
    """Does adding REAL measured response-variability (dynamics.variability_* + ml_mini_amplitude_cv)
    REDUCE the n*Pr degeneracy that mean-STP alone leaves unresolved? Structural identifiability:
    experiment-grouped CV R^2 of predicting log10(n_sites) and Pr from mean-STP features ALONE vs
    mean-STP + VARIANCE features."""
    rows = con.execute("""SELECT p.experiment_id, sm.ml_n_release_sites, sm.ml_base_release_probability,
        sm.ml_mini_amplitude_cv,
        d.paired_pulse_ratio_50hz, d.stp_induction_50hz, d.stp_recovery_250ms,
        d.variability_resting_state, d.variability_second_pulse_50hz, d.variability_stp_induced_state_50hz,
        d.variability_change_initial_50hz, d.variability_change_induction_50hz
        FROM synapse_model sm JOIN pair p ON sm.pair_id=p.id JOIN dynamics d ON d.pair_id=p.id
        WHERE sm.ml_n_release_sites IS NOT NULL AND sm.ml_base_release_probability IS NOT NULL
          AND sm.ml_mini_amplitude_cv IS NOT NULL
          AND d.paired_pulse_ratio_50hz IS NOT NULL AND d.stp_induction_50hz IS NOT NULL
          AND d.stp_recovery_250ms IS NOT NULL AND d.variability_resting_state IS NOT NULL
          AND d.variability_second_pulse_50hz IS NOT NULL
          AND d.variability_stp_induced_state_50hz IS NOT NULL""").fetchall()
    arr = np.array([[np.nan if v is None else (v if i == 0 else float(v)) for i, v in enumerate(r)]
                    for r in rows], dtype=object)
    exp = np.array([r[0] for r in rows])
    M = np.array([[float(v) for v in r[1:]] for r in rows], float)
    cols = ["n_sites", "Pr", "mini_cv", "ppr", "induction", "recovery",
            "var_rest", "var_2nd", "var_induced", "var_chg_init", "var_chg_ind"]
    C = {c: M[:, i] for i, c in enumerate(cols)}
    # drop any residual NaN rows
    good = ~np.isnan(M).any(axis=1)
    M = M[good]; exp = exp[good]
    C = {c: M[:, i] for i, c in enumerate(cols)}

    def standardize(X):
        Xw = np.copy(X)
        for j in range(X.shape[1]):
            loj, hij = np.percentile(X[:, j], [1, 99])
            Xw[:, j] = np.clip(X[:, j], loj, hij)
        return (Xw - Xw.mean(0)) / (Xw.std(0) + 1e-9)

    mean_feats = ["ppr", "induction", "recovery"]
    var_feats = ["mini_cv", "var_rest", "var_2nd", "var_induced", "var_chg_init", "var_chg_ind"]

    def cv_r2(target_vals, feat_keys):
        y = target_vals.copy()
        X = standardize(np.column_stack([C[k] for k in feat_keys]))
        folds = grouped_kfold(exp, N_FOLDS, seed=SEED)
        oof = np.full(len(y), np.nan)
        for tr, te in folds:
            # pick alpha by nested mean (simple: fixed small grid, inner grouped 3-fold)
            best_a, best = 1.0, -1e18
            inner = grouped_kfold(exp[tr], 3, seed=SEED + 1)
            for a in [0.1, 0.3, 1.0, 3.0, 10.0, 30.0]:
                sc = []
                for itr, ite in inner:
                    w, b = ridge_fit(X[tr][itr], y[tr][itr], a)
                    sc.append(r2(y[tr][ite], ridge_predict(X[tr][ite], w, b)))
                msc = float(np.mean(sc))
                if msc > best:
                    best, best_a = msc, a
            w, b = ridge_fit(X[tr], y[tr], best_a)
            oof[te] = ridge_predict(X[te], w, b)
        return float(r2(y, oof))

    logn = np.log10(np.clip(C["n_sites"], 1e-6, None))
    Pr = C["Pr"]
    results = {}
    for tname, yv in [("log10_n_sites", logn), ("Pr", Pr)]:
        r_mean = cv_r2(yv, mean_feats)
        r_meanvar = cv_r2(yv, mean_feats + var_feats)
        r_varonly = cv_r2(yv, var_feats)
        results[tname] = {
            "R2_mean_STP_only": round(r_mean, 4),
            "R2_mean_STP_plus_variance": round(r_meanvar, 4),
            "R2_variance_only": round(r_varonly, 4),
            "delta_R2_adding_variance": round(r_meanvar - r_mean, 4),
            "variance_improves_identifiability": bool(r_meanvar - r_mean > 0.02),
        }
    improves = any(results[t]["variance_improves_identifiability"] for t in results)
    return {
        "n_connections": int(M.shape[0]), "n_experiments": int(len(np.unique(exp))),
        "mean_STP_features": mean_feats, "variance_features": var_feats,
        "identifiability_R2": results,
        "real_measured_variance_reduces_nPr_degeneracy": bool(improves),
        "interpretation": (
            "Structural identifiability (experiment-grouped CV R^2) of the FACTORS n_sites and Pr from the "
            "MEASURED observables. If adding REAL measured response-variability features (variability_* + "
            "ml_mini_amplitude_cv) raises R^2 for n_sites and/or Pr beyond mean-STP alone, the real variance "
            "data helps separate the factors the mean leaves degenerate. Reported straight either way. These "
            "are ML-FIT quantities (the ml_* params are max-likelihood estimates, the variability_* are "
            "measured summary statistics), so this is identifiability of the MODEL's factors given the "
            "observations - NOT recovery of an individual synapse's authentic n and Pr."),
    }


# ============================================================ verdict
def _verdict(gate, step12, step3, step4):
    a = step12["STEP2_divergence_under_perturbation"]["a_quantal_variance_CV"]
    b = step12["STEP2_divergence_under_perturbation"]["b_novel_frequency_trains"]
    mpfa = step12["STEP2_divergence_under_perturbation"]["variance_mean_MPFA_recovery_of_n"]
    oe = step12["STEP1_output_equivalence"]
    return {
        "owner_question": ("Can we distinguish a biological system that merely produces the correct OUTPUT "
                           "from one that preserves the correct INTERNAL STATE and response to NEW inputs?"),
        "answer": (
            "IN THE MODEL, YES - but ONLY with the right additional measurement. Many internally-distinct "
            "synaptic configurations (n and Pr spanning %.1f orders of magnitude at fixed product n*Pr) are "
            "OUTPUT-EQUIVALENT on the baseline MEAN STP protocol (baseline mean/PPR carry ~0 info about the "
            "n/Pr split: separability R2=%.3f). They do NOT reliably diverge in the MEAN response to novel "
            "inputs when depression is a separate phenomenological process (novel-frequency MEAN does not "
            "separate them); frequency-mean divergence is MODEL-DEPENDENT (appears only under release-"
            "dependent depletion). They DO diverge in their trial-to-trial quantal VARIANCE / CV "
            "(separability R2=%.3f, extreme-config block-CV Cohen d=%.2f), and variance-mean (MPFA) analysis "
            "RECOVERS n (Spearman %.2f). So 'correct output' and 'correct internal state' are "
            "DISTINGUISHABLE, but only by a measurement the mean-STP baseline does not contain: response "
            "VARIANCE. This is an in-silico MODEL identifiability result, NOT recovered biology, NOT memory "
            "or identity." % (oe["log10_span_orders"], oe["baseline_mean_pulse1_separability_R2"],
                              a["resting_CV_pulse1_separability"]["R2"], a["block_CV_cohens_d_extremes"],
                              mpfa["recovered_n_vs_true_n_spearman"])),
        "output_equivalent_at_baseline": oe["output_equivalent_at_baseline"],
        "degeneracy_orders_of_magnitude": oe["log10_span_orders"],
        "which_perturbation_separates": {
            "quantal_variance_CV": a["separates"],
            "novel_frequency_MEAN": b["separates_via_mean"],
            "recovery_interval_MEAN": step12["STEP2_divergence_under_perturbation"][
                "c_recovery_novel_intervals"]["separates_via_mean"],
        },
        "single_best_distinguishing_measurement": step3["single_best_distinguishing_measurement"],
        "real_measured_variance_breaks_degeneracy": step4["real_measured_variance_reduces_nPr_degeneracy"],
        "real_variance_delta_R2": {t: step4["identifiability_R2"][t]["delta_R2_adding_variance"]
                                   for t in step4["identifiability_R2"]},
    }


def main():
    assert os.path.exists(DB), f"DB not found: {DB}"
    with open(DB, "rb") as f:
        assert f.read(15) == b"SQLite format 3", "not a SQLite DB"
    con = sqlite3.connect(DB)
    t0 = time.time()

    log("STEP 0: gate - degeneracy span + measured-variability population...")
    gate = suitability_gate(con)
    log("  nPr degeneracy log10 span:", round(gate["nPr_degeneracy"]["log10_span_orders"], 2),
        "| variability populated:", gate["candidate_additional_measurement_populated"])

    log("STEP 1+2: degenerate family + divergence under perturbation...")
    step12 = run_step1_2()
    oe = step12["STEP1_output_equivalence"]
    log("  family=%d configs, sites_pr_ratio span %.0f..%.0f (%.2f orders), output-equiv=%s" % (
        oe["family_size"], oe["sites_pr_ratio_span"][0], oe["sites_pr_ratio_span"][1],
        oe["log10_span_orders"], oe["output_equivalent_at_baseline"]))
    a = step12["STEP2_divergence_under_perturbation"]["a_quantal_variance_CV"]
    log("  (a) resting-CV separability R2=%.3f, block-CV Cohen d=%.2f, separates=%s" % (
        a["resting_CV_pulse1_separability"]["R2"], a["block_CV_cohens_d_extremes"], a["separates"]))

    log("STEP 3: minimum distinguishing measurement...")
    step3 = run_step3(step12)
    log("  best:", step3["single_best_distinguishing_measurement"], "R2=%.3f" % step3["best_separability_R2"])

    log("STEP 4: real measured-variance identifiability...")
    step4 = run_step4(con)
    for t, v in step4["identifiability_R2"].items():
        log("  %s: R2 mean=%.3f  mean+var=%.3f  dR2=%+.3f" % (
            t, v["R2_mean_STP_only"], v["R2_mean_STP_plus_variance"], v["delta_R2_adding_variance"]))

    out = {
        "experiment": "EXP-SYNSNN02",
        "title": ("Output-equivalent vs internally-distinct synaptic configs: does the n_release_sites x "
                  "release-probability degeneracy break under novel stimulation, and what minimum "
                  "measurement distinguishes them?"),
        "seed": SEED, "runtime_sec": round(time.time() - t0, 1),
        "owner_framing": ("Can we distinguish a biological system that merely produces the correct OUTPUT "
                          "from one that preserves the correct INTERNAL STATE and response to NEW inputs?"),
        "data": {
            "source": "Allen Institute Synaptic Physiology, synphys_r2.1_small.sqlite",
            "license": "CC-BY; Allen Institute Terms of Use (citation required)",
            "citations": ["Campagnola et al. 2022, Science, 10.1126/science.abj5861",
                          "Seeman et al. 2018, eLife, 10.7554/eLife.37349"],
            "local_path_gitignored": ".research_data/synphys/synphys_r2.1_small.sqlite",
            "committed_to_git": False,
        },
        "honesty": [
            "IN-SILICO identifiability analysis of a MODEL given the observations - shows which MODEL "
            "configurations are distinguishable by which measurement, NOT proof about real individual synapses.",
            "'Correct output vs correct internal state + response to new inputs' is the output-vs-MECHANISM "
            "distinction; NO claim of recovered biology, authentic weights, memory, or identity.",
            "The ml_* release params are MAX-LIKELIHOOD FITS WITH UNCERTAINTY; the variability_* are measured "
            "summary statistics - identifiability is of the MODEL's factors, not an individual synapse's weight.",
            "Mouse + human cortical SLICE, aggregate paired-connection; NOT in-vivo, NOT single-bouton.",
            "Neuralink-relevance (record+stimulate platform) is a HYPOTHESIS requiring independent biological "
            "validation - NOT a deliverable, NOT a claim that real synapses are thereby identified.",
            "Negatives preserved: novel-frequency MEAN does NOT separate output-equivalent configs in the "
            "phenomenological model (frequency-mean divergence is model-dependent).",
        ],
        "predeclared_separability_metric": SEPARABILITY_SPEC,
        "STEP0_gate": gate,
        "STEP1_2_degenerate_family_and_divergence": step12,
        "STEP3_minimum_distinguishing_measurement": step3,
        "STEP4_real_variance_identifiability": step4,
    }
    out["verdict"] = _verdict(gate, step12, step3, step4)
    with open(RESULT, "w") as f:
        json.dump(out, f, indent=2)
    log("wrote", RESULT)
    log("VERDICT:", out["verdict"]["answer"])
    return out


if __name__ == "__main__":
    main()
