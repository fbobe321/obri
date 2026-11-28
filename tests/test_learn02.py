#!/usr/bin/env python3
"""Tests for EXP-LEARN02 (better biological learning target: task-evoked maps + kinematics).

Offline: exercises the deterministic modeling utilities and validates the committed
result_learn02.json for structure, internal consistency, and honesty-boundary fields.
No network, no streaming. Run: .venv/bin/python -m pytest tests/test_learn02.py -q
"""
import os, json, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-LEARN02", "exp_learn02.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-LEARN02", "result_learn02.json")

spec = importlib.util.spec_from_file_location("exp_learn02", EXP)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


# ---------------- deterministic modeling utilities ----------------
def test_ridge_recovers_linear_signal():
    rng = np.random.default_rng(0)
    n, d = 200, 8
    X = rng.normal(size=(n, d))
    w = rng.normal(size=d)
    y = X @ w + 0.1 * rng.normal(size=n)
    tr, te = slice(0, 150), slice(150, None)
    m = mod.ridge_fit(X[tr], y[tr], lam=1.0)
    pred = mod.ridge_pred(m, X[te])
    r2 = mod.r2_oos(y[te], pred, m["ymean"])
    assert r2 > 0.9, r2  # strong linear signal must be recovered out-of-sample


def test_r2_mean_predictor_is_zero():
    y = np.array([1.0, 2, 3, 4, 5])
    assert abs(mod.r2_oos(y, np.full_like(y, y.mean()), y.mean())) < 1e-9


def test_r2_negative_for_bad_predictor():
    rng = np.random.default_rng(1)
    y = rng.normal(size=100)
    bad = -y  # anti-correlated
    assert mod.r2_oos(y, bad, y.mean()) < 0


def test_pearson_bounds_and_nan_handling():
    rng = np.random.default_rng(2)
    a = rng.normal(size=50)
    assert abs(mod.pearson(a, a) - 1.0) < 1e-9
    assert abs(mod.pearson(a, -a) + 1.0) < 1e-9
    assert np.isnan(mod.pearson(np.ones(5), np.arange(5)))  # constant vector -> nan


def test_zscore_cols():
    rng = np.random.default_rng(3)
    X = rng.normal(5, 3, size=(100, 4))
    Z = mod.zscore_cols(X)
    assert np.allclose(Z.mean(0), 0, atol=1e-6)
    assert np.allclose(Z.std(0), 1, atol=1e-2)


def test_ridge_is_deterministic():
    rng = np.random.default_rng(4)
    X = rng.normal(size=(60, 5)); y = rng.normal(size=60)
    m1 = mod.ridge_fit(X, y); m2 = mod.ridge_fit(X, y)
    assert np.allclose(m1["w"], m2["w"])


# ---------------- result JSON: structure + honesty + consistency ----------------
def _load():
    assert os.path.exists(RESULT), "result_learn02.json not present -- run exp_learn02.py first"
    return json.load(open(RESULT))


def test_result_core_fields():
    r = _load()
    assert r["experiment"] == "EXP-LEARN02"
    assert r["license"] == "CC-BY-4.0"
    assert r["evidence_class_ceiling"] == "held_out_biological_prediction + cross_session_biological_generalization"
    # honesty boundary must be explicit
    for nc in ("causal_biological_validation", "individual_specific_memory_state_preservation",
               "memory_engram", "mind_upload"):
        assert nc in r["not_claimed"]
    # no raw-stack materialization claim
    assert "NEVER materialized" in r["streaming_note"]


def test_gate_verdict_present_with_evidence():
    r = _load()
    # the gate verdict + each of a-e must be present whether or not STEP 2 ran
    for k in ("GATE_a_signal", "GATE_b_separation", "GATE_c_learning_distinction",
              "GATE_d_differs_from_learn01", "GATE_e_persistence"):
        assert k in r, k
        assert "PASS" in r[k] and isinstance(r[k]["PASS"], bool)
    assert "gate_summary" in r and "gate_pass" in r
    assert "verdict" in r


def test_gate_pass_consistency():
    r = _load()
    gs = r["gate_summary"]
    assert r["gate_pass"] == all(gs.values())
    # if gate passed, STEP 2 must have run and recorded a verdict
    if r["gate_pass"]:
        assert "step2" in r and "verdict" in r["step2"]
    else:
        assert "GATE FAILED" in r["verdict"] or "INCONCLUSIVE" in r["verdict"]


def test_signal_evidence_is_real_if_signal_claimed():
    r = _load()
    a = r["GATE_a_signal"]
    rel = a["evoked_map_reliability"]["mean_split_half_map_r"]
    null = a["evoked_map_reliability"]["mean_region_shuffled_null_r"]
    # reliability must exceed the shuffle null whenever (a) passes
    if a["PASS"]:
        assert rel > null + 0.2
        bk = a["best_kinematic"]
        dd = a["single_trial_kinematic_decode_heldout_trials"][bk]
        assert dd["r2"] > 0 and dd["r2"] > dd["shuffle_r2"]


def test_differs_from_learn01():
    r = _load()
    d = r["GATE_d_differs_from_learn01"]
    assert d["structural_difference"] is True
    assert "success-RATE" in d["learn01_target"] or "success-rate" in d["learn01_target"].lower()
    assert "evoked" in d["learn02_target"].lower()


def test_step2_confound_controls_present_if_run():
    r = _load()
    if not r.get("gate_pass"):
        return
    s2 = r["step2"]
    for k in ("WITHOUT_learned_state", "WITH_learned_state_blue", "WITH_uv_drift_surrogate",
              "WITH_session_index_decoy", "WITH_subject_permuted_mean_r2"):
        assert k in s2, k
    # a POSITIVE verdict must beat baseline AND UV drift AND decoy (no manufactured claim)
    if s2["verdict"].startswith("STEP2 POSITIVE"):
        assert s2["with_minus_without_r2"] > 0
        assert s2["with_minus_uv_r2"] > 0
        assert s2["with_minus_decoy_r2"] > 0


def test_bounded_streaming_budget():
    r = _load()
    # bounded: must not have ballooned into a bulk download (sanity ceiling well under the 8 TB dataset)
    assert r.get("streamed_MB", 0) < 4000
    assert r.get("runtime_s", 0) < 1200


if __name__ == "__main__":
    import sys
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    fail = 0
    for fn in fns:
        try:
            fn(); print("PASS", fn.__name__)
        except Exception as e:
            fail += 1; print("FAIL", fn.__name__, "->", repr(e))
    print(f"\n{len(fns)-fail}/{len(fns)} passed")
    sys.exit(1 if fail else 0)
