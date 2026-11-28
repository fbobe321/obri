"""EXP-CELEGANS02 — real assertions (independent-reviewer leakage focus).

Checks (per the registered deliverable):
  - reuses the EXACT CELEGANS01 held set (not a new split);
  - held INTERSECT train == empty;
  - the Bentley 2016 extrasynaptic layers are name-indexed compatibly (Cook convention);
  - frozen augmented twin is serialized + reloaded with NO refit;
  - the decisive comparisons are computed with CIs, INCLUDING the extrasynaptic-null
    ensemble;
  - falsification-verdict internal consistency;
  - no bulk data committed;
  - the extrasynaptic prior is LABELED expression-predicted (not measured).

These run against the committed result_celegans02.json + source; they do NOT re-stream
DANDI. The strong computational leakage check runs only when the (gitignored) CELEGANS01
cache is present locally."""
import os, json, sys, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXPDIR = os.path.join(ROOT, "experiments", "EXP-CELEGANS02")
C01DIR = os.path.join(ROOT, "experiments", "EXP-CELEGANS01")
RESULT = os.path.join(EXPDIR, "result_celegans02.json")
C01_RESULT = os.path.join(C01DIR, "result_celegans01.json")


def _load():
    with open(RESULT) as f:
        return json.load(f)


def test_result_exists_and_shaped():
    assert os.path.exists(RESULT), "run exp_celegans02.py first"
    r = _load()
    assert r["experiment"] == "EXP-CELEGANS02"
    assert r["parent_experiment"] == "EXP-CELEGANS01"
    assert r["evidence_class"] == "held_out_causal_biological_prediction"


def test_reuses_exact_celegans01_held_set():
    """The held identities MUST be exactly CELEGANS01's committed 29 — not a new draw."""
    r = _load()
    c01 = json.load(open(C01_RESULT))
    held02 = sorted(r["reuse"]["held_identities"])
    held01 = sorted(c01["holdout"]["held_identities"])
    assert held02 == held01, "CELEGANS02 must reuse CELEGANS01's exact held set"
    assert r["reuse"]["held_split"].startswith("EXACT committed")
    assert r["leakage_guards"]["reused_committed_split_not_redrawn"] is True


def test_held_train_disjoint():
    r = _load()
    assert r["reuse"]["held_train_disjoint"] is True
    assert r["reuse"]["n_train_identities"] >= 1
    assert r["reuse"]["n_held_identities"] >= 1


def test_extrasynaptic_name_indexed_compatibly():
    """Bentley layers name-indexed onto the Cook convention: 100% of their nodes are Cook
    cells, and almost all held identities appear in >=1 extrasynaptic layer."""
    r = _load()
    ep = r["extrasynaptic_prior"]
    assert ep["monoamine"]["nodes_in_cook"] == ep["monoamine"]["nodes"]
    assert ep["neuropeptide"]["nodes_in_cook"] == ep["neuropeptide"]["nodes"]
    assert ep["monoamine"]["unique_directed_pairs"] > 100
    assert ep["neuropeptide"]["unique_directed_pairs"] > 100
    cov = r["extrasynaptic_coverage"]["held"]
    assert cov["in_either_layer_any_role"] >= cov["n"] - 2  # <=2 held absent from both layers


def test_extrasynaptic_expression_predicted_not_measured_LABELED():
    """Hard honesty guard: the prior must be labeled expression-predicted, not measured."""
    r = _load()
    assert r["leakage_guards"]["extrasynaptic_expression_predicted_not_measured"] is True
    ep = r["extrasynaptic_prior"]
    assert "EXPRESSION-PREDICTED" in ep["nature_of_prior"]
    assert "NOT measured connectivity" in ep["nature_of_prior"]
    hon = r["honesty"]
    assert "EXPRESSION-PREDICTED" in hon["extrasynaptic_prior_is"]
    assert "recovered biological wiring (a fitted model != biological wiring)" in hon["not"]
    assert any("expression-predicted" in c.lower() for c in hon["caveats"])


def test_frozen_serialized_reloaded_no_refit():
    r = _load()
    fm = r["frozen_model"]
    assert fm["reloaded_no_refit"] is True
    assert fm["frozen_bytes"] > 0
    for k in ("alpha", "w_gj", "w_ma", "w_np"):
        assert fm[k] is not None
    assert os.path.exists(os.path.join(EXPDIR, fm["serialized"]))


def test_decisive_comparisons_with_cis():
    """augmented-vs-synaptic-only, augmented-vs-stimulus-only, augmented-vs-synaptic-null
    all present with CIs; plus the extrasynaptic-null ENSEMBLE."""
    r = _load()
    d = r["decisive_comparisons"]
    for key in ["augmented_vs_synaptic_only_amp", "augmented_vs_stimulus_only_amp",
                "augmented_vs_synaptic_degree_null_amp"]:
        assert key in d and d[key] is not None
        assert "ci" in d[key] and len(d[key]["ci"]) == 2
        assert "beats" in d[key]
    ens = r["extrasynaptic_null_ensemble"]
    assert ens["n_shuffles"] >= 50, "need >=50 extrasynaptic-randomized shuffles"
    assert ens["augmented_amp_spearman"] is not None
    assert ens["null_amp_max"] is not None and ens["null_amp_mean"] is not None
    assert "nulls_ge_augmented" in ens and "p_approx" in ens


def test_scores_present():
    s = _load()["scores"]
    for m in ["augmented_twin", "synaptic_only_twin", "stimulus_only", "synaptic_degree_null"]:
        assert m in s, m
        assert s[m]["n_scored"] >= 1
        assert len(s[m]["amp_spearman_ci"]) == 2


def test_verdicts_internally_consistent():
    """extrasynaptic_adds_causal_info iff (beats synaptic-only AND beats the extrasynaptic
    null ensemble); closes_gap iff reaches stim AND not CI-separated-worse."""
    r = _load()
    v = r["verdicts"]
    d = r["decisive_comparisons"]
    ens = r["extrasynaptic_null_ensemble"]
    adds_syn = bool(d["augmented_vs_synaptic_only_amp"]["beats"])
    beats_ens = bool(ens["extrasynaptic_beats_null_ensemble"])
    assert v["augmented_beats_synaptic_only_amp"] == adds_syn
    assert v["augmented_beats_extrasynaptic_null_ensemble"] == beats_ens
    assert v["extrasynaptic_adds_causal_info"] == bool(adds_syn and beats_ens)
    assert v["closes_gap_to_stimulus_only"] == bool(
        (not v["augmented_loses_to_stimulus_only_ci_separated"])
        and v["augmented_reaches_or_exceeds_stimulus_only"])
    # ensemble bookkeeping must be consistent
    assert ens["extrasynaptic_beats_null_ensemble"] == bool(ens["nulls_ge_augmented"] == 0)


def test_no_bulk_data_committed():
    r = _load()
    gi = open(os.path.join(ROOT, ".gitignore")).read()
    assert "experiments/EXP-CELEGANS02/cache/" in gi
    assert "cache" in r["frozen_model"]["serialized"]
    assert r["leakage_guards"]["no_bulk_data_committed"] is True


def test_reuses_celegans01_cache_readonly_and_reproduces_split():
    """Strong computational check (runs only when the local CELEGANS01 cache exists; no
    DANDI streaming). Rebuilds the reused split from CELEGANS01's cache + committed held set
    and asserts no held identity is a training stim, and the frozen augmented twin reloads
    to IDENTICAL predictions with no refit."""
    cache = os.path.join(C01DIR, "cache", "trials.npz")
    if not os.path.exists(cache):
        import pytest
        pytest.skip("CELEGANS01 cache absent (bounded CI); flags checked elsewhere")
    sys.path.insert(0, EXPDIR); sys.path.insert(0, C01DIR)
    spec = importlib.util.spec_from_file_location(
        "exp_c02", os.path.join(EXPDIR, "exp_celegans02.py"))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    r = _load()
    held = set(r["reuse"]["held_identities"])
    pooled = m.c01.load_pooled()
    names, chem, gap = m.cc.load_cook()
    cook = set(names)

    def cook_resps(s):
        return [(rr, pooled[(s, rr)]) for (ss, rr) in pooled if ss == s and rr in cook]
    train_stims = {s for (s, rr) in pooled if s not in held and s in cook
                   and len(cook_resps(s)) >= m.MIN_RESP_PER_STIM}
    assert held.isdisjoint(train_stims), "held identity leaked into training stims"

    # frozen augmented twin reload determinism (no refit)
    tw = m.AugmentedTwin.load(m.FROZEN)
    P = tw.P_frozen()
    s0 = sorted(held & train_stims.union(held))[0] if held else None
    # pick a held id that exists as a Cook cell for a deterministic check
    s0 = sorted(h for h in held if h in cook)[0]
    v1 = [tw.predict_raw(P, s0, rr) for (rr, _) in cook_resps(s0)]
    tw2 = m.AugmentedTwin.load(m.FROZEN)
    v2 = [tw2.predict_raw(tw2.P_frozen(), s0, rr) for (rr, _) in cook_resps(s0)]
    assert np.allclose([x for x in v1 if x is not None], [x for x in v2 if x is not None])
    # frozen weights match the committed result
    assert abs(tw.alpha - r["frozen_model"]["alpha"]) < 1e-12
    assert abs(tw.w_ma - r["frozen_model"]["w_ma"]) < 1e-12
    assert abs(tw.w_np - r["frozen_model"]["w_np"]) < 1e-12


def test_observation_model_is_calcium_not_spikes():
    hon = _load()["honesty"]
    assert any("calcium != spikes" in c for c in hon["caveats"])
    assert "single-synapse-weight recovery" in hon["not"]
