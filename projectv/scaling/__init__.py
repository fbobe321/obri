"""Connectome graph-scaling infrastructure (EXP-NSE01, PRD v2.0 Workstream G).

EXPLORATORY scaling infrastructure. Scaling node count is a *construction* task:
it does NOT imply intelligence, consciousness, or emergent capability, and a
scaled graph is NOT a reconstruction of a larger animal. This package only builds
graphs deterministically and measures their topology; computational feasibility,
dynamical stability, functional capability, biological plausibility and emergence
are separate questions for later experiments.
"""

from projectv.scaling.graph_expand import (
    BYTES_PER_EDGE,
    ConnectomeGraph,
    MemoryBudgetExceeded,
    estimate_memory,
    load_real_connectome,
    proportional,
    replicate,
    validate_proportional,
    validate_replication,
)

__all__ = [
    "BYTES_PER_EDGE",
    "ConnectomeGraph",
    "MemoryBudgetExceeded",
    "estimate_memory",
    "load_real_connectome",
    "proportional",
    "replicate",
    "validate_proportional",
    "validate_replication",
]
