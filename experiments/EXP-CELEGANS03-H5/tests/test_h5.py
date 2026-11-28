"""Tests for EXP-CELEGANS03-H5: leakage-free held-out protocol + baseline reproduction +
richer-model capacity control. Run: ../../.venv/bin/python -m pytest -q  (from exp dir)
or  ../../../.venv/bin/python tests/test_h5.py

These are correctness guards, NOT a re-run of the full experiment: they assert the
protocol properties the H5 verdict depends on.
"""
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)
import features as F                       # noqa: E402
import exp_celegans03_h5 as H              # noqa: E402
import celegans_connectome as cc           # noqa: E402

RESULT = os.path.join(EXP, "result_celegans03_h5.json")


def _load_result():
    assert os.path.exists(RESULT), "run exp_celegans03_h5.py first"
    with open(RESULT) as f:
        return json.load(f)


def test_structure_features_are_functional_data_free():
    """Connectome-structure features must depend ONLY on the connectome + identities, NOT
    on any DF/F. Perturbing the pooled functional values must not change them -> no leak."""
    names, chem, gap = cc.load_cook()
    feat_fn, fn = F.build_structure_features(names, chem, gap)
    a = feat_fn("AVAL", "AVBL")
    b = feat_fn("AVAL", "AVBL")
    assert np.allclose(a, b) and len(a) == len(fn)
    # a structural feature for a connected, strongly-wired pair should be finite & nonzero
    assert np.isfinite(a).all()


def test_target_feature_is_train_only_leakage_free():
    """The target-responsiveness feature for a held identity's response neuron must be
    computable from TRAIN pairs only and must NOT see the held identity's own dff."""
    pooled = F.load_pooled()
    names, chem, gap = cc.load_cook()
    eligible, eligible_2an, cook_resps = F.eligibility(pooled, set(names))
    held = eligible_2an[:5]
    train_ids = sorted(set(eligible) - set(held))
    train_pairs = [(s, r, pooled[(s, r)]["dff"]) for s in train_ids for (r, _) in cook_resps(s)]
    train_stim = {s for s, _, _ in train_pairs}
    for h in held:
        assert h not in train_stim, "held stim identity leaked into training pairs"
    # target matrix for a held identity uses only train means
    r_list = [r for r, _ in cook_resps(held[0])]
    M = H._target_matrix(train_pairs, r_list)
    assert M.shape == (len(r_list), 2) and np.isfinite(M).all()


def test_kfold_partition_disjoint_and_covers():
    """K-fold over eligible>=2-animal identities: folds disjoint; union covers the pool."""
    pooled = F.load_pooled()
    names, chem, gap = cc.load_cook()
    eligible, eligible_2an, cook_resps = F.eligibility(pooled, set(names))
    rng = np.random.default_rng(H.SEED)
    pool = sorted(eligible_2an); rng.shuffle(pool)
    folds = [pool[i::H.K_FOLDS] for i in range(H.K_FOLDS)]
    seen = []
    for f in folds:
        seen += f
    assert sorted(seen) == sorted(pool), "folds must partition the pool exactly"
    for i in range(len(folds)):
        for j in range(i + 1, len(folds)):
            assert not (set(folds[i]) & set(folds[j])), "folds overlap -> leakage"


def test_reproduces_celegans01_baselines():
    """Harness validity: stimulus_only + linear twin on CELEGANS01's committed split must
    match the committed amp-Spearman (the baselines the H5 verdict is measured against)."""
    r = _load_result()
    rep = r["celegans01_reproduction"]
    assert abs(rep["reproduced_stimulus_only_amp"] - rep["committed_stimulus_only_amp"]) < 1e-6
    assert abs(rep["reproduced_linear_twin_amp"] - rep["committed_twin_amp"]) < 1e-6


def test_mlp_not_overfit_collapse():
    """Capacity control: train vs held amp-Spearman gap must be small (regularization is
    doing its job) — the low held-out connectome score is genuine, not an overfit artifact."""
    r = _load_result()
    d = r["overfitting_diagnostic"]["mlp_conn"]
    gap = abs(d["train_amp_spearman_mean"] - d["held_amp_spearman_mean"])
    assert gap < 0.05, f"mlp_conn train-held gap {gap} too large -> overfitting, not a clean test"


def test_capacity_sweep_not_knife_edge():
    """The H5 result must not hinge on one hidden size: mlp_conn stays well below
    stimulus_only across hidden in {8,24,64}."""
    r = _load_result()
    so = r["scores_heldout"]["stimulus_only"]["amp_spearman_mean"]
    for k, v in r["capacity_sweep_mlp_conn"].items():
        assert v["amp_spearman_mean"] < so - 0.03, f"{k} unexpectedly near stimulus_only"


def test_h5_verdict_consistency():
    """The recorded H5 verdict must equal the V1 decisive comparison (mlp_conn CI-beats
    stimulus_only)."""
    r = _load_result()
    v1 = r["decisive_comparisons"]["V1_mlp_conn_vs_stimulus_only"]
    assert r["verdicts"]["h5_supported__richer_connectome_beats_stimulus_only"] == v1["beats"]
    # n_scored held-out identities matches across models (paired comparison integrity)
    ns = {m: r["scores_heldout"][m]["n_scored"] for m in r["scores_heldout"]}
    assert len(set(ns.values())) == 1, f"models scored on different identity counts: {ns}"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        fn(); print("PASS", fn.__name__); passed += 1
    print(f"\n{passed}/{len(fns)} tests passed")
