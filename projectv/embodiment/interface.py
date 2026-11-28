"""Sensory/motor adapters, a toy body, and the closed-loop driver (FR-04).

FR-04 acceptance: "Environment sensor events alter neural state; neural outputs
alter body." The :class:`ClosedLoop` wires:

    body/world state --[SensoryInterface]--> afferent current
                      --> brain (SimulationRuntime) one step -->
    efferent output   --[MotorInterface]----> body actuation --> new world state

Interfaces are explicit, parameterised maps so that the fly-body adapter (later,
FlyGym/MuJoCo) can replace :class:`ToyBody` without touching the brain.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from projectv.simulators.runtime import SimulationRuntime


class SensoryInterface:
    """Maps a world-state vector onto injected current for afferent neurons.

    ``afferent_ids`` are the neuron ids that receive sensory drive; ``encoder``
    maps the body's sensor vector to a current for exactly those neurons.
    """

    def __init__(self, afferent_ids: list[int], encoder, gain: float = 1.0):
        self.afferent_ids = list(afferent_ids)
        self.encoder = encoder
        self.gain = gain

    def to_current(self, n_total: int, id_index: dict[int, int],
                   sensors: np.ndarray) -> np.ndarray:
        current = np.zeros(n_total, dtype=np.float64)
        drive = self.gain * np.asarray(self.encoder(sensors), dtype=np.float64)
        for nid, val in zip(self.afferent_ids, drive):
            current[id_index[nid]] = val
        return current


class MotorInterface:
    """Maps efferent neuron output onto a body actuation vector."""

    def __init__(self, efferent_ids: list[int], decoder, gain: float = 1.0):
        self.efferent_ids = list(efferent_ids)
        self.decoder = decoder
        self.gain = gain

    def to_action(self, output: np.ndarray, id_index: dict[int, int]) -> np.ndarray:
        signal = np.array([output[id_index[nid]] for nid in self.efferent_ids])
        return self.gain * np.asarray(self.decoder(signal), dtype=np.float64)


class Body(Protocol):
    """Minimal body contract the closed loop depends on."""

    def reset(self) -> np.ndarray: ...
    def step(self, action: np.ndarray) -> np.ndarray: ...  # returns sensors
    @property
    def state(self) -> dict: ...


class ToyBody:
    """A dependency-free 2D kinematic agent on a plane with one attractant.

    Sensors: [dx, dy] unit vector toward a target (a crude chemotaxis cue).
    Action : [vx, vy] velocity. Stable, bounded, and deterministic — enough to
    produce repeatable sensorimotor traces (G2 exit criterion) and to serve as
    the body-only control baseline the risk register demands.
    """

    def __init__(self, target=(1.0, 0.0), max_speed: float = 0.05,
                 start=(0.0, 0.0)):
        self.target = np.asarray(target, dtype=np.float64)
        self.max_speed = max_speed
        self._start = np.asarray(start, dtype=np.float64)
        self.pos = self._start.copy()

    def reset(self) -> np.ndarray:
        self.pos = self._start.copy()
        return self._sensors()

    def _sensors(self) -> np.ndarray:
        delta = self.target - self.pos
        norm = np.linalg.norm(delta)
        return delta / norm if norm > 1e-9 else np.zeros(2)

    def step(self, action: np.ndarray) -> np.ndarray:
        v = np.asarray(action, dtype=np.float64)[:2]
        speed = np.linalg.norm(v)
        if speed > self.max_speed:
            v = v * (self.max_speed / speed)
        self.pos = self.pos + v
        return self._sensors()

    @property
    def state(self) -> dict:
        return {"pos": self.pos.tolist(),
                "distance_to_target": float(np.linalg.norm(self.target - self.pos))}


@dataclass
class LoopTrace:
    """Recorded closed-loop rollout."""

    sensors: np.ndarray           # (steps, n_sensors)
    actions: np.ndarray           # (steps, n_actions)
    positions: np.ndarray         # (steps, 2) toy-body convenience
    brain_output: np.ndarray      # (steps, N)
    metadata: dict = field(default_factory=dict)

    @property
    def steps(self) -> int:
        return self.sensors.shape[0]


class ClosedLoop:
    """Drives world -> sensory -> brain -> motor -> world for N steps (FR-04)."""

    def __init__(self, runtime: SimulationRuntime, body: Body,
                 sensory: SensoryInterface, motor: MotorInterface):
        self.runtime = runtime
        self.body = body
        self.sensory = sensory
        self.motor = motor
        self._id_index = {nid: i for i, nid in enumerate(runtime.neuron_ids)}

    def rollout(self, steps: int, brain_substeps: int = 1) -> LoopTrace:
        """Run ``steps`` sensorimotor cycles; brain advances ``brain_substeps``
        simulation steps per cycle (afferent current held across substeps)."""
        sensors = self.body.reset()
        n_sensors = len(sensors)
        sens_log = np.zeros((steps, n_sensors))
        act_log: list[np.ndarray] = []
        pos_log = np.zeros((steps, 2))
        out_log = np.zeros((steps, self.runtime.n))

        for t in range(steps):
            current = self.sensory.to_current(self.runtime.n, self._id_index, sensors)
            result = self.runtime.run(
                brain_substeps,
                inputs=lambda step, out, c=current: c,
            )
            output = result.spikes[-1]
            action = self.motor.to_action(output, self._id_index)
            sens_log[t] = sensors
            act_log.append(action)
            out_log[t] = output
            pos_log[t] = np.asarray(getattr(self.body, "pos", [0.0, 0.0]))[:2]
            sensors = self.body.step(action)

        a0 = act_log[0] if act_log else np.zeros(0)
        actions = np.zeros((steps, len(a0)))
        for i, a in enumerate(act_log):
            actions[i] = a
        return LoopTrace(
            sensors=sens_log, actions=actions, positions=pos_log,
            brain_output=out_log,
            metadata={"final_state": self.body.state, "brain_substeps": brain_substeps},
        )
