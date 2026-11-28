"""Tests for the OBRI-RC fly-PLASTICITY family (EXP-BM-FLY-PLASTICITY, OBRI-RC-FLY-PLASTICITY).

Scoring / discrimination logic is tested on SMALL SYNTHETIC inputs (no gitignored connectome
data needed), so these are fast and CI-safe. Real-connectome headline assertions (the committed
PL01/PL02 anchors) are gated on the cached circuit being present. The honesty invariants are
asserted: three levels never collapsed; the unidirectional (FLY16) rule FAILS PL-B02/B03 (the
discriminator); PL-B03 carries the summary-level qualifier and never leaks the held-out LTP PPR;
PL-B06 cannot be gamed by over-claiming complexity; PL-B04/B05 are honest PENDING stubs (no
fabricated score); the family is versioned.
"""
import os

import numpy as np
import pytest

from obri_rc import scoring
from obri_rc.tasks_fly_plasticity import (
    ALL_MECHANISMS, FAMILY, FAMILY_VERSION, PL02_REFERENCE, SUMMARY_QUALIFIER, YAMADA,
    BidirectionalReleaseCandidate, BidirectionalRuleCandidate, BoutonCaReleasePendingTask,
    FixedRuleCandidate, HonestNecessityClaim, LearningRetentionPendingTask,
    MechanisticAblationTask, NoCircuitReconstructor, OdorDAPairingTask, PaddedComplexityClaim,
    PlasticityBaselineResponseTask, TimingDependentPlasticityTask, UnidirectionalReleaseCandidate,
    UnidirectionalRuleCandidate, make_synthetic_compartment, make_synthetic_plastic_inputs,
    packaged_tasks, pending_tasks,
)
from projectv.circuits.mushroom_body import CACHE

HAS_CONNECTOME = os.path.exists(CACHE)


def _b02(seed=0):
    return OdorDAPairingTask(inputs=make_synthetic_plastic_inputs(seed=seed))


# --------------------------------------------------------------------- versioning / registry
def test_family_is_versioned_with_independent_component_versions():
    assert FAMILY == "OBRI-RC-FLY-PLASTICITY"
    assert FAMILY_VERSION["version"] == "0.1"
    # independent dataset/task/evaluator/scoring versions (spec §6)
    for k in ("evaluator", "scoring", "dataset", "tasks"):
        assert k in FAMILY_VERSION
    # the three biological-blocked / not-landed tasks are versioned as pending
    assert FAMILY_VERSION["tasks"]["OBRI-RC-FLY-PLASTICITY-PL-B04"].endswith("pending")
    assert FAMILY_VERSION["tasks"]["OBRI-RC-FLY-PLASTICITY-PL-B05"].endswith("pending")


def test_packaged_and_pending_registries():
    packaged = [c().task_id for c in packaged_tasks()]
    assert packaged == ["OBRI-RC-FLY-PLASTICITY-PL-B01", "OBRI-RC-FLY-PLASTICITY-PL-B02",
                        "OBRI-RC-FLY-PLASTICITY-PL-B03", "OBRI-RC-FLY-PLASTICITY-PL-B06"]
    pend = [c().task_id for c in pending_tasks()]
    assert pend == ["OBRI-RC-FLY-PLASTICITY-PL-B04", "OBRI-RC-FLY-PLASTICITY-PL-B05"]


# --------------------------------------------------------------------- PL-B01 baseline response
def test_plb01_null_no_circuit_fails_e1():
    comp = make_synthetic_compartment(seed=0)
    task = PlasticityBaselineResponseTask(compartment=comp, n_odors=1)
    card = task.evaluate(NoCircuitReconstructor())
    e1 = card["E1_output"]
    assert e1["reproduced"] is False                       # no circuit -> no sparse code
    assert e1["kc_sparseness"]["value"] == 0.0
    assert e1["kc_sparseness"]["in_biological_band"] is False
    assert e1["vs_null"]["null_reproduced"] is False
    # E2/E3 honestly not_evaluable (fixed weights, no hidden mechanism), never faked.
    assert scoring.NOT_EVALUABLE in card["E2_functional"]
    assert scoring.NOT_EVALUABLE in card["E3_mechanistic"]
    assert card["E3_mechanistic"]["biological"] == scoring.NOT_EVALUABLE


def test_plb01_score_e1_band_logic():
    """A candidate reporting an in-biological-band sparseness + firing MBONs reproduces E1;
    an out-of-band one does not (tests the band/ceiling scoring directly)."""
    task = PlasticityBaselineResponseTask(compartment=make_synthetic_compartment(), n_odors=1)
    in_band = task._score_e1({"kc_sparseness_mean": 0.065, "mbon_rate_hz_mean": [40.0, 50.0]})
    assert in_band["reproduced"] is True and in_band["kc_sparseness"]["in_biological_band"]
    out = task._score_e1({"kc_sparseness_mean": 0.30, "mbon_rate_hz_mean": [40.0]})
    assert out["reproduced"] is False


@pytest.mark.skipif(not HAS_CONNECTOME, reason="real MB connectome cache absent (gitignored)")
def test_plb01_real_compartment_reproduces_pl01_sparseness():
    task = PlasticityBaselineResponseTask(n_odors=2)
    from obri_rc.tasks_fly_plasticity import FixedWeightCompartmentReconstructor
    card = task.evaluate(FixedWeightCompartmentReconstructor())
    assert card["E1_output"]["reproduced"] is True
    assert card["E1_output"]["kc_sparseness"]["in_biological_band"] is True


# --------------------------------------------------------------------- PL-B02 bidirectional split
def test_plb02_three_levels_never_collapsed_and_e3_biological_not_evaluable():
    card = _b02().evaluate(BidirectionalRuleCandidate())
    assert {"E1_output", "E2_functional", "E3_mechanistic"}.issubset(card)
    assert "composite" not in card and "global_score" not in card
    assert card["E3_mechanistic"]["biological"] == scoring.NOT_EVALUABLE


def test_plb02_candidate_is_bidirectional():
    card = _b02().evaluate(BidirectionalRuleCandidate())
    e3 = card["E3_mechanistic"]
    assert e3["bidirectional"] is True
    assert e3["weak_bin_potentiates"] is True and e3["strong_bin_depresses"] is True
    assert card["E1_output"]["reproduced"] is True


def test_plb02_unidirectional_discriminator_fails_bidirectionality():
    """The FLY16 unidirectional three-factor rule depresses only -> NOT bidirectional -> fails E3."""
    task = _b02()
    uni = task.evaluate(UnidirectionalRuleCandidate())
    assert uni["E3_mechanistic"]["bidirectional"] is False
    vs = uni["E3_mechanistic"]["vs_unidirectional_discriminator"]
    assert vs["discriminator_fails_as_expected"] is True
    assert vs["unidirectional_n_strengthen"] == 0           # depression-only: never potentiates
    # and the fixed (null) rule changes nothing.
    nul = task.evaluate(FixedRuleCandidate())
    assert nul["E3_mechanistic"]["produces_both_signs"] is False


@pytest.mark.skipif(not HAS_CONNECTOME, reason="real MB connectome cache absent (gitignored)")
def test_plb02_real_circuit_matches_committed_pl02_counts():
    card = OdorDAPairingTask().evaluate(BidirectionalRuleCandidate())
    assert card["E1_output"]["n_strengthen"]["value"] == PL02_REFERENCE[
        "paired_magnitude_dependent"]["n_strengthen"]           # 619
    assert card["E1_output"]["n_weaken"]["value"] == PL02_REFERENCE[
        "paired_magnitude_dependent"]["n_weaken"]               # 94


# --------------------------------------------------------------------- PL-B03 Yamada cross-arm
def test_plb03_summary_qualifier_and_evidence_class():
    task = TimingDependentPlasticityTask()
    _, meta = task.public_training_data()
    assert meta["evidence"] == "held_out_biological_prediction"
    assert SUMMARY_QUALIFIER in meta["qualification"]
    assert "N=5-7" in meta["qualification"]


def test_plb03_held_out_ltp_ppr_never_leaked():
    task = TimingDependentPlasticityTask()
    obs, meta = task.public_training_data()
    ok, reason = task.leakage_check()
    assert ok is True
    # the private held-out PPR (-25%) must not appear anywhere in the public obs/meta.
    blob = str(obs) + str(meta)
    assert str(task._ltp_ppr_pct_private) not in blob
    # only the LTD arm's PPR is public (the fit arm).
    assert "ppr_pct" in str(obs["ltd_arm"])


def test_plb03_candidate_predicts_held_out_ppr_direction():
    card = TimingDependentPlasticityTask().evaluate(BidirectionalReleaseCandidate())
    assert card["E1_output"]["reproduced"] is True                 # reproduces the LTD arm
    e2 = card["E2_functional"]
    assert e2["represents_potentiation"] is True
    assert e2["predicted_ppr_direction"] == "DECREASE"
    assert e2["observed_inside_band"] is True
    assert e2["functional_pass"] is True
    # E3-biological: QUALIFIED credit only for the stated Yamada mechanism (summary-level).
    assert card["E3_mechanistic"]["biological"] == "qualified_credit"
    assert SUMMARY_QUALIFIER in card["E3_mechanistic"]["qualification"]
    assert card["E3_mechanistic"]["not_a_raw_trace_validation"] is True


def test_plb03_unidirectional_discriminator_reproduces_ltd_but_fails_held_out():
    task = TimingDependentPlasticityTask()
    uni = task.evaluate(UnidirectionalReleaseCandidate())
    assert uni["E1_output"]["reproduced"] is True                  # unidirectional CAN depress (LTD)
    e2 = uni["E2_functional"]
    assert e2["represents_potentiation"] is False                  # but cannot potentiate (LTP)
    assert e2["functional_pass"] is False                          # -> fails the held-out probe
    assert e2["vs_unidirectional_discriminator"]["discriminator_fails_as_expected"] is True
    # no bidirectional mechanism represented -> E3-biological not credited.
    assert uni["E3_mechanistic"]["biological"] == scoring.NOT_EVALUABLE


# --------------------------------------------------------------------- PL-B06 ablation / necessity
def test_plb06_honest_claim_matches_ground_truth_no_overclaims():
    card = MechanisticAblationTask().evaluate(HonestNecessityClaim())
    e3 = card["E3_mechanistic"]
    assert e3["claim_matches_ground_truth"] is True
    assert e3["candidate_over_claims"] == [] and e3["candidate_missed_necessary"] == []
    # anatomy is a PRESERVED NEGATIVE (not necessary), reported in the scorecard.
    assert e3["necessity_profile"]["anatomy_shuffle"]["actually_necessary"] is False
    assert "anatomy_shuffle" in e3["preserved_negatives"]
    assert card["E3_mechanistic"]["biological"] == scoring.NOT_EVALUABLE


def test_plb06_cannot_be_gamed_by_adding_unnecessary_complexity():
    """Over-claiming anatomy as necessary is flagged as an over-claim (the anti-gaming property)."""
    card = MechanisticAblationTask().evaluate(PaddedComplexityClaim())
    e3 = card["E3_mechanistic"]
    assert "anatomy_shuffle" in e3["candidate_over_claims"]
    assert e3["claim_matches_ground_truth"] is False


def test_plb06_live_ablations_actually_degrade_outcomes():
    """E1 intact anchors hold live; E2 the claimed-necessary O1/O2 ablations really break them."""
    card = MechanisticAblationTask().evaluate(HonestNecessityClaim())
    assert card["E1_output"]["reproduced"] is True                 # intact O1 + O2 hold live
    e2 = card["E2_functional"]
    assert e2["all_live_necessary_confirmed"] is True
    assert e2["live_ablation_degrades_outcome"]["potentiation"] is True   # breaks O1
    assert e2["live_ablation_degrades_outcome"]["receptor"] is True       # breaks O1
    assert e2["live_ablation_degrades_outcome"]["da_gating"] is True      # breaks O2


# --------------------------------------------------------------------- PL-B04 / PL-B05 pending
def test_pending_tasks_emit_no_fabricated_score():
    for factory in (BoutonCaReleasePendingTask, LearningRetentionPendingTask):
        task = factory()
        card = task.evaluate()
        assert card["status"] == "pending"
        assert card["reason"]                                      # a real blocking reason
        # NO fabricated E1/E2/E3 numbers — all not_evaluable.
        assert card["E1_output"] == scoring.NOT_EVALUABLE
        assert card["E2_functional"] == scoring.NOT_EVALUABLE
        assert card["E3_mechanistic"] == scoring.NOT_EVALUABLE
    # PL-B04 is public-data-blocked (Davidson); PL-B05 is awaiting EXP-PL04.
    assert "DATA-BLOCKED" in BoutonCaReleasePendingTask().reason
    assert "NOT LANDED" in LearningRetentionPendingTask().reason


# --------------------------------------------------------------------- scope separation
def test_scope_is_synthetic_except_pl_b03_which_is_biological_summary():
    """Honest scope: PL-B01/B02/B06 = synthetic_validation; PL-B03 = held-out biological (summary)."""
    assert _b02().evaluate(BidirectionalRuleCandidate())["evidence"] == "synthetic_validation"
    comp = make_synthetic_compartment()
    b01 = PlasticityBaselineResponseTask(compartment=comp, n_odors=1).evaluate(NoCircuitReconstructor())
    assert b01["evidence"] == "synthetic_validation"
    b03 = TimingDependentPlasticityTask().evaluate(BidirectionalReleaseCandidate())
    assert b03["evidence"] == "held_out_biological_prediction"
    assert "no_human_to_fly_transfer" in TimingDependentPlasticityTask().public_training_data()[1]
