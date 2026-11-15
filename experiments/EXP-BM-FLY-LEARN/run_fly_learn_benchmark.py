"""EXP-BM-FLY-LEARN — run OBRI-RC-FLY-LEARN with the FLY16 reference learner + a non-plastic
output-predictor baseline.

Packages the validated fly mushroom-body associative-learning result (EXP-FLY16) as a scored
OBRI-RC task (PRD v2.0 Workstream H, milestone M8). The benchmark's purpose is the TC06 lesson:
distinguish GENUINE LEARNING from an output-predictor that merely emits the documented
post-training state. The reference learner actually runs the dopamine-gated KC->MBON depression
model (so it acquires, retains/forgets, and discriminates on a NOVEL odor); the non-plastic
predictor echoes the published numbers and so passes E1 (output) but FAILS E2 (functional).

Scope (honest): `synthetic_validation` — real connectome STRUCTURE (FlyWire/Shiu 630) + modeled
learning DYNAMICS. The three levels are never collapsed. E3-biological is `not_evaluable`
(no biological fly-learning recording to validate a learning MECHANISM against).

The MB sub-circuit is small (~5k KC) -> each candidate runs in <1 s; this is a light, local run.

Run:  .venv/bin/python experiments/EXP-BM-FLY-LEARN/run_fly_learn_benchmark.py
Out:  experiments/EXP-BM-FLY-LEARN/fly_learn_scorecard.json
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

from obri_rc import VERSION, runner                                         # noqa: E402
from obri_rc.tasks_fly_learn import (FLY16_REFERENCE, FlyLearningTask,      # noqa: E402
                                     NonPlasticOutputPredictor, ReferenceMBLearner)


def _e2_summary(e2: dict) -> str:
    acq = e2["acquisition"]; ret = e2["retention_curve"]; spec = e2["specificity"]
    return (f"acq={acq['within_tol']} (CS+ {acq['csplus_change_pct']:+.1f}% vs "
            f"CS- {acq['csminus_change_pct']:+.1f}%, disc_ratio {acq['discrimination_ratio']:.1f}) "
            f"ret={ret['within_tol']} (corr {ret['corr']:.2f}, dynamics {ret['has_forgetting_dynamics']}) "
            f"spec={spec['within_tol']} (gen {spec['generalisation_to_similar_frac']:.2f})")


def main():
    task = FlyLearningTask()
    out_path = os.path.join(HERE, "fly_learn_scorecard.json")

    print(f"EXP-BM-FLY-LEARN — {task.task_id}: {task.title}")
    print("  scope: synthetic_validation (real connectome STRUCTURE + modeled learning DYNAMICS)")
    print(f"  scorable levels: {task.scorable_levels}  (E3-biological not_evaluable, not faked)")
    print(f"  circuit: {task._circ.counts()}")
    integ_ok, integ_reason = task.integrity_check()
    print(f"  integrity: {integ_ok} — {integ_reason}\n")

    candidates = [
        ("fly16-reference-learner", ReferenceMBLearner),      # (a) genuinely learns -> passes
        ("nonplastic-output-predictor", NonPlasticOutputPredictor),  # (b) echoes -> fails E2
    ]

    results = []
    for label, factory in candidates:
        print(f"[run] candidate = {label} ...")
        t0 = time.time()
        r = runner.run_task(task, factory)                    # evaluates + leakage check
        r["wall_s"] = round(time.time() - t0, 2)
        card = r["scorecard"]
        e1, e2, e3 = card["E1_output"], card["E2_functional"], card["E3_mechanistic"]
        print(f"  E1 reproduced={e1['reproduced']}  E2 functional_pass={e2['functional_pass']}")
        print(f"     E2: {_e2_summary(e2)}")
        trace = e3.get("internal_weight_trace", {})
        if "dg_trace_corr_vs_reference_model" in trace:
            print(f"     E3 internal: dg_corr={trace['dg_trace_corr_vs_reference_model']:.3f} "
                  f"n_depressed={trace['n_synapses_depressed']} "
                  f"specificity={trace['depression_specificity_ratio']}")
        else:
            print(f"     E3 internal: {list(trace)[0]}  (biological: not_evaluable)")
        print(f"     ({r['wall_s']}s)")
        results.append(r)

    # discrimination verdict: the reference learner passes E2 (functional), the output-predictor
    # does not -> the task distinguishes genuine learning from output-prediction (TC06).
    def card_of(label):
        for r in results:
            if r.get("candidate") == label:
                return r["scorecard"]
        return None

    ref_card = card_of("fly16-reference-learner")
    null_card = card_of("nonplastic-output-predictor")
    ref_e1 = ref_card["E1_output"]["reproduced"]
    ref_e2 = ref_card["E2_functional"]["functional_pass"]
    null_e1 = null_card["E1_output"]["reproduced"]
    null_e2 = null_card["E2_functional"]["functional_pass"]
    discriminates = bool(ref_e2 and not null_e2)

    manifest = {
        "experiment": "EXP-BM-FLY-LEARN",
        "task_id": task.task_id,
        "benchmark_family": "fly",
        "benchmark_version": VERSION,
        "generated": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "scope": ("OBRI-RC-FLY-LEARN: real connectome STRUCTURE (FlyWire/Shiu 630) + modeled "
                  "dopamine-gated KC->MBON learning DYNAMICS. Three levels never collapsed; "
                  "E3-biological not_evaluable (no biological fly-learning recording)."),
        "evidence": "synthetic_validation",
        "scorable_levels": list(task.scorable_levels),
        "reference_summary": FLY16_REFERENCE,
        "integrity": {"ok": integ_ok, "reason": integ_reason},
        "discrimination": {
            "reference_learner_passes_E1_output": ref_e1,
            "reference_learner_passes_E2_functional": ref_e2,
            "output_predictor_passes_E1_output": null_e1,
            "output_predictor_passes_E2_functional": null_e2,
            "task_distinguishes_genuine_learning_from_output_prediction": discriminates,
            "note": ("the output-predictor emits the documented post-state (passes E1) but "
                     "cannot learn the NOVEL association (private answer) -> fails E2 "
                     "acquisition/retention/specificity. TC06 lesson realised.")},
        "results": results,
    }
    with open(out_path, "w") as fh:
        json.dump(manifest, fh, indent=2,
                  default=lambda o: getattr(o, "tolist", lambda: str(o))())

    print(f"\n[verdict] reference passes E1={ref_e1} E2={ref_e2}; "
          f"output-predictor passes E1={null_e1} E2={null_e2} "
          f"-> distinguishes genuine learning = {discriminates}")
    print(f"wrote {out_path}")
    print("status=completed")
    return manifest


if __name__ == "__main__":
    main()
