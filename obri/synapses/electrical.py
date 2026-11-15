"""Electrical (gap-junction) coupling (Track C / PRD v1.2 §3.4).

Ohmic junction current from neuron j into neuron i: I = g_ij (V_i - V_j).
Advanced voltage-dependent rectification can extend this later.
"""

from __future__ import annotations


class GapJunction:
    def __init__(self, g_nS: float):
        self.g_nS = g_nS

    def current_into_i_pA(self, v_i_mV: float, v_j_mV: float) -> float:
        # positive = current that depolarises i toward j; returned in the sim's
        # "subtracted" convention so it is added as -I in dV.
        return -self.g_nS * (v_j_mV - v_i_mV)

    def coupling_coefficient(self, dv_i: float, dv_j: float) -> float:
        """Steady-state voltage transfer |ΔV_j / ΔV_i| for a step in i."""
        return abs(dv_j / dv_i) if dv_i else 0.0
