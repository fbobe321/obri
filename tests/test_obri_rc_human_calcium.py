"""Tests for OBRI-RC-HUMAN-CALCIUM (obri_rc.tasks_human_calcium).

Verify the task packages the EXP-HUM08 result honestly:
  * three levels present and never collapsed into one number;
  * E3 DISCRIMINATES calcium-based τ_Ca recovery (within the HUM08 CI) from the electrical-
    only model (τ_Ca not_evaluable — the NI04 modality gap);
  * held-out trains are disjoint from training (no repeats) and the private τ_Ca / its CI
    never leak into public data (no init from truth);
  * the n=1 qualification and biological (not synthetic) scope are carried in the scorecard.

Skips cleanly if the derived calcium trace is absent (it is produced by
experiments/EXP-BM-HUMAN-CALCIUM/prep_traces.py, which reuses the HUM08 extraction).
"""
from __future__ import annotations

import os

import numpy as np
import pytest

from obri_rc import scoring
from obri_rc import tasks_human_calcium as thc

pytestmark = pytest.mark.skipif(
    not os.path.exists(thc.DEFAULT_TRACE),
    reason="derived calcium trace missing; run experiments/EXP-BM-HUMAN-CALCIUM/prep_traces.py")


@pytest.fixture(scope="module")
def task():
    return thc.HumanOrganoidCalciumTask()


def test_forward_model_kernel_decay_matches_tau():
    """The public forward kernel's decay time constant equals its τ_Ca (sanity of the model)."""
    dt = 0.01
    for tau in (0.5, 1.0, 2.0):
        k = thc.causal_kernel(tau, dt)
        t = np.arange(len(k)) * dt
        pk = int(np.argmax(k))
        tail = k[pk:]
        tt = t[pk:] - t[pk]
        mask = tail > 0.02 * tail.max()
        slope = np.polyfit(tt[mask], np.log(tail[mask]), 1)[0]
        assert abs(-1.0 / slope - tau) / tau < 0.15   # recovers the configured decay


def test_public_data_has_structure_not_truth(task):
    obs, meta = task.public_training_data()
    assert obs["trains"] and all("drive" in t and "calcium" in t for t in obs["trains"])
    assert "tau_on_s" in obs["forward_model"] and "tau_grid_s" in obs["forward_model"]
    assert meta["mechanism_specs"] == {"tau_Ca": "scalar"}
    assert meta["identifiability"]["tau_Ca"]["not_evaluable_from"].startswith("electrical")
    # no reference parameter in the public payload
    import json
    blob = json.dumps({k: str(v) for k, v in meta.items()})
    assert f"{task._tauCa_hat_s:.4f}" not in blob


def test_leakage_check_passes(task):
    ok, detail = task.leakage_check()
    assert ok, detail


def test_three_levels_present_and_separate(task):
    card = task.evaluate(thc.CalciumFitReconstructor())
    for key in ("E1_output", "E2_functional", "E3_mechanistic"):
        assert key in card
    # never collapsed: no single global score field
    assert not any(k in card for k in ("score", "global_score", "composite"))
    assert card["qualification"].startswith("n=1")


def test_calcium_fit_recovers_tauCa_within_ci(task):
    card = task.evaluate(thc.CalciumFitReconstructor())
    e3 = card["E3_mechanistic"]
    assert scoring.NOT_EVALUABLE not in e3
    assert e3["within_hum08_ci"] is True
    assert task._tauCa_ci_lo_s <= e3["tau_Ca_s"] <= task._tauCa_ci_hi_s


def test_electrical_only_tauCa_not_evaluable(task):
    """The modality gap: electrical-only recovers the drive/firing summary (nonzero E1/E2
    correlation) but τ_Ca is not identifiable from electrical -> E3 not_evaluable, not 0."""
    card = task.evaluate(thc.ElectricalOnlyReconstructor())
    assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]
    assert card["E1_output"]["corr"] > 0.2          # it DOES match the electrical/firing summary


def test_e3_discriminates_calcium_from_electrical(task):
    """The whole point: E3 separates a model that recovers calcium kinetics from one that
    only matches the electrical summary."""
    elec = task.evaluate(thc.ElectricalOnlyReconstructor())["E3_mechanistic"]
    calc = task.evaluate(thc.CalciumFitReconstructor())["E3_mechanistic"]
    assert scoring.NOT_EVALUABLE in elec
    assert scoring.NOT_EVALUABLE not in calc and calc["within_hum08_ci"]


def test_calcium_fit_beats_electrical_on_heldout_shape(task):
    """Calcium kinetics also help the held-out transient SHAPE (E1/E2 correlation)."""
    elec = task.evaluate(thc.ElectricalOnlyReconstructor())
    calc = task.evaluate(thc.CalciumFitReconstructor())
    assert calc["E1_output"]["corr"] >= elec["E1_output"]["corr"]
    assert calc["E2_functional"]["corr"] >= elec["E2_functional"]["corr"]


def test_e1_e2_are_different_heldout_trains(task):
    """E2 must be a genuinely novel segment, not a repeat of E1."""
    assert task._e1_idx != task._e2_idx
    assert task._stim[task._e1_idx] != task._stim[task._e2_idx]


def test_null_is_a_floor(task):
    card = task.evaluate(thc.NullCalciumReconstructor())
    # null has no transient -> ~zero correlation and no mechanism
    assert abs(card["E1_output"]["corr"]) < 0.2
    assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]
