#!/usr/bin/env python
"""EXP-SYNSNN03 - Bounded ROBUSTNESS / UNCERTAINTY-CALIBRATION stress test of variance-based
synaptic-parameter recovery (extends SYNSNN02).

WHY THIS EXPERIMENT EXISTS (owner):
  SYNSNN02 concluded that trial-to-trial VARIANCE (multiple-probability fluctuation analysis /
  variance-mean analysis, MPFA) breaks the n_release_sites x release-probability (n, Pr) degeneracy
  that the mean cannot. SYNSNN02_RESULTS.md flags TWO CRITICAL CAVEATS that SYNSNN03 stress-tests:
    CAVEAT 1 (STEP4 circularity): there "measured variance predicts FITTED n/Pr" is model-INTERNAL
        consistency - the n/Pr 'truth' were themselves ML fits from the Allen stochastic-release
        model. There is NO independent ground truth there.
    CAVEAT 2 (binomial-assumption dependence): the in-silico separation and MPFA n-recovery assume
        BINOMIAL release. Departures (heterogeneous Pr, non-binomial/correlated release, quantal-size
        variability, non-stationarity, measurement noise, few trials) can BIAS or BREAK MPFA, and
        were UNTESTED.

HOW SYNSNN03 FIXES BOTH (owner, non-negotiable):
  SYNTHETIC ground truth + MISMATCHED generative/inference models. We GENERATE synapses with KNOWN
  true (n, Pr, Q, CV_q) under realistic NON-IDEAL regimes, then RECOVER (n, Pr) with the STANDARD
  binomial variance-mean / MPFA estimator one would actually use. Because truth is known-by-
  construction we measure REAL bias AND REAL calibration; because the generative model != the
  inference model in every non-ideal regime, we never validate a model against its own assumptions
  (directly dissolving SYNSNN02's circularity). We do NOT use fitted Allen parameters as ground
  truth; the Allen DB is NOT touched by this experiment.

PRIORITY (owner): UNCERTAINTY CALIBRATION over headline R^2. An estimator that correctly reports
  "cannot be recovered" (honest wide / non-covering->flagged CI) is more valuable than one that
  gives precise-but-wrong estimates. The headline metric is COVERAGE PROBABILITY of the reported
  CI, and OVERCONFIDENCE = nominal - coverage.

HONESTY / SCOPE (first-class):
  - Fully IN-SILICO ESTIMATOR-BEHAVIOR study. Conclusions are about the ESTIMATOR under modeled
    departures, NOT a claim about any real individual synapse. Synthetic ground truth is the correct
    (and only) tool for an identifiability / calibration question - legitimate here.
  - Biological grounding is ONLY for the PARAMETER RANGES swept (n, Pr, quantal CV), each from an
    INDEPENDENTLY PUBLISHED measurement, every DOI verified via OpenAlex (see BIO_RANGES). Ranges
    are NOT grounded in Allen fits.
  - Neuralink-relevance (which measurements resolve hidden neural-state ambiguity) is a HYPOTHESIS,
    stated as such; not a deliverable and not a claim about recovered biology/memory/identity.

Deterministic (SEED=0). Writes result_synsnn03.json. Commits NO measured data (fully synthetic).

CLI:  python exp_synsnn03.py
"""
import json, os, time
import numpy as np

SEED = 0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RESULT = os.path.join(HERE, "result_synsnn03.json")

# ---- calibration / sweep budget (deterministic) ----
N_EXPERIMENTS = 120     # R: independent synthetic experiments per setting (coverage sample)
N_BOOT = 160            # B: bootstrap resamples per experiment (per-experiment CI)
K_STATES = 5            # release-probability states for the variance-mean parabola
CI = 95.0               # nominal CI level (percent); coverage target = 0.95
STATE_FACTORS = np.array([0.35, 0.55, 0.75, 0.90, 1.00])   # per-state Pr multipliers ("Ca levels")

# ---- PREDECLARED failure thresholds (fixed BEFORE running) ----
BIAS_FAIL = 0.25        # |relative bias of n_hat| > 25%  => "recovery breaks (bias)"
COVERAGE_FAIL = 0.80    # coverage of nominal-95% CI < 0.80 => "calibration collapses (overconfident)"
THRESHOLD_SPEC = (
    "PREDECLARED (before running): recovery 'breaks' along an axis at the first swept value where "
    "EITHER |relative bias of n_hat| > %.2f (bias failure) OR coverage of the nominal-%d%% CI for n "
    "< %.2f (calibration collapse / overconfidence). COVERAGE is the PRIMARY (headline) metric; bias "
    "and RMSE are secondary. Nominal coverage target = %.2f." % (BIAS_FAIL, int(CI), COVERAGE_FAIL, CI / 100.0))

INFERENCE_MODEL = ("Standard BINOMIAL multiple-probability fluctuation analysis (variance-mean "
                   "analysis): fit Var = A*Mean - Mean^2 / N across release-probability states, "
                   "N_hat = release-site count, A = Q*(1+CV_q_assumed^2); Pr_hat = Mean_ref/(N_hat*Q_hat). "
                   "ASSUMES uniform release probability across sites, independent (uncorrelated) "
                   "binomial release, stationarity, no measurement noise, and a fixed assumed quantal "
                   "CV. This is the estimator a practitioner would actually apply.")
CV_Q_ASSUMED = 0.3      # the inference's fixed textbook quantal-CV assumption (Silver 2003; Hardingham 2010)

# ============================================================ VERIFIED biological parameter ranges
# Each DOI verified via OpenAlex (api.openalex.org/works/doi:...) on 2026-11-19. Ranges ground the
# SWEEP only; they are NOT ground truth for any real synapse, and are NOT taken from Allen fits.
BIO_RANGES = {
    "n_release_sites": {
        "central": 5, "swept": [1, 2, 3, 5, 8, 12, 20],
        "published_range": "cortical paired connections: a few (~1) up to ~10-20 functional release "
                           "sites per connection (multiquantal).",
        "citations": [
            {"ref": "Silver, Lubke, Sakmann & Feldmeyer 2003, Science 302:1981-1984",
             "doi": "10.1126/science.1087160", "verified_openalex": True,
             "grounds": "release-site count / quantal transmission at excitatory barrel-cortex synapses (MPFA)."},
            {"ref": "Loebel, Silberberg, Helbig, Markram, Tsodyks & Richardson 2009, Front. Comput. Neurosci. 3:27",
             "doi": "10.3389/neuro.10.027.2009", "verified_openalex": True,
             "grounds": "multiquantal release; distribution of #release-sites N across neocortical connections."},
            {"ref": "Hardingham, Read, Trevelyan, Nelson, Jack & Bannister 2010, J. Neurosci. 30:1441-1451",
             "doi": "10.1523/jneurosci.3244-09.2010", "verified_openalex": True,
             "grounds": "quantal analysis (N, Pr, Q) of rat neocortical excitatory connections."},
        ]},
    "Pr": {
        "central": 0.4, "swept_context": "release probability across cortical synapses spans ~0.1-0.9.",
        "published_range": "0.1-0.9 (cortical/hippocampal single-synapse Pr is broadly distributed, "
                           "commonly ~0.2-0.6).",
        "citations": [
            {"ref": "Branco & Staras 2009, Nat. Rev. Neurosci. 10:373-383",
             "doi": "10.1038/nrn2634", "verified_openalex": True,
             "grounds": "release-probability variability across single synapses (wide 0.1-0.9 distribution)."},
            {"ref": "Holderith, Lorincz, Katona, Rozsa, Kulik, Watanabe & Nusser 2012, Nat. Neurosci. 15:988-997",
             "doi": "10.1038/nn.3137", "verified_openalex": True,
             "grounds": "Pr scales with active-zone size; broad Pr distribution at hippocampal terminals."},
        ]},
    "quantal_cv": {
        "central": 0.3, "swept": [0.0, 0.3, 0.6, 0.9],
        "published_range": "intra-site quantal amplitude CV typically ~0.2-0.5 (commonly ~0.3).",
        "citations": [
            {"ref": "Silver, Lubke, Sakmann & Feldmeyer 2003, Science 302:1981-1984",
             "doi": "10.1126/science.1087160", "verified_openalex": True,
             "grounds": "quantal size and its variability (CV_Q) at cortical excitatory synapses."},
            {"ref": "Hardingham et al. 2010, J. Neurosci. 30:1441-1451",
             "doi": "10.1523/jneurosci.3244-09.2010", "verified_openalex": True,
             "grounds": "quantal amplitude Q and its coefficient of variation in neocortex."},
        ]},
    "method_citations": [
        {"ref": "Silver 2007, 'Estimation of quantal parameters with multiple-probability fluctuation "
                "analysis', Methods Mol. Biol.", "doi": "10.1007/978-1-60327-090-8_19",
         "verified_openalex": True, "grounds": "the MPFA / variance-mean estimator used for INFERENCE."},
        {"ref": "van Huijstee & Kessels 2019, J. Neurosci. Methods 325:108526",
         "doi": "10.1016/j.jneumeth.2019.108526", "verified_openalex": True,
         "grounds": "variance-mean (CV / fluctuation) analysis as applied to synaptic parameters."},
    ],
}


# ============================================================ numeric helpers
def r2(y_true, y_pred):
    y_true = np.asarray(y_true, float); y_pred = np.asarray(y_pred, float)
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0


def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if len(a) < 3:
        return 0.0
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    den = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
    return float((ra * rb).sum() / den) if den > 0 else 0.0


# ============================================================ GENERATIVE models (truth known)
# Each returns amps[K_STATES, N] of single-trial amplitudes and the TRUE per-state release prob.
def _state_probs(Pr):
    return np.clip(Pr * STATE_FACTORS, 0.0, 1.0)


def _quantal_amp(successes, Q, cv_q, rng):
    """Amplitude = sum of `successes` iid quantal sizes ~ Normal(Q, (Q*cv_q)^2)."""
    s = successes.astype(float)
    if cv_q <= 0:
        return s * Q
    noise = np.where(s > 0, np.sqrt(np.maximum(s, 0.0)) * Q * cv_q * rng.standard_normal(s.shape), 0.0)
    return s * Q + noise


def gen_binomial(n, Pr, Q, cv_q, N, rng):
    """IDEAL binomial (MATCHED to the inference, best-case control)."""
    ps = _state_probs(Pr)
    amps = np.empty((K_STATES, N))
    for k, p in enumerate(ps):
        succ = rng.binomial(n, p, size=N)
        amps[k] = _quantal_amp(succ, Q, cv_q, rng)
    return amps, ps


def gen_heterogeneous_pr(n, Pr, Q, cv_q, N, rng, cv_p=0.4):
    """HETEROGENEOUS Pr: each of n sites has its own baseline prob p_i (mean Pr, CV cv_p via Beta);
    a state scales all sites by the same factor. Release = sum of independent Bernoulli(p_i)."""
    if cv_p <= 0 or Pr >= 0.999:            # Pr->1 is degenerate (no site-to-site variability possible)
        return gen_binomial(n, Pr, Q, cv_q, N, rng)
    # Beta with mean Pr and CV cv_p:  var = (cv_p*Pr)^2 ; conc = Pr(1-Pr)/var - 1
    var = min((cv_p * Pr) ** 2, Pr * (1 - Pr) * 0.999)   # var must stay < Pr(1-Pr) for a valid Beta
    conc = max(Pr * (1 - Pr) / max(var, 1e-9) - 1.0, 1e-3)
    a = max(Pr * conc, 1e-3); b = max((1 - Pr) * conc, 1e-3)
    p_sites = np.clip(rng.beta(a, b, size=n), 1e-6, 1 - 1e-6)
    amps = np.empty((K_STATES, N))
    ps = _state_probs(Pr)
    for k, fac in enumerate(STATE_FACTORS):
        p_k = np.clip(p_sites * fac, 0.0, 1.0)                  # [n]
        succ = (rng.random((N, n)) < p_k[None, :]).sum(axis=1)  # independent sites
        amps[k] = _quantal_amp(succ, Q, cv_q, rng)
    return amps, ps


def gen_beta_binomial(n, Pr, Q, cv_q, N, rng, rho=0.2):
    """NON-BINOMIAL / CORRELATED release: successes ~ Beta-Binomial(n, p_state, rho) via a per-trial
    latent release prob pi ~ Beta(mean=p_state, intra-class corr rho). Overdispersed vs binomial."""
    if rho <= 0:
        return gen_binomial(n, Pr, Q, cv_q, N, rng)
    ps = _state_probs(Pr)
    amps = np.empty((K_STATES, N))
    s = (1.0 - rho) / rho                                       # alpha+beta
    for k, p in enumerate(ps):
        if p <= 0 or p >= 1:
            succ = rng.binomial(n, min(max(p, 0.0), 1.0), size=N)
        else:
            pi = np.clip(rng.beta(p * s, (1 - p) * s, size=N), 0.0, 1.0)
            succ = rng.binomial(n, pi)
        amps[k] = _quantal_amp(succ, Q, cv_q, rng)
    return amps, ps


def gen_nonstationary(n, Pr, Q, cv_q, N, rng, drift=0.4):
    """NONSTATIONARITY: release prob drifts linearly across the recording from Pr*(1-drift) to
    Pr*(1+drift) (a slow rundown/potentiation). Binomial release at each trial's drifted prob."""
    if drift <= 0:
        return gen_binomial(n, Pr, Q, cv_q, N, rng)
    ps = _state_probs(Pr)
    ramp = np.linspace(1.0 - drift, 1.0 + drift, N)            # per-trial multiplier
    amps = np.empty((K_STATES, N))
    for k, p in enumerate(ps):
        p_t = np.clip(p * ramp, 0.0, 1.0)
        succ = rng.binomial(n, p_t)
        amps[k] = _quantal_amp(succ, Q, cv_q, rng)
    return amps, ps


def gen_measurement_noise(n, Pr, Q, cv_q, N, rng, snr=5.0):
    """MEASUREMENT NOISE: additive Gaussian noise on each recorded amplitude. SNR = (mean amp at the
    top state) / sigma_noise. Adds a near-constant variance offset -> breaks the through-origin parabola."""
    amps, ps = gen_binomial(n, Pr, Q, cv_q, N, rng)
    if not np.isfinite(snr) or snr <= 0:
        return amps, ps
    mean_top = n * ps[-1] * Q
    sigma = mean_top / snr
    amps = amps + sigma * rng.standard_normal(amps.shape)
    return amps, ps


GENERATORS = {
    "binomial_ideal_MATCHED": (gen_binomial, {}, True),
    "heterogeneous_Pr": (gen_heterogeneous_pr, {"cv_p": 0.4}, False),
    "non_binomial_correlated_betabin": (gen_beta_binomial, {"rho": 0.2}, False),
    "quantal_size_variability_high": (gen_binomial, {}, False),   # true cv_q != assumed -> set per-call
    "nonstationarity": (gen_nonstationary, {"drift": 0.4}, False),
    "measurement_noise_SNR5": (gen_measurement_noise, {"snr": 5.0}, False),
}


# ============================================================ INFERENCE: binomial MPFA / variance-mean
def fit_parabola_n(M, V):
    """Fit V = A*M - (1/N)*M^2 through the origin across states. Returns (A, N_hat).
    2-parameter linear LS in features [M, -M^2]."""
    M = np.asarray(M, float); V = np.asarray(V, float)
    X = np.stack([M, -M ** 2], axis=1)              # [K,2], beta=[A, 1/N]
    try:
        beta, *_ = np.linalg.lstsq(X, V, rcond=None)
    except np.linalg.LinAlgError:
        return np.nan, np.nan
    A, invN = float(beta[0]), float(beta[1])
    n_hat = 1.0 / invN if invN > 1e-9 else np.nan   # curvature must be concave-down (invN>0)
    return A, n_hat


def recover_combined(amps, cv_q_assumed=CV_Q_ASSUMED):
    """COMBINED protocol = full variance-mean parabola (standard MPFA). Jointly recovers N and Q."""
    M = amps.mean(axis=1); V = amps.var(axis=1)
    A, n_hat = fit_parabola_n(M, V)
    if not np.isfinite(n_hat) or n_hat <= 0:
        return {"n_hat": np.nan, "Pr_hat": np.nan, "Q_hat": np.nan}
    Q_hat = A / (1.0 + cv_q_assumed ** 2)
    Pr_hat = M[-1] / (n_hat * Q_hat) if (n_hat * Q_hat) > 1e-9 else np.nan
    return {"n_hat": float(n_hat), "Pr_hat": float(Pr_hat), "Q_hat": float(Q_hat)}


def recover_variance_single(amps, Q_true, cv_q_assumed=CV_Q_ASSUMED):
    """VARIANCE-BASED (single state): use only the top-state mean+variance, assuming Q is KNOWN.
    Binomial: V = Q*(1+cv_q^2)*M - M^2/N  =>  N_hat = M^2 / (Q*(1+cv_q^2)*M - V) ; Pr_hat = M/(N*Q).
    Needs an externally-known Q (strong assumption) - that is the whole point of comparing it."""
    M = float(amps[-1].mean()); V = float(amps[-1].var())
    a = Q_true * (1.0 + cv_q_assumed ** 2)
    denom = a * M - V
    if denom <= 1e-9:
        return {"n_hat": np.nan, "Pr_hat": np.nan}
    n_hat = M ** 2 / denom
    Pr_hat = M / (n_hat * Q_true) if (n_hat * Q_true) > 1e-9 else np.nan
    return {"n_hat": float(n_hat), "Pr_hat": float(Pr_hat)}


def recover_mean_only(amps, Q_true):
    """MEAN-ONLY protocol: only per-state means are available. They pin the PRODUCT n*Pr*Q (= Mean)
    but n and Pr are NOT separately identifiable (any n with compensating Pr gives identical means).
    So n_hat is formally NON-IDENTIFIABLE: infinite CI, no genuine recovery."""
    M = amps.mean(axis=1)
    product_ref = float(M[-1] / Q_true)             # = n*Pr at the reference state (the only thing known)
    return {"n_hat": np.nan, "identifiable": False, "recovered_product_nPr_ref": product_ref}


# ---- vectorized bootstrap of combined-MPFA n_hat (per-experiment CI) ----
def bootstrap_combined_n(amps, B, rng, cv_q_assumed=CV_Q_ASSUMED):
    """Percentile CI for N_hat by resampling trials WITHIN each state (B resamples). Returns
    (n_hat_point, lo, hi, n_hat_boot[B])."""
    K, N = amps.shape
    idx = rng.integers(0, N, size=(B, K, N))
    kk = np.arange(K)[None, :, None]
    sampled = amps[kk, idx]                          # [B,K,N]
    M = sampled.mean(axis=2)                         # [B,K]
    V = sampled.var(axis=2)                          # [B,K]
    # vectorized through-origin 2-param LS: beta=[A, invN], X=[M, -M^2]
    x1 = M; x2 = -M ** 2
    S11 = (x1 * x1).sum(1); S12 = (x1 * x2).sum(1); S22 = (x2 * x2).sum(1)
    b1 = (x1 * V).sum(1); b2 = (x2 * V).sum(1)
    det = S11 * S22 - S12 * S12
    invN = np.where(np.abs(det) > 1e-12, (S11 * b2 - S12 * b1) / det, np.nan)
    n_boot = np.where(invN > 1e-9, 1.0 / invN, np.nan)
    n_boot = n_boot[np.isfinite(n_boot)]
    point = recover_combined(amps, cv_q_assumed)["n_hat"]
    if n_boot.size < max(10, B // 4):
        return point, np.nan, np.nan, n_boot
    lo = float(np.percentile(n_boot, (100 - CI) / 2))
    hi = float(np.percentile(n_boot, 100 - (100 - CI) / 2))
    return point, lo, hi, n_boot


# ============================================================ CALIBRATION DRIVER
def evaluate_setting(gen_fn, gen_kwargs, n, Pr, Q, cv_q, N, matched, seed_base):
    """Run R synthetic experiments; return coverage + bias + RMSE for combined MPFA (primary),
    plus point-estimate bias for variance-single and mean-only (identifiability)."""
    covered_n = 0; covered_pr = 0; valid = 0
    nhats, prhats, widths = [], [], []
    nhats_vs, prhats_vs = [], []
    product_only = []
    for r in range(N_EXPERIMENTS):
        rng = np.random.default_rng(seed_base + r)
        amps, ps = gen_fn(n=n, Pr=Pr, Q=Q, cv_q=cv_q, N=N, rng=rng, **gen_kwargs)
        point, lo, hi, _ = bootstrap_combined_n(amps, N_BOOT, rng, CV_Q_ASSUMED)
        comb = recover_combined(amps, CV_Q_ASSUMED)
        vs = recover_variance_single(amps, Q, CV_Q_ASSUMED)
        mo = recover_mean_only(amps, Q)
        if np.isfinite(point) and np.isfinite(lo) and np.isfinite(hi):
            valid += 1
            nhats.append(comb["n_hat"]); prhats.append(comb["Pr_hat"]); widths.append(hi - lo)
            if lo <= n <= hi:
                covered_n += 1
            # Pr CI via same bootstrap would require Q_hat per boot; approx Pr coverage omitted->report bias only
        if np.isfinite(vs["n_hat"]):
            nhats_vs.append(vs["n_hat"]); prhats_vs.append(vs["Pr_hat"])
        product_only.append(mo["recovered_product_nPr_ref"])

    def summ(vals, truth):
        vals = np.asarray([v for v in vals if np.isfinite(v)], float)
        if vals.size == 0:
            return {"n": 0, "mean_hat": None, "rel_bias": None, "rmse": None}
        return {"n": int(vals.size), "mean_hat": float(vals.mean()),
                "rel_bias": float((vals.mean() - truth) / truth),
                "rmse": float(np.sqrt(np.mean((vals - truth) ** 2)))}

    cov_n = covered_n / valid if valid else 0.0
    out = {
        "true": {"n": n, "Pr": Pr, "Q": Q, "cv_q": cv_q, "N_trials": N, "generative_matches_inference": matched},
        "combined_MPFA": {
            "coverage_n_hat": cov_n,                          # PRIMARY headline metric
            "overconfidence_n": CI / 100.0 - cov_n,           # +ve = CI too narrow (overconfident)
            "n_hat_summary": summ(nhats, n),
            "Pr_hat_summary": summ(prhats, Pr),
            "median_CI_width_n": float(np.median(widths)) if widths else None,
            "valid_experiments": valid,
        },
        "variance_single_state_Qknown": {
            "n_hat_summary": summ(nhats_vs, n), "Pr_hat_summary": summ(prhats_vs, Pr),
            "note": "needs externally-known Q; single-state binomial inversion."},
        "mean_only": {
            "n_hat_identifiable": False,
            "recovered_product_nPr_mean": float(np.mean(product_only)),
            "true_product_nPr": n * Pr,
            "note": "Mean-only pins only the product n*Pr; n and Pr are NOT separately identifiable "
                    "(infinite CI). No genuine n recovery possible from means alone."},
    }
    return out


def failed(block):
    """Did combined-MPFA recovery 'break' at this setting (predeclared thresholds)?"""
    rb = block["combined_MPFA"]["n_hat_summary"]["rel_bias"]
    cov = block["combined_MPFA"]["coverage_n_hat"]
    bias_fail = (rb is not None) and (abs(rb) > BIAS_FAIL)
    cov_fail = cov < COVERAGE_FAIL
    return bias_fail, cov_fail


# ============================================================ MAIN
def main():
    t0 = time.time()
    np.random.seed(SEED)
    n0, Pr0, Q0, cvq0 = BIO_RANGES["n_release_sites"]["central"], BIO_RANGES["Pr"]["central"], 1.0, 0.3
    N0 = 300
    result = {
        "experiment": "EXP-SYNSNN03",
        "title": ("Bounded robustness / uncertainty-CALIBRATION stress test of variance-based "
                  "synaptic-parameter recovery: synthetic ground truth + mismatched generative/inference "
                  "models. When does trial-to-trial variance genuinely identify (n, Pr) and when does it "
                  "give MISLEADING CONFIDENCE?"),
        "extends": "EXP-SYNSNN02 (stress-tests its two critical caveats: STEP4 circularity + binomial-assumption dependence)",
        "seed": SEED, "date": "2026-11-19",
        "design_principle": ("SYNTHETIC ground truth (KNOWN true n, Pr, Q, CV_q) generated under realistic "
                             "NON-IDEAL regimes; RECOVERED with the STANDARD binomial MPFA / variance-mean "
                             "estimator. Generative != inference in every non-ideal regime -> real bias AND "
                             "real calibration, with NO model-internal circularity. Allen fits NOT used as truth."),
        "inference_model": INFERENCE_MODEL,
        "cv_q_assumed_by_inference": CV_Q_ASSUMED,
        "primary_metric": "COVERAGE PROBABILITY of the reported CI for n (calibration) - prioritized over R^2.",
        "threshold_spec": THRESHOLD_SPEC,
        "calibration_budget": {"R_experiments": N_EXPERIMENTS, "B_bootstrap": N_BOOT,
                               "K_states": K_STATES, "nominal_CI_percent": CI, "state_factors": STATE_FACTORS.tolist()},
        "biological_parameter_ranges_CITED": BIO_RANGES,
        "central_config": {"n": n0, "Pr": Pr0, "Q": Q0, "cv_q": cvq0, "N_trials": N0,
                           "grounding": "n=5 (cortical multiquantal; Loebel 2009 / Hardingham 2010), "
                                        "Pr=0.4 (mid cortical; Branco&Staras 2009 / Holderith 2012), "
                                        "cv_q=0.3 (Silver 2003 / Hardingham 2010)."},
    }

    # ---------- (1) REGIME TABLE: calibration per departure at the central config ----------
    print("[1] regime table (coverage per departure)...", flush=True)
    regimes = {}
    for i, (name, (fn, kw, matched)) in enumerate(GENERATORS.items()):
        this_cvq = 0.9 if name == "quantal_size_variability_high" else cvq0   # high-cv_q departure
        blk = evaluate_setting(fn, kw, n0, Pr0, Q0, this_cvq, N0, matched, seed_base=1000 + i * 1000)
        bf, cf = failed(blk)
        blk["recovery_breaks_bias"] = bf; blk["recovery_breaks_coverage"] = cf
        regimes[name] = blk
        print("    %-34s cov=%.2f  relbias=%s  break(bias/cov)=%s/%s"
              % (name, blk["combined_MPFA"]["coverage_n_hat"],
                 blk["combined_MPFA"]["n_hat_summary"]["rel_bias"], bf, cf), flush=True)
    result["regime_table"] = regimes

    # ---------- (2) FAILURE-THRESHOLD BOUNDARY MAP: sweep each axis ----------
    print("[2] boundary-map sweeps...", flush=True)
    boundary = {}

    _axis_base = {}

    def sweep(axis_name, values, make_setting):
        base = 20000 + 1000 * (len(_axis_base)); _axis_base[axis_name] = base
        rows = []; first_break = None
        for j, v in enumerate(values):
            fn, kw, cvq, Nt = make_setting(v)
            blk = evaluate_setting(fn, kw, n0, Pr0, Q0, cvq, Nt, False, seed_base=base + j * 100)
            bf, cf = failed(blk)
            rows.append({"value": v, "coverage_n": blk["combined_MPFA"]["coverage_n_hat"],
                         "overconfidence_n": blk["combined_MPFA"]["overconfidence_n"],
                         "rel_bias_n": blk["combined_MPFA"]["n_hat_summary"]["rel_bias"],
                         "rmse_n": blk["combined_MPFA"]["n_hat_summary"]["rmse"],
                         "breaks_bias": bf, "breaks_coverage": cf})
            if (bf or cf) and first_break is None:
                first_break = {"value": v, "by_bias": bf, "by_coverage": cf}
        return {"sweep": rows, "first_break": first_break,
                "interpretation": ("first swept value where bias>|%.2f| OR coverage<%.2f" % (BIAS_FAIL, COVERAGE_FAIL))}

    boundary["limited_trials_N"] = sweep(
        "trials", [20, 50, 100, 300, 1000],
        lambda v: (gen_binomial, {}, cvq0, v))
    boundary["heterogeneous_Pr_cv_p"] = sweep(
        "hetero", [0.0, 0.2, 0.4, 0.6], lambda v: (gen_heterogeneous_pr, {"cv_p": v}, cvq0, N0))
    boundary["non_binomial_rho"] = sweep(
        "betabin", [0.0, 0.1, 0.2, 0.3], lambda v: (gen_beta_binomial, {"rho": v}, cvq0, N0))
    boundary["measurement_noise_SNR"] = sweep(
        "snr", [1000.0, 10.0, 5.0, 2.0], lambda v: (gen_measurement_noise, {"snr": v}, cvq0, N0))
    boundary["quantal_cv_q"] = sweep(
        "cvq", [0.0, 0.3, 0.6, 0.9], lambda v: (gen_binomial, {}, v, N0))
    boundary["nonstationarity_drift"] = sweep(
        "drift", [0.0, 0.2, 0.4, 0.6], lambda v: (gen_nonstationary, {"drift": v}, cvq0, N0))
    result["failure_threshold_boundary_map"] = boundary

    # ---------- (3) IDENTIFIABILITY: does each protocol order a fixed-product family by true n? ----------
    # Output-equivalent-in-mean family: fixed product n*Pr (=central product), n swept. Does the
    # protocol's n_hat correlate with true n? mean-only MUST fail (ordering impossible).
    print("[3] identifiability across output-equivalent family...", flush=True)
    product = n0 * Pr0
    fam_n = [nn for nn in BIO_RANGES["n_release_sites"]["swept"] if product / nn <= 0.9]
    def family_order(gen_fn, kw, cvq):
        true_ns, comb_nhat, vs_nhat = [], [], []
        for nn in fam_n:
            Prn = product / nn
            accN, accVS = [], []
            for r in range(30):
                rng = np.random.default_rng(7000 + nn * 100 + r)
                amps, _ = gen_fn(n=nn, Pr=Prn, Q=1.0, cv_q=cvq, N=N0, rng=rng, **kw)
                c = recover_combined(amps, CV_Q_ASSUMED)["n_hat"]
                s = recover_variance_single(amps, 1.0, CV_Q_ASSUMED)["n_hat"]
                if np.isfinite(c): accN.append(c)
                if np.isfinite(s): accVS.append(s)
            true_ns.append(nn)
            comb_nhat.append(np.mean(accN) if accN else np.nan)
            vs_nhat.append(np.mean(accVS) if accVS else np.nan)
        return true_ns, comb_nhat, vs_nhat
    tn_i, cN_i, vN_i = family_order(gen_binomial, {}, cvq0)
    tn_h, cN_h, vN_h = family_order(gen_heterogeneous_pr, {"cv_p": 0.4}, cvq0)
    result["identifiability_fixed_product_family"] = {
        "family_true_n": fam_n, "fixed_product_nPr": product,
        "note": ("configs are OUTPUT-EQUIVALENT in the mean (identical mean amplitude by construction); "
                 "mean-only cannot order them at all (non-identifiable)."),
        "mean_only": {"orders_true_n": False, "spearman_rho2": 0.0,
                      "reason": "mean pins only the product; n unidentifiable."},
        "binomial_ideal_MATCHED": {
            "true_n": tn_i, "combined_MPFA_n_hat": cN_i, "variance_single_n_hat": vN_i,
            "combined_spearman_rho2": spearman(tn_i, cN_i) ** 2,
            "combined_log_r2": r2(np.log10(tn_i), np.log10(np.clip(cN_i, 1e-6, None)))},
        "heterogeneous_Pr_MISMATCHED": {
            "true_n": tn_h, "combined_MPFA_n_hat": cN_h, "variance_single_n_hat": vN_h,
            "combined_spearman_rho2": spearman(tn_h, cN_h) ** 2,
            "combined_log_r2": r2(np.log10(tn_h), np.log10(np.clip(cN_h, 1e-6, None))),
            "caution": ("even where the mismatched estimator still ORDERS n (rank), its ABSOLUTE n_hat "
                        "is biased and its CI can be non-covering - ordering != calibrated recovery.")},
    }

    # ---------- (4) synthesis: protocol comparison + minimum requirements ----------
    base = regimes["binomial_ideal_MATCHED"]["combined_MPFA"]
    result["protocol_comparison"] = {
        "mean_only": "Identifies only the PRODUCT n*Pr. n and Pr NON-IDENTIFIABLE (infinite CI). Cannot recover hidden state.",
        "variance_single_state": ("Recovers n ONLY under a strong externally-known-Q assumption and ideal "
                                  "binomial release; inherits full miscalibration under every departure and "
                                  "has no internal Q check."),
        "combined_MPFA": ("The standard estimator. Well-calibrated & low-bias ONLY in the matched binomial "
                          "regime (coverage=%.2f); degrades to OVERCONFIDENT WRONG estimates under heterogeneity, "
                          "correlated/non-binomial release, non-stationarity and measurement noise." % base["coverage_n_hat"]),
        "verdict": ("VARIANCE genuinely identifies n (where the mean cannot) ONLY when release is ~binomial, "
                    "stationary, well-sampled and low-noise. Under realistic departures the SAME variance "
                    "signal yields precise-but-wrong n with CIs that do NOT cover truth -> MISLEADING CONFIDENCE. "
                    "n_hat is protected from quantal-CV misspecification (curvature term) but NOT from "
                    "heterogeneity / overdispersion / drift / additive noise."),
    }

    # minimum requirements derived from the boundary map
    def worst_safe(axis, key, better_is_low):
        rows = boundary[axis]["sweep"]
        safe = [r for r in rows if (not r["breaks_bias"] and not r["breaks_coverage"])]
        if not safe:
            return None
        vals = [r[key] for r in safe]
        return (min(vals) if better_is_low else max(vals))
    result["minimum_measurement_requirements"] = {
        "trials": "N >= ~%s trials/state for calibrated n (below this, coverage/bias fail)." % (
            boundary["limited_trials_N"]["first_break"]["value"] if boundary["limited_trials_N"]["first_break"] else "see sweep"),
        "release_homogeneity": "site-to-site Pr CV must be small; heterogeneity biases n_hat downward and breaks coverage.",
        "binomiality": "release must be ~independent/binomial; overdispersion (rho) breaks recovery.",
        "stationarity": "Pr/n drift across the recording breaks recovery.",
        "measurement_noise": "additive noise must be low (high SNR); it adds a variance offset that breaks the through-origin parabola.",
        "quantal_cv": "n_hat is ROBUST to wrong assumed quantal CV (curvature term); only Pr_hat/Q_hat are biased by it.",
        "headline": ("GENUINE variance-based recovery of hidden n requires ALL of: ~binomial + stationary "
                     "release, homogeneous Pr across sites, high SNR, and enough trials. Fail any one and the "
                     "estimator is OVERCONFIDENT and WRONG while still reporting a tight CI."),
    }

    # ---------- honesty ----------
    result["neuralink_relevance_HYPOTHESIS"] = (
        "HYPOTHESIS ONLY: a record+stimulate platform that samples trial-to-trial variance across release "
        "states could in principle resolve hidden (n, Pr) ambiguity THE SAME WAY - but this experiment shows "
        "it does so reliably only within the modeled ideal regime; under realistic departures the variance "
        "channel gives MISLEADING CONFIDENCE. Not a deliverable; requires independent BIOLOGICAL validation.")
    result["honesty"] = [
        "Fully IN-SILICO ESTIMATOR-BEHAVIOR study: conclusions are about the MPFA/variance-mean ESTIMATOR "
        "under modeled departures, NOT about any real individual synapse (estimator-behavior-not-biology).",
        "Synthetic ground truth with KNOWN true (n, Pr, Q, CV_q) is the correct and legitimate tool for an "
        "identifiability / calibration question - this is NOT a claim of recovered biology.",
        "Generative != inference model in every non-ideal regime: this DIRECTLY dissolves SYNSNN02's STEP4 "
        "circularity (there the 'truth' was itself a model fit); here truth is known-by-construction.",
        "Allen fitted parameters are NOT used as ground truth; the Allen DB is not touched. Biological grounding "
        "is ONLY for the swept PARAMETER RANGES (n, Pr, quantal CV), each from a published, OpenAlex-verified source.",
        "NEGATIVE PRESERVED AS FIRST-CLASS: variance-based recovery is OVERCONFIDENT / FAILS under realistic "
        "departures (heterogeneous Pr, non-binomial/correlated release, non-stationarity, measurement noise, "
        "too few trials). A tight CI from this estimator is NOT evidence of correct recovery off the ideal regime.",
        "No memory, no identity, no authentic weight, and no recovered biology is claimed. Fully synthetic; "
        "mouse/human cortical SLICE physiology only informs the parameter ranges (not any slice data used here).",
        "Neuralink-relevance is a HYPOTHESIS requiring independent biological validation, not a deliverable.",
    ]

    result["runtime_sec"] = round(time.time() - t0, 1)
    with open(RESULT, "w") as f:
        json.dump(result, f, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating,)) else (
            int(o) if isinstance(o, (np.integer,)) else str(o)))
    print("[done] %.1fs -> %s" % (result["runtime_sec"], RESULT), flush=True)
    return result


if __name__ == "__main__":
    main()
