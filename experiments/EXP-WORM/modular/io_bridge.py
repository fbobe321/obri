"""EXP-WORM / WP-B — neural <-> body I/O compatibility.

The validated closed loop couples the nervous system to the body through two ports
(closedloop/bridge.py): NMJBridge (motor read-out) and ProprioceptiveBridge (sensory input).
Because ModularNS satisfies the same NeuronStateContract as ConnectomeNS (V, N, names,
name_index, activations, index), those bridges accept a ModularNS UNCHANGED.

This module provides:
  * check_io_compatibility(ns, nmj, prop, body) -> IOCompatibilityReport
    a structural check that the neural side and the body side agree on sizes and ports.
  * It does NOT re-wire anything; it validates the existing contract.
"""
from __future__ import annotations

from contracts import (IOCompatibilityReport, MotorReadoutPort, NeuronStateContract,
                       SensoryInputPort)


def check_io_compatibility(ns, nmj, prop, body) -> IOCompatibilityReport:
    neurons_match = (getattr(nmj, "N", None) == ns.N) and (getattr(prop, "ns", None) is ns)
    muscle_rows_match = (getattr(nmj, "n_rows", getattr(body, "n_seg", None)) == body.n_seg)
    motor_port_bound = isinstance(nmj, MotorReadoutPort)
    sensory_port_bound = isinstance(prop, SensoryInputPort)
    details = dict(
        ns_N=ns.N,
        nmj_N=getattr(nmj, "N", None),
        nmj_rows=getattr(nmj, "n_rows", None),
        body_n_seg=body.n_seg,
        ns_satisfies_neuron_contract=isinstance(ns, NeuronStateContract),
        motor_dorsal_neurons=getattr(nmj, "dorsal_neurons", None),
        motor_ventral_neurons=getattr(nmj, "ventral_neurons", None),
        proprio_db=getattr(prop, "db", None),
        proprio_vb=getattr(prop, "vb", None),
        proprio_global=getattr(prop, "global_cell", None),
    )
    return IOCompatibilityReport(
        neurons_match=bool(neurons_match),
        muscle_rows_match=bool(muscle_rows_match),
        motor_port_bound=bool(motor_port_bound),
        sensory_port_bound=bool(sensory_port_bound),
        details=details,
    )
