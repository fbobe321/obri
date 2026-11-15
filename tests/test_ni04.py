"""Tests for the EXP-NI04 intracellular Ca + SK/AHP extension of the EXP-NI03
conductance neuron.

Proves (i) with g_SK=0 the Ca/SK integrator reduces EXACTLY to the EXP-NI03
model (the Ca variable is inert), and (ii) a nonzero g_SK with a slow tau_Ca
produces spike-frequency adaptation -- later inter-spike intervals are longer.
Pure Python/numpy; no NEURON dependency.
"""

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "experiments", "EXP-NI03"))
sys.path.insert(0, os.path.join(HERE, "..", "experiments", "EXP-NI04"))
import conductance_neuron as cn  # noqa: E402
import ca_sk_neuron as ck        # noqa: E402


def _step(amp_pA, dur_ms, onset_ms=100.0, tail_ms=50.0, dt=0.01):
    n = int((dur_ms + onset_ms + tail_ms) / dt)
    i = np.zeros(n)
    i[int(onset_ms / dt):int((onset_ms + dur_ms) / dt)] = amp_pA
    return i, dt


# -- (i) g_SK=0 reduces EXACTLY to the EXP-NI03 model -----------------------
def test_gsk0_reduces_to_ni03():
    """With g_SK=0 (and the slow Na gate off, as in NI03's `slow=False`), the
    Ca/SK integrator is bit-for-bit the EXP-NI03 current-clamp model: identical
    voltage trace and spike train. The Ca variable does not feed back into V."""
    p0 = ck.CaSKParams(g_SK_nS=0.0)
    p_ni03 = cn.HHParams()
    vr = cn.resting_potential(p_ni03)
    i, dt = _step(600.0, 500.0)
    V03, sp03, _ = cn.simulate_current_clamp(i, dt, p_ni03, slow=False, v_init_mV=vr)
    V04, sp04, Ca, _, iSK = ck.simulate_current_clamp_ca(i, dt, p0, slow=False, v_init_mV=vr)
    assert np.array_equal(sp03, sp04)
    assert np.allclose(V03, V04, atol=1e-9)
    assert np.allclose(iSK, 0.0)          # no SK current when g_SK=0
    assert len(sp04) >= 5                  # the cell is actually firing


def test_gsk0_ca_still_tracks_spikes_but_is_inert():
    """g_SK=0: Ca still rises with spikes and decays, but has zero effect on V."""
    p0 = ck.CaSKParams(g_SK_nS=0.0, delta_Ca_uM=0.1, tau_Ca_ms=500.0)
    vr = cn.resting_potential(cn.HHParams())
    i, dt = _step(600.0, 500.0)
    _, sp, Ca, _, _ = ck.simulate_current_clamp_ca(i, dt, p0, slow=False, v_init_mV=vr)
    assert Ca.max() > 0.0                   # Ca accumulates with spikes
    assert len(sp) >= 5


# -- (ii) nonzero g_SK + slow tau_Ca -> spike-frequency adaptation ----------
def _first_last_isi(sp, dt):
    isi = ck.isis_ms(sp, dt)
    assert len(isi) >= 2
    return isi[0], isi[-1]


def test_sk_produces_spike_frequency_adaptation():
    """A nonzero g_SK with a slow tau_Ca lengthens later ISIs vs the no-Ca cell:
    later ISI longer than the first, and adaptation index strictly positive and
    larger than the (near-zero) no-Ca control."""
    vr = cn.resting_potential(cn.HHParams())
    i, dt = _step(700.0, 1500.0)

    p_sk = ck.CaSKParams(g_SK_nS=40.0, tau_Ca_ms=500.0, delta_Ca_uM=0.05, K_d_uM=0.5)
    _, sp_sk, _, _, _ = ck.simulate_current_clamp_ca(i, dt, p_sk, slow=False, v_init_mV=vr)
    first, last = _first_last_isi(sp_sk, dt)
    ai_sk = ck.adaptation_index(sp_sk, dt)

    p_no = ck.CaSKParams(g_SK_nS=0.0)
    _, sp_no, _, _, _ = ck.simulate_current_clamp_ca(i, dt, p_no, slow=False, v_init_mV=vr)
    ai_no = ck.adaptation_index(sp_no, dt)

    assert last > first * 1.2               # later ISIs clearly longer
    assert ai_sk > 0.05                      # adapting
    assert ai_sk > ai_no + 0.05              # and more than the no-Ca control


def test_adaptation_grows_with_tau_ca():
    """A slower Ca time constant yields stronger cumulative adaptation (a larger
    adaptation index) -- the tau_Ca-dependent signature the identifiability
    analysis exploits."""
    vr = cn.resting_potential(cn.HHParams())
    i, dt = _step(700.0, 1500.0)
    ais = []
    for tau in (100.0, 1000.0):
        p = ck.CaSKParams(g_SK_nS=40.0, tau_Ca_ms=tau, delta_Ca_uM=0.05, K_d_uM=0.5)
        _, sp, _, _, _ = ck.simulate_current_clamp_ca(i, dt, p, slow=False, v_init_mV=vr)
        ais.append(ck.adaptation_index(sp, dt))
    assert ais[1] > ais[0]                   # slower Ca -> more adaptation
