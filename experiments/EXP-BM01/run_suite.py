"""EXP-BM01 — run the OBRI-RC v0.1 task suite with baselines; emit a scorecard artifact.

Runs each benchmark task against appropriate baselines, checks leakage, and writes a
machine-readable scorecard (PRD v1.8 AC-08) to docs/obri_rc_v0.1_baseline_scorecard.json.
Demonstrates AC-01..AC-07 across tiers T0/T1/T3. Local evaluator; synthetic references.

Run: .venv/bin/python experiments/EXP-BM01/run_suite.py
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from obri_rc import VERSION, leakage  # noqa: E402
from obri_rc.baselines import (  # noqa: E402
    NullReconstructor, OBRIReconstructor, PlasticReconstructor)
from obri_rc.task import HiddenStateTask, LearningTask, SanityTask  # noqa: E402


def _get(d, *path, default=None):
    for p in path:
        d = d.get(p) if isinstance(d, dict) else None
        if d is None:
            return default
    return d


def main():
    suite = [
        ("T0", lambda: SanityTask(seed=0),
         [("null", lambda: NullReconstructor()),
          ("obri-reconstruct", lambda: OBRIReconstructor(restarts=2, maxiter=40))]),
        ("T1", lambda: HiddenStateTask(seed=0),
         [("null", lambda: NullReconstructor()),
          ("obri-reconstruct", lambda: OBRIReconstructor(restarts=2, maxiter=40))]),
        ("T3", lambda: LearningTask(seed=0),
         [("plastic", lambda: PlasticReconstructor(plastic=True, restarts=2, maxiter=40)),
          ("nonplastic-predictor", lambda: PlasticReconstructor(plastic=False, restarts=2, maxiter=40))]),
    ]
    results = []
    print(f"OBRI-RC v0.1 suite — {VERSION['benchmark']}\n")
    print(f"{'task':<5} {'candidate':<22} {'E1 out':>8} {'E2 func':>20} {'E3 mech':>22} {'leak':>5}")
    print("-" * 90)
    for tier, task_fac, cands in suite:
        for cname, cfac in cands:
            task = task_fac()
            card = task.evaluate(cfac())
            ok, _ = leakage.check_no_param_leakage(task)
            e1 = _get(card, "E1_output", "corr", default=float("nan"))
            e2c = card["E2_functional"]
            if "forgetting_curve_corr" in e2c:
                e2 = f"forget_corr={e2c['forgetting_curve_corr']:+.2f}"
            else:
                e2 = f"corr={e2c.get('corr', float('nan')):.2f}"
            e3 = card["E3_mechanistic"]
            if isinstance(e3.get("W"), dict):
                e3s = f"W_corr={e3['W']['corr']:.2f}"
            elif isinstance(e3.get("eta"), dict):
                e3s = f"eta_relerr={e3['eta']['rel_err']:.2f}"
            else:
                e3s = "not_evaluable"
            print(f"{tier:<5} {cname:<22} {e1:>8.3f} {e2:>20} {e3s:>22} {str(ok):>5}")
            results.append({"tier": tier, "task_id": task.task_id, "candidate": cname,
                            "leakage_ok": ok, "scorecard": card})

    artifact = {"benchmark_version": VERSION, "note": (
        "OBRI-RC v0.1 baseline scorecard. Three levels scored separately; no global score. "
        "Synthetic references -> synthetic_validation, NOT real biological reconstruction."),
        "results": results}
    out = os.path.join(ROOT, "docs", "obri_rc_v0.1_baseline_scorecard.json")
    with open(out, "w") as fh:
        json.dump(artifact, fh, indent=2, default=float)
    print(f"\nwrote {os.path.relpath(out, ROOT)}")
    print("status=completed")


if __name__ == "__main__":
    main()
