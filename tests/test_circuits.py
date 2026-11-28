"""Tests for the integrated circuit layer (Track S) and calcium plasticity."""

import numpy as np
import pytest

from projectv.living.reconstruction import Passive
from projectv.synapses import chemical
from projectv.synapses.plasticity import STDP, GraupnerBrunel
from projectv.circuits import Network, IntegratedNeuron

P = Passive(rin_Mohm=200.0, tau_ms=12.0, vrest_mV=-65.0)


def test_integrated_neuron_spikes_with_strong_current():
    n = IntegratedNeuron(P)
    fired = [n.step(0.1, 800.0) for _ in range(500)]
    assert any(fired)


def test_network_propagates_and_checkpoints():
    net = Network()
    a = net.add_neuron(IntegratedNeuron(P, b_pA=2.0))
    b = net.add_neuron(IntegratedNeuron(P))
    net.connect(a, b, chemical.glutamatergic(gmax_ampa=130.0, gmax_nmda=45.0))

    def drive(t):
        return [700.0 if (t % 100.0) < 6.0 else 0.0, 0.0]

    out = net.run(500.0, 0.1, i_ext_fn=drive)
    assert len(out["spikes"][a]) > 0            # driven neuron fires
    assert len(out["spikes"][b]) > 0            # signal propagates electrochemically

    cp = net.checkpoint()
    v_b = net.neurons[b].V
    net.run(100.0, 0.1, i_ext_fn=None)
    net.restore(cp)
    assert abs(net.neurons[b].V - v_b) < 1e-12  # exact state restore


def test_inhibition_reduces_firing():
    # Feed-forward inhibition (robust, not delay-sensitive): directly drive both
    # an excitatory target E and an inhibitory neuron I; an active I->E GABA-A
    # synapse (E_Cl below operating range) should reduce E's firing.
    def count_e(with_inh):
        net = Network()
        e = net.add_neuron(IntegratedNeuron(P, b_pA=15.0))
        i = net.add_neuron(IntegratedNeuron(P, b_pA=2.0, tauw_ms=30.0))
        if with_inh:
            net.connect(i, e, chemical.gabaergic(gmax=200.0, e_rev_mV=-75.0))
        # E driven to fire; I driven concurrently so it inhibits E
        drive = lambda t: [500.0 if (t % (1000.0 / 15)) < 6.0 else 0.0,
                           700.0 if (t % (1000.0 / 40)) < 4.0 else 0.0]
        return len(net.run(1000.0, 0.1, i_ext_fn=drive)["spikes"][e])
    assert count_e(True) < count_e(False)        # inhibition reduces E firing


def test_graupner_brunel_bounded_and_moves():
    g = GraupnerBrunel(rho0=0.5)
    dt = 0.5
    pre = {int((r * 100 + 50) / dt) for r in range(30)}
    post = {int((r * 100 + 55) / dt) for r in range(30)}
    for k in range(int(30 * 100 / dt)):
        g.step(dt, k in pre, k in post)
    assert 0.0 <= g.rho <= 1.0
    assert g.rho != 0.5                          # calcium pairing moved efficacy
