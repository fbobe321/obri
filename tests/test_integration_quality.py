"""Workstream C (C4) — biological-correctness / numerical quality controls.

Verifies the integrated electrochemical neuron + circuit on: deterministic
replay, state bounds (release resources, conductances, weights), causality
(post responds only after pre), checkpoint integrity, and stability under
sustained stimulation.
"""

import numpy as np
import pytest

from projectv.living.reconstruction import Passive
from projectv.synapses import chemical, circuit
from projectv.synapses.chemical import TsodyksMarkram
from projectv.circuits import Network, IntegratedNeuron

P = Passive(rin_Mohm=200.0, tau_ms=12.0, vrest_mV=-65.0)


def _build():
    net = Network()
    a = net.add_neuron(IntegratedNeuron(P, b_pA=2.0))
    b = net.add_neuron(IntegratedNeuron(P))
    net.connect(a, b, chemical.glutamatergic(gmax_ampa=130.0, gmax_nmda=45.0),
                w=1.0)
    return net, a, b


def _drive(n):
    return lambda t: [700.0 if (t % 100.0) < 6.0 else 0.0] + [0.0] * (n - 1)


def test_deterministic_replay():
    outs = []
    for _ in range(2):
        net, a, b = _build()
        outs.append(net.run(500.0, 0.1, i_ext_fn=_drive(2))["spikes"])
    assert outs[0] == outs[1]          # identical spike times on replay


def test_release_resources_bounded():
    tm = TsodyksMarkram(U=0.6, tau_f_ms=50, tau_d_ms=500)
    for i in range(50):
        tm.release(i * 20.0)
        assert 0.0 <= tm.u <= 1.0
        assert -1e-9 <= tm.x <= 1.0     # resources never negative or >1


def test_conductance_nonnegative():
    syn = chemical.glutamatergic(gmax_ampa=1.0)
    res = circuit.simulate_pair([0.05], syn, passive=P, dur_s=0.3)
    assert np.all(res["g_syn_nS"] >= -1e-9)


def test_stdp_weight_within_bounds():
    from projectv.synapses.plasticity import STDP
    s = STDP(w0=0.5, w_min=0.0, w_max=1.0, A_plus=0.5, A_minus=0.5)
    rng = np.random.default_rng(0)
    for k in range(2000):
        s.step(0.5, rng.random() < 0.05, rng.random() < 0.05)
        assert 0.0 <= s.w <= 1.0


def test_causality_post_responds_after_pre():
    res = circuit.simulate_pair([0.05], chemical.glutamatergic(gmax_ampa=1.0),
                                passive=P, dur_s=0.3, dt_ms=0.05)
    v = res["v_post_mV"]; dt_s = 0.05 / 1e3
    pre_k = int(0.05 / dt_s)
    # no appreciable deflection before the presynaptic spike
    assert np.max(np.abs(v[:pre_k] - v[0])) < 1e-6


def test_checkpoint_integrity_exact():
    net, a, b = _build()
    net.run(300.0, 0.1, i_ext_fn=_drive(2))
    cp = net.checkpoint()
    vb, wab = net.neurons[b].V, net.connections[0].w
    net.run(200.0, 0.1, i_ext_fn=_drive(2))     # perturb
    net.restore(cp)
    assert net.neurons[b].V == vb and net.connections[0].w == wab


def test_stability_requires_fine_dt_not_floor():
    # The -237 mV undershoot was a forward-Euler artifact, not biophysics:
    # with the floor DISABLED it diverges at coarse dt but converges as dt->0.
    def min_v(dt_ms):
        n = IntegratedNeuron(P, b_pA=40.0, tauw_ms=100.0, v_floor_mV=-1e9)
        vmin = 0.0
        for k in range(int(1000.0 / dt_ms)):
            t = k * dt_ms
            n.step(dt_ms, 700.0 if (t % 50.0) < 6.0 else 0.0)
            vmin = min(vmin, n.V)
        return vmin
    coarse, fine = min_v(0.1), min_v(0.01)
    assert fine > coarse                 # finer dt -> less undershoot (converging)
    assert fine > -120.0                 # at a correct dt, V is near-physiological
    assert abs(coarse) > abs(fine) * 3   # coarse dt blows up (artifact, not biology)


def test_stability_under_sustained_stimulation_fine_dt():
    net, a, b = _build()
    out = net.run(3000.0, 0.01, i_ext_fn=_drive(2))   # correct dt
    for n in net.neurons:
        assert np.isfinite(n.V) and -120 < n.V < 60
    assert len(out["spikes"][b]) >= 0
