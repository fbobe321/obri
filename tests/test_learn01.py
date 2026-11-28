"""Tests for EXP-LEARN01 — biological learned-state checkpoint recovery (DANDI 001425).

Real assertions against the committed result_learn01.json + the experiment source:
 - the GATE checks the learning-curve RISE (and either stops or proceeds correctly),
 - the learned-state WITH-vs-WITHOUT comparison exists on held-out data,
 - the 4 confound discriminators are present with verdicts,
 - held-out later-in-time AND leave-subject-out schemes are present,
 - no-bulk-data guardrail (bounded streaming; raw stacks never materialized),
 - honesty guardrails (evidence ceiling; no causal/engram/memory-preservation claim),
 - no fake-session splitting; CC-BY provenance.

Run: .venv/bin/python -m pytest tests/test_learn01.py -q   (or execute directly)
"""
import json, os, re
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPDIR = os.path.join(ROOT, "experiments", "EXP-LEARN01")
RESULT = os.path.join(EXPDIR, "result_learn01.json")
SCRIPT = os.path.join(EXPDIR, "exp_learn01.py")


@pytest.fixture(scope="module")
def res():
    assert os.path.exists(RESULT), "result_learn01.json missing — run exp_learn01.py first"
    return json.load(open(RESULT))


@pytest.fixture(scope="module")
def src():
    return open(SCRIPT).read()


# ---------------- GATE: learning-curve rise ----------------
def test_gate_present_and_checks_curve_rise(res):
    g = res["gate"]
    assert "gate_pass" in g and isinstance(g["gate_pass"], bool)
    # the gate must be computed from the learning curve: SR gain / RT / slope criteria
    assert "learners_any_criterion" in g and "learners_success_rate" in g
    assert "n_gate_subjects" in g and g["n_gate_subjects"] >= 10
    assert "criterion" in g and ("gain" in g["criterion"].lower() or "slope" in g["criterion"].lower())
    # per-subject learning curve rows exist with early vs late comparison
    rows = g["per_subject"]
    assert len(rows) == g["n_gate_subjects"]
    r0 = rows[0]
    for k in ("early_sr", "late_sr", "sr_gain", "rt_gain", "sr_slope"):
        assert k in r0


def test_gate_fraction_reported(res):
    g = res["gate"]
    assert g["fraction_learning"] is not None
    assert 0.0 <= g["fraction_learning"] <= 1.0


def test_gate_outcome_consistent(res):
    """If the gate fails the experiment must have STOPPED; if it passes the modeling must exist."""
    g = res["gate"]
    if not g["gate_pass"]:
        assert "GATE FAILED" in res["verdict"].upper() or "STOP" in res["verdict"].upper()
        assert "held_out_later_in_time" not in res
    else:
        assert "held_out_later_in_time" in res
        assert "leave_subject_out" in res


# ---------------- WITH vs WITHOUT learned state ----------------
pytestmark_gatepass = pytest.mark.skipif(False, reason="")


def _gatepassed(res):
    return res["gate"]["gate_pass"]


def test_with_vs_without_comparison(res):
    if not _gatepassed(res):
        pytest.skip("gate failed — modeling not run (correctly)")
    later = res["held_out_later_in_time"]["results"]
    for key in ("BASE_without_state", "WITH_learned_state", "DECOY_session_index", "UV_drift_surrogate"):
        assert key in later, f"missing model {key}"
        assert "r2" in later[key] and "r" in later[key]
    loso = res["leave_subject_out"]["results"]
    assert "BASE_without_state" in loso and "WITH_learned_state" in loso
    # explicit WITH-minus-BASE deltas present with CIs
    assert "with_minus_base_r2_CI95" in res["leave_subject_out"]
    assert len(res["leave_subject_out"]["with_minus_base_r2_CI95"]) == 2


# ---------------- 4 confound discriminators ----------------
def test_four_discriminators_present_with_verdicts(res):
    if not _gatepassed(res):
        pytest.skip("gate failed")
    disc = res["confound_discriminators"]
    for k in ("a_curve_shape", "b_session_index_decoy", "c_subject_specific", "d_uv_drift_control"):
        assert k in disc, f"missing discriminator {k}"
        assert "interpretation" in disc[k]
        assert "verdict" in disc[k] and disc[k]["verdict"] is not None
    # (b) decoy explicitly compares WITH vs session-index
    assert "with_r2" in disc["b_session_index_decoy"]["leave_subject_out"]
    assert "decoy_r2" in disc["b_session_index_decoy"]["leave_subject_out"]
    # (c) subject-specific uses a permutation p-value
    assert "p_value" in disc["c_subject_specific"]
    # (d) UV drift control compares blue vs UV
    assert "uv_with_r2" in disc["d_uv_drift_control"]["leave_subject_out"]


def test_held_out_schemes_and_stability(res):
    if not _gatepassed(res):
        pytest.skip("gate failed")
    assert "scheme" in res["held_out_later_in_time"]
    assert "later" in res["held_out_later_in_time"]["scheme"].lower()
    # leave-subject-out present
    assert res["leave_subject_out"]["results"]
    # latent stability (reproducibility) present
    st = res["latent_stability"]
    assert "within_session_split_half_power_r" in st


# ---------------- no-bulk-data guardrail ----------------
def test_no_bulk_data(res):
    # streamed volume must be small (bounded) — far below any raw-stack download
    assert "streamed_MB" in res
    assert res["streamed_MB"] < 2000, f"streamed {res['streamed_MB']} MB too large — bounded streaming violated"
    assert "raw" in res.get("streaming_note", "").lower()


def test_source_never_reads_raw_stacks(src):
    # the experiment must read analysis-ready dF/F, NOT the raw widefield stacks
    assert "DfOverF/dFF" in src
    assert "widefield_blue/data" not in src and "widefield_UV/data" not in src, \
        "must NOT materialize raw widefield stacks"


def test_no_fake_session_splitting(src):
    # held-out is by TIME (day) and by SUBJECT — never by splitting one recording into fake sessions
    assert "leave" in src.lower() and "subject" in src.lower()
    assert "day_arr" in src  # time-based split exists


# ---------------- honesty guardrails ----------------
def test_evidence_ceiling_and_scope(res):
    assert res["evidence_class_ceiling"].startswith("held_out_biological_prediction")
    nc = res["not_claimed"]
    for forbidden in ("causal_biological_validation", "individual_specific_memory_state_preservation"):
        assert forbidden in nc
    assert "mind_upload" in nc or "memory_engram" in nc


def test_provenance(res):
    assert res["license"] == "CC-BY-4.0"
    assert res["dandiset"] == "DANDI:001425"


def test_verdict_is_honest_about_drift(res):
    # verdict must explicitly address drift/negative/positive — not a bare 'learning proven' claim
    v = res["verdict"].lower()
    assert any(w in v for w in ("negative", "drift", "positive", "data-limited", "gate failed"))
    assert "proved" not in v and "mind upload" not in v


if __name__ == "__main__":
    import sys
    r = json.load(open(RESULT))
    s = open(SCRIPT).read()
    fails = []
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            import inspect
            args = inspect.signature(fn).parameters
            try:
                if "res" in args and "src" in args:
                    fn(r, s)
                elif "res" in args:
                    fn(r)
                elif "src" in args:
                    fn(s)
                else:
                    fn()
                print("PASS", name)
            except Exception as e:
                # pytest.skip raises Skipped; treat as skip
                if type(e).__name__ == "Skipped":
                    print("SKIP", name, "-", e)
                else:
                    print("FAIL", name, "-", repr(e)); fails.append(name)
    print("\n%d failures" % len(fails))
    sys.exit(1 if fails else 0)
