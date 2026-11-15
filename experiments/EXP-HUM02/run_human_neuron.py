"""EXP-HUM02 — OBRI-RC-HUMAN-NEURON-ELEC: LIF vs AdEx on a held-out human neuron.

Runs the human-neuron electrical benchmark task (obri_rc.tasks_human) with the LIF and AdEx
candidates (and a resting-potential null), checks held-out leakage, and writes a
machine-readable result artifact. The reference is ONE real human cortical neuron
(DANDI 000023 Patch-seq); candidates are fit on training current-injection sweeps and predict
HELD-OUT sweeps' voltage. Three-level scoring kept separate; E3 is not_evaluable (biological,
not synthetic ground truth). This is held-out biological PREDICTION, not mechanistic
reconstruction.

Run: .venv/bin/python experiments/EXP-HUM02/run_human_neuron.py
"""
from __future__ import annotations

import json
import os
import sys
import warnings

warnings.filterwarnings("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from obri_rc import VERSION  # noqa: E402
from obri_rc.tasks_human import (  # noqa: E402
    AdExHumanReconstructor, HumanNeuronElectricalTask, LIFHumanReconstructor,
    RestingNullReconstructor)


def _fmt(level):
    if not isinstance(level, dict):
        return str(level)
    if "not_evaluable" in level:
        return "not_evaluable"
    return (f"corr={level.get('corr', float('nan')):+.3f} "
            f"nrmse={level.get('nrmse', float('nan')):.3f} "
            f"sub_rmse={level.get('sub_rmse_mV', float('nan')):.1f}mV "
            f"gamma={level.get('gamma', float('nan')):+.3f} "
            f"spk_mae={level.get('spike_count_mae', float('nan')):.2f}")


def main() -> int:
    task = HumanNeuronElectricalTask()
    ok, reason = task.held_out_leakage_check()
    print(f"OBRI-RC human-neuron task — {VERSION['benchmark']}")
    print(f"task: {task.task_id}  (tier {task.tier})")
    print(f"cell: {task._cell_id} ({task._species}); dataset {task._dataset}")
    print(f"train={len(task._train)} sweeps, E1 held-out={len(task._test)} sweeps, "
          f"E2 extrapolation={len(task._extrap)} sweeps")
    print(f"leakage (held-out disjoint from train): passed={ok} — {reason}\n")

    candidates = [("resting-null", RestingNullReconstructor),
                  ("LIF", LIFHumanReconstructor),
                  ("AdEx", AdExHumanReconstructor)]
    results = []
    print(f"{'candidate':<14} {'E1 (interpolation)':<62} {'E2 (extrapolation)':<62} E3")
    print("-" * 150)
    for cname, cfac in candidates:
        card = task.evaluate(cfac())
        e1, e2, e3 = card["E1_output"], card["E2_functional"], card["E3_mechanistic"]
        print(f"{cname:<14} {_fmt(e1):<62} {_fmt(e2):<62} not_evaluable")
        results.append({"candidate": cname, "scorecard": card})

    artifact = {
        "benchmark_version": VERSION,
        "task_id": task.task_id, "tier": task.tier,
        "cell": task._cell_id, "species": task._species, "dataset": task._dataset,
        "passive": {k: round(float(v), 3) for k, v in task._passive.__dict__.items()},
        "n_train_sweeps": len(task._train), "n_heldout_sweeps": len(task._test),
        "n_extrap_sweeps": len(task._extrap),
        "leakage_check": {"passed": ok, "reason": reason},
        "scope": ("Held-out biological prediction (electrical) on ONE real human neuron. "
                  "Three levels scored separately; E3 mechanistic is not_evaluable because "
                  "this neuron's true biophysical parameters are unknown (biological "
                  "measurement, NOT synthetic ground truth). NOT mechanistic reconstruction."),
        "results": results}
    out = os.path.join(os.path.dirname(__file__), "result_human_neuron.json")
    with open(out, "w") as fh:
        json.dump(artifact, fh, indent=2, default=float)
    print(f"\nwrote {os.path.relpath(out, ROOT)}")
    print("status=completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
