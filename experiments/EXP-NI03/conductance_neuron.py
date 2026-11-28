"""Minimal conductance-based (Hodgkin-Huxley) point neuron with an explicit
SLOW sodium-inactivation gate `s` -- the biophysically explicit form of the
"voltage-block" accommodation mechanism (EXP-NI03; builds on EXP-NI01/NI02).

Why this module exists
----------------------
EXP-NI01/NI02 found two *phenomenological* accommodation mechanisms (AdEx +
spike-triggered adaptive threshold; AdEx + a subthreshold voltage-dependent
`av` inactivation, :func:`projectv.cellular.traces.simulate_adex_block_trace`)
that are observationally near-identical under ANY current-clamp protocol
(d' ~ 1-2). They differ only in the subthreshold-voltage regime *above the
block's activation voltage, held WITHOUT firing* -- which current clamp cannot
access. EXP-NI02 argued VOLTAGE CLAMP is the principled discriminator (hold V
above activation without firing -> a slow inactivation CURRENT relaxation the
spike-triggered threshold lacks) but could not QUANTIFY the current signature,
because the phenomenological models read out spike counts, not current. It
flagged a conductance-level model as the next step.

This module is that model. A minimal HH point neuron:

    leak + fast Na (m^3 h) + delayed-rectifier K (n^4)        -- classic HH
    + a slow Na availability gate `s` multiplying the Na current:
        I_Na = gNa * m^3 * h * s * (V - ENa)

`s` is voltage dependent (s_inf(V) = 1/(1+exp((V - v_half_s)/k_s)), falling
toward 0 at depolarised V) with slow kinetics tau_s ~ hundreds of ms. This makes
the "voltage-block" accommodation mechanism biophysically explicit: held
depolarisation slowly removes Na availability. The SAME model with `s` fixed = 1
is the "no-slow-inactivation" analog.

The VC current signature comes from the Na *window* current: at a depolarised
command the fast gates settle in a few ms to a standing current gNa*m^3*h*(V-ENa)
(m,h overlap -> non-zero window), which `s` then slowly inactivates over tau_s --
a slow current relaxation. Fast (tau_h ~ ms) and slow (tau_s ~ 100s of ms) time
scales are well separated, so the slow relaxation is cleanly measurable.

HONESTY / PROVENANCE
--------------------
This is a SIMULATION-level identifiability result: there is NO biological
voltage-clamp recording of this cell's slow inactivation. Every number here is
`reference_simulation` / `simulator_agreement` -- it quantifies what a VC
measurement WOULD distinguish IN A CONDUCTANCE MODEL; it does NOT establish the
real cell's mechanism. Kinetics are the classic (squid) HH formulation at 6.3 C;
human channel kinetics are inferred, not these. The slow gate (v_half_s, k_s,
tau_s) is a minimal biophysical caricature of Na slow inactivation, not a fit to
data.

Units: V mV, t ms, conductance nS, current pA, capacitance pF
(so dV/dt[mV/ms] = I[pA]/C[pF], and g[nS]*V[mV] = I[pA]).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


# -- parameters -------------------------------------------------------------
@dataclass
class HHParams:
    # passive / capacitance
    C_pF: float = 100.0
    gL_nS: float = 30.0
    EL_mV: float = -65.0
    # active maximal conductances (nS) and reversals (mV). gNa follows the
    # classic HH density (120 mS/cm^2) scaled to this cell's area (C=100 pF ->
    # 1e-4 cm^2): 120 mS/cm^2 * 1e-4 cm^2 = 12 uS = 12000 nS. gK is lowered from
    # the classic 36 mS/cm^2 to 18 so the cell is a robust regular-firing cell
    # (deep spike AHPs) rather than sitting on the HH class-2 bifurcation.
    gNa_nS: float = 12000.0
    gK_nS: float = 1800.0
    ENa_mV: float = 50.0
    EK_mV: float = -77.0
    # slow Na inactivation gate `s`: s_inf(V) = 1/(1+exp((V - v_half_s)/k_s))
    # falls toward 0 at depolarised V; slow kinetics tau_s (hundreds of ms).
    v_half_s_mV: float = -48.0
    k_s_mV: float = 5.0
    tau_s_ms: float = 400.0


# -- HH rate functions (classic squid formulation, per ms) ------------------
def _lin_over_expm1(c, num, k):
    """c*num / (1 - exp(-num/k)), with the removable singularity at num=0
    replaced by its limit c*k (standard for the HH alpha_m / alpha_n terms)."""
    num = np.asarray(num, dtype=float)
    small = np.abs(num) < 1e-6
    safe = np.where(small, 1.0, num)
    out = c * safe / (1.0 - np.exp(-safe / k))
    return np.where(small, c * k, out)


def alpha_m(V):
    # classic: 0.1*(V+40)/(1-exp(-(V+40)/10)), limit 1.0 at V=-40
    return _lin_over_expm1(0.1, V + 40.0, 10.0)


def beta_m(V):
    return 4.0 * np.exp(-(V + 65.0) / 18.0)


def alpha_h(V):
    return 0.07 * np.exp(-(V + 65.0) / 20.0)


def beta_h(V):
    return 1.0 / (1.0 + np.exp(-(V + 35.0) / 10.0))


def alpha_n(V):
    # classic: 0.01*(V+55)/(1-exp(-(V+55)/10)), limit 0.1 at V=-55
    return _lin_over_expm1(0.01, V + 55.0, 10.0)


def beta_n(V):
    return 0.125 * np.exp(-(V + 65.0) / 80.0)


def s_inf(V, p: HHParams):
    return 1.0 / (1.0 + np.exp(np.clip((V - p.v_half_s_mV) / p.k_s_mV, -50.0, 50.0)))


def gating_steadystate(V, p: HHParams):
    m = float(alpha_m(V) / (alpha_m(V) + beta_m(V)))
    h = float(alpha_h(V) / (alpha_h(V) + beta_h(V)))
    n = float(alpha_n(V) / (alpha_n(V) + beta_n(V)))
    s = float(s_inf(V, p))
    return m, h, n, s


def ionic_current_pA(V, m, h, n, s, p: HHParams):
    """Total ionic current I_Na + I_K + I_L (pA). Positive = outward.

    The slow gate ``s`` multiplies the (transient + window) Na current.
    """
    iNa = p.gNa_nS * (m ** 3) * h * s * (V - p.ENa_mV)
    iK = p.gK_nS * (n ** 4) * (V - p.EK_mV)
    iL = p.gL_nS * (V - p.EL_mV)
    return iNa + iK + iL, iNa, iK, iL


def resting_potential(p: HHParams) -> float:
    """V where total steady-state ionic current is zero (gates at steady state)."""
    from scipy.optimize import brentq
    f = lambda V: ionic_current_pA(V, *gating_steadystate(V, p), p)[0]
    return float(brentq(f, -85.0, -40.0))


# -- current clamp ----------------------------------------------------------
def simulate_current_clamp(i_pA: np.ndarray, dt_ms: float, p: HHParams,
                           slow: bool = True, v_init_mV: float | None = None):
    """Inject current waveform i_pA (pA); return (V_mV, spike_idx, s_trace).

    Gates integrated by exponential Euler (unconditionally stable); V by forward
    Euler (dt<=0.01 ms recommended). ``slow=False`` fixes s=1 (no-slow analog).
    """
    n = len(i_pA)
    V = np.empty(n)
    s_tr = np.empty(n)
    v = resting_potential(p) if v_init_mV is None else v_init_mV
    m, h, nK, s = gating_steadystate(v, p)
    if not slow:
        s = 1.0
    V[0] = v
    s_tr[0] = s
    spikes = []
    above = False
    for k in range(1, n):
        am, bm = alpha_m(v), beta_m(v)
        ah, bh = alpha_h(v), beta_h(v)
        an, bn = alpha_n(v), beta_n(v)
        minf, taum = am / (am + bm), 1.0 / (am + bm)
        hinf, tauh = ah / (ah + bh), 1.0 / (ah + bh)
        ninf, taun = an / (an + bn), 1.0 / (an + bn)
        m += (1.0 - np.exp(-dt_ms / taum)) * (minf - m)
        h += (1.0 - np.exp(-dt_ms / tauh)) * (hinf - h)
        nK += (1.0 - np.exp(-dt_ms / taun)) * (ninf - nK)
        if slow:
            sinf = float(s_inf(v, p))
            s += (1.0 - np.exp(-dt_ms / p.tau_s_ms)) * (sinf - s)
        else:
            s = 1.0
        i_ion, _, _, _ = ionic_current_pA(v, m, h, nK, s, p)
        v += dt_ms * (i_pA[k - 1] - i_ion) / p.C_pF
        if (not above) and v >= 0.0:        # upward crossing of 0 mV = spike
            spikes.append(k)
            above = True
        elif above and v < 0.0:
            above = False
        V[k] = v
        s_tr[k] = s
    return V, np.array(spikes, dtype=int), s_tr


# -- voltage clamp ----------------------------------------------------------
def simulate_voltage_clamp(command_mV: float, dur_ms: float, dt_ms: float,
                           p: HHParams, slow: bool = True,
                           v_hold_mV: float = -70.0):
    """Hold V at ``command_mV`` for ``dur_ms`` (after equilibrating all gates at
    ``v_hold_mV``); return (t_ms, I_ion_pA, components).

    In voltage clamp V is fixed, so only the gates evolve; the recorded clamp
    current equals the total ionic current I_ion(t) (what the amplifier must
    supply to hold V). ``slow=False`` fixes s=1.
    """
    m, h, nK, s = gating_steadystate(v_hold_mV, p)
    if not slow:
        s = 1.0
    V = command_mV
    n = int(round(dur_ms / dt_ms))
    t = np.arange(n) * dt_ms
    I = np.empty(n)
    iNa_tr = np.empty(n)
    s_tr = np.empty(n)
    # V is constant during the command -> gate kinetics are constant
    am, bm = float(alpha_m(V)), float(beta_m(V))
    ah, bh = float(alpha_h(V)), float(beta_h(V))
    an, bn = float(alpha_n(V)), float(beta_n(V))
    minf, taum = am / (am + bm), 1.0 / (am + bm)
    hinf, tauh = ah / (ah + bh), 1.0 / (ah + bh)
    ninf, taun = an / (an + bn), 1.0 / (an + bn)
    em = 1.0 - np.exp(-dt_ms / taum)
    eh = 1.0 - np.exp(-dt_ms / tauh)
    en = 1.0 - np.exp(-dt_ms / taun)
    sinf = float(s_inf(V, p))
    es = 1.0 - np.exp(-dt_ms / p.tau_s_ms)
    for k in range(n):
        i_ion, iNa, _, _ = ionic_current_pA(V, m, h, nK, s, p)
        I[k] = i_ion
        iNa_tr[k] = iNa
        s_tr[k] = s
        m += em * (minf - m)
        h += eh * (hinf - h)
        nK += en * (ninf - nK)
        if slow:
            s += es * (sinf - s)
    return t, I, {"iNa": iNa_tr, "s": s_tr}


# -- VC signature measurement ----------------------------------------------
def vc_slow_relaxation(command_mV: float, p: HHParams, dur_ms: float = 2500.0,
                       dt_ms: float = 0.02, fast_settle_ms: float = 50.0,
                       v_hold_mV: float = -70.0):
    """Measure the SLOW current relaxation at a VC command.

    Returns a dict with:
      amp_pA        -- slow relaxation amplitude = I(after fast settle) - I(end)
      tau_ms        -- single-exponential time constant fit to the slow phase
      I0_pA, Iinf_pA-- current just after fast-gate settling / at command end
      amp_noslow_pA -- same window for the s=1 analog (~0 by construction)
    """
    t, I, _ = simulate_voltage_clamp(command_mV, dur_ms, dt_ms, p, slow=True,
                                     v_hold_mV=v_hold_mV)
    _, Ins, _ = simulate_voltage_clamp(command_mV, dur_ms, dt_ms, p, slow=False,
                                       v_hold_mV=v_hold_mV)
    i0 = int(round(fast_settle_ms / dt_ms))
    I0, Iinf = I[i0], I[-1]
    amp = I0 - Iinf
    amp_ns = Ins[i0] - Ins[-1]
    tau = _fit_tau(t[i0:] - t[i0], I[i0:])
    return {"amp_pA": float(amp), "tau_ms": float(tau),
            "I0_pA": float(I0), "Iinf_pA": float(Iinf),
            "amp_noslow_pA": float(amp_ns),
            "t_ms": t, "I_pA": I, "I_noslow_pA": Ins}


def _fit_tau(t, y):
    """Single-exponential time constant of a relaxing trace I(t)=A*exp(-t/tau)+C,
    via scipy curve_fit (falls back to a log-linear estimate)."""
    try:
        from scipy.optimize import curve_fit
        A0 = y[0] - y[-1]
        if abs(A0) < 1e-9:
            return float("nan")
        p0 = [A0, 300.0, y[-1]]
        popt, _ = curve_fit(lambda tt, A, tau, C: A * np.exp(-tt / tau) + C,
                            t, y, p0=p0, maxfev=20000)
        return abs(float(popt[1]))
    except Exception:
        yinf = y[-1]
        dev = y - yinf
        a0 = dev[0]
        if abs(a0) < 1e-9:
            return float("nan")
        frac = dev / a0
        mask = frac > 0.02
        if mask.sum() < 10:
            return float("nan")
        sl = np.polyfit(t[mask], np.log(frac[mask]), 1)[0]
        return -1.0 / sl if sl < 0 else float("nan")
