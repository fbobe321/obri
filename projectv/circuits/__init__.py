"""Track S — integrated electrochemical neuron + small-circuit simulation.

Combines the electrical (AdEx), chemical-synapse (receptors + Tsodyks-Markram
release), and plasticity (STDP) components into a single coupled network stepped
on a shared clock: neurons receive external and synaptic current, communicate
electrochemically, and adapt their connections.

This is a mechanism integration (Track S seed), not a performance-oriented
network — small, inspectable, reproducible. Biological validation of the
*circuit* as a whole is future work; the synaptic layer it uses was validated
against measured human STP (see docs/SYNAPSE_ENGINE.md).
"""

from projectv.circuits.network import Network, IntegratedNeuron, Connection

__all__ = ["Network", "IntegratedNeuron", "Connection"]
