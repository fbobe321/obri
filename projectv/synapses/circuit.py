"""Small coupled-neuron integrator (Track S seed; two-neuron and up).

Steps a presynaptic spike train through a chemical synapse into a postsynaptic
compartment, integrating all state on a shared clock. Supports:

  * current-clamp post (passive RC or AdEx) — measure PSP amplitude/kinetics,
  * voltage-clamp post (hold V) — measure isolated synaptic current (e.g. NMDA
    voltage dependence),

so the same synapse can be probed the way experimentalists probe real synapses.

Units: nS, pF, mV, pA, ms. dV/dt[mV/ms] = current[pA]/C[pF].
"""

from __future__ import annotations

import numpy as np

from projectv.living.reconstruction import Passive


def _spike_step_mask(spike_times_s, n, dt_s):
    """Boolean per-step array: True on the step containing each spike time."""
    mask = np.zeros(n, dtype=bool)
    for t in spike_times_s:
        k = int(round(t / dt_s))
        if 0 <= k < n:
            mask[k] = True
    return mask


def simulate_pair(pre_spike_times_s, synapse, *, passive: Passive | None = None,
                  v_clamp_mV: float | None = None, vth_mV: float | None = None,
                  vreset_mV: float | None = None, dur_s: float = 1.0,
                  dt_ms: float = 0.05):
    """Drive `synapse` with a presynaptic spike train into a postsynaptic cell.

    Post modes:
      * v_clamp_mV set  -> voltage clamp; output is synaptic current (pA).
      * vth_mV set      -> LIF post (spikes + reset); counts post spikes.
      * otherwise       -> passive RC post; output is membrane voltage (mV).
    Returns a dict of time series + summary (incl. post_spikes).
    """
    dt_s = dt_ms / 1e3
    n = int(round(dur_s / dt_s))
    pre_mask = _spike_step_mask(pre_spike_times_s, n, dt_s)
    synapse.reset()

    t = np.arange(n) * dt_s
    i_syn = np.zeros(n)
    v = np.zeros(n)
    g = np.zeros(n)
    post_spikes = []

    if v_clamp_mV is not None:
        V = v_clamp_mV
        for k in range(n):
            i_syn[k] = synapse.step(dt_ms, bool(pre_mask[k]), V)
            g[k] = synapse.conductance_nS()
            v[k] = V
        out_key = "i_syn_pA"
    else:
        assert passive is not None, "current-clamp mode needs a Passive cell"
        gL, C, EL = passive.gL_nS, passive.C_pF, passive.vrest_mV
        vr = vreset_mV if vreset_mV is not None else EL
        V = EL
        for k in range(n):
            isyn = synapse.step(dt_ms, bool(pre_mask[k]), V)
            V += dt_ms * (-gL * (V - EL) - isyn) / C
            if vth_mV is not None and V >= vth_mV:
                post_spikes.append(k * dt_s)
                V = vr
            v[k] = V
            i_syn[k] = isyn
            g[k] = synapse.conductance_nS()
        out_key = "v_post_mV"

    # summary measurements
    if v_clamp_mV is not None:
        peak = i_syn[np.argmax(np.abs(i_syn))]
        summary = {"peak_i_syn_pA": float(peak), "peak_g_nS": float(np.max(g))}
    else:
        base = v[0]
        dev = v - base
        pk = dev[np.argmax(np.abs(dev))]
        summary = {"psp_amplitude_mV": float(pk), "baseline_mV": float(base),
                   "peak_g_nS": float(np.max(g))}
    summary["post_spikes"] = len(post_spikes)
    return {"t_s": t, "v_post_mV": v, "i_syn_pA": i_syn, "g_syn_nS": g,
            "pre_mask": pre_mask, "out": out_key,
            "post_spike_times_s": post_spikes, **summary}


def paired_pulse_ratio(pre_times_s, synapse, passive, interval_ms, dt_ms=0.05):
    """PSP2/PSP1 for two presynaptic pulses `interval_ms` apart (STP readout)."""
    res = simulate_pair([0.05, 0.05 + interval_ms / 1e3], synapse,
                        passive=passive, dur_s=0.05 + interval_ms / 1e3 + 0.3,
                        dt_ms=dt_ms)
    v = res["v_post_mV"]
    dt_s = dt_ms / 1e3
    k1 = int(0.05 / dt_s); k2 = int((0.05 + interval_ms / 1e3) / dt_s)
    base = v[0]
    # peak deflection after each pulse (within the inter-pulse / tail window)
    p1 = np.max(np.abs(v[k1:k2] - base)) if k2 > k1 else 0.0
    p2 = np.max(np.abs(v[k2:] - v[k2 - 1])) if k2 < len(v) else 0.0
    return float(p2 / p1) if p1 > 1e-9 else float("nan")
