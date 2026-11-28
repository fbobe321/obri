"""Postsynaptic receptor conductance kinetics (Track C).

Each receptor is a stateful double-exponential conductance driven by
transmitter-release events. Current into the postsynaptic compartment is
  I = g(t) * block(V) * (V - E_rev)      [pA, with g in nS, V in mV]
(sign: positive I here is outward/hyperpolarizing in the dV = (-... )/C
convention used by the neuron sims, so synaptic current is SUBTRACTED there).

Default kinetics are literature values for mammalian cortex (INFERRED):
  AMPA  : tau_rise 0.2 ms, tau_decay 2 ms,  E_rev 0 mV
  NMDA  : tau_rise 2 ms,   tau_decay 80 ms, E_rev 0 mV, Mg2+ voltage block
  GABA-A: tau_rise 0.5 ms, tau_decay 6 ms,  E_rev -70 mV
"""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class Receptor:
    tau_rise_ms: float
    tau_decay_ms: float
    e_rev_mV: float
    gmax_nS: float = 1.0
    name: str = "receptor"

    def __post_init__(self):
        self._gr = 0.0   # rising exponential state
        self._gd = 0.0   # decaying exponential state
        # peak-normalisation so one unit release -> peak conductance gmax
        tp = (self.tau_rise_ms * self.tau_decay_ms /
              (self.tau_decay_ms - self.tau_rise_ms) *
              math.log(self.tau_decay_ms / self.tau_rise_ms)) \
            if self.tau_decay_ms != self.tau_rise_ms else self.tau_rise_ms
        self._norm = 1.0 / (math.exp(-tp / self.tau_decay_ms)
                            - math.exp(-tp / self.tau_rise_ms))

    def reset(self):
        self._gr = self._gd = 0.0

    def add_release(self, amount: float = 1.0):
        self._gr += amount
        self._gd += amount

    def step(self, dt_ms: float):
        self._gr -= dt_ms * self._gr / self.tau_rise_ms
        self._gd -= dt_ms * self._gd / self.tau_decay_ms

    def conductance_nS(self) -> float:
        return self.gmax_nS * self._norm * (self._gd - self._gr)

    def block(self, v_mV: float) -> float:
        return 1.0

    def current_pA(self, v_mV: float) -> float:
        return self.conductance_nS() * self.block(v_mV) * (v_mV - self.e_rev_mV)


class AMPA(Receptor):
    def __init__(self, gmax_nS: float = 1.0):
        super().__init__(0.2, 2.0, 0.0, gmax_nS, "AMPA")


class GABAA(Receptor):
    def __init__(self, gmax_nS: float = 1.0, e_rev_mV: float = -70.0):
        super().__init__(0.5, 6.0, e_rev_mV, gmax_nS, "GABA_A")


class NMDA(Receptor):
    """NMDA with Mg2+ voltage-dependent block (Jahr & Stevens 1990 form)."""

    def __init__(self, gmax_nS: float = 1.0, mg_mM: float = 1.0):
        super().__init__(2.0, 80.0, 0.0, gmax_nS, "NMDA")
        self.mg_mM = mg_mM

    def block(self, v_mV: float) -> float:
        return 1.0 / (1.0 + math.exp(-0.062 * v_mV) * self.mg_mM / 3.57)
