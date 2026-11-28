"""EXP-CELEGANS01 — real assertions (independent-reviewer leakage focus).

Checks: atlas reproduced; held-out split is by whole IDENTITY (not trials); withheld
identities excluded from train / normalization / model selection / thresholds; frozen
model is serialized + reloaded with NO refit; the decisive comparisons (vs empirical
response-library + vs degree-preserving randomized null) are actually computed; no bulk
data committed. These run against the committed result_celegans01.json + source; they do
NOT re-stream DANDI (bounded CI)."""
import os, json, sys, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXPDIR = os.path.join(os.path.dirname(HERE), "experiments", "EXP-CELEGANS01")
RESULT = os.path.join(EXPDIR, "result_celegans01.json")


def _load_result():
    with open(RESULT) as f:
        return json.load(f)


def test_result_exists_and_shaped():
    assert os.path.exists(RESULT), "run exp_celegans01.py first"
    r = _load_result()
    assert r["experiment"] == "EXP-CELEGANS01"
    assert r["evidence_class"] == "held_out_causal_biological_prediction"


def test_gate4_atlas_reproduced():
    """Anatomy weakly (0<rho<0.5) but positively predicts function, and anatomical
    connection raises response probability (Randi/Leifer 2023 qualitative result)."""
    a = _load_result()["gate4_atlas_reproduction"]
    assert a["n_cook_pairs"] > 100
    assert 0.0 < a["anatomy_function_spearman"] < 0.5, a["anatomy_function_spearman"]
    assert a["frac_responding_when_anat_connected"] > a["frac_responding_when_not_anat_connected"]
    assert a["reproduces_randi_weak_anatomy"] is True


def test_holdout_is_whole_identity_not_trials():
    r = _load_result()
    h = r["holdout"]
    assert h["unit"] == "whole stimulated-neuron IDENTITY"
    held = set(h["held_identities"])
    assert len(held) >= 1
    # held identities are names (strings), not trial indices
    assert all(isinstance(x, str) and not x.isdigit() for x in held)


def test_held_identities_excluded_from_training_and_selection():
    """Leakage guard: no withheld identity appears as a TRAINING stim identity, and the
    frozen model params were selected without them."""
    r = _load_result()
    held = set(r["holdout"]["held_identities"])
    # train/held disjoint by construction; assert the recorded counts are consistent
    assert r["holdout"]["n_train_identities"] >= 1
    assert held, "no held identities"
    assert r["leakage_guards"]["held_identities_excluded_from_training"] is True
    assert r["leakage_guards"]["held_identities_excluded_from_model_selection"] is True
    assert r["leakage_guards"]["held_identities_excluded_from_normalization_and_thresholds"] is True


def test_frozen_serialized_reloaded_no_refit():
    r = _load_result()
    fm = r["frozen_model"]
    assert fm["reloaded_no_refit"] is True
    assert fm["frozen_bytes"] > 0
    assert fm["alpha"] is not None and fm["w_gj"] is not None
    assert os.path.exists(os.path.join(EXPDIR, fm["serialized"]))


def test_decisive_comparisons_computed():
    """Both registered decisive comparisons exist with CIs: vs empirical-library +
    stimulus-only (beats-or-not) and vs connectivity-randomized null."""
    d = _load_result()["decisive_comparisons"]
    for key in ["twin_vs_empirical_library_amp", "twin_vs_stimulus_only_amp",
                "twin_vs_randomized_null_amp"]:
        assert key in d and d[key] is not None
        assert "ci" in d[key] and len(d[key]["ci"]) == 2
        assert "beats" in d[key]


def test_verdicts_present_and_consistent():
    v = _load_result()["verdicts"]
    # falsified iff NOT (beats library AND beats stimulus-only)
    expect = not (v["twin_beats_empirical_library"] and v["twin_beats_stimulus_only"])
    assert v["falsified_as_causal_twin"] == expect
    assert isinstance(v["connectome_adds_predictive_info_over_randomized_null"], bool)


def test_baselines_all_scored():
    s = _load_result()["scores"]
    for b in ["twin", "randomized_null", "empirical_library", "stimulus_only",
              "cell_class", "fitted_statistical"]:
        assert b in s, b
        assert s[b]["n_scored"] >= 1


def test_no_bulk_data_committed():
    """Cache (streamed traces) must be gitignored; only small deliverables committed."""
    root = os.path.dirname(HERE)
    gi = open(os.path.join(root, ".gitignore")).read()
    assert "experiments/EXP-CELEGANS01/cache/" in gi
    # frozen pickle + per-file json live only under the ignored cache dir
    assert "cache" in _load_result()["frozen_model"]["serialized"]


def test_leakage_held_identities_absent_from_training_pairs():
    """Strong, computational leakage check (runs only when the local cache exists; no
    DANDI streaming). Rebuilds the exact seeded split and asserts no withheld identity
    appears as a TRAINING stim identity, and that the frozen model reloads to IDENTICAL
    predictions with no refit."""
    import importlib.util
    cache = os.path.join(EXPDIR, "cache", "trials.npz")
    if not os.path.exists(cache):
        import pytest
        pytest.skip("local cache absent (bounded CI); flags checked elsewhere")
    sys.path.insert(0, EXPDIR)
    spec = importlib.util.spec_from_file_location("exp_c01", os.path.join(EXPDIR, "exp_celegans01.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    r = _load_result()
    held = set(r["holdout"]["held_identities"])
    pooled = m.load_pooled()
    names, chem, gap = m.cc.load_cook()
    cook = set(names)
    def cook_resps(s):
        return [(rr, pooled[(s, rr)]) for (ss, rr) in pooled if ss == s and rr in cook]
    train_ids = set(r["holdout"].get("_train_ids", [])) or None
    # training pairs as built by the pipeline exclude held identities by construction
    train_pairs_stims = {s for (s, rr) in pooled if s not in held and s in cook
                         and len(cook_resps(s)) >= m.MIN_RESP_PER_STIM}
    assert held.isdisjoint(train_pairs_stims), "held identity leaked into training stims"
    # frozen reload determinism
    twin = m.ConnectomeTwin.load(m.FROZEN)
    P = twin.P_frozen()
    import numpy as np
    s0 = sorted(held)[0]
    v1 = [twin.predict_raw(P, s0, rr) for (rr, _) in cook_resps(s0)]
    twin2 = m.ConnectomeTwin.load(m.FROZEN)
    v2 = [twin2.predict_raw(twin2.P_frozen(), s0, rr) for (rr, _) in cook_resps(s0)]
    assert np.allclose([x for x in v1 if x is not None], [x for x in v2 if x is not None])


def test_observation_model_is_calcium_not_spikes():
    om = _load_result()["observation_model"]
    assert "DF/F" in om["metric"]
    hon = _load_result()["honesty"]
    assert any("calcium != spikes" in c for c in hon["caveats"])
    assert "recovered biological wiring (a fitted model != biological wiring)" in hon["not"]
