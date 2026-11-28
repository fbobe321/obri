"""Measurement-selection strategies S0-S6 for EXP-CIRCUIT-SUFFICIENCY (F2).

Harness build. Each strategy is handed a firewall.SelectionContext and a budget
fraction f, and returns a boolean subset_mask [B,E] of edges to MEASURE.

rev2 FIX #1 (CODE-ENFORCED firewall): S1/S3/S4/S5/S6 read ONLY permitted arrays
(priors, already-measured values, TRAIN responses, anatomy) through the context's
accessors. They never receive theta* or TEST responses — those are structurally absent
from a SelectionContext (see firewall.py). S2 and the S4-oracle variant use an
OracleSelectionContext (theta*) and are HARD-LABELED biologically_unavailable=True;
they exist only as ceilings.

Only the SELECTION differs between strategies. The downstream reconstruction FIT budget
is equalized in reconstruct.py (rev2 FIX #5). Each strategy reports `n_selection_sims`
(its probing cost) for transparency — iterative/EIG strategies may probe more, but that
cost is SELECTION, never extra Mode-FIT steps.
"""
from __future__ import annotations
from typing import Dict, Tuple
import torch

import sim_cpg
import reconstruct
from firewall import SelectionContext, OracleSelectionContext


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _topk_mask(scores: torch.Tensor, exists: torch.Tensor, budget_frac: float) -> torch.Tensor:
    """Pick the top-(f*n_exist) EXISTING edges per circuit by score -> subset_mask [B,E]."""
    B, E = scores.shape
    scores = scores.clone()
    scores[~exists] = float("-inf")                 # never select a non-edge
    out = torch.zeros(B, E, dtype=torch.bool)
    for b in range(B):
        ne = int(exists[b].sum())
        k = int(round(budget_frac * ne))
        k = max(0, min(k, ne))
        if k == 0:
            continue
        idx = torch.topk(scores[b], k).indices
        out[b, idx] = True
    return out


@torch.no_grad()
def _activity_summary(V: torch.Tensor) -> torch.Tensor:
    """Cheap scalar functional summary per circuit from a V trace [B,N,L] (late-window
    activity amplitude). Used for finite-difference sensitivity — NO readout python loop."""
    late = V[..., V.shape[-1] // 2:]
    return late.std(dim=-1).mean(dim=1)             # [B]


@torch.no_grad()
def _fd_sensitivity(template, est_edges, names, edge_pairs, exists,
                    T_probe: float = 450.0, delta: float = 0.5) -> Tuple[torch.Tensor, int]:
    """Finite-difference functional sensitivity of each candidate edge, computed on the
    given forward model (prior-estimate circuit for S4/S5/S6; true circuit for S2 oracle).
    Returns (sensitivity [B,E], n_sims). Edge perturbation is multiplicative on g_chem."""
    gidx = names.index("g_chem")
    B, E, P = est_edges.shape
    dev = template.gNa.device

    def summ(edges):
        rp = reconstruct.edges_to_cpgparams(template, edges, names, edge_pairs)
        tr = sim_cpg.forward(rp, T=T_probe, dt=0.05, record_stride_ms=2.0)
        return _activity_summary(tr["V"])

    base = summ(est_edges)
    sens = torch.zeros(B, E)
    n_sims = 1
    for e in range(E):
        if not bool(exists[:, e].any()):
            continue
        pert = est_edges.clone()
        pert[:, e, gidx] = pert[:, e, gidx] * (1.0 + delta)
        s = summ(pert)
        sens[:, e] = (s - base).abs().cpu()
        n_sims += 1
    sens[~exists] = 0.0
    return sens, n_sims


def _degree_centrality(adjacency: torch.Tensor, edge_pairs: torch.Tensor) -> torch.Tensor:
    """Anatomy-only edge centrality: (in+out degree of post) * (in+out degree of pre)."""
    B, N, _ = adjacency.shape
    indeg = adjacency.sum(dim=2); outdeg = adjacency.sum(dim=1)          # [B,N]
    deg = indeg + outdeg
    post = edge_pairs[:, 0]; pre = edge_pairs[:, 1]
    return (deg[:, post] * deg[:, pre]).cpu()                           # [B,E]


# ---------------------------------------------------------------------------
# strategies
# ---------------------------------------------------------------------------
def S0_priors_only(ctx: SelectionContext, budget_frac: float, **kw) -> Dict:
    """No measurements (defines the f=0 anchor)."""
    struct = ctx.get_structure()
    exists = struct["exists"]
    mask = torch.zeros_like(exists, dtype=torch.bool)
    return {"mask": mask, "n_selection_sims": 0, "biologically_unavailable": False}


def S1_random(ctx: SelectionContext, budget_frac: float, seed: int = 0, **kw) -> Dict:
    struct = ctx.get_structure()
    exists = struct["exists"]
    g = torch.Generator().manual_seed(int(seed) + 11)
    scores = torch.rand(exists.shape, generator=g)
    return {"mask": _topk_mask(scores, exists, budget_frac),
            "n_selection_sims": 0, "biologically_unavailable": False}


def S3_structural(ctx: SelectionContext, budget_frac: float, **kw) -> Dict:
    struct = ctx.get_structure()
    scores = _degree_centrality(struct["adjacency"], struct["edge_pairs"])
    return {"mask": _topk_mask(scores, struct["exists"], budget_frac),
            "n_selection_sims": 0, "biologically_unavailable": False}


def _smart_sensitivity(ctx: SelectionContext) -> Tuple[torch.Tensor, int, Dict]:
    """Shared S4/S6 core: sensitivity on the PRIOR-estimate circuit (no theta*)."""
    priors = ctx.get_priors()
    measured = {"measured": ctx.get_measured(), "revealed_mask": ctx.get_measured_mask()}
    names = ctx.get_param_names()
    struct = ctx.get_structure()
    est = reconstruct.build_estimate(priors, measured)          # prior+already-measured
    template = struct["template"]                               # prior-synapse template (NOT theta*)
    sens, n = _fd_sensitivity(template, est, names, struct["edge_pairs"], struct["exists"])
    return sens, n, struct


def S4_functional_sensitivity(ctx: SelectionContext, budget_frac: float, **kw) -> Dict:
    """Realistic smart strategy: rank edges by sensitivity estimated from the PRIOR model +
    TRAIN info only (never theta*). Firewall-clean."""
    sens, n, struct = _smart_sensitivity(ctx)
    return {"mask": _topk_mask(sens, struct["exists"], budget_frac),
            "n_selection_sims": n, "biologically_unavailable": False}


def S5_active_iterative(ctx: SelectionContext, budget_frac: float, rounds: int = 2, **kw) -> Dict:
    """Measure in rounds; re-estimate sensitivity on the CURRENT reconstruction between
    rounds. Budget-matched by TOTAL measurements. Uses only permitted arrays."""
    priors = ctx.get_priors()
    names = ctx.get_param_names(); struct = ctx.get_structure()
    exists = struct["exists"]; edge_pairs = struct["edge_pairs"]; template = struct["template"]
    measured_vals = ctx.get_measured().clone(); measured_mask = ctx.get_measured_mask().clone()
    B, E = exists.shape
    ne = exists.sum(dim=1)                                      # per circuit
    total_k = torch.round(budget_frac * ne.float()).long()
    chosen = measured_mask.clone()
    n_sims = 0
    for r in range(max(1, rounds)):
        want = torch.round((r + 1) / rounds * total_k.float()).long()
        est = reconstruct.build_estimate(
            priors, {"measured": measured_vals, "revealed_mask": chosen})
        sens, n = _fd_sensitivity(template, est, names, edge_pairs, exists)
        n_sims += n
        sens[chosen] = float("-inf")                           # don't re-pick measured
        sens[~exists] = float("-inf")
        for b in range(B):
            need = int(want[b] - chosen[b].sum())
            if need <= 0:
                continue
            idx = torch.topk(sens[b], min(need, int(exists[b].sum() - chosen[b].sum()))).indices
            chosen[b, idx] = True
    return {"mask": chosen & exists, "n_selection_sims": n_sims,
            "biologically_unavailable": False}


def S6_bayesian_eig(ctx: SelectionContext, budget_frac: float, **kw) -> Dict:
    """Bayesian expected-information-gain proxy: pick edges maximizing expected reduction in
    posterior uncertainty of the FUNCTIONAL quantities ~ sensitivity^2 * prior_variance
    (information-matching; arXiv:2411.02740). Prior variance from the lognormal prior."""
    sens, n, struct = _smart_sensitivity(ctx)
    # lognormal g_chem prior: mean 0.25, CV 0.6 -> var = mean^2*(exp(sig^2)-1)
    import math
    cv = 0.6; sig2 = math.log(1 + cv * cv)
    prior_var = (reconstruct.PRIOR_MEANS["g_chem"] ** 2) * (math.exp(sig2) - 1.0)
    eig = (sens ** 2) * prior_var
    return {"mask": _topk_mask(eig, struct["exists"], budget_frac),
            "n_selection_sims": n, "biologically_unavailable": False}


# ---- ORACLE (ceilings; biologically UNAVAILABLE) ----
def S2_oracle_strongest(ctx: OracleSelectionContext, budget_frac: float, **kw) -> Dict:
    """Measure edges with the largest TRUE functional sensitivity (from theta*).
    BIOLOGICALLY UNAVAILABLE ceiling (DESIGN section 8). Requires an OracleSelectionContext."""
    theta_edges = ctx.get_theta_star()                         # raises on a non-oracle context
    names = ctx.get_param_names(); struct = ctx.get_structure()
    template = struct["template"]
    sens, n = _fd_sensitivity(template, theta_edges, names, struct["edge_pairs"],
                              struct["exists"])
    return {"mask": _topk_mask(sens, struct["exists"], budget_frac),
            "n_selection_sims": n, "biologically_unavailable": True}


REGISTRY = {
    "S0": S0_priors_only, "S1": S1_random, "S2": S2_oracle_strongest,
    "S3": S3_structural, "S4": S4_functional_sensitivity,
    "S5": S5_active_iterative, "S6": S6_bayesian_eig,
}
ORACLE_STRATEGIES = {"S2"}            # need OracleSelectionContext; biologically unavailable
NONORACLE_STRATEGIES = {"S0", "S1", "S3", "S4", "S5", "S6"}
