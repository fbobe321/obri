"""EXP-NI04 -- minimal INTRACELLULAR CALCIUM state + SK/AHP current on top of the
EXP-NI03 conductance neuron.

Why this module exists
----------------------
The EXP-NI series asks WHICH MEASUREMENTS are required to identify a faithful
model -- not which model fits. EXP-NI01/NI02 showed two accommodation mechanisms
are indistinguishable under current clamp; EXP-NI03 built a conductance HH model
with a slow Na-inactivation gate ``s`` and showed voltage clamp resolves what
current clamp cannot (VC d' ~ 199 vs CC d' ~ 2.9).

This module extends the program to a *persistent INTRACELLULAR hidden state*
(PRD v1.6 Sec 8.2: which intracellular mechanisms meaningfully affect long-term
functional behaviour; do not simulate molecular detail without justification). We
add the minimal such state: a single calcium variable ``Ca`` that

  (i)  jumps by a fixed increment ``delta_Ca`` on every spike and decays with a
       time constant ``tau_Ca`` (hundreds of ms to seconds), and
  (ii) drives a calcium-activated potassium current (the SK / medium-AHP current)

       I_SK = g_SK * (Ca / (Ca + K_d)) * (V - EK)

the textbook mechanism of spike-frequency ADAPTATION and a canonical persistent
intracellular state. The model is built DIRECTLY on EXP-NI03 (we reuse its rate
functions, gating, resting potential and integrator structure). The "no-Ca"
analog is simply ``g_SK = 0``; with ``g_SK = 0`` the current-clamp integrator is
bit-for-bit the EXP-NI03 model (the Ca variable is inert because it does not
feed back into V).

HONESTY / PROVENANCE
--------------------
This is a conductance-MODEL identifiability result: evidence level
``simulator_agreement`` (``reference_simulation``), NOT ``measured_biological``.
There is no biological recording of this specific cell's Ca dynamics. Every
number quantifies what a measurement WOULD distinguish in a conductance model.
Adaptation is a short-lived dynamical state (a leaky integrator of recent
spikes); it is NOT memory and we do not claim otherwise.

Units: V mV, t ms, conductance nS, current pA, capacitance pF, Ca in uM (arbitrary
concentration units -- only the ratio Ca/K_d matters for SK activation).
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import numpy as np

# reuse the EXP-NI03 conductance model (rate functions, gating, integrator form)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "EXP-NI03"))
import conductance_neuron as cn  # noqa: E402


@dataclass
class CaSKParams(cn.HHParams):
    """EXP-NI03 HHParams + a minimal Ca state and the SK/AHP current.

    g_SK_nS = 0 is the "no-Ca" analog (reduces EXACTLY to EXP-NI03).
    """
    g_SK_nS: float = 0.0        # SK maximal conductance (0 => no-Ca analog)
    K_d_uM: float = 0.5         # Ca half-activation of SK
    delta_Ca_uM: float = 0.2    # per-spike Ca increment
    tau_Ca_ms: float = 500.0    # Ca decay time constant (the hidden-state tau)
    Ca0_uM: float = 0.0         # resting Ca


def sk_activation(Ca, p: CaSKParams):
    """SK open fraction Ca/(Ca+K_d) in [0,1)."""
    return Ca / (Ca + p.K_d_uM)


def i_sk_pA(V, Ca, p: CaSKParams):
    """Calcium-activated K+ (SK/AHP) current, pA. Outward (positive) for V>EK."""
    return p.g_SK_nS * sk_activation(Ca, p) * (V - p.EK_mV)


# -- current clamp with Ca + SK --------------------------------------------
def simulate_current_clamp_ca(i_pA: np.ndarray, dt_ms: float, p: CaSKParams,
                              slow: bool = False, v_init_mV: float | None = None):
    """Inject i_pA (pA); return (V, spike_idx, Ca_trace, s_trace, iSK_trace).

    Identical to :func:`conductance_neuron.simulate_current_clamp` except for the
    added Ca state and SK current. ``slow`` toggles the EXP-NI03 slow Na gate
    ``s`` (default OFF here so SK is the only adaptation source, cleanly isolating
    the Ca mechanism). With ``p.g_SK_nS == 0`` AND ``slow`` matching, the V/spike
    output is bit-for-bit EXP-NI03.
    """
    n = len(i_pA)
    V = np.empty(n)
    Ca_tr = np.empty(n)
    s_tr = np.empty(n)
    iSK_tr = np.empty(n)
    v = cn.resting_potential(p) if v_init_mV is None else v_init_mV
    m, h, nK, s = cn.gating_steadystate(v, p)
    if not slow:
        s = 1.0
    Ca = p.Ca0_uM
    eCa = 1.0 - np.exp(-dt_ms / p.tau_Ca_ms)
    V[0] = v
    Ca_tr[0] = Ca
    s_tr[0] = s
    iSK_tr[0] = i_sk_pA(v, Ca, p)
    spikes = []
    above = False
    for k in range(1, n):
        am, bm = cn.alpha_m(v), cn.beta_m(v)
        ah, bh = cn.alpha_h(v), cn.beta_h(v)
        an, bn = cn.alpha_n(v), cn.beta_n(v)
        minf, taum = am / (am + bm), 1.0 / (am + bm)
        hinf, tauh = ah / (ah + bh), 1.0 / (ah + bh)
        ninf, taun = an / (an + bn), 1.0 / (an + bn)
        m += (1.0 - np.exp(-dt_ms / taum)) * (minf - m)
        h += (1.0 - np.exp(-dt_ms / tauh)) * (hinf - h)
        nK += (1.0 - np.exp(-dt_ms / taun)) * (ninf - nK)
        if slow:
            sinf = float(cn.s_inf(v, p))
            s += (1.0 - np.exp(-dt_ms / p.tau_s_ms)) * (sinf - s)
        else:
            s = 1.0
        i_ion, _, _, _ = cn.ionic_current_pA(v, m, h, nK, s, p)
        i_sk = i_sk_pA(v, Ca, p)                     # 0 when g_SK=0 -> EXP-NI03
        v += dt_ms * (i_pA[k - 1] - i_ion - i_sk) / p.C_pF
        # Ca decays each step; a spike adds a fixed increment
        Ca += eCa * (p.Ca0_uM - Ca)
        if (not above) and v >= 0.0:                 # upward 0 mV crossing = spike
            spikes.append(k)
            above = True
            Ca += p.delta_Ca_uM
        elif above and v < 0.0:
            above = False
        V[k] = v
        Ca_tr[k] = Ca
        s_tr[k] = s
        iSK_tr[k] = i_sk
    return V, np.array(spikes, dtype=int), Ca_tr, s_tr, iSK_tr


# -- observables ------------------------------------------------------------
def isis_ms(spike_idx: np.ndarray, dt_ms: float) -> np.ndarray:
    """Inter-spike intervals (ms) from spike sample indices."""
    if len(spike_idx) < 2:
        return np.array([])
    return np.diff(spike_idx.astype(float)) * dt_ms


def adaptation_index(spike_idx: np.ndarray, dt_ms: float) -> float:
    """SFA index (ISI_last - ISI_first)/(ISI_last + ISI_first) in [-1,1].

    >0 adapting (ISIs lengthen), ~0 non-adapting, <0 facilitating. NaN if <3
    spikes (need >=2 ISIs).
    """
    isi = isis_ms(spike_idx, dt_ms)
    if len(isi) < 2:
        return float("nan")
    first, last = isi[0], isi[-1]
    denom = first + last
    return float((last - first) / denom) if denom > 0 else float("nan")


# -- AHP voltage-clamp tail (the identifying measurement) -------------------
def ahp_vc_tail(p: CaSKParams, cond_i_pA: float = 600.0, cond_ms: float = 500.0,
                hold_ms: float = 2500.0, v_hold_mV: float = -60.0,
                dt_ms: float = 0.01):
    """AHP voltage-clamp protocol: drive a conditioning spike train in CC to load
    Ca, then CLAMP V at ``v_hold_mV`` and record the slow SK tail current as Ca
    decays. Returns the tail amplitude, the exponential tau fitted to it, and the
    ground-truth tau_Ca.

    The SK tail current under clamp is
        I_SK(t) = g_SK * (Ca(t)/(Ca(t)+K_d)) * (v_hold - EK),  Ca(t) = Ca_peak*exp(-t/tau_Ca)
    whose relaxation time constant reports the hidden intracellular tau_Ca (equal
    to it in the Ca<<K_d linear regime, slightly faster when Ca>K_d saturates SK).
    """
    vr = cn.resting_potential(p)
    i = np.zeros(int(cond_ms / dt_ms))
    i[:] = cond_i_pA
    _, _, Ca_tr, _, _ = simulate_current_clamp_ca(i, dt_ms, p, slow=False, v_init_mV=vr)
    Ca_peak = float(Ca_tr[-1])
    # clamp: V fixed -> Ca just decays; SK tail follows
    n = int(hold_ms / dt_ms)
    t = np.arange(n) * dt_ms
    Ca = Ca_peak * np.exp(-t / p.tau_Ca_ms)
    iSK = p.g_SK_nS * (Ca / (Ca + p.K_d_uM)) * (v_hold_mV - p.EK_mV)
    amp = float(iSK[0] - iSK[-1])
    tau = cn._fit_tau(t, iSK)
    return {"amp_pA": amp, "tau_fit_ms": float(tau), "tau_Ca_true_ms": p.tau_Ca_ms,
            "Ca_peak_uM": Ca_peak, "t_ms": t, "iSK_pA": iSK}
