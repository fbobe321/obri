"""Tests for the OBRI-RC fly family (EXP-BM-FLY, OBRI-RC-FLY-STRUCT).

Scoring/discrimination logic is tested with lightweight stub candidates (no Brian2 / no
external/shiu needed, so these are fast and CI-safe). The actual Shiu baseline run lives in
experiments/EXP-BM-FLY/run_fly_benchmark.py. The honesty invariants (E2/E3 never faked,
three levels never collapsed) are asserted here.
"""
import numpy as np

from obri_rc import scoring
from obri_rc.leakage import check_no_param_leakage
from obri_rc.tasks_fly import (NEU_SUGAR, FlyReconstructor, FlyStructReproductionTask,
                               NullFlyReconstructor)


class FakeGoodFly(FlyReconstructor):
    """Stub candidate that returns statistics matching the reference reproduction, as a real
    independently-run fly model would. Stands in for ShiuFlyReconstructor in fast tests."""
    name = "fake-good"

    def run_protocol(self, protocol):
        return {"spikes_per_trial": 13839.0, "total_spikes": 13839, "n_run": 1,
                "n_neurons_fired": 388, "driven_rate_hz": 150.5,
                "top_active_ids": list(NEU_SUGAR) + [111, 222, 333, 444]}


def test_public_data_pins_connectome_and_counting_convention():
    task = FlyStructReproductionTask()
    obs, meta = task.public_training_data()
    p = obs["protocol"]
    assert p["connectome_release"] == "630"
    assert p["n_activated"] == 21 == len(p["neu_exc"])
    assert "counting_convention" in p and "weighted" in p["counting_convention"]
    assert meta["benchmark_family"] == "fly"
    assert meta["evidence"] == "reproduced reference simulation"


def test_three_levels_never_collapsed_and_e2_e3_not_evaluable():
    card = FlyStructReproductionTask().evaluate(FakeGoodFly())
    assert set(["E1_output", "E2_functional", "E3_mechanistic"]).issubset(card)
    assert "composite" not in card and "global_score" not in card
    # E2/E3 are not_evaluable — and NOT faked (no numeric score present).
    assert scoring.NOT_EVALUABLE in card["E2_functional"]
    assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]


def test_baseline_like_candidate_reproduces():
    card = FlyStructReproductionTask().evaluate(FakeGoodFly())
    e1 = card["E1_output"]
    assert e1["reproduced"] is True
    assert e1["total_spikes_per_trial"]["within_tol"]
    assert e1["driven_neuron_rate_hz"]["within_tol"]
    assert e1["top_active_identity"]["top10_all_sugar"]
    assert e1["evidence"] == "reproduced reference simulation"


def test_null_candidate_does_not_reproduce():
    card = FlyStructReproductionTask().evaluate(NullFlyReconstructor())
    e1 = card["E1_output"]
    assert e1["reproduced"] is False
    assert not e1["total_spikes_per_trial"]["within_tol"]
    assert not e1["top_active_identity"]["top10_all_sugar"]


def test_task_discriminates_baseline_from_null():
    task = FlyStructReproductionTask()
    good = task.evaluate(FakeGoodFly())["E1_output"]["reproduced"]
    null = task.evaluate(NullFlyReconstructor())["E1_output"]["reproduced"]
    assert good and not null                       # the task separates the two
    # null-context is embedded in the baseline scorecard too
    assert task.evaluate(FakeGoodFly())["E1_output"]["vs_null"]["null_reproduced"] is False


def test_integrity_check_reports_no_hidden_params():
    task = FlyStructReproductionTask()
    ok, reason = task.integrity_check()
    assert ok and "no hidden parameters" in reason
    # generic leakage check: no private _truth, so it passes too (nothing to leak).
    ok2, _ = check_no_param_leakage(task)
    assert ok2


def test_predict_adapter_satisfies_interface():
    # FlyReconstructor must be a concrete Reconstructor (fit+predict implemented via run_protocol)
    task = FlyStructReproductionTask()
    obs, meta = task.public_training_data()
    cand = FakeGoodFly(); cand.fit(obs, meta)
    out = cand.predict(obs["protocol"], dt=None)
    assert isinstance(out, np.ndarray) and out.shape == (3,)
    assert out[0] > 10000                           # spikes/trial headline stat
