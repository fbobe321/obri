"""Tests for EXP-PL03 — held-out Yamada-2024 cAMP/cGMP prediction (SUMMARY-QUALIFIED).

These check the NON-CIRCULAR core of the pivotal milestone:
  * the EPSC/PPR release model's presynaptic physics (PPR monotonically DECREASING in p;
    depression -> PPR up, potentiation -> PPR down);
  * the LTD-only coupling fit and its forced held-out consequence (any potentiation ->
    PPR DECREASE), with the LTP PPR never entering the fit;
  * the coincidence falsifier (DA-gated rules need BOTH KC and cyclase);
  * the discriminator: the bidirectional candidate reproduces the LTD arm AND can represent
    the held-out LTP sign where the unidirectional (FLY16) rule cannot.

Everything is tiny and deterministic. plastic_synapse.py is reused READ-ONLY.
"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL03"))

from synapse_ppr import (  # noqa: E402
    ReleaseModel, fit_coupling_x, implied_gain_from_ppr, ppr_ratio_from_x,
)
import run_pl03  # noqa: E402


# --------------------------------------------------------------------------
# release model presynaptic physics (the justified prior)
# --------------------------------------------------------------------------

def test_ppr_monotonically_decreasing_in_release_prob():
    rm = ReleaseModel(p0=0.6, c=0.8)
    gains = np.linspace(0.3, 1.6, 20)
    pprs = [rm.ppr(g) for g in gains]           # higher g -> higher p
    assert all(b < a for a, b in zip(pprs, pprs[1:])), "PPR must fall as release prob rises"


def test_depression_raises_ppr_potentiation_lowers_it():
    rm = ReleaseModel(p0=0.6, c=0.8)
    assert rm.ppr_ratio(0.5) > 1.0   # depression (p down) -> PPR UP
    assert rm.ppr_ratio(1.5) < 1.0   # potentiation (p up) -> PPR DOWN
    assert rm.epsc_ratio(0.5) < 1.0 and rm.epsc_ratio(1.5) > 1.0


def test_release_prob_bounded_by_ceiling():
    rm = ReleaseModel(p0=0.8, c=0.9, p_cap=0.98)
    assert rm.p_of_gain(10.0) <= 0.98 + 1e-9   # p can never exceed the physiological ceiling


# --------------------------------------------------------------------------
# LTD-only calibration and the forced held-out direction (non-circular)
# --------------------------------------------------------------------------

def test_fit_recovers_known_coupling():
    x_true = 0.55
    pts = [(0.45, ppr_ratio_from_x(x_true, 0.45)), (0.39, ppr_ratio_from_x(x_true, 0.39))]
    x_hat, rmse, _ = fit_coupling_x(pts)
    assert abs(x_hat - x_true) < 1e-2 and rmse < 1e-3


def test_held_out_potentiation_forces_ppr_decrease():
    """Calibrated ONLY on depression points (g<1), the coupling must predict PPR DECREASE
    for ANY potentiation g>1 -- the pivotal cross-arm prediction. The LTP point is not used."""
    ltd = [(0.45, 1.91), (0.39, 1.72)]           # Yamada cAMP/LTD PPR increases
    x_hat, _, _ = fit_coupling_x(ltd)
    for g in [1.05, 1.2, 1.5, 1.78]:
        rm = ReleaseModel(p0=0.75, c=x_hat / 0.75, p_cap=0.98)
        assert rm.ppr_ratio(g) < 1.0, f"potentiation g={g} must lower PPR"


def test_consistency_inversion_is_positive_and_modest():
    x_hat, _, _ = fit_coupling_x([(0.45, 1.91), (0.39, 1.72)])
    g_implied = implied_gain_from_ppr(x_hat, 0.75)   # observed -25% PPR
    assert g_implied > 1.0                            # implies potentiation
    assert 0.05 < (g_implied - 1.0) < 0.5             # but modest vs the +78% EPSC


# --------------------------------------------------------------------------
# coincidence falsifier + discriminator on the real reused rules
# --------------------------------------------------------------------------

def test_coincidence_gating_da_gated_rules():
    """DA-gated rules (three_factor, magnitude_dependent): neither cyclase-alone (pre=0) nor
    KC-alone (da=0) changes the synapse -> coincidence required, matching Yamada."""
    for rname, rec in [("three_factor", 1.0), ("magnitude_dependent", run_pl03.REC_CGMP)]:
        g_cyclase_alone = run_pl03.run_gain(rname, rec, da=0.6, n=6, eta=0.2, pre=0.0)
        g_kc_alone = run_pl03.run_gain(rname, rec, da=0.0, n=6, eta=0.2, pre=1.0)
        assert abs(g_cyclase_alone - 1.0) < 1e-6
        assert abs(g_kc_alone - 1.0) < 1e-6


def test_hebbian_fails_coincidence():
    """Hebbian is NOT coincidence-gated: KC-alone potentiates with no cyclase -> a failure
    to report (preserve the negative)."""
    g_kc_alone = run_pl03.run_gain("hebbian", 1.0, da=0.0, n=6, eta=0.2, pre=1.0)
    assert g_kc_alone > 1.0 + 1e-6


def test_candidate_reproduces_ltd_and_represents_ltp_sign():
    """The bidirectional candidate depresses on the cAMP pathway (LTD) AND potentiates on the
    cGMP pathway (LTP)."""
    g_ltd = run_pl03.run_gain("magnitude_dependent", run_pl03.REC_CAMP, da=0.32, n=6, eta=0.1)
    g_ltp = run_pl03.run_gain("magnitude_dependent", run_pl03.REC_CGMP, da=0.45, n=6, eta=0.2)
    assert g_ltd < 1.0 and g_ltp > 1.0


def test_unidirectional_fails_ltp_sign():
    """The FLY16 unidirectional three-factor rule (no pathway-sign mechanism) depresses under
    the same coincident drive -> predicts the WRONG sign on the held-out LTP arm."""
    g_ltp = run_pl03.run_gain("three_factor", 1.0, da=0.6, n=6, eta=0.2, pre=1.0)
    assert g_ltp < 1.0, "a depression-only rule cannot represent LTP potentiation"


# --------------------------------------------------------------------------
# end-to-end runner
# --------------------------------------------------------------------------

def test_runner_end_to_end_discriminator_and_qualifier():
    res = run_pl03.main()
    assert res["status"] == "completed"
    assert "summary-level, not raw-trace-validated" in res["qualifier"]
    assert res["evidence_level"].startswith("held_out_biological_prediction")
    assert res["no_human_to_fly_transfer"] is True
    # held-out PPR direction predicted DECREASE and observed inside the admissible band
    pp = res["ltp_prediction_held_out"]["ppr_direction"]
    assert pp["predicted"] == "DECREASE" and pp["observed_inside_band"] is True
    # discriminator: candidate passes, unidirectional fails the LTP sign
    assert res["discriminator"]["holds"] is True
    assert res["baselines"]["magnitude_dependent"]["predicts_LTP_PPR_decrease"] is True
    assert res["baselines"]["three_factor"]["predicts_LTP_potentiation_sign"] is False
    # LTD arm reproduced (depression); EPSC magnitudes within 1 point of targets
    assert abs(res["ltd_fit"]["DA_KC"]["epsc_pct_model"] - (-55.0)) < 1.0
    assert abs(res["ltd_fit"]["forskolin_KC"]["epsc_pct_model"] - (-61.0)) < 1.0


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
