"""Tests for EXP-PL09 — a UNIFIED local rule (magnitude/receptor split + STDP-like timing
kernel). Locks in the capstone findings WITHOUT per-point fitting:

  * the unified rule reproduces Handler's across-zero timing reversal (the GAP the v2.1
    magnitude rule has, per PL08), while the intact magnitude_dependent does NOT;
  * it still reproduces the Yamada cAMP/LTD fit + held-out cGMP/LTP PPR DIRECTION (PL03);
  * it still produces the Davidson strong-depress/weak-potentiate split (PL02);
  * it preserves the PL05 coincidence falsifier and PL06 stability/retention/locality;
  * at forward/coincident timing it REDUCES to the intact candidate's sign behaviour (no
    silent regression);
  * plastic_synapse.py is used READ-ONLY (unified rule is a subclass in a NEW file).
"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL03"),
          os.path.join(ROOT, "experiments", "EXP-PL08"),
          os.path.join(ROOT, "experiments", "EXP-PL09")):
    if p not in sys.path:
        sys.path.insert(0, p)

from projectv.circuits.plastic_synapse import PlasticityParams, make_rule  # noqa: E402
import unified_rule as U  # noqa: E402
import run_pl08 as pl08  # noqa: E402
import run_pl09 as pl09  # noqa: E402

DELAYS = list(range(-12, 13))


def test_unified_reproduces_handler_reversal_magnitude_rule_cannot():
    """TEST 1 (PL08 axis): the unified rule gives the across-zero reversal (reverse side
    NONzero, opposite sign) that the intact magnitude_dependent candidate CANNOT."""
    rule = U.make_unified(*pl08._single_synapse(1.0), PlasticityParams(seed=0), U.TimingParams())
    s = pl08.summarize(pl08.sweep(lambda d: pl08.run_delay(rule, d, odor_amp=1.0, odor_dur=1), DELAYS))
    assert s["handler_reversal_across_zero"] is True
    assert s["reverse_has_plasticity"] and s["forward_has_plasticity"]
    assert s["forward_signs"] != s["reverse_signs"]
    # the GAP: intact magnitude rule is silent on the reverse side -> no reversal
    mag = make_rule("magnitude_dependent", *pl08._single_synapse(1.0), PlasticityParams(seed=0))
    sm = pl08.summarize(pl08.sweep(lambda d: pl08.run_delay(mag, d, odor_amp=1.0, odor_dur=1), DELAYS))
    assert sm["handler_reversal_across_zero"] is False
    assert sm["reverse_has_plasticity"] is False


def test_unified_still_predicts_yamada_held_out_ppr_direction():
    """TEST 2 (PL03 axis): LTD arm reproduced (g<1) and held-out LTP is potentiation with the
    observed -25% PPR inside the LTD-calibrated admissible band."""
    da_DA, g_DA = pl09.solve_drive(pl09.REC_CAMP, 0.45, eta=0.15)
    da_FSK, g_FSK = pl09.solve_drive(pl09.REC_CAMP, 0.39, eta=0.15)
    assert g_DA < 1.0 and g_FSK < 1.0                       # LTD depression reproduced
    from synapse_ppr import ReleaseModel, fit_coupling_x
    x_hat, _, _ = fit_coupling_x([(g_DA, 1.91), (g_FSK, 1.72)])
    _, g_LTP = pl09.solve_drive(pl09.REC_CGMP, 1.78, eta=0.2)
    assert g_LTP > 1.0                                      # represents potentiation
    band = [ReleaseModel(p0=float(p0), c=x_hat / p0, p_cap=0.98).readout(g_LTP)["ppr_pct"]
            for p0 in np.linspace(x_hat + 0.02, 0.90, 89)]
    assert min(band) <= -25.0 <= max(band)                 # held-out PPR DECREASE predicted


def test_unified_still_produces_davidson_split_matching_candidate():
    """TEST 3 (PL02 axis): strong-depress / weak-potentiate split under paired odor+DA, with
    the same split as the intact magnitude_dependent candidate (same protocol/params)."""
    bo = np.linspace(0.05, 1.0, 50).reshape(-1, 1)
    w0 = np.ones((50, 1))
    dg = pl09.pair_gain(w0, bo, pl09.REC_CGMP, 0.6, odor_amp=2.0, eta=0.2, theta_mult=1.0)[:, 0] - 1
    dg_mag = pl09.pair_gain(w0, bo, pl09.REC_CGMP, 0.6, rule="magnitude_dependent",
                            odor_amp=2.0, eta=0.2, theta_mult=1.0)[:, 0] - 1
    assert (dg > 1e-9).sum() > 0 and (dg < -1e-9).sum() > 0   # both signs
    assert dg[0] > 0 and dg[-1] < 0                           # weak potentiate, strong depress
    # same split counts as the intact candidate (timing kernel does not disturb it at forward)
    assert (dg > 1e-9).sum() == (dg_mag > 1e-9).sum()
    assert (dg < -1e-9).sum() == (dg_mag < -1e-9).sum()


def test_unified_preserves_coincidence_falsifier():
    """TEST 4a (PL05/Yamada O2): cyclase-alone (DA, no odor) AND odor-alone (no DA) both flat."""
    rc = U.make_unified(pl09.W0, pl09.BOUTON, PlasticityParams(seed=0, eta=0.3), U.TimingParams())
    rc.reset()
    for _ in range(8):
        rc.step(np.array([0.0]), np.array([0.0]), np.array([0.8]))
    assert abs(rc.g[0, 0] - 1.0) < 1e-9                      # cyclase alone -> no change
    ro = U.make_unified(pl09.W0, pl09.BOUTON, PlasticityParams(seed=0, eta=0.3), U.TimingParams())
    ro.reset()
    for _ in range(8):
        ro.step(np.array([1.0]), np.array([1.0]), np.array([0.0]))
    assert abs(ro.g[0, 0] - 1.0) < 1e-9                      # odor alone -> no change


def test_unified_preserves_stability_retention_locality():
    """TEST 4b-d (PL06): bounded graceful saturation, drift-free retention, strict locality."""
    rs = U.make_unified(pl09.W0, pl09.BOUTON, PlasticityParams(seed=0, eta=0.2), U.TimingParams())
    rs.reset()
    traj = []
    for _ in range(60):
        pl09._present(rs, da=0.8)
        traj.append(float(rs.g[0, 0]))
    assert np.all(np.isfinite(traj)) and 0 <= traj[-1] <= 2 and max(abs(np.array(traj))) <= 2 + 1e-9
    # retention: unreinforced re-exposure does not drift (DA-gated, no intrinsic forgetting)
    g_learned = traj[-1]
    for _ in range(20):
        pl09._present(rs, reinforce=False)
    assert abs(rs.g[0, 0] - g_learned) < 1e-9
    # locality: training KC0 leaves KC1 exactly unchanged
    w2 = np.ones((2, 1))
    rl = U.make_unified(w2, np.ones((2, 1)), PlasticityParams(seed=0, eta=0.3), U.TimingParams())
    rl.reset()
    for _ in range(6):
        rl.step(np.array([1.0, 0.0]), np.array([0.0]), np.array([0.0]))
    rl.step(np.array([1.0, 0.0]), np.array([0.0]), np.array([0.8]))
    assert abs(rl.g[1, 0] - 1.0) < 1e-12 and abs(rl.g[0, 0] - 1.0) > 1e-6


def test_unified_numerically_stable_at_5x_eta():
    """PL06 numerical stability: 200 steps at 5x default eta stay finite and within [0,2]."""
    rn = U.make_unified(pl09.W0, pl09.BOUTON, PlasticityParams(seed=0, eta=1.0), U.TimingParams())
    rn.reset()
    for _ in range(200):
        rn.step(np.array([1.0]), np.array([0.0]), np.array([1.0]))
    assert np.isfinite(rn.g[0, 0]) and 0 <= rn.g[0, 0] <= 2


def test_unified_reduces_to_candidate_sign_at_forward_pairing():
    """No silent regression: at forward (odor->DA) pairing the unified rule's SIGN outcome
    matches the intact magnitude_dependent candidate on the LTD and LTP arms."""
    # LTD arm (cAMP, rec=-1): both depress; LTP arm (cGMP, rec=+1): both potentiate.
    for rec, da, expect_depress in [(pl09.REC_CAMP, 0.6, True), (pl09.REC_CGMP, 0.6, False)]:
        g_uni = pl09._g1(rec, da, eta=0.2)
        g_mag = float(pl09.pair_gain(pl09.W0, pl09.BOUTON, rec, da,
                                     rule="magnitude_dependent", eta=0.2)[0, 0])
        assert (g_uni < 1.0) == (g_mag < 1.0) == expect_depress
        assert (g_uni > 1.0) == (g_mag > 1.0) == (not expect_depress)


def test_plastic_synapse_module_not_edited():
    """The unified rule must be a SUBCLASS reuse; the base module stays intact (no new rule
    registered in plastic_synapse.RULES, and the unified class derives from the candidate)."""
    from projectv.circuits import plastic_synapse as ps
    assert "unified" not in ps.RULES                        # not injected into the base module
    assert issubclass(U.UnifiedPlasticityRule, ps.MagnitudeDependentSynapse)


def test_full_runner_overall_composes():
    """End-to-end: the runner reports all four axes PASS and clean composition."""
    out = pl09.main()
    assert out["overall"]["one_rule_captures_all_without_regression"] is True
    assert all(out["overall"]["axes_pass"].values())


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
