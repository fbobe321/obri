"""Tests for the EXP-NI03 conductance-based neuron with slow Na inactivation.

Proves (i) the slow-inactivation gate reduces to the no-slow model when its
inactivation is disabled, and (ii) a voltage-clamp hold at a depolarised command
shows a larger slow-current relaxation WITH slow inactivation than without.
Pure Python/numpy; no NEURON dependency.
"""

import os
import sys

import numpy as np
import pytest

# the conductance model lives alongside the EXP-NI03 experiment
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "experiments", "EXP-NI03"))
import conductance_neuron as cn  # noqa: E402


def _step(amp_pA, dur_ms, onset_ms=100.0, tail_ms=50.0, dt=0.01):
    n = int((dur_ms + onset_ms + tail_ms) / dt)
    i = np.zeros(n)
    i[int(onset_ms / dt):int((onset_ms + dur_ms) / dt)] = amp_pA
    return i, dt


# -- sanity: the model is a working neuron ---------------------------------
def test_resting_potential_and_fires():
    p = cn.HHParams()
    vr = cn.resting_potential(p)
    assert -80.0 < vr < -55.0
    i, dt = _step(600.0, 500.0)
    _, sp, _ = cn.simulate_current_clamp(i, dt, p, slow=True, v_init_mV=vr)
    assert len(sp) >= 5                      # robust repetitive firing


# -- (i) gate reduces to no-slow when inactivation is disabled --------------
def test_slow_gate_reduces_to_noslow_when_disabled_VC():
    """s_inf -> 1 for all tested V (v_half_s far depolarised) makes the slow
    model's VC current indistinguishable from the s=1 (no-slow) model."""
    p_off = cn.HHParams(v_half_s_mV=200.0)   # s_inf ~ 1 everywhere -> no inactivation
    t, I_slow, _ = cn.simulate_voltage_clamp(-45.0, 1500.0, 0.02, p_off, slow=True)
    _, I_noslow, _ = cn.simulate_voltage_clamp(-45.0, 1500.0, 0.02, p_off, slow=False)
    assert np.allclose(I_slow, I_noslow, atol=1e-3)


def test_slow_gate_reduces_to_noslow_when_disabled_CC():
    """Same disabling in current clamp: identical spike trains."""
    p_off = cn.HHParams(v_half_s_mV=200.0)
    vr = cn.resting_potential(p_off)
    i, dt = _step(800.0, 500.0)
    _, sp_slow, _ = cn.simulate_current_clamp(i, dt, p_off, slow=True, v_init_mV=vr)
    _, sp_noslow, _ = cn.simulate_current_clamp(i, dt, p_off, slow=False, v_init_mV=vr)
    assert np.array_equal(sp_slow, sp_noslow)


def test_noslow_vc_has_no_slow_phase():
    """The s=1 analog shows no slow current relaxation after the fast gates
    settle (|amp| ~ 0), whatever the command."""
    p = cn.HHParams()
    r = cn.vc_slow_relaxation(-45.0, p, dur_ms=2000.0)
    assert abs(r["amp_noslow_pA"]) < 5.0


# -- (ii) VC at a depolarised command: larger relaxation WITH slow inact. ----
def test_vc_depolarised_larger_relaxation_with_slow():
    p = cn.HHParams()
    r = cn.vc_slow_relaxation(-45.0, p, dur_ms=2500.0)
    # the slow-inactivation relaxation is large (hundreds-thousands of pA) and
    # dwarfs the no-slow analog's (~0)
    assert abs(r["amp_pA"]) > 100.0
    assert abs(r["amp_pA"]) > 50.0 * abs(r["amp_noslow_pA"]) + 50.0
    # recovered slow time constant matches the gate's tau_s (hundreds of ms)
    assert r["tau_ms"] == pytest.approx(p.tau_s_ms, rel=0.15)


def test_vc_relaxation_grows_with_depolarisation():
    """Signature is voltage dependent: larger at more depolarised commands
    (more of the slow gate inactivates), tracking s_inf(V)."""
    p = cn.HHParams()
    a55 = abs(cn.vc_slow_relaxation(-55.0, p, dur_ms=2000.0)["amp_pA"])
    a45 = abs(cn.vc_slow_relaxation(-45.0, p, dur_ms=2000.0)["amp_pA"])
    assert a45 > a55 > 1.0


# -- the discriminability contrast: VC >> CC --------------------------------
def test_vc_resolves_what_cc_cannot():
    """VC current d' (>>1) exceeds CC spike-count d' (~noise floor) by orders of
    magnitude for the slow-vs-no-slow comparison."""
    p = cn.HHParams()
    vr = cn.resting_potential(p)
    # CC: a strong step the slow gate barely affects (few-spike difference)
    i, dt = _step(600.0, 500.0)
    _, sp, _ = cn.simulate_current_clamp(i, dt, p, slow=True, v_init_mV=vr)
    _, spn, _ = cn.simulate_current_clamp(i, dt, p, slow=False, v_init_mV=vr)
    cc_diff = abs(len(sp) - len(spn))
    cc_dprime = cc_diff / (0.014 * max((len(sp) + len(spn)) / 2.0, 1.0))
    # VC: held depolarised command -> large current relaxation
    r = cn.vc_slow_relaxation(-50.0, p, dur_ms=2500.0)
    vc_dprime = abs(r["amp_pA"]) / 5.0        # 5 pA VC current noise
    assert cc_diff <= 3                        # CC: near-identical spike counts
    assert vc_dprime > 20.0 * max(cc_dprime, 1.0)
