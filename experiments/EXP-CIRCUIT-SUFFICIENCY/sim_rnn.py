"""ARCH-RNN: synthetic rate recurrent-network simulator (tanh units).

EXP-CIRCUIT-SUFFICIENCY (F2) — STABLE SIMULATOR CORE (Agent C, 2026-11-26).

============================  SYNTHETIC / NOT BIOLOGICAL  ============================
Constructed test objects with KNOWN true weights W = theta*. No biological claim.
====================================================================================

Rate dynamics:   tau dx/dt = -x + g * (W @ r) + W_in * u + b,   r = tanh(x)

Two regimes (DESIGN.md section 1, ARCH-RNN):
  * "decision"  — low effective gain (spectral radius < 1): the network relaxes to an
                  input-dependent stable FIXED POINT; function = categorical choice
                  (sign of a readout at steady state) + integration dynamics. Converges.
  * "chaotic"   — high gain (spectral radius > 1): input-driven CHAOTIC/transient
                  trajectory; function = trajectory statistics. Does NOT converge;
                  nearby initial conditions diverge (positive finite-time divergence).

Heterogeneity: lognormal weight MAGNITUDES with Dale-ish SIGN structure (each presyn
unit is excitatory or inhibitory for all its targets), sparse connectivity. The weight
matrix W is theta*; its edges are the measurable units for the (under-review) budget sweep.

This module builds ONLY the generator + readouts. Selection strategies, Mode-FIT,
mismatch model, and the budget sweep are NOT implemented (await design review).

API:
  draw_rnn_params(n_circuits, n_neurons, seed, regime, device, gain=None) -> RNNParams
  forward(params, u_amp=.., T=.., dt=..) -> dict trajectory
  readouts(traj, params) -> dict (convergence, choice, divergence, trajectory stats)
  RNNParams.save(path) / RNNParams.load(path, device)
"""
from __future__ import annotations
import math
from dataclasses import dataclass, asdict
from typing import Optional
import torch

TAU = 10.0   # ms, unit time constant


def pick_device(device: Optional[str] = None) -> torch.device:
    if device is not None:
        return torch.device(device)
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


@dataclass
class RNNParams:
    architecture: str
    regime: str
    seed: int
    n_circuits: int
    n_neurons: int
    gain: float
    W: torch.Tensor        # [B,N,N] recurrent weights (theta*); index [.,post,pre]
    mask: torch.Tensor     # [B,N,N] connectivity (1 where an edge exists)
    sign: torch.Tensor     # [B,N] Dale identity per PRE unit (+1 E / -1 I)
    W_in: torch.Tensor     # [B,N] input weights
    w_out: torch.Tensor    # [B,N] readout weights (for choice)
    b: torch.Tensor        # [B,N] bias

    def to(self, device) -> "RNNParams":
        d = {k: (v.to(device) if torch.is_tensor(v) else v) for k, v in asdict(self).items()}
        return RNNParams(**d)

    def save(self, path: str):
        torch.save({k: (v.cpu() if torch.is_tensor(v) else v)
                    for k, v in asdict(self).items()}, path)

    @staticmethod
    def load(path: str, device: Optional[str] = None) -> "RNNParams":
        dev = pick_device(device)
        blob = torch.load(path, map_location="cpu")
        for k, v in list(blob.items()):
            if torch.is_tensor(v):
                blob[k] = v.to(dev)
        return RNNParams(**blob)


# Regime defaults. The "decision" regime uses an E-dominant (80/20) Dale network at
# sub-critical gain -> relaxes to an input-dependent stable fixed point (choice).
# The "chaotic" regime uses a BALANCED (50/50) Dale network at high gain -> the
# bulk spectral radius drives a sensitive chaotic trajectory (an E-dominant net instead
# saturates to a fixed point, so balance is required for genuine chaos).
_REGIME_GAIN = {"decision": 0.85, "chaotic": 6.0}
_REGIME_FRAC_EXC = {"decision": 0.8, "chaotic": 0.5}


def draw_rnn_params(n_circuits: int, n_neurons: int = 100, seed: int = 0,
                    regime: str = "decision", device: Optional[str] = None,
                    gain: Optional[float] = None, sparsity: float = 0.2,
                    frac_exc: Optional[float] = None) -> RNNParams:
    """Draw B synthetic rate-RNN circuits with KNOWN weights theta*.

    Weights: lognormal MAGNITUDE, Dale SIGN per presyn unit, sparse. Scaled so the
    bulk spectral radius ~= `gain` (regime sets gain unless overridden). `frac_exc`
    defaults per regime (balance matters for the chaotic regime; see note above).
    """
    dev = pick_device(device)
    g = torch.Generator(device="cpu").manual_seed(int(seed))
    B, N = n_circuits, n_neurons
    gval = float(gain) if gain is not None else _REGIME_GAIN.get(regime, 1.0)
    if frac_exc is None:
        frac_exc = _REGIME_FRAC_EXC.get(regime, 0.8)

    def randn(*s):
        return torch.randn(*s, generator=g)

    def rand(*s):
        return torch.rand(*s, generator=g)

    mask = (rand(B, N, N) < sparsity).float()
    mask = mask * (1.0 - torch.eye(N)).unsqueeze(0)          # no self-connections

    # lognormal magnitudes (CV~1 -> heavy tail, SynPhys-like)
    cv = 1.0
    sig = math.sqrt(math.log(1.0 + cv * cv))
    mag = torch.exp(sig * randn(B, N, N) - 0.5 * sig * sig)  # mean ~ 1

    # Dale sign per PRE unit (column): E with prob frac_exc
    sign = torch.where(rand(B, N) < frac_exc, torch.ones(B, N), -torch.ones(B, N))  # [B,N] over PRE
    signed = mag * sign.unsqueeze(1)                          # [B,post,pre]

    W0 = signed * mask
    # scale to target spectral radius ~ gain: normalize by sqrt(N * p * E[mag^2])
    eff_var = (mask * (mag ** 2)).sum(dim=(1, 2)) / (N)       # ~ N*p*E[mag^2]/N per row-ish
    scale = gval / (eff_var.sqrt() + 1e-9)                    # [B]
    W = W0 * scale.view(B, 1, 1)

    W_in = randn(B, N)
    w_out = randn(B, N) / math.sqrt(N)
    b = torch.zeros(B, N)

    p = RNNParams(architecture="ARCH-RNN", regime=regime, seed=int(seed),
                  n_circuits=B, n_neurons=N, gain=gval,
                  W=W, mask=mask, sign=sign, W_in=W_in, w_out=w_out, b=b)
    return p.to(dev)


@torch.no_grad()
def forward(params: RNNParams, u_amp: float = 1.0, T: float = 300.0, dt: float = 1.0,
            x0: Optional[torch.Tensor] = None, record_stride: int = 1,
            perturb: float = 0.0, seed: int = 0) -> dict:
    """Integrate the rate RNN. drive u(t)=u_amp (constant) applied through W_in.

    x0: optional initial state [B,N]; perturb: std of a deterministic IC perturbation
    (used by the chaotic-divergence readout). Deterministic given inputs.
    """
    dev = params.W.device
    B, N = params.n_circuits, params.n_neurons
    steps = int(round(T / dt))
    if x0 is None:
        gen = torch.Generator(device="cpu").manual_seed(int(seed) + 999)
        x = 0.1 * torch.randn(B, N, generator=gen).to(dev)
    else:
        x = x0.clone().to(dev)
    if perturb > 0:
        gen2 = torch.Generator(device="cpu").manual_seed(int(seed) + 7)
        x = x + perturb * torch.randn(B, N, generator=gen2).to(dev)

    Win_u = params.W_in * u_amp                              # [B,N]
    W, b = params.W, params.b
    rec = []
    last_dx = None
    for i in range(steps):
        r = torch.tanh(x)
        rec_in = torch.bmm(W, r.unsqueeze(2)).squeeze(2)     # [B,N] = W @ r
        dx = (-x + rec_in + Win_u + b) / TAU
        x = x + dt * dx
        last_dx = dx
        if i % record_stride == 0:
            rec.append(x.clone())
    X = torch.stack(rec, dim=-1)                             # [B,N,L]
    return {"X": X, "final_x": x, "final_dx": last_dx, "dt": dt, "T": T,
            "n_circuits": B, "n_neurons": N}


@torch.no_grad()
def readouts(traj: dict, params: RNNParams, u_amp: float = 1.0) -> dict:
    """Functional endpoints for the RNN.

    Convergence: RMS speed ||dx/dt|| at the end (small => settled to a fixed point).
    Choice: sign(w_out . tanh(x_final)) under +drive and -drive (categorical function).
    Trajectory stats: late-window variance of unit activity (high in chaos).
    Divergence: handled by divergence() below (needs a second run).
    """
    X = traj["X"]                                            # [B,N,L]
    dx = traj["final_dx"]
    B, N, L = X.shape
    speed = dx.pow(2).mean(dim=1).sqrt()                     # [B] RMS dx/dt at end
    r_final = torch.tanh(traj["final_x"])
    choice = torch.sign((params.w_out * r_final).sum(dim=1))  # [B]
    # late-window trajectory variance (per unit, averaged) — activity richness
    late = X[..., L // 2:]
    traj_var = late.var(dim=-1).mean(dim=1)                  # [B]
    return {"end_speed": speed.cpu(), "choice": choice.cpu(),
            "traj_var": traj_var.cpu(),
            "converged": (speed < 1e-2).cpu()}               # [B] fixed-point reached


@torch.no_grad()
def choice_separation(params: RNNParams, u_amp: float = 1.0, T: float = 300.0,
                      dt: float = 1.0) -> dict:
    """Decision-regime function test: do +drive and -drive yield different choices?"""
    tp = forward(params, u_amp=+u_amp, T=T, dt=dt, seed=1)
    tn = forward(params, u_amp=-u_amp, T=T, dt=dt, seed=1)
    cp = readouts(tp, params)["choice"]
    cn = readouts(tn, params)["choice"]
    return {"choice_pos": cp, "choice_neg": cn,
            "separates": (cp != cn)}                         # [B] opposite drive -> diff choice


@torch.no_grad()
def divergence(params: RNNParams, u_amp: float = 1.0, T: float = 300.0, dt: float = 1.0,
               eps: float = 1e-3) -> dict:
    """Chaos test: finite-time divergence of two trajectories from nearby ICs.

    Returns log-ratio growth of state separation; positive & large => sensitive/chaotic.
    """
    t1 = forward(params, u_amp=u_amp, T=T, dt=dt, seed=3, perturb=0.0)
    t2 = forward(params, u_amp=u_amp, T=T, dt=dt, seed=3, perturb=eps)
    X1, X2 = t1["X"], t2["X"]                                # [B,N,L]
    d = (X1 - X2).pow(2).sum(dim=1).sqrt()                   # [B,L] separation over time
    d0 = d[..., 0].clamp_min(1e-12)
    dT = d[..., -1].clamp_min(1e-12)
    log_growth = torch.log(dT / d0) / (T)                   # per-ms divergence rate
    return {"sep_initial": d0.cpu(), "sep_final": dT.cpu(),
            "log_growth_per_ms": log_growth.cpu(),
            "diverges": (dT > 10.0 * d0).cpu()}             # [B] grew by >10x


if __name__ == "__main__":
    dev = pick_device()
    dec = draw_rnn_params(8, n_neurons=100, seed=1, regime="decision", device=str(dev))
    cha = draw_rnn_params(8, n_neurons=100, seed=1, regime="chaotic", device=str(dev))
    rd = readouts(forward(dec, T=300), dec)
    rc = readouts(forward(cha, T=300), cha)
    print("device", dev)
    print("decision end_speed mean:", rd["end_speed"].mean().item(),
          "converged frac:", rd["converged"].float().mean().item())
    print("chaotic  end_speed mean:", rc["end_speed"].mean().item(),
          "converged frac:", rc["converged"].float().mean().item())
    print("chaotic diverges frac:", divergence(cha, T=300)["diverges"].float().mean().item())
    print("decision separates frac:", choice_separation(dec, T=300)["separates"].float().mean().item())
