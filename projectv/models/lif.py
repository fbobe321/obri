"""Leaky integrate-and-fire neuron (FR-02 reference dynamics).

This is the PRD's named reference model. It is a current-based LIF with
absolute refractory period, vectorised over the whole population.

Membrane update (per neuron, Euler):
    tau_m * dV/dt = -(V - V_rest) + R * I_syn
A spike is emitted when V crosses V_thresh; V resets to V_reset and the neuron
is clamped at V_reset for ``refractory`` seconds.

State is a plain dict of numpy arrays so it round-trips cleanly through the
runtime's checkpoint/replay (FR-05).
"""

from __future__ import annotations

import numpy as np

from projectv.models.base import NeuronModel, register


@register("lif")
class LIFNeuron(NeuronModel):
    def __init__(
        self,
        tau_m: float = 0.020,      # membrane time constant (s)
        v_rest: float = 0.0,
        v_reset: float = 0.0,
        v_thresh: float = 1.0,
        r_m: float = 1.0,          # membrane resistance (scales input current)
        refractory: float = 0.002, # absolute refractory period (s)
    ):
        self.tau_m = tau_m
        self.v_rest = v_rest
        self.v_reset = v_reset
        self.v_thresh = v_thresh
        self.r_m = r_m
        self.refractory = refractory

    def init_state(self, n: int, rng: np.random.Generator) -> dict:
        return {
            "v": np.full(n, self.v_rest, dtype=np.float64),
            "refrac": np.zeros(n, dtype=np.float64),  # time remaining in refractory
            "spikes": np.zeros(n, dtype=np.float64),
        }

    def step(self, state: dict, syn_input: np.ndarray, dt: float) -> tuple[dict, np.ndarray]:
        v = state["v"]
        refrac = state["refrac"]
        active = refrac <= 0.0
        dv = (-(v - self.v_rest) + self.r_m * syn_input) * (dt / self.tau_m)
        v = np.where(active, v + dv, self.v_reset)
        spikes = (v >= self.v_thresh) & active
        v = np.where(spikes, self.v_reset, v)
        refrac = np.where(spikes, self.refractory, np.maximum(0.0, refrac - dt))
        spikes_f = spikes.astype(np.float64)
        return (
            {"v": v, "refrac": refrac, "spikes": spikes_f},
            spikes_f,
        )

    def output(self, state: dict) -> np.ndarray:
        return state["spikes"]

    def params(self) -> dict:
        return {
            "name": self.name,
            "tau_m": self.tau_m,
            "v_rest": self.v_rest,
            "v_reset": self.v_reset,
            "v_thresh": self.v_thresh,
            "r_m": self.r_m,
            "refractory": self.refractory,
        }
