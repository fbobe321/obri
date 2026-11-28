"""Measurement-budget HARNESS for EXP-CIRCUIT-SUFFICIENCY (F2).

Harness build. One `run_cell(...)` evaluates a single design-matrix cell:

  (architecture, circuit draws, strategy, budget f, reconstruction mode, matched|mismatched)
     -> SELECT edges (firewall-gated)
     -> REVEAL their true params (+SynPhys-calibrated noise)
     -> RECONSTRUCT (Mode-IMPUTE or budget-equalized Mode-FIT)
     -> SIMULATE the reconstructed circuit on held-out TEST conditions
     -> SCORE functional accuracy A (per endpoint) + per-connection parameter error

TRAIN vs TEST are disjoint (rev2 FIX #4): the fit target is the spontaneous-rhythm TRAIN
rollout (seed SEED_TRAIN); scoring uses a held-out drive PERTURBATION TYPE + a different
seed (SEED_TEST) never seen during the fit.

rev2 fixes enforced here: #1 firewall (firewall.py / strategies.py), #2 mismatch model +
capacity floor, #3 absolute f* anchor (A_STAR_ABS), #4 inverse-crime labeling + disjoint
TEST types, #5 equal fit budget (FitConfig shared), #6 per-circuit/per-endpoint stats emitted.

SYNTHETIC / NOT BIOLOGICAL.
"""
from __future__ import annotations
import dataclasses
from typing import Dict, Optional
import torch

import sim_cpg
import measurement
import reconstruct
import strategies
from reconstruct import FitConfig, T_FLOOR, A_STAR_ABS
from firewall import build_context

SEED_TRAIN = 0
SEED_TEST = 5


def _prior_template(template: "sim_cpg.CPGParams", priors_edges, names, edge_pairs):
    """A CPGParams whose SYNAPTIC channels are prior means (NOT theta*), intrinsics/structure
    from the true template (known in matched reconstruction). Handed to non-oracle selection
    so its probing never touches theta* synaptic values."""
    return reconstruct.edges_to_cpgparams(template, priors_edges, names, edge_pairs)


def _test_drive(template) -> torch.Tensor:
    """Held-out TEST perturbation TYPE (disjoint from TRAIN spontaneous): a small tonic
    current on cell 1 (or 0 if N==1)."""
    B, N = template.n_circuits, template.n_neurons
    d = torch.zeros(B, N, device=template.gNa.device)
    d[:, min(1, N - 1)] = 0.08   # gentle: a held-out perturbation TYPE that preserves the rhythm
    return d


def prepare_circuits(seed: int = 0, n_circuits: int = 8, n_neurons: int = 3,
                     regime: str = "pyloric", device: Optional[str] = None,
                     cfg: Optional[FitConfig] = None) -> Dict:
    """Per-seed ground truth shared by every cell of that circuit draw (so a sweep over
    strategy/f/model does not recompute theta* + the GT TEST sim). A fleet job may call
    run_cell() directly (precomp computed internally); the smoke caches this per seed."""
    cfg = cfg or FitConfig()
    template = sim_cpg.draw_cpg_params(n_circuits, n_neurons=n_neurons, seed=seed,
                                       regime=regime, device=device)
    extracted = measurement.extract_edges(template)
    names = extracted["names"]; edge_pairs = extracted["edge_pairs"]
    priors_edges = reconstruct.build_priors(extracted)
    prior_tmpl = _prior_template(template, priors_edges, names, edge_pairs)
    # TRAIN functional data (observable): spontaneous rhythm, SEED_TRAIN
    train_tr = sim_cpg.forward(template, drive=None, T=cfg.T_fit, dt=cfg.dt_score,
                               record_stride_ms=cfg.record_stride_ms, seed=SEED_TRAIN)
    # held-out TEST (disjoint type + seed): GT readout we score against
    drive_test = _test_drive(template)
    true_r = sim_cpg.forward(template, drive=drive_test, T=cfg.T_score, dt=cfg.dt_score,
                             record_stride_ms=cfg.record_stride_ms, seed=SEED_TEST)
    return {"template": template, "extracted": extracted, "names": names,
            "edge_pairs": edge_pairs, "priors_edges": priors_edges, "prior_tmpl": prior_tmpl,
            "train_target_V": train_tr["V"], "drive_test": drive_test,
            "true_read": sim_cpg.readouts(true_r), "n_neurons": n_neurons,
            "n_circuits": n_circuits}


def run_cell(arch: str = "ARCH-CPG", strategy: str = "S1", budget_frac: float = 0.2,
             model: str = "matched", mode: str = "FIT", noise: str = "none",
             seed: int = 0, n_circuits: int = 8, n_neurons: int = 3,
             regime: str = "pyloric", cfg: Optional[FitConfig] = None,
             device: Optional[str] = None, precomp: Optional[Dict] = None) -> Dict:
    """Evaluate one measurement-budget cell. Returns a JSON-able result dict."""
    assert arch == "ARCH-CPG", "harness smoke/pilot implement ARCH-CPG (RNN hooks exist in sims)"
    cfg = cfg or FitConfig(mode=mode)
    cfg = dataclasses.replace(cfg, mode=mode)

    pc = precomp or prepare_circuits(seed, n_circuits, n_neurons, regime, device, cfg)
    template = pc["template"]; extracted = pc["extracted"]
    names = pc["names"]; edge_pairs = pc["edge_pairs"]
    priors_edges = pc["priors_edges"]; prior_tmpl = pc["prior_tmpl"]
    train_target_V = pc["train_target_V"]; drive_test = pc["drive_test"]
    true_read = pc["true_read"]; n_neurons = pc["n_neurons"]; n_circuits = pc["n_circuits"]
    train_responses = {"V": train_target_V, "note": "TRAIN spontaneous rhythm (observable)"}

    # --- SELECTION (firewall-gated) ---
    adjacency = (template.chem_mask + template.gap_mask > 0).float().cpu()
    meta = {"n_neurons": n_neurons, "n_circuits": n_circuits, "noise": noise,
            "n_candidate_edges": edge_pairs.shape[0]}
    empty = measurement.reveal_edges(extracted, torch.zeros(
        n_circuits, edge_pairs.shape[0], dtype=torch.bool), noise=noise, seed=seed)
    is_oracle = strategy in strategies.ORACLE_STRATEGIES
    tmpl_for_sel = template if is_oracle else prior_tmpl   # S2 probes the true circuit (flagged)
    ctx = build_context(extracted=extracted, measured=empty, priors=priors_edges,
                        train_responses=train_responses, adjacency=adjacency,
                        meta=meta, oracle=is_oracle)
    ctx.get_structure()["template"] = tmpl_for_sel          # probe forward model for selection
    sel = strategies.REGISTRY[strategy](ctx, budget_frac, seed=seed)
    subset_mask = sel["mask"]

    # --- REVEAL measured edges (+noise) ---
    measured = measurement.reveal_edges(extracted, subset_mask, noise=noise, seed=seed)
    est = reconstruct.build_estimate(priors_edges, measured)

    # --- RECONSTRUCT (Mode-IMPUTE or budget-equalized Mode-FIT) ---
    est_fit, fit_diag = reconstruct.reconstruct(template, est, measured, names, edge_pairs,
                                                model=model, cfg=cfg,
                                                train_target_V=train_target_V)

    # --- SIMULATE on held-out TEST + SCORE (GT TEST readout precomputed per seed) ---
    rec_read = reconstruct.simulate_and_readout(template, est_fit, names, edge_pairs,
                                                model=model, cfg=cfg, drive=drive_test,
                                                diag=fit_diag, seed=SEED_TEST)
    score = reconstruct.score_functional(rec_read, true_read)
    perr = reconstruct.param_error(est_fit, extracted, names)

    result = {
        "arch": arch, "strategy": strategy, "budget_frac": budget_frac, "model": model,
        "mode": mode, "noise": noise, "seed": seed, "n_circuits": n_circuits,
        "n_neurons": n_neurons, "regime": regime,
        "biologically_unavailable": bool(sel["biologically_unavailable"]),
        "n_selection_sims": int(sel["n_selection_sims"]),
        "n_fit_steps": int(fit_diag["n_fit_steps"]), "n_fit_sims": int(fit_diag["n_fit_sims"]),
        "fit_final_loss": fit_diag.get("final_loss"),
        "A_mean": score["A_mean"],
        "param_rel_err_mean": perr["param_rel_err_mean"],
        "n_measured_mean": float(measured["n_revealed"].float().mean()),
        # review fix: GT-TEST oscillating fraction — the capacity floor (H3) must be read over
        # OSCILLATING GT circuits only, else a both-silent trivial match clears it spuriously.
        "gt_test_osc_frac": float(true_read["oscillating"].float().mean()),
        # rev2 FIX #6 — per-circuit / per-endpoint stats for multiplicity correction later
        "per_circuit": {
            "A": score["A"].tolist(),
            "s_period": score["s_period"].tolist(), "s_duty": score["s_duty"].tolist(),
            "s_phase": score["s_phase"].tolist(), "s_osc": score["s_osc"].tolist(),
            "gt_osc": true_read["oscillating"].float().tolist(),
            "param_rel_err": perr["param_rel_err_per_circuit"].tolist(),
            "n_measured": measured["n_revealed"].tolist(),
        },
        "endpoint_means": {
            "period": float(torch.as_tensor(score["s_period"]).nanmean()),
            "duty": float(torch.as_tensor(score["s_duty"]).nanmean()),
            "phase": float(torch.as_tensor(score["s_phase"]).nanmean()),
            "osc": float(torch.as_tensor(score["s_osc"]).nanmean()),
        },
        "T_FLOOR": T_FLOOR, "A_STAR_ABS": A_STAR_ABS,
    }
    if model == "mismatched":
        result["rc_gz_scale"] = fit_diag.get("rc_gz_scale")
        result["rc_drive"] = fit_diag.get("rc_drive")
    return result
