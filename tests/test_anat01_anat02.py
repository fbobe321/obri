#!/usr/bin/env python3
"""Real-assertion tests for EXP-ANAT01 / EXP-ANAT02 (PRD v2.3 Program C).

Enforces the safeguards the director + independent reviewer check:
  * ADP control PRESENT (ANAT01 partial-correlation controlling proximity; the
    synthetic synapse estimator controls ADP).
  * degree-preserving null AND ADP null actually RUN (ANAT02 connectivity pipeline).
  * held-out STIMULUS split exists (not just held-out trials).
  * no-bulk-data: no cached file exceeds the bulk cap; the 51 GB synapse CSV and the
    31 GB digital-twin response matrix are NOT on disk; the readout slice is tiny.
  * evidence ceilings declared and kept distinct from over-claims.
  * the estimators behave correctly on known ground truth (control validation /
    preserved negative).

Runnable with pytest or `python tests/test_anat01_anat02.py`.
"""
import os, sys, json, importlib.util
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CACHE = os.path.join(ROOT, ".anat_data")
A1_JSON = os.path.join(ROOT, "experiments", "EXP-ANAT01", "result_anat01.json")
A2_JSON = os.path.join(ROOT, "experiments", "EXP-ANAT02", "result_anat02.json")
BULK_CAP = 20_000_000


def _load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

a1 = _load_module(os.path.join(ROOT, "experiments", "EXP-ANAT01", "exp_anat01.py"), "exp_anat01")
a2 = _load_module(os.path.join(ROOT, "experiments", "EXP-ANAT02", "exp_anat02.py"), "exp_anat02")


# ---------------- unit tests on the estimators (fast, deterministic) ----------------
def test_adp_control_estimator_separates_proximity_from_like_to_like():
    """Partial-correlation ADP control: a pure-proximity confound must NOT be read as
    a like-to-like effect; a genuine beyond-proximity effect must survive."""
    g = np.random.default_rng(0)
    n = 4000
    adp = g.uniform(0, 1, n)                      # proximity variable
    fsim = 1 - adp + g.normal(0, 0.1, n)          # func sim correlated with proximity
    # pure-proximity synapses: depend ONLY on adp
    syn_prox = 2 * (1 - adp) + g.normal(0, 0.1, n)
    raw, part = a1.like_to_like_estimator(fsim, syn_prox, adp)
    assert raw > 0.3, raw                          # raw correlation is inflated by the confound
    assert abs(part) < 0.1, part                   # ADP control nulls it -> no false like-to-like
    # genuine beyond-proximity effect
    syn_like = 2 * (1 - adp) + 1.5 * fsim + g.normal(0, 0.1, n)
    raw2, part2 = a1.like_to_like_estimator(fsim, syn_like, adp)
    assert part2 > 0.1, part2                       # survives the ADP control


def test_partial_corr_matches_definition():
    g = np.random.default_rng(1)
    z = g.normal(size=2000); x = z + g.normal(0, 0.5, 2000); y = z + g.normal(0, 0.5, 2000)
    assert a1.partial_corr_rank(x, y, z) < a1.spearman(x, y)   # controlling common cause shrinks it


# ---------------- ANAT01 result assertions ----------------
def test_anat01_result_structure_and_ceilings():
    assert os.path.exists(A1_JSON), "run exp_anat01.py first"
    r = json.load(open(A1_JSON))
    assert r["coregistration"]["matched_to_digital_twin_units"] == 190
    real = r["REAL_token_free_result"]
    assert real["evidence_class"] == "retrospective_biological_fit"
    # ADP-control PRESENT on real data (partial correlation controlling soma distance)
    assert "R3_funcsim_vs_sharedarea_controlling_somadist" in real
    assert "partial_controlling_distance" in real["R3_funcsim_vs_sharedarea_controlling_somadist"]
    # real spatial like-to-like effect has a CI
    assert len(real["R1_funcsim_vs_somadist_spearman"]["ci95"]) == 2
    # synapse rule is honestly DATA-BLOCKED, not fabricated
    assert "DATA-BLOCKED" in r["SYNAPSE_rule_status_token_free"]["status"]
    # synthetic pipeline validates: detects effect AND nulls on pure-ADP control
    sv = r["PIPELINE_validation_synthetic"]
    assert sv["case_like_to_like_present"]["detects_like_to_like_beyond_ADP"] is True
    assert sv["case_pure_ADP_control"]["correctly_nulls_when_pure_ADP"] is True
    assert sv["pipeline_valid"] is True
    # no cross-session / causal / memory over-claim
    assert "NOT cross-session" in r["evidence_ceiling"] and "NOT causal" in r["evidence_ceiling"]
    assert "contact count" in sv["hard_rule_enforced"] and "DISTINCT" in sv["hard_rule_enforced"]


# ---------------- ANAT02 result assertions ----------------
def test_anat02_degree_and_adp_nulls_run_with_heldout_stimuli():
    assert os.path.exists(A2_JSON), "run exp_anat02.py first"
    r = json.load(open(A2_JSON))
    pipe = r["PILOT_connectivity_pipeline_synthetic"]
    # degree-preserving null AND ADP null both present in baseline set and in results
    assert "degree_null" in pipe["baselines"] and "ADP_null" in pipe["baselines"]
    for case in ("A_connectivity_matters", "B_pure_ADP_control"):
        rr = pipe["results"][case]["heldout_R2"]
        assert "conn_degree_null" in rr and "conn_ADP_null" in rr and "conn_real" in rr
        assert "stimulus_only" in rr
    # held-out STIMULUS split is declared in the design
    assert "held-out" in pipe["design"].lower() and "stimul" in pipe["design"].lower()
    # CASE A: real beats BOTH competent nulls; CASE B: real does NOT beat the ADP null (preserved negative)
    A = pipe["results"]["A_connectivity_matters"]
    B = pipe["results"]["B_pure_ADP_control"]
    assert A["real_beats_ADP_null"] is True and A["real_beats_degree_null"] is True
    assert B["real_beats_ADP_null"] is False
    assert pipe["pipeline_valid"] is True
    # real token-free part is a held-out biological prediction (held-out NEURONS)
    assert "held_out_biological_prediction" in r["REAL_token_free_result"]["evidence_class"]
    # connectivity on real data is honestly blocked + a power note for the full run
    assert "DATA-BLOCKED" in r["CONNECTIVITY_test_status_token_free"]["status"]
    assert "power_note" in r["CONNECTIVITY_test_status_token_free"]
    # no causal / cross-session / memory over-claim
    ec = r["evidence_ceiling"]
    assert "NOT causal" in ec and "NOT cross-session" in ec and "NOT memory" in ec


def test_anat02_equal_budget_and_preserved_negative_language():
    r = json.load(open(A2_JSON))
    assert any("equal fitting budget" in s.lower() for s in r["safeguards"])
    assert any("preserved negative" in s.lower() for s in r["safeguards"])


# ---------------- no-bulk-data guard ----------------
def test_no_bulk_data_on_disk():
    # cached token-free files must all be small; no 51 GB synapse CSV, no 31 GB responses
    if os.path.isdir(CACHE):
        for f in os.listdir(CACHE):
            p = os.path.join(CACHE, f)
            if os.path.isfile(p):
                assert os.path.getsize(p) <= BULK_CAP, f"bulk file leaked into cache: {f}"
        # the readout embedding must be a RANGED SLICE, not the 213 MB whole matrix
        npz = os.path.join(CACHE, "matched_readout.npz")
        if os.path.exists(npz):
            assert os.path.getsize(npz) < 2_000_000, "readout slice too large -> not a bounded slice"
        # forbidden bulk objects must never be present
        for bad in ("synapses_pni_2.csv", "responses.npy", "readout_weights.npy"):
            assert not os.path.exists(os.path.join(CACHE, bad)), f"forbidden bulk object present: {bad}"


def test_hard_size_caps_in_code():
    # the download guards must enforce a bulk cap (structural, not just convention)
    assert a1.MAX_FILE_BYTES <= 20_000_000 and a2.MAX_FILE_BYTES <= 20_000_000


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        fn(); print("PASS", fn.__name__); passed += 1
    print(f"\n{passed}/{len(fns)} tests passed")
