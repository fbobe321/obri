"""Small coupled electrochemical network (Track S).

Neurons are AdEx cells (electrical); connections are chemical synapses
(receptors + Tsodyks-Markram release) whose weight can be modulated by STDP.
Everything advances on one shared time step so synaptic current, spiking, and
plasticity stay causally consistent and the run is reproducible.

Units: nS, pF, mV, pA, ms.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np

from projectv.living.reconstruction import Passive
from projectv.synapses.chemical import ChemicalSynapse
from projectv.synapses.plasticity import STDP


class IntegratedNeuron:
    """AdEx neuron receiving summed synaptic + external current."""

    def __init__(self, passive: Passive, vth_mV=-50.0, vreset_mV=None,
                 DeltaT_mV=2.0, a_nS=1.0, b_pA=40.0, tauw_ms=100.0,
                 vpeak_mV=0.0, v_floor_mV=-120.0, name="n"):
        self.p = passive
        self.vth, self.DeltaT = vth_mV, DeltaT_mV
        self.vreset = vreset_mV if vreset_mV is not None else passive.vrest_mV
        self.a, self.b, self.tauw, self.vpeak = a_nS, b_pA, tauw_ms, vpeak_mV
        # NUMERICAL SAFETY GUARD (not a biophysical E_K clamp). Investigation
        # (docs/INTEGRATED_DIGITAL_NEURON.md) showed the earlier -237 mV
        # undershoot was a forward-Euler instability that DIVERGES at coarse dt
        # and converges to ~-85 mV as dt->0 — i.e. the real fix is a small
        # timestep (dt <= ~0.01 ms here), NOT a clamp. This guard only prevents
        # catastrophic blow-up/NaN at coarse dt; at a correct dt it rarely engages.
        self.v_floor = v_floor_mV
        self.name = name
        self.V = passive.vrest_mV
        self.w = 0.0
        self.spiked = False

    def step(self, dt_ms: float, i_in_pA: float) -> bool:
        gL, C, EL = self.p.gL_nS, self.p.C_pF, self.p.vrest_mV
        exp_arg = np.clip((self.V - self.vth) / self.DeltaT, -50.0, 20.0)
        dV = (-gL * (self.V - EL) + gL * self.DeltaT * np.exp(exp_arg)
              - self.w + i_in_pA) / C
        self.V += dt_ms * dV
        if self.V < self.v_floor:            # K+-reversal hyperpolarization floor
            self.V = self.v_floor
        self.w += dt_ms * (self.a * (self.V - EL) - self.w) / self.tauw
        self.spiked = self.V >= self.vpeak
        if self.spiked:
            self.V = self.vreset
            self.w += self.b
        return self.spiked

    def state(self):
        return {"V": self.V, "w": self.w}


@dataclass
class Connection:
    pre: int
    post: int
    synapse: ChemicalSynapse
    stdp: STDP | None = None
    w: float = 1.0          # synaptic weight (scales synaptic current)
    base_w: float = 1.0


@dataclass
class Network:
    neurons: list[IntegratedNeuron] = field(default_factory=list)
    connections: list[Connection] = field(default_factory=list)
    t_ms: float = 0.0

    def add_neuron(self, n: IntegratedNeuron) -> int:
        self.neurons.append(n)
        return len(self.neurons) - 1

    def connect(self, pre: int, post: int, synapse: ChemicalSynapse,
                stdp: STDP | None = None, w: float = 1.0) -> Connection:
        c = Connection(pre, post, synapse, stdp, w, w)
        self.connections.append(c)
        return c

    def reset(self):
        for n in self.neurons:
            n.V = n.p.vrest_mV; n.w = 0.0; n.spiked = False
        for c in self.connections:
            c.synapse.reset()
            c.w = c.base_w
            if c.stdp:
                c.stdp.w = c.base_w
        self.t_ms = 0.0

    def step(self, dt_ms: float, i_ext_pA=None) -> list[bool]:
        """Advance one step. i_ext_pA: per-neuron external current (list/array).

        Order: read last step's spikes -> synaptic currents -> plasticity ->
        integrate neurons -> record new spikes.
        """
        spiked_prev = [n.spiked for n in self.neurons]
        i_syn = [0.0] * len(self.neurons)
        for c in self.connections:
            isyn = c.synapse.step(dt_ms, spiked_prev[c.pre], self.neurons[c.post].V)
            i_syn[c.post] += c.w * isyn
            if c.stdp is not None:
                c.w = c.stdp.step(dt_ms, spiked_prev[c.pre], spiked_prev[c.post])
        iext = i_ext_pA if i_ext_pA is not None else [0.0] * len(self.neurons)
        out = []
        for idx, n in enumerate(self.neurons):
            out.append(n.step(dt_ms, i_syn[idx] * -1.0 + iext[idx]))
            # note: synapse current uses the "subtracted" convention; synaptic
            # drive enters the neuron as -i_syn, so depolarising EPSCs (negative
            # i_syn) add positive current.
        self.t_ms += dt_ms
        return out

    def run(self, dur_ms: float, dt_ms: float, i_ext_fn=None):
        """Run and record per-neuron spike times + weight trajectories."""
        n_steps = int(dur_ms / dt_ms)
        spikes = [[] for _ in self.neurons]
        w_hist = {id(c): [] for c in self.connections}
        for k in range(n_steps):
            iext = i_ext_fn(self.t_ms) if i_ext_fn else None
            fired = self.step(dt_ms, iext)
            for i, f in enumerate(fired):
                if f:
                    spikes[i].append(self.t_ms)
            for c in self.connections:
                w_hist[id(c)].append(c.w)
        return {"spikes": spikes, "weights": w_hist,
                "final_weights": {f"{c.pre}->{c.post}": c.w for c in self.connections}}

    def checkpoint(self) -> dict:
        return {"t_ms": self.t_ms,
                "neurons": [copy.deepcopy(n.state()) for n in self.neurons],
                "weights": [c.w for c in self.connections]}

    def restore(self, cp: dict):
        self.t_ms = cp["t_ms"]
        for n, s in zip(self.neurons, cp["neurons"]):
            n.V, n.w = s["V"], s["w"]
        for c, w in zip(self.connections, cp["weights"]):
            c.w = w
            if c.stdp:
                c.stdp.w = w
