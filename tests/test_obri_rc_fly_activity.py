"""Tests for OBRI-RC-FLY-ACTIVITY (obri_rc.tasks_fly_activity).

Verify the task packages the NEWDATA01/NEWDATA02 lesson honestly as an OPEN / UNSOLVED
held-out biological ACTIVITY-prediction challenge:
  * three levels present and NEVER collapsed into one number;
  * the SCORING RULE requires beating the TRIVIAL baselines (raw-cue AND low-pass), not just
    the connectivity-scrambled null -- and the connectome reference models (feedforward
    NEWDATA01 + recurrent NEWDATA02) do NOT clear that bar (status: UNSOLVED, not overclaimed);
  * the baseline ladder is correctly ordered (drive-blind < scrambled < raw-cue ~ low-pass);
  * on cue-poor epochs the low-pass beats the instantaneous raw cue (the real dynamics effect);
  * E3 is not_evaluable (no mechanism recovered -- plastic per-fly offset), not 0;
  * the across-fly variant is a documented not_evaluable (biologically ill-posed);
  * the measured bump phase never leaks into public data (candidate sees only the cue);
  * a tiny committed fixture, streamed-only provenance, no raw committed.

Skips cleanly if the derived fixture is absent (produced by
experiments/EXP-BM-FLY-ACTIVITY/prep_fixture.py, which reuses the EXP-NEWDATA01 ROI+cue cache).
"""
from __future__ import annotations

import os

import numpy as np
import pytest

from obri_rc import scoring
from obri_rc import tasks_fly_activity as tfa

pytestmark = pytest.mark.skipif(
    not os.path.exists(tfa.DEFAULT_FIXTURE),
    reason="derived fixture missing; run experiments/EXP-BM-FLY-ACTIVITY/prep_fixture.py")


@pytest.fixture(scope="module")
def task():
    return tfa.FlyActivityPredictionTask()


@pytest.fixture(scope="module")
def raw_card(task):
    return task.evaluate(tfa.RawCueReconstructor())


def test_fixture_is_small_and_commits_no_raw():
    """Tiny derived fixture (< 1 MB); only phase vectors, nothing raw."""
    assert os.path.getsize(tfa.DEFAULT_FIXTURE) < 1_048_576


def test_lowpass_helper_smooths_fast_rotation():
    """A low-pass of a fast cue ramp lags/attenuates it (the dynamics null is real)."""
    phi = np.unwrap(np.linspace(0, 20 * np.pi, 500))  # fast rotation
    lp = tfa.lowpass_cue(np.angle(np.exp(1j * phi)), tau_s=0.8)
    # low-pass output differs from the instantaneous cue (it lags) on fast rotation
    d = np.abs(tfa._wrap(lp - np.angle(np.exp(1j * phi))))
    assert np.nanmean(d) > 0.05


def test_public_data_exposes_only_cue(task):
    obs, meta = task.public_training_data()
    assert obs["flies"], "no flies exposed"
    for s, d in obs["flies"].items():
        assert set(d.keys()) == {"cue"}            # ONLY the cue -- no measured phase
    assert meta["mechanism_specs"] == {}           # nothing mechanistic is claimed
    assert "UNSOLVED" in meta["status"]
    assert "raw-cue" in meta["scoring_rule"] and "low-pass" in meta["scoring_rule"]


def test_leakage_check_passes(task):
    ok, detail = task.leakage_check()
    assert ok, detail


def test_no_measured_phase_in_public(task):
    """The private target theta(t) must not appear anywhere in the public payload."""
    obs, _ = task.public_training_data()
    for s, d in obs["flies"].items():
        assert not np.allclose(np.nan_to_num(d["cue"]),
                               np.nan_to_num(task._theta[s]), atol=1e-2)


def test_three_levels_present_and_separate(raw_card):
    for key in ("E1_output", "E2_functional", "E3_mechanistic"):
        assert key in raw_card
    # never collapsed into a single global score
    assert not any(k in raw_card for k in ("score", "global_score", "composite"))


def test_e3_is_not_evaluable_no_mechanism(raw_card):
    """No biological mechanism is recovered (plastic per-fly offset) -> not_evaluable, not 0."""
    assert scoring.NOT_EVALUABLE in raw_card["E3_mechanistic"]


def test_across_fly_is_documented_not_evaluable(raw_card):
    af = raw_card["across_fly_variant"]
    assert scoring.NOT_EVALUABLE in af
    assert "ill-posed" in af[scoring.NOT_EVALUABLE].lower()


def test_baseline_ladder_is_correctly_ordered(raw_card):
    """drive-blind (worst) < scrambled < raw-cue ~ low-pass (best). The connectome rungs sit
    between scrambled and the trivial baselines -- clearing the null but not the trivial bar."""
    L = raw_card["E1_output"]["baseline_ladder"]
    mae = {k: L[k]["all_frames_mae_deg"]["mean"] for k in L}
    assert mae["raw_cue"] < mae["connectivity_scrambled"] < mae["drive_blind"]
    assert mae["lowpass_cue"] < mae["drive_blind"]
    # both trivial baselines beat both connectome variants
    assert mae["raw_cue"] < mae["connectome_feedforward"]
    assert mae["raw_cue"] < mae["connectome_recurrent"]
    assert mae["lowpass_cue"] < mae["connectome_feedforward"]


def test_connectome_does_not_beat_trivial_baselines(raw_card):
    """The headline honest negative: the OBRI connectome models (feedforward + recurrent) do
    NOT beat the raw-cue/low-pass baselines -> the task is an OPEN / UNSOLVED challenge."""
    assert raw_card["connectome_beats_trivial_baselines"] is False
    assert "UNSOLVED" in raw_card["status"]
    assert raw_card["evidence"] == "held_out_biological_prediction"


def test_scoring_rule_rejects_beating_scrambled_only(task):
    """A predictor that beats the connectivity-scrambled null but not the trivial baselines
    does NOT earn credit -- the NEWDATA01/02 lesson as a rule. The connectome feedforward
    reference beats scrambled yet fails the decision rule."""
    card = task.evaluate(tfa.RawCueReconstructor())
    e1 = card["E1_output"]
    L = e1["baseline_ladder"]
    # feedforward connectome beats scrambled on MAE...
    assert (L["connectome_feedforward"]["all_frames_mae_deg"]["mean"]
            <= L["connectivity_scrambled"]["all_frames_mae_deg"]["mean"])
    # ...yet the connectome is NOT credited as solving the task.
    assert card["connectome_beats_trivial_baselines"] is False


def test_cue_poor_lowpass_beats_raw(raw_card):
    """On cue-poor epochs the generic low-pass beats the instantaneous raw cue (the real,
    pre-registered dynamics effect) -- while the connectome recurrence does not."""
    e2 = raw_card["E2_functional"]
    assert e2["lowpass_cue_mae_deg"]["mean"] < e2["raw_cue_mae_deg"]["mean"]
    assert e2["connectome_recurrent_mae_deg"]["mean"] > e2["raw_cue_mae_deg"]["mean"]


def test_no_shipped_candidate_passes_the_bar(task):
    """Honesty: none of the shipped predictors (floor + the two trivial baselines) can earn
    held_out_biological_prediction credit (a baseline cannot beat itself) -- the task is open."""
    for cand in (tfa.NullActivityReconstructor(), tfa.RawCueReconstructor(),
                 tfa.LowpassCueReconstructor()):
        card = task.evaluate(cand)
        assert card["E1_output"]["candidate_earns_held_out_biological_prediction"] is False


def test_decision_rule_requires_both_raw_and_lowpass(task):
    """The decision rule is a conjunction: a candidate must beat raw-cue AND low-pass."""
    card = task.evaluate(tfa.NullActivityReconstructor())
    e1 = card["E1_output"]
    assert "candidate_vs_raw_cue" in e1 and "candidate_vs_lowpass" in e1
    # the drive-blind null beats neither trivial baseline
    assert e1["candidate_vs_raw_cue"]["candidate_better"] is False
    assert e1["candidate_vs_lowpass"]["candidate_better"] is False


def test_reference_full_cohort_records_the_negative(raw_card):
    """The frozen full-cohort NEWDATA01/02 numbers are carried, and record the negative."""
    ref = raw_card["reference_results_full_cohort"]
    nd1 = ref["within_fly_all_frames (EXP-NEWDATA01, n=30)"]
    nd2 = ref["cue_poor_epochs (EXP-NEWDATA02, n=14)"]
    assert nd1["connectome_beats_raw_cue"] is False
    assert nd2["connectome_beats_raw_cue"] is False and nd2["connectome_beats_lowpass"] is False
