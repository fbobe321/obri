#!/usr/bin/env python3
"""EXP-S01 — integrated electrochemical circuit (Track S, PRD v1.3 §3 Track S).

Integrates electrical (AdEx), chemical-synaptic (AMPA/NMDA/GABA-A + TM release),
and plasticity (STDP) components into a small adapting circuit:

    input --glu(STDP)--> E1 --glu--> I   ,   I --GABA--> E1   (feedback inhibition)

Demonstrates, on one shared clock:
  1. electrochemical propagation (input spikes -> E1 spikes -> I spikes),
  2. E/I regulation (feedback inhibition reduces E1 firing vs ablated control),
  3. activity-dependent adaptation (STDP changes the input->E1 weight),
  4. retention + state fidelity (checkpoint, run silence, restore exactly).

HONESTY: connection strengths are EFFECTIVE/lumped (one modelled connection
stands for a bundle, so it can drive a postsynaptic spike — a single cortical
synapse cannot). The synaptic layer was validated vs measured human STP
(EXP-VF02); the circuit as a whole is a mechanism integration, NOT yet validated
against a measured biological circuit. reference_simulation.

Usage:  .venv/bin/python experiments/circuits/exp_s01_integrated_circuit.py
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living.reconstruction import Passive              # noqa: E402
from projectv.synapses import chemical                          # noqa: E402
from projectv.synapses.plasticity import STDP                   # noqa: E402
from projectv.circuits import Network, IntegratedNeuron         # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

DT = 0.01  # fine step: AdEx forward-Euler needs dt<=~0.01ms for stable hyperpolarization (see INTEGRATED_DIGITAL_NEURON.md)


def build(with_inhibition=True, stdp=True):
    p = Passive(rin_Mohm=200.0, tau_ms=12.0, vrest_mV=-65.0)
    net = Network()
    # input is a low-adaptation relay so it follows the drive reliably
    inp = net.add_neuron(IntegratedNeuron(p, b_pA=2.0, tauw_ms=30.0, name="input"))
    e1 = net.add_neuron(IntegratedNeuron(p, b_pA=15.0, name="E1"))  # modest adaptation
    inh = net.add_neuron(IntegratedNeuron(p, b_pA=10.0, name="I"))
    # effective (lumped) strong excitatory connections so spikes propagate
    net.connect(inp, e1, chemical.glutamatergic(gmax_ampa=130.0, gmax_nmda=45.0),
                stdp=STDP(w0=1.0, w_max=3.0, A_plus=0.05, A_minus=0.055) if stdp else None,
                w=1.0)
    net.connect(e1, inh, chemical.glutamatergic(gmax_ampa=130.0, gmax_nmda=45.0), w=1.0)
    if with_inhibition:
        net.connect(inh, e1, chemical.gabaergic(gmax=180.0, e_rev_mV=-75.0), w=1.0)
    return net, inp, e1, inh


def drive_fn(input_idx, n_neurons, rate_hz=12.0, amp_pA=750.0, dur_pulse_ms=6.0):
    """Periodic suprathreshold current pulses into the input neuron."""
    period = 1000.0 / rate_hz

    def f(t_ms):
        iext = [0.0] * n_neurons
        if (t_ms % period) < dur_pulse_ms:
            iext[input_idx] = amp_pA
        return iext
    return f


def main() -> int:
    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "circuits"))
    card = Scorecard(title="EXP-S01 integrated electrochemical circuit")

    with reg.run("EXP-S01", title="3-neuron electrochemical circuit: propagation, E/I, STDP, state",
                 seed=0, params={"neurons": 3, "dt_ms": DT,
                                 "note": "effective/lumped connections; mechanism integration"}) as run:
        # 1-2) propagation + E/I regulation: with vs without feedback inhibition
        results = {}
        for label, inhib in (("with_inhibition", True), ("no_inhibition", False)):
            net, inp, e1, inh = build(with_inhibition=inhib, stdp=False)
            net.reset()
            out = net.run(1000.0, DT, i_ext_fn=drive_fn(inp, len(net.neurons)))
            results[label] = {"input_spikes": len(out["spikes"][inp]),
                              "E1_spikes": len(out["spikes"][e1]),
                              "I_spikes": len(out["spikes"][inh])}
        e1_with = results["with_inhibition"]["E1_spikes"]
        e1_without = results["no_inhibition"]["E1_spikes"]
        inhibition_effect = e1_without - e1_with

        # 3) STDP adaptation over correlated drive
        net, inp, e1, inh = build(with_inhibition=True, stdp=True)
        net.reset()
        conn01 = net.connections[0]
        w0 = conn01.w
        out = net.run(3000.0, DT, i_ext_fn=drive_fn(inp, len(net.neurons)))
        w_after = conn01.w
        potentiated = w_after > w0

        # 4) retention + checkpoint/state fidelity
        cp = net.checkpoint()
        # run 1 s of silence -> weights should be stable (no spikes -> no STDP)
        net.run(1000.0, DT, i_ext_fn=None)
        w_after_silence = conn01.w
        retained = abs(w_after_silence - w_after) < 1e-6
        # restore and verify exact
        net.restore(cp)
        state_exact = (abs(net.connections[0].w - w_after) < 1e-12 and
                       abs(net.neurons[e1].V - cp["neurons"][e1]["V"]) < 1e-12)

        metrics = {
            "propagation": results,
            "E1_spikes_with_inhibition": e1_with,
            "E1_spikes_without_inhibition": e1_without,
            "inhibition_reduced_E1_by": inhibition_effect,
            "stdp_w_input_to_E1": {"before": round(w0, 3), "after": round(w_after, 3),
                                   "potentiated": bool(potentiated)},
            "retention_weight_stable_in_silence": bool(retained),
            "checkpoint_restore_exact": bool(state_exact),
        }
        reg.log_metrics(run, metrics)

        card.record("functional_fidelity", "response_to_unfamiliar_conditions",
                    f"E/I: inhibition cut E1 spikes by {inhibition_effect}",
                    validated_against="reference_simulation",
                    note="feedback inhibition regulates excitatory firing (mechanism)")
        card.record("learning_fidelity", "experience_dependent_change",
                    f"input->E1 weight {w0:.2f}->{w_after:.2f}",
                    validated_against="reference_simulation",
                    note="STDP adapts a connection in the integrated circuit")
        card.record("state_fidelity", "checkpoint_continuation", bool(state_exact),
                    validated_against="none",
                    note="circuit weights + neuron states restore exactly")
        card.record("state_fidelity", "reproducible_internal_state", bool(retained),
                    validated_against="none",
                    note="learned weights stable across silent gap")
        pth = reg.add_artifact(run, "exp_s01.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  propagation (with inhibition): {results['with_inhibition']}")
    print(f"  E/I regulation: E1 spikes {e1_without} (no inh) -> {e1_with} (inh); "
          f"inhibition removed {inhibition_effect}")
    print(f"  STDP input->E1: w {w0:.2f} -> {w_after:.2f} (potentiated={potentiated})")
    print(f"  retention in silence: {retained}   checkpoint exact: {state_exact}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
