"""Track C/P — chemical & electrical synapses and plasticity (PRD v1.3).

Reusable, inspectable synaptic components built on the existing neuron engine:

  * receptors.py  — AMPA / NMDA (Mg block) / GABA-A conductance kinetics
  * chemical.py   — chemical synapse = Tsodyks-Markram release + receptors
  * plasticity.py — spike-timing-dependent plasticity (pair-based)
  * electrical.py — gap-junction coupling
  * circuit.py    — small coupled multi-neuron integrator (two-neuron and up)

Parameters here are literature/textbook values for mammalian cortex and are
therefore INFERRED, not measured from the specific cell under study. Any
agreement with a biological recording is only claimed where validated against
an actual measurement (`validated_against=biological_recording`); otherwise it
is an inferred-equivalence or simulator result.
"""

from projectv.synapses import receptors, chemical, plasticity, electrical, circuit

__all__ = ["receptors", "chemical", "plasticity", "electrical", "circuit"]
