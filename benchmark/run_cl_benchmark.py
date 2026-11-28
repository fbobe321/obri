"""EXP-SHDBENCH01 CL v1 — leakage-safe CLASS-INCREMENTAL continual-learning benchmark on
SHD (Foundation Report §5 / PRD §19.1 / M2). THE flagship ECL deliverable.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. The B4
firing-rate homeostasis (per-unit adaptive threshold) is an engineering regime; (r*, beta,
tau) are FIXED hyperparameters (regime near_mod), not measured biological values.

HYPOTHESIS: regulation (homeostasis) STABILIZES prior representations -> less catastrophic
forgetting / better retention / better sample-efficiency in class-incremental CL. Tested
honestly; a NULL/negative (homeostasis does NOT help CL) is a valid, reported outcome.

PROTOCOL (leakage-safe class-incremental):
  * Split SHD's 20 classes into K tasks of `classes_per_task` classes (default 5x4; 10x2
    supported). A task sequence is defined by a class ORDERING (permutation of 0..19); we
    run >=2 orderings so metrics are not an artifact of one split.
  * Train tasks SEQUENTIALLY with a SINGLE SHARED 20-way readout. At inference NO task id is
    given: logits are masked ONLY to the set of classes SEEN THROUGH the current task
    (a property of training progress, identical for every test sample) -> class-incremental,
    leakage-safe. Providing the per-sample task id would invalidate forgetting/transfer.
  * Replay budget stated EXPLICITLY: `replay_budget` exemplars PER PAST CLASS kept in a
    bounded memory buffer and mixed into later tasks' minibatches. replay_budget=0 = pure
    sequential finetuning (the hard catastrophic-forgetting setting). A small-replay variant
    is also run.
  * After each task, evaluate on the TEST subset of EVERY task seen so far -> accuracy matrix
    R[i, j] (acc on task j after training through task i). The frozen TEST split is touched
    ONLY to fill R (reported), never for tuning/early-stopping/selection.

THE SIX CL METRICS (benchmark/metrics.py::continual_learning_metrics): final accuracy,
forgetting, backward transfer, forward transfer, sample-efficiency (examples-to-target on a
per-task held-out-from-TRAIN eval), learning stability (across-task + across-seed spread).
Multi-objective: reported SEPARATELY, never collapsed into one score. FULL learning curves
(the R-matrix evolution + per-task within-task curves) are stored, not just finals.

COMPARISON (strong, not strawman): B4 (homeostasis, regime near_mod) vs a conventional SNN
B0 at the SAME architecture/capacity/compute/task-order/replay budget. B4 adds ZERO trainable
params -> capacity-matched by construction; identical epoch budget -> compute-matched. Paired
across >=3 seeds x >=2 orderings (seed k, ordering o -> identical init/data order/buffer for
both arms; ONLY the homeostasis seam differs) with paired t + bootstrap CIs on each metric.

DETERMINISM / BIT-IDENTITY: B0 (CTRL) uses NO extra RNG and B4 is pure arithmetic (no RNG) ->
same-device the two arms stay bit-for-bit aligned per (seed, ordering, replay), and two B0
runs reproduce the same R-matrix. GPU results are NOT bit-identical to CPU (cross-device FP);
all paired stats are SAME-device (GPU-vs-GPU).

CHECKPOINT-RESUMABLE: results are written after each completed (replay, ordering, seed, arm)
sequence; on restart completed sequences are skipped (coarse but robust resume; each sequence
is only minutes on GPU).

Usage (on the .20 GPU):
  ~/miniforge3/envs/forge-train/bin/python -m benchmark.run_cl_benchmark --device cuda \
      --seeds 0 1 2 --n_orderings 2 --n_tasks 5 --classes_per_task 4 --replay_budgets 0 20
"""
import os
import json
import time
import argparse

import numpy as np
import torch

from . import shd_data as D
from .train import train_one, evaluate, _to_tensor
from .augment import AugmentConfig
from .metrics import (wilson_ci, across_seed_ci, paired_diff_ci,
                      continual_learning_metrics, synops, hardware_accounting_spec)
from .mechanisms import Homeostasis, HOMEO_REGIMES
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_cl_b4_vs_b0.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_cl")           # gitignored (.research_data)

# Frozen B4 regime (selected earlier on the speaker-disjoint val; NOT tuned here).
B4_REGIME = "near_mod"
# Light augmentation held CONSTANT (ON) in BOTH arms -> B4's effect is its MARGINAL
# contribution over an already-regularized baseline (the B4-experiment confound control).
AUG = dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00)
N_OUT = 20


# --------------------------------------------------------------- task sequence / orderings
def class_orderings(n_orderings, n_classes=N_OUT, seed=20260):
    """Deterministic class orderings (permutations of 0..n_classes-1). Ordering 0 = identity;
    the rest are fixed seeded shuffles. Returned as a list of int lists."""
    orders = [list(range(n_classes))]
    rng = np.random.default_rng(seed)
    while len(orders) < n_orderings:
        p = rng.permutation(n_classes).tolist()
        if p not in orders:
            orders.append(p)
    return orders[:n_orderings]


def task_classes(ordering, n_tasks, classes_per_task):
    """Partition an ordering into n_tasks contiguous blocks of classes_per_task classes."""
    assert n_tasks * classes_per_task <= len(ordering), "too many tasks x classes for 20 classes"
    return [list(ordering[t * classes_per_task:(t + 1) * classes_per_task]) for t in range(n_tasks)]


def _subset(X, y, classes):
    m = np.isin(y, list(classes))
    return X[m], y[m]


def _stratified_eval_split(y, frac, seed):
    """Per-class hold out `frac` of indices (for the within-task sample-efficiency curve).
    Deterministic. Returns (train_idx, eval_idx) into the given arrays."""
    rng = np.random.default_rng(seed)
    tr, ev = [], []
    for c in np.unique(y):
        idx = np.where(y == c)[0]
        idx = idx[rng.permutation(len(idx))]
        nev = max(1, int(round(len(idx) * frac)))
        ev.append(idx[:nev]); tr.append(idx[nev:])
    return np.sort(np.concatenate(tr)), np.sort(np.concatenate(ev))


# --------------------------------------------------------------- leakage-safe masked eval
@torch.no_grad()
def masked_accuracy(model, X, y, allowed_classes, batch, device):
    """Accuracy with the shared readout MASKED to `allowed_classes` only (argmax restricted to
    those columns). `allowed_classes` is a property of training progress (classes-seen), NOT the
    per-sample task id -> leakage-safe class-incremental evaluation."""
    model.eval()
    allowed = sorted(allowed_classes)
    allowed_t = torch.tensor(allowed, dtype=torch.long, device=device)
    n = len(y); correct = 0
    neg = torch.finfo(torch.float32).min
    for s in range(0, n, batch):
        xb = _to_tensor(X[s:s + batch]).to(device)
        logits = model(xb)
        masked = torch.full_like(logits, neg)
        masked[:, allowed_t] = logits[:, allowed_t]
        pred = masked.argmax(1).cpu().numpy()
        correct += int((pred == y[s:s + batch]).sum())
    return correct / max(n, 1)


# --------------------------------------------------------------- one sequential CL run (one arm)
def run_sequence(arm, ordering, seed, *, Xtr_full, ytr_full, Xte, yte, tasks,
                 task_epochs, batch, lr, replay_budget, max_minutes_task, threads,
                 n_hidden, surr_scale, binarize, device, log=print):
    """Train one arm ('MECH'=B4 or 'CTRL'=B0) through the task sequence; return the R-matrix,
    pre-exposure + random-init vectors (forward transfer), and per-task within-task curves.

    Single shared 20-way readout; per task we train on that task's TRAIN subset (+ bounded
    replay from past classes) for a FIXED epoch budget (no val early-stop -> no selection).
    After each task, eval on the TEST subset of every seen task with the seen-through-i mask."""
    is_mech = (arm == "MECH")
    K = len(tasks)
    aug = AugmentConfig(enabled=True, binarize=binarize, **AUG)

    # per-task TEST subsets (frozen eval; reported only) + per-task TRAIN subsets
    te_sub = [_subset(Xte, yte, c) for c in tasks]
    tr_sub = [_subset(Xtr_full, ytr_full, c) for c in tasks]

    seen = []                      # classes seen so far (union of trained tasks)
    R = np.zeros((K, K), dtype=float)
    pre_exposure = [None] * K      # R[j-1, j]: task j zero-shot after task j-1 (its outputs available)
    R_random = [None] * K          # random-init zero-shot on task j (same mask) -> forward-transfer baseline
    within_curves = []             # per task: [{"examples":.., "acc":..}] on a held-out-from-train eval
    buffer_X, buffer_y = [], []    # bounded replay memory (<= replay_budget per PAST class)

    # fresh model for this (arm, ordering, seed). Homeostasis ON only for MECH.
    homeo = Homeostasis(enabled=True, **HOMEO_REGIMES[B4_REGIME]) if is_mech else None
    # build via a 1-epoch no-op? we need the model object; use train.build through a helper:
    from .snn_model import build_model, count_params
    torch.manual_seed(seed); np.random.seed(seed)
    model = build_model(arch="recurrent", n_hidden=n_hidden, n_out=N_OUT, seed=seed,
                        homeostasis=homeo).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr, betas=(0.9, 0.999))
    loss_fn = torch.nn.CrossEntropyLoss()

    # random-init forward-transfer baseline b_j on EACH task (before any training)
    for j in range(K):
        Xtej, ytej = te_sub[j]
        mask_j = sorted(set(seen) | set(tasks[j]))        # same mask used for pre_exposure[j]
        R_random[j] = masked_accuracy(model, Xtej, ytej, mask_j, batch, device)

    for i, cls_i in enumerate(tasks):
        Xi, yi = tr_sub[i]
        # within-task eval split (held out from THIS task's TRAIN; never TEST) for sample-eff
        tr_idx, ev_idx = _stratified_eval_split(yi, frac=0.15, seed=1000 + i)
        Xi_tr, yi_tr = Xi[tr_idx], yi[tr_idx]
        Xi_ev, yi_ev = Xi[ev_idx], yi[ev_idx]

        # forward transfer: task i zero-shot AFTER training through task i-1 (outputs of task i
        # made available in the mask) -> pre_exposure[i]. (i=0 has no prior; skip.)
        if i >= 1:
            mask_pre = sorted(set(seen) | set(cls_i))
            pre_exposure[i] = masked_accuracy(model, te_sub[i][0], te_sub[i][1],
                                              mask_pre, batch, device)

        seen_after_i = sorted(set(seen) | set(cls_i))
        curve = []
        examples_seen = 0
        t0 = time.time()
        for ep in range(task_epochs):
            model.train()
            # minibatches over task i's train (+ bounded replay from the buffer)
            order = np.random.default_rng(seed * 1000 + i * 97 + ep).permutation(len(yi_tr))
            have_buf = replay_budget > 0 and len(buffer_y) > 0
            if have_buf:
                bufX = np.concatenate(buffer_X); bufY = np.concatenate(buffer_y)
            for s in range(0, len(order), batch):
                j = order[s:s + batch]
                xb_np, yb_np = Xi_tr[j], yi_tr[j]
                if have_buf:
                    # mix in a random replay minibatch (bounded) from past classes
                    rb = np.random.default_rng(seed * 7919 + i * 131 + ep * 17 + s).integers(
                        0, len(bufY), size=min(batch, len(bufY)))
                    xb_np = np.concatenate([xb_np, bufX[rb]])
                    yb_np = np.concatenate([yb_np, bufY[rb]])
                xb = _to_tensor(xb_np)
                g = torch.Generator().manual_seed(seed * 100003 + i * 1009 + ep * 101 + s)
                from .augment import augment_batch
                xb = augment_batch(xb, aug, g).to(device)
                yb = torch.from_numpy(yb_np).long().to(device)
                opt.zero_grad()
                loss = loss_fn(model(xb), yb)
                loss.backward(); opt.step()
                examples_seen += len(j)       # count TASK-i examples only (replay is overhead)
            # within-task curve point: acc on task i's own classes (seen-through-i mask)
            acc_ev = masked_accuracy(model, Xi_ev, yi_ev, seen_after_i, batch, device)
            curve.append({"epoch": ep, "examples": int(examples_seen), "acc": float(acc_ev)})
            if (time.time() - t0) / 60.0 >= max_minutes_task:
                break
        within_curves.append(curve)

        # update seen set + fill R row i: eval on every task j<=i (seen-through-i mask)
        seen = seen_after_i
        for j in range(i + 1):
            Xtej, ytej = te_sub[j]
            R[i, j] = masked_accuracy(model, Xtej, ytej, seen, batch, device)
        # write pre_exposure into R[i-1, i] slot for the metrics function (super-diagonal)
        if i >= 1 and pre_exposure[i] is not None:
            R[i - 1, i] = pre_exposure[i]

        # add task i's exemplars to the bounded replay buffer (<= replay_budget per class)
        if replay_budget > 0:
            for c in cls_i:
                Xc, yc = _subset(Xi_tr, yi_tr, [c])
                if len(yc) == 0:
                    continue
                sel = np.random.default_rng(seed * 31 + c).permutation(len(yc))[:replay_budget]
                buffer_X.append(Xc[sel]); buffer_y.append(yc[sel])

        log(f"[{arm} ord{ordering[0]}.. s{seed} r{replay_budget}] task {i} "
            f"classes={cls_i} seen={len(seen)} -> R[{i},0..{i}]="
            f"{[round(float(R[i, k]), 3) for k in range(i + 1)]} ({(time.time()-t0)/60:.2f}m)")

    final_rate = float(getattr(model, "last_spike_rate", float("nan")))
    n_params = count_params(model)
    return {
        "R": R.tolist(),
        "R_random": [float(x) if x is not None else None for x in R_random],
        "pre_exposure": [float(x) if x is not None else None for x in pre_exposure],
        "within_task_curves": within_curves,
        "final_spike_rate": final_rate,
        "n_params": int(n_params),
        "n_hidden": n_hidden,
    }


def _metrics_for(seq):
    R = np.asarray(seq["R"], dtype=float)
    # forward-transfer baseline vector (R_random); None entries -> only used for j>=1
    rr = seq["R_random"]
    rr = [x if x is not None else 0.0 for x in rr]
    return continual_learning_metrics(
        R, R_random=rr, within_task_curves=seq["within_task_curves"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--n_orderings", type=int, default=2)
    ap.add_argument("--n_tasks", type=int, default=5)
    ap.add_argument("--classes_per_task", type=int, default=4)
    ap.add_argument("--replay_budgets", type=int, nargs="+", default=[0, 20],
                    help="exemplars kept PER PAST CLASS (0 = pure sequential finetuning).")
    ap.add_argument("--task_epochs", type=int, default=15)
    ap.add_argument("--max_minutes_task", type=float, default=3.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--n_hidden", type=int, default=128)
    ap.add_argument("--surr_scale", type=float, default=5.0)
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--device", type=str, default="cpu",
                    help="cpu (bit-identical to committed CPU results) | cuda. GPU is NOT "
                         "bit-identical to CPU; all paired stats are SAME-device (GPU-vs-GPU).")
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    torch.set_num_threads(int(args.threads))
    t0 = time.time()
    binarize = bool(args.binarize)
    from .snn_model import SurrGradSpike
    SurrGradSpike.scale = float(args.surr_scale)

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)         # frozen; R-matrix only
    orderings = class_orderings(args.n_orderings)
    print(f"[CL] orderings={[o[:6] for o in orderings]}.. n_tasks={args.n_tasks} "
          f"classes/task={args.classes_per_task} replay={args.replay_budgets} device={args.device}")

    # coarse checkpoint/resume: reload prior partial result + its completed sequence keys
    seqs = {}
    if os.path.exists(args.out):
        try:
            prev = json.load(open(args.out))
            seqs = prev.get("_sequences", {})
            print(f"[resume] loaded {len(seqs)} completed sequence(s) from {args.out}")
        except Exception:
            seqs = {}

    def seq_key(replay, oi, seed, arm):
        return f"r{replay}_o{oi}_s{seed}_{arm}"

    scaling_records = []
    for replay in args.replay_budgets:
        for oi, ordering in enumerate(orderings):
            tasks = task_classes(ordering, args.n_tasks, args.classes_per_task)
            for seed in args.seeds:
                for arm in ("MECH", "CTRL"):
                    k = seq_key(replay, oi, seed, arm)
                    if k in seqs:
                        continue
                    seq = run_sequence(
                        arm, ordering, seed, Xtr_full=Xtr_full, ytr_full=ytr_full,
                        Xte=Xte, yte=yte, tasks=tasks, task_epochs=args.task_epochs,
                        batch=args.batch, lr=args.lr, replay_budget=replay,
                        max_minutes_task=args.max_minutes_task, threads=args.threads,
                        n_hidden=args.n_hidden, surr_scale=args.surr_scale,
                        binarize=binarize, device=args.device)
                    seq["arm"] = arm; seq["replay_budget"] = replay
                    seq["ordering_index"] = oi; seq["seed"] = seed
                    seq["tasks"] = tasks
                    seq["metrics"] = _metrics_for(seq)
                    seqs[k] = seq
                    # incremental write (checkpoint/resume) after each sequence
                    _write(args, orderings, seqs, partial=True, t0=t0)
                    print(f"[done seq] {k}: final_acc={seq['metrics']['final_accuracy']:.4f} "
                          f"forget={seq['metrics']['forgetting']:.4f}")

    # ---- paired analysis per replay budget (MECH vs CTRL, paired over seed x ordering) -----
    analysis = _analyze(seqs, args, orderings, Xte_len=len(yte))
    # scaling records for the final models (one per sequence)
    for k, seq in seqs.items():
        run_like = {"arch": "recurrent", "seed": seq["seed"], "n_hidden": seq["n_hidden"],
                    "n_params": seq["n_params"], "best_val_acc": None, "best_epoch": -1,
                    "epochs_run": None, "epochs_cap": args.task_epochs,
                    "train_minutes": None, "history": [],
                    "test_acc": seq["metrics"]["final_accuracy"],
                    "test_spike_rate": seq["final_spike_rate"],
                    "test_synops_hidden_per_sample": synops(seq["final_spike_rate"],
                                                            seq["n_hidden"], seq["n_hidden"],
                                                            T=D.DEFAULT_T, batch=1),
                    "train_examples": None, "test_wilson_ci95": None}
        mechs = ["B4_homeostasis"] if seq["arm"] == "MECH" else []
        scaling_records.append(SCALING.scaling_record(
            run_like, dataset="SHD-CL", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=N_OUT))

    _write(args, orderings, seqs, partial=False, t0=t0, analysis=analysis)
    added = SCALING.append_records(scaling_records)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")
    print(f"[wrote] {args.out}")
    for replay, a in analysis["per_replay"].items():
        v = a["verdict"]
        print(f"=== replay={replay}: B4 vs B0 (n={a['n_pairs']} pairs) ===")
        print(f"  final_acc  delta {v['final_accuracy']['mean_diff']:+.4f} "
              f"CI {v['final_accuracy']['ci95']} -> {v['final_accuracy']['direction']}")
        print(f"  forgetting delta {v['forgetting']['mean_diff']:+.4f} "
              f"CI {v['forgetting']['ci95']} -> {v['forgetting']['direction']} "
              f"(lower forgetting is better)")
        print(f"  BWT        delta {v['backward_transfer']['mean_diff']:+.4f} "
              f"CI {v['backward_transfer']['ci95']} -> {v['backward_transfer']['direction']}")
    return analysis


def _analyze(seqs, args, orderings, Xte_len):
    """Paired B4(MECH) vs B0(CTRL) analysis per replay budget, paired over (seed, ordering)."""
    per_replay = {}
    for replay in args.replay_budgets:
        pairs = []       # (mech_metrics, ctrl_metrics) aligned by (ordering, seed)
        for oi in range(len(orderings)):
            for seed in args.seeds:
                mk = f"r{replay}_o{oi}_s{seed}_MECH"; ck = f"r{replay}_o{oi}_s{seed}_CTRL"
                if mk in seqs and ck in seqs:
                    pairs.append((seqs[mk]["metrics"], seqs[ck]["metrics"]))
        if not pairs:
            continue

        def arm_vals(key, idx):
            return [p[idx][key] for p in pairs]

        mech_fa = arm_vals("final_accuracy", 0); ctrl_fa = arm_vals("final_accuracy", 1)
        mech_fg = arm_vals("forgetting", 0);     ctrl_fg = arm_vals("forgetting", 1)
        mech_bw = arm_vals("backward_transfer", 0); ctrl_bw = arm_vals("backward_transfer", 1)
        # sample-efficiency: mean examples-to-target (lower better); may be None if no curve
        def se(idx):
            out = []
            for p in pairs:
                s = p[idx]["sample_efficiency"]
                out.append(s["mean_examples_to_target"] if s and s["mean_examples_to_target"] else np.nan)
            return out
        mech_se = se(0); ctrl_se = se(1)
        fwt_m = [p[0]["forward_transfer"] for p in pairs if p[0]["forward_transfer"] is not None]
        fwt_c = [p[1]["forward_transfer"] for p in pairs if p[1]["forward_transfer"] is not None]

        verdict = {
            "final_accuracy": paired_diff_ci(mech_fa, ctrl_fa, method="t"),
            "final_accuracy_bootstrap": paired_diff_ci(mech_fa, ctrl_fa, method="bootstrap"),
            "forgetting": paired_diff_ci(mech_fg, ctrl_fg, method="t"),
            "backward_transfer": paired_diff_ci(mech_bw, ctrl_bw, method="t"),
        }
        # sample-efficiency paired delta only where both finite
        se_pairs = [(m, c) for m, c in zip(mech_se, ctrl_se) if np.isfinite(m) and np.isfinite(c)]
        if se_pairs:
            verdict["sample_efficiency_examples_to_target"] = paired_diff_ci(
                [m for m, _ in se_pairs], [c for _, c in se_pairs], method="t")

        per_replay[replay] = {
            "n_pairs": len(pairs),
            "mech_final_acc": across_seed_ci(mech_fa), "ctrl_final_acc": across_seed_ci(ctrl_fa),
            "mech_forgetting": across_seed_ci(mech_fg), "ctrl_forgetting": across_seed_ci(ctrl_fg),
            "mech_bwt": across_seed_ci(mech_bw), "ctrl_bwt": across_seed_ci(ctrl_bw),
            "mech_forward_transfer_mean": float(np.mean(fwt_m)) if fwt_m else None,
            "ctrl_forward_transfer_mean": float(np.mean(fwt_c)) if fwt_c else None,
            "mech_sample_eff_mean": float(np.nanmean(mech_se)) if np.any(np.isfinite(mech_se)) else None,
            "ctrl_sample_eff_mean": float(np.nanmean(ctrl_se)) if np.any(np.isfinite(ctrl_se)) else None,
            "verdict": verdict,
            "helps_summary": _helps(verdict),
        }
    return {"per_replay": per_replay,
            "note": "B4 'helps' on a metric ONLY if the PAIRED CI excludes 0 in the beneficial "
                    "direction (higher final_acc / BWT, lower forgetting / examples-to-target). "
                    "Multi-objective: no single collapsed score. Small SHD -> expect high variance."}


def _helps(verdict):
    fa = verdict["final_accuracy"]; fg = verdict["forgetting"]; bw = verdict["backward_transfer"]
    return {
        "final_accuracy": fa["direction"],                                   # helps=higher
        "forgetting": ("helps" if (fg["mean_diff"] < 0 and fg["excludes_zero"]) else
                       "hurts" if (fg["mean_diff"] > 0 and fg["excludes_zero"]) else "neutral"),
        "backward_transfer": bw["direction"],                                # helps=higher
        "overall": "see per-metric (multi-objective; not collapsed)",
    }


def _write(args, orderings, seqs, *, partial, t0, analysis=None):
    out = {
        "experiment": "EXP-SHDBENCH01 CL v1 (class-incremental continual learning on SHD; "
                      "B4 firing-rate homeostasis vs conventional B0, capacity+compute matched)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico "
                 "!= biological. Leakage-safe class-incremental (shared readout masked only to "
                 "classes-seen, NO task id at inference).",
        "status": "PARTIAL (checkpoint)" if partial else "COMPLETE",
        "protocol": {
            "type": "class-incremental, single shared 20-way readout, NO task-id at inference",
            "leakage_safety": "at eval, logits masked ONLY to classes SEEN-THROUGH-current-task "
                              "(identical for every test sample; a function of training progress, "
                              "never the per-sample task id). A task-id input would invalidate "
                              "forgetting/transfer.",
            "n_tasks": args.n_tasks, "classes_per_task": args.classes_per_task,
            "orderings": orderings,
            "replay_budgets_exemplars_per_past_class": args.replay_budgets,
            "replay_note": "replay_budget=0 = pure sequential finetuning (hard catastrophic-"
                           "forgetting setting). >0 = bounded experience replay, that many "
                           "exemplars kept PER PAST CLASS, mixed into later minibatches.",
            "task_epochs": args.task_epochs, "no_val_early_stop": True,
            "frozen_test": "TEST subset per task used ONLY to fill the reported R-matrix; never "
                           "for tuning/early-stop/selection. Within-task sample-efficiency curve "
                           "uses a held-out-from-TRAIN eval split, never TEST.",
            "b4_regime": B4_REGIME, "b4_params": HOMEO_REGIMES[B4_REGIME],
            "augmentation_held_constant": AUG,
            "comparison": "B4 (homeostasis near_mod) vs conventional B0 at the SAME arch/capacity/"
                          "compute/task-order/replay (B4 adds ZERO trainable params -> capacity-"
                          "matched; identical epoch budget -> compute-matched). Paired per "
                          "(seed, ordering); ONLY the homeostasis seam differs.",
        },
        "config": vars(args),
        "six_metrics": "final_accuracy, forgetting, backward_transfer, forward_transfer, "
                       "sample_efficiency (examples-to-target), learning_stability "
                       "(across-task + across-seed spread). Reported SEPARATELY (multi-objective).",
        "determinism": "B0/CTRL uses no extra RNG; B4 is pure arithmetic (no RNG) -> same-device "
                       "the arms stay bit-for-bit aligned per (seed, ordering, replay) and two B0 "
                       "runs reproduce the same R-matrix. GPU != CPU bit-identical (cross-device "
                       "FP); all paired stats SAME-device.",
        "honesty": "TEST frozen; no tuning on the final eval; a null/negative (homeostasis does "
                   "NOT help CL) is reported straight. SHD is small (~400/class) -> class-IL "
                   "metrics are high-variance and partition-sensitive (Foundation Report §5); "
                   "SSC is the documented fallback if SHD CL proves unusable.",
        "_sequences": seqs,
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    if analysis is not None:
        out["analysis_b4_vs_b0"] = analysis
    tmp = args.out + ".tmp"
    with open(tmp, "w") as f:
        json.dump(out, f, indent=2)
    os.replace(tmp, args.out)


if __name__ == "__main__":
    main()
