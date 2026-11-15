#!/usr/bin/env python3
"""EXP-BM-HUMAN-CALCIUM runner -- score the three reference candidates on
OBRI-RC-HUMAN-CALCIUM and emit a machine-readable scorecard.

The task asks whether a candidate RECOVERS the calcium-identifiable mechanism (τ_Ca) from
real human-organoid calcium, or only matches the electrical/firing summary. We run:
  * null-calcium      -- resting-level floor (no transient)
  * electrical-only   -- recovers the firing/drive summary, fits calcium amplitude, but
                         τ_Ca is not identifiable from electrical (NI04) -> E3 not_evaluable
  * calcium-fit       -- fits τ_Ca from the calcium channel -> recovers it -> earns E3
and check that E3 DISCRIMINATES calcium-based τ_Ca recovery from the electrical-only model.

Run: .venv/bin/python experiments/EXP-BM-HUMAN-CALCIUM/run_benchmark.py
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

from obri_rc import tasks_human_calcium as thc   # noqa: E402

OUT = os.path.join(HERE, "scorecard.json")


def main():
    if not os.path.exists(thc.DEFAULT_TRACE):
        import runpy
        runpy.run_path(os.path.join(HERE, "prep_traces.py"), run_name="__main__")
    task = thc.HumanOrganoidCalciumTask()
    candidates = [thc.NullCalciumReconstructor(),
                  thc.ElectricalOnlyReconstructor(),
                  thc.CalciumFitReconstructor()]
    cards = {c.name: task.evaluate(c) for c in candidates}

    def e3_tag(card):
        e3 = card["E3_mechanistic"]
        if thc.scoring.NOT_EVALUABLE in e3:
            return "not_evaluable"
        return "within_CI" if e3.get("within_hum08_ci") else "outside_CI"

    elec_e3 = e3_tag(cards["electrical-only"])
    calc_e3 = e3_tag(cards["calcium-fit"])
    discriminates = (elec_e3 == "not_evaluable" and calc_e3 == "within_CI")

    summary = {
        "task_id": task.task_id, "tier": task.tier, "title": task.title,
        "dataset": task._dataset,
        "reference_tauCa": {"hat_s": task._tauCa_hat_s,
                            "ci95_s": [task._tauCa_ci_lo_s, task._tauCa_ci_hi_s],
                            "source": "EXP-HUM08 (n=1 organoid), effective optical Ca decay"},
        "train_trains_s": [float(task._stim[i]) for i in task._train_idx],
        "heldout_E1_train_s": float(task._stim[task._e1_idx]),
        "heldout_E2_train_s": float(task._stim[task._e2_idx]),
        "leakage_check": task.leakage_check(),
        "discriminates_tauCa_recovery": bool(discriminates),
        "discrimination_detail": {
            "electrical_only_E3": elec_e3, "calcium_fit_E3": calc_e3,
            "reading": ("E3 separates the two: electrical-only is not_evaluable (τ_Ca not "
                        "identifiable from electrical, per NI04) while calcium-fit recovers "
                        "τ_Ca within the HUM08 CI." if discriminates else
                        "E3 did NOT cleanly discriminate -- inspect the scorecard.")},
        "E1_E2_corr_by_candidate": {
            name: {"E1_corr": cards[name]["E1_output"].get("corr"),
                   "E2_corr": cards[name]["E2_functional"].get("corr")}
            for name in cards},
        "qualification": "n=1 organoid session; biological != synthetic ground truth; "
                         "E3 = biological identifiability (not synthetic truth, not connectivity)",
        "scorecards": cards,
    }
    with open(OUT, "w") as fh:
        json.dump(summary, fh, indent=2, default=float)

    print("=" * 78)
    print(f"{task.task_id}  (tier {task.tier})")
    print("=" * 78)
    print(f"reference τ_Ca (HUM08): {task._tauCa_hat_s}s  CI95 "
          f"[{task._tauCa_ci_lo_s}, {task._tauCa_ci_hi_s}]s")
    print(f"train trains: {summary['train_trains_s']}s | "
          f"E1 held-out {summary['heldout_E1_train_s']}s | "
          f"E2 held-out {summary['heldout_E2_train_s']}s")
    for name in cards:
        e3 = cards[name]["E3_mechanistic"]
        e3s = (e3[thc.scoring.NOT_EVALUABLE][:48] + "..." if thc.scoring.NOT_EVALUABLE in e3
               else f"τ_Ca={e3['tau_Ca_s']}s within_CI={e3['within_hum08_ci']}")
        print(f"  {name:16s} E1corr={cards[name]['E1_output'].get('corr'):+.3f} "
              f"E2corr={cards[name]['E2_functional'].get('corr'):+.3f} | E3: {e3s}")
    print(f"\ndiscriminates τ_Ca recovery (elec=not_evaluable, calcium=within_CI): "
          f"{discriminates}")
    print(f"leakage check: {summary['leakage_check']}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
