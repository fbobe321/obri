"""OBRI-RC local evaluator (PRD v1.8 §12). Runs candidates against tasks, checks leakage,
emits a machine-readable scorecard + version manifest. Local only; executes only the
baselines/candidates you pass in (no arbitrary remote code). No hosted leaderboard in v0.1.
"""
from __future__ import annotations

import json
import platform
from datetime import datetime

import numpy as np

from obri_rc import VERSION, leakage, scoring


def run_task(task, candidate_factory) -> dict:
    cand = candidate_factory()
    card = task.evaluate(cand)
    ok, reason = leakage.check_no_param_leakage(task)
    return {"task_id": task.task_id, "tier": task.tier, "candidate": cand.name,
            "leakage_check": {"passed": ok, "reason": reason}, "scorecard": card}


def run_suite(task_factory, candidate_factories, seeds=(0, 1, 2), out_path=None) -> dict:
    """Run each candidate on independent task instances (seeds) for uncertainty (AC-11).
    task_factory(seed) -> Task. Returns a manifest with per-candidate aggregated E1/E3."""
    results = []
    agg = {}
    for seed in seeds:
        task = task_factory(seed)
        for fac in candidate_factories:
            r = run_task(task, fac)
            r["seed"] = seed
            results.append(r)
            key = (r["task_id"].rsplit("-", 1)[0], r["candidate"])
            agg.setdefault(key, {"E1_corr": [], "E3_W_corr": [], "E3_tauCa_relerr": []})
            sc = r["scorecard"]
            agg[key]["E1_corr"].append(sc["E1_output"].get("corr", np.nan))
            e3 = sc["E3_mechanistic"]
            if isinstance(e3.get("W"), dict):
                agg[key]["E3_W_corr"].append(e3["W"].get("corr", np.nan))
            if isinstance(e3.get("tau_Ca"), dict):
                agg[key]["E3_tauCa_relerr"].append(e3["tau_Ca"].get("rel_err", np.nan))

    summary = {}
    for (task_base, cand), d in agg.items():
        summary[f"{task_base} :: {cand}"] = {
            "E1_output_corr": scoring.aggregate(d["E1_corr"]),
            "E3_W_corr": scoring.aggregate(d["E3_W_corr"]),
            "E3_tauCa_rel_err": scoring.aggregate(d["E3_tauCa_relerr"]),
        }
    manifest = {"benchmark_version": VERSION, "generated": datetime.utcnow().isoformat() + "Z",
                "platform": platform.platform(), "seeds": list(seeds),
                "results": results, "summary": summary}
    if out_path:
        with open(out_path, "w") as fh:
            json.dump(manifest, fh, indent=2, default=lambda o: float(o)
                      if isinstance(o, np.floating) else str(o))
    return manifest
