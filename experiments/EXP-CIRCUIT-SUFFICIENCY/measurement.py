"""Measurement primitive STUB for EXP-CIRCUIT-SUFFICIENCY (F2).

Agent C, 2026-11-26 — STABLE SIMULATOR CORE.

This provides ONLY the interface the (under-review) measurement-budget experiment will
call: enumerate a circuit's connections, and reveal a chosen subset's true parameters
corrupted by SynPhys-calibrated measurement noise.

>>> DELIBERATELY NOT IMPLEMENTED HERE (await DESIGN.md gate-1/2 sign-off): <<<
    - selection strategies S0-S6 (random / oracle / centrality / sensitivity / active / EIG);
    - the prior-fill of unmeasured edges (type-conditional lognormal prior);
    - Mode-FIT reconstruction (gradient fit of unmeasured edges to functional data);
    - the mismatch forward model;
    - the f-budget sweep and A(f) scoring.
The experiment supplies a `subset_mask` (which edges a strategy chose); this module only
turns (theta*, subset, noise) -> a partially-known parameter vector. Keeping the reveal
interface here lets those pieces be added later without touching the simulators.

Noise levels (DESIGN.md section 1; mapping to a given assay is NOMINAL):
    "none"              - noiseless (ceiling).
    "mean_rel_0.96"     - per-connection mean reliability ICC~0.96 (tens of repeats).
    "single_trial_0.43" - single-trial ICC~0.43 (EXP-SYNPHYS-CEILING).
ICC is turned into a multiplicative-lognormal noise sigma relative to the population
log-spread: sigma_noise = sigma_pop * sqrt((1-ICC)/ICC). Sign / reversal (E/I identity)
is treated as reliably measured (left exact) — documented in BUILD_NOTES.md.
"""
from __future__ import annotations
import math
from typing import Dict, List, Optional
import torch

ICC = {"none": 1.0, "mean_rel_0.96": 0.96, "single_trial_0.43": 0.43}
# nominal population log-spread per positive param channel (used to scale noise);
# matches the lognormal CVs the generators draw from.
_SIGMA_POP = {"g_chem": 0.6, "stp_U": 0.4, "stp_tau_rec": 0.4, "g_gap": 0.5, "W": 1.0}
# channels that are magnitudes (get multiplicative noise) vs. exactly-measured (sign/E_syn)
_NOISY_CHANNELS = {"g_chem", "stp_U", "stp_tau_rec", "g_gap", "W"}


def _candidate_edges(N: int) -> torch.Tensor:
    """All directed off-diagonal (post,pre) pairs -> [E,2], E = N*(N-1)."""
    pairs = [(i, j) for i in range(N) for j in range(N) if i != j]
    return torch.tensor(pairs, dtype=torch.long)


def extract_edges(params) -> Dict:
    """Enumerate a circuit batch's connections and their true parameter vectors.

    Works for CPGParams and RNNParams (duck-typed on `architecture`). Returns:
      names       : list[str]  parameter channels
      values      : [B,E,P]    true theta* per candidate edge (0 where absent)
      exists      : [B,E] bool a real connection is present (chemical OR gap / W!=0)
      edge_pairs  : [E,2]      (post,pre) index map
    The candidate edge set is the full directed off-diagonal grid, so a strategy's
    subset indexes into a fixed enumeration shared across the batch.
    """
    arch = params.architecture
    N = params.n_neurons
    B = params.n_circuits
    pairs = _candidate_edges(N)
    post, pre = pairs[:, 0], pairs[:, 1]
    dev = (params.W.device if arch == "ARCH-RNN" else params.gNa.device)
    post_d, pre_d = post.to(dev), pre.to(dev)

    def gather(mat):  # mat [B,N,N] (post,pre) -> [B,E]
        return mat[:, post_d, pre_d]

    if arch == "ARCH-CPG":
        names = ["g_chem", "E_syn", "stp_U", "stp_tau_rec", "g_gap"]
        chans = [gather(params.g_chem), gather(params.E_syn), gather(params.stp_U),
                 gather(params.stp_tau_rec), gather(params.g_gap)]
        values = torch.stack(chans, dim=-1)                     # [B,E,P]
        exists = (gather(params.chem_mask) > 0) | (gather(params.gap_mask) > 0)
    elif arch == "ARCH-RNN":
        names = ["W"]
        values = gather(params.W).unsqueeze(-1)                 # [B,E,1]
        exists = gather(params.mask) > 0
    else:
        raise ValueError(f"unknown architecture {arch!r}")

    return {"names": names, "values": values.cpu(), "exists": exists.cpu(),
            "edge_pairs": pairs}


def _noise_sigma(name: str, level: str) -> float:
    icc = ICC[level]
    if icc >= 1.0:
        return 0.0
    sig_pop = _SIGMA_POP.get(name, 0.5)
    return sig_pop * math.sqrt((1.0 - icc) / icc)


def reveal_edges(extracted: Dict, subset_mask: torch.Tensor, noise: str = "none",
                 seed: int = 0) -> Dict:
    """Reveal the parameters of a chosen subset of connections (+ measurement noise).

    extracted    : output of extract_edges.
    subset_mask  : [B,E] bool — edges the strategy chose to MEASURE. (The strategy that
                   produces this mask is NOT in scope here — the experiment supplies it.)
    noise        : key of ICC (none / mean_rel_0.96 / single_trial_0.43).
    Returns:
      measured      : [B,E,P] revealed theta* (+noise) where chosen, NaN elsewhere.
      revealed_mask : [B,E] bool (chosen AND a real connection exists).
    NOTE: this does NOT fill unmeasured edges with a prior and does NOT fit anything —
    that is Mode-IMPUTE/Mode-FIT, which await design review.
    """
    names: List[str] = extracted["names"]
    values: torch.Tensor = extracted["values"].clone()          # [B,E,P]
    exists: torch.Tensor = extracted["exists"]
    B, E, P = values.shape
    subset_mask = subset_mask.cpu().bool()
    assert subset_mask.shape == (B, E), f"subset_mask must be [B,E]={B,E}"

    revealed = subset_mask & exists                             # can only measure real edges
    g = torch.Generator().manual_seed(int(seed) + 101)

    measured = torch.full_like(values, float("nan"))
    for p_idx, name in enumerate(names):
        chan = values[..., p_idx].clone()                      # [B,E]
        if noise in ICC and noise != "none" and name in _NOISY_CHANNELS:
            sig = _noise_sigma(name, noise)
            if sig > 0:
                z = torch.randn(B, E, generator=g)
                chan = chan * torch.exp(sig * z - 0.5 * sig * sig)  # multiplicative lognormal
        # non-noisy channels (sign/E_syn) revealed exactly
        out = measured[..., p_idx]
        out[revealed] = chan[revealed]
    return {"measured": measured, "revealed_mask": revealed, "names": names,
            "noise": noise, "n_revealed": revealed.sum(dim=1)}


# ---------------------------------------------------------------------------
# NOT IMPLEMENTED (explicit guards so an accidental call fails loudly, not silently)
# ---------------------------------------------------------------------------
def select_strategy(*a, **k):
    raise NotImplementedError(
        "Selection strategies S0-S6 are NOT built — pending DESIGN.md review (gates 1-2).")


def reconstruct(*a, **k):
    raise NotImplementedError(
        "Mode-IMPUTE / Mode-FIT reconstruction is NOT built — pending design review.")


def run_budget_sweep(*a, **k):
    raise NotImplementedError(
        "The measurement-budget A(f) sweep is NOT built — pending design review.")


if __name__ == "__main__":
    import sim_cpg
    p = sim_cpg.draw_cpg_params(3, n_neurons=4, seed=0, device="cpu")
    ex = extract_edges(p)
    B, E, P = ex["values"].shape
    print("CPG edges:", ex["names"], "E=", E, "exists per circuit:", ex["exists"].sum(1).tolist())
    # reveal half the edges (a mask the EXPERIMENT would supply; here just a demo mask)
    mask = torch.zeros(B, E, dtype=torch.bool)
    mask[:, : E // 2] = True
    rv = reveal_edges(ex, mask, noise="single_trial_0.43")
    print("revealed per circuit:", rv["n_revealed"].tolist())
    print("roundtrip (noiseless) ok:",
          torch.allclose(reveal_edges(ex, mask, noise="none")["measured"][rv["revealed_mask"]],
                         ex["values"][rv["revealed_mask"]]))
