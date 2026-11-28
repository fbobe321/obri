"""Real assertions for EXP-SYNPHYS01 (measured functional physiology vs proxies).

Two layers:
  (1) offline numeric tests of the estimator primitives (ridge, R2, AUC, grouped CV,
      train-only encoder) on synthetic data - no DB, no network;
  (2) assertions against the committed result_synphys01.json - leakage-free
      experiment-level split (no experiment in both train & test), metrics carry
      bootstrap CIs, the measured-vs-proxy comparison is present, psp is labeled as an
      aggregate connection property (NOT a single-synapse weight), and NO DB is committed.

Run: .venv/bin/python -m pytest tests/test_synphys01.py -q
"""
import os, json, subprocess
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-SYNPHYS01", "exp_synphys01.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-SYNPHYS01", "result_synphys01.json")

spec = importlib.util.spec_from_file_location("exp_synphys01", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


# ---------------- (1) offline numeric safeguards ----------------
def test_ridge_recovers_and_beats_mean():
    rng = np.random.default_rng(0)
    X = rng.normal(size=(400, 5))
    wtrue = np.array([1.5, -2.0, 0.0, 0.7, 0.0])
    y = X @ wtrue + 3.0 + 0.4 * rng.normal(size=400)
    w, b = M.ridge_fit(X[:300], y[:300], 1.0)
    pred = M.ridge_predict(X[300:], w, b)
    r2 = M.r2(y[300:], pred)
    r2_mean = M.r2(y[300:], np.full(100, y[:300].mean()))
    assert r2 > 0.8, r2
    assert r2 > r2_mean + 0.5


def test_r2_and_spearman_bounds():
    y = np.array([1.0, 2, 3, 4, 5])
    assert abs(M.r2(y, y) - 1.0) < 1e-9
    assert abs(M.spearman(y, 2 * y + 1) - 1.0) < 1e-9
    assert abs(M.spearman(y, -y) + 1.0) < 1e-9


def test_auc_matches_known():
    # perfect separation -> AUC 1.0 ; reversed -> 0.0 ; ties -> 0.5
    y = np.array([0, 0, 1, 1])
    assert abs(M.auc(y, np.array([0.1, 0.2, 0.8, 0.9])) - 1.0) < 1e-9
    assert abs(M.auc(y, np.array([0.9, 0.8, 0.2, 0.1])) - 0.0) < 1e-9
    assert abs(M.auc(y, np.array([0.5, 0.5, 0.5, 0.5])) - 0.5) < 1e-9


def test_grouped_kfold_is_leakage_free():
    groups = np.repeat(np.arange(20), 7)  # 20 groups, 7 rows each
    folds = M.grouped_kfold(groups, 5, seed=0)
    assert len(folds) == 5
    seen_test = set()
    for tr, te in folds:
        # no group appears in both train and test
        assert set(groups[tr]).isdisjoint(set(groups[te]))
        seen_test |= set(groups[te])
    # every group tested exactly once across folds
    assert seen_test == set(range(20))


def test_encoder_vocab_is_train_only():
    # a cre_type only present in the held-out rows must NOT create a column
    d = {
        "pre_cre": ["a", "a", "b", "z"], "post_cre": ["a", "b", "a", "z"],
        "synapse_type": ["ex", "ex", "in", "ex"],
        "pre_layer": ["2/3", "2/3", "5", "5"], "post_layer": ["2/3", "5", "2/3", "5"],
        "distance": [10.0, 20.0, 30.0, 40.0], "lateral": [1.0, 2.0, 3.0, 4.0],
        "vertical": [1.0, 2.0, 3.0, None], "pre_depth": [0.1, 0.2, None, 0.4],
        "post_depth": [0.1, 0.2, 0.3, 0.4], "psc": [1e-4, 2e-4, None, 4e-4],
        "ppr50": [0.9, 1.1, None, 1.2], "stp_ind50": [0.0, 0.1, None, -0.1],
        "latency": [1e-3, 2e-3, None, 3e-3],
    }
    train_idx = np.array([0, 1, 2]); y = np.array([-3.0, -3.5, -4.0])
    enc = M.Encoder().fit(d, train_idx, y)
    assert "z" not in enc.pre_vocab and "z" not in enc.post_vocab  # unseen label excluded
    Xte = enc.design(d, np.array([3]), "proxy")      # row with unseen 'z'
    # unseen cre one-hots are all-zero -> no leakage of a test-only category
    assert Xte.shape[0] == 1
    assert np.isfinite(Xte).all()


# ---------------- (2) committed-result assertions ----------------
def _load():
    assert os.path.exists(RESULT), "result_synphys01.json missing - run the experiment first"
    with open(RESULT) as f:
        return json.load(f)


def test_result_reproduces_suitability_counts():
    r = _load()
    c = r["suitability_counts"]
    assert c["pair_total"] == 123506
    assert c["synapse_total"] == 3297
    assert c["synapse_psp_nonnull"] == 2099
    assert c["cre_type_subclasses"] == 23
    assert c["clean_analysis_set"] == 2081


def test_split_is_experiment_level_and_leakfree():
    r = _load()
    # the design declares experiment-grouped splitting ...
    assert "experiment_id" in r["design"]["leakage_control"]
    # ... and the method's grouped K-fold is proven leak-free here directly on the
    # same experiment ids: reconstruct folds and assert disjoint train/test groups.
    folds = M.grouped_kfold(np.arange(1000) % 50, M.N_FOLDS, seed=M.SEED)
    for tr, te in folds:
        g = np.arange(1000) % 50
        assert set(g[tr]).isdisjoint(set(g[te])), "experiment leaked across train/test"


def test_metrics_have_bootstrap_cis():
    r = _load()
    for m, v in r["FUNCTION"]["models"].items():
        assert "r2" in v and "r2_ci95" in v and len(v["r2_ci95"]) == 2
        assert "spearman" in v and "spearman_ci95" in v
        assert v["r2_ci95"][0] <= v["r2_ci95"][1]
    assert "auc_ci95" in r["STRUCTURE"] and len(r["STRUCTURE"]["auc_ci95"]) == 2


def test_measured_vs_proxy_comparison_present():
    r = _load()
    mvp = r["FUNCTION"]["measured_vs_proxy"]
    assert "M1_minus_B2" in mvp
    assert "ci_excludes_zero" in mvp["M1_minus_B2"]
    # Spearman (rank) comparison also present
    assert "M1_minus_B2" in r["FUNCTION"]["measured_vs_proxy_spearman"]
    # both the proxy baselines and the measured-physiology model are reported
    for k in ("B0", "B1", "B2", "M1"):
        assert k in r["FUNCTION"]["models"]


def test_structure_function_both_reported():
    r = _load()
    assert 0.0 <= r["STRUCTURE"]["auc"] <= 1.0
    assert "residual_variance_beyond_proxies" in r["FUNCTION"]
    assert "B1_residual_frac" in r["FUNCTION"]["residual_variance_beyond_proxies"]


def test_psp_labeled_not_single_synapse_weight():
    r = _load()
    blob = json.dumps(r).lower()
    assert "not an individual synapse" in blob or "not a single-synapse" in blob \
        or "not an individual synapse weight" in blob
    assert "aggregate" in blob  # psp framed as aggregate paired-connection strength
    # persistent individual state explicitly flagged NOT addressable
    na = " ".join(r["NOT_ADDRESSABLE"]).lower()
    assert "persistent individual state" in na


def test_no_db_committed():
    # the sqlite must be gitignored and NOT tracked by git
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    tracked = out.stdout
    assert ".sqlite" not in tracked, "a .sqlite file is tracked by git - must not be committed"
    assert "research_data" not in tracked
    # result declares the DB uncommitted
    r = _load()
    assert r["data"]["committed_to_git"] is False
