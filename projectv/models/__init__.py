"""Pluggable neuron and synapse dynamics (FR-02).

The same connectome must run under more than one neuron model. Every model
implements :class:`~projectv.models.base.NeuronModel`; the registry lets
experiments select a model by name for sweeps (FR-07, V-007).
"""

from projectv.models.base import NeuronModel, NeuronState, register, get_model, available
from projectv.models.lif import LIFNeuron
from projectv.models.rate import RateNeuron

__all__ = [
    "NeuronModel",
    "NeuronState",
    "LIFNeuron",
    "RateNeuron",
    "register",
    "get_model",
    "available",
]
