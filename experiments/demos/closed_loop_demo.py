#!/usr/bin/env python3
"""Reference closed-loop demo (FR-04, G2-shaped on a toy body).

Builds a small connectome, designates afferent (sensory) and efferent (motor)
populations, and runs a sensory -> brain -> motor -> body loop where the body
performs crude chemotaxis toward a target. Logs the run to the experiment
registry and records a baseline scorecard, exactly as a real experiment would.

This uses the dependency-free ToyBody (not FlyGym) so it runs anywhere; the
point is to exercise the full loop + registry + scorecard end to end.

Run:  python experiments/demos/closed_loop_demo.py
"""

from __future__ import annotations

import os
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.connectome import generators
from projectv.connectome.generators import degree_preserving_shuffle
from projectv.embodiment import ClosedLoop, MotorInterface, SensoryInterface, ToyBody
from projectv.experiments import ExperimentRegistry, Scorecard
from projectv.models import get_model
from projectv.simulators import SimulationRuntime


def build_loop(connectome, seed: int) -> tuple[ClosedLoop, ToyBody]:
    rt = SimulationRuntime(connectome, get_model("rate", tau=0.02, gain=1.5),
                           seed=seed)
    ids = connectome.neuron_ids()
    afferent = ids[:2]              # 2 sensory neurons (dx, dy)
    efferent = ids[-2:]            # 2 motor neurons (vx, vy)

    # Sensory encoder: pass the 2D unit vector straight into the afferents.
    sensory = SensoryInterface(afferent, encoder=lambda s: s, gain=2.0)
    # Motor decoder: read the 2 efferent activations as a velocity command.
    motor = MotorInterface(efferent, decoder=lambda m: m, gain=0.05)

    body = ToyBody(target=(1.0, 0.0), max_speed=0.05, start=(0.0, 0.0))
    return ClosedLoop(rt, body, sensory, motor), body


def run(seed: int = 0, steps: int = 200) -> None:
    reg = ExperimentRegistry(root=os.path.join(ROOT, "results"))
    card = Scorecard(title="V-002 closed-loop demo (toy body)")

    connectome = generators.erdos_renyi(n=64, p=0.06, seed=seed, name="demo_cx")

    with reg.run("V-002", title="Closed-loop sensorimotor demo (toy body)",
                 seed=seed,
                 params={"n": connectome.num_neurons, "steps": steps,
                         "model": "rate"}) as runrec:
        t0 = time.perf_counter()
        loop, body = build_loop(connectome, seed)
        trace = loop.rollout(steps=steps, brain_substeps=2)
        wall = time.perf_counter() - t0

        final_dist = body.state["distance_to_target"]
        start_dist = float(np.linalg.norm(np.array([1.0, 0.0]) - np.array([0.0, 0.0])))
        progress = (start_dist - final_dist) / start_dist

        # Body-only control baseline (risk register: movement != neural accuracy)
        ctrl_body = ToyBody(target=(1.0, 0.0), max_speed=0.05, start=(0.0, 0.0))
        s = ctrl_body.reset()
        for _ in range(steps):
            s = ctrl_body.step(s * 0.05)   # perfect greedy controller
        ctrl_progress = (start_dist - ctrl_body.state["distance_to_target"]) / start_dist

        reg.log_metrics(runrec, {
            "final_distance": round(final_dist, 4),
            "progress_fraction": round(progress, 4),
            "control_progress_fraction": round(ctrl_progress, 4),
            "wall_seconds": round(wall, 4),
            "connectome_hash": connectome.content_hash()[:16],
        })

        # Reproducibility check (FR-05/FR-08): identical seed -> identical trace
        loop2, _ = build_loop(generators.erdos_renyi(n=64, p=0.06, seed=seed,
                                                      name="demo_cx"), seed)
        trace2 = loop2.rollout(steps=steps, brain_substeps=2)
        reproducible = bool(np.allclose(trace.positions, trace2.positions))
        reg.log_metric(runrec, "reproducible", reproducible)

        # Scorecard
        card.record("embodiment", "task_completion", round(progress, 3),
                    note="toy chemotaxis; fraction of start distance closed")
        card.record("embodiment", "closed_loop_robustness",
                    "stable" if final_dist < start_dist else "no-progress")
        card.record("engineering", "wall_clock_per_bio_second_s",
                    round(wall / (steps * 2 * 0.001), 2))
        card.record("engineering", "reproducibility_hash_match", reproducible)
        card.record("learning_ai", "advantage_over_random_baseline",
                    "n/a (untrained demo)",
                    note="control greedy body closes "
                         f"{ctrl_progress:.2f}; brain-driven closes {progress:.2f}")

        card_path = reg.add_artifact(runrec, "scorecard.md")
        card.save(card_path)

    print(f"Run {runrec.run_id}: status={runrec.status}")
    print(f"  progress={runrec.metrics['progress_fraction']}  "
          f"control={runrec.metrics['control_progress_fraction']}  "
          f"reproducible={runrec.metrics['reproducible']}")
    print(f"  scorecard -> {os.path.relpath(card_path, ROOT)}")
    print("\n" + card.to_markdown())


if __name__ == "__main__":
    run()
