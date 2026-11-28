"""Real assertions for EXP-SYNSNN02 (output-equivalent vs internally-distinct synaptic configs:
does the n_release_sites x release-probability degeneracy break under novel stimulation, and what
is the minimum distinguishing measurement?).

Two layers:
  (1) offline numeric tests of the model primitives (binomial quantal variance vs mean, the shared-
      shape output-equivalence construction, MPFA recovery of n, the separability/Cohen-d metrics)
      - no DB, no network;
  (2) assertions against the committed result_synsnn02.json - DB NOT committed; degenerate configs
      output-equivalent at baseline; a divergence metric computed PER perturbation; a distinguishing
      measurement identified (or a null reported); the real-variance identifiability test present;
      the owner's honesty labels (in-silico/model, not recovered biology, no memory/identity,
      Neuralink-relevance = hypothesis).

Run: .venv/bin/python -m pytest tests/test_synsnn02.py -q
"""
import os, sys, json, subprocess
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-SYNSNN02", "exp_synsnn02.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-SYNSNN02", "result_synsnn02.json")

spec = importlib.util.spec_from_file_location("exp_synsnn02", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


# ---------------- (1) offline numeric safeguards ----------------
def test_binomial_variance_depends_on_n_and_Pr_separately_mean_only_on_product():
    """CORE of the degeneracy: at fixed product n*Pr, the MEAN is constant but the VARIANCE/CV differs."""
    rng = np.random.default_rng(0)
    q, cv_q = 1.0, 0.0
    product = 1.0
    means, cvs, ns = [], [], []
    for n in [2, 8, 32]:
        Pr = product / n
        amps = M.simulate_trials(n, np.array([Pr]), Pr, q, cv_q, 40000, rng)
        m = amps[:, 0].mean(); s = amps[:, 0].std()
        means.append(m); cvs.append(s / m); ns.append(n)
    means = np.array(means); cvs = np.array(cvs)
    # mean nearly identical (product fixed)
    assert means.std() / means.mean() < 0.02, means
    # CV strictly increases with n (= decreases with Pr): CV^2 = (1-Pr)/(n*Pr)
    assert cvs[0] < cvs[1] < cvs[2], cvs


def test_shared_shape_is_output_equivalent_in_mean():
    """Variant-P construction: mean amp_k = (n*Pr)*r_k*q is identical across the n/Pr family."""
    kt, kr = M.stp_kernel(0.45, 0.30, 0.0, 0.10, 0.02)
    q = 1.0; product = 1.0
    expected = None
    for n in [1, 4, 16, 50]:
        Pr = product / n
        p_seq, p_rec = M.release_prob_sequence_P(Pr, kt, kr)
        mean_k = n * p_seq * q
        if expected is None:
            expected = mean_k
        else:
            assert np.allclose(mean_k, expected, rtol=1e-9), (n, mean_k, expected)


def test_mpfa_recovers_n():
    """Variance-mean (multiple-probability fluctuation) analysis recovers the true n from Var(Mean)."""
    rng = np.random.default_rng(1)
    q, cv_q = 1.0, 0.3
    kt, kr = M.stp_kernel(0.45, 0.30, 0.0, 0.10, 0.02)
    for true_n in [4, 12, 30]:
        Pr = 1.0 / true_n
        p_seq, p_rec = M.release_prob_sequence_P(Pr, kt, kr)
        amps = M.simulate_trials(true_n, p_seq, p_rec, q, cv_q, 60000, rng)
        rec = M.mpfa_recover_n(amps[:8].mean(0) if False else amps[:, :8].mean(0),
                               amps[:, :8].var(0), q, cv_q)
        assert abs(rec - true_n) / true_n < 0.25, (true_n, rec)


def test_separability_metric_and_cohens_d():
    # perfectly monotone -> spearman^2 = 1 ; Cohen d sign/magnitude sane
    x = np.array([1.0, 2, 3, 4, 5])
    assert abs(M.spearman(x, 2 * x) - 1.0) < 1e-9
    a = np.array([5.0, 5, 5, 5]); b = np.array([0.0, 0, 0, 0])
    assert M.cohens_d(a + 1e-6 * np.arange(4), b + 1e-6 * np.arange(4)) > 5.0


def test_depletion_variant_frequency_dependent_depression_depends_on_Pr():
    """Variant-D: release-dependent depletion -> at fixed product, higher Pr depresses MORE at 50Hz."""
    ss = []
    for n in [2, 20]:
        Pr = 1.0 / n
        p, _ = M.release_prob_sequence_D(Pr, 0.02, 0.3, 0.0, 0.10)
        ss.append(np.mean(p[4:8]) / p[0])     # steady-state ratio
    # high-Pr (n=2) depresses more -> lower steady-state ratio than low-Pr (n=20)
    assert ss[0] < ss[1], ss


# ---------------- (2) committed-result assertions ----------------
def _res():
    assert os.path.exists(RESULT), "result_synsnn02.json missing - run exp_synsnn02.py"
    with open(RESULT) as f:
        return json.load(f)


def test_db_is_not_committed():
    r = _res()
    assert r["data"]["committed_to_git"] is False
    tracked = subprocess.run(["git", "ls-files", "*.sqlite"], cwd=ROOT,
                             capture_output=True, text=True).stdout
    assert "synphys" not in tracked, "DB must never be committed"


def test_gate_reproduces_degeneracy_and_variability_populated():
    g = _res()["STEP0_gate"]
    assert g["nPr_degeneracy"]["reproduces_SYNSNN01_3p5_order_span"] is True
    assert g["nPr_degeneracy"]["log10_span_orders"] > 3.0
    # the candidate additional measurement (variability + mini_amplitude_cv) is populated
    assert g["candidate_additional_measurement_populated"] is True
    assert g["ml_mini_amplitude_cv_population"] > 1000
    assert min(g["measured_variability_population"].values()) > 500


def test_degenerate_configs_output_equivalent_at_baseline():
    oe = _res()["STEP1_2_degenerate_family_and_divergence"]["STEP1_output_equivalence"]
    assert oe["family_size"] >= 8
    assert oe["log10_span_orders"] > 2.0               # spans the degeneracy
    # output-equivalent: analytic means identical by construction AND empirical within MC noise
    assert oe["analytic_means_identical_by_construction"] is True
    assert oe["empirical_within_monte_carlo_noise"] is True
    assert oe["output_equivalent_at_baseline"] is True
    # baseline mean/PPR are a NEGATIVE CONTROL: carry ~0 info about the n/Pr split
    assert oe["baseline_mean_pulse1_separability_R2"] < 0.2
    assert oe["baseline_ppr_separability_R2"] < 0.2


def test_divergence_metric_computed_per_perturbation():
    s2 = _res()["STEP1_2_degenerate_family_and_divergence"]["STEP2_divergence_under_perturbation"]
    assert "predeclared_metric" in s2 and "Separability" in s2["predeclared_metric"]
    # (a) quantal variance / CV
    a = s2["a_quantal_variance_CV"]
    assert "resting_CV_pulse1_separability" in a and "R2" in a["resting_CV_pulse1_separability"]
    assert "block_CV_cohens_d_extremes" in a and "single_trial_AUC_extremes" in a
    # (b) novel frequency - BOTH model variants reported (P null, D model-dependent)
    b = s2["b_novel_frequency_trains"]
    assert "VARIANT_P_phenomenological_shared_shape" in b and "VARIANT_D_mechanistic_depletion" in b
    assert "frequency_mean_separability" in b["VARIANT_P_phenomenological_shared_shape"]
    # (c) recovery at novel intervals
    c = s2["c_recovery_novel_intervals"]
    assert "separability_by_interval" in c and len(c["separability_by_interval"]) >= 2
    # MPFA recovery of n
    assert "variance_mean_MPFA_recovery_of_n" in s2


def test_quantal_variance_separates_and_mean_frequency_null_preserved():
    s2 = _res()["STEP1_2_degenerate_family_and_divergence"]["STEP2_divergence_under_perturbation"]
    a = s2["a_quantal_variance_CV"]
    # THE breaker: quantal CV separates the configs the baseline mean could not
    assert a["resting_CV_pulse1_separability"]["R2"] > 0.5
    assert abs(a["block_CV_cohens_d_extremes"]) > 0.8
    assert a["separates"] is True
    # HONEST NEGATIVE preserved: novel-frequency MEAN does NOT separate in the phenomenological model
    b = s2["b_novel_frequency_trains"]
    assert b["separates_via_mean"] is False
    # ... but is MODEL-DEPENDENT: depletion variant DOES separate via mean (reported, not hidden)
    vd = b["VARIANT_D_mechanistic_depletion"]["frequency_mean_separability"]
    if isinstance(vd, dict) and "50hz" in vd:
        assert any(vd[f]["steady_state_ratio_separability"]["R2"] > 0.5 for f in vd)
    # MPFA recovers n
    assert s2["variance_mean_MPFA_recovery_of_n"]["recovers_n"] is True


def test_distinguishing_measurement_identified():
    s3 = _res()["STEP3_minimum_distinguishing_measurement"]
    assert s3["single_best_distinguishing_measurement"]            # a concrete measurement named
    assert s3["best_separability_R2"] > 0.5
    assert "FLUCTUATION" in s3["concrete_protocol"] or "variance" in s3["concrete_protocol"].lower()
    # Neuralink-relevance framed as a HYPOTHESIS, not a deliverable
    assert "HYPOTHESIS" in s3["record_and_stimulate_mapping_HYPOTHESIS"]
    assert "validation" in s3["record_and_stimulate_mapping_HYPOTHESIS"].lower()


def test_real_variance_identifiability_present():
    s4 = _res()["STEP4_real_variance_identifiability"]
    assert s4["n_connections"] > 500
    for t in ["log10_n_sites", "Pr"]:
        r = s4["identifiability_R2"][t]
        for k in ["R2_mean_STP_only", "R2_mean_STP_plus_variance", "delta_R2_adding_variance",
                  "variance_improves_identifiability"]:
            assert k in r
    # a clear verdict is recorded (whether or not variance helps)
    assert "real_measured_variance_reduces_nPr_degeneracy" in s4
    assert isinstance(s4["real_measured_variance_reduces_nPr_degeneracy"], bool)


def test_honesty_labels_present():
    r = _res()
    blob = json.dumps(r).lower()
    assert "in-silico" in blob and "model" in blob
    assert "not" in blob and "recovered biology" in blob
    assert "memory" in blob and "identity" in blob
    assert "hypothesis" in blob and "neuralink" in blob
    assert "slice" in blob
    honesty = " ".join(r["honesty"]).lower()
    assert "in-silico" in honesty
    assert "authentic weight" in honesty or "authentic" in honesty
    assert "memory" in honesty and "identity" in honesty
    # negatives preserved as an explicit honesty line
    assert any("negativ" in h.lower() or "does not" in h.lower() or "model-dependent" in h.lower()
               for h in r["honesty"])


def test_verdict_answers_owner_output_vs_internal_state_question():
    v = _res()["verdict"]
    assert "owner_question" in v and "INTERNAL STATE" in v["owner_question"]
    assert "which_perturbation_separates" in v
    assert v["which_perturbation_separates"]["quantal_variance_CV"] is True
    assert "single_best_distinguishing_measurement" in v
    assert "real_measured_variance_breaks_degeneracy" in v
    # the answer draws the output-vs-internal-state / mechanism distinction honestly
    assert "MODEL" in v["answer"] and "VARIANCE" in v["answer"]
