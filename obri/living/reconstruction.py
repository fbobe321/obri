"""Functional neuron models for EXP-D05 (FR-D05).

Baseline electrical models fit to a subset of a human neuron's current-clamp
sweeps and evaluated on held-out sweeps:

  * **LIF** — leaky integrate-and-fire (no adaptation).
  * **AdEx** — adaptive exponential integrate-and-fire (spike-triggered +
    subthreshold adaptation), the "adaptive integrate-and-fire" model.
  * **linear f-I** — the simplest baseline (rate ∝ current above rheobase).

Passive parameters (gL, C, EL) are measured from the cell's subthreshold
sweeps; only spiking parameters are fit to the f-I curve. Units: pF, nS, mV,
pA, ms (so dV/dt[mV/ms] = current[pA]/C[pF], and C/gL = τ_m[ms]).

Everything is validated against biological recordings; a model matching a cell
is functional prediction, not recovery of the cell's channels or chemistry.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


# -- passive measurement ----------------------------------------------------
@dataclass
class Passive:
    rin_Mohm: float
    tau_ms: float
    vrest_mV: float

    @property
    def gL_nS(self) -> float:
        return 1e3 / self.rin_Mohm       # 1/MΩ = µS = 1e3 nS... (MΩ→nS: 1/MΩ=µS=1000nS)

    @property
    def C_pF(self) -> float:
        return self.tau_ms * self.gL_nS  # C = τ·gL (pF = ms·nS)


def measure_passive(cell) -> Passive:
    """Rin from subthreshold ΔV/ΔI; τ from an exponential fit of a hyperpol step."""
    subs = [s for s in cell.long_square_sweeps() if s.features()["n_spikes"] == 0
            and s.amp_pA < 0]
    feats = [s.features() for s in subs]
    if len(feats) >= 2:
        I = np.array([f["amp_pA"] for f in feats])              # pA
        dV = np.array([f["v_steadystate_mV"] - f["vrest_mV"] for f in feats])
        slope = float(np.polyfit(I, dV, 1)[0])                  # mV/pA
        rin = abs(slope) * 1e3                                  # mV/pA -> MΩ
    else:
        rin = 100.0
    vrest = float(np.median([f["vrest_mV"] for f in cell.f_i_table()]))
    # τ from the largest hyperpolarizing step: robust 63%-rise estimate, then
    # refine with a log-linear fit of the charging curve. Fall back to 15 ms
    # only if no usable subthreshold deflection exists.
    tau = 15.0
    if subs:
        s = min(subs, key=lambda x: x.amp_pA)
        rate = s.rate_hz
        on = int(s.onset_s * rate)
        pre = s.v_mV[max(0, on - int(0.005 * rate)):on]          # 5 ms pre-step
        v0 = float(np.median(pre)) if len(pre) else float(s.v_mV[on])
        win = s.v_mV[on:on + int(0.3 * rate)]                    # 300 ms window
        if len(win) > 50:
            vss = float(np.median(win[-len(win) // 5:]))
            amp = vss - v0
            if abs(amp) > 0.5:
                t_ms = np.arange(len(win)) / rate * 1e3
                # 63% time constant (robust, standard for membrane τ)
                target = v0 + 0.632 * amp
                idx = np.argmax((win <= target) if amp < 0 else (win >= target))
                tau63 = t_ms[idx] if idx > 0 else 15.0
                # refine: log-linear fit of remaining-fraction toward steady state
                frac = np.clip((vss - win) / (vss - v0), 1e-3, 1.0)
                m = frac > 0.1
                if m.sum() > 20:
                    sl = np.polyfit(t_ms[m], np.log(frac[m]), 1)[0]
                    taufit = -1.0 / sl if sl < 0 else tau63
                    tau = float(np.clip(taufit, 3.0, 150.0))
                else:
                    tau = float(np.clip(tau63, 3.0, 150.0))
    return Passive(rin_Mohm=rin, tau_ms=tau, vrest_mV=vrest)


# -- simulators -------------------------------------------------------------
def simulate_lif(I_pA: float, p: Passive, vth_mV: float, vreset_mV: float,
                 tref_ms: float, dur_s: float = 1.0, dt_ms: float = 0.05) -> np.ndarray:
    n = int(dur_s * 1e3 / dt_ms)
    V = p.vrest_mV
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    spikes, ref = [], 0.0
    for k in range(n):
        if ref > 0:
            ref -= dt_ms
        else:
            V += dt_ms * (-gL * (V - EL) + I_pA) / C
            if V >= vth_mV:
                spikes.append(k * dt_ms / 1e3)
                V = vreset_mV
                ref = tref_ms
    return np.array(spikes)


def simulate_adex(I_pA: float, p: Passive, vth_mV: float, vreset_mV: float,
                  DeltaT_mV: float, a_nS: float, b_pA: float, tauw_ms: float,
                  vpeak_mV: float = 0.0, dur_s: float = 1.0,
                  dt_ms: float = 0.05) -> np.ndarray:
    n = int(dur_s * 1e3 / dt_ms)
    V, w = p.vrest_mV, 0.0
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    spikes = []
    for k in range(n):
        exp_arg = np.clip((V - vth_mV) / DeltaT_mV, -50.0, 20.0)  # avoid overflow
        dV = (-gL * (V - EL) + gL * DeltaT_mV * np.exp(exp_arg)
              - w + I_pA) / C
        dw = (a_nS * (V - EL) - w) / tauw_ms
        V += dt_ms * dV
        w += dt_ms * dw
        if V >= vpeak_mV:
            spikes.append(k * dt_ms / 1e3)
            V = vreset_mV
            w += b_pA
    return np.array(spikes)


def rate_hz(spike_times: np.ndarray, dur_s: float = 1.0) -> float:
    return len(spike_times) / dur_s


# -- fitting ----------------------------------------------------------------
def _vth_seed(passive: Passive, rheobase_pA: float | None) -> float:
    """Seed threshold from the data rheobase: gL·(vth-EL) = I_rh (engages the fit)."""
    if rheobase_pA is None:
        return passive.vrest_mV + 20
    return passive.vrest_mV + rheobase_pA / passive.gL_nS


def fit_lif(passive: Passive, amps_pA, rates_hz, dur_s: float = 1.0,
            rheobase_pA: float | None = None):
    """Fit LIF spiking params (vth, vreset, tref) to f-I rates."""
    from scipy.optimize import least_squares
    amps = np.asarray(amps_pA, float)
    target = np.asarray(rates_hz, float)

    def resid(x):
        vth, vreset, tref = x
        pred = [rate_hz(simulate_lif(a, passive, vth, vreset, tref, dur_s), dur_s)
                for a in amps]
        return np.array(pred) - target

    vth0 = float(np.clip(_vth_seed(passive, rheobase_pA),
                         passive.vrest_mV + 2, passive.vrest_mV + 44))
    x0 = [vth0, passive.vrest_mV, 3.0]
    lb = [passive.vrest_mV + 2, passive.vrest_mV - 10, 0.5]
    ub = [passive.vrest_mV + 45, passive.vrest_mV + 5, 20.0]
    res = least_squares(resid, x0, bounds=(lb, ub), max_nfev=200)
    return {"vth_mV": res.x[0], "vreset_mV": res.x[1], "tref_ms": res.x[2]}


def fit_adex(passive: Passive, amps_pA, rates_hz, dur_s: float = 1.0,
             rheobase_pA: float | None = None):
    """Fit AdEx spiking + adaptation params to f-I rates."""
    from scipy.optimize import least_squares
    amps = np.asarray(amps_pA, float)
    target = np.asarray(rates_hz, float)

    def resid(x):
        vth, vreset, DeltaT, a, b, tauw = x
        pred = [rate_hz(simulate_adex(amp, passive, vth, vreset, DeltaT, a, b, tauw,
                                      dur_s=dur_s), dur_s) for amp in amps]
        return np.array(pred) - target

    vth0 = float(np.clip(_vth_seed(passive, rheobase_pA),
                         passive.vrest_mV + 2, passive.vrest_mV + 44))
    x0 = [vth0, passive.vrest_mV, 2.0, 1.0, 20.0, 100.0]
    lb = [passive.vrest_mV + 2, passive.vrest_mV - 10, 0.5, 0.0, 0.0, 10.0]
    ub = [passive.vrest_mV + 45, passive.vrest_mV + 5, 8.0, 10.0, 400.0, 600.0]
    res = least_squares(resid, x0, bounds=(lb, ub), max_nfev=300)
    k = ["vth_mV", "vreset_mV", "DeltaT_mV", "a_nS", "b_pA", "tauw_ms"]
    return dict(zip(k, res.x))


def adaptation_index(spike_times: np.ndarray) -> float | None:
    """Mean normalized ISI change <(ISI_{i+1}-ISI_i)/(ISI_{i+1}+ISI_i)>; needs >=3 spikes."""
    if len(spike_times) < 3:
        return None
    isi = np.diff(spike_times)
    return float(np.mean((isi[1:] - isi[:-1]) / (isi[1:] + isi[:-1])))


def fit_adex_multiobj(passive: Passive, amps_pA, rates_hz, adapt_amps_pA,
                      adapt_targets, dur_s: float = 1.0,
                      rheobase_pA: float | None = None, w_adapt: float = 10.0,
                      dt_ms: float = 0.1, max_nfev: int = 150):
    """Fit AdEx to BOTH f-I rates and within-sweep adaptation indices.

    Rate residuals are in Hz; adaptation residuals (dimensionless, ~[-1,1]) are
    up-weighted by ``w_adapt`` so the optimizer actually engages adaptation
    (otherwise rate error dominates and b/tau_w stay at their seed, the failure
    seen in the rate-only EXP-D05 fit).
    """
    from scipy.optimize import least_squares
    amps = np.asarray(amps_pA, float)
    target = np.asarray(rates_hz, float)
    aamps = np.asarray(adapt_amps_pA, float)
    atar = np.asarray(adapt_targets, float)

    def sim(amp, x):
        vth, vreset, DeltaT, a, b, tauw = x
        return simulate_adex(amp, passive, vth, vreset, DeltaT, a, b, tauw,
                             dur_s=dur_s, dt_ms=dt_ms)

    def resid(x):
        rate_res = np.array([rate_hz(sim(a, x), dur_s) for a in amps]) - target
        ad_res = []
        for amp, tgt in zip(aamps, atar):
            ai = adaptation_index(sim(amp, x))
            ad_res.append(0.0 if ai is None else (ai - tgt) * w_adapt)
        return np.concatenate([rate_res, np.array(ad_res)]) if len(ad_res) \
            else rate_res

    vth0 = float(np.clip(_vth_seed(passive, rheobase_pA),
                         passive.vrest_mV + 2, passive.vrest_mV + 44))
    x0 = [vth0, passive.vrest_mV, 2.0, 1.0, 40.0, 100.0]
    lb = [passive.vrest_mV + 2, passive.vrest_mV - 10, 0.5, 0.0, 0.0, 10.0]
    ub = [passive.vrest_mV + 45, passive.vrest_mV + 5, 8.0, 10.0, 400.0, 600.0]
    res = least_squares(resid, x0, bounds=(lb, ub), max_nfev=max_nfev)
    k = ["vth_mV", "vreset_mV", "DeltaT_mV", "a_nS", "b_pA", "tauw_ms"]
    return dict(zip(k, res.x))


def fit_linear(amps_pA, rates_hz):
    """Simplest baseline: rate = max(0, slope*(I - rheobase))."""
    amps = np.asarray(amps_pA, float)
    rates = np.asarray(rates_hz, float)
    pos = rates > 0
    if pos.sum() < 2:
        return {"slope": 0.0, "rheobase_pA": float(amps.min())}
    slope, intercept = np.polyfit(amps[pos], rates[pos], 1)
    rheobase = -intercept / slope if slope else float(amps.min())
    return {"slope": float(slope), "rheobase_pA": float(rheobase)}


def predict_linear(params, amp_pA):
    return max(0.0, params["slope"] * (amp_pA - params["rheobase_pA"]))
