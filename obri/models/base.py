"""Neuron model interface and registry (FR-02).

A :class:`NeuronModel` is a vectorised, stateless-except-for-``state`` update
rule. The simulation runtime owns the synaptic weight matrix and calls
``model.step`` once per timestep with the synaptic input current for every
neuron. This keeps dynamics (the model) cleanly separable from connectivity
(the connectome) and topology-of-compute (the runtime).

Contract for ``step``:
    inputs  : state (opaque to runtime), syn_input array shape (N,), dt
    returns : (new_state, output) where ``output`` is the per-neuron signal
              propagated along synapses next step (spikes in {0,1} or a rate).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable

import numpy as np

NeuronState = Any  # each model defines its own concrete state container


class NeuronModel(ABC):
    """Base class for all neuron dynamics."""

    #: short, unique name used by the registry and in experiment configs
    name: str = "base"

    @abstractmethod
    def init_state(self, n: int, rng: np.random.Generator) -> NeuronState:
        """Return initial state for ``n`` neurons."""

    @abstractmethod
    def step(
        self, state: NeuronState, syn_input: np.ndarray, dt: float
    ) -> tuple[NeuronState, np.ndarray]:
        """Advance one timestep. Returns (new_state, output[N])."""

    @abstractmethod
    def output(self, state: NeuronState) -> np.ndarray:
        """Current output signal without advancing (for observation)."""

    def params(self) -> dict:
        """JSON-serialisable parameters, logged into every experiment run."""
        return {"name": self.name}

    def __repr__(self) -> str:
        return f"{type(self).__name__}({self.params()})"


# -- registry ---------------------------------------------------------------
_REGISTRY: dict[str, Callable[..., NeuronModel]] = {}


def register(name: str) -> Callable[[type[NeuronModel]], type[NeuronModel]]:
    def deco(cls: type[NeuronModel]) -> type[NeuronModel]:
        if name in _REGISTRY:
            raise ValueError(f"model {name!r} already registered")
        _REGISTRY[name] = cls
        cls.name = name
        return cls
    return deco


def get_model(name: str, **kwargs) -> NeuronModel:
    if name not in _REGISTRY:
        raise KeyError(f"unknown neuron model {name!r}; available: {available()}")
    return _REGISTRY[name](**kwargs)


def available() -> list[str]:
    return sorted(_REGISTRY)
