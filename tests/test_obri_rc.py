"""Tests for the OBRI Reconstruction Challenge benchmark core (EXP-BM01)."""
import numpy as np

from obri_rc import scoring
from obri_rc.baselines import NullReconstructor
from obri_rc.interface import Reconstructor
from obri_rc.leakage import check_no_param_leakage
from obri_rc.task import HiddenStateTask


def test_scoring_corr_and_nrmse():
    x = np.linspace(0, 1, 50)
    assert scoring.corr(x, 2 * x + 1) > 0.999          # corr invariant to affine
    assert scoring.nrmse(x, x) < 1e-9
    assert scoring.corr(x, -x) < -0.999


def test_score_mechanisms_not_evaluable_without_report():
    out = scoring.score_mechanisms(None, {"W": np.eye(3)}, {"W": "matrix"})
    assert scoring.NOT_EVALUABLE in out


def test_score_mechanisms_perfect_on_truth():
    W = np.random.default_rng(0).normal(size=(4, 4))
    out = scoring.score_mechanisms({"W": W, "tau_Ca": 500.0},
                                   {"W": W, "tau_Ca": 500.0},
                                   {"W": "matrix", "tau_Ca": "scalar"})
    assert out["W"]["corr"] > 0.999 and out["W"]["rel_err"] < 1e-9
    assert out["tau_Ca"]["rel_err"] < 1e-9


def test_leakage_check_passes_on_task():
    ok, reason = check_no_param_leakage(HiddenStateTask(seed=0))
    assert ok, reason


def test_leakage_check_catches_injected_param():
    task = HiddenStateTask(seed=0)
    orig = task.public_training_data

    def leaky():
        obs, meta = orig()
        meta = dict(meta); meta["secret_W"] = task._truth.W   # inject hidden param
        return obs, meta
    task.public_training_data = leaky
    ok, reason = check_no_param_leakage(task)
    assert not ok and "W" in reason


def test_null_reconstructor_floors_e1():
    task = HiddenStateTask(seed=1)
    card = task.evaluate(NullReconstructor())
    assert abs(card["E1_output"]["corr"]) < 0.3            # no stimulus info -> ~floor
    assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]  # null reports no mechanisms


def test_profile_has_three_levels_and_no_global_score():
    card = scoring.profile({"corr": 0.9}, {"corr": 0.8}, {"W": {"corr": 0.4}})
    assert set(["E1_output", "E2_functional", "E3_mechanistic"]).issubset(card)
    assert "composite" not in card and "global_score" not in card


def test_interface_is_abstract():
    class Incomplete(Reconstructor):
        pass
    try:
        Incomplete()
        assert False, "should not instantiate without fit/predict"
    except TypeError:
        pass


def test_new_tasks_pass_leakage_and_have_public_data():
    from obri_rc.task import SanityTask, LearningTask
    for task in (SanityTask(seed=0), LearningTask(seed=0)):
        ok, reason = check_no_param_leakage(task)
        assert ok, f"{task.task_id}: {reason}"
        obs, meta = task.public_training_data()
        assert "scorable_levels" in meta and "mechanism_specs" in meta


def test_learning_task_metadata_declares_tier3_learning():
    from obri_rc.task import LearningTask
    t = LearningTask(seed=0)
    assert t.tier == 3
    _, meta = t.public_training_data()
    assert set(meta["mechanism_specs"]) == {"eta", "tau_forget"}
