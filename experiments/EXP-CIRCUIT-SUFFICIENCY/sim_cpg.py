"""ARCH-CPG: synthetic conductance-based central-pattern-generator simulator.

EXP-CIRCUIT-SUFFICIENCY (F2) — STABLE SIMULATOR CORE (Agent C, 2026-11-26).

============================  SYNTHETIC / NOT BIOLOGICAL  ============================
Every circuit built here is a CONSTRUCTED TEST OBJECT with KNOWN true parameters theta*.
No number produced is a biological measurement. Heterogeneity ranges are *constrained by*
Allen SynPhys where justified (documented in BUILD_NOTES.md) but the circuits remain
synthetic. Nothing here claims a reconstruction result.
====================================================================================

This module builds *only* the ground-truth generator + functional readouts (DESIGN.md
sections 1 & 5). It deliberately does NOT implement selection strategies (S0-S6),
Mode-FIT reconstruction, the mismatch model, or the measurement-budget sweep — those
await design-review sign-off (DESIGN.md section 10, gates 1-2).

Cell model: a reduced Chay-Keizer / STG-style conductance burster per cell ---
  fast Na/K spikes + a high-threshold Ca current + a Ca-gated K (I_KCa / AHP) current
  whose slow build-up terminates each burst (the canonical STG bursting mechanism).
  State per cell: V (membrane potential), n (K activation), Ca (intracellular calcium).
Network: chemical synapses (unified graded + spike gating) with per-connection
  weight / sign (Dale) / short-term depression, PLUS electrical gap junctions.

API (stable; the under-review budget experiment builds on top of this without changing it):
  draw_cpg_params(n_circuits, n_neurons, seed, regime, device) -> CPGParams   (theta*)
  forward(params, drive=None, T=..., dt=..., record_stride=...) -> dict trajectory
  readouts(traj, dt) -> dict (burst period, duty cycle, phase relationships, ...)
  CPGParams.save(path) / CPGParams.load(path, device)                         (checkpoint)
"""
from __future__ import annotations
import math
from dataclasses import dataclass, asdict
from typing import Optional
import torch

# ---------------------------------------------------------------------------
# Nominal cell constants (fixed; NOT the measurable per-connection quantities).
# Tuned empirically (see BUILD_NOTES.md) so a lone cell bursts robustly across the
# heterogeneity ranges below.  Arbitrary/synthetic units; time in ms, V in mV.
# ---------------------------------------------------------------------------
C_M = 1.0
G_NA, G_K = 36.0, 10.0
E_NA, E_K, E_CA = 50.0, -85.0, 120.0
TAU_N = 7.0
KD_CA = 1.0                 # Ca half-activation of I_KCa
CA_INFLUX = 0.002           # ICa -> Ca coupling
# gating half-activations / slopes (sigmoid increasing in V)
THM, SM = -30.0, 9.5        # fast Na activation (instantaneous m_inf)
THN, SN = -45.0, 10.0       # K activation
THMC, SMC = -25.0, 7.5      # high-threshold Ca activation (instantaneous)
# unified chemical-synapse gating thresholds (graded = subthreshold-sensitive, slow;
# spike = high-threshold, fast) — same ODE, per-connection class picks which.
TH_GRADED, K_GRADED, TAU_GRADED = -45.0, 5.0, 100.0
TH_SPIKE, K_SPIKE, TAU_SPIKE = -20.0, 4.0, 10.0
E_EXC, E_INH = 0.0, -80.0   # chemical reversal potentials (sign set by Dale identity)
SPIKE_THRESH = -20.0        # for burst detection in readouts


def _sig(x, th, k):
    return torch.sigmoid((x - th) / k)


def pick_device(device: Optional[str] = None) -> torch.device:
    if device is not None:
        return torch.device(device)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


@dataclass
class CPGParams:
    """Ground-truth theta* for a BATCH of B synthetic CPG circuits of N cells each.

    Per-cell intrinsic conductances (shape [B,N]) and per-connection synaptic /
    electrical parameters (shape [B,N,N], index [.,post,pre]).  A connection exists
    where chem_mask (chemical) or gap_mask (electrical) is 1.
    """
    # meta
    architecture: str
    regime: str
    seed: int
    n_circuits: int
    n_neurons: int
    # per-cell intrinsic conductances (heterogeneous)
    gNa: torch.Tensor       # [B,N]
    gK: torch.Tensor
    gCa: torch.Tensor
    gKCa: torch.Tensor
    gL: torch.Tensor
    EL: torch.Tensor
    eps: torch.Tensor       # Ca time-scale (slow)
    # chemical synapses [B,N,N] (post,pre)
    chem_mask: torch.Tensor      # 1 where a chemical synapse exists
    g_chem: torch.Tensor         # synaptic weight magnitude (lognormal)
    E_syn: torch.Tensor          # reversal potential (sign via Dale identity of pre)
    graded_frac: torch.Tensor    # 1 => graded synapse, 0 => spike synapse (per conn)
    stp_U: torch.Tensor          # short-term depression use
    stp_tau_rec: torch.Tensor    # STP recovery time const (ms)
    # electrical gap junctions [B,N,N] (symmetric)
    gap_mask: torch.Tensor
    g_gap: torch.Tensor

    # ---- device / checkpoint ----
    def to(self, device) -> "CPGParams":
        d = {}
        for k, v in asdict(self).items():
            d[k] = v.to(device) if torch.is_tensor(v) else v
        return CPGParams(**d)

    def save(self, path: str):
        torch.save({k: (v.cpu() if torch.is_tensor(v) else v)
                    for k, v in asdict(self).items()}, path)

    @staticmethod
    def load(path: str, device: Optional[str] = None) -> "CPGParams":
        dev = pick_device(device)
        blob = torch.load(path, map_location="cpu")
        for k, v in list(blob.items()):
            if torch.is_tensor(v):
                blob[k] = v.to(dev)
        return CPGParams(**blob)


# ---------------------------------------------------------------------------
# Ground-truth parameter draw (deterministic: (architecture, seed, regime) -> theta*)
# ---------------------------------------------------------------------------
def draw_cpg_params(n_circuits: int, n_neurons: int = 3, seed: int = 0,
                    regime: str = "pyloric", device: Optional[str] = None) -> CPGParams:
    """Draw B=n_circuits independent synthetic CPG circuits with KNOWN theta*.

    Heterogeneity (SynPhys-constrained where justified; see BUILD_NOTES.md):
      * synaptic weights g_chem ~ lognormal (SynPhys/Song-2005/Barbour-2007 justified),
      * Dale sign structure (pre cell identity sets E/I); reciprocal inhibition backbone,
      * per-connection short-term depression U, tau_rec (SynPhys: STP ~ per-connection latent),
      * gap-junction conductances on a sparse subset (SynPhys only has the boolean -> NOMINAL),
      * intrinsic conductances per cell from a plausible bursting range (Prinz-style NOMINAL).
    `regime` is a label on the connectivity motif; the budget experiment may add regimes
    without changing this signature.
    """
    dev = pick_device(device)
    g = torch.Generator(device="cpu").manual_seed(int(seed))  # CPU gen -> reproducible across devices
    B, N = n_circuits, n_neurons

    def randn(*shape):
        return torch.randn(*shape, generator=g)

    def rand(*shape):
        return torch.rand(*shape, generator=g)

    # --- per-cell intrinsic conductances (bursting window, mild lognormal jitter) ---
    def lognorm(mu, cv, shape):
        sig = math.sqrt(math.log(1.0 + cv * cv))
        return torch.tensor(mu) * torch.exp(sig * randn(*shape) - 0.5 * sig * sig)

    # intrinsic conductances: NOMINAL (Prinz-style plausible), kept near the robust
    # bursting core so draws reliably oscillate — the scientifically *measured* units
    # are the synapses (wide heterogeneity below), not these.
    gNa = lognorm(G_NA, 0.06, (B, N))
    gK = lognorm(G_K, 0.06, (B, N))
    gCa = lognorm(1.0, 0.08, (B, N)).clamp(0.8, 1.25)
    gKCa = lognorm(1.6, 0.08, (B, N)).clamp(1.25, 2.0)
    gL = lognorm(0.3, 0.08, (B, N)).clamp(0.22, 0.40)
    EL = (-60.0 + 1.0 * randn(B, N)).clamp(-62.0, -57.5)
    eps = lognorm(0.0018, 0.08, (B, N)).clamp(1.3e-3, 2.4e-3)

    # --- Dale identity per cell: majority inhibitory (STG/half-center style) ---
    # pre cell j inhibitory with prob 0.7 -> reciprocal inhibition backbone
    is_inh = (rand(B, N) < 0.7)                             # [B,N] over PRE cells
    E_pre = torch.where(is_inh, torch.full((B, N), E_INH), torch.full((B, N), E_EXC))
    E_syn = E_pre.unsqueeze(1).expand(B, N, N).clone()       # [B,post,pre] reversal set by PRE

    # --- chemical connectivity: all-to-all minus self, sparsified ---
    eye = torch.eye(N).bool().unsqueeze(0).expand(B, N, N)
    present = (rand(B, N, N) < 0.9) & (~eye)                 # dense-ish small circuit
    chem_mask = present.float()

    # synaptic weight magnitudes ~ lognormal (SynPhys-justified heterogeneity).
    # Mean kept moderate so endogenous bursting dominates and synapses *shape* phase
    # (rather than winner-take-all silencing) — the oscillatory CPG regime.
    g_chem = lognorm(0.25, 0.6, (B, N, N)) * chem_mask      # CV~0.6 within-class
    # graded vs spike class per connection (STG: graded dominant) ~70% graded
    graded_frac = (rand(B, N, N) < 0.7).float() * chem_mask
    # short-term depression: U and tau_rec per connection (per-connection latent)
    stp_U = (0.05 + 0.35 * rand(B, N, N)) * chem_mask       # use fraction
    stp_tau_rec = (150.0 + 500.0 * rand(B, N, N))           # ms

    # --- electrical gap junctions on a sparse symmetric subset (NOMINAL strength) ---
    gpair = (rand(B, N, N) < 0.15) & (~eye)
    gpair = gpair & gpair.transpose(1, 2)                   # keep only symmetric pairs
    g_gap_mag = lognorm(0.05, 0.5, (B, N, N))
    g_gap = g_gap_mag * gpair.float()
    g_gap = 0.5 * (g_gap + g_gap.transpose(1, 2))           # enforce symmetry
    gap_mask = (g_gap > 0).float()

    p = CPGParams(
        architecture="ARCH-CPG", regime=regime, seed=int(seed),
        n_circuits=B, n_neurons=N,
        gNa=gNa, gK=gK, gCa=gCa, gKCa=gKCa, gL=gL, EL=EL, eps=eps,
        chem_mask=chem_mask, g_chem=g_chem, E_syn=E_syn, graded_frac=graded_frac,
        stp_U=stp_U, stp_tau_rec=stp_tau_rec,
        gap_mask=gap_mask, g_gap=g_gap,
    )
    return p.to(dev)


# ---------------------------------------------------------------------------
# Forward simulation (batched, GPU-capable, forward-Euler)
# ---------------------------------------------------------------------------
@torch.no_grad()
def forward(params: CPGParams, drive: Optional[torch.Tensor] = None,
            T: float = 4000.0, dt: float = 0.05, record_stride_ms: float = 1.0,
            seed: int = 0) -> dict:
    """Integrate the CPG network. Returns a trajectory dict.

    drive: optional external current [B,N] (constant) or [B,N,steps] (time-varying),
           used as a held-out TEST input in the budget experiment. None -> spontaneous.
    Records V every ~record_stride_ms (keeps memory small for long sims).
    Deterministic given (params, drive, T, dt): no stochastic forcing in the core.
    """
    dev = params.gNa.device
    B, N = params.n_circuits, params.n_neurons
    steps = int(round(T / dt))
    stride = max(int(round(record_stride_ms / dt)), 1)

    # initial state (fixed; deterministic). Small per-cell offset to break symmetry.
    gen = torch.Generator(device="cpu").manual_seed(int(seed) + 12345)
    V = (-65.0 + 2.0 * torch.randn(B, N, generator=gen)).to(dev)
    n = torch.full((B, N), 0.1, device=dev)
    Ca = torch.full((B, N), 0.1, device=dev)
    s_g = torch.zeros(B, N, device=dev)   # graded gating (per PRE cell)
    s_s = torch.zeros(B, N, device=dev)   # spike gating  (per PRE cell)
    D = torch.ones(B, N, N, device=dev)   # STP depression per connection

    gNa, gK, gCa, gKCa, gL, EL, eps = (params.gNa, params.gK, params.gCa,
                                       params.gKCa, params.gL, params.EL, params.eps)
    chem_mask, g_chem, E_syn = params.chem_mask, params.g_chem, params.E_syn
    graded_frac, stp_U, stp_tau_rec = params.graded_frac, params.stp_U, params.stp_tau_rec
    gap_mask, g_gap = params.gap_mask, params.g_gap

    def drive_at(i):
        if drive is None:
            return 0.0
        if drive.dim() == 2:
            return drive
        return drive[..., min(i, drive.shape[-1] - 1)]

    rec = []
    for i in range(steps):
        minf = _sig(V, THM, SM)
        ninf = _sig(V, THN, SN)
        mcinf = _sig(V, THMC, SMC)

        INa = gNa * minf.pow(3) * (1.0 - n) * (V - E_NA)
        IK = gK * n.pow(4) * (V - E_K)
        ICa = gCa * mcinf * (V - E_CA)
        IKCa = gKCa * (Ca / (Ca + KD_CA)) * (V - E_K)
        IL = gL * (V - EL)

        # chemical synaptic current: I_i = sum_pre g*D*s_eff*(V_i - E)
        s_eff = graded_frac * s_g.unsqueeze(1) + (1.0 - graded_frac) * s_s.unsqueeze(1)  # [B,post,pre]
        w = g_chem * D * chem_mask * s_eff                                               # [B,post,pre]
        Isyn = (w * (V.unsqueeze(2) - E_syn)).sum(dim=2)                                  # [B,post]

        # electrical (gap) current: I_i = sum_j g_gap[i,j]*(V_i - V_j)
        dVij = V.unsqueeze(2) - V.unsqueeze(1)             # [B,i,j] = V_i - V_j
        Igap = (g_gap * gap_mask * dVij).sum(dim=2)

        Iext = drive_at(i)

        dV = (-(INa + IK + ICa + IKCa + IL) - Isyn - Igap + Iext) / C_M
        dn = (ninf - n) / TAU_N
        dCa = eps * (-CA_INFLUX * ICa - Ca)

        # synapse gating (per PRE cell)
        sg_inf = _sig(V, TH_GRADED, K_GRADED)
        ss_inf = _sig(V, TH_SPIKE, K_SPIKE)
        ds_g = (sg_inf - s_g) / TAU_GRADED
        ds_s = (ss_inf - s_s) / TAU_SPIKE
        # STP depression driven by presyn release (use spike gating of the PRE cell)
        rel_pre = s_s.unsqueeze(1).expand(B, N, N)        # [B,post,pre]
        dD = (1.0 - D) / stp_tau_rec - stp_U * D * rel_pre

        V = V + dt * dV
        n = (n + dt * dn).clamp(0.0, 1.0)
        Ca = (Ca + dt * dCa).clamp_min(0.0)
        s_g = (s_g + dt * ds_g).clamp(0.0, 1.0)
        s_s = (s_s + dt * ds_s).clamp(0.0, 1.0)
        D = (D + dt * dD).clamp(0.0, 1.0)

        if i % stride == 0:
            rec.append(V.clone())

    Vtrace = torch.stack(rec, dim=-1)   # [B,N,n_rec]
    return {
        "V": Vtrace, "dt": dt, "record_stride_ms": record_stride_ms,
        "T": T, "n_circuits": B, "n_neurons": N,
        "final_state": {"V": V, "n": n, "Ca": Ca},
    }


# ---------------------------------------------------------------------------
# Functional readouts (DESIGN.md section 5): burst period, duty cycle, phase
# ---------------------------------------------------------------------------
@torch.no_grad()
def readouts(traj: dict, gap_ms: float = 80.0, skip_ms: float = 400.0) -> dict:
    """Functional endpoints from a CPG trajectory.

    Per cell: burst period (ms), duty cycle, spikes/burst, n_bursts, mean rate.
    Network: phase of each cell's burst onset relative to a reference cell (cell 0),
             normalized by period (phase relationships) and period coefficient-of-variation.
    `skip_ms` drops the initial start-up transient before detection.
    All metrics are computed on the recorded (downsampled) V trace; biologically
    these map to the pyloric period / phase / duty-cycle readouts (SYNTHETIC here).
    """
    V = traj["V"].detach().cpu()        # [B,N,L] (per-element detection runs on CPU)
    rec_dt = traj["record_stride_ms"]   # ms between recorded samples
    skip = int(round(skip_ms / rec_dt))
    if skip < V.shape[-1]:
        V = V[..., skip:]
    B, N, L = V.shape
    above = (V > SPIKE_THRESH).float()
    up = (above[..., 1:] - above[..., :-1]) > 0  # [B,N,L-1] spike (upward crossing)

    period = torch.full((B, N), float("nan"))
    duty = torch.full((B, N), float("nan"))
    spb = torch.zeros(B, N)
    nbursts = torch.zeros(B, N)
    rate = torch.zeros(B, N)
    onset0 = torch.full((B, N), float("nan"))   # first burst onset time (ms)
    period_cv = torch.full((B, N), float("nan"))

    gap_samples = gap_ms / rec_dt
    total_ms = L * rec_dt
    for b in range(B):
        for c in range(N):
            idx = torch.nonzero(up[b, c]).flatten().float()
            rate[b, c] = len(idx) / (total_ms / 1000.0)
            if len(idx) < 2:
                continue
            isi = torch.diff(idx)
            gaps = torch.nonzero(isi > gap_samples).flatten()
            onset_i = torch.cat([torch.tensor([0]), gaps + 1])
            offset_i = torch.cat([gaps, torch.tensor([len(idx) - 1])])
            onsets = idx[onset_i]
            offsets = idx[offset_i]
            nb = len(onsets)
            nbursts[b, c] = nb
            spb[b, c] = len(idx) / max(nb, 1)
            onset0[b, c] = onsets[0] * rec_dt
            if nb > 1:
                pers = torch.diff(onsets) * rec_dt
                period[b, c] = pers.mean()
                period_cv[b, c] = pers.std(unbiased=False) / (pers.mean() + 1e-9)
                duty[b, c] = ((offsets - onsets) * rec_dt).mean() / period[b, c]

    # phase of each cell relative to reference cell 0 (normalized by cell-0 period)
    ref_per = period[:, 0:1]
    phase = ((onset0 - onset0[:, 0:1]) / ref_per) % 1.0     # [B,N] in [0,1)

    return {
        "period_ms": period, "duty_cycle": duty, "spikes_per_burst": spb,
        "n_bursts": nbursts, "rate_hz": rate, "burst_onset_ms": onset0,
        "period_cv": period_cv, "phase_rel_cell0": phase,
        "network_period_ms": period.nanmean(dim=1),           # [B]
        "frac_cells_bursting": (nbursts >= 2).float().mean(dim=1),  # [B]
        # network oscillates if a majority of cells burst >=2x and a period is defined
        "oscillating": ((nbursts >= 2).float().mean(dim=1) >= 0.5)
                       & (~period.nanmean(dim=1).isnan()),   # [B]
    }


if __name__ == "__main__":
    dev = pick_device()
    p = draw_cpg_params(4, n_neurons=3, seed=1, device=str(dev))
    tr = forward(p, T=4000.0, dt=0.05)
    r = readouts(tr)
    print("device", dev)
    print("network period (ms):", r["network_period_ms"].tolist())
    print("oscillating:", r["oscillating"].tolist())
