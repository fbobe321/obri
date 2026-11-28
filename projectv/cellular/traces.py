"""Trace-level neuron simulation: inject a recorded current, get the voltage.

PRD v1.2 EXP-N01/N02 require reproducing a cell's *voltage trace* under its
*actual recorded stimulus current*, not just summary f-I rates. These numpy
reference simulators take the injected-current waveform I(t) (the recorded
stimulus) and return the membrane-voltage trace V(t) plus spike indices.

Models (shared passive core, increasing mechanism):
  * passive   — RC membrane only (subthreshold).
  * LIF       — passive + hard threshold/reset.
  * AdEx      — passive + exponential spike + adaptation current.
HH lives in :mod:`projectv.cellular.hh_neuron` (NEURON backend) so the same
protocol can run on a different compute backend (PRD §4.1 biology/compute split).

Units: gL nS, C pF, V mV, I pA, t ms (dV/dt[mV/ms] = I[pA]/C[pF]).
"""

from __future__ import annotations

import numpy as np

from projectv.living.reconstruction import Passive

SPIKE_PEAK_mV = 20.0


def simulate_passive_trace(i_pA: np.ndarray, dt_s: float, p: Passive) -> np.ndarray:
    dt = dt_s * 1e3
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    V = np.empty(len(i_pA)); V[0] = EL
    v = EL
    for k in range(1, len(i_pA)):
        v += dt * (-gL * (v - EL) + i_pA[k - 1]) / C
        V[k] = v
    return V


def simulate_passive_rectifier_trace(i_pA: np.ndarray, dt_s: float, p: Passive,
                                     g_rect_nS: float) -> np.ndarray:
    """Passive membrane + a depolarisation-activated OUTWARD rectifier (V-044).

    Adds an outward current g_rect * relu(V - EL): a minimal voltage-dependent
    conductance that activates with depolarisation (K-like). Motivated by the
    EXP-NF01 subthreshold residual, which correlates with voltage (corr 0.95),
    not dV/dt — i.e. the cell is pulled back from depolarisation more than a
    passive RC predicts. Reduces to passive when g_rect = 0 (+1 parameter).
    """
    dt = dt_s * 1e3
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    V = np.empty(len(i_pA)); V[0] = EL
    v = EL
    for k in range(1, len(i_pA)):
        i_rect = g_rect_nS * max(0.0, v - EL)
        v += dt * (-gL * (v - EL) - i_rect + i_pA[k - 1]) / C
        V[k] = v
    return V


def simulate_lif_trace(i_pA: np.ndarray, dt_s: float, p: Passive,
                       vth_mV: float, vreset_mV: float, tref_ms: float):
    dt = dt_s * 1e3
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    V = np.empty(len(i_pA)); V[0] = EL
    v, ref = EL, 0.0
    spikes = []
    for k in range(1, len(i_pA)):
        if ref > 0:
            ref -= dt
            v = vreset_mV
        else:
            v += dt * (-gL * (v - EL) + i_pA[k - 1]) / C
            if v >= vth_mV:
                spikes.append(k)
                V[k - 1] = SPIKE_PEAK_mV      # mark the spike for trace display
                v = vreset_mV
                ref = tref_ms
        V[k] = v
    return V, np.array(spikes)


def simulate_adex_trace(i_pA: np.ndarray, dt_s: float, p: Passive,
                        vth_mV: float, vreset_mV: float, DeltaT_mV: float,
                        a_nS: float, b_pA: float, tauw_ms: float,
                        vpeak_mV: float = 0.0):
    dt = dt_s * 1e3
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    V = np.empty(len(i_pA)); V[0] = EL
    v, w = EL, 0.0
    spikes = []
    for k in range(1, len(i_pA)):
        exp_arg = np.clip((v - vth_mV) / DeltaT_mV, -50.0, 20.0)
        dv = (-gL * (v - EL) + gL * DeltaT_mV * np.exp(exp_arg) - w + i_pA[k - 1]) / C
        dw = (a_nS * (v - EL) - w) / tauw_ms
        v += dt * dv
        w += dt * dw
        if v >= vpeak_mV:
            spikes.append(k)
            V[k - 1] = SPIKE_PEAK_mV
            v = vreset_mV
            w += b_pA
        V[k] = v
    return V, np.array(spikes)


def simulate_adex_at_trace(i_pA: np.ndarray, dt_s: float, p: Passive,
                           vth0_mV: float, vreset_mV: float, DeltaT_mV: float,
                           a_nS: float, b_pA: float, tauw_ms: float,
                           vt_jump_mV: float, tau_vt_ms: float,
                           vpeak_mV: float = 0.0):
    """AdEx with an ADAPTIVE SPIKE THRESHOLD (V-043).

    The soft threshold V_T relaxes toward its baseline ``vth0`` with time
    constant ``tau_vt`` and jumps up by ``vt_jump`` after each spike. This is a
    standard reduced model of Na-channel slow inactivation (Platkiewicz & Brette):
    repeated spikes accumulate V_T, raising the effective firing threshold, which
    produces stronger spike-frequency adaptation and — during a slow strong ramp —
    firing accommodation/suppression once V_T outpaces V. Nested in AdEx:
    ``vt_jump = 0`` reproduces :func:`simulate_adex_trace` exactly (+2 parameters).

    NOTE: this is one biologically justified candidate for the EXP-NF01 ramp /
    adaptation gaps — an accommodation mechanism, NOT an assertion of
    depolarisation block specifically.
    """
    dt = dt_s * 1e3
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    V = np.empty(len(i_pA)); V[0] = EL
    v, w, vt = EL, 0.0, vth0_mV
    spikes = []
    for k in range(1, len(i_pA)):
        vt += dt * (-(vt - vth0_mV) / tau_vt_ms)          # relax toward baseline
        exp_arg = np.clip((v - vt) / DeltaT_mV, -50.0, 20.0)
        dv = (-gL * (v - EL) + gL * DeltaT_mV * np.exp(exp_arg) - w + i_pA[k - 1]) / C
        dw = (a_nS * (v - EL) - w) / tauw_ms
        v += dt * dv
        w += dt * dw
        if v >= vpeak_mV:
            spikes.append(k)
            V[k - 1] = SPIKE_PEAK_mV
            v = vreset_mV
            w += b_pA
            vt += vt_jump_mV                               # threshold accommodation
        V[k] = v
    return V, np.array(spikes)


def simulate_adex_block_trace(i_pA: np.ndarray, dt_s: float, p: Passive,
                              vth_mV: float, vreset_mV: float, DeltaT_mV: float,
                              a_nS: float, b_pA: float, tauw_ms: float,
                              v_half_mV: float, k_block_mV: float, tau_block_ms: float,
                              vpeak_mV: float = 0.0, av0: float = 1.0):
    """AdEx + slow VOLTAGE-DEPENDENT inactivation of spike generation (V-047).

    An availability variable ``av`` in [0,1] scales the regenerative spike current.
    Its steady state a_inf(V) = 1/(1+exp((V - v_half)/k_block)) falls toward 0 at
    depolarised V, with slow kinetics ``tau_block``. On a slow strong RAMP the
    membrane dwells at the high voltages that only the ramp reaches, so ``av``
    inactivates and firing is suppressed (accommodation / depolarisation-block-like);
    on long-square STEPS (which never reach those voltages) ``av`` stays near 1 and
    firing is preserved. This is a CANDIDATE voltage-level-dependent mechanism for
    the EXP-NF01 ramp gap — a hypothesis to test, not an assertion of depolarisation
    block. Reduces to AdEx when v_half is far above any V reached (+3 parameters).
    """
    dt = dt_s * 1e3
    gL, C, EL = p.gL_nS, p.C_pF, p.vrest_mV
    V = np.empty(len(i_pA)); V[0] = EL
    v, w, av = EL, 0.0, av0          # av0 < 1 models a pre-inactivated state (e.g. after VC conditioning)
    spikes = []
    for k in range(1, len(i_pA)):
        a_inf = 1.0 / (1.0 + np.exp(np.clip((v - v_half_mV) / k_block_mV, -50.0, 50.0)))
        av += dt * (a_inf - av) / tau_block_ms
        exp_arg = np.clip((v - vth_mV) / DeltaT_mV, -50.0, 20.0)
        dv = (-gL * (v - EL) + av * gL * DeltaT_mV * np.exp(exp_arg) - w + i_pA[k - 1]) / C
        dw = (a_nS * (v - EL) - w) / tauw_ms
        v += dt * dv
        w += dt * dw
        if v >= vpeak_mV:
            spikes.append(k)
            V[k - 1] = SPIKE_PEAK_mV
            v = vreset_mV
            w += b_pA
        V[k] = v
    return V, np.array(spikes)


# -- trace comparison metrics ----------------------------------------------
def spike_indices_from_v(v_mV: np.ndarray, rate_hz: float, thresh_mV: float = -10.0,
                         refractory_ms: float = 1.0) -> np.ndarray:
    above = v_mV >= thresh_mV
    cross = np.nonzero((~above[:-1]) & (above[1:]))[0] + 1
    if len(cross) == 0:
        return cross
    keep = [cross[0]]
    min_gap = refractory_ms / 1e3 * rate_hz
    for c in cross[1:]:
        if c - keep[-1] >= min_gap:
            keep.append(c)
    return np.array(keep)


def subthreshold_rmse(v_model: np.ndarray, v_bio: np.ndarray, rate_hz: float,
                      spike_idx: np.ndarray, mask_ms: float = 3.0) -> float:
    """RMSE of membrane voltage with a window around each spike masked out."""
    mask = np.ones(len(v_bio), dtype=bool)
    half = int(mask_ms / 1e3 * rate_hz)
    for s in spike_idx:
        mask[max(0, s - half):min(len(mask), s + half)] = False
    n = min(len(v_model), len(v_bio))
    m = mask[:n]
    if m.sum() == 0:
        return float("nan")
    return float(np.sqrt(np.mean((v_model[:n][m] - v_bio[:n][m]) ** 2)))


def gamma_coincidence(bio_idx: np.ndarray, model_idx: np.ndarray, rate_hz: float,
                      window_ms: float = 4.0) -> float:
    """Spike-train coincidence factor Γ ∈ (-∞,1]; 1 = perfect, 0 = chance.

    Standard quality metric for single-neuron model fits (Jolivet et al.).
    """
    nb, nm = len(bio_idx), len(model_idx)
    if nb == 0 and nm == 0:
        return 1.0
    if nb == 0 or nm == 0:
        return 0.0
    win = window_ms / 1e3 * rate_hz
    # count coincidences (greedy within window)
    i = j = coinc = 0
    bi, mi = np.sort(bio_idx), np.sort(model_idx)
    while i < nb and j < nm:
        if abs(bi[i] - mi[j]) <= win:
            coinc += 1; i += 1; j += 1
        elif bi[i] < mi[j]:
            i += 1
        else:
            j += 1
    # expected coincidences by chance for a Poisson model at the bio rate
    # (duration inferred from the max index seen)
    duration_s = max(bi[-1], mi[-1]) / rate_hz
    rate_m = nm / duration_s if duration_s > 0 else 0.0
    n_exp = 2 * (window_ms / 1e3) * rate_m * nb
    norm = 1.0 - 2 * (window_ms / 1e3) * rate_m
    if norm <= 0:
        return 0.0
    return float((coinc - n_exp) / (0.5 * (nb + nm)) / norm)
