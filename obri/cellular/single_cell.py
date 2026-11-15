"""Reduced single-compartment neuron model + feature extraction (G-N1.0 / L2).

A deliberately simple, inspectable baseline: one compartment whose passive
properties are fit *analytically* to a target cell's input resistance, membrane
time constant, and resting potential, with Hodgkin-Huxley active currents for
spiking. It uses only NEURON built-ins (``pas`` + ``hh``) so it runs with no
compiled ``.mod`` mechanisms.

This is explicitly a BASELINE on the mechanism complexity ladder (GN1_SPEC):
HH kinetics are squid, not human, and there is no M-type / Ca-dependent
adaptation current — so spike-shape and adaptation predictions are expected to
be poor. That gap is the scientific point of G-N1.0: it shows, as measured
data rather than assertion, which mechanisms the next sub-gate (G-N1.2) must
add (human channel kinetics; I_M / SK for adaptation).

Units follow NEURON: diam/L in µm, cm in µF/cm², g in S/cm², current in nA.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass
class PassiveFit:
    diam_um: float
    g_pas_S_cm2: float
    e_pas_mV: float
    cm_uF_cm2: float
    area_cm2: float


def fit_passive(rin_Mohm: float, tau_ms: float, vrest_mV: float,
                cm_uF_cm2: float = 1.0) -> PassiveFit:
    """Analytic single-compartment passive fit.

    τ = cm/g_pas  ⇒  g_pas = cm·1e-3 / τ_ms  (cm in µF/cm², τ in ms)
    Rin = 1/(g_pas·area)  ⇒  area = 1/(g_pas · Rin_Ω)
    equivalent sphere/cylinder with L = diam.
    """
    g_pas = cm_uF_cm2 * 1e-3 / tau_ms                 # S/cm²
    area_cm2 = 1.0 / (g_pas * rin_Mohm * 1e6)         # cm²
    # area = π·diam·L with L = diam (µm), 1 µm² = 1e-8 cm²
    diam_um = math.sqrt(area_cm2 / (math.pi * 1e-8))
    return PassiveFit(diam_um=diam_um, g_pas_S_cm2=g_pas, e_pas_mV=vrest_mV,
                      cm_uF_cm2=cm_uF_cm2, area_cm2=area_cm2)


class SomaModel:
    """One HH soma with analytically fit passive properties."""

    def __init__(self, fit: PassiveFit, gnabar: float = 0.12, gkbar: float = 0.036):
        from neuron import h
        h.load_file("stdrun.hoc")
        self.h = h
        self.fit = fit
        self.soma = h.Section(name="soma")
        self.soma.L = self.soma.diam = fit.diam_um
        self.soma.cm = fit.cm_uF_cm2
        self.soma.insert("pas")
        self.soma.g_pas = fit.g_pas_S_cm2
        self.soma.e_pas = fit.e_pas_mV
        self.soma.insert("hh")
        self.soma.gl_hh = 0.0            # leak handled by pas
        self.soma.gnabar_hh = gnabar
        self.soma.gkbar_hh = gkbar

    # -- protocols ---------------------------------------------------------
    def resting_potential(self, settle_ms: float = 500.0) -> float:
        h = self.h
        h.finitialize(self.fit.e_pas_mV)
        h.continuerun(settle_ms)
        return float(self.soma(0.5).v)

    def input_resistance(self, i_nA: float = -0.01, dur_ms: float = 400.0) -> float:
        """Rin from a small hyperpolarizing step: ΔV/ΔI (MΩ)."""
        h = self.h
        v0 = self.resting_potential()
        clamp = h.IClamp(self.soma(0.5))
        clamp.delay, clamp.dur, clamp.amp = 10.0, dur_ms, i_nA
        h.finitialize(self.fit.e_pas_mV)
        h.continuerun(dur_ms)
        v1 = float(self.soma(0.5).v)
        return abs((v1 - v0) / i_nA)     # mV/nA = MΩ

    def spike_times(self, i_nA: float, delay_ms: float = 100.0,
                    dur_ms: float = 1000.0, pad_ms: float = 100.0) -> np.ndarray:
        h = self.h
        clamp = h.IClamp(self.soma(0.5))
        clamp.delay, clamp.dur, clamp.amp = delay_ms, dur_ms, i_nA
        apc = h.APCount(self.soma(0.5)); apc.thresh = -10.0
        vec = h.Vector(); apc.record(vec)
        h.finitialize(self.fit.e_pas_mV)
        h.continuerun(delay_ms + dur_ms + pad_ms)
        return np.array(vec.to_python())


# -- feature extraction (match the Allen summary features we validate against) --
def adaptation_index(spike_times: np.ndarray) -> float | None:
    """Mean normalized ISI change: <(ISI_{i+1}-ISI_i)/(ISI_{i+1}+ISI_i)>.

    Positive => slowing (adaptation). Needs ≥3 spikes (≥2 ISIs).
    """
    if len(spike_times) < 3:
        return None
    isi = np.diff(spike_times)
    num = isi[1:] - isi[:-1]
    den = isi[1:] + isi[:-1]
    return float(np.mean(num / den))


def f_i_curve(model: SomaModel, amps_pA, dur_ms: float = 1000.0) -> dict:
    """Run a long-square f-I protocol; return rheobase, slope, adaptation."""
    rows = []
    for pa in amps_pA:
        st = model.spike_times(pa / 1000.0, dur_ms=dur_ms)  # pA -> nA
        rate = len(st) / (dur_ms / 1000.0)                  # Hz
        rows.append({"amp_pA": float(pa), "n_spikes": int(len(st)),
                     "rate_Hz": rate,
                     "adaptation": adaptation_index(st)})
    spiking = [r for r in rows if r["n_spikes"] > 0]
    rheobase = min((r["amp_pA"] for r in spiking), default=None)
    # f-I slope: linear fit of rate vs amp for suprathreshold sweeps
    slope = None
    if len(spiking) >= 2:
        a = np.array([r["amp_pA"] for r in spiking])
        f = np.array([r["rate_Hz"] for r in spiking])
        slope = float(np.polyfit(a, f, 1)[0])            # Hz/pA
    # adaptation at the strongest sweep that has enough spikes
    adapt = next((r["adaptation"] for r in reversed(rows)
                  if r["adaptation"] is not None), None)
    return {"rows": rows, "rheobase_pA": rheobase,
            "f_i_slope_Hz_per_pA": slope, "adaptation_index": adapt}
