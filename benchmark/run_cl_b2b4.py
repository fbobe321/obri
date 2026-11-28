"""EXP-CL-B2B4 — capacity-matched 2x2 FACTORIAL on the leakage-safe CLASS-INCREMENTAL
continual-learning benchmark (SHD). FLAGSHIP continual-learning test of the owner's #1 want:

  Does B2 short-term plasticity (within-sequence memory) + B4 firing-rate homeostasis
  (adaptive stabilization) NET-OUTPERFORM BOTH mechanisms individually AND the B0 baseline
  on CONTINUAL LEARNING / SAMPLE EFFICIENCY -- not merely "B4 makes B2 less harmful"?

On single-task SHD the B2B4 combo was still BELOW B0 (run_interact_b4xb2: B4 only PARTIALLY
rescues B2). The CL hypothesis is that class-incremental CL is where STP's within-sequence
memory + homeostatic stabilization could become a NET benefit (more plasticity on each new
task + retention), so the right test is the full CL scorecard on a 2x2 factorial.

ARMS (four; everything identical except two INDEPENDENT, ZERO-trainable-param model seams):
  B0   (CTRL) : IdentityMechanism at the recurrent presyn seam, NO homeostasis. Conventional SNN.
  B2          : + ShortTermPlasticity (TM, FIXED regime) at the recurrent presyn seam.
  B4          : + Homeostasis (per-unit adaptive threshold, FIXED regime) at the postsyn seam.
  B2B4 (BOTH) : + STP at the recurrent seam AND homeostasis at the threshold seam.
Both seams add ZERO trainable params -> all four arms are CAPACITY-MATCHED by construction
(verified at runtime: identical n_params). Identical 15-epoch/task budget -> compute-matched.

FROZEN REGIMES (NOT tuned on CL -> no CL/TEST selection leakage):
  B2 = "mixed"    (U=0.25, tau_rec=0.15, tau_fac=0.10) -- the STP regime selected on the
                   speaker-disjoint VAL in run_interact_b4xb2 (argmax disjoint-val acc).
  B4 = "near_mod" (r*=0.18, beta=0.10, tau=20)         -- the homeostasis regime frozen for the
                   committed CL benchmark (run_cl_benchmark) from the speaker-disjoint-val
                   selection; already shown CL-positive there. So the B4-alone arm here is a
                   same-protocol CROSS-CHECK of the committed B4-vs-B0 CL result.

PROTOCOL: identical to run_cl_benchmark (leakage-safe class-incremental). SHD's 20 classes
split into K tasks; SINGLE shared 20-way readout; at inference logits masked ONLY to the
classes SEEN-THROUGH the current task (a function of training progress, NEVER the per-sample
task id -> class-IL, leakage-safe). Replay budget stated explicitly (exemplars per PAST class);
replay=0 is pure sequential finetuning. After each task, eval on the frozen TEST subset of every
seen task -> accuracy matrix R[i,j] (reported only; never for tuning). Within-task sample-
efficiency uses a held-out-from-TRAIN split, never TEST.

PAIRING / DETERMINISM: for each (replay, ordering, seed), ALL FOUR arms share identical model
init, data order, augmentation and replay buffer; only the seams differ. B2 and B4 are both
DETERMINISTIC (pure arithmetic, no RNG) -> same-device the arms stay bit-for-bit aligned and
paired per-(seed,ordering) differences are exact. GPU != CPU bit-identical; all paired stats
SAME-device (GPU-vs-GPU).

STRONG CONVENTIONAL BASELINE: B0 at matched replay IS a standard experience-replay SNN; B0 at
the HIGHER replay budget is the strongest conventional reference. We report (a) B2B4 vs B0 at
EACH replay budget and (b) whether B2B4 at replay=0 (mechanism, no extra memory) beats B0 at
replay>0 (more memory) -- so any mechanism "win" is vs a real baseline, not a strawman.

VERDICT: B2B4 clears the engineering milestone on a metric ONLY if its PAIRED bootstrap CI
excludes 0 in the beneficial direction vs ALL THREE of {B0, B2-alone, B4-alone} on that metric
(final_accuracy up / forgetting down / sample-efficiency down), capacity-matched. Extra-capacity
gains are impossible here (zero added params). Fidelity / CL / efficiency measures kept SEPARATE.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. (U,tau_rec,
tau_fac) and (r*,beta,tau) are FIXED engineering regimes, not measured biological values.

Usage (on the .20 Quadro RTX 8000):
  ~/miniforge3/envs/forge-train/bin/python -m benchmark.run_cl_b2b4 --device cuda --threads 2 \
      --seeds 0 1 2 3 4 --n_orderings 2 --n_tasks 5 --classes_per_task 4 --replay_budgets 0 20
"""
import os
import json
import time
import argparse
import itertools

import numpy as np
import torch

from . import shd_data as D
from .train import _to_tensor
from .augment import AugmentConfig, augment_batch
from .metrics import (across_seed_ci, paired_diff_ci, continual_learning_metrics,
                      synops, hardware_accounting_spec)
from .mechanisms import (ShortTermPlasticity, IdentityMechanism, Homeostasis,
                         STP_REGIMES, HOMEO_REGIMES)
from .snn_model import build_model, count_params
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_cl_b2b4.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_cl_b2b4")        # FRESH, gitignored (.research_data)

# Frozen regimes (speaker-disjoint-val selections; NOT tuned on CL).
B2_REGIME = "mixed"        # run_interact_b4xb2 val-selected STP regime
B4_REGIME = "near_mod"     # run_cl_benchmark frozen homeostasis regime (CL-positive)
STP_DT = 1e-2              # SNN step (10 ms); must match snn_model dt so TM taus are in seconds.
# Light augmentation held CONSTANT (ON) in ALL arms -> every effect is MARGINAL over an
# already-regularized baseline (the mechanism-experiment confound control).
AUG = dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00)
N_OUT = 20
ARMS = ["B0", "B2", "B4", "B2B4"]


def _arm_seams(arm):
    """(mechanism_rec, homeostasis) for an arm. Fresh instances each call. Both seams add
    ZERO trainable params -> capacity-matched across arms by construction."""
    stp = (arm in ("B2", "B2B4"))
    homeo = (arm in ("B4", "B2B4"))
    mech_rec = (ShortTermPlasticity(dt=STP_DT, enabled=True, **STP_REGIMES[B2_REGIME])
                if stp else IdentityMechanism())
    hs = Homeostasis(enabled=True, **HOMEO_REGIMES[B4_REGIME]) if homeo else None
    return mech_rec, hs


# --------------------------------------------------------------- task sequence / orderings
def class_orderings(n_orderings, n_classes=N_OUT, seed=20260):
    """Deterministic class orderings (permutations of 0..n_classes-1); ordering 0 = identity.
    IDENTICAL seeding to run_cl_benchmark.class_orderings -> same splits as the committed run."""
    orders = [list(range(n_classes))]
    rng = np.random.default_rng(seed)
    while len(orders) < n_orderings:
        p = rng.permutation(n_classes).tolist()
        if p not in orders:
            orders.append(p)
    return orders[:n_orderings]


def task_classes(ordering, n_tasks, classes_per_task):
    assert n_tasks * classes_per_task <= len(ordering), "too many tasks x classes for 20 classes"
    return [list(ordering[t * classes_per_task:(t + 1) * classes_per_task]) for t in range(n_tasks)]


def _subset(X, y, classes):
    m = np.isin(y, list(classes))
    return X[m], y[m]


def _stratified_eval_split(y, frac, seed):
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
    """Accuracy with the shared readout MASKED to `allowed_classes` only (a property of
    training progress = classes-seen, NOT the per-sample task id -> leakage-safe class-IL)."""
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
                 task_epochs, batch, lr, replay_budget, max_minutes_task,
                 n_hidden, device, log=print):
    """Train one arm (B0/B2/B4/B2B4) through the task sequence. IDENTICAL control flow to
    run_cl_benchmark.run_sequence; the ONLY difference is both seams are installed per `arm`."""
    K = len(tasks)
    aug = AugmentConfig(enabled=True, binarize=True, **AUG)

    te_sub = [_subset(Xte, yte, c) for c in tasks]
    tr_sub = [_subset(Xtr_full, ytr_full, c) for c in tasks]

    seen = []
    R = np.zeros((K, K), dtype=float)
    pre_exposure = [None] * K
    R_random = [None] * K
    within_curves = []
    buffer_X, buffer_y = [], []

    mech_rec, homeo = _arm_seams(arm)
    torch.manual_seed(seed); np.random.seed(seed)
    model = build_model(arch="recurrent", n_hidden=n_hidden, n_out=N_OUT, seed=seed,
                        mechanism_rec=mech_rec, homeostasis=homeo).to(device)
    opt = torch.optim.Adam(model.parameters(), lr=lr, betas=(0.9, 0.999))
    loss_fn = torch.nn.CrossEntropyLoss()

    # random-init forward-transfer baseline on EACH task (before any training)
    for j in range(K):
        Xtej, ytej = te_sub[j]
        mask_j = sorted(set(seen) | set(tasks[j]))
        R_random[j] = masked_accuracy(model, Xtej, ytej, mask_j, batch, device)

    spike_rates = []
    for i, cls_i in enumerate(tasks):
        Xi, yi = tr_sub[i]
        tr_idx, ev_idx = _stratified_eval_split(yi, frac=0.15, seed=1000 + i)
        Xi_tr, yi_tr = Xi[tr_idx], yi[tr_idx]
        Xi_ev, yi_ev = Xi[ev_idx], yi[ev_idx]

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
            order = np.random.default_rng(seed * 1000 + i * 97 + ep).permutation(len(yi_tr))
            have_buf = replay_budget > 0 and len(buffer_y) > 0
            if have_buf:
                bufX = np.concatenate(buffer_X); bufY = np.concatenate(buffer_y)
            for s in range(0, len(order), batch):
                j = order[s:s + batch]
                xb_np, yb_np = Xi_tr[j], yi_tr[j]
                if have_buf:
                    rb = np.random.default_rng(seed * 7919 + i * 131 + ep * 17 + s).integers(
                        0, len(bufY), size=min(batch, len(bufY)))
                    xb_np = np.concatenate([xb_np, bufX[rb]])
                    yb_np = np.concatenate([yb_np, bufY[rb]])
                xb = _to_tensor(xb_np)
                g = torch.Generator().manual_seed(seed * 100003 + i * 1009 + ep * 101 + s)
                xb = augment_batch(xb, aug, g).to(device)
                yb = torch.from_numpy(yb_np).long().to(device)
                opt.zero_grad()
                loss = loss_fn(model(xb), yb)
                loss.backward(); opt.step()
                examples_seen += len(j)
            acc_ev = masked_accuracy(model, Xi_ev, yi_ev, seen_after_i, batch, device)
            curve.append({"epoch": ep, "examples": int(examples_seen), "acc": float(acc_ev)})
            spike_rates.append(float(getattr(model, "last_spike_rate", float("nan"))))
            if (time.time() - t0) / 60.0 >= max_minutes_task:
                break
        within_curves.append(curve)

        seen = seen_after_i
        for j in range(i + 1):
            Xtej, ytej = te_sub[j]
            R[i, j] = masked_accuracy(model, Xtej, ytej, seen, batch, device)
        if i >= 1 and pre_exposure[i] is not None:
            R[i - 1, i] = pre_exposure[i]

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

    # inference-time cost: final-model spike rate on the full TEST set (seen-all mask) + SynOps
    @torch.no_grad()
    def _final_rate():
        model.eval()
        rates = []
        for s in range(0, len(yte), batch):
            xb = _to_tensor(Xte[s:s + batch]).to(device)
            model(xb)
            rates.append(float(getattr(model, "last_spike_rate", float("nan"))))
        return float(np.nanmean(rates))

    final_rate = _final_rate()
    n_params = count_params(model)
    return {
        "R": R.tolist(),
        "R_random": [float(x) if x is not None else None for x in R_random],
        "pre_exposure": [float(x) if x is not None else None for x in pre_exposure],
        "within_task_curves": within_curves,
        "final_spike_rate": final_rate,
        "mean_train_spike_rate": float(np.nanmean(spike_rates)) if spike_rates else float("nan"),
        "test_synops_hidden_per_sample": synops(final_rate, n_hidden, n_hidden, T=D.DEFAULT_T, batch=1),
        "n_params": int(n_params),
        "n_hidden": n_hidden,
    }


def _metrics_for(seq):
    R = np.asarray(seq["R"], dtype=float)
    rr = [x if x is not None else 0.0 for x in seq["R_random"]]
    return continual_learning_metrics(R, R_random=rr, within_task_curves=seq["within_task_curves"])


# --------------------------------------------------------------- contrast helpers
# beneficial sign per metric: +1 => higher is better; -1 => lower is better.
METRIC_SIGN = {"final_accuracy": +1, "forgetting": -1, "backward_transfer": +1,
               "sample_efficiency": -1, "forward_transfer": +1}


def _metric_value(m, key):
    if key == "sample_efficiency":
        s = m.get("sample_efficiency")
        if not s or s.get("mean_examples_to_target") is None:
            return np.nan
        return float(s["mean_examples_to_target"])
    v = m.get(key)
    return float(v) if v is not None else np.nan


def _contrast(a_vals, b_vals, sign):
    """Paired a-b with t + bootstrap CI; `beneficial` = CI excludes 0 in the good direction.
    sign=+1: a better => a-b>0; sign=-1: a better => a-b<0 (reported as beneficial)."""
    pairs = [(x, y) for x, y in zip(a_vals, b_vals) if np.isfinite(x) and np.isfinite(y)]
    if len(pairs) < 2:
        return None
    a = [p[0] for p in pairs]; b = [p[1] for p in pairs]
    t = paired_diff_ci(a, b, method="t")
    boot = paired_diff_ci(a, b, method="bootstrap")
    md = t["mean_diff"]
    # beneficial if the effect is in the good direction AND the bootstrap CI excludes 0
    beneficial = bool(boot["excludes_zero"] and ((md > 0) == (sign > 0)))
    harmful = bool(boot["excludes_zero"] and ((md > 0) != (sign > 0)))
    return {"t": t, "bootstrap": boot, "mean_diff": md, "n_pairs": len(pairs),
            "sign_better": sign, "beneficial_bootstrap_ci_excl0": beneficial,
            "harmful_bootstrap_ci_excl0": harmful}


def _analyze(seqs, args, orderings):
    per_replay = {}
    metric_keys = list(METRIC_SIGN.keys())
    for replay in args.replay_budgets:
        # collect per-arm metric vectors aligned by (ordering, seed)
        keys = [(oi, seed) for oi in range(len(orderings)) for seed in args.seeds]
        arm_metrics = {a: {mk: [] for mk in metric_keys} for a in ARMS}
        arm_headline = {a: [] for a in ARMS}       # final_accuracy per point (for headline CI)
        arm_eff = {a: {"spike_rate": [], "synops": []} for a in ARMS}
        aligned = {a: True for a in ARMS}
        for (oi, seed) in keys:
            for a in ARMS:
                k = f"r{replay}_o{oi}_s{seed}_{a}"
                if k not in seqs:
                    aligned[a] = False
                    continue
                m = seqs[k]["metrics"]
                for mk in metric_keys:
                    arm_metrics[a][mk].append(_metric_value(m, mk))
                arm_headline[a].append(_metric_value(m, "final_accuracy"))
                arm_eff[a]["spike_rate"].append(seqs[k]["final_spike_rate"])
                arm_eff[a]["synops"].append(seqs[k]["test_synops_hidden_per_sample"])

        if not all(len(arm_metrics[a]["final_accuracy"]) for a in ARMS):
            continue

        # per-arm headline (across (ordering,seed) points)
        headline = {a: across_seed_ci(arm_headline[a]) for a in ARMS}
        efficiency = {a: {"mean_spike_rate": float(np.nanmean(arm_eff[a]["spike_rate"])),
                          "mean_synops_hidden_per_sample": float(np.nanmean(arm_eff[a]["synops"])),
                          "per_point_spike_rate": [float(x) for x in arm_eff[a]["spike_rate"]]}
                      for a in ARMS}

        # all pairwise contrasts for every metric
        contrasts = {}
        milestone = {}      # per metric: does B2B4 beat ALL of {B0,B2,B4}?
        for mk in metric_keys:
            sign = METRIC_SIGN[mk]
            cm = {}
            for a, b in itertools.permutations(ARMS, 2):
                cm[f"{a}_vs_{b}"] = _contrast(arm_metrics[a][mk], arm_metrics[b][mk], sign)
            contrasts[mk] = cm
            needed = [cm.get("B2B4_vs_B0"), cm.get("B2B4_vs_B2"), cm.get("B2B4_vs_B4")]
            all_present = all(c is not None for c in needed)
            dominates = all_present and all(c["beneficial_bootstrap_ci_excl0"] for c in needed)
            milestone[mk] = {
                "B2B4_beats_B0": (needed[0]["beneficial_bootstrap_ci_excl0"] if needed[0] else None),
                "B2B4_beats_B2": (needed[1]["beneficial_bootstrap_ci_excl0"] if needed[1] else None),
                "B2B4_beats_B4": (needed[2]["beneficial_bootstrap_ci_excl0"] if needed[2] else None),
                "B2B4_dominates_all_three": bool(dominates),
                "deltas_vs": {"B0": needed[0]["mean_diff"] if needed[0] else None,
                              "B2": needed[1]["mean_diff"] if needed[1] else None,
                              "B4": needed[2]["mean_diff"] if needed[2] else None},
            }

        # interaction term on final_accuracy (super-additivity of the pair), paired per point
        b0 = arm_metrics["B0"]["final_accuracy"]; b2 = arm_metrics["B2"]["final_accuracy"]
        b4 = arm_metrics["B4"]["final_accuracy"]; bb = arm_metrics["B2B4"]["final_accuracy"]
        if all(len(v) == len(b0) for v in (b2, b4, bb)) and len(b0) >= 2:
            inter = [bb[i] - b2[i] - b4[i] + b0[i] for i in range(len(b0))]
            interaction = {"per_point": [float(x) for x in inter],
                           "t": paired_diff_ci(inter, [0.0] * len(inter), method="t"),
                           "bootstrap": paired_diff_ci(inter, [0.0] * len(inter), method="bootstrap")}
        else:
            interaction = None

        per_replay[replay] = {
            "n_points": len(b0),
            "headline_final_accuracy_per_arm": headline,
            "efficiency_per_arm": efficiency,
            "contrasts": contrasts,
            "milestone_B2B4_dominates_all_three": milestone,
            "interaction_final_accuracy_B2B4_minus_B2_minus_B4_plus_B0": interaction,
        }

    # strong-conventional cross-replay check: B2B4@replay0 vs B0@replay>0 (mechanism vs memory)
    cross = {}
    rbs = sorted(args.replay_budgets)
    if 0 in rbs:
        for rb in rbs:
            if rb == 0:
                continue
            keys = [(oi, seed) for oi in range(len(orderings)) for seed in args.seeds]
            bb0, b0r = [], []
            for (oi, seed) in keys:
                kbb = f"r0_o{oi}_s{seed}_B2B4"; kb0 = f"r{rb}_o{oi}_s{seed}_B0"
                if kbb in seqs and kb0 in seqs:
                    bb0.append(_metric_value(seqs[kbb]["metrics"], "final_accuracy"))
                    b0r.append(_metric_value(seqs[kb0]["metrics"], "final_accuracy"))
            if len(bb0) >= 2:
                cross[f"B2B4_replay0_vs_B0_replay{rb}__final_accuracy"] = _contrast(bb0, b0r, +1)

    return {"per_replay": per_replay,
            "strong_conventional_cross_replay": cross,
            "decision_rule": "B2B4 clears the engineering milestone on a metric ONLY if its "
                             "PAIRED BOOTSTRAP CI excludes 0 in the beneficial direction vs ALL "
                             "THREE of {B0, B2-alone, B4-alone} (final_accuracy up / forgetting "
                             "down / sample-efficiency down). Capacity-matched (zero added params) "
                             "-> no extra-capacity confound. Multi-objective; no collapsed score.",
            "note": "SHD class-IL is small/high-variance; n_points = n_seeds x n_orderings per "
                    "replay budget. Fidelity / CL / efficiency reported SEPARATELY."}


def _write(args, orderings, seqs, *, partial, t0, analysis=None, capacity=None):
    out = {
        "experiment": "EXP-CL-B2B4 (capacity-matched 2x2 factorial B0/B2/B4/B2B4 on leakage-safe "
                      "class-incremental continual learning, SHD). Does STP + homeostasis NET-"
                      "outperform BOTH mechanisms alone AND B0 on CL / sample-efficiency?",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. Leakage-safe class-IL (shared readout masked only to classes-seen, "
                 "NO task id at inference). (U,tau_rec,tau_fac)/(r*,beta,tau) are FIXED engineering "
                 "regimes, not measured biological values.",
        "status": "PARTIAL (checkpoint)" if partial else "COMPLETE",
        "arms": ARMS,
        "frozen_regimes": {"B2_regime": B2_REGIME, "B2_params": STP_REGIMES[B2_REGIME],
                           "B4_regime": B4_REGIME, "B4_params": HOMEO_REGIMES[B4_REGIME],
                           "selection": "both frozen from the speaker-disjoint VAL (B2 from "
                                        "run_interact_b4xb2, B4 from run_cl_benchmark); NOT tuned "
                                        "on CL -> no CL/TEST selection leakage. B4-alone arm is a "
                                        "same-protocol cross-check of the committed B4-vs-B0 CL."},
        "protocol": {
            "type": "class-incremental, single shared 20-way readout, NO task-id at inference",
            "leakage_safety": "logits masked ONLY to classes SEEN-THROUGH-current-task (identical "
                              "for every test sample; a function of training progress, never the "
                              "per-sample task id).",
            "n_tasks": args.n_tasks, "classes_per_task": args.classes_per_task,
            "orderings": orderings,
            "replay_budgets_exemplars_per_past_class": args.replay_budgets,
            "task_epochs": args.task_epochs, "no_val_early_stop": True,
            "augmentation_held_constant": AUG,
            "pairing": "per (replay, ordering, seed) ALL FOUR arms share init/data-order/aug/"
                       "replay-buffer; only the two seams differ. B2,B4 deterministic (no RNG) -> "
                       "same-device bit-for-bit paired alignment.",
            "capacity_match": "both seams add ZERO trainable params -> all arms capacity-matched "
                              "by construction; identical epoch budget -> compute-matched.",
            "strong_conventional_baseline": "B0 at matched replay is a standard experience-replay "
                                            "SNN; B0 at the highest replay is the strongest "
                                            "conventional reference; we also test B2B4@replay0 vs "
                                            "B0@replay>0 (mechanism vs more memory).",
        },
        "config": vars(args),
        "six_metrics": "final_accuracy, forgetting, backward_transfer, forward_transfer, "
                       "sample_efficiency (examples-to-target), learning_stability. Plus SynOps / "
                       "spike-rate (inference cost) and n_params (memory). Reported SEPARATELY.",
        "determinism": "B2/B4 pure arithmetic (no RNG); same-device the four arms are bit-for-bit "
                       "paired per (seed,ordering,replay). GPU != CPU bit-identical; all paired "
                       "stats SAME-device.",
        "honesty": "TEST frozen; no tuning on the final eval; a null/negative (the pair does NOT "
                   "net-outperform both mechanisms and B0 on CL) is reported straight. SHD class-"
                   "IL is small and high-variance.",
        "_sequences": seqs,
        "hardware_accounting": hardware_accounting_spec(),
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
    ap.add_argument("--n_tasks", type=int, default=5)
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
    orderings = class_orderings(args.n_orderings)
    print(f"[CL-B2B4] arms={ARMS} B2={B2_REGIME} B4={B4_REGIME} "
          f"orderings={[o[:6] for o in orderings]}.. n_tasks={args.n_tasks} "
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

    def seq_key(replay, oi, seed, arm):
        return f"r{replay}_o{oi}_s{seed}_{arm}"

    scaling_records = []
    for replay in args.replay_budgets:
        for oi, ordering in enumerate(orderings):
            tasks = task_classes(ordering, args.n_tasks, args.classes_per_task)
            for seed in args.seeds:
                for arm in ARMS:
                    k = seq_key(replay, oi, seed, arm)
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
                    seq["tasks"] = tasks
                    seq["metrics"] = _metrics_for(seq)
                    seqs[k] = seq
                    _write(args, orderings, seqs, partial=True, t0=t0)
                    print(f"[done seq] {k}: final_acc={seq['metrics']['final_accuracy']:.4f} "
                          f"forget={seq['metrics']['forgetting']:.4f} "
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
    for k, seq in seqs.items():
        run_like = {"arch": "recurrent", "seed": seq["seed"], "n_hidden": seq["n_hidden"],
                    "n_params": seq["n_params"], "best_val_acc": None, "best_epoch": -1,
                    "epochs_run": None, "epochs_cap": args.task_epochs,
                    "train_minutes": None, "history": [],
                    "test_acc": seq["metrics"]["final_accuracy"],
                    "test_spike_rate": seq["final_spike_rate"],
                    "test_synops_hidden_per_sample": seq["test_synops_hidden_per_sample"],
                    "train_examples": None, "test_wilson_ci95": None}
        mechs = {"B0": [], "B2": ["B2_short_term_plasticity"], "B4": ["B4_homeostasis"],
                 "B2B4": ["B2_short_term_plasticity", "B4_homeostasis"]}[seq["arm"]]
        scaling_records.append(SCALING.scaling_record(
            run_like, dataset="SHD-CL-B2B4", mechanisms=mechs,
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

    for replay, a in analysis["per_replay"].items():
        print(f"=== replay={replay} (n_points={a['n_points']}) ===")
        h = a["headline_final_accuracy_per_arm"]
        print("  final_acc: " + " | ".join(f"{arm} {h[arm]['mean']:.4f}" for arm in ARMS))
        for mk in ("final_accuracy", "forgetting", "sample_efficiency"):
            ms = a["milestone_B2B4_dominates_all_three"][mk]
            print(f"  [{mk}] B2B4 dominates-all-three={ms['B2B4_dominates_all_three']} "
                  f"(vsB0={ms['B2B4_beats_B0']} vsB2={ms['B2B4_beats_B2']} vsB4={ms['B2B4_beats_B4']}) "
                  f"deltas={ {k: (round(v,4) if v is not None else None) for k,v in ms['deltas_vs'].items()} }")
    return analysis


if __name__ == "__main__":
    main()
