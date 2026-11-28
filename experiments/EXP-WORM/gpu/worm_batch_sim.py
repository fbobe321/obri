"""EXP-WORM / C-GPU — batched, connectome-constrained GRADED-POTENTIAL C. elegans
forward-simulator (deterministic, device-agnostic, checkpointable).

WHY GRADED, NOT SPIKING: C. elegans neurons are largely non-spiking; the field-standard
single-neuron model (Wicks, Roberts & Rankin 1996; Kunert, Shlizerman & Kutz 2014;
Kato 2015) is a leaky single-compartment membrane with GRADED chemical synapses
(sigmoidal transmitter release vs presynaptic voltage) plus linear electrical gap
junctions. We integrate that model with a fixed-dt solver (Euler or Heun), VECTORIZED
over a batch B of INDEPENDENT parameter sets (one worm per batch element). The connectome
(chem + gap mask, exc/inh signs) is SHARED across the batch; conductances, time-constants
and the synaptic threshold are sampled PER batch element. This is the unit of work GPU
batching accelerates: many independent worms, one kernel.

Dynamics (per neuron i, normalized units; rest ~ 0):
  C dV_i/dt = -Gl*(V_i - El) + Isyn_i + Igap_i + Iext_i
  a_j       = sigmoid((V_j - Vth)/kw)                      # presyn graded activation
  Isyn_i    = gsyn * [ (a @ Wc_exc)_i (Eexc - V_i) + (a @ Wc_inh)_i (Einh - V_i) ]
  Igap_i    = ggap * [ (V @ Wg)_i - V_i * deg_g_i ]        # sum_j Wg_ij (V_j - V_i)

Wc_exc / Wc_inh are the chemical synapse-count matrix [pre,post] split by presynaptic
sign (GABA -> inhibitory). Wg is the symmetric gap matrix. All per-element parameters
broadcast as (B,1); all couplings are (B,N)@(N,N) matmuls -> GPU-friendly dense GEMMs at
N~302. Units are NORMALIZED (dimensionless membrane model), documented as such; this is a
throughput/identifiability harness, NOT a calibrated biophysical fit.

HONESTY: a working batched sim is engineering capability, NOT biological validation.
The connectome is Cook 2019 (generic cross-individual reference). Reversal potentials and
conductance priors are nominal. No claim of recovered wiring / memory / single-synapse
weights. Correctness here means "batched == serial" (numerical), not "matches biology".

Public API:
  load_connectome(path|None, n_synth, seed)         -> dict of torch tensors + meta
  sample_params(B, device, seed, ranges)            -> dict of (B,1) param tensors
  simulate(conn, params, cfg, device, seed, ...)    -> dict of per-element metrics (B,...)
  run(args)                                          -> registry-style JSON on disk

CLI:
  python worm_batch_sim.py --connectome outputs/cook_herm.npz --batch 1000 \
      --duration 1000 --dt 0.5 --device cuda --seed 0 --out outputs/run.json
"""
import argparse
import json
import os
import platform
import time
from datetime import datetime, timezone

import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")


# --------------------------------------------------------------------------- #
# Connectome
# --------------------------------------------------------------------------- #
def load_connectome(path=None, n_synth=300, seed=0):
    """Load the real Cook mask from .npz, or build a flagged synthetic sparse mask.

    Returns dict: names(list), N, chem(N,N), gap(N,N), sign(N,), synthetic(bool).
    Matrices are float32 numpy; indexed [pre, post]. Gap is symmetric.
    """
    if path and os.path.exists(path):
        z = np.load(path, allow_pickle=True)
        names = list(z["names"])
        chem = z["chem"].astype(np.float32)
        gap = z["gap"].astype(np.float32)
        sign = z["sign"].astype(np.float32)
        return dict(names=names, N=len(names), chem=chem, gap=gap, sign=sign,
                    synthetic=False, source="Cook2019_Herm")
    # [SYNTHETIC-MASK] realistic sparse random connectome fallback (flagged).
    rng = np.random.default_rng(seed)
    N = n_synth
    p_chem, p_gap = 0.04, 0.02  # ~ Cook sparsity (chem ~3700/302^2, gap ~2200/302^2)
    chem = (rng.random((N, N)) < p_chem).astype(np.float32)
    chem *= rng.integers(1, 12, size=(N, N)).astype(np.float32)
    np.fill_diagonal(chem, 0.0)
    gmask = (rng.random((N, N)) < p_gap).astype(np.float32)
    gap = np.triu(gmask, 1) * rng.integers(1, 8, size=(N, N)).astype(np.float32)
    gap = np.maximum(gap, gap.T)
    sign = np.where(rng.random(N) < 0.17, -1.0, 1.0).astype(np.float32)  # ~17% GABA
    names = [f"SYN{i:03d}" for i in range(N)]
    return dict(names=names, N=N, chem=chem, gap=gap, sign=sign,
                synthetic=True, source="[SYNTHETIC-MASK]")


def connectome_to_torch(conn, device, dtype=torch.float32):
    """Precompute exc/inh split chem matrices, gap, gap degree as torch tensors.

    Synapse COUNTS are normalized to bounded total conductance so the fixed-dt solver
    is stable: chem is divided by the max total incoming synapse count (so a@Wc <= ~1
    for activation a in [0,1]); gap by the max gap degree. Normalization is a fixed,
    deterministic, connectome-derived scalar (NOT a free tuned parameter); per-worm
    conductance scales gsyn/ggap remain the sampled parameters.
    """
    chem = torch.as_tensor(conn["chem"], dtype=dtype, device=device)
    gap = torch.as_tensor(conn["gap"], dtype=dtype, device=device)
    sign = torch.as_tensor(conn["sign"], dtype=dtype, device=device)  # (N,)
    chem_scale = float(chem.sum(dim=0).max().clamp(min=1.0))  # max total incoming count
    chem = chem / chem_scale
    exc = (sign > 0).to(dtype)[:, None]  # (N,1) presyn is excitatory
    inh = (sign < 0).to(dtype)[:, None]
    Wc_exc = chem * exc  # zero out inhibitory presyn rows
    Wc_inh = chem * inh
    deg_g_raw = gap.sum(dim=1)
    gap_scale = float(deg_g_raw.max().clamp(min=1.0))
    gap = gap / gap_scale
    deg_g = gap.sum(dim=1)  # (N,) normalized
    return dict(Wc_exc=Wc_exc, Wc_inh=Wc_inh, Wg=gap, deg_g=deg_g, N=conn["N"],
                chem_scale=chem_scale, gap_scale=gap_scale)


# --------------------------------------------------------------------------- #
# Parameters (sampled per batch element)
# --------------------------------------------------------------------------- #
DEFAULT_RANGES = dict(
    Gl=(0.05, 0.30),    # leak conductance -> membrane time const tau = C/Gl
    gsyn=(0.20, 1.50),  # chemical conductance scale
    ggap=(0.05, 0.80),  # gap-junction conductance scale
    Vth=(-0.3, 0.3),    # graded release half-activation (normalized, rest=0)
)
# Fixed membrane constants (normalized units; rest ~ 0, reversals +/-1, V stays bounded).
FIXED = dict(C=1.0, El=0.0, Eexc=1.0, Einh=-1.0, kw=0.25)


def sample_params(B, device, seed=0, ranges=None):
    """Sample B independent parameter sets. Returns dict of (B,1) tensors."""
    ranges = ranges or DEFAULT_RANGES
    g = torch.Generator(device="cpu").manual_seed(int(seed))
    out = {}
    for k, (lo, hi) in ranges.items():
        u = torch.rand(B, 1, generator=g)  # CPU gen for cross-device determinism
        out[k] = (lo + (hi - lo) * u).to(device=device, dtype=torch.float32)
    return out


# --------------------------------------------------------------------------- #
# Simulation
# --------------------------------------------------------------------------- #
def _deriv(V, W, P, F, Iext):
    """dV/dt for the whole batch. V:(B,N). Returns (B,N)."""
    a = torch.sigmoid((V - P["Vth"]) / F["kw"])            # (B,N) presyn activation
    exc_in = a @ W["Wc_exc"]                                # (B,N)
    inh_in = a @ W["Wc_inh"]
    Isyn = P["gsyn"] * (exc_in * (F["Eexc"] - V) + inh_in * (F["Einh"] - V))
    Igap = P["ggap"] * ((V @ W["Wg"]) - V * W["deg_g"])     # sum_j Wg_ij (Vj - Vi)
    Ileak = -P["Gl"] * (V - F["El"])
    return (Ileak + Isyn + Igap + Iext) / F["C"]


def simulate(W, params, duration=1000.0, dt=0.5, method="heun", device="cpu",
             seed=0, stim_frac=0.15, stim_amp=0.5, record_tail=0.5,
             V0=None, checkpoint=None):
    """Integrate the batched graded model.

    W: connectome_to_torch output. params: sample_params output (B,1 tensors).
    Returns dict of per-element metrics (each (B,) numpy) + summary scalars.
    Correctness: because W is shared and params broadcast per element, batched == serial.
    """
    N = W["N"]
    B = params["Gl"].shape[0]
    steps = int(round(duration / dt))
    F = FIXED

    # Deterministic external stimulus to a fixed neuron subset, SHARED across the batch
    # (same input vector for every worm; worms differ only by their sampled params, so
    # batched == serial exactly, and the run is a clean parameter sweep). Independent of B.
    g = torch.Generator(device="cpu").manual_seed(int(seed) + 12345)
    stim_mask = (torch.rand(1, N, generator=g) < stim_frac).to(torch.float32)
    Iext = (stim_amp * stim_mask).to(device=device, dtype=torch.float32)  # (1,N) broadcast

    if V0 is None:
        V = torch.zeros(B, N, device=device, dtype=torch.float32)
        start = 0
        acc = torch.zeros(B, N, device=device, dtype=torch.float32)
        acc_n = 0
    else:
        V = V0["V"].to(device)
        start = int(V0["step"])
        acc = V0["acc"].to(device)
        acc_n = int(V0["acc_n"])

    tail_start = int(steps * (1.0 - record_tail))
    for t in range(start, steps):
        if method == "euler":
            V = V + dt * _deriv(V, W, params, F, Iext)
        else:  # heun (predictor-corrector; 2nd order)
            k1 = _deriv(V, W, params, F, Iext)
            Vp = V + dt * k1
            k2 = _deriv(Vp, W, params, F, Iext)
            V = V + 0.5 * dt * (k1 + k2)
        if t >= tail_start:
            acc = acc + V
            acc_n += 1
        if checkpoint and checkpoint.get("every") and (t + 1) % checkpoint["every"] == 0:
            _save_ckpt(checkpoint["path"], V, t + 1, acc, acc_n)

    Vmean = acc / max(acc_n, 1)                                  # (B,N) tail-mean V
    a_final = torch.sigmoid((V - params["Vth"]) / F["kw"])       # (B,N)
    dV = _deriv(V, W, params, F, Iext)                            # (B,N) end-of-run rate
    metrics = dict(
        mean_V=Vmean.mean(dim=1),                 # (B,) mean tail potential
        dynrange_V=Vmean.std(dim=1),              # (B,) across-neuron dispersion
        mean_activation=a_final.mean(dim=1),      # (B,) mean graded output
        frac_active=(a_final > 0.5).to(torch.float32).mean(dim=1),  # (B,)
        settle=dV.abs().mean(dim=1),              # (B,) mean |dV/dt| at end (0 => settled)
        final_Vnorm=V.norm(dim=1),                # (B,)
    )
    out = {k: v.detach().cpu().numpy() for k, v in metrics.items()}
    out["_B"] = B
    out["_N"] = N
    out["_steps"] = steps
    out["_V_final"] = V.detach().cpu().numpy() if B <= 4 else None  # for correctness only
    return out


def _save_ckpt(path, V, step, acc, acc_n):
    torch.save(dict(V=V.cpu(), step=step, acc=acc.cpu(), acc_n=acc_n), path)


def load_ckpt(path):
    d = torch.load(path, map_location="cpu")
    return d


# --------------------------------------------------------------------------- #
# Correctness: batched == serial
# --------------------------------------------------------------------------- #
def correctness_check(conn, device="cpu", B=6, duration=200.0, dt=0.5, seed=0):
    """Run B params batched, then each element alone; report max abs metric diff."""
    W = connectome_to_torch(conn, device)
    params = sample_params(B, device, seed=seed)
    batched = simulate(W, params, duration=duration, dt=dt, device=device, seed=seed)
    max_diff = 0.0
    for b in range(B):
        p1 = {k: v[b:b + 1] for k, v in params.items()}
        single = simulate(W, p1, duration=duration, dt=dt, device=device, seed=seed)
        for key in ("mean_V", "dynrange_V", "mean_activation", "final_Vnorm"):
            d = abs(float(batched[key][b]) - float(single[key][0]))
            max_diff = max(max_diff, d)
    return max_diff


# --------------------------------------------------------------------------- #
# Runner (registry-style JSON)
# --------------------------------------------------------------------------- #
def _git_rev():
    try:
        import subprocess
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=os.path.dirname(os.path.abspath(__file__)),
            stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return None


def run(args):
    device = args.device
    if device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested but torch.cuda.is_available() is False")
    conn = load_connectome(args.connectome, n_synth=args.n_synth, seed=args.seed)
    W = connectome_to_torch(conn, device)
    params = sample_params(args.batch, device, seed=args.seed)

    if device == "cuda":
        torch.cuda.synchronize()
    t0 = time.perf_counter()
    res = simulate(W, params, duration=args.duration, dt=args.dt, method=args.method,
                   device=device, seed=args.seed,
                   checkpoint=(dict(path=args.checkpoint, every=args.ckpt_every)
                               if args.checkpoint else None))
    if device == "cuda":
        torch.cuda.synchronize()
    wall = time.perf_counter() - t0

    gpu_mem_mb = None
    if device == "cuda":
        gpu_mem_mb = torch.cuda.max_memory_allocated() / 2**20

    # per-element metrics summarized (full arrays optional, gitignored outputs)
    summ = {k: dict(mean=float(np.mean(v)), std=float(np.std(v)),
                    min=float(np.min(v)), max=float(np.max(v)))
            for k, v in res.items()
            if isinstance(v, np.ndarray) and v.ndim == 1}

    out = dict(
        schema="obri.exp-worm.gpu.batchsim/1",
        experiment="EXP-WORM/C-GPU",
        timestamp=datetime.now(timezone.utc).isoformat(),
        git_rev=_git_rev(),
        host=platform.node(),
        device=device,
        device_name=(torch.cuda.get_device_name(0) if device == "cuda" else "cpu"),
        torch=torch.__version__,
        connectome=dict(source=conn["source"], N=conn["N"], synthetic=conn["synthetic"],
                        chem_edges=int((conn["chem"] > 0).sum()),
                        gap_edges=int((conn["gap"] > 0).sum()),
                        gaba=int((conn["sign"] < 0).sum())),
        config=dict(batch=args.batch, duration=args.duration, dt=args.dt,
                    method=args.method, seed=args.seed,
                    steps=int(round(args.duration / args.dt))),
        timing=dict(wall_s=wall, sims_per_s=args.batch / wall,
                    paramsets_per_s=args.batch / wall,
                    steps_per_s=int(round(args.duration / args.dt)) * args.batch / wall),
        gpu_mem_mb=gpu_mem_mb,
        metrics_summary=summ,
    )
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))
    return out


def build_argparser():
    p = argparse.ArgumentParser(description="Batched graded C. elegans forward-sim")
    p.add_argument("--connectome", default=None, help="path to cook_herm.npz (real mask)")
    p.add_argument("--n-synth", type=int, default=300, dest="n_synth")
    p.add_argument("--batch", type=int, default=1000)
    p.add_argument("--duration", type=float, default=1000.0)
    p.add_argument("--dt", type=float, default=0.5)
    p.add_argument("--method", choices=["euler", "heun"], default="heun")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default=None)
    p.add_argument("--checkpoint", default=None)
    p.add_argument("--ckpt-every", type=int, default=0, dest="ckpt_every")
    p.add_argument("--correctness", action="store_true",
                   help="run batched-vs-serial correctness check and exit")
    return p


if __name__ == "__main__":
    args = build_argparser().parse_args()
    if args.correctness:
        conn = load_connectome(args.connectome, n_synth=args.n_synth, seed=args.seed)
        md = correctness_check(conn, device=args.device, seed=args.seed)
        print(json.dumps(dict(correctness_max_abs_diff=md,
                              source=conn["source"], N=conn["N"],
                              device=args.device, pass_=md < 1e-3)))
    else:
        run(args)
