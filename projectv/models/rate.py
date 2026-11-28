"""Rate-based neuron (FR-02 alternative dynamics).

Satisfies the FR-02 acceptance test: "same graph runs with LIF plus at least
one alternative model". Here each neuron carries a continuous activation that
relaxes toward a nonlinearity of its input:

    tau * dr/dt = -r + f(I_syn)

with f a saturating nonlinearity (tanh or relu). Cheaper and smoother than LIF;
useful for V-007 (compare LIF / rate / conductance / learned dynamics) and as a
differentiable substrate for Track B training experiments.
"""

from __future__ import annotations

import numpy as np

from projectv.models.base import NeuronModel, register


@register("rate")
class RateNeuron(NeuronModel):
    def __init__(self, tau: float = 0.020, gain: float = 1.0,
                 nonlinearity: str = "tanh"):
        self.tau = tau
        self.gain = gain
        self.nonlinearity = nonlinearity
        self._f = {"tanh": np.tanh,
                   "relu": lambda x: np.maximum(0.0, x),
                   "linear": lambda x: x}[nonlinearity]

    def init_state(self, n: int, rng: np.random.Generator) -> dict:
        return {"r": np.zeros(n, dtype=np.float64)}

    def step(self, state: dict, syn_input: np.ndarray, dt: float) -> tuple[dict, np.ndarray]:
        r = state["r"]
        target = self._f(self.gain * syn_input)
        r = r + (dt / self.tau) * (-r + target)
        return {"r": r}, r

    def output(self, state: dict) -> np.ndarray:
        return state["r"]

    def params(self) -> dict:
        return {"name": self.name, "tau": self.tau, "gain": self.gain,
                "nonlinearity": self.nonlinearity}
