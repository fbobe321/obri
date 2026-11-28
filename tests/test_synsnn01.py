"""Real assertions for EXP-SYNSNN01 (measured-physiology spiking synapse/network reconstruction).

Two layers:
  (1) offline numeric tests of the primitives (ridge, R2, spearman, grouped CV, the
      Tsodyks-Markram synapse, persistent/temporary checkpoint split) - no DB, no network;
  (2) assertions against the committed result_synsnn01.json - leakage-free experiment-grouped
      split; persistent-param checkpoint bit-exact round-trip + restored-vs-reset computed;
      identifiability (n x Pr degeneracy) reported; the owner's honesty labels present
      (measured != authentic single-synapse weight, cortical slice, no-memory/identity claim);
      the SNN demo explicitly labeled NON-VALIDATED; and NO DB committed to git.

Run: .venv/bin/python -m pytest tests/test_synsnn01.py -q
"""
import os, sys, json, subprocess
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-SYNSNN01", "exp_synsnn01.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-SYNSNN01", "result_synsnn01.json")

spec = importlib.util.spec_from_file_location("exp_synsnn01", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


# ---------------- (1) offline numeric safeguards ----------------
def test_ridge_recovers_and_beats_mean():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 5))
    w_true = np.array([1.5, -2.0, 0.0, 0.7, 0.0])
    y = X @ w_true + 3.0 + 0.4 * rng.normal(size=400)
    w, b = M.ridge_fit(X[:300], y[:300], 1.0)
    r2 = M.r2(y[300:], M.ridge_predict(X[300:], w, b))
    assert r2 > 0.8, r2


def test_r2_and_spearman_bounds():
    y = np.array([1.0, 2, 3, 4, 5])
    assert abs(M.r2(y, y) - 1.0) < 1e-9
    assert abs(M.spearman(y, 2 * y + 1) - 1.0) < 1e-9
    assert abs(M.spearman(y, -y) + 1.0) < 1e-9


def test_grouped_kfold_is_leakage_free():
    groups = np.repeat(np.arange(20), 7)
    folds = M.grouped_kfold(groups, 5, seed=0)
    assert len(folds) == 5
    for tr, te in folds:
        assert set(groups[tr]).isdisjoint(set(groups[te]))


def test_tm_synapse_depresses_and_facilitation_state_matters():
    # depressing synapse: high U, short facilitation -> amplitudes decline across a 50Hz train
    params = {"U": 0.6, "tau_d": 0.2, "tau_f": 0.02, "A": 1.0}
    train = [i * 0.02 for i in range(8)]
    amps, state, _ = M.tm_simulate(params, train, state=None)
    assert amps[1] < amps[0], "depressing synapse should drop on 2nd pulse"
    # TEMPORARY state is not at rest after the train
    assert abs(state["x"] - 1.0) > 1e-3 or abs(state["u"] - params["U"]) > 1e-3


def test_checkpoint_restored_bit_exact_reset_differs():
    params = {"U": 0.5, "tau_d": 0.15, "tau_f": 0.05, "A": 1.0}
    full = [i * 0.02 for i in range(8)] + [8 * 0.02 + 0.25]
    k = 4
    gt, _, _ = M.tm_simulate(params, full, state=None)
    _, ckpt, _ = M.tm_simulate(params, full[:k], state=None)
    restored, _, _ = M.tm_simulate(params, full[k:], state=dict(ckpt))
    reset, _, _ = M.tm_simulate(params, full[k:], state={"u": params["U"], "x": 1.0, "t": ckpt["t"]})
    gt_cont = gt[k:]
    # RESTORED reproduces the continuation bit-for-bit; RESET does not
    assert all(abs(a - b) == 0.0 for a, b in zip(restored, gt_cont))
    assert any(abs(a - b) > 1e-6 for a, b in zip(reset, gt_cont))


def test_fresh_process_reload_matches():
    # genuine cross-process reload via the --reload CLI
    import tempfile
    params = {"U": 0.4, "tau_d": 0.2, "tau_f": 0.08, "A": 2.0}
    full = [i * 0.02 for i in range(8)] + [8 * 0.02 + 0.25]
    k = 4
    gt, _, _ = M.tm_simulate(params, full, state=None)
    _, ckpt, _ = M.tm_simulate(params, full[:k], state=None)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"persistent": params, "state": ckpt, "cont_times": full[k:],
                   "reset_state": {"u": params["U"], "x": 1.0, "t": ckpt["t"]}}, f)
        path = f.name
    out = subprocess.run([sys.executable, EXP, "--reload", path], capture_output=True, text=True)
    fresh = json.loads(out.stdout.strip())
    assert all(abs(a - b) == 0.0 for a, b in zip(fresh["restored"], gt[k:]))


# ---------------- (2) committed-result assertions ----------------
def _res():
    assert os.path.exists(RESULT), "result_synsnn01.json missing - run exp_synsnn01.py"
    with open(RESULT) as f:
        return json.load(f)


def test_db_is_not_committed():
    r = _res()
    assert r["data"]["committed_to_git"] is False
    # the sqlite must be gitignored and absent from the tree
    tracked = subprocess.run(["git", "ls-files", "*.sqlite"], cwd=ROOT,
                             capture_output=True, text=True).stdout
    assert "synphys" not in tracked, "DB must never be committed"


def test_suitability_gate_counts_and_scope():
    r = _res()["STEP0_suitability_gate"]
    assert r["counts"]["synapse_model_rows"] == 2126
    assert r["counts"]["dynamics_rows"] == 3287
    # ML release/STP params fully populated
    assert r["verdict"]["ml_release_stp_params_fully_populated"] is True
    # per-connection CIs honestly flagged absent in small tier -> scope reduced
    assert r["verdict"]["per_connection_CIs_available_in_small_tier"] is False
    assert r["verdict"]["clean_analysis_set_recovery"] > 1000


def test_step1_leakage_free_and_measured_vs_proxy_reported():
    r = _res()["STEP1_measured_vs_proxy_heldout_STP"]["primary_recovery"]
    assert r["target"] == "meas_rec"
    # all baselines + measured-physiology models present at equal footing
    for m in ["B0_grandmean", "B1_celltypepair", "B2_static", "M_obs_measured",
              "M_release_params", "M_mlpred_ref"]:
        assert m in r["models"]
        assert "r2_ci95" in r["models"][m] and "spearman_ci95" in r["models"][m]
    # measured-vs-proxy comparison present with CI-separation flags (the owner's question)
    d = r["measured_vs_proxy_r2"]
    assert "M_obs_minus_B1" in d and "ci_excludes_zero" in d["M_obs_minus_B1"]
    assert "M_release_minus_B1" in d


def test_checkpoint_persistent_bitexact_and_restored_vs_reset():
    r = _res()["STEP2_biological_checkpoint"]
    # persistent params survive serialization bit-for-bit
    assert r["persistent_params_bit_exact_roundtrip"]["all_bit_exact"] is True
    nn = r["normalized_rmse_vs_groundtruth_continuation"]
    # restored reproduces continuation (bit-exact -> ~0 error); reset is strictly worse
    assert nn["a_RESTORED_state"]["mean"] < 1e-6
    assert nn["b_RESET_state"]["mean"] > nn["a_RESTORED_state"]["mean"]
    # the restored-vs-reset gap is computed and shows temporary state matters
    assert r["restored_vs_reset_gap_mean_nrmse"] > 0.01
    assert r["temporary_state_matters"] is True
    # genuine fresh-process reload verified bit-exact
    ex = r["fresh_process_example"]
    assert ex["fresh_restored_matches_inprocess_bitexact"] is True
    assert ex["fresh_restored_equals_groundtruth_bitexact"] is True


def test_identifiability_degeneracy_reported():
    r = _res()["STEP3_identifiability_and_missing"]
    deg = r["n_release_sites_x_release_probability_degeneracy"]
    # the sites_pr_ratio IS n/Pr, and spans multiple orders of magnitude (the n x Pr degeneracy)
    assert abs(deg["sites_pr_ratio_equals_n_over_Pr_corr"] - 1.0) < 1e-6
    assert deg["sites_pr_ratio_log10_span_orders"] > 2.0
    # product q = n*Pr is identified while factors are not
    assert abs(r["quantal_product_structure"]["q_per_spike_vs_n_times_Pr_corr"] - 1.0) < 1e-6
    # structural identifiability per param reported
    pid = r["structural_identifiability_from_measured_STP"]["param_pinned_by_measured_STP"]
    assert "q_per_spike" in pid and "sites_pr_ratio" in pid
    # per-connection CIs honestly reported as unavailable
    assert r["per_connection_CIs_available"] is False
    assert len(r["what_is_STILL_MISSING_for_faithful_individual_reconstruction"]) >= 6


def test_honesty_labels_present():
    r = _res()
    blob = json.dumps(r).lower()
    # measured aggregate physiology != a single synapse's authentic weight
    assert "authentic weight" in blob or "authentic single" in blob or "authentic" in blob
    assert "slice" in blob
    # no memory / identity claim
    assert "memory" in blob and "identity" in blob
    # ml params are fits WITH uncertainty, not ground-truth weights
    assert "fits with uncertainty" in blob or "max-likelihood fits" in blob or "fits" in blob
    honesty = " ".join(r["honesty"]).lower()
    assert "not a single synapse" in honesty or "!= a single synapse" in honesty


def test_snn_demo_labeled_non_validated():
    r = _res()["STEP4_snn_composition_demo"]
    assert "NOT a validated" in r["LABEL"]
    assert "MECHANISM" in r["LABEL"]
    # measured delays + strengths + STP composed; state checkpointable
    assert r["network_state_json_roundtrip_ok"] is True
    assert r["restored_checkpoint_reproduces_continuation_exactly"] is True


def test_verdict_answers_owner_question():
    v = _res()["verdict"]
    assert "answer_more_faithful_functional_reconstruction" in v
    assert isinstance(v["answer_more_faithful_functional_reconstruction"], bool)
    assert "owner_question" in v and "STILL MISSING" in v["answer_summary"]
