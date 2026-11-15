#!/usr/bin/env python3
"""EXP-BM-FLY-ACTIVITY runner -- score the reference candidates on OBRI-RC-FLY-ACTIVITY and
emit a machine-readable scorecard + version manifest.

The task is an HONEST OPEN / UNSOLVED challenge: a held-out EPG bump-phase prediction from the
visual cue (DANDI 000289), scored against the trivial-baseline LADDER
  drive-blind < connectivity-scrambled < RAW-CUE < LOW-PASS-CUE.
A candidate earns credit ONLY by beating the raw-cue AND the low-pass (not just the scrambled
null). We evaluate the floor + the two trivial baselines, and the scorecard always carries the
full connectome reference ladder (EXP-NEWDATA01 feedforward + EXP-NEWDATA02 recurrent) -- which
does NOT clear the bar. Nothing is overclaimed.

Run: .venv/bin/python experiments/EXP-BM-FLY-ACTIVITY/run_benchmark.py
"""
from __future__ import annotations

import json
import os
import platform
import sys
from datetime import datetime, timezone

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)

torch.set_num_threads(1)

from obri_rc import VERSION, tasks_fly_activity as tfa   # noqa: E402

OUT = os.path.join(HERE, "scorecard.json")


def main():
    if not os.path.exists(tfa.DEFAULT_FIXTURE):
        import runpy
        runpy.run_path(os.path.join(HERE, "prep_fixture.py"), run_name="__main__")

    task = tfa.FlyActivityPredictionTask()
    candidates = [tfa.NullActivityReconstructor(),
                  tfa.RawCueReconstructor(),
                  tfa.LowpassCueReconstructor()]
    cards = {c.name: task.evaluate(c) for c in candidates}

    ladder = cards["raw-cue"]["E1_output"]["baseline_ladder"]
    connectome_solved = cards["raw-cue"]["connectome_beats_trivial_baselines"]
    ok, leak = task.leakage_check()

    summary = {
        "benchmark_version": VERSION,
        "task_version": "fly-activity-task-0.1.0",
        "fixture_version": "fly-activity-fixture-0.1.0 (DANDI 000289 derived slice)",
        "generated": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "task_id": task.task_id, "tier": task.tier, "title": task.title,
        "dataset": task._dataset, "n_flies": len(task._subs),
        "evidence": "held_out_biological_prediction",
        "status": "OPEN / UNSOLVED by OBRI connectome models (honest open challenge)",
        "scoring_rule": ("beat the TRIVIAL baselines (raw-cue AND low-pass), not just the "
                         "connectivity-scrambled null"),
        "committed_slice_ladder_mae_deg": {
            name: ladder[name]["all_frames_mae_deg"]["mean"] for name in ladder},
        "committed_slice_cue_poor_mae_deg": {
            name: ladder[name]["cue_poor_mae_deg"]["mean"] for name in ladder},
        "connectome_beats_trivial_baselines": bool(connectome_solved),
        "reference_results_full_cohort": task.REFERENCE_FULL_COHORT,
        "across_fly_variant": cards["raw-cue"]["across_fly_variant"],
        "diagnosed_reason": cards["raw-cue"]["diagnosed_reason"],
        "leakage_check": {"passed": ok, "detail": leak},
        "qualification": cards["raw-cue"]["qualification"],
        "scorecards": cards,
    }
    with open(OUT, "w") as fh:
        json.dump(summary, fh, indent=2, default=lambda o: float(o)
                  if isinstance(o, (np.floating, np.integer)) else str(o))

    print("=" * 80)
    print(f"{task.task_id}  (tier {task.tier})  -- {len(task._subs)} flies, committed slice")
    print("=" * 80)
    print("baseline LADDER (within-fly held-out MAE, deg; lower=better):")
    for name in ["drive_blind", "connectivity_scrambled", "connectome_feedforward",
                 "connectome_recurrent", "raw_cue", "lowpass_cue"]:
        r = ladder[name]
        print(f"  {name:24s} all={r['all_frames_mae_deg']['mean']:5.1f}  "
              f"cue-poor={r['cue_poor_mae_deg']['mean']:5.1f}  "
              f"circ_corr={r['circ_corr_mean']:+.3f}")
    print(f"\nconnectome beats trivial baselines (raw-cue AND low-pass): {connectome_solved}")
    print("=> CURRENTLY UNSOLVED: the connectome models clear drive-blind/scrambled but NOT the "
          "raw cue or low-pass.")
    print(f"across-fly: not_evaluable (biologically ill-posed; per-fly plastic offset).")
    print(f"leakage check: passed={ok}")
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
