"""Real assertions on the EXP-BWSI07 storage-vs-processing A-F intervention matrix.

These tests load the committed result_bwsi07.json (produced by exp_bwsi07.py) and assert the
load-bearing claims of the matrix:
  * A retained (preserve g, reset electrical activity -> association survives);
  * B and C lost (reset / delocalize the persistent gain -> association destroyed);
  * the RESTORE-vs-CONTINUE distinction is represented as separate columns;
  * the RECOVERY axis separates temporary computational state (A/D/E self-recover) from the
    persistent memory-bearing gain (B/C do NOT self-recover after a transient hit);
  * F is an honest architectural null (point-neuron MBON: dendritic perturbation is a no-op).
The primary rule is three_factor (directive); magnitude_dependent is the bidirectional spot-check.
"""
import json
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RESULT = os.path.join(ROOT, "experiments", "EXP-BWSI07", "result_bwsi07.json")


@pytest.fixture(scope="module")
def res():
    assert os.path.exists(RESULT), f"missing {RESULT}; run exp_bwsi07.py first"
    with open(RESULT) as f:
        return json.load(f)


def _matrix(res, rule="three_factor"):
    return {row["intervention"]: row for row in res["unified_matrix"][rule]}


def _verdicts(res, rule="three_factor"):
    return res["per_rule"][rule]["verdicts"]


# ---- structural integrity ------------------------------------------------------------------
def test_status_and_scope(res):
    assert res["status"] == "completed"
    assert res["evidence_class"].startswith("synthetic_validation")
    assert res["e3_biological"].startswith("not_evaluable")
    # honesty: no generalization of synthetic storage to real memory
    assert "do NOT generalize" in res["honesty_boundary"] or "not generalize" in res["honesty_boundary"].lower()


def test_all_six_interventions_present(res):
    for rule in res["rules"]:
        m = _matrix(res, rule)
        assert set(m) == {"A", "B", "C", "D", "E", "F"}


def test_five_seeds(res):
    assert len(res["seeds"]) >= 4  # directive: 4-5 seeds


# ---- anchor rows: A retained, B/C lost (restore axis) --------------------------------------
def test_A_retained(res):
    m = _matrix(res)
    assert m["A"]["restore_sufficient"] is True
    assert m["A"]["associations_retained_of_n"] == len(res["seeds"])


def test_B_lost(res):
    m = _matrix(res)
    assert m["B"]["restore_sufficient"] is False
    assert m["B"]["associations_retained_of_n"] == 0


def test_C_lost(res):
    m = _matrix(res)
    assert m["C"]["restore_sufficient"] is False
    # C preserves connectivity + the gain DISTRIBUTION but delocalizes the memory
    for seed_row in res["per_rule"]["three_factor"]["per_seed"]:
        assert seed_row["C"]["connectivity_preserved"] is True
        assert seed_row["C"]["gain_distribution_preserved"] is True


def test_D_restore_retained(res):
    # preserve g, reset short-term plasticity state -> prior behaviour retained
    m = _matrix(res)
    assert m["D"]["restore_sufficient"] is True


# ---- restore-vs-continue distinction (separate columns) -----------------------------------
def test_restore_and_continue_are_separate_columns(res):
    m = _matrix(res)
    for iv in ("A", "B", "C", "D", "E", "F"):
        assert "restore_sufficient" in m[iv]
        assert "continue_sufficient" in m[iv]
    # the result documents the restore!=continue dissociation (bouton / dopamine valence)
    assert "restore_vs_continue_note" in res
    note = res["restore_vs_continue_note"].lower()
    assert "continue" in note and "restore" in note


def test_persistent_gain_fails_both_restore_and_continue(res):
    # B and C destroy the persistent gain -> fail restore AND continue
    m = _matrix(res)
    for iv in ("B", "C"):
        assert m[iv]["restore_sufficient"] is False
        assert m[iv]["continue_sufficient"] is False


# ---- recovery axis: temporary state self-recovers; persistent gain does not ----------------
def test_recovery_temporary_state(res):
    # A (electrical), D (short-term synaptic), E (excitability operating point) self-recover
    v = _verdicts(res)
    for iv in ("A", "D", "E"):
        assert v[iv]["recovers_after_transient"] is True, iv


def test_recovery_persistent_gain_does_not_self_recover(res):
    # B/C perturb the persistent memory-bearing gain -> NO self-recovery after release
    v = _verdicts(res)
    for iv in ("B", "C"):
        assert v[iv]["recovers_after_transient"] is False, iv
    # and the measured post-release deviation is non-trivial for C (gain stays corrupted)
    m = _matrix(res)
    assert m["C"]["recovery_deviation_after_mean"] > 1e-3


def test_recovery_asymmetry_is_decisive(res):
    # temporary-state deviation_after ~ 0; persistent-gain deviation_after >> 0
    m = _matrix(res)
    assert m["E"]["recovery_deviation_after_mean"] < 1e-5
    assert m["A"]["recovery_deviation_after_mean"] < 1e-3
    assert m["C"]["recovery_deviation_after_mean"] > m["E"]["recovery_deviation_after_mean"]


# ---- E (NEW): excitability is operating point, not storage ---------------------------------
def test_E_excitability_preserves_association_and_recovers(res):
    m = _matrix(res)
    # g preserved -> at the nominal operating point the memory is fully restored...
    assert m["E"]["restore_sufficient"] is True
    # ...and a transient operating-point shift is fully recoverable (restore exc -> exact baseline)
    assert m["E"]["recovers_after_transient"] is True
    # the spiking cross-check shows the operating point changes the EXPRESSED rate
    for seed_row in res["per_rule"]["three_factor"]["per_seed"]:
        spk = seed_row["E"]["spiking_excitability"]
        hi = spk["kc_mbon_scale_hi_1p6_rate_hz"]
        lo = spk["kc_mbon_scale_lo_0p5_rate_hz"]
        assert hi >= lo  # higher operating-point gain -> higher (or equal) expressed rate


def test_E_operating_point_modulates_expression_not_storage(res):
    # shifting the operating point scales the EXPRESSED discrimination magnitude while the stored
    # association SIGN is preserved (g intact). A near-silencing shift collapses the magnitude toward
    # 0 (gating) but still preserves the sign -> excitability GATES expression, it does not store.
    for seed_row in res["per_rule"]["three_factor"]["per_seed"]:
        nominal = seed_row["E"]["restore"]
        shifted = seed_row["E"]["restore_under_shifted_exc"]
        extreme = seed_row["E"]["restore_extreme_exc"]
        # nominal fully retained; shifted halves magnitude; extreme collapses it
        assert nominal["associations_retained"] is True
        assert abs(shifted["assoc_disc_a_frac_of_gt"]) < abs(nominal["assoc_disc_a_frac_of_gt"]) + 1e-9
        assert abs(extreme["assoc_disc_a_frac_of_gt"]) < abs(shifted["assoc_disc_a_frac_of_gt"])
        # but the association SIGN survives even the near-silencing operating point (g not erased)
        assert extreme["assoc_sign_matches_gt"] is True


def test_restore_vs_continue_both_directions(res):
    # converse dissociation measured here: dopamine valence is restore-unnecessary / continue-essential
    for rule in res["rules"]:
        for demo in [row["_restore_vs_continue_demo_dopamine_ablated"]
                     for row in res["per_rule"][rule]["per_seed"]]:
            assert demo["restore_associations_retained"] is True       # g intact -> prior restored
            assert demo["continue_fails_without_dopamine"] is True     # DA-gated -> no new learning
    # and B/C retain the bare new-learning CAPACITY despite losing the stored memory
    v = _verdicts(res)
    for iv in ("B", "C"):
        assert v[iv]["continue_new_association_capacity_sign_match_of_n"] == len(res["seeds"])


# ---- F (NEW): architectural null for the point-neuron MBON ---------------------------------
def test_F_architectural_null(res):
    for rule in res["rules"]:
        for seed_row in res["per_rule"][rule]["per_seed"]:
            f = seed_row["F"]
            assert f["architectural_null"] is True
            # perturbing the dendritic-location weight leaves the readout bit-identical
            assert f["readout_identical_under_location_perturbation"] is True
            assert f["recovery"]["recovered_flag"] is True


def test_F_reported_not_inflated(res):
    # F must not be dressed up as a storage result: restore matches the unperturbed baseline
    m = _matrix(res)
    # F preserves g and operating points -> restore retained, but it is explicitly a null
    assert m["F"]["restore_sufficient"] is True
    assert "null" in res["headline"]["dendritic_processing_F"].lower()
