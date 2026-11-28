"""Chemical synapse: calcium-dependent release (short-term plasticity) + receptors.

Release uses the Tsodyks-Markram model (facilitation u, depression/resources R).
Per presynaptic spike the release factor is u*R; a depressing synapse (high U)
weakens with repetition, a facilitating synapse (low U, long tau_f) strengthens
— reproducing paired-pulse depression/facilitation. The released transmitter
drives one or more postsynaptic receptors (see receptors.py).

Deterministic by default (release = expected value u*R). Probabilistic vesicle
release is available with a seeded RNG for reproducible stochastic replay
(PRD v1.2 §3.5).
"""

from __future__ import annotations

import numpy as np

from projectv.synapses.receptors import Receptor, AMPA, NMDA, GABAA


class TsodyksMarkram:
    """Short-term plasticity state. U baseline release prob; tau_f facilitation;
    tau_d depression (resource recovery)."""

    def __init__(self, U: float = 0.5, tau_f_ms: float = 100.0, tau_d_ms: float = 800.0):
        self.U, self.tau_f, self.tau_d = U, tau_f_ms, tau_d_ms
        self.u = U        # utilization (facilitation variable)
        self.x = 1.0      # available resources (depression variable)
        self._t_last = None

    def reset(self):
        self.u, self.x, self._t_last = self.U, 1.0, None

    def release(self, t_ms: float) -> float:
        """Release factor u*x for a spike at absolute time t_ms (Tsodyks-Markram)."""
        if self._t_last is None:
            self.u, self.x = self.U, 1.0
        else:
            dt = t_ms - self._t_last
            # facilitation: u relaxes toward 0 (tau_f) then is bumped by U
            self.u = self.u * np.exp(-dt / self.tau_f)
            self.u = self.u + self.U * (1 - self.u)
            # depression: resources recover toward 1 (tau_d)
            self.x = self.x * np.exp(-dt / self.tau_d) + (1 - np.exp(-dt / self.tau_d))
        rel = self.u * self.x
        self.x = self.x - rel          # resources consumed by this release
        self._t_last = t_ms
        return float(rel)


# convenience named synapse types (gmax in nS; literature-ish, INFERRED)
def glutamatergic(gmax_ampa=0.5, gmax_nmda=0.3, U=0.5, tau_f=100.0, tau_d=800.0,
                  depressing=True):
    if not depressing:
        U, tau_f, tau_d = 0.15, 500.0, 50.0
    return ChemicalSynapse([AMPA(gmax_ampa), NMDA(gmax_nmda)],
                           TsodyksMarkram(U, tau_f, tau_d), name="glutamatergic")


def gabaergic(gmax=0.8, e_rev_mV=-70.0, U=0.25, tau_f=20.0, tau_d=700.0):
    return ChemicalSynapse([GABAA(gmax, e_rev_mV)],
                           TsodyksMarkram(U, tau_f, tau_d), name="GABAergic")


class ChemicalSynapse:
    def __init__(self, receptors: list[Receptor], stp: TsodyksMarkram,
                 name: str = "chemical", p_release: float = 1.0,
                 rng: np.random.Generator | None = None):
        self.receptors = receptors
        self.stp = stp
        self.name = name
        self.p_release = p_release           # <1 => probabilistic vesicle release
        self.rng = rng or np.random.default_rng(0)
        self._t = 0.0

    def reset(self):
        for r in self.receptors:
            r.reset()
        self.stp.reset()
        self._t = 0.0

    def step(self, dt_ms: float, pre_spiked: bool, v_post_mV: float) -> float:
        """Advance dt; if pre spiked, release transmitter. Return I_syn (pA)."""
        self._t += dt_ms
        if pre_spiked:
            rel = self.stp.release(self._t)
            if self.p_release < 1.0:
                rel = rel if self.rng.random() < self.p_release else 0.0
            for r in self.receptors:
                r.add_release(rel)
        for r in self.receptors:
            r.step(dt_ms)
        return sum(r.current_pA(v_post_mV) for r in self.receptors)

    def conductance_nS(self) -> float:
        return sum(r.conductance_nS() for r in self.receptors)
