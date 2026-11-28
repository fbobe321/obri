"""Real assertions for EXP-SYNSNN03 (bounded robustness / uncertainty-CALIBRATION stress test of
variance-based synaptic-parameter recovery: synthetic ground truth + MISMATCHED generative/inference
models; stress-tests SYNSNN02's two critical caveats).

Two layers:
  (1) offline numeric safeguards of the primitives (no DB, no network): matched binomial MPFA recovers
      true n; mean-only is non-identifiable (n undefined, product only); beta-binomial is overdispersed
      vs binomial; measurement noise adds a variance offset that biases the through-origin parabola;
      heterogeneous Pr reduces the effective site count.
  (2) committed-result assertions on result_synsnn03.json: SYNTHETIC ground truth (NOT Allen fits);
      generative != inference mismatch present; coverage/calibration computed (headline); predeclared
      failure thresholds + boundary map reported; mean vs variance-single vs combined compared; honesty
      labels incl. estimator-behavior-not-biology + Neuralink=hypothesis; published param-range
      citations present AND flagged verified.

Run: .venv/bin/python -m pytest tests/test_synsnn03.py -q
"""
import os, json
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-SYNSNN03", "exp_synsnn03.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-SYNSNN03", "result_synsnn03.json")

spec = importlib.util.spec_from_file_location("exp_synsnn03", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


# ---------------- (1) offline numeric safeguards ----------------
def test_matched_binomial_MPFA_recovers_true_n():
    """Best-case control: binomial generative + binomial MPFA inference recovers true n with many trials."""
    rng = np.random.default_rng(0)
    # pure binomial (cv_q=0), many trials: isolates estimator correctness from quantal-noise
    # finite-sample bias. (That finite-sample upward bias at small n / few trials is itself a
    # first-class reported finding in the boundary map, not an estimator error.)
    for true_n in [3, 8, 20]:
        amps, _ = M.gen_binomial(n=true_n, Pr=0.4, Q=1.0, cv_q=0.0, N=8000, rng=rng)
        n_hat = M.recover_combined(amps, cv_q_assumed=0.0)["n_hat"]
        assert abs(n_hat - true_n) / true_n < 0.15, (true_n, n_hat)


def test_mean_only_is_non_identifiable():
    """MEAN-ONLY: two different n with compensating Pr give IDENTICAL means -> n not identifiable."""
    rng = np.random.default_rng(1)
    a1, _ = M.gen_binomial(n=2, Pr=0.5, Q=1.0, cv_q=0.3, N=8000, rng=rng)   # product n*Pr = 1.0
    a2, _ = M.gen_binomial(n=10, Pr=0.1, Q=1.0, cv_q=0.3, N=8000, rng=rng)  # product n*Pr = 1.0
    m1 = M.recover_mean_only(a1, 1.0); m2 = M.recover_mean_only(a2, 1.0)
    assert m1["identifiable"] is False and m2["identifiable"] is False
    # the PRODUCT (the only thing the mean pins) matches across the two very different configs
    assert abs(m1["recovered_product_nPr_ref"] - m2["recovered_product_nPr_ref"]) < 0.1, (m1, m2)


def test_beta_binomial_is_overdispersed_vs_binomial():
    """NON-BINOMIAL correlated release has LARGER variance than the matched binomial at equal mean."""
    rng = np.random.default_rng(2)
    bino, _ = M.gen_binomial(n=8, Pr=0.4, Q=1.0, cv_q=0.0, N=20000, rng=rng)
    bb, _ = M.gen_beta_binomial(n=8, Pr=0.4, Q=1.0, cv_q=0.0, N=20000, rng=rng, rho=0.3)
    # equal means, strictly larger variance (overdispersion) at the top state
    assert abs(bino[-1].mean() - bb[-1].mean()) / bino[-1].mean() < 0.05
    assert bb[-1].var() > 1.3 * bino[-1].var(), (bino[-1].var(), bb[-1].var())


def test_measurement_noise_biases_n_downward_or_breaks():
    """MEASUREMENT NOISE adds a ~constant variance offset -> through-origin MPFA n_hat is biased."""
    rng = np.random.default_rng(3)
    clean, _ = M.gen_measurement_noise(n=5, Pr=0.4, Q=1.0, cv_q=0.3, N=8000, rng=rng, snr=1e6)
    noisy, _ = M.gen_measurement_noise(n=5, Pr=0.4, Q=1.0, cv_q=0.3, N=8000, rng=rng, snr=2.0)
    n_clean = M.recover_combined(clean, 0.3)["n_hat"]
    n_noisy = M.recover_combined(noisy, 0.3)["n_hat"]
    assert abs(n_clean - 5) / 5 < 0.25, n_clean
    # strong additive noise materially shifts the estimate away from clean
    assert abs(n_noisy - n_clean) / 5 > 0.15, (n_clean, n_noisy)


def test_heterogeneous_Pr_reduces_effective_sites():
    """HETEROGENEOUS Pr lowers the effective release-site count seen by binomial MPFA (classic)."""
    rng = np.random.default_rng(4)
    hom, _ = M.gen_heterogeneous_pr(n=12, Pr=0.4, Q=1.0, cv_q=0.0, N=20000, rng=rng, cv_p=0.0)
    het, _ = M.gen_heterogeneous_pr(n=12, Pr=0.4, Q=1.0, cv_q=0.0, N=20000, rng=rng, cv_p=0.7)
    n_hom = M.recover_combined(hom, 0.0)["n_hat"]
    n_het = M.recover_combined(het, 0.0)["n_hat"]
    assert n_het < n_hom, (n_hom, n_het)


def test_bootstrap_CI_brackets_point_estimate():
    rng = np.random.default_rng(5)
    amps, _ = M.gen_binomial(n=8, Pr=0.4, Q=1.0, cv_q=0.3, N=1000, rng=rng)
    point, lo, hi, boot = M.bootstrap_combined_n(amps, 200, rng, 0.3)
    assert np.isfinite(lo) and np.isfinite(hi) and lo <= point <= hi


# ---------------- (2) committed-result assertions ----------------
def _res():
    assert os.path.exists(RESULT), "result_synsnn03.json missing - run exp_synsnn03.py"
    with open(RESULT) as f:
        return json.load(f)


def test_no_measured_data_committed_and_synthetic_ground_truth_not_allen():
    r = _res()
    blob = json.dumps(r).lower()
    # synthetic ground truth is explicit; Allen fits explicitly NOT used as truth
    assert "synthetic ground truth" in blob
    assert "allen" in blob and ("not used as truth" in blob or "not used as ground truth" in blob
                                or "not touched" in blob or "allen fits not used" in blob)
    assert "known true" in blob or "known-by-construction" in blob
    # no sqlite / DB committed by this experiment
    import subprocess
    tracked = subprocess.run(["git", "ls-files", "experiments/EXP-SYNSNN03"], cwd=ROOT,
                             capture_output=True, text=True).stdout
    assert ".sqlite" not in tracked


def test_generative_inference_mismatch_present():
    r = _res()
    rt = r["regime_table"]
    # at least one MATCHED (best-case) and multiple MISMATCHED regimes
    matched = [k for k, v in rt.items() if v["true"]["generative_matches_inference"] is True]
    mismatched = [k for k, v in rt.items() if v["true"]["generative_matches_inference"] is False]
    assert len(matched) >= 1 and len(mismatched) >= 3, (matched, mismatched)
    # the inference model is a fixed binomial MPFA (single estimator applied across regimes)
    assert "binomial" in r["inference_model"].lower() and "fluctuation" in r["inference_model"].lower()


def test_calibration_coverage_is_primary_and_computed_per_regime():
    r = _res()
    assert "coverage" in r["primary_metric"].lower()
    for k, v in r["regime_table"].items():
        c = v["combined_MPFA"]
        assert "coverage_n_hat" in c and 0.0 <= c["coverage_n_hat"] <= 1.0
        assert "overconfidence_n" in c
    # the headline NEGATIVE must be present: at least one departure is OVERCONFIDENT (coverage < nominal)
    overconf = [k for k, v in r["regime_table"].items()
                if v["combined_MPFA"]["coverage_n_hat"] < M.COVERAGE_FAIL]
    assert len(overconf) >= 1, "expected >=1 regime where coverage collapses (overconfident)"


def test_failure_thresholds_and_boundary_map_reported():
    r = _res()
    assert "threshold_spec" in r and "PREDECLARED" in r["threshold_spec"]
    bm = r["failure_threshold_boundary_map"]
    # every required departure axis swept
    for axis in ["limited_trials_N", "heterogeneous_Pr_cv_p", "non_binomial_rho",
                 "measurement_noise_SNR", "quantal_cv_q", "nonstationarity_drift"]:
        assert axis in bm, axis
        assert len(bm[axis]["sweep"]) >= 3
        assert "first_break" in bm[axis]
    # at least one axis has an explicit breaking boundary
    assert any(bm[a]["first_break"] is not None for a in bm)
    # trial-count sweep spans the required range
    tvals = [row["value"] for row in bm["limited_trials_N"]["sweep"]]
    assert 20 in tvals and 1000 in tvals


def test_mean_variance_combined_protocols_compared():
    r = _res()
    pc = r["protocol_comparison"]
    for key in ["mean_only", "variance_single_state", "combined_MPFA", "verdict"]:
        assert key in pc and len(pc[key]) > 20
    # mean-only non-identifiability is asserted in the per-regime output too
    mo = r["regime_table"]["binomial_ideal_MATCHED"]["mean_only"]
    assert mo["n_hat_identifiable"] is False
    # all three protocols appear in the identifiability family analysis
    idf = r["identifiability_fixed_product_family"]
    assert idf["mean_only"]["orders_true_n"] is False
    assert "combined_MPFA_n_hat" in idf["binomial_ideal_MATCHED"]
    assert "variance_single_n_hat" in idf["binomial_ideal_MATCHED"]


def test_published_param_range_citations_present_and_verified():
    r = _res()
    br = r["biological_parameter_ranges_CITED"]
    for key in ["n_release_sites", "Pr", "quantal_cv"]:
        cits = br[key]["citations"]
        assert len(cits) >= 1
        for c in cits:
            assert c["doi"] and "/" in c["doi"]            # a real DOI
            assert c["verified_openalex"] is True          # flagged verified via OpenAlex
            assert c["ref"] and c["grounds"]
    # the inference METHOD is also cited (MPFA)
    assert any("fluctuation" in c["ref"].lower() or "variance" in c["ref"].lower()
               for c in br["method_citations"])
    # ranges are NOT grounded in Allen fits (explicit honesty line in the full result)
    full = json.dumps(r).lower()
    assert "allen" in full and "not used as ground truth" in full


def test_honesty_labels_present():
    r = _res()
    honesty = " ".join(r["honesty"]).lower()
    # estimator-behavior-not-biology
    assert "estimator" in honesty and "not" in honesty and "synapse" in honesty
    assert "in-silico" in honesty
    assert "memory" in honesty and "identity" in honesty and "authentic weight" in honesty
    assert "recovered biology" in honesty
    assert "slice" in honesty
    # negative preserved as first-class
    assert any(("overconfiden" in h.lower() or "fails under" in h.lower() or "negative" in h.lower())
               for h in r["honesty"])
    # Neuralink = hypothesis
    assert "HYPOTHESIS" in r["neuralink_relevance_HYPOTHESIS"]
    assert "validation" in r["neuralink_relevance_HYPOTHESIS"].lower()
    # circularity-dissolving claim present (fixes SYNSNN02 STEP4)
    assert "circular" in honesty


def test_minimum_measurement_requirements_present():
    r = _res()
    mr = r["minimum_measurement_requirements"]
    for key in ["trials", "release_homogeneity", "binomiality", "stationarity",
                "measurement_noise", "quantal_cv", "headline"]:
        assert key in mr and len(mr[key]) > 10
