"""Reconstruction + scoring engine for EXP-CIRCUIT-SUFFICIENCY (F2).

Harness build. Implements, on top of the stable simulator core (sim_cpg.py):
  * prior-fill of unmeasured edges (type-conditional means)                  (DESIGN section 2)
  * Mode-IMPUTE (measured+prior, simulate) and Mode-FIT (gradient-fit
    unmeasured edges to TRAIN functional data)                               (DESIGN section 2)
  * the MATCHED reconstruction model (same conductance family = inverse-crime
    UPPER BOUND, rev2 FIX #4) and the MISMATCHED reduced FitzHugh-Nagumo model
    that OMITS gap junctions + multi-conductance intrinsics and uses a
    different integrator/timestep (rev2 FIX #2, FIX #4)
  * fit-budget parity: an identical final-reconstruction fit budget for EVERY
    strategy (rev2 FIX #5) — only SELECTION differs upstream
  * functional scoring A on held-out TEST + separate per-connection parameter
    error (DESIGN section 5; H5 dissociation)
  * the mismatch-capacity floor check (rev2 FIX #2)

SYNTHETIC / NOT BIOLOGICAL — every circuit is a constructed test object.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
import torch

import sim_cpg
from sim_cpg import (C_M, G_NA, G_K, E_NA, E_K, E_CA, TAU_N, KD_CA, CA_INFLUX,
                     THM, SM, THN, SN, THMC, SMC, TH_GRADED, K_GRADED, TAU_GRADED,
                     TH_SPIKE, K_SPIKE, TAU_SPIKE, SPIKE_THRESH, _sig)

# type-conditional priors (what a connectome + cell-type atlas gives; NOT theta*).
# E_syn (E/I sign) is "reliably assayed" (DESIGN section 1) -> treated as known structurally.
PRIOR_MEANS = {"g_chem": 0.25, "stp_U": 0.225, "stp_tau_rec": 400.0, "g_gap": 0.05}

# rev2 FIX #2: pre-registered mismatch-capacity floor. A family-pair whose MISMATCHED
# model cannot reach this absolute functional accuracy at f=100% (all edges measured)
# is UNINTERPRETABLE for H3 (its "advantage collapse" confounds with inexpressibility).
T_FLOOR = 0.50
# rev2 FIX #3: f* is anchored to an ABSOLUTE accuracy threshold (not 90%-of-own-ceiling).
A_STAR_ABS = 0.80


@dataclass
class FitConfig:
    """Mode-FIT budget. rev2 FIX #5: these are IDENTICAL across all strategies.

    Only the SELECTED edge subset differs; the final reconstruction fit is equalized."""
    mode: str = "FIT"            # "FIT" or "IMPUTE"
    n_fit_steps: int = 10        # gradient steps — EQUAL for every strategy
    lr: float = 0.05
    T_fit: float = 400.0         # short TRAIN window for the differentiable fit loss (ms)
    dt_fit: float = 0.05         # matched fit integrator step
    grad_clip: float = 1.0
    # scoring (held-out TEST): full-length, non-differentiable readouts
    T_score: float = 2500.0
    dt_score: float = 0.05
    record_stride_ms: float = 1.0


# ---------------------------------------------------------------------------
# priors + estimate assembly
# ---------------------------------------------------------------------------
def build_priors(extracted: Dict) -> torch.Tensor:
    """Type-conditional prior means per candidate edge -> [B,E,P] (0 where no edge)."""
    names = extracted["names"]
    vals = extracted["values"]                      # [B,E,P] (theta*; used ONLY for structure/E_syn)
    exists = extracted["exists"].unsqueeze(-1).float()   # [B,E,1]
    priors = torch.zeros_like(vals)
    for p, name in enumerate(names):
        if name == "E_syn":
            priors[..., p] = vals[..., p]           # sign/reversal known (reliably assayed)
        else:
            priors[..., p] = PRIOR_MEANS.get(name, 0.0)
    return priors * exists


def build_estimate(priors: torch.Tensor, measured: Dict) -> torch.Tensor:
    """Measured value where revealed, else prior mean -> [B,E,P] (the Mode-IMPUTE estimate)."""
    est = priors.clone()
    m = measured["measured"]
    known = ~torch.isnan(m)
    est[known] = m[known]
    return est


def edges_to_cpgparams(template: "sim_cpg.CPGParams", est_edges: torch.Tensor,
                       names: List[str], edge_pairs: torch.Tensor) -> "sim_cpg.CPGParams":
    """Scatter per-edge estimate [B,E,P] back into a CPGParams (structure+intrinsics from
    template; synaptic/electrical channels overwritten by the estimate). MATCHED model:
    intrinsics + connectivity + E/I identity are known (inverse-crime upper bound)."""
    new = template.to(template.gNa.device)
    # fresh clones of the channels we overwrite
    import dataclasses
    new = dataclasses.replace(new,
                              g_chem=template.g_chem.clone(), E_syn=template.E_syn.clone(),
                              stp_U=template.stp_U.clone(), stp_tau_rec=template.stp_tau_rec.clone(),
                              g_gap=template.g_gap.clone())
    dev = new.g_chem.device
    post = edge_pairs[:, 0].to(dev); pre = edge_pairs[:, 1].to(dev)
    chan = {"g_chem": new.g_chem, "E_syn": new.E_syn, "stp_U": new.stp_U,
            "stp_tau_rec": new.stp_tau_rec, "g_gap": new.g_gap}
    # BUG-1 FIX (calibration): the per-edge estimate is ONLY meaningful on edges that
    # actually EXIST (reconstruction never reasons about absent connections). The prior-fill
    # puts 0 at non-existent edges; blindly scattering those zeros into stp_tau_rec drove the
    # STP ODE denominator dD=(1-D)/stp_tau_rec to 0/0 -> NaN, which flows through the masked
    # synaptic product (0*NaN) into Isyn and SILENTLY corrupts the held-out scoring sim for
    # any circuit with a missing edge (the bimodal A=0/1, s_osc~0.5 pathology). So overwrite
    # a channel ONLY where its connection exists and KEEP the template's structural value
    # elsewhere (those entries are masked out of all currents anyway, but must stay finite).
    # Consequence: matched + f=100 + noise=none reconstructs theta* EXACTLY -> rp == template
    # -> the GT-TEST readout is reproduced exactly -> A ~ 1.0 (inverse-crime upper bound).
    chem_exist = (new.chem_mask[:, post, pre] > 0)          # [B,E]
    gap_exist = (new.gap_mask[:, post, pre] > 0)            # [B,E]
    for p, name in enumerate(names):
        if name in chan:
            keep = gap_exist if name == "g_gap" else chem_exist
            cur = chan[name][:, post, pre]
            chan[name][:, post, pre] = torch.where(keep, est_edges[..., p].to(dev), cur)
    new.g_chem = new.g_chem * new.chem_mask
    new.g_gap = new.g_gap * new.gap_mask
    new.g_gap = 0.5 * (new.g_gap + new.g_gap.transpose(1, 2))   # keep symmetry
    return new


# ---------------------------------------------------------------------------
# MATCHED model: differentiable conductance forward (same family as truth)
# ---------------------------------------------------------------------------
def cpg_forward_grad(params: "sim_cpg.CPGParams", g_chem_mat: torch.Tensor,
                     T: float, dt: float, record_stride_ms: float = 1.0,
                     drive: Optional[torch.Tensor] = None, seed: int = 0) -> torch.Tensor:
    """Grad-enabled conductance forward (mirrors sim_cpg.forward, no @no_grad) so autograd
    flows into `g_chem_mat`. Returns V trace [B,N,L]. Used only for the short Mode-FIT loss."""
    dev = params.gNa.device
    B, N = params.n_circuits, params.n_neurons
    steps = int(round(T / dt)); stride = max(int(round(record_stride_ms / dt)), 1)
    gen = torch.Generator(device="cpu").manual_seed(int(seed) + 12345)
    V = (-65.0 + 2.0 * torch.randn(B, N, generator=gen)).to(dev)
    n = torch.full((B, N), 0.1, device=dev); Ca = torch.full((B, N), 0.1, device=dev)
    s_g = torch.zeros(B, N, device=dev); s_s = torch.zeros(B, N, device=dev)
    D = torch.ones(B, N, N, device=dev)
    gNa, gK, gCa, gKCa, gL, EL, eps = (params.gNa, params.gK, params.gCa,
                                       params.gKCa, params.gL, params.EL, params.eps)
    chem_mask, E_syn, graded_frac = params.chem_mask, params.E_syn, params.graded_frac
    stp_U, stp_tau_rec, gap_mask, g_gap = (params.stp_U, params.stp_tau_rec,
                                           params.gap_mask, params.g_gap)
    rec = []
    for i in range(steps):
        minf = _sig(V, THM, SM); ninf = _sig(V, THN, SN); mcinf = _sig(V, THMC, SMC)
        INa = gNa * minf.pow(3) * (1.0 - n) * (V - E_NA)
        IK = gK * n.pow(4) * (V - E_K)
        ICa = gCa * mcinf * (V - E_CA)
        IKCa = gKCa * (Ca / (Ca + KD_CA)) * (V - E_K)
        IL = gL * (V - EL)
        s_eff = graded_frac * s_g.unsqueeze(1) + (1.0 - graded_frac) * s_s.unsqueeze(1)
        w = g_chem_mat * D * chem_mask * s_eff
        Isyn = (w * (V.unsqueeze(2) - E_syn)).sum(dim=2)
        dVij = V.unsqueeze(2) - V.unsqueeze(1)
        Igap = (g_gap * gap_mask * dVij).sum(dim=2)
        Iext = 0.0 if drive is None else (drive if drive.dim() == 2 else drive[..., min(i, drive.shape[-1]-1)])
        dV = (-(INa + IK + ICa + IKCa + IL) - Isyn - Igap + Iext) / C_M
        dn = (ninf - n) / TAU_N
        dCa = eps * (-CA_INFLUX * ICa - Ca)
        ds_g = (_sig(V, TH_GRADED, K_GRADED) - s_g) / TAU_GRADED
        ds_s = (_sig(V, TH_SPIKE, K_SPIKE) - s_s) / TAU_SPIKE
        rel_pre = s_s.unsqueeze(1).expand(B, N, N)
        dD = (1.0 - D) / stp_tau_rec - stp_U * D * rel_pre
        V = V + dt * dV
        n = (n + dt * dn).clamp(0.0, 1.0)
        Ca = (Ca + dt * dCa).clamp_min(0.0)
        s_g = (s_g + dt * ds_g).clamp(0.0, 1.0)
        s_s = (s_s + dt * ds_s).clamp(0.0, 1.0)
        D = (D + dt * dD).clamp(0.0, 1.0)
        if i % stride == 0:
            rec.append(V)
    return torch.stack(rec, dim=-1)


# ---------------------------------------------------------------------------
# MISMATCHED model: REDUCED-CONDUCTANCE CPG (rev2 FIX #2/#4; BUG-2 FIX 2026-11-27)
#
# The previous mismatch model was a reduced FitzHugh-Nagumo. It was TOO SEVERE — it could
# not express CPG function at ANY measurement budget (A over oscillating GT = 0.00 even at
# f=100 with the TRUE synapses), so H3 ("does the smart-selection advantage survive model
# mismatch?") was UNINTERPRETABLE (it confounded "advantage collapsed" with "model cannot
# express the function at all"). This replacement is a LESS-SEVERE but still STRUCTURALLY
# DIFFERENT model that CAN reach the capacity floor:
#
#   STRUCTURAL DIFFERENCES FROM TRUTH (so it is a real mismatch test, not an inverse crime):
#     (a) GAP JUNCTIONS OMITTED — folded into an effective (fit) tonic drive.
#     (b) BURST-TERMINATION MECHANISM CHANGED + a state variable REMOVED: the truth
#         terminates bursts with a CALCIUM-GATED K current (I_KCa) driven by a separate slow
#         intracellular-Ca state (with its own influx/eps timescale). The reduced model drops
#         the Ca state entirely and replaces I_KCa with a VOLTAGE-GATED slow-K adaptation
#         I_z = g_z z (V-E_K), z = z(V). It keeps only a FIXED NOMINAL instantaneous inward
#         Ca plateau current (one conductance g_ca_nom, NOT the true per-cell gCa / E_CA
#         bursting tuning) so the family can still plateau-burst. Net: one fewer state var,
#         a different (voltage- vs calcium-gated) termination channel, generic intrinsics.
#     (c) The synapse is SIMPLIFIED: a single first-order gating variable per cell — NO
#         graded/spike split and NO short-term depression (the truth has both).
#     (d) A DIFFERENT integrator (Heun / explicit trapezoidal) at a DIFFERENT timestep
#         (RC_DT=0.025 vs the truth's forward-Euler dt=0.05).
#   KEPT (so the family can still burst and reach the floor): the fast Na/K spike currents +
#   passive leak with the TRUE per-cell gNa/gK/gL/EL (cell-type-level machinery, treated as
#   known in the matched-structure setting). The reconstruction still only reveals SYNAPTIC
#   params (g_chem) + fits two global knobs (adaptation scale, effective drive).
#
# Capacity target (pre-registered): with the TRUE g_chem revealed at f=100, A over
# OSCILLATING GT circuits >= T_FLOOR (0.50). The matched model remains the inverse-crime
# upper bound.
# ---------------------------------------------------------------------------
RC_DT = 0.025           # DIFFERENT integrator timestep (truth uses Euler dt=0.05)
RC_GCA = 3.2            # FIXED nominal inward Ca-plateau conductance (NOT the true per-cell
                        # gCa, whose mean ~1.0 -> a deliberately-wrong generic plateau); this
                        # is the burst-enabling conductance of the reduced family.
RC_TAU_Z = 480.0        # slow voltage-gated adaptation recovery (sets burst period) [ms]
RC_THZ, RC_KZ = -46.0, 6.0     # voltage-gated slow-K (adaptation) activation
RC_GZ = 1.6             # base adaptation conductance (scaled per-circuit by fit gz_scale)
RC_THS, RC_KS, RC_TAU_S = -24.0, 5.0, 14.0   # single simplified synaptic gating
RC_DRIVE0 = 2.5         # base effective tonic drive (folds gap junctions + the dropped Ca/EL
                        # bursting bias); per-circuit scaled by the fit `drive` knob (init 1).


def rc_forward(template: "sim_cpg.CPGParams", g_chem_mat: torch.Tensor, E_syn_mat: torch.Tensor,
               gz_scale: torch.Tensor, drive: torch.Tensor, T: float, dt: float = RC_DT,
               record_stride_ms: float = 1.0, Iext: Optional[torch.Tensor] = None,
               seed: int = 0, gz_base: float = RC_GZ, tau_z: float = RC_TAU_Z,
               gca: float = RC_GCA, drive0: float = RC_DRIVE0) -> torch.Tensor:
    """Grad-capable reduced-conductance CPG forward. Returns V trace [B,N,L] in mV.

    Fast Na/K spikes + leak (TRUE per-cell gNa/gK/gL/EL) + a FIXED nominal inward Ca plateau
    + ONE voltage-gated slow-K adaptation z (replaces the truth's calcium-gated termination;
    drops the Ca state variable). NO gap junctions (folded into the fit `drive`). Simplified
    single-gating synapse (no STP, no graded/spike split). Heun integrator at RC_DT.

    gz_scale:[B,1] adaptation-strength knob; drive:[B,1] multiplicative effective-drive knob
    (init 1 => base RC_DRIVE0, keeps cells in the bursting regime so the fit has gradient).
    Scored on the SAME mV readouts as matched (sim_cpg.readouts)."""
    dev = template.gNa.device
    B, N = template.n_circuits, template.n_neurons
    gNa, gK, gL, EL = template.gNa, template.gK, template.gL, template.EL
    chem_mask = template.chem_mask
    steps = int(round(T / dt)); stride = max(int(round(record_stride_ms / dt)), 1)
    gz = gz_base * gz_scale                       # [B,1]
    dr = drive0 * drive                           # [B,1] additive (knob init 0)
    gen = torch.Generator(device="cpu").manual_seed(int(seed) + 31)
    V = (-62.0 + 2.0 * torch.randn(B, N, generator=gen)).to(dev)
    nK = torch.full((B, N), 0.1, device=dev)
    z = torch.full((B, N), 0.1, device=dev)
    s = torch.zeros(B, N, device=dev)             # per-cell presyn gating

    def deriv(V, nK, z, s):
        minf = _sig(V, THM, SM); ninf = _sig(V, THN, SN); mcinf = _sig(V, THMC, SMC)
        INa = gNa * minf.pow(3) * (1.0 - nK) * (V - E_NA)
        IK = gK * nK.pow(4) * (V - E_K)
        ICa = gca * mcinf * (V - E_CA)            # fixed nominal inward plateau (burst drive)
        IL = gL * (V - EL)
        Iz = gz * z * (V - E_K)                   # voltage-gated slow-K adaptation (terminates)
        s_eff = s.unsqueeze(1)                    # [B,post,pre]  (single gating, no STP)
        w = g_chem_mat * chem_mask * s_eff
        Isyn = (w * (V.unsqueeze(2) - E_syn_mat)).sum(dim=2)
        Iin = dr if Iext is None else (dr + Iext)
        dV = (-(INa + IK + ICa + IL + Iz) - Isyn + Iin) / C_M
        dnK = (ninf - nK) / TAU_N
        dz = (_sig(V, RC_THZ, RC_KZ) - z) / tau_z
        ds = (_sig(V, RC_THS, RC_KS) - s) / RC_TAU_S
        return dV, dnK, dz, ds

    rec = []
    for i in range(steps):
        dV1, dn1, dz1, ds1 = deriv(V, nK, z, s)
        Vp = V + dt * dV1
        np_ = (nK + dt * dn1).clamp(0.0, 1.0)
        zp = (z + dt * dz1).clamp(0.0, 1.0)
        sp = (s + dt * ds1).clamp(0.0, 1.0)
        dV2, dn2, dz2, ds2 = deriv(Vp, np_, zp, sp)      # Heun (trapezoidal) corrector
        V = V + 0.5 * dt * (dV1 + dV2)
        nK = (nK + 0.5 * dt * (dn1 + dn2)).clamp(0.0, 1.0)
        z = (z + 0.5 * dt * (dz1 + dz2)).clamp(0.0, 1.0)
        s = (s + 0.5 * dt * (ds1 + ds2)).clamp(0.0, 1.0)
        V = V.clamp(-90.0, 50.0)
        if i % stride == 0:
            rec.append(V)
    return torch.stack(rec, dim=-1)


def _edges_to_syn_mats(template, est_edges, names, edge_pairs):
    """Build (g_chem_mat, E_syn_mat) [B,N,N] from the per-edge estimate, for the RC model."""
    dev = template.g_chem.device
    B, N = template.n_circuits, template.n_neurons
    post = edge_pairs[:, 0].to(dev); pre = edge_pairs[:, 1].to(dev)
    g_mat = torch.zeros(B, N, N, device=dev)
    g_mat[:, post, pre] = est_edges[..., names.index("g_chem")].to(dev)
    g_mat = g_mat * template.chem_mask
    E_mat = template.E_syn.clone()                  # E/I sign known (structural); masked by chem
    E_mat[:, post, pre] = torch.where(template.chem_mask[:, post, pre] > 0,
                                      est_edges[..., names.index("E_syn")].to(dev),
                                      E_mat[:, post, pre])
    return g_mat, E_mat


def rc_readouts(v_trace: torch.Tensor, record_stride_ms: float = 1.0) -> Dict:
    """Score the RC model on the SAME mV-based CPG endpoints as the matched model
    (V is already in mV; standard burst-detection thresholds apply)."""
    traj = {"V": v_trace.detach().cpu(), "record_stride_ms": record_stride_ms,
            "n_circuits": v_trace.shape[0], "n_neurons": v_trace.shape[1]}
    return sim_cpg.readouts(traj)


# ---------------------------------------------------------------------------
# Mode-FIT (gradient reconstruction of unmeasured edges) — budget EQUALIZED
# ---------------------------------------------------------------------------
def _norm_trace(x: torch.Tensor) -> torch.Tensor:
    """z-score each [B,N] cell trace over time (robust to scale/model differences)."""
    mu = x.mean(dim=-1, keepdim=True)
    sd = x.std(dim=-1, keepdim=True) + 1e-4
    return (x - mu) / sd


def _resample(x: torch.Tensor, L: int) -> torch.Tensor:
    """Resample [B,N,Lx] -> [B,N,L] on a common grid (aligns different model timebases)."""
    B, N, Lx = x.shape
    if Lx == L:
        return x
    idx = torch.linspace(0, Lx - 1, L, device=x.device)
    lo = idx.floor().long().clamp(0, Lx - 1); hi = idx.ceil().long().clamp(0, Lx - 1)
    frac = (idx - lo.float()).view(1, 1, L)
    return x[:, :, lo] * (1 - frac) + x[:, :, hi] * frac


def reconstruct(template: "sim_cpg.CPGParams", est_edges: torch.Tensor, measured: Dict,
                names: List[str], edge_pairs: torch.Tensor, model: str, cfg: FitConfig,
                train_target_V: torch.Tensor) -> Tuple[torch.Tensor, Dict]:
    """Produce reconstructed edge params. For Mode-FIT, gradient-descend the UNMEASURED
    g_chem edges to the TRAIN functional target under the chosen forward `model`.

    rev2 FIX #5: n_fit_steps / lr / T_fit / TRAIN target are identical for every strategy.
    Returns (reconstructed est_edges [B,E,P], diag dict incl. fit-sim count).
    """
    dev = template.g_chem.device
    est = est_edges.clone().to(dev)   # GPU-path fix: est_edges comes from the CPU selection path
    gidx = names.index("g_chem")
    revealed = measured["revealed_mask"].to(dev)                 # [B,E]
    B, E, P = est.shape
    diag = {"n_fit_steps": 0, "n_fit_sims": 0, "final_loss": float("nan"), "model": model}
    if cfg.mode == "IMPUTE" or cfg.n_fit_steps <= 0:
        return est, diag

    exists = (template.chem_mask.reshape(B, -1)
              [:, (edge_pairs[:, 0] * template.n_neurons + edge_pairs[:, 1]).to(dev)]).bool()
    # optimize g_chem on edges that EXIST but are UNMEASURED; measured edges fixed.
    free_mask = exists & (~revealed)                            # [B,E]
    g0 = est[..., gidx].clamp_min(1e-4)
    raw = torch.log(torch.expm1(g0).clamp_min(1e-4)).detach().clone()   # softplus-inverse
    raw.requires_grad_(True)
    opt = torch.optim.Adam([raw], lr=cfg.lr)

    L_fit = int(round(cfg.T_fit / cfg.record_stride_ms))
    tgt = _norm_trace(_resample(train_target_V.to(dev), L_fit))
    post = edge_pairs[:, 0].to(dev); pre = edge_pairs[:, 1].to(dev)
    N = template.n_neurons

    # E/I sign (constant, structural) for the mismatched reduced-conductance synapse.
    E_syn_edge = est[..., names.index("E_syn")]
    if model == "mismatched":
        # two global per-circuit knobs the reduced model is allowed to fit (fold gap junctions
        # + the Ca depolarizing window into `drive`; adaptation strength into `gz_scale`).
        gz_scale = torch.ones(B, 1, device=dev).requires_grad_(True)
        drive = torch.ones(B, 1, device=dev).requires_grad_(True)    # mult. drive knob (init 1)
        opt = torch.optim.Adam([raw, gz_scale, drive], lr=cfg.lr)
        E_mat_fixed = template.E_syn.clone()
        E_mat_fixed[:, post, pre] = torch.where(template.chem_mask[:, post, pre] > 0,
                                                E_syn_edge.to(dev), E_mat_fixed[:, post, pre])

    last = float("nan")
    for step in range(cfg.n_fit_steps):
        opt.zero_grad()
        g_free = torch.nn.functional.softplus(raw)             # [B,E] >0
        g_edge = torch.where(free_mask, g_free, g0)            # measured fixed, unmeasured free
        g_mat = torch.zeros(B, N, N, device=dev)
        g_mat[:, post, pre] = g_edge
        g_mat = g_mat * template.chem_mask
        if model == "matched":
            V = cpg_forward_grad(template, g_mat, T=cfg.T_fit, dt=cfg.dt_fit,
                                 record_stride_ms=cfg.record_stride_ms)
        else:
            V = rc_forward(template, g_mat, E_mat_fixed, gz_scale, drive, T=cfg.T_fit,
                           record_stride_ms=cfg.record_stride_ms)
        pred = _norm_trace(_resample(V, L_fit))
        loss = (pred - tgt).pow(2).mean()
        if not torch.isfinite(loss):
            break   # stiff-sim divergence (NaN/inf) -> stop; keep last finite estimate (review fix)
        loss.backward()
        torch.nn.utils.clip_grad_norm_([raw] if model == "matched" else [raw, gz_scale, drive],
                                       cfg.grad_clip)
        opt.step()
        last = float(loss.detach().cpu())
        diag["n_fit_sims"] += 1

    with torch.no_grad():
        g_free = torch.nn.functional.softplus(raw)
        est[..., gidx] = torch.where(free_mask, g_free, g0).detach()
    diag.update(n_fit_steps=cfg.n_fit_steps, final_loss=last)
    if model == "mismatched":
        diag["rc_gz_scale"] = gz_scale.detach().mean().item()
        diag["rc_drive"] = drive.detach().mean().item()
        diag["_rc_gz_vec"] = gz_scale.detach(); diag["_rc_drive_vec"] = drive.detach()
    return est, diag


# ---------------------------------------------------------------------------
# SCORING on held-out TEST
# ---------------------------------------------------------------------------
@torch.no_grad()
def simulate_and_readout(template, est_edges, names, edge_pairs, model, cfg,
                         drive=None, diag: Optional[Dict] = None, seed: int = 0) -> Dict:
    """Simulate the reconstructed circuit on a (TEST) condition and return readouts."""
    dev = template.g_chem.device
    if model == "matched":
        rp = edges_to_cpgparams(template, est_edges, names, edge_pairs)
        tr = sim_cpg.forward(rp, drive=drive, T=cfg.T_score, dt=cfg.dt_score,
                             record_stride_ms=cfg.record_stride_ms, seed=seed)
        return sim_cpg.readouts(tr)
    # mismatched: reduced-conductance CPG (RC)
    B, N = template.n_circuits, template.n_neurons
    g_mat, E_mat = _edges_to_syn_mats(template, est_edges, names, edge_pairs)
    gz = diag.get("_rc_gz_vec") if diag else None
    dr = diag.get("_rc_drive_vec") if diag else None
    if gz is None:
        gz = torch.ones(B, 1, device=dev)
    if dr is None:
        dr = torch.ones(B, 1, device=dev)
    V = rc_forward(template, g_mat, E_mat, gz.to(dev), dr.to(dev), T=cfg.T_score,
                   record_stride_ms=cfg.record_stride_ms, Iext=drive, seed=seed)
    return rc_readouts(V, record_stride_ms=cfg.record_stride_ms)


def _circ(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
    """circular distance on the unit circle (phases in [0,1)), max 0.5."""
    d = (a - b).abs() % 1.0
    return torch.minimum(d, 1.0 - d)


def score_functional(rec_r: Dict, true_r: Dict) -> Dict:
    """Functional accuracy A in [0,1] on CPG endpoints (period/duty/phase/oscillating),
    plus per-endpoint arrays (rev2 FIX #6 multiplicity bookkeeping). Per circuit."""
    to = true_r["oscillating"].cpu().bool(); ro = rec_r["oscillating"].cpu().bool()
    B = to.shape[0]
    per_t = true_r["network_period_ms"].cpu(); per_r = rec_r["network_period_ms"].cpu()
    duty_t = true_r["duty_cycle"].cpu().nanmean(dim=1); duty_r = rec_r["duty_cycle"].cpu().nanmean(dim=1)
    ph_t = true_r["phase_rel_cell0"].cpu(); ph_r = rec_r["phase_rel_cell0"].cpu()

    nan = float("nan")
    s_period = torch.full((B,), nan); s_duty = torch.full((B,), nan)
    s_phase = torch.full((B,), nan); s_osc = torch.zeros(B); A = torch.zeros(B)
    for b in range(B):
        osc = 1.0 if bool(to[b]) == bool(ro[b]) else 0.0
        s_osc[b] = osc
        if bool(to[b]) and bool(ro[b]):
            sp = math.exp(-abs(math.log((float(per_r[b]) + 1e-6) / (float(per_t[b]) + 1e-6))))
            sd = max(0.0, 1.0 - abs(float(duty_r[b]) - float(duty_t[b])))
            ph = (1.0 - (_circ(ph_r[b], ph_t[b]) / 0.5)).nanmean()
            ph = float(ph) if ph == ph else 0.0
            s_period[b], s_duty[b], s_phase[b] = sp, sd, ph
            A[b] = 0.15 * sp + 0.25 * sd + 0.40 * ph + 0.20 * osc
        elif (not bool(to[b])) and (not bool(ro[b])):
            A[b] = osc                                   # both silent: trivially matched non-function
        else:
            s_period[b] = s_duty[b] = s_phase[b] = 0.0
            A[b] = 0.20 * osc                            # one oscillates, other doesn't -> fail
    return {"A": A, "s_period": s_period, "s_duty": s_duty, "s_phase": s_phase,
            "s_osc": s_osc, "A_mean": float(A.mean()),
            "endpoints": {"period": s_period, "duty": s_duty, "phase": s_phase, "osc": s_osc}}


def param_error(est_edges: torch.Tensor, extracted: Dict, names: List[str]) -> Dict:
    """Mean per-connection RELATIVE error of reconstructed g_chem vs theta* (existing edges).
    Reported SEPARATELY from A (H5 functional-vs-parameter dissociation)."""
    gidx = names.index("g_chem")
    true_g = extracted["values"][..., gidx]; est_g = est_edges[..., gidx].cpu()
    exists = extracted["exists"].bool()
    rel = (est_g - true_g).abs() / (true_g.abs() + 1e-3)
    per_circ = torch.where(exists, rel, torch.zeros_like(rel)).sum(1) / exists.sum(1).clamp_min(1)
    return {"param_rel_err_mean": float(per_circ.mean()), "param_rel_err_per_circuit": per_circ}
