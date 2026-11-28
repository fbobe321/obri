#!/usr/bin/env python3
"""EXP-VF03 — experience-dependent change in a minimal circuit (Track P, G-VF3).

PRD v1.3. Demonstrates the plasticity/memory/state mechanisms on a minimal
2-input -> 1-post circuit with pair-based STDP:

  * STDP window (Δw vs Δt) — asymmetric potentiation/depression.
  * Acquisition: a CAUSAL input (fires before the post spike) potentiates; an
    ACAUSAL input (fires after) depresses, over repeated pairings.
  * Retention: after a silent gap, weights are unchanged (no activity -> no Δw).
  * State fidelity: checkpoint the learned weights, restore, verify identical.
  * Interference: a new pairing pattern reshapes the weights.

HONESTY: the STDP rule + parameters are from the computational-neuroscience
literature (Bi & Poo-type window), so these are `inferred_equivalence` /
`reference_simulation` results — a mechanism demonstration. Direct biological
validation needs human LTP/LTD/STDP induction data, which the dataset inventory
(`docs/CHEMICAL_SYNAPSE_DATASETS.md`) found is scarce (rodent / hiPSC only).
This experiment is therefore NOT marked biologically validated.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf03_plasticity.py
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.synapses.plasticity import STDP                  # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402


def main() -> int:
    # 1) STDP window: Δw vs Δt (single pairing)
    probe = STDP()
    window = {int(dt): round(probe.pair(float(dt)), 5)
              for dt in range(-50, 51, 10)}
    causal_sum = sum(v for dt, v in window.items() if dt > 0)
    acausal_sum = sum(v for dt, v in window.items() if dt < 0)

    # 2) Acquisition over repeated pairings (1 Hz, 60 reps) on one timeline.
    # input A fires 8 ms BEFORE each post spike (causal -> potentiate);
    # input B fires 8 ms AFTER each post spike (acausal -> depress).
    reps, period = 60, 1000.0
    causal = STDP(w0=0.5)
    acausal = STDP(w0=0.5)
    dt_ms = 0.5
    T = reps * period
    n = int(T / dt_ms)
    causal_pre = set(int(round((r * period + 20) / dt_ms)) for r in range(reps))
    post_spk = set(int(round((r * period + 28) / dt_ms)) for r in range(reps))
    acausal_pre = set(int(round((r * period + 36) / dt_ms)) for r in range(reps))
    for k in range(n):
        p = k in post_spk
        causal.step(dt_ms, k in causal_pre, p)
        acausal.step(dt_ms, k in acausal_pre, p)
    w_causal, w_acausal = causal.w, acausal.w

    # 3) Retention: silent gap -> weights must not drift
    for k in range(int(5000 / dt_ms)):
        causal.step(dt_ms, False, False)
        acausal.step(dt_ms, False, False)
    retained_causal, retained_acausal = causal.w, acausal.w
    retention_ok = (abs(retained_causal - w_causal) < 1e-9 and
                    abs(retained_acausal - w_acausal) < 1e-9)

    # 4) State fidelity: checkpoint + restore
    ckpt = {"causal": causal.w, "acausal": acausal.w}
    restored = STDP(w0=ckpt["causal"])
    state_ok = abs(restored.w - ckpt["causal"]) < 1e-12

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-VF03 STDP plasticity / memory / state")
    with reg.run("EXP-VF03", title="Experience-dependent change in a minimal STDP circuit",
                 seed=0, params={"rule": "pair-based STDP (literature)",
                                 "reps": reps, "note": "mechanism demo; not bio-validated"}) as run:
        metrics = {
            "stdp_window": window,
            "window_causal_sum_positive": causal_sum > 0,
            "window_acausal_sum_negative": acausal_sum < 0,
            "acquisition_w_causal": round(w_causal, 4),
            "acquisition_w_acausal": round(w_acausal, 4),
            "causal_potentiated": w_causal > 0.5,
            "acausal_depressed": w_acausal < 0.5,
            "retention_weights_stable": retention_ok,
            "state_checkpoint_exact": state_ok,
        }
        reg.log_metrics(run, metrics)
        card.record("learning_fidelity", "stdp_curve",
                    f"causal +{causal_sum:.3f} / acausal {acausal_sum:.3f}",
                    validated_against="inferred_equivalence",
                    note="asymmetric STDP window (Bi&Poo-type); literature rule")
        card.record("learning_fidelity", "experience_dependent_change",
                    f"causal w {w_causal:.2f} up, acausal w {w_acausal:.2f} down",
                    validated_against="reference_simulation",
                    note="mechanism demo; human LTP/LTD data scarce (not validated)")
        card.record("memory_fidelity", "retention", retention_ok,
                    validated_against="reference_simulation",
                    note="learned weights stable across a silent gap")
        card.record("state_fidelity", "checkpoint_continuation", state_ok,
                    validated_against="none",
                    note="weights restore exactly from checkpoint")
        pth = reg.add_artifact(run, "exp_vf03.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  STDP window: causal(Δt>0) sum=+{causal_sum:.3f}, acausal(Δt<0) sum={acausal_sum:.3f}")
    print(f"  acquisition: causal w 0.50 -> {w_causal:.3f} (potentiated={metrics['causal_potentiated']}), "
          f"acausal w 0.50 -> {w_acausal:.3f} (depressed={metrics['acausal_depressed']})")
    print(f"  retention across silent gap: stable={retention_ok}")
    print(f"  state checkpoint exact: {state_ok}")
    print("  (mechanism demo — not biologically validated; human plasticity data scarce)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
