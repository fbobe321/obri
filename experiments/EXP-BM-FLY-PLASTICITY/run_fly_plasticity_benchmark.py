"""EXP-BM-FLY-PLASTICITY — run the OBRI-RC-FLY-PLASTICITY v0.1 family (PRD v2.1 M6).

Packages the VALIDATED v2.1 plasticity experiments (EXP-PL01/PL02/PL03/PL05) as scored
OBRI-RC tasks and runs each with its real null/baseline(s) + the unidirectional (FLY16)
DISCRIMINATOR. Emits a machine-readable scorecard, a version manifest (dataset/task/evaluator/
scoring versions per OBRI_RC_SPEC §6), and a leakage note. PL-B04/PL-B05 are declared PENDING
(honest, not faked).

Scope (honest, per task):
  * PL-B01/B02/B06 : synthetic_validation (real connectome STRUCTURE + modeled DYNAMICS)
  * PL-B03         : held_out_biological_prediction (SUMMARY-LEVEL, Yamada 2024, N=5-7)
Three levels (E1/E2/E3) are NEVER collapsed. A unidirectional rule MUST FAIL PL-B02/B03.

COMPUTE: light (wraps committed results + small reruns); torch.set_num_threads(1).

Run:  .venv/bin/python experiments/EXP-BM-FLY-PLASTICITY/run_fly_plasticity_benchmark.py
Out:  experiments/EXP-BM-FLY-PLASTICITY/{fly_plasticity_scorecard.json,manifest.json}
"""
from __future__ import annotations

import json
import os
import platform
import sys
import time
from datetime import datetime, timezone

import torch

torch.set_num_threads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from obri_rc import VERSION, runner                                          # noqa: E402
from obri_rc.tasks_fly_plasticity import (                                   # noqa: E402
    FAMILY, FAMILY_VERSION, PL02_REFERENCE, YAMADA,
    PlasticityBaselineResponseTask, FixedWeightCompartmentReconstructor, NoCircuitReconstructor,
    OdorDAPairingTask, BidirectionalRuleCandidate, UnidirectionalRuleCandidate, FixedRuleCandidate,
    TimingDependentPlasticityTask, BidirectionalReleaseCandidate, UnidirectionalReleaseCandidate,
    MechanisticAblationTask, HonestNecessityClaim, PaddedComplexityClaim,
    packaged_tasks, pending_tasks,
)


def _run(task, label, factory, results):
    print(f"  [run] {label} ...")
    t0 = time.time()
    r = runner.run_task(task, factory)
    r["wall_s"] = round(time.time() - t0, 2)
    r["candidate_label"] = label
    results.append(r)
    return r


def main():
    t_all = time.time()
    scorecards = {}
    discrimination = {}

    print(f"{FAMILY} v{FAMILY_VERSION['version']} — packaging landed+verified PL experiments\n")

    # -------------------------------------------------------------------- PL-B01
    print("PL-B01 baseline synaptic response (EXP-PL01) — synthetic_validation, E1 only")
    t1 = PlasticityBaselineResponseTask(n_odors=4)
    res1 = []
    rb = _run(t1, "pl01-fixed-weight (baseline)", FixedWeightCompartmentReconstructor, res1)
    rn = _run(t1, "null-no-circuit", NoCircuitReconstructor, res1)
    scorecards["PL-B01"] = res1
    e1b, e1n = rb["scorecard"]["E1_output"], rn["scorecard"]["E1_output"]
    print(f"    baseline reproduced={e1b['reproduced']} (sparseness {e1b['kc_sparseness']['value']}, "
          f"in_band={e1b['kc_sparseness']['in_biological_band']}); null reproduced={e1n['reproduced']}")
    discrimination["PL-B01"] = {"baseline_reproduces": e1b["reproduced"],
                                "null_reproduces": e1n["reproduced"],
                                "discriminates": bool(e1b["reproduced"] and not e1n["reproduced"])}

    # -------------------------------------------------------------------- PL-B02
    print("\nPL-B02 odor-DA pairing / bidirectional split (EXP-PL02) — synthetic_validation, E1/E2/E3")
    t2 = OdorDAPairingTask()
    res2 = []
    r2b = _run(t2, "magnitude-dependent (candidate)", BidirectionalRuleCandidate, res2)
    r2u = _run(t2, "unidirectional three-factor (DISCRIMINATOR)", UnidirectionalRuleCandidate, res2)
    r2n = _run(t2, "fixed (null)", FixedRuleCandidate, res2)
    scorecards["PL-B02"] = res2
    e3b, e3u = r2b["scorecard"]["E3_mechanistic"], r2u["scorecard"]["E3_mechanistic"]
    print(f"    candidate bidirectional={e3b['bidirectional']} "
          f"(up {r2b['scorecard']['E1_output']['n_strengthen']['value']}, "
          f"down {r2b['scorecard']['E1_output']['n_weaken']['value']}); "
          f"unidirectional bidirectional={e3u['bidirectional']}")
    discrimination["PL-B02"] = {
        "candidate_bidirectional": e3b["bidirectional"],
        "unidirectional_bidirectional": e3u["bidirectional"],
        "discriminator_fails_as_expected": bool(not e3u["bidirectional"] and e3b["bidirectional"]),
        "documented_pl02": PL02_REFERENCE["paired_magnitude_dependent"]}

    # -------------------------------------------------------------------- PL-B03
    print("\nPL-B03 timing-dependent LTP/LTD / Yamada cross-arm (EXP-PL03) — "
          "held_out_biological_prediction (SUMMARY-LEVEL)")
    t3 = TimingDependentPlasticityTask()
    res3 = []
    r3b = _run(t3, "bidirectional release-aware (candidate)", BidirectionalReleaseCandidate, res3)
    r3u = _run(t3, "unidirectional three-factor (DISCRIMINATOR)", UnidirectionalReleaseCandidate, res3)
    scorecards["PL-B03"] = res3
    e2b, e2u = r3b["scorecard"]["E2_functional"], r3u["scorecard"]["E2_functional"]
    print(f"    candidate: E1(LTD)={r3b['scorecard']['E1_output']['reproduced']} "
          f"E2(held-out LTP PPR {e2b['predicted_ppr_direction']}, inside_band="
          f"{e2b['observed_inside_band']})={e2b['functional_pass']} "
          f"E3-bio={r3b['scorecard']['E3_mechanistic']['biological']}")
    print(f"    unidirectional: E1(LTD)={r3u['scorecard']['E1_output']['reproduced']} "
          f"E2={e2u['functional_pass']} (represents_potentiation={e2u['represents_potentiation']})")
    discrimination["PL-B03"] = {
        "candidate_functional_pass": e2b["functional_pass"],
        "unidirectional_reproduces_LTD": r3u["scorecard"]["E1_output"]["reproduced"],
        "unidirectional_functional_pass": e2u["functional_pass"],
        "discriminator_fails_as_expected": bool(e2b["functional_pass"] and not e2u["functional_pass"]),
        "qualification": "summary-level, not raw-trace-validated (Yamada 2024; N=5-7)"}

    # -------------------------------------------------------------------- PL-B06
    print("\nPL-B06 mechanistic ablation / necessity (EXP-PL05) — synthetic_validation, E1/E2/E3")
    t6 = MechanisticAblationTask()
    res6 = []
    r6h = _run(t6, "honest-necessity (baseline)", HonestNecessityClaim, res6)
    r6p = _run(t6, "padded-complexity (over-claims anatomy)", PaddedComplexityClaim, res6)
    scorecards["PL-B06"] = res6
    e3h, e3p = r6h["scorecard"]["E3_mechanistic"], r6p["scorecard"]["E3_mechanistic"]
    print(f"    honest: claim_matches={e3h['claim_matches_ground_truth']} "
          f"over_claims={e3h['candidate_over_claims']}; "
          f"padded: over_claims={e3p['candidate_over_claims']}")
    discrimination["PL-B06"] = {
        "honest_claim_matches_ground_truth": e3h["claim_matches_ground_truth"],
        "padded_over_claims": e3p["candidate_over_claims"],
        "complexity_cannot_game": bool(e3h["claim_matches_ground_truth"]
                                       and e3p["candidate_over_claims"])}

    # -------------------------------------------------------------------- PENDING
    print("\nPENDING (declared, not faked):")
    pending = []
    for factory in pending_tasks():
        pt = factory()
        card = pt.evaluate()
        pending.append(card)
        print(f"    {pt.task_id}: {card['status']} — {card['reason'][:80]}...")

    # -------------------------------------------------------------------- manifest
    leakage_note = {
        "no_reference_params_leaked": "PL-B01/B02/B06 expose no hidden synthetic instance "
            "parameters (model class + documented defaults are public by design; candidates must "
            "RUN a model, not echo committed numbers).",
        "pl_b03_held_out": "PL-B03's held-out cGMP/LTP PPR (-25%) is PRIVATE and never enters the "
            "fit (only the cAMP/LTD arm is public); verified by the task leakage_check.",
        "evaluator": "local runner only (no hosted leaderboard; OBRI_RC_SPEC §5).",
    }
    manifest = {
        "experiment": "EXP-BM-FLY-PLASTICITY",
        "family": FAMILY,
        "benchmark_version": VERSION,
        "family_version": FAMILY_VERSION,
        "generated": datetime.now(timezone.utc).isoformat(),
        "platform": platform.platform(),
        "scope": ("OBRI-RC-FLY-PLASTICITY v0.1: real connectome STRUCTURE (FlyWire/Shiu 630) + "
                  "modeled plasticity DYNAMICS => synthetic_validation, EXCEPT PL-B03 which is a "
                  "held-out BIOLOGICAL prediction at SUMMARY-LEVEL fidelity (Yamada 2024, N=5-7, "
                  "raw traces not public). Three levels never collapsed. Fly params kept separate "
                  "from human."),
        "packaged_tasks": [t.task_id for t in [cls() for cls in packaged_tasks()]],
        "pending_tasks": pending,
        "leakage_note": leakage_note,
        "discrimination": discrimination,
        "yamada_targets": YAMADA,
        "runtime_s": round(time.time() - t_all, 2),
        "status": "completed",
    }

    def _default(o):
        import numpy as np
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        return str(o)

    with open(os.path.join(HERE, "fly_plasticity_scorecard.json"), "w") as fh:
        json.dump({"family": FAMILY, "family_version": FAMILY_VERSION,
                   "scorecards": scorecards, "pending": pending}, fh, indent=2, default=_default)
    with open(os.path.join(HERE, "manifest.json"), "w") as fh:
        json.dump(manifest, fh, indent=2, default=_default)

    print("\n[verdict] discriminators:")
    for k, v in discrimination.items():
        print(f"    {k}: {v.get('discriminates', v.get('discriminator_fails_as_expected', v.get('complexity_cannot_game')))}")
    print(f"\nwrote fly_plasticity_scorecard.json + manifest.json ({manifest['runtime_s']}s)")
    print("status=completed")
    return manifest


if __name__ == "__main__":
    main()
