"""OBRI-RC submission interface (PRD v1.8 §9.3).

A reconstruction method subclasses `Reconstructor`. The evaluator calls `fit` with the
task's PUBLIC training observations, then asks the candidate to GENERATE its own observable
under withheld stimuli/perturbations (`predict`). Optionally the candidate reports recovered
mechanisms for E3 scoring and calibrated uncertainty. Any framework may back the
implementation; the candidate NEVER receives the reference's hidden parameters/state.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


class Reconstructor(ABC):
    """Base class for an OBRI-RC submission."""

    #: human-readable name for the scorecard
    name: str = "unnamed"

    @abstractmethod
    def fit(self, observations: dict, metadata: dict) -> None:
        """Calibrate to a task's PUBLIC training data.

        observations: task-defined dict (e.g. {"stimuli": [...], "bold": [...],
            optional sparse channels}). metadata: task spec (observation modality, dt,
            which equivalence levels are scorable, resource limits). No hidden params.
        """

    @abstractmethod
    def predict(self, stimulus: np.ndarray, dt: float, perturbation=None) -> np.ndarray:
        """Generate the candidate's own observable under a (withheld) stimulus.

        Must run the candidate's internal dynamics — not replay a target. `perturbation` is
        an optional task-defined intervention label (e.g. "silence_pop0") the candidate
        should apply to ITS OWN model (E2 functional test). Returns an array matching the
        task's observation shape (e.g. (T, n_channels))."""

    # ---- optional capabilities (default: not provided) ----
    def report_mechanisms(self) -> dict | None:
        """Return recovered hidden mechanisms for E3 scoring, e.g.
        {"W": (K,K) array, "tau_Ca": float, "eta": float, "tau_forget": float}.
        Return None if the method does not expose mechanisms (E3 -> not_evaluable)."""
        return None

    def predict_uncertainty(self, stimulus: np.ndarray, dt: float):
        """Optional predictive std for calibration scoring. None if unsupported."""
        return None

    def checkpoint(self):
        return None

    def restore(self, cp) -> None:
        pass
