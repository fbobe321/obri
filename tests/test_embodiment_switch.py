"""Tests for the neuron-controlled switch (EXP-NF02)."""

import numpy as np

from projectv.embodiment.switch import NeuronSwitch, compare_to_biology


def _sim_with_spikes(spike_idx, n, vrest=-70.0, vpeak=20.0):
    """A fake neuron sim: flat Vrest with spikes stamped at given indices."""
    def sim(i_pA, dt_s):
        V = np.full(n, vrest)
        V[spike_idx] = vpeak
        return V, np.asarray(spike_idx, dtype=int)
    return sim


def test_momentary_switch_pulses_after_each_spike():
    dt = 1e-4   # 0.1 ms
    sim = _sim_with_spikes([100, 500], n=1000)
    sw = NeuronSwitch(sim, mode="momentary", pulse_ms=5.0).run(np.zeros(1000), dt)
    assert sw.n_spikes == 2
    width = int(round(5.0 / 1e3 / dt))      # 50 samples
    assert sw.switch_on[100] and sw.switch_on[100 + width - 1]
    assert not sw.switch_on[100 + width + 5]
    assert not sw.switch_on[0]               # off before any spike


def test_latch_switch_stays_on():
    dt = 1e-4
    sim = _sim_with_spikes([300], n=1000)
    sw = NeuronSwitch(sim, mode="latch").run(np.zeros(1000), dt)
    assert not sw.switch_on[299]
    assert sw.switch_on[300] and sw.switch_on[-1]


def test_threshold_switch_tracks_depolarisation():
    dt = 1e-4
    n = 200
    def sim(i, d):
        V = np.full(n, -70.0)
        V[50:100] = -30.0            # depolarised but sub-AP
        return V, np.array([], dtype=int)
    sw = NeuronSwitch(sim, mode="threshold", v_on_mV=-40.0).run(np.zeros(n), dt)
    assert sw.n_spikes == 0
    assert sw.switch_on[75] and not sw.switch_on[10]


def test_weak_vs_strong_stimulation():
    """Weak (no spike) -> switch never on; strong (spikes) -> switch on."""
    dt = 1e-4
    weak = NeuronSwitch(_sim_with_spikes([], n=500), mode="momentary").run(np.zeros(500), dt)
    strong = NeuronSwitch(_sim_with_spikes([100, 200, 300], n=500), mode="momentary").run(np.zeros(500), dt)
    assert weak.on_fraction == 0.0
    assert strong.on_fraction > 0.0


def test_compare_to_biology_agreement():
    dt = 1e-4
    n = 1000
    rate = 1.0 / dt
    # biological voltage with a spike at 400; model sim reproduces a spike at 402
    bio_v = np.full(n, -70.0); bio_v[400] = 30.0
    model_sim = _sim_with_spikes([402], n=n)
    res = compare_to_biology(model_sim, np.zeros(n), bio_v, dt, rate,
                             mode="momentary", pulse_ms=5.0)
    assert res["bio_n_spikes"] == 1 and res["model_n_spikes"] == 1
    assert res["switch_state_agreement"] > 0.9       # pulses nearly overlap
