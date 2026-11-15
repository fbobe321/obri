"""EXP-BM-FLY — run OBRI-RC-FLY-STRUCT with the Shiu baseline + a null candidate.

Demonstrates the fly reproduction benchmark (PRD v2.0 Workstream H, milestone M8; AC-15 of
PRD v1.8 extended to fly): a reproducible, scored fly task that discriminates a genuine
reproduction (the actual Shiu Brian2 model) from a non-reproduction (null wrong-stats).

The baseline runs the ACTUAL Shiu connectome LIF model under the documented sugarR protocol,
BOUNDED to 1-2 serial trials (~6 s/trial, ~3.3 GB). The reference statistics come from the
committed EXP-FLY02/FLY03 results, so no large run is needed here.

Scope (honest): STRUCT = software reproducibility of a published simulation, NOT biological
reconstruction. E2 (functional) and E3 (mechanistic) are not_evaluable and NOT faked.
Evidence: `reproduced reference simulation`.

Run:  .venv/bin/python experiments/EXP-BM-FLY/run_fly_benchmark.py [n_run]
Out:  experiments/EXP-BM-FLY/fly_struct_scorecard.json
"""
from __future__ import annotations

import json
import os
import platform
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from obri_rc import VERSION, runner                                      # noqa: E402
from obri_rc.tasks_fly import (FlyStructReproductionTask, NullFlyReconstructor,  # noqa: E402
                               ShiuFlyReconstructor)


def main():
    n_run = int(sys.argv[1]) if len(sys.argv) > 1 else 1               # bounded: 1-2 trials
    task = FlyStructReproductionTask()
    out_path = os.path.join(HERE, "fly_struct_scorecard.json")

    print(f"EXP-BM-FLY — {task.task_id}: {task.title}")
    print(f"  scope: reproduction (software reproducibility), NOT biological reconstruction")
    print(f"  scorable levels: {task.scorable_levels}  (E2/E3 not_evaluable, not faked)")
    integ_ok, integ_reason = task.integrity_check()
    print(f"  integrity: {integ_ok} — {integ_reason}\n")

    candidates = [
        ("shiu-baseline", lambda: ShiuFlyReconstructor(n_run=n_run)),
        ("null-wrong-stats", NullFlyReconstructor),
    ]

    results = []
    for label, factory in candidates:
        print(f"[run] candidate = {label} ...")
        t0 = time.time()
        try:
            r = runner.run_task(task, factory)          # evaluates + leakage check
            r["wall_s"] = round(time.time() - t0, 2)
            e1 = r["scorecard"]["E1_output"]
            print(f"  reproduced={e1['reproduced']}  "
                  f"spikes/trial={e1['total_spikes_per_trial']['value']:.0f} "
                  f"(ref {e1['total_spikes_per_trial']['reference']:.0f}, "
                  f"rel_err={e1['total_spikes_per_trial']['rel_err']:.3f})  "
                  f"driven_rate={e1['driven_neuron_rate_hz']['value']:.1f}Hz  "
                  f"top10_all_sugar={e1['top_active_identity']['top10_all_sugar']}  "
                  f"({r['wall_s']}s)")
        except Exception as exc:                        # baseline needs external/shiu + Brian2
            r = {"task_id": task.task_id, "candidate": label, "error": repr(exc),
                 "wall_s": round(time.time() - t0, 2)}
            print(f"  ERROR ({label}): {exc!r}")
        results.append(r)

    # discrimination verdict
    def reproduced(label):
        for r in results:
            if r.get("candidate") == label and "scorecard" in r:
                return r["scorecard"]["E1_output"]["reproduced"]
        return None

    base_rep, null_rep = reproduced("shiu-baseline"), reproduced("null-wrong-stats")
    discriminates = (base_rep is True) and (null_rep is False)

    manifest = {
        "experiment": "EXP-BM-FLY",
        "task_id": task.task_id,
        "benchmark_family": "fly",
        "benchmark_version": VERSION,
        "generated": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "n_run_trials": n_run,
        "scope": ("OBRI-RC-FLY-STRUCT: software reproducibility of the published Shiu sugarR "
                  "simulation, NOT biological reconstruction. E2/E3 not_evaluable."),
        "evidence": "reproduced reference simulation",
        "protocol": task.public_training_data()[0]["protocol"],
        "reference_summary": task._reference,
        "integrity": {"ok": integ_ok, "reason": integ_reason},
        "discrimination": {
            "baseline_reproduced": base_rep,
            "null_reproduced": null_rep,
            "task_discriminates_baseline_from_null": discriminates},
        "results": results,
    }
    with open(out_path, "w") as fh:
        json.dump(manifest, fh, indent=2, default=lambda o: getattr(o, "item", lambda: str(o))())

    print(f"\n[verdict] baseline reproduced={base_rep}  null reproduced={null_rep}  "
          f"-> discriminates={discriminates}")
    print(f"wrote {out_path}")
    print("status=completed")


if __name__ == "__main__":
    main()
