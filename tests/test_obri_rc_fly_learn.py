"""Tests for the OBRI-RC fly-learning family (EXP-BM-FLY-LEARN, OBRI-RC-FLY-LEARN).

The scoring / discrimination logic is tested on a SMALL SYNTHETIC MB circuit
(`make_synthetic_mb_circuit`), so these are fast and CI-safe (no gitignored connectome data
needed). A real-connectome test is gated on the cached circuit being present. The honesty
invariants (three levels never collapsed; E3-biological always not_evaluable; the task
distinguishes genuine learning from an output-predictor — the TC06 lesson) are asserted here.
"""
import os

import numpy as np
import pytest

from obri_rc import scoring
from obri_rc.leakage import check_no_param_leakage
from obri_rc.tasks_fly_learn import (FLY16_REFERENCE, FlyLearningTask,
                                     MBLearningReconstructor, NonPlasticOutputPredictor,
                                     ReferenceMBLearner, make_synthetic_mb_circuit)
from projectv.circuits.mushroom_body import CACHE


def _syn_task(seed=0):
    """A FlyLearningTask on a small synthetic MB circuit (no connectome data needed)."""
    return FlyLearningTask(circuit=make_synthetic_mb_circuit(seed=seed), n_pn_active=12)


# --------------------------------------------------------------------- public data / honesty
def test_public_data_declares_scope_and_evidence():
    task = _syn_task()
    obs, meta = task.public_training_data()
    assert meta["benchmark_family"] == "fly"
    assert meta["evidence"] == "synthetic_validation"
    assert "circuit" in obs and "protocol" in obs
    # both experiments are public as INPUTS (reference + novel)...
    assert set(obs["protocol"]["experiments"]) == {"reference", "novel"}
    # ...and the documented reference summary is exposed by design (public target).
    assert meta["documented_reference_summary"]["experiment"] == "EXP-FLY16"


def test_three_levels_never_collapsed_and_e3_biological_not_evaluable():
    card = _syn_task().evaluate(ReferenceMBLearner())
    assert set(["E1_output", "E2_functional", "E3_mechanistic"]).issubset(card)
    assert "composite" not in card and "global_score" not in card
    # E3-biological is ALWAYS not_evaluable (no biological fly-learning recording), never faked.
    assert card["E3_mechanistic"]["biological"] == scoring.NOT_EVALUABLE


def test_novel_answer_not_leaked_into_public_protocol():
    task = _syn_task()
    ok, reason = task.integrity_check()
    assert ok and "novel" in reason
    # generic leakage check passes too (no private _truth array exposed verbatim).
    ok2, _ = check_no_param_leakage(task)
    assert ok2
    # the novel reference post-state value must not appear in the public protocol text.
    obs, _ = task.public_training_data()
    proto_str = str(obs["protocol"]["experiments"]["novel"])
    assert str(task._ref["novel"]["after"]["csplus"]) not in proto_str


# --------------------------------------------------------------------- reference learner passes
def test_reference_learner_passes_all_three_levels():
    card = _syn_task().evaluate(ReferenceMBLearner())
    assert card["E1_output"]["reproduced"] is True             # reproduces the post-state
    e2 = card["E2_functional"]
    assert e2["functional_pass"] is True                       # genuinely learns the novel odor
    assert e2["acquisition"]["within_tol"]
    assert e2["retention_curve"]["within_tol"]
    assert e2["retention_curve"]["has_forgetting_dynamics"]    # a real forgetting curve
    assert e2["specificity"]["within_tol"]
    # E3 internal weight-change trace matches the reference MODEL (synthetic ground truth).
    trace = card["E3_mechanistic"]["internal_weight_trace"]
    assert trace["dg_trace_corr_vs_reference_model"] > 0.99
    assert trace["n_synapses_depressed"] > 0


# --------------------------------------------------------------------- the TC06 discriminator
def test_output_predictor_fails_the_learning_specific_probe():
    """The NON-PLASTIC output-predictor emits the documented post-state but cannot learn a NEW
    association -> flat before/after, flat retention, no E3 trace: it must FAIL E2."""
    card = _syn_task().evaluate(NonPlasticOutputPredictor())
    e2 = card["E2_functional"]
    assert e2["functional_pass"] is False
    assert not e2["acquisition"]["within_tol"]                 # before == after (no acquisition)
    assert not e2["retention_curve"]["has_forgetting_dynamics"]  # flat retention
    assert not e2["retention_curve"]["within_tol"]
    # it exposes no weight trace -> E3 internal is not_evaluable (never 0/1).
    assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]["internal_weight_trace"]


def test_task_distinguishes_genuine_learning_from_output_prediction():
    task = _syn_task()
    ref_e2 = task.evaluate(ReferenceMBLearner())["E2_functional"]["functional_pass"]
    null_card = task.evaluate(NonPlasticOutputPredictor())
    null_e2 = null_card["E2_functional"]["functional_pass"]
    assert ref_e2 and not null_e2                              # the task separates the two
    # the discrimination verdict is embedded in every scorecard's E2 block.
    vs = null_card["E2_functional"]["vs_output_predictor"]
    assert vs["task_distinguishes_genuine_learning"] is True
    assert vs["output_predictor_passes_E2_functional"] is False


def test_novel_probe_magnitudes_differ_from_documented_reference():
    """The heart of TC06: the NOVEL association has DISTINCT magnitudes from the documented
    reference-odor summary, so echoing the published numbers gives the wrong novel answer."""
    task = _syn_task()
    ref_odor = task._ref["reference"]["after"]["csplus"]
    novel_odor = task._ref["novel"]["after"]["csplus"]
    # different post-state magnitude on the novel odor (not the memorisable public number)...
    assert not np.isclose(ref_odor, novel_odor, rtol=0.05)
    # ...and a different before (naive) value, so a static predictor's before==after is wrong.
    assert not np.isclose(task._ref["novel"]["before"]["csplus"], novel_odor, rtol=0.05)


# --------------------------------------------------------------------- interface compliance
def test_predict_adapter_satisfies_interface():
    task = _syn_task()
    obs, meta = task.public_training_data()
    cand = ReferenceMBLearner(); cand.fit(obs, meta)
    out = cand.predict(obs["protocol"], dt=None)
    assert isinstance(out, np.ndarray) and out.shape == (2,)   # [csplus, csminus] post-state
    assert isinstance(cand, MBLearningReconstructor)


# --------------------------------------------------------------------- real-connectome headline
@pytest.mark.skipif(not os.path.exists(CACHE),
                    reason="real MB connectome cache not present (gitignored FlyWire/Shiu data)")
def test_real_circuit_output_predictor_passes_e1_but_fails_e2():
    """On the REAL circuit the output-predictor's documented numbers DO match the reference
    post-state (passes E1) but it still cannot learn the novel odor (fails E2) — the full TC06
    point that a correct-stationary-but-non-learning model is caught only by E2."""
    task = FlyLearningTask()                                   # real extract_circuit()
    null = task.evaluate(NonPlasticOutputPredictor())
    assert null["E1_output"]["reproduced"] is True            # echoes the documented post-state
    assert null["E2_functional"]["functional_pass"] is False  # but cannot learn -> caught by E2
    ref = task.evaluate(ReferenceMBLearner())
    assert ref["E1_output"]["reproduced"] and ref["E2_functional"]["functional_pass"]
    # the documented reference summary the predictor echoes is the committed FLY16 result.
    assert FLY16_REFERENCE["discrimination_csplus_vs_csminus_ratio"] == 28.7
