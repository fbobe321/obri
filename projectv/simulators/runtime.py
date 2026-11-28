"""Deterministic simulation runtime.

Compiles a :class:`~projectv.connectome.graph.Connectome` into a weight matrix
and advances a :class:`~projectv.models.base.NeuronModel` over discrete
timesteps. This is the CPU-first *reference* implementation the PRD requires
before any accelerator-optimized backend (section 10: "CPU-first reference
parity should precede multi-GPU optimization").

Guarantees:
  * Determinism (FR-08): identical (connectome, model, seed, inputs, dt) ->
    identical outputs, verified by :meth:`SimulationResult.content_hash`.
  * Checkpoint / replay (FR-05): :meth:`SimulationRuntime.checkpoint` captures
    full state; resuming from it and running the remaining steps reproduces the
    single-shot trajectory within numerical tolerance.

The runtime is backend-pluggable via ``matrix_backend={"dense","sparse"}``;
sparse uses scipy CSR for large graphs, dense uses numpy for small ones.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Callable

import numpy as np

from projectv.connectome.graph import Connectome
from projectv.models.base import NeuronModel


# An input function maps a timestep index + current output to an external
# current injected into each neuron (sensory drive, stimulation, clamps).
InputFn = Callable[[int, np.ndarray], np.ndarray]


@dataclass
class Checkpoint:
    """Full runtime state needed to resume a simulation bit-for-bit."""

    step: int
    model_state: dict
    last_output: np.ndarray
    rng_state: dict
    neuron_ids: list[int]

    def clone(self) -> "Checkpoint":
        return copy.deepcopy(self)


@dataclass
class SimulationResult:
    """Outputs and recorded traces of a run."""

    spikes: np.ndarray            # shape (steps, N): per-step output signal
    neuron_ids: list[int]
    dt: float
    seed: int
    model_params: dict
    connectome_hash: str
    membrane_trace: np.ndarray | None = None  # optional (steps, N) for LIF 'v'
    metadata: dict = field(default_factory=dict)

    @property
    def steps(self) -> int:
        return self.spikes.shape[0]

    def firing_rates(self) -> np.ndarray:
        """Mean output per neuron over the run (Hz for spike models)."""
        return self.spikes.mean(axis=0) / self.dt

    def content_hash(self) -> str:
        import hashlib
        h = hashlib.sha256()
        h.update(np.ascontiguousarray(self.spikes).round(6).tobytes())
        h.update(str(self.connectome_hash).encode())
        return h.hexdigest()


class SimulationRuntime:
    def __init__(
        self,
        connectome: Connectome,
        model: NeuronModel,
        *,
        dt: float = 0.001,
        seed: int = 0,
        matrix_backend: str = "dense",
        record_membrane: bool = False,
    ):
        self.connectome = connectome
        self.model = model
        self.dt = dt
        self.seed = seed
        self.matrix_backend = matrix_backend
        self.record_membrane = record_membrane

        self.neuron_ids = connectome.neuron_ids()
        self.n = len(self.neuron_ids)
        if matrix_backend == "sparse":
            self.W = connectome.sparse_weight_matrix()
        elif matrix_backend == "dense":
            self.W = connectome.weight_matrix(dtype=np.float64)
        else:
            raise ValueError(f"unknown matrix_backend {matrix_backend!r}")

        self._rng = np.random.default_rng(seed)
        self._state = model.init_state(self.n, self._rng)
        self._last_output = np.zeros(self.n, dtype=np.float64)
        self._step = 0

    # -- core loop ----------------------------------------------------------
    def _syn_input(self) -> np.ndarray:
        if self.matrix_backend == "sparse":
            return self.W.dot(self._last_output)
        return self.W @ self._last_output

    def run(
        self,
        steps: int,
        inputs: InputFn | None = None,
    ) -> SimulationResult:
        """Advance ``steps`` timesteps, recording the output every step."""
        out = np.zeros((steps, self.n), dtype=np.float64)
        v_trace = (
            np.zeros((steps, self.n), dtype=np.float64)
            if self.record_membrane else None
        )
        for t in range(steps):
            drive = self._syn_input()
            if inputs is not None:
                drive = drive + inputs(self._step, self._last_output)
            self._state, output = self.model.step(self._state, drive, self.dt)
            self._last_output = output
            out[t] = output
            if v_trace is not None and "v" in self._state:
                v_trace[t] = self._state["v"]
            self._step += 1
        return SimulationResult(
            spikes=out,
            neuron_ids=self.neuron_ids,
            dt=self.dt,
            seed=self.seed,
            model_params=self.model.params(),
            connectome_hash=self.connectome.content_hash(),
            membrane_trace=v_trace,
            metadata={"matrix_backend": self.matrix_backend,
                      "start_step": self._step - steps},
        )

    # -- checkpoint / replay (FR-05) ---------------------------------------
    def checkpoint(self) -> Checkpoint:
        return Checkpoint(
            step=self._step,
            model_state=copy.deepcopy(self._state),
            last_output=self._last_output.copy(),
            rng_state=self._rng.bit_generator.state,
            neuron_ids=list(self.neuron_ids),
        )

    def restore(self, cp: Checkpoint) -> None:
        if cp.neuron_ids != self.neuron_ids:
            raise ValueError("checkpoint neuron ordering does not match runtime")
        self._step = cp.step
        self._state = copy.deepcopy(cp.model_state)
        self._last_output = cp.last_output.copy()
        self._rng.bit_generator.state = cp.rng_state
