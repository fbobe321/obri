"""EXP-FLY21 -- Spiking mushroom-body (PN->KC->MBON) sub-circuit with a LIF vs AdEx
neuron-model switch, to test whether the single-neuron adaptation advantage (HUM02b:
AdEx beats LIF out-of-distribution) MATTERS at the CIRCUIT level or washes out.

WHAT THIS IS
  * REAL STRUCTURE: connectivity (W_PN_KC, W_KC_MBON) is extracted from the FlyWire/Shiu
    630 connectome via projectv.circuits.mushroom_body.extract_circuit (contact counts,
    excitatory feed-forward). We keep the real wiring, the real signs, the same synaptic
    weights and the same inputs for BOTH neuron models.
  * MODELLED DYNAMICS: the point-neuron membrane dynamics are a model. We re-use the
    project's Brian2-faithful VOLTAGE-based LIF formulation (EXP-FLY04b/torch_lif.py:
    dv/dt=(V_0 - v + g)/T_MBR, alpha/exp synapse dg/dt=-g/tau, hard threshold V_TH,
    reset V_RST, refractory T_RFC). torch_lif.py is NOT edited; its math is re-implemented
    here and EXTENDED with an adaptation current.

THE ONLY DIFFERENCE between the LIF and AdEx runs is a spike-frequency adaptation
current `w` added to the membrane equation (classic AdEx adaptation):
      dv/dt = (V_0 - v + g - w) / T_MBR          # w is a hyperpolarising adaptation drive (mV)
      dw/dt = (a_sub*(v - V_0) - w) / tau_w       # subthreshold adaptation
      on spike:  v -> V_RST ,  w += b_v           # spike-triggered adaptation
  LIF  == (a_sub = 0, b_v = 0)  -> w stays 0  -> identical to torch_lif's circuit LIF.
  AdEx == adaptation ON, with (a_sub, b_v, tau_w) carried over from the EXP-N02 / EXP-D05b
          human-neuron AdEx cell-fit (a_nS=1.0, b_pA=40, tau_w=100 ms).  We do NOT free-fit
          new adaptation params to make AdEx look good.

We deliberately keep the hard-threshold spike generation identical for both models (we do
NOT add AdEx's exponential spike-initiation term): that isolates the ADAPTATION mechanism
-- the thing HUM02b identified as AdEx's out-of-distribution advantage -- rather than
confounding it with a change in the spike-generation nonlinearity.

HONEST SCOPE (OBRI PRD v2.0 honesty): this is a MECHANISM-SUBSTITUTION study on real
connectome STRUCTURE with MODELLED dynamics -> evidence class = synthetic_validation. It
does NOT prove AdEx is more faithful in the fly (there is no fly recording of this
circuit's adaptation). It measures whether the single-neuron adaptation mechanism changes
the circuit's behaviour, by how much, and in which direction, across multiple drive
conditions. A null result (AdEx ~ LIF) is reported as such.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import torch

# ---- circuit LIF parameters (voltage-based, from EXP-FLY04b/torch_lif.py) ----
V_0 = -52.0      # mV  resting / drive potential (EL)
V_RST = -52.0    # mV  reset after spike
V_TH = -45.0     # mV  hard spike threshold  (dynamic range V_TH - V_0 = 7 mV)
T_MBR = 20.0     # ms  membrane time constant
TAU = 5.0        # ms  synaptic time constant
T_RFC = 2.2      # ms  refractory period
DR = V_TH - V_0  # mV  spike-to-rest dynamic range of the circuit LIF


# ----------------------------------------------------------------------------------------
# AdEx adaptation regime, carried over from the human-neuron cell fit (EXP-N02 / EXP-D05b)
# ----------------------------------------------------------------------------------------
# The EXP-D05b / EXP-N02 AdEx fits (reference cell 676839274) give, consistently across
# cells, the adaptation triple:  a_nS = 1.0 (subthreshold), b_pA = 40 (spike-triggered),
# tau_w = 100 ms, with the cell's passive gL.  Reference cell passive: Rin=102.344 Mohm ->
# gL = 1000/Rin = 9.771 nS ; vth-vrest = (-62.15)-(-75.45) = 13.30 mV (its dynamic range).
#
# Transfer to the circuit LIF's voltage units (principled, scale-aware, NOT re-fit):
#   * tau_w (100 ms) is a TIME CONSTANT  -> transferred directly.
#   * a_sub = a_nS / gL = 1.0 / 9.771 = 0.1023  is a dimensionless CONDUCTANCE RATIO
#     (it says the subthreshold adaptation conductance is ~10% of the leak) -> transferred
#     directly.
#   * b (spike-triggered jump) is the one voltage-SCALE-dependent quantity.  In the fitted
#     cell it is  b_pA/gL = 40/9.771 = 4.09 mV, i.e. a fraction  b_frac = 4.09/13.30 = 0.308
#     of THAT cell's dynamic range.  We transfer that FRACTION to the circuit's dynamic
#     range:  b_v = b_frac * DR = 0.308 * 7 mV = 2.16 mV.
# This preserves the biological adaptation STRENGTH relative to each neuron's own
# excitability (a conductance ratio, a timescale, and a per-spike fraction of the dynamic
# range) instead of inventing new numbers.
REF_GL_NS = 1000.0 / 102.344     # 9.771 nS  (reference cell 676839274)
REF_DR_MV = (-62.15) - (-75.45)  # 13.30 mV
ADEX_A_NS = 1.0
ADEX_B_PA = 40.0
ADEX_TAU_W_MS = 100.0

A_SUB = ADEX_A_NS / REF_GL_NS                      # 0.1023  (dimensionless)
B_FRAC = (ADEX_B_PA / REF_GL_NS) / REF_DR_MV       # 0.308   (fraction of dynamic range)
B_V_NOMINAL = B_FRAC * DR                           # 2.16 mV  spike-triggered jump in circuit
TAU_W = ADEX_TAU_W_MS


@dataclass
class CircuitWeights:
    """Scaled, device-resident connectivity for the spiking MB circuit."""
    W_pn_kc: torch.Tensor      # (n_pn, n_kc)  excitatory contact counts * scale
    W_kc_mbon: torch.Tensor    # (n_kc, n_mbon)
    n_pn: int
    n_kc: int
    n_mbon: int


@dataclass
class SimConfig:
    model: str = "LIF"            # "LIF" or "AdEx"
    dt: float = 0.1               # ms
    # adaptation (only used when model == "AdEx")
    a_sub: float = A_SUB
    b_v: float = B_V_NOMINAL
    tau_w: float = TAU_W
    # APL global feedback inhibition on KCs (biological sparse coding)
    apl_on: bool = True
    k_apl: float = 0.0            # inhibitory gain (calibrated)
    tau_apl: float = 10.0         # ms  APL integration timescale
    # synaptic scales (calibrated on LIF, frozen; identical for AdEx)
    pn_kc_scale: float = 1.0      # mV per PN->KC contact
    kc_mbon_scale: float = 1.0    # mV per KC->MBON contact
    seed: int = 0


def build_weights(circ, pn_kc_scale, kc_mbon_scale, device, dtype=torch.float32):
    W_pn_kc = torch.from_numpy(np.asarray(circ.W_PN_KC)).to(dtype) * pn_kc_scale
    W_kc_mbon = torch.from_numpy(np.asarray(circ.W_KC_MBON)).to(dtype) * kc_mbon_scale
    return CircuitWeights(
        W_pn_kc=W_pn_kc.to(device), W_kc_mbon=W_kc_mbon.to(device),
        n_pn=circ.n_pn, n_kc=circ.n_kc, n_mbon=circ.n_mbon)


def make_pn_drive(n_pn, active_idx, rate_hz, n_steps, dt, device, seed,
                  onset_step=0, offset_step=None, pulses=None):
    """Poisson spike raster for PN inputs. Active PNs fire at rate_hz while the odor is on.

    onset/offset_step bound a single odor window; `pulses` (list of (on,off) step pairs)
    overrides for repeated-odor protocols. Returns bool [n_steps, n_pn]."""
    gen = torch.Generator(device="cpu").manual_seed(seed)
    lam = rate_hz * 1e-3 * dt
    raster = torch.zeros((n_steps, n_pn), dtype=torch.bool)
    active = torch.as_tensor(active_idx, dtype=torch.long)
    windows = pulses if pulses is not None else [
        (onset_step, offset_step if offset_step is not None else n_steps)]
    for (on, off) in windows:
        on = max(0, on); off = min(n_steps, off)
        if off <= on:
            continue
        p = torch.rand((off - on, len(active)), generator=gen) < lam
        raster[on:off, active] = p
    return raster.to(device)


def simulate(weights: CircuitWeights, pn_raster: torch.Tensor, cfg: SimConfig,
             device, dtype=torch.float32, psth_bin_ms=10.0):
    """Run the spiking MB circuit. Returns a dict of time-resolved circuit observables.

    Loop (per dt): advance refractory -> integrate v,g,(w) -> threshold -> deliver
    feed-forward synapses (PN->KC this step, KC->MBON this step) + APL inhibition -> reset.
    PN->KC and KC->MBON use a 1-step feed-forward delay (postsynaptic g updated for the
    next step), identical for LIF and AdEx.
    """
    n_pn, n_kc, n_mbon = weights.n_pn, weights.n_kc, weights.n_mbon
    n_steps = pn_raster.shape[0]
    dt = cfg.dt
    adex = cfg.model == "AdEx"

    # exact linear integration constants (same scheme as torch_lif)
    a = 1.0 / T_MBR
    b = 1.0 / TAU
    Ev = math.exp(-a * dt)
    Eg = math.exp(-b * dt)
    coef = a * (Eg - Ev) / (a - b)
    v_drive = V_0 * (1.0 - Ev)
    one_m_Ev = 1.0 - Ev
    Ew = math.exp(-dt / cfg.tau_w) if adex else 0.0
    one_m_Ew = 1.0 - Ew
    E_apl = math.exp(-dt / cfg.tau_apl)
    n_rfc = round(T_RFC / dt)

    def layer_state(n):
        return (torch.full((n,), V_0, device=device, dtype=dtype),   # v
                torch.zeros(n, device=device, dtype=dtype),           # g
                torch.zeros(n, device=device, dtype=dtype),           # w (adaptation)
                torch.zeros(n, device=device, dtype=torch.int32))     # ref

    v_kc, g_kc, w_kc, ref_kc = layer_state(n_kc)
    v_mb, g_mb, w_mb, ref_mb = layer_state(n_mbon)
    apl = torch.zeros((), device=device, dtype=dtype)

    kc_counts = torch.zeros(n_kc, device=device, dtype=torch.int64)
    mb_counts = torch.zeros(n_mbon, device=device, dtype=torch.int64)
    kc_spk_per_step = torch.zeros(n_steps, device=device, dtype=torch.int32)
    mb_spk_per_step = torch.zeros(n_steps, device=device, dtype=torch.int32)
    # w magnitude trace (mean over active KCs) for diagnostics
    w_kc_trace = torch.zeros(n_steps, device=device, dtype=dtype)

    pn_raster_f = pn_raster.to(dtype)

    def step_layer(v, g, w, ref, inject_v=None):
        ref = torch.clamp(ref - 1, min=0)
        active = ref == 0
        v_new = v * Ev + v_drive + coef * g
        if adex:
            v_new = v_new - w * one_m_Ev
        v = torch.where(active, v_new, v)
        if inject_v is not None:
            v = v + inject_v  # drive injected onto membrane (e.g. APL inhibition is via g)
        g = torch.where(active, g * Eg, g)
        if adex:
            w = w * Ew + cfg.a_sub * (v - V_0) * one_m_Ew
        spk = (v > V_TH) & active
        return v, g, w, ref, spk, active

    for t in range(n_steps):
        # ---- KC layer ----
        v_kc, g_kc, w_kc, ref_kc, spk_kc, act_kc = step_layer(v_kc, g_kc, w_kc, ref_kc)
        # ---- MBON layer ----
        v_mb, g_mb, w_mb, ref_mb, spk_mb, act_mb = step_layer(v_mb, g_mb, w_mb, ref_mb)

        # ---- deliver feed-forward synapses (1-step delay: spikes computed this step feed g)
        # PN->KC from THIS step's PN raster
        pn_spk = pn_raster_f[t]
        dg_kc = torch.mv(weights.W_pn_kc.t(), pn_spk)          # (n_kc,)
        dg_kc = dg_kc * act_kc.to(dtype)                       # block input to refractory (Brian2-faithful)
        g_kc = g_kc + dg_kc
        # KC->MBON from KC spikes this step
        if spk_kc.any():
            dg_mb = torch.mv(weights.W_kc_mbon.t(), spk_kc.to(dtype))
            dg_mb = dg_mb * act_mb.to(dtype)
            g_mb = g_mb + dg_mb

        # ---- APL global feedback inhibition on KCs (sparse coding) ----
        if cfg.apl_on and cfg.k_apl > 0.0:
            apl = apl * E_apl + spk_kc.to(dtype).sum()
            g_kc = g_kc - cfg.k_apl * apl                      # subtractive inhibition on g

        # ---- resets ----
        kc_counts += spk_kc.to(torch.int64)
        mb_counts += spk_mb.to(torch.int64)
        kc_spk_per_step[t] = int(spk_kc.sum())
        mb_spk_per_step[t] = int(spk_mb.sum())
        v_kc = torch.where(spk_kc, torch.full_like(v_kc, V_RST), v_kc)
        v_mb = torch.where(spk_mb, torch.full_like(v_mb, V_RST), v_mb)
        g_kc = torch.where(spk_kc, torch.zeros_like(g_kc), g_kc)
        g_mb = torch.where(spk_mb, torch.zeros_like(g_mb), g_mb)
        if adex:
            w_kc = torch.where(spk_kc, w_kc + cfg.b_v, w_kc)
            w_mb = torch.where(spk_mb, w_mb + cfg.b_v, w_mb)
            w_kc_trace[t] = w_kc.mean()
        ref_kc = torch.where(spk_kc, torch.full_like(ref_kc, n_rfc), ref_kc)
        ref_mb = torch.where(spk_mb, torch.full_like(ref_mb, n_rfc), ref_mb)

    # ---- PSTH binning ----
    bin_steps = max(1, round(psth_bin_ms / dt))
    n_bins = n_steps // bin_steps
    def psth(per_step):
        x = per_step[: n_bins * bin_steps].reshape(n_bins, bin_steps).sum(dim=1)
        return x.cpu().numpy()
    kc_psth = psth(kc_spk_per_step)
    mb_psth = psth(mb_spk_per_step)

    return {
        "n_steps": n_steps,
        "dt": dt,
        "psth_bin_ms": psth_bin_ms,
        "kc_counts": kc_counts.cpu().numpy(),
        "mb_counts": mb_counts.cpu().numpy(),
        "kc_spk_per_step": kc_spk_per_step.cpu().numpy(),
        "mb_spk_per_step": mb_spk_per_step.cpu().numpy(),
        "kc_psth": kc_psth,
        "mb_psth": mb_psth,
        "kc_total": int(kc_counts.sum()),
        "mb_total": int(mb_counts.sum()),
        "kc_n_fired": int((kc_counts > 0).sum()),
        "mb_n_fired": int((mb_counts > 0).sum()),
        "w_kc_mean_final": float(w_kc_trace[-1]) if cfg.model == "AdEx" else 0.0,
    }
