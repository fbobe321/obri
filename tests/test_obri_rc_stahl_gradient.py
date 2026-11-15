"""Tests for OBRI-RC-STAHL-GRADIENT (obri_rc.tasks_stahl_gradient).

Verify the task packages the independently-confirmed BV01 negative as an HONEST, reproducible
MODEL-FAILURE challenge:
  * three levels present and NEVER collapsed into one number;
  * the FROZEN OBRI rule candidate FAILS (slope +0.0347, positive/non-monotone) and reproduces
    the BV01 committed negative EXACTLY -- and that is the status, NOT a pass;
  * the carried frozen constants match the committed experiments/EXP-BV01/results_bv01.json
    (BV01's outcome is unchanged; the frozen baseline is immutable);
  * the Stahl target constants match the committed stahl_summary_target.json (faithful target);
  * the PL14 decoupled-sign map CAN represent the negative gradient but is labeled
    capacity-not-biological-support and is NOT credited as validation;
  * E3 is not_evaluable (summary-level; sign is ENCODED, not recovered), not 0;
  * E2 held-out aversive: the frozen rule does NOT produce the localized gamma2-gamma3 reversal;
  * leakage check passes (the encoded target vector is never handed to the candidate; zero-shot);
  * the summary-qualifier and a version manifest ship.

Runs fully offline -- the task carries committed summary-level constants (no connectome / fixture
needed); the experiments/EXP-BM-STAHL-GRADIENT runner is the live BV01-reproduction integrity bridge.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pytest

from obri_rc import scoring
from obri_rc import tasks_stahl_gradient as tsg


@pytest.fixture(scope="module")
def task():
    return tsg.StahlGradientTask()


@pytest.fixture(scope="module")
def frozen_card(task):
    return task.evaluate(tsg.FrozenOBRIReconstructor())


# --------------------------------------------------------------------------- structure
def test_tier_and_levels(task):
    assert task.tier == 5
    assert task.scorable_levels == ("E1", "E2", "E3")
    assert task.task_id == "OBRI-RC-STAHL-GRADIENT-001"


def test_three_levels_present_and_separate(frozen_card):
    for key in ("E1_output", "E2_functional", "E3_mechanistic"):
        assert key in frozen_card
    # never collapsed into a single global score
    assert not any(k in frozen_card for k in ("score", "global_score", "composite"))


def test_public_data_does_not_expose_the_answer_vector(task):
    """Zero-shot: the encoded per-compartment target vector is never handed to the candidate."""
    obs, meta = task.public_training_data()
    payload = json.dumps({"obs": obs, "meta": meta})
    assert json.dumps(tsg.STAHL_TARGET["appetitive"]["release_change_norm"]) not in payload
    assert json.dumps(tsg.STAHL_TARGET["appetitive"]["release_change_sign"]) not in payload
    assert meta["mechanism_specs"] == {}
    assert "MODEL-FAILURE" in meta["status"]
    assert "NON-PUBLIC" in meta["summary_qualifier"]


def test_leakage_check_passes(task):
    ok, detail = task.leakage_check()
    assert ok, detail


# --------------------------------------------------------------------------- the reproducible negative
def test_frozen_rule_FAILS_and_is_the_reproducible_target(frozen_card):
    """The headline: the FROZEN OBRI rule FAILS (slope +0.0347, positive/non-monotone). The
    challenge reproduces that negative; it is NOT turned into a pass."""
    e1 = frozen_card["E1_output"]
    cand = e1["candidate"]
    assert cand["reproduces_stahl_negative_gradient"] is False
    assert cand["slope_sign"] == 1                         # positive, the wrong sign
    assert cand["monotone_decreasing"] is False
    assert abs(cand["slope"] - tsg.FROZEN_OBRI_SLOPE) < 1e-6
    # the status is an honest model failure, not a pass
    assert frozen_card["frozen_baseline_fails_and_reproduces_bv01"] is True
    assert "MODEL-FAILURE" in frozen_card["status"]


def test_frozen_reference_row_reproduces_bv01_exactly(frozen_card):
    ref = frozen_card["E1_output"]["reference_baselines"]["frozen_obri_rule"]
    assert ref["gradient"] == tsg.FROZEN_OBRI_GRADIENT
    assert ref["slope"] == tsg.FROZEN_OBRI_SLOPE
    assert ref["reproduces_bv01_committed_negative"] is True
    assert ref["p_slope_negative"] == 0.0                  # BV01 bootstrap P(slope<0)
    assert ref["reproduces_stahl_negative_gradient"] is False
    assert "conflation" in ref["why_it_fails"].lower()     # encodes WHY (contacts->w0 == contacts->Ca)


def test_carried_constants_match_committed_bv01():
    """Immutability (PRD §11.2): the carried frozen constants equal the committed BV01 result --
    BV01's number is reproduced exactly and its outcome is unchanged."""
    with open(tsg.BV01_RESULTS) as f:
        bv01 = json.load(f)
    q2 = bv01["zero_shot_questions"]["q2_magnitude"]["model_mean_dg"]
    q3 = bv01["zero_shot_questions"]["q3_gradient"]
    assert tsg.FROZEN_OBRI_GRADIENT == q2
    assert tsg.FROZEN_OBRI_SLOPE == q3["model_slope"]
    assert tsg.FROZEN_OBRI_P_SLOPE_NEG == q3["model_slope_negative_fraction"]


def test_stahl_target_matches_committed_summary_json():
    """The Stahl target constants are faithful to the committed summary target (not re-encoded)."""
    with open(tsg.BV01_SUMMARY_TARGET) as f:
        stahl = json.load(f)
    assert tsg.STAHL_TARGET["appetitive"]["slope_sign"] == stahl["appetitive"]["slope_sign"]
    assert (tsg.STAHL_TARGET["appetitive"]["release_change_norm"]
            == stahl["appetitive"]["release_change_norm"])
    assert (tsg.STAHL_TARGET["aversive"]["reversal_region"]
            == stahl["aversive"]["reversal_region"])
    assert tsg.STAHL_TARGET["fidelity"] == "summary"


# --------------------------------------------------------------------------- PL14 capacity contrast
def test_pl14_decoupled_is_capacity_not_validation(frozen_card):
    """The PL14 decoupled map CAN represent the negative gradient, but is labeled
    capacity-not-biological-support and is NOT credited as a pass."""
    pl = frozen_card["E1_output"]["reference_baselines"]["pl14_decoupled_sign"]
    assert pl["reproduces_stahl_negative_gradient"] is True      # it CAN represent it
    assert pl["slope_sign"] == -1 and pl["monotone_decreasing"] is True
    assert pl["capacity_not_biological_support"] is True
    assert pl["credited_as_validation"] is False                # never sold as validation
    assert "NOT" in pl["note"] and "validation" in pl["note"].lower()


def test_pl14_candidate_passes_representability_but_is_labeled(task):
    """A submitted PL14-decoupled candidate 'reproduces' the gradient (capacity), but the scorecard
    status stays a MODEL-FAILURE challenge and the frozen reference still FAILS."""
    card = task.evaluate(tsg.PL14DecoupledReconstructor())
    assert card["E1_output"]["candidate"]["reproduces_stahl_negative_gradient"] is True
    assert "capacity" in card["pl14_contrast"].lower()
    assert "not biological support" in card["pl14_contrast"].lower()
    # even with a representable candidate, the frozen reference baseline still fails
    assert (card["E1_output"]["reference_baselines"]["frozen_obri_rule"]
            ["reproduces_stahl_negative_gradient"] is False)


# --------------------------------------------------------------------------- E2 / E3
def test_e2_frozen_misses_the_held_out_aversive_reversal(frozen_card):
    """E2 held-out: uniform aversive conditioning GLOBALLY flips the sign -- the frozen rule does
    NOT produce the localized gamma2-gamma3 reversal (BV01 Q4 negative, reproduced)."""
    e2 = frozen_card["E2_functional"]
    fr = e2["reference_baselines"]["frozen_obri_rule"]
    assert fr["produces_localized_reversal"] is False
    assert e2["candidate"]["produces_localized_reversal"] is False
    assert e2["reversal_region"] == ["gamma2", "gamma3"]


def test_e3_is_not_evaluable_summary_level(frozen_card):
    assert scoring.NOT_EVALUABLE in frozen_card["E3_mechanistic"]
    assert frozen_card["evidence"].startswith("held_out_biological_prediction")
    assert "SUMMARY-LEVEL" in frozen_card["evidence"]


# --------------------------------------------------------------------------- null floor + manifest
def test_null_predictor_fails(task):
    card = task.evaluate(tsg.NullGradientReconstructor())
    cand = card["E1_output"]["candidate"]
    assert cand["slope_sign"] == 0                           # flat -> no negative gradient
    assert cand["reproduces_stahl_negative_gradient"] is False


def test_version_manifest_and_summary_qualifier_ship(frozen_card):
    assert frozen_card["task_version"] == tsg.TASK_VERSION
    assert "version_manifest" in frozen_card
    assert "NON-PUBLIC" in frozen_card["summary_qualifier"]
    assert frozen_card["frozen_baseline_immutable"].startswith("PRD")


def test_runner_scorecard_and_manifest_exist_if_generated():
    """If the runner has been executed, its scorecard + manifest are present and consistent."""
    sc_path = os.path.join(tsg.EXP_DIR, "scorecard_stahl_gradient.json")
    mf_path = os.path.join(tsg.EXP_DIR, "version_manifest.json")
    if not (os.path.exists(sc_path) and os.path.exists(mf_path)):
        pytest.skip("runner not yet executed (scorecard/manifest absent)")
    sc = json.load(open(sc_path))
    mf = json.load(open(mf_path))
    assert sc["live_reproduction"]["reproduces_bv01_exactly"] is True
    assert abs(sc["live_reproduction"]["frozen_slope"] - tsg.FROZEN_OBRI_SLOPE) < 2e-4
    assert mf["task_version"] == tsg.TASK_VERSION
    assert mf["frozen_baseline"]["committed_slope"] == tsg.FROZEN_OBRI_SLOPE
    assert mf["pl14_contrast"]["credited_as_validation"] is False
