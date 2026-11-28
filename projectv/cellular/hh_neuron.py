"""Hodgkin-Huxley single-compartment backend (NEURON) with current playback.

The conductance-based rung of the EXP-N02 complexity ladder. Shares the same
"inject the recorded current, read the voltage" protocol as the numpy models in
:mod:`projectv.cellular.traces`, but computes on the NEURON backend (PRD §4.1:
same biological protocol, different compute backend).

The soma geometry/leak are set from the cell's measured passive properties
(so input resistance and τ match); the active HH Na/K densities are the fit
parameters. HH kinetics are the classic (squid) formulation run at their native
6.3 °C (at 34 °C the q10-scaled kinetics have a very high rheobase for these
high-input-resistance cells and barely fire). Known limitation: human channel
kinetics are INFERRED, not these — the HH rung tests whether *conductance-based*
modelling helps, not that squid kinetics are correct. Noted in the report.
"""

from __future__ import annotations

import numpy as np

from projectv.living.reconstruction import Passive
from projectv.cellular.single_cell import fit_passive


def simulate_hh_trace(i_pA: np.ndarray, dt_s: float, passive: Passive,
                      gnabar: float = 0.12, gkbar: float = 0.036,
                      celsius: float = 6.3):
    """Inject current waveform i_pA (pA) and return (V_mV, spike_indices).

    gnabar/gkbar are HH maximal conductances (S/cm^2); passive leak + geometry
    come from ``passive`` via the single-compartment fit.
    """
    from neuron import h
    h.load_file("stdrun.hoc")
    h.celsius = celsius

    pf = fit_passive(passive.rin_Mohm, passive.tau_ms, passive.vrest_mV)
    soma = h.Section(name="soma_hh")
    soma.L = soma.diam = pf.diam_um
    soma.cm = pf.cm_uF_cm2
    soma.insert("pas")
    soma.g_pas = pf.g_pas_S_cm2
    soma.e_pas = pf.e_pas_mV
    soma.insert("hh")
    soma.gl_hh = 0.0                      # leak handled by pas
    soma.gnabar_hh = gnabar
    soma.gkbar_hh = gkbar

    dt_ms = dt_s * 1e3
    n = len(i_pA)
    t_vec = h.Vector(np.arange(n) * dt_ms)
    i_vec = h.Vector(np.asarray(i_pA, float) / 1e3)   # pA -> nA
    iclamp = h.IClamp(soma(0.5))
    iclamp.delay = 0.0
    iclamp.dur = 1e9
    i_vec.play(iclamp._ref_amp, t_vec, 1)             # continuous interpolation

    v_rec = h.Vector(); v_rec.record(soma(0.5)._ref_v)
    apc = h.APCount(soma(0.5)); apc.thresh = -10.0
    sp = h.Vector(); apc.record(sp)

    h.dt = dt_ms
    h.finitialize(pf.e_pas_mV)
    h.continuerun((n - 1) * dt_ms)

    V = np.asarray(v_rec.to_python())[:n]
    if len(V) < n:                                     # pad if recorder short
        V = np.concatenate([V, np.full(n - len(V), V[-1] if len(V) else pf.e_pas_mV)])
    spike_times = np.asarray(sp.to_python())
    spike_idx = (spike_times / dt_ms).astype(int)
    return V, spike_idx
