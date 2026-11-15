"""Tests for the OBRI-RC human-neuron family (EXP-HUM02).

Validates the held-out biological-prediction task: three-level scoring kept separate, E3
always not_evaluable (biology, not synthetic truth), held-out sweeps disjoint from training,
and the scientific headline (AdEx's adaptation generalizes to novel high drive better than
LIF). The reference is a real human neuron (DANDI 000023); candidate fits are deterministic
(scipy least_squares), so these assertions are stable.
"""
import warnings

import pytest

warnings.filterwarnings("ignore")

from obri_rc import scoring
from obri_rc.leakage import check_no_param_leakage
from obri_rc.tasks_human import (
    AdExHumanReconstructor, HumanNeuronElectricalTask, LIFHumanReconstructor,
    RestingNullReconstructor)

_CACHE = {}


def _ctx():
    """Build the task once and evaluate the three candidates (cached for the whole module)."""
    if not _CACHE:
        task = HumanNeuronElectricalTask()
        _CACHE["task"] = task
        _CACHE["null"] = task.evaluate(RestingNullReconstructor())
        _CACHE["LIF"] = task.evaluate(LIFHumanReconstructor())
        _CACHE["AdEx"] = task.evaluate(AdExHumanReconstructor())
    return _CACHE


def test_task_declares_biological_tier_and_no_e3_in_scorable():
    task = _ctx()["task"]
    assert task.tier == 5
    assert task.scorable_levels == ("E1", "E2")       # E3 intentionally NOT scorable
    _, meta = task.public_training_data()
    assert meta["mechanism_specs"] == {}              # no mechanisms exposed
    assert "biological" in meta["reference_type"].lower() or "not synthetic" in meta["reference_type"].lower()


def test_standard_leakage_check_passes_no_synthetic_truth():
    # Biological task keeps no private synthetic _truth -> no hidden params to leak.
    ok, reason = check_no_param_leakage(_ctx()["task"])
    assert ok, reason


def test_held_out_sweeps_disjoint_from_training():
    task = _ctx()["task"]
    ok, reason = task.held_out_leakage_check()
    assert ok, reason
    # train / E1 / E2 amplitudes must be fully disjoint, and E2 strictly above training.
    train_amps = {s["amp"] for s in task._train if s["nbio"] > 0}
    test_amps = {s["amp"] for s in task._test}
    extrap_amps = {s["amp"] for s in task._extrap}
    assert train_amps.isdisjoint(test_amps)
    assert extrap_amps.isdisjoint(train_amps | test_amps)
    assert min(extrap_amps) > max(train_amps)         # E2 is genuine extrapolation


def test_e3_always_not_evaluable_for_biology():
    for cand in ("null", "LIF", "AdEx"):
        card = _ctx()[cand]
        assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]
    # candidates must not fabricate mechanisms for a biological cell
    assert LIFHumanReconstructor().report_mechanisms() is None
    assert AdExHumanReconstructor().report_mechanisms() is None


def test_profile_three_levels_no_global_score():
    card = _ctx()["LIF"]
    assert {"E1_output", "E2_functional", "E3_mechanistic"}.issubset(card)
    assert "composite" not in card and "global_score" not in card


def test_e1_models_beat_resting_null():
    # LIF and AdEx should track the held-out voltage far better than a flat resting line.
    null = _ctx()["null"]["E1_output"]
    for cand in ("LIF", "AdEx"):
        e1 = _ctx()[cand]["E1_output"]
        assert e1["corr"] > 0.5                        # genuine temporal prediction
        assert e1["nrmse"] < null["nrmse"]             # beats the null output predictor
        assert e1["sub_rmse_mV"] < null["sub_rmse_mV"]


def test_e2_extrapolation_adex_generalizes_better_than_lif():
    # Headline result: on novel higher-than-trained drive (E2), AdEx's adaptation prevents
    # the runaway over-firing LIF shows -> much lower spike-count error.
    lif = _ctx()["LIF"]["E2_functional"]
    adex = _ctx()["AdEx"]["E2_functional"]
    assert scoring.NOT_EVALUABLE not in lif           # extrapolation condition exists
    assert "train_max_amp_pA" in adex
    assert adex["spike_count_mae"] < lif["spike_count_mae"]


def test_null_e1_corr_is_floor():
    # A constant resting-potential predictor carries no temporal information.
    assert abs(_ctx()["null"]["E1_output"]["corr"]) < 0.2
