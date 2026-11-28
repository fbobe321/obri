"""EXP-WORM / B-INFER (Track B-INFER / A-locomotion -> M4) — GPU-batched parameter
inference of the A3 closed-loop worm to REAL-WORM LOCOMOTION KINEMATICS.

WHAT THIS IS
------------
The A3 closed loop (`closedloop/connectome_ns.py` NS + `body.py` 24-seg viscoelastic
body + `bridge.py` NMJ+proprioception + `run_closed_loop.py`) CLOSES but, under the
nominal [INFERRED]/BlindGuess parameters, does NOT crawl: it buckles (~6.6 body-waves,
dorsoventral co-contraction, traveling-wave-consistency ~0, motor neurons saturated at
a~0.99).  `D2_MISSING_MECHANISMS.md` classified that failure as overwhelmingly
PARAMETER-identifiability (P), fixable by fitting ~6-10 params to locomotion KINEMATICS
on existing published behavioural data, NOT by adding biology and NOT by hard-coding motion.

This module runs exactly that fit, GPU-batched: it evaluates thousands of independent
parameter sets (one worm per batch element, the connectome SHARED) through the SAME A3
dynamics, scores each against the D1 real-worm kinematics, and reports whether ANY set
produces a coordinated forward crawl + the ENSEMBLE of crawling solutions (identifiability).

MODEL = the A3 closed loop, REUSED. Differences from A3, all exposed as fit parameters
(the D2 "3 P-gaps"), NOT new biology:
  Gap1 excitability/operating point : Gl, Vth, kw, gsyn_exc, env_amp (tonic AVB drive)
  Gap2 dorsoventral alternation     : gsyn_inh (GABAergic DD/VD inhibitory gain, SPLIT
                                      from the single A3 gsyn -> B2) + ggap (gsyn/ggap balance)
  Gap3 proprioceptive traveling wave: prop_gain, prop_sign, prop_phase (AP phase offset)
Everything else is IDENTICAL to A3: the measured Cook-2019 connectome (chem counts + gap,
GABA sign-split), the measured NMJ map, the DB/VB+DVA proprioceptive tiling, the body
(ks/kb/kappa_gain/drag), the exponential-Euler NS integrator, Eexc/Einh=+/-30, C=1.
The body (`WormBody`) is imported and reused unchanged. The ONLY structural change to the
NS is the inhibitory-gain split (D2 B2), which A3's own code flags as the 1-parameter
addition needed for alternation.

OBJECTIVE = D1 real-worm locomotion kinematics (NEVER the locked M5 neural eval):
  forward crawl with a SINGLE posterior-propagating traveling wave,
  body-waves ~1-1.5 (wavelength ~0.65 body-length), high traveling-wave consistency,
  dorsoventral ALTERNATION (not co-contraction), desaturated motor output, net forward
  translation.  Hz / mm-s targets (0.30 Hz, 0.137 mm/s) are a single global TIME-unit
  calibration applied AFTER fitting (the model runs in normalized time); the discriminating
  targets are the DIMENSIONLESS shape metrics (wavelength, body-waves, stride BL/cycle,
  traveling-wave consistency, forward direction), which are time-unit-independent.

HONESTY (binding): a crawling parameter set is M4 progress on BEHAVIOUR, NOT a validated
neural reconstruction (M5, separate job). Fitting the engineering model to behaviour does
NOT make the connectome parameters biologically correct. Multiple parameter sets reproduce
the same gait (unidentifiability; carry the ENSEMBLE, not one point).

Deterministic (seeded), checkpointed (per GPU-chunk scores -> gitignored outputs), bounded
budget (fixed sample counts, stated termination). GPU: one device (CUDA_VISIBLE_DEVICES=1).
"""
import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone

import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")

HERE = os.path.dirname(os.path.abspath(__file__))
CLOSEDLOOP = os.path.normpath(os.path.join(HERE, "..", "closedloop"))
DEF_NPZ = os.path.normpath(os.path.join(HERE, "..", "data", "loop_data.npz"))
OUTDIR = os.path.join(HERE, "outputs")
sys.path.insert(0, CLOSEDLOOP)
from body import WormBody  # noqa: E402  (REUSED A3 body, unchanged)

# ------------------------------------------------------------------------- #
# Fixed (NOT fit) constants  -- identical to A3 DEFAULT_PARAMS / body defaults
# ------------------------------------------------------------------------- #
FIXED_NS = dict(C=1.0, El=0.0, Eexc=30.0, Einh=-30.0)
FIXED_BODY = dict(n_seg=24, L0=1.0, ks=60.0, kb=8.0, kappa_gain=0.6,
                  C_par=1.0, C_perp=40.0)

# D1 real-worm crawl targets (dimensionless, time-unit-independent) -------- #
TARGET = dict(
    body_waves=1.5,        # wavelength ~0.65 BL on a 1-BL body  (D1 2.1)
    wavelength_bl=0.65,
    # Hz / mm-s targets recorded for the post-hoc time calibration, not fit directly:
    freq_hz=0.30, speed_mm_s=0.137, speed_bl_s=0.14,
)

# Parameter search box (the D2 3 P-gaps, ~10 params). Normalized A3 units.
PARAM_BOX = dict(
    Gl=(0.02, 0.60),        # leak conductance -> membrane tau = C/Gl   (Gap1)
    gsyn_exc=(0.05, 2.50),  # excitatory chemical conductance scale      (Gap1)
    gsyn_inh=(0.00, 4.00),  # GABAergic (DD/VD) inhibitory gain, SPLIT   (Gap2 B2)
    ggap=(0.00, 1.20),      # gap-junction conductance scale             (Gap2 B3)
    Vth=(-8.0, 20.0),       # graded-release half-activation (op. point) (Gap1)
    kw=(1.0, 15.0),         # graded-release slope                       (Gap1)
    env_amp=(0.0, 15.0),    # tonic AVB forward-command drive            (Gap1)
    prop_gain=(0.0, 15.0),  # proprioceptive feedback gain               (Gap3)
)
# prop_sign in {-1,+1} and prop_phase in [-3,3] segments handled separately.
PROP_PHASE_RANGE = (-3.0, 3.0)


# ------------------------------------------------------------------------- #
# Connectome / bridge tensors (shared across the batch) -- same data as A3
# ------------------------------------------------------------------------- #
def load_shared(npz_path, device, dtype=torch.float32):
    z = np.load(npz_path, allow_pickle=True)
    names = [str(x) for x in z["names"]]
    idx = {n: i for i, n in enumerate(names)}
    N = len(names)
    chem = torch.as_tensor(z["chem"], dtype=dtype, device=device)   # raw counts (A3: no norm)
    gap = torch.as_tensor(z["gap"], dtype=dtype, device=device)
    sign = torch.as_tensor(z["sign"], dtype=dtype, device=device)   # -1 GABA, +1 else
    exc = (sign > 0).to(dtype)[:, None]
    inh = (sign < 0).to(dtype)[:, None]
    Wc_exc = chem * exc      # excitatory presyn rows
    Wc_inh = chem * inh      # inhibitory (GABAergic) presyn rows
    Wg = gap
    deg_g = gap.sum(dim=1)
    nmj_d = torch.as_tensor(z["nmj_dorsal"], dtype=dtype, device=device)   # (N,24)
    nmj_v = torch.as_tensor(z["nmj_ventral"], dtype=dtype, device=device)
    norm_d = nmj_d.sum(dim=0) + 1e-6
    norm_v = nmj_v.sum(dim=0) + 1e-6
    n_rows = int(z["n_rows"])

    def group(prefix):
        g = [n for n in names if n[:len(prefix)] == prefix and n[len(prefix):].isdigit()]
        return sorted(g, key=lambda s: int(s[len(prefix):]))

    def tile(cells, n_seg):
        K = max(len(cells), 1)
        return [min(n_seg - 1, int((k + 0.5) / K * n_seg)) for k in range(len(cells))]

    n_seg = FIXED_BODY["n_seg"]
    db = group("DB"); vb = group("VB")
    db_idx = torch.tensor([idx[n] for n in db], device=device, dtype=torch.long)
    vb_idx = torch.tensor([idx[n] for n in vb], device=device, dtype=torch.long)
    db_seg = torch.tensor(tile(db, n_seg), device=device, dtype=torch.long)
    vb_seg = torch.tensor(tile(vb, n_seg), device=device, dtype=torch.long)
    dva_idx = idx.get("DVA", None)
    env_idx = torch.tensor([idx[c] for c in ("AVBL", "AVBR") if c in idx],
                           device=device, dtype=torch.long)

    return dict(names=names, N=N, Wc_exc=Wc_exc, Wc_inh=Wc_inh, Wg=Wg, deg_g=deg_g,
                nmj_d=nmj_d, nmj_v=nmj_v, norm_d=norm_d, norm_v=norm_v, n_rows=n_rows,
                db_idx=db_idx, vb_idx=vb_idx, db_seg=db_seg, vb_seg=vb_seg,
                dva_idx=dva_idx, env_idx=env_idx, n_seg=n_seg, device=device, dtype=dtype,
                chem_edges=int((chem > 0).sum()), gap_edges=int((gap > 0).sum()),
                gaba=int((sign < 0).sum()))


# ------------------------------------------------------------------------- #
# Parameter sampling (deterministic; CPU generator -> device)
# ------------------------------------------------------------------------- #
def sample_uniform(B, device, seed, box=None):
    box = box or PARAM_BOX
    g = torch.Generator(device="cpu").manual_seed(int(seed))
    P = {}
    for k, (lo, hi) in box.items():
        u = torch.rand(B, 1, generator=g)
        P[k] = (lo + (hi - lo) * u).to(device=device, dtype=torch.float32)
    s = torch.rand(B, 1, generator=g)
    P["prop_sign"] = torch.where(s < 0.5, -1.0, 1.0).to(device=device, dtype=torch.float32)
    lo, hi = PROP_PHASE_RANGE
    ph = lo + (hi - lo) * torch.rand(B, 1, generator=g)
    P["prop_phase"] = ph.to(device=device, dtype=torch.float32)
    return P


def sample_around(centers, B_each, device, seed, frac=0.15):
    """Local refinement: Gaussian neighbourhoods around each center row, clipped to box.
    centers: dict of (M,1) tensors (+prop_sign,prop_phase). Returns B=M*B_each sampled set."""
    g = torch.Generator(device="cpu").manual_seed(int(seed))
    M = centers["Gl"].shape[0]
    P = {}
    for k, (lo, hi) in PARAM_BOX.items():
        c = centers[k].detach().cpu().reshape(M, 1)                       # (M,1)
        sd = frac * (hi - lo)
        noise = torch.randn(M, B_each, generator=g) * sd
        vals = (c + noise).clamp(lo, hi)                                  # (M,B_each)
        P[k] = vals.reshape(-1, 1).to(device=device, dtype=torch.float32)
    # prop_sign: keep center sign but flip 15% to explore
    cs = centers["prop_sign"].detach().cpu().reshape(M, 1).expand(M, B_each).clone()
    flip = torch.rand(M, B_each, generator=g) < 0.15
    cs[flip] = -cs[flip]
    P["prop_sign"] = cs.reshape(-1, 1).to(device=device, dtype=torch.float32)
    lo, hi = PROP_PHASE_RANGE
    cph = centers["prop_phase"].detach().cpu().reshape(M, 1)
    ph = (cph + torch.randn(M, B_each, generator=g) * (frac * (hi - lo))).clamp(lo, hi)
    P["prop_phase"] = ph.reshape(-1, 1).to(device=device, dtype=torch.float32)
    return P


# ------------------------------------------------------------------------- #
# Batched NS exponential-Euler step  (A3 ConnectomeNS._exp_step with the single
# D2 modification: inhibitory gain gsyn_inh split from excitatory gsyn_exc)
# ------------------------------------------------------------------------- #
def ns_exp_step(V, P, S, Iext, dt):
    Eexc, Einh, El, C = FIXED_NS["Eexc"], FIXED_NS["Einh"], FIXED_NS["El"], FIXED_NS["C"]
    a = torch.sigmoid((V - P["Vth"]) / P["kw"])            # (B,N) graded activation
    exc_in = a @ S["Wc_exc"]                                # (B,N)
    inh_in = a @ S["Wc_inh"]
    gtot = (P["Gl"] + P["gsyn_exc"] * exc_in + P["gsyn_inh"] * inh_in
            + P["ggap"] * S["deg_g"])
    I0 = (P["Gl"] * El
          + P["gsyn_exc"] * exc_in * Eexc + P["gsyn_inh"] * inh_in * Einh
          + P["ggap"] * (V @ S["Wg"]) + Iext)
    Veff = I0 / (gtot + 1e-9)
    decay = torch.exp(-(gtot / C) * dt)
    return Veff + (V - Veff) * decay, a


def proprioceptive_Iext(body, P, S):
    """Body curvature -> external current into DB/VB (+DVA), batched, with per-element
    gain, sign and AP phase (segment offset applied by gather)."""
    B = body.B
    N = S["N"]
    seg_c = body.segment_curvature()                       # (B, n_seg)
    n_seg = S["n_seg"]
    Iext = torch.zeros(B, N, device=S["device"], dtype=S["dtype"])
    ph = torch.round(P["prop_phase"]).to(torch.long)        # (B,1)
    # DB (dorsal-sensing, + sign*gain); VB (ventral-sensing, - sign*gain): push-pull
    db_idx_seg = (S["db_seg"][None, :] + ph).clamp(0, n_seg - 1)     # (B, n_db)
    vb_idx_seg = (S["vb_seg"][None, :] + ph).clamp(0, n_seg - 1)
    db_c = torch.gather(seg_c, 1, db_idx_seg)                        # (B, n_db)
    vb_c = torch.gather(seg_c, 1, vb_idx_seg)
    coeff = P["prop_gain"] * P["prop_sign"]                          # (B,1)
    Iext.index_add_(1, S["db_idx"], coeff * db_c)
    Iext.index_add_(1, S["vb_idx"], -(coeff * vb_c))
    if S["dva_idx"] is not None:
        Iext[:, S["dva_idx"]] += (coeff * seg_c.mean(dim=1, keepdim=True)).squeeze(1)
    return Iext


# ------------------------------------------------------------------------- #
# Simulate one GPU batch of B parameter sets; return per-element kinematics
# ------------------------------------------------------------------------- #
def simulate_batch(P, S, duration=40.0, dt=0.01, seed=0, n_rec=120, warm_frac=0.5):
    device, dtype = S["device"], S["dtype"]
    N = S["N"]
    B = P["Gl"].shape[0]
    n_seg = S["n_seg"]
    steps = int(round(duration / dt))
    rec_every = max(1, steps // n_rec)

    # deterministic small initial perturbation (A3 ConnectomeNS: 0.1*randn, seeded).
    # SHARED across the batch (one noise vector broadcast) so outcomes differ ONLY by the
    # sampled params -> a clean parameter sweep, and batched == serial exactly.
    g = torch.Generator(device="cpu").manual_seed(int(seed))
    V = (0.1 * torch.randn(1, N, generator=g)).to(device=device, dtype=dtype).expand(B, N).clone()

    body = WormBody(n_seg=n_seg, B=B, device=device, dtype=dtype,
                    L0=FIXED_BODY["L0"], ks=FIXED_BODY["ks"], kb=FIXED_BODY["kb"],
                    kappa_gain=FIXED_BODY["kappa_gain"],
                    C_par=FIXED_BODY["C_par"], C_perp=FIXED_BODY["C_perp"], seed=seed)

    Ienv = torch.zeros(B, N, device=device, dtype=dtype)
    Ienv.index_add_(1, S["env_idx"],
                    P["env_amp"].expand(B, S["env_idx"].numel()))

    rec_curv, rec_dmv, rec_com, rec_amean, rec_sat = [], [], [], [], []
    for s in range(steps):
        prop_I = proprioceptive_Iext(body, P, S)
        V, a = ns_exp_step(V, P, S, Ienv + prop_I, dt)
        A_D = ((a @ S["nmj_d"]) / S["norm_d"]).clamp(0, 1)   # (B, n_rows)
        A_V = ((a @ S["nmj_v"]) / S["norm_v"]).clamp(0, 1)
        body.set_muscle_activation(A_D, A_V)
        body.step(dt)
        if s % rec_every == 0 or s == steps - 1:
            with torch.no_grad():
                rec_curv.append(body.curvature().detach())            # (B, n_seg-1)
                rec_dmv.append((A_D - A_V).mean(dim=1).detach())      # (B,) drive amplitude
                rec_com.append(body.com().detach())                   # (B,2)
                rec_amean.append(a.mean(dim=1).detach())              # (B,)
                rec_sat.append((a > 0.95).to(dtype).mean(dim=1).detach())  # (B,) saturation

    curv = torch.stack(rec_curv, dim=0)       # (T,B,seg-1)
    dmv = torch.stack(rec_dmv, dim=0)         # (T,B)
    com = torch.stack(rec_com, dim=0)         # (T,B,2)
    amean = torch.stack(rec_amean, dim=0)     # (T,B)
    sat = torch.stack(rec_sat, dim=0)         # (T,B)
    T = curv.shape[0]
    w = int(T * warm_frac)                    # discard transient

    return _kinematics(curv[w:], dmv[w:], com[w:], amean[w:], sat[w:], S, duration, warm_frac)


def _kinematics(curv, dmv, com, amean, sat, S, duration, warm_frac):
    """Per-element kinematics from the late (post-transient) recorded window.
    curv:(T,B,seg-1) com:(T,B,2) dmv/amean/sat:(T,B). Returns dict of (B,) numpy + scores."""
    T, B, Sm1 = curv.shape
    dur_late = duration * (1.0 - warm_frac)

    # --- net translation (BL): body length = n_seg*L0 = 24 units = 1 BL ---------
    body_len = S["n_seg"] * FIXED_BODY["L0"]
    disp = com[-1] - com[0]                                  # (B,2)
    net_bl = torch.linalg.norm(disp, dim=1) / body_len       # (B,)
    # forward = head (node0, -x end) leads -> movement toward -x is forward
    fwd_bl = (-disp[:, 0]) / body_len                         # (B,) signed forward progress

    # --- spatial body-waves: sign changes of curvature along body / 2 -----------
    sgn = torch.sign(curv)                                   # (T,B,seg-1)
    chg = (sgn[:, :, 1:] * sgn[:, :, :-1] < 0).to(curv.dtype).sum(dim=2)   # (T,B)
    body_waves = (chg.mean(dim=0) / 2.0)                     # (B,)
    wavelength_bl = 1.0 / body_waves.clamp(min=1e-3)         # body is 1 BL

    curv_rms_late = torch.sqrt((curv ** 2).mean(dim=(0, 2)))  # (B,)

    # --- dorsoventral alternation / co-contraction ------------------------------
    dmv_amp = dmv.std(dim=0)                                 # (B,) temporal swing of drive
    dmv_absmean = dmv.abs().mean(dim=0)
    sat_frac = sat.mean(dim=0)                               # (B,) fraction saturated
    act_mean = amean.mean(dim=0)                             # (B,)

    # --- temporal undulation frequency (midbody curvature zero-crossings) -------
    mid = Sm1 // 2
    mc = curv[:, :, mid] - curv[:, :, mid].mean(dim=0, keepdim=True)   # (T,B) detrended
    zc = (torch.sign(mc[1:]) * torch.sign(mc[:-1]) < 0).to(curv.dtype).sum(dim=0)  # (B,)
    undul_freq = zc / 2.0 / max(dur_late, 1e-6)             # (B,) cycles / time-unit
    stride_bl = fwd_bl / zc.clamp(min=1).mul(0.5).clamp(min=1e-3)  # BL per undul cycle

    # --- traveling-wave lag + consistency (batched; per adjacent-frame best lag) -
    tw_lag, tw_cons = _traveling_wave_batched(curv)          # (B,),(B,)

    # ---- "live" gate: real undulatory activity (NOT a dead/silent or saturated net) ----
    # A silent network trivially has sat_frac=0 and curv~0; it must be EXCLUDED, else the
    # score has a degenerate optimum at "dead worm". Require real, bounded undulation.
    live = ((act_mean > 0.02) & (act_mean < 0.98) & (sat_frac < 0.6)
            & (curv_rms_late > 0.08) & (curv_rms_late < 0.9) & (dmv_amp > 0.01))

    # ---- crawl criterion: coordinated traveling-wave crawl (FORWARD = posterior-prop).
    # (Direction reported separately; backward crawls are flagged, not counted as the target.)
    coordinated = (live & (body_waves >= 0.8) & (body_waves <= 2.6)
                   & (tw_cons > 0.5) & (tw_lag.abs() >= 0.3) & (net_bl.abs() > 0.03))
    crawl = coordinated & (fwd_bl > 0.03) & (tw_lag < 0)   # forward, posterior-propagating

    # ---- composite score (higher = closer to a coordinated crawl), ACTIVITY-GATED so a
    # dead network cannot win. Coordination terms are DIRECTION-AGNOSTIC (reward a coherent
    # travelling wave of EITHER sign); forward gets an extra bonus. ---------------------
    livef = live.to(curv.dtype)
    coord = (2.0 * tw_cons                                   # wave coherence (the hard part)
             + 1.0 * torch.clamp(tw_lag.abs(), 0, 3.0)       # real travel (not standing)
             - 1.2 * (body_waves - TARGET["body_waves"]).abs()  # ~1.5 waves, not buckling
             + 2.0 * torch.clamp(dmv_amp, 0, 0.5)            # dorsoventral alternation
             + 1.0 * torch.clamp(net_bl.abs(), 0, 1.0))      # translation (either dir)
    fwd_bonus = 1.5 * torch.clamp(fwd_bl, 0, 1.0) * (tw_lag < 0).to(curv.dtype)
    dead_penalty = -2.0 * (1.0 - livef)                      # push search away from silence
    score = livef * (coord + fwd_bonus) + dead_penalty
    score = torch.where(torch.isfinite(score), score, torch.full_like(score, -1e3))

    out = dict(net_bl=net_bl, fwd_bl=fwd_bl, body_waves=body_waves,
               wavelength_bl=wavelength_bl, curv_rms_late=curv_rms_late,
               dmv_amp=dmv_amp, dmv_absmean=dmv_absmean, sat_frac=sat_frac,
               act_mean=act_mean, undul_freq=undul_freq, stride_bl=stride_bl,
               tw_lag=tw_lag, tw_cons=tw_cons, crawl=crawl.to(curv.dtype), score=score)
    return {k: v.detach().cpu().numpy() for k, v in out.items()}


def _traveling_wave_batched(curv):
    """curv:(T,B,S). For each adjacent time pair find spatial lag maximizing correlation
    of successive curvature profiles; return mean lag (segments) and consistency |mean sign|.
    Negative lag = pattern advances toward higher index over time = posterior-propagating."""
    T, B, Sdim = curv.shape
    if T < 3 or Sdim < 4:
        z = torch.zeros(B, device=curv.device)
        return z, z
    a = curv[:-1]                                   # (T-1,B,S)
    b = curv[1:]
    a = a - a.mean(dim=2, keepdim=True)
    b = b - b.mean(dim=2, keepdim=True)
    an = a.norm(dim=2)                              # (T-1,B)
    max_lag = max(1, Sdim // 3)
    best_c = torch.full((T - 1, B), -2.0, device=curv.device)
    best_l = torch.zeros((T - 1, B), device=curv.device)
    for L in range(-max_lag, max_lag + 1):
        bs = torch.roll(b, shifts=L, dims=2)
        c = (a * bs).sum(dim=2) / (an * bs.norm(dim=2) + 1e-9)   # (T-1,B)
        upd = c > best_c
        best_c = torch.where(upd, c, best_c)
        best_l = torch.where(upd, torch.full_like(best_l, float(L)), best_l)
    valid = an > 1e-6
    cnt = valid.to(curv.dtype).sum(dim=0).clamp(min=1)
    mean_lag = (best_l * valid).sum(dim=0) / cnt
    consistency = (torch.sign(best_l) * valid).sum(dim=0).abs() / cnt
    return mean_lag, consistency


# ------------------------------------------------------------------------- #
# Correctness: batched == serial (two elements run alone must match the batch)
# ------------------------------------------------------------------------- #
def correctness_check(S, device, duration=8.0, dt=0.01, seed=0, B=4):
    """Batched == serial. Because the initial perturbation is SHARED across the batch and
    all couplings broadcast per element, running an element alone must reproduce its batch
    row. Asserted on CONTINUOUS metrics (float32 GEMM/autograd reorder only); the integer
    sign-count metric body_waves is reported separately (it flips on near-zero curvature
    crossings under float reorder -- a property of the discrete metric, not of batching)."""
    P = sample_uniform(B, device, seed)
    batched = simulate_batch(P, S, duration=duration, dt=dt, seed=seed, n_rec=40)
    cont = 0.0
    disc = 0.0
    for b in range(B):
        p1 = {k: v[b:b + 1] for k, v in P.items()}
        one = simulate_batch(p1, S, duration=duration, dt=dt, seed=seed, n_rec=40)
        for key in ("net_bl", "fwd_bl", "curv_rms_late", "dmv_amp", "act_mean", "sat_frac"):
            cont = max(cont, abs(float(batched[key][b]) - float(one[key][0])))
        disc = max(disc, abs(float(batched["body_waves"][b]) - float(one["body_waves"][0])))
    return cont, disc


# ------------------------------------------------------------------------- #
# Bounded staged search
# ------------------------------------------------------------------------- #
def _stack_params(P):
    keys = list(PARAM_BOX.keys()) + ["prop_sign", "prop_phase"]
    return keys, np.concatenate([P[k].detach().cpu().numpy() for k in keys], axis=1)


def _params_from_rows(rows, keys, device):
    P = {}
    for j, k in enumerate(keys):
        P[k] = torch.as_tensor(rows[:, j:j + 1], dtype=torch.float32, device=device)
    return P


def run_search(args):
    device = args.device
    if device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested but torch.cuda.is_available() is False")
    os.makedirs(OUTDIR, exist_ok=True)
    S = load_shared(args.npz, device)
    keys = list(PARAM_BOX.keys()) + ["prop_sign", "prop_phase"]

    t_start = time.perf_counter()
    all_rows = []        # (param-row, metrics...) accumulated across stages
    metric_names = ["net_bl", "fwd_bl", "body_waves", "wavelength_bl", "curv_rms_late",
                    "dmv_amp", "sat_frac", "act_mean", "undul_freq", "stride_bl",
                    "tw_lag", "tw_cons", "crawl", "score"]

    def eval_set(P, stage, seed):
        B = P["Gl"].shape[0]
        chunk = args.chunk
        kd, rows = _stack_params(P)
        metrics = {m: np.empty(B, dtype=np.float32) for m in metric_names}
        for i in range(0, B, chunk):
            Pc = {k: v[i:i + chunk] for k, v in P.items()}
            res = simulate_batch(Pc, S, duration=args.duration, dt=args.dt,
                                 seed=seed, n_rec=args.n_rec)
            for m in metric_names:
                metrics[m][i:i + res[m].shape[0]] = res[m]
            if device == "cuda":
                torch.cuda.synchronize()
            print(f"  [stage {stage}] {i + Pc['Gl'].shape[0]}/{B} "
                  f"crawlers_so_far={int(metrics['crawl'][:i + chunk].sum())} "
                  f"best_score={np.nanmax(metrics['score'][:i + chunk]):.3f}", flush=True)
            # checkpoint partial
            np.savez(os.path.join(OUTDIR, f"crawlfit_stage{stage}_partial.npz"),
                     keys=np.array(kd), rows=rows[:i + chunk],
                     **{m: metrics[m][:i + chunk] for m in metric_names})
        block = np.concatenate([rows, np.stack([metrics[m] for m in metric_names], axis=1)],
                               axis=1)
        return block, metrics

    # ---- Stage A: uniform random over the box (optionally narrowed to the live regime) ----
    box = dict(PARAM_BOX)
    if getattr(args, "live_regime", False):
        # narrowed to the empirically-live (desaturated, undulating) regime found in the
        # full-box census: high Vth + low kw desaturate; nonzero drive/feedback.
        box["Vth"] = (8.0, 20.0)
        box["kw"] = (1.0, 4.5)
        box["env_amp"] = (1.0, 12.0)
        box["prop_gain"] = (1.0, 15.0)
    PA = sample_uniform(args.n_stage_a, device, seed=args.seed, box=box)
    blockA, mA = eval_set(PA, "A", seed=args.seed)
    all_rows.append(blockA)

    # ---- Stage B: refine around top crawlers (or top-by-score if none crawl) ----
    def top_centers(block, metrics, M):
        sc = metrics["score"].copy()
        cr = metrics["crawl"]
        # prefer crawlers; rank within by score
        order = np.lexsort((sc, cr))[::-1]      # crawl desc, then score desc
        sel = order[:M]
        rows = block[sel, :len(keys)]
        return _params_from_rows(rows, keys, device), sel

    cB, _ = top_centers(blockA, mA, args.topk)
    PB = sample_around(cB, args.b_each, device, seed=args.seed + 1, frac=0.15)
    blockB, mB = eval_set(PB, "B", seed=args.seed)
    all_rows.append(blockB)

    # ---- Stage C: tighter refine around best-so-far ----
    allblock = np.concatenate(all_rows, axis=0)
    allmetrics = {m: allblock[:, len(keys) + i] for i, m in enumerate(metric_names)}
    cC, _ = top_centers(allblock, allmetrics, args.topk)
    PC = sample_around(cC, args.b_each, device, seed=args.seed + 2, frac=0.06)
    blockC, mC = eval_set(PC, "C", seed=args.seed)
    all_rows.append(blockC)

    wall = time.perf_counter() - t_start
    allblock = np.concatenate(all_rows, axis=0)
    allmetrics = {m: allblock[:, len(keys) + i] for i, m in enumerate(metric_names)}
    total = allblock.shape[0]
    crawl_mask = allmetrics["crawl"] > 0.5
    n_crawl = int(crawl_mask.sum())

    # best + ensemble
    order = np.argsort(allmetrics["score"])[::-1]
    best_i = int(order[0])

    def row_report(i):
        d = {k: float(allblock[i, j]) for j, k in enumerate(keys)}
        d_m = {m: float(allblock[i, len(keys) + j]) for j, m in enumerate(metric_names)}
        return dict(params=d, kinematics=d_m)

    ensemble_idx = np.where(crawl_mask)[0]
    ens_order = ensemble_idx[np.argsort(allmetrics["score"][ensemble_idx])[::-1]] \
        if n_crawl else np.array([], dtype=int)

    def summ_stat(name, idx):
        v = allmetrics[name][idx]
        return dict(mean=float(np.mean(v)), std=float(np.std(v)),
                    min=float(np.min(v)), max=float(np.max(v))) if v.size else None

    ensemble_summary = None
    param_spread = None
    if n_crawl:
        ensemble_summary = {m: summ_stat(m, ensemble_idx)
                            for m in ["fwd_bl", "net_bl", "body_waves", "wavelength_bl",
                                      "tw_lag", "tw_cons", "dmv_amp", "sat_frac",
                                      "undul_freq", "stride_bl"]}
        param_spread = {k: dict(mean=float(np.mean(allblock[ensemble_idx, j])),
                                std=float(np.std(allblock[ensemble_idx, j])),
                                min=float(np.min(allblock[ensemble_idx, j])),
                                max=float(np.max(allblock[ensemble_idx, j])))
                        for j, k in enumerate(keys)}

    report = dict(
        schema="obri.exp-worm.binfer.crawlfit/1",
        experiment="EXP-WORM/B-INFER",
        timestamp=datetime.now(timezone.utc).isoformat(),
        host=platform.node(), device=device,
        device_name=(torch.cuda.get_device_name(0) if device == "cuda" else "cpu"),
        torch=torch.__version__,
        connectome=dict(source="Cook2019_Herm", N=S["N"], chem_edges=S["chem_edges"],
                        gap_edges=S["gap_edges"], gaba=S["gaba"],
                        model="A3 closed loop (REUSED) + D2 gsyn_inh split; params fit per-element"),
        objective="D1 real-worm locomotion kinematics (NEVER the locked M5 neural eval)",
        targets=TARGET,
        search=dict(param_box={k: list(v) for k, v in box.items()},
                    live_regime=bool(getattr(args, "live_regime", False)),
                    prop_phase_range=list(PROP_PHASE_RANGE),
                    n_stage_a=args.n_stage_a, topk=args.topk, b_each=args.b_each,
                    total_evaluations=total, duration=args.duration, dt=args.dt,
                    seed=args.seed, termination="fixed 3-stage budget (A uniform, B/C refine)"),
        timing=dict(wall_s=wall, evals_per_s=total / wall),
        result=dict(n_crawlers=n_crawl, crawl_fraction=n_crawl / total,
                    best=row_report(best_i),
                    ensemble_size=n_crawl,
                    ensemble_kinematics_summary=ensemble_summary,
                    ensemble_param_spread=param_spread,
                    verdict=("CRAWL FOUND" if n_crawl else "NO CRAWL (honest negative)")),
    )
    # persist full ensemble + all scores (gitignored)
    np.savez(os.path.join(OUTDIR, "crawlfit_all.npz"),
             keys=np.array(keys), block=allblock, metric_names=np.array(metric_names))
    if n_crawl:
        np.savez(os.path.join(OUTDIR, "crawlfit_ensemble.npz"),
                 keys=np.array(keys), rows=allblock[ens_order, :len(keys)],
                 **{m: allblock[ens_order, len(keys) + j] for j, m in enumerate(metric_names)})
    with open(os.path.join(OUTDIR, "crawlfit_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report["result"], indent=2))
    print(f"[crawlfit] total_evals={total} crawlers={n_crawl} wall={wall:.1f}s "
          f"-> {OUTDIR}/crawlfit_report.json")
    return report


def build_argparser():
    p = argparse.ArgumentParser(description="EXP-WORM B-INFER GPU crawl parameter fit")
    p.add_argument("--npz", default=DEF_NPZ)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    p.add_argument("--duration", type=float, default=40.0)
    p.add_argument("--dt", type=float, default=0.01)
    p.add_argument("--n-rec", type=int, default=120, dest="n_rec")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--chunk", type=int, default=4096, help="GPU batch chunk size")
    p.add_argument("--n-stage-a", type=int, default=20000, dest="n_stage_a")
    p.add_argument("--topk", type=int, default=48)
    p.add_argument("--b-each", type=int, default=160, dest="b_each")
    p.add_argument("--correctness", action="store_true")
    p.add_argument("--live-regime", action="store_true", dest="live_regime",
                   help="narrow Stage-A sampling to the desaturated/undulating regime")
    return p


if __name__ == "__main__":
    args = build_argparser().parse_args()
    if args.correctness:
        dev = args.device if (args.device == "cpu" or torch.cuda.is_available()) else "cpu"
        S = load_shared(args.npz, dev)
        cont, disc = correctness_check(S, dev, seed=args.seed)
        print(json.dumps(dict(continuous_max_abs_diff=cont, bodywaves_abs_diff=disc,
                              device=dev, N=S["N"], pass_=bool(cont < 5e-3))))
    else:
        run_search(args)
