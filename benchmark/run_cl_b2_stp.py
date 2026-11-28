"""EXP-CL-B2-STP — Track-C item #4: STP-as-CL-MEMORY isolation.

QUESTION: Does B2 short-term plasticity (STP) provide a continual-learning MEMORY /
RETENTION benefit *independent of homeostasis*? The CL flagship (run_cl_b2b4 /
EXP-CL-B2B4) found the B2+B4 PAIR gives no net CL gain and that B2 generally HURT final
accuracy; B4 homeostasis ALONE was the CL winner. That test could not separate B2's effect
from B4's. THIS experiment isolates B2: it compares **B0 (CTRL) vs B2 (STP) ONLY — no
homeostasis anywhere** — and asks specifically about the MEMORY metrics (forgetting /
backward-transfer / retention), not just accuracy. Does within-sequence STP state aid
RETENTION even if it does not help accuracy?

ARMS (two; everything identical except the recurrent-presyn seam; homeostasis is NEVER
installed in either arm -> STP is isolated from B4):
  B0 (CTRL) : IdentityMechanism at the recurrent presyn seam. Conventional SNN.
  B2        : + ShortTermPlasticity (TM, FIXED "mixed" regime) at the recurrent presyn seam.
Both seams add ZERO trainable params -> the two arms are CAPACITY-MATCHED by construction
(asserted at runtime: identical n_params). Identical 15-epoch/task budget -> compute-matched.

REUSE: the harness is the parent run_cl_b2b4 harness, imported VERBATIM (run_sequence,
class_orderings, task_classes, the metrics/contrast helpers). The ONLY differences from the
parent are (a) the arm set is {B0, B2} with homeostasis never installed, and (b) a
PRE-DECLARED 2-point sweep over TASK-SEQUENCE LENGTH n_tasks in {3, 5} (classes_per_task
held at 4 -> 12 and 20 classes), to see whether any STP retention niche depends on how long
the task sequence is. This is the full pre-registered termination: 2 lengths, no unbounded
sweep. Everything else (seeds x orderings x replay structure, VAL/TEST discipline, pairing,
determinism) is identical to the parent.

FROZEN REGIME (NOT tuned on CL -> no CL/TEST selection leakage):
  B2 = STP_REGIMES["mixed"] (U=0.25, tau_rec=0.15, tau_fac=0.10) -- the SAME speaker-disjoint-
       VAL-selected STP regime the parent EXP-CL-B2B4 used for its B2 arm. Not re-tuned here.

PROTOCOL: identical to run_cl_b2b4 / run_cl_benchmark (leakage-safe class-incremental). SHD
classes split into K tasks; SINGLE shared 20-way readout; at inference logits masked ONLY to
the classes SEEN-THROUGH the current task (a function of training progress, NEVER the
per-sample task id -> class-IL, leakage-safe). Replay budget stated explicitly (exemplars per
PAST class); replay=0 is pure sequential finetuning. After each task, eval on the frozen TEST
subset of every seen task -> accuracy matrix R[i,j] (reported only; never for tuning).
Within-task sample-efficiency uses a held-out-FROM-TRAIN split (frac 0.15), never TEST. TEST
frozen; touched once per eval, NEVER selected on.

PAIRING / DETERMINISM: for each (n_tasks, replay, ordering, seed), BOTH arms share identical
model init, data order, augmentation and replay buffer; only the recurrent seam differs. B2 is
DETERMINISTIC (pure arithmetic, no RNG) -> same-device the two arms stay bit-for-bit aligned
and paired per-(seed,ordering) differences are exact. GPU != CPU bit-identical; all paired
stats SAME-device (GPU-vs-GPU).

FOCUS METRICS (the memory question): forgetting (lower=better), backward_transfer
(higher=better), and RETENTION = mean_j R[K-1,j]/max_{i>=j}R[i,j] (higher=better; final
accuracy on each task relative to its own post-learning peak). final_accuracy is reported too,
but the hypothesis under test is RETENTION, not accuracy.

PRE-REGISTERED DECISION RULE: B2 clears a metric at a given (n_tasks, replay) ONLY if its
PAIRED-BOOTSTRAP CI excludes 0 in the BENEFICIAL direction vs B0 (forgetting down /
backward_transfer up / retention up / final_accuracy up). Capacity-matched (zero added params)
-> no extra-capacity confound. HONEST PRIOR: B2 likely still hurts or is neutral; a null or a
harmful result is reported STRAIGHT (the parent found B2 generally hurts). Fidelity / CL /
efficiency measures kept SEPARATE; no collapsed score.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. (U, tau_rec,
tau_fac) is a FIXED engineering regime, not a measured biological value.

Usage (on the .21 RTX 4060 Ti, cuda:1, acestep env):
  CUDA_VISIBLE_DEVICES=1 ~/miniforge3/envs/acestep/bin/python -m benchmark.run_cl_b2_stp \
      --device cuda --threads 2 --seeds 0 1 2 3 4 --n_orderings 2 \
      --seq_lengths 3 5 --classes_per_task 4 --replay_budgets 0 20
"""
import os
import json
import time
import argparse
import itertools

import numpy as np
import torch

from . import shd_data as D
from .metrics import across_seed_ci
from .mechanisms import STP_REGIMES, HOMEO_REGIMES
from . import scaling as SCALING

# Reuse the PARENT harness verbatim -> identical protocol, pairing, determinism, metrics.
from .run_cl_b2b4 import (
    run_sequence, class_orderings, task_classes, _metrics_for,
    _contrast, _metric_value, B2_REGIME, STP_DT, AUG, N_OUT,
)

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_cl_b2_stp.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_cl_b2_stp")      # FRESH, gitignored (.research_data)

ARMS = ["B0", "B2"]        # B2 isolated; homeostasis NEVER installed (handled by parent _arm_seams)

# Memory/CL focus metrics + final accuracy. sign: +1 higher-better, -1 lower-better.
METRIC_SIGN = {"final_accuracy": +1, "forgetting": -1, "backward_transfer": +1,
               "retention": +1, "forward_transfer": +1}


def _retention(R):
    """RETENTION = mean_j R[K-1,j] / max_{i>=j} R[i,j] over tasks whose post-learning peak>0.
    1.0 = perfect retention (final == peak); <1 = forgetting; higher is better. A ratio
    complement to absolute `forgetting` (peak-minus-final): normalizes by each task's own peak
    so an easy and a hard task contribute comparably."""
    R = np.asarray(R, dtype=float)
    K = R.shape[0]
    ratios = []
    for j in range(K):
        peak = float(np.max(R[j:, j])) if j < K else float(R[K - 1, j])
        if peak > 1e-9:
            ratios.append(float(R[K - 1, j]) / peak)
    return float(np.mean(ratios)) if ratios else float("nan")


def _metrics_with_retention(seq):
    m = _metrics_for(seq)
    m["retention"] = _retention(seq["R"])
    return m


def _mval(m, key):
    if key == "retention":
        v = m.get("retention")
        return float(v) if v is not None else np.nan
    return _metric_value(m, key)


def _analyze(seqs, args, orderings):
    """Per (n_tasks, replay): paired B2-vs-B0 contrast on every focus metric, aligned by
    (ordering, seed). B2 'clears' a metric iff its paired-bootstrap CI excludes 0 beneficially."""
    per_cell = {}
    metric_keys = list(METRIC_SIGN.keys())
    for nt in args.seq_lengths:
        for replay in args.replay_budgets:
            keys = [(oi, seed) for oi in range(len(orderings)) for seed in args.seeds]
            arm_metrics = {a: {mk: [] for mk in metric_keys} for a in ARMS}
            arm_headline = {a: [] for a in ARMS}
            arm_eff = {a: {"spike_rate": [], "synops": []} for a in ARMS}
            ok = True
            for (oi, seed) in keys:
                for a in ARMS:
                    k = f"nt{nt}_r{replay}_o{oi}_s{seed}_{a}"
                    if k not in seqs:
                        ok = False
                        continue
                    m = seqs[k]["metrics"]
                    for mk in metric_keys:
                        arm_metrics[a][mk].append(_mval(m, mk))
                    arm_headline[a].append(_mval(m, "final_accuracy"))
                    arm_eff[a]["spike_rate"].append(seqs[k]["final_spike_rate"])
                    arm_eff[a]["synops"].append(seqs[k]["test_synops_hidden_per_sample"])
            if not all(len(arm_metrics[a]["final_accuracy"]) for a in ARMS):
                continue

            headline = {a: across_seed_ci(arm_headline[a]) for a in ARMS}
            efficiency = {a: {"mean_spike_rate": float(np.nanmean(arm_eff[a]["spike_rate"])),
                              "mean_synops_hidden_per_sample": float(np.nanmean(arm_eff[a]["synops"]))}
                          for a in ARMS}

            contrasts = {}
            memory_clears = {}
            for mk in metric_keys:
                sign = METRIC_SIGN[mk]
                c = _contrast(arm_metrics["B2"][mk], arm_metrics["B0"][mk], sign)
                contrasts[mk] = {"B2_vs_B0": c}
                memory_clears[mk] = {
                    "B2_beneficial_vs_B0": (c["beneficial_bootstrap_ci_excl0"] if c else None),
                    "B2_harmful_vs_B0": (c["harmful_bootstrap_ci_excl0"] if c else None),
                    "mean_diff_B2_minus_B0": (c["mean_diff"] if c else None),
                }

            per_cell[f"nt{nt}_r{replay}"] = {
                "n_tasks": nt, "replay": replay,
                "n_points": len(arm_metrics["B0"]["final_accuracy"]),
                "headline_final_accuracy_per_arm": headline,
                "memory_metrics_B2_vs_B0": {mk: memory_clears[mk]
                                            for mk in ("forgetting", "backward_transfer", "retention")},
                "all_contrasts_B2_vs_B0": contrasts,
                "decision_B2_vs_B0_per_metric": memory_clears,
                "efficiency_per_arm": efficiency,
            }

    # verdict rollup: does B2 clear ANY memory metric at ANY cell? (honest prior: expected no)
    cleared = []
    for cell, d in per_cell.items():
        for mk in ("forgetting", "backward_transfer", "retention"):
            if d["memory_metrics_B2_vs_B0"][mk]["B2_beneficial_vs_B0"]:
                cleared.append(f"{cell}:{mk}")
    harmed = []
    for cell, d in per_cell.items():
        for mk in ("final_accuracy", "forgetting", "backward_transfer", "retention"):
            if d["decision_B2_vs_B0_per_metric"][mk]["B2_harmful_vs_B0"]:
                harmed.append(f"{cell}:{mk}")

    return {
        "per_cell": per_cell,
        "verdict": {
            "B2_memory_niche_found": bool(cleared),
            "cells_metrics_B2_beneficial": cleared,
            "cells_metrics_B2_harmful": harmed,
            "summary": ("B2 STP clears a memory metric (forgetting/BWT/retention) in these "
                        "(cell:metric) cases: " + (", ".join(cleared) if cleared else "NONE") +
                        ". B2 is HARMFUL in: " + (", ".join(harmed) if harmed else "NONE") + "."),
        },
        "decision_rule": "B2 clears a metric at a (n_tasks, replay) cell ONLY if its PAIRED "
                         "BOOTSTRAP CI excludes 0 in the beneficial direction vs B0 (forgetting "
                         "down / backward_transfer up / retention up / final_accuracy up). "
                         "Capacity-matched (zero added params). Focus = memory metrics "
                         "(forgetting/BWT/retention), independent of homeostasis (never installed).",
        "note": "SHD class-IL is small/high-variance; n_points = n_seeds x n_orderings per cell. "
                "Isolates STP: NO homeostasis in any arm. Fidelity / CL / efficiency SEPARATE.",
    }


def _write(args, orderings, seqs, *, partial, t0, analysis=None, capacity=None):
    out = {
        "experiment": "EXP-CL-B2-STP (Track-C #4): STP-as-CL-memory ISOLATION. B0 vs B2 ONLY "
                      "(no homeostasis), across task-sequence lengths {3,5}. Does B2 short-term "
                      "plasticity give a RETENTION/memory benefit independent of homeostasis?",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. Leakage-safe class-IL (shared readout masked only to classes-seen, "
                 "NO task id at inference). (U,tau_rec,tau_fac) is a FIXED engineering regime, not "
                 "a measured biological value. Isolation: homeostasis (B4) is NEVER installed.",
        "status": "PARTIAL (checkpoint)" if partial else "COMPLETE",
        "arms": ARMS,
        "frozen_regime": {"B2_regime": B2_REGIME, "B2_params": STP_REGIMES[B2_REGIME],
                          "homeostasis_installed": False,
                          "selection": "B2 regime frozen from the speaker-disjoint VAL (same as "
                                       "EXP-CL-B2B4's B2 arm); NOT tuned on CL -> no CL/TEST leakage."},
        "parent_context": "EXP-CL-B2B4 (benchmark/result_cl_b2b4.json) found the B2+B4 pair gives "
                          "no net CL gain and B2 generally HURT final accuracy; B4-alone was the CL "
                          "winner. This isolates whether B2's STP has a retention/memory niche "
                          "distinct from accuracy, with homeostasis removed entirely.",
        "protocol": {
            "type": "class-incremental, single shared 20-way readout, NO task-id at inference",
            "leakage_safety": "logits masked ONLY to classes SEEN-THROUGH-current-task (identical "
                              "for every test sample; a function of training progress, never the "
                              "per-sample task id).",
            "seq_lengths_n_tasks": args.seq_lengths, "classes_per_task": args.classes_per_task,
            "orderings": orderings,
            "replay_budgets_exemplars_per_past_class": args.replay_budgets,
            "task_epochs": args.task_epochs, "no_val_early_stop": True,
            "augmentation_held_constant": AUG,
            "pairing": "per (n_tasks, replay, ordering, seed) BOTH arms share init/data-order/aug/"
                       "replay-buffer; only the recurrent seam differs. B2 deterministic (no RNG) -> "
                       "same-device bit-for-bit paired alignment.",
            "capacity_match": "both seams add ZERO trainable params -> arms capacity-matched by "
                              "construction; identical epoch budget -> compute-matched.",
            "val_test_discipline": "within-task sample-eff on a held-out-from-TRAIN split (frac "
                                   "0.15); TEST frozen, touched once per R-matrix eval, never selected on.",
        },
        "config": vars(args),
        "focus_metrics": "forgetting (down), backward_transfer (up), retention (up) = the MEMORY "
                         "question; plus final_accuracy (up). Retention = mean_j R[K-1,j]/max_i R[i,j]. "
                         "Reported SEPARATELY from efficiency (SynOps/spike-rate) & memory (params).",
        "determinism": "B2 pure arithmetic (no RNG); same-device the two arms are bit-for-bit paired "
                       "per (seed,ordering,replay,n_tasks). GPU != CPU bit-identical; paired stats "
                       "SAME-device.",
        "honesty": "TEST frozen; no tuning on final eval. Honest prior: B2 likely hurts or is "
                   "neutral (parent found B2 generally hurts). A null/negative is reported straight. "
                   "SHD class-IL is small and high-variance.",
        "_sequences": seqs,
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    if capacity is not None:
        out["capacity_matched"] = bool(capacity["matched"])
        out["trainable_params_per_arm"] = capacity["params"]
    if analysis is not None:
        out["analysis"] = analysis
    tmp = args.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=2)
    os.replace(tmp, args.out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--n_orderings", type=int, default=2)
    ap.add_argument("--seq_lengths", type=int, nargs="+", default=[3, 5])  # task-sequence lengths
    ap.add_argument("--classes_per_task", type=int, default=4)
    ap.add_argument("--replay_budgets", type=int, nargs="+", default=[0, 20])
    ap.add_argument("--task_epochs", type=int, default=15)
    ap.add_argument("--max_minutes_task", type=float, default=3.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--n_hidden", type=int, default=128)
    ap.add_argument("--surr_scale", type=float, default=5.0)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--device", type=str, default="cpu")
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    torch.set_num_threads(int(args.threads))
    t0 = time.time()
    from .snn_model import SurrGradSpike
    SurrGradSpike.scale = float(args.surr_scale)

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=True, log=print)
    Xte, yte = D.load_binned("test", binarize=True, log=print)          # frozen; R-matrix only
    orderings = class_orderings(args.n_orderings)                        # SAME seeding as parent
    print(f"[CL-B2-STP] arms={ARMS} B2={B2_REGIME} (no homeostasis) "
          f"orderings={[o[:6] for o in orderings]}.. seq_lengths={args.seq_lengths} "
          f"classes/task={args.classes_per_task} replay={args.replay_budgets} "
          f"seeds={args.seeds} device={args.device}")

    seqs = {}
    if os.path.exists(args.out):
        try:
            prev = json.load(open(args.out))
            seqs = prev.get("_sequences", {})
            print(f"[resume] loaded {len(seqs)} completed sequence(s) from {args.out}")
        except Exception:
            seqs = {}

    for nt in args.seq_lengths:
        for replay in args.replay_budgets:
            for oi, ordering in enumerate(orderings):
                tasks = task_classes(ordering, nt, args.classes_per_task)
                for seed in args.seeds:
                    for arm in ARMS:
                        k = f"nt{nt}_r{replay}_o{oi}_s{seed}_{arm}"
                        if k in seqs:
                            continue
                        seq = run_sequence(
                            arm, ordering, seed, Xtr_full=Xtr_full, ytr_full=ytr_full,
                            Xte=Xte, yte=yte, tasks=tasks, task_epochs=args.task_epochs,
                            batch=args.batch, lr=args.lr, replay_budget=replay,
                            max_minutes_task=args.max_minutes_task,
                            n_hidden=args.n_hidden, device=args.device)
                        seq["arm"] = arm; seq["replay_budget"] = replay
                        seq["ordering_index"] = oi; seq["seed"] = seed
                        seq["n_tasks"] = nt; seq["tasks"] = tasks
                        seq["metrics"] = _metrics_with_retention(seq)
                        seqs[k] = seq
                        _write(args, orderings, seqs, partial=True, t0=t0)
                        print(f"[done seq] {k}: final_acc={seq['metrics']['final_accuracy']:.4f} "
                              f"forget={seq['metrics']['forgetting']:.4f} "
                              f"retention={seq['metrics']['retention']:.4f} "
                              f"rate={seq['final_spike_rate']:.3f}")

    # capacity match across arms (should be identical: zero added trainable params)
    nps = {}
    for a in ARMS:
        for k, seq in seqs.items():
            if seq["arm"] == a:
                nps[a] = seq["n_params"]; break
    capacity = {"matched": len(set(nps.values())) == 1, "params": nps}

    analysis = _analyze(seqs, args, orderings)

    # scaling records (one per final model)
    scaling_records = []
    for k, seq in seqs.items():
        run_like = {"arch": "recurrent", "seed": seq["seed"], "n_hidden": seq["n_hidden"],
                    "n_params": seq["n_params"], "best_val_acc": None, "best_epoch": -1,
                    "epochs_run": None, "epochs_cap": args.task_epochs,
                    "train_minutes": None, "history": [],
                    "test_acc": seq["metrics"]["final_accuracy"],
                    "test_spike_rate": seq["final_spike_rate"],
                    "test_synops_hidden_per_sample": seq["test_synops_hidden_per_sample"],
                    "train_examples": None, "test_wilson_ci95": None}
        mechs = {"B0": [], "B2": ["B2_short_term_plasticity"]}[seq["arm"]]
        scaling_records.append(SCALING.scaling_record(
            run_like, dataset="SHD-CL-B2-STP", mechanisms=mechs,
            n_in=D.N_INPUT_CHANNELS, n_out=N_OUT))

    _write(args, orderings, seqs, partial=False, t0=t0, analysis=analysis, capacity=capacity)
    try:
        added = SCALING.append_records(scaling_records)
        SCALING.build_and_write_dashboard()
        print(f"[scaling] appended {added} record(s); dashboard refreshed")
    except Exception as e:
        print(f"[scaling] skipped ({e})")
    print(f"[wrote] {args.out}")
    print(f"[capacity] matched={capacity['matched']} params={nps}")

    for cell, a in analysis["per_cell"].items():
        h = a["headline_final_accuracy_per_arm"]
        print(f"=== {cell} (n_points={a['n_points']}) ===")
        print("  final_acc: " + " | ".join(f"{arm} {h[arm]['mean']:.4f}" for arm in ARMS))
        for mk in ("forgetting", "backward_transfer", "retention"):
            d = a["memory_metrics_B2_vs_B0"][mk]
            print(f"  [{mk}] B2_beneficial_vs_B0={d['B2_beneficial_vs_B0']} "
                  f"harmful={d['B2_harmful_vs_B0']} "
                  f"delta(B2-B0)={round(d['mean_diff_B2_minus_B0'],4) if d['mean_diff_B2_minus_B0'] is not None else None}")
    print("[verdict] " + analysis["verdict"]["summary"])
    return analysis


if __name__ == "__main__":
    main()
