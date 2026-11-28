"""Tests for the trace-level neuron engine (PRD v1.2 EXP-N01/N02).

HH tests skip if NEURON is absent (optional Track-B/neuron-engine dependency).
"""

import numpy as np
import pytest

from projectv.living.reconstruction import Passive
from projectv.cellular import traces


def _step(amp_pA, dt_s=1e-4, dur_s=0.5, onset_s=0.05):
    n = int(dur_s / dt_s)
    i = np.zeros(n)
    i[int(onset_s / dt_s):] = amp_pA
    return i, dt_s


def test_passive_trace_steady_state_deflection():
    p = Passive(rin_Mohm=100.0, tau_ms=20.0, vrest_mV=-70.0)
    i, dt = _step(100.0, dur_s=1.0)          # 100 pA into 100 MΩ -> ~10 mV
    V = traces.simulate_passive_trace(i, dt, p)
    deflection = V[-1] - (-70.0)
    assert deflection == pytest.approx(10.0, rel=0.1)   # I[pA]*Rin[MΩ]*1e-3 mV


def test_lif_trace_fires_more_with_more_current():
    p = Passive(rin_Mohm=200.0, tau_ms=20.0, vrest_mV=-70.0)
    _, dt = _step(0.0)
    lo, _ = _step(50.0); hi, _ = _step(400.0)
    n_lo = len(traces.simulate_lif_trace(lo, dt, p, -55.0, -70.0, 3.0)[1])
    n_hi = len(traces.simulate_lif_trace(hi, dt, p, -55.0, -70.0, 3.0)[1])
    assert n_hi > n_lo


def test_rectifier_reduces_depolarisation_and_nested_passive():
    p = Passive(rin_Mohm=150.0, tau_ms=15.0, vrest_mV=-70.0)
    i, dt = _step(200.0, dur_s=1.0)
    passive = traces.simulate_passive_trace(i, dt, p)
    rect = traces.simulate_passive_rectifier_trace(i, dt, p, g_rect_nS=2.0)
    # outward rectifier pulls the depolarised plateau back toward rest
    assert rect[-1] < passive[-1]
    assert rect[-1] > -70.0
    # g_rect = 0 recovers passive exactly
    rect0 = traces.simulate_passive_rectifier_trace(i, dt, p, g_rect_nS=0.0)
    assert np.allclose(rect0, passive)


def test_adex_at_reduces_to_adex_when_off():
    p = Passive(rin_Mohm=150.0, tau_ms=15.0, vrest_mV=-70.0)
    i, dt = _step(200.0, dur_s=0.6)
    adex = traces.simulate_adex_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0)[1]
    # vt_jump=0 -> adaptive threshold never moves -> identical to AdEx
    at = traces.simulate_adex_at_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0,
                                       0.0, 50.0)[1]
    assert np.array_equal(adex, at)


def test_adex_at_threshold_accommodation_suppresses_firing():
    """A large threshold jump with slow recovery must reduce sustained firing."""
    p = Passive(rin_Mohm=150.0, tau_ms=15.0, vrest_mV=-70.0)
    i, dt = _step(400.0, dur_s=1.0)
    base = traces.simulate_adex_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0)[1]
    acc = traces.simulate_adex_at_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0,
                                        8.0, 400.0)[1]          # big jump, slow recovery
    assert len(acc) < len(base)


def test_adex_block_reduces_to_adex_and_suppresses_high_drive():
    p = Passive(rin_Mohm=150.0, tau_ms=15.0, vrest_mV=-70.0)
    i, dt = _step(300.0, dur_s=1.0)
    adex = traces.simulate_adex_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0)[1]
    # v_half far above any reached V -> a_inf ~ 1 -> identical to AdEx
    noblk = traces.simulate_adex_block_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0,
                                             200.0, 4.0, 300.0)[1]
    assert np.array_equal(adex, noblk)
    # a low v_half with slow kinetics -> inactivation engages -> fewer spikes
    blk = traces.simulate_adex_block_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0,
                                           -50.0, 4.0, 200.0)[1]
    assert len(blk) < len(adex)
    # av0 models a pre-inactivated state (e.g. after voltage-clamp conditioning):
    # av0 < 1 suppresses firing vs av0 = 1 (default, = AdEx when v_half is high)
    pre = traces.simulate_adex_block_trace(i, dt, p, -50.0, -60.0, 2.0, 1.0, 40.0, 100.0,
                                           200.0, 4.0, 300.0, 0.0, av0=0.2)[1]
    assert len(pre) < len(adex)


def test_gamma_identity_and_disjoint():
    idx = np.array([100, 500, 900, 1400])
    assert traces.gamma_coincidence(idx, idx, 10000.0) == pytest.approx(1.0, abs=1e-6)
    far = idx + 5000
    assert traces.gamma_coincidence(idx, far, 10000.0) <= 0.2


def test_subthreshold_rmse_identity():
    v = np.linspace(-70, -60, 1000)
    assert traces.subthreshold_rmse(v, v, 10000.0, np.array([])) == pytest.approx(0.0)


def test_spike_indices_from_v():
    v = np.full(1000, -70.0)
    v[200:205] = 20.0            # one spike
    v[600:605] = 20.0            # another
    idx = traces.spike_indices_from_v(v, 10000.0)
    assert len(idx) == 2


neuron = pytest.importorskip("neuron", reason="NEURON optional")


def test_hh_trace_fires_on_strong_step():
    from projectv.cellular import hh_neuron
    p = Passive(rin_Mohm=80.0, tau_ms=15.0, vrest_mV=-65.0)
    i, dt = _step(800.0, dur_s=0.3)
    V, idx = hh_neuron.simulate_hh_trace(i, dt, p, gnabar=0.12, gkbar=0.036)
    assert len(V) == len(i)
    assert len(idx) >= 1         # strong drive should elicit at least one spike
