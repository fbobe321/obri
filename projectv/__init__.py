"""Project V — Whole-Brain Emulation research foundation.

This package implements the G0 ("Foundation") capability gate of the Project V
PRD: runnable, inspectable, reproducible core abstractions for connectome
import, pluggable neuron dynamics, a deterministic simulation runtime,
closed-loop embodiment, an experiment registry + scorecard, and provenance /
uncertainty ledgers.

Nothing here claims biological fidelity. Every component is designed so that
*measured*, *inferred*, *simulated*, and *hypothetical* attributes stay
visibly separated (see :mod:`projectv.uncertainty`).
"""

__version__ = "0.1.0"

from projectv.connectome.graph import Connectome, Neuron, Synapse
from projectv.uncertainty.ledger import Provenance, UncertaintyLedger

__all__ = [
    "__version__",
    "Connectome",
    "Neuron",
    "Synapse",
    "Provenance",
    "UncertaintyLedger",
]
