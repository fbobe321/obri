"""Track B — single-cell mechanistic models (G-N1).

This package is the cellular-fidelity counterpart to the connectome tooling in
the rest of ``projectv``. It wraps NEURON (electrical + RxD reaction-diffusion)
behind small, inspectable interfaces so that single human-neuron models can be
built, simulated reproducibly, and validated against biological measurements.

Nothing here claims biological fidelity on its own; validation lives in the
experiment registry + scorecard with ``validated_against`` set honestly.
"""

from projectv.cellular.neuron_env import (
    verify_electrical,
    verify_rxd,
    environment_report,
)

__all__ = ["verify_electrical", "verify_rxd", "environment_report"]
