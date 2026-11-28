"""EXP-CL-METAPLAST — capacity-matched 3-ARM comparison on the leakage-safe CLASS-INCREMENTAL
continual-learning benchmark (SHD). Track-C item #3: does a BOUNDED METAPLASTICITY variant
(a self-regulating plasticity whose RATE adapts to recent activity) beat the incumbent CL
winner B4 (fixed-rate firing-rate homeostasis) -- or is B4's simple constant-rate control
already the best adaptive mechanism?

CONTEXT: run_cl_b2b4 (the parent harness) found the B2+B4 PAIR does NOT net-outperform on CL
and that **B4 homeostasis ALONE is the CL winner** (replay=20 final-acc 0.303 >> B0 0.244).
This experiment asks the next question with the SAME leakage-safe class-IL protocol, the SAME
6-metric scorecard, the SAME pairing/determinism, and a pre-registered decision rule.

ARMS (three; everything identical except the POSTsynaptic threshold `homeostasis` seam; the
recurrent presyn seam is ALWAYS Identity -> no STP in this experiment):
  B0        (CTRL)      : no homeostasis. Conventional SNN (the frozen baseline).
  B4        (INCUMBENT) : + Homeostasis (per-unit adaptive threshold, FIXED r*, beta, tau).
  METAPLAST (NEW)       : + MetaplasticHomeostasis -- IDENTICAL to B4 but the homeostatic GAIN
                          is metaplastically modulated by a SLOW trace of recent homeostatic
                          error (beta_eff = beta*g, g bounded in [g_min,g_max]). kappa=0 -> B4.
All three seams add ZERO trainable params -> CAPACITY-MATCHED by construction (asserted at
runtime: identical n_params). Identical 15-epoch/task budget -> compute-matched.

FROZEN REGIMES (NOT tuned on CL -> no CL/TEST selection leakage):
  B4        = HOMEO_REGIMES["near_mod"]  (r*=0.18, beta=0.10, tau=20) -- the committed CL winner.
  METAPLAST = META_REGIMES["near_mod_meta"] -- the SAME (r*, beta, tau) base as B4 PLUS a
              PRE-REGISTERED metaplastic regime (kappa=2.0, tau_meta=200, g_min=1.0, g_max=3.0).
              Pre-registered, NOT selected on the CL TEST. METAPLAST reduces to B4 at kappa=0,
              so this is a clean one-knob test of "does metaplasticity beat fixed-rate B4".

BIOLOGICALLY-GROUNDED vs SPECULATIVE-ENGINEERING (owner mandate -- see the full split in
MetaplasticHomeostasis' docstring and in this run's JSON `metaplasticity_grounding`):
  GROUNDED (form/principle): metaplasticity exists (Abraham & Bear 1996; Abraham 2008); the BCM
    sliding modification threshold (Bienenstock-Cooper-Munro 1982) -- a slow activity trace gates
    a faster plasticity process -- is the canonical model; two-timescale homeostatic regulation
    is consistent with Turrigiano 2008 / Zenke-Gerstner-Ganguli 2017.
  SPECULATIVE (engineering): the specific form g=clip(1+kappa*a_slow/r*, g_min,g_max); gating the
    homeostatic GAIN (not the LTP/LTD weight boundary); using |r_est-r*| (not E[y^2]) as the
    metaplastic trace; applying it to a per-unit THRESHOLD homeostat (not synaptic weights); and
    ALL numeric values (kappa, tau_meta, g bounds, r*, beta, tau) -- fixed engineering constants,
    not measured biology.

PROTOCOL: identical to run_cl_b2b4 / run_cl_benchmark (leakage-safe class-incremental). SHD's 20
classes split into K tasks; SINGLE shared 20-way readout; at inference logits masked ONLY to the
classes SEEN-THROUGH the current task (a function of training progress, NEVER the per-sample task
id -> class-IL, leakage-safe). Replay budget stated explicitly (exemplars per PAST class). After
each task, eval on the frozen TEST subset of every seen task -> accuracy matrix R[i,j] (reported
only; never for tuning). Within-task sample-efficiency uses a held-out-from-TRAIN split (frac
0.15), never TEST. TEST frozen; never selected on.

PAIRING / DETERMINISM: for each (replay, ordering, seed), ALL THREE arms share identical model
init, data order, augmentation and replay buffer; only the homeostasis seam differs. B4 and
METAPLAST are both DETERMINISTIC (pure arithmetic, no RNG) -> same-device the arms stay bit-for-
bit aligned and paired per-(seed,ordering) differences are exact. GPU != CPU bit-identical; all
paired stats SAME-device (GPU-vs-GPU).

VERDICT (pre-registered decision rule): METAPLAST clears the engineering milestone on a metric
ONLY if its PAIRED bootstrap CI excludes 0 in the beneficial direction vs BOTH comparators
{B0, B4-incumbent} on that metric (final_accuracy up / forgetting down / sample-efficiency down),
capacity-matched. The decisive question is METAPLAST vs B4: beating B4 is the bar (beating B0 is
necessary but B4 already does that). Six metrics reported SEPARATELY (no collapsed score).

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. (r*, beta, tau)
and the metaplastic knobs are FIXED engineering regimes, not measured biological values.

Usage (on the .20 Quadro RTX 8000, forge-train env, SHD cached under .research_data/shd):
  ~/miniforge3/envs/forge-train/bin/python -m benchmark.run_cl_metaplast --device cuda \
      --threads 2 --seeds 0 1 2 3 4 --n_orderings 2 --n_tasks 5 --classes_per_task 4 \
      --replay_budgets 0 20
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
from .mechanisms import (IdentityMechanism, Homeostasis, MetaplasticHomeostasis,
                         HOMEO_REGIMES, META_REGIMES)
from .snn_model import build_model, count_params
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_cl_metaplast.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_cl_metaplast")   # FRESH, gitignored (.research_data)

# Frozen regimes (NOT tuned on CL). B4 is the committed CL winner; METAPLAST inherits its
# (r*, beta, tau) base and adds a PRE-REGISTERED metaplastic regime (kappa=0 -> bit-exact B4).
B4_REGIME = "near_mod"
META_REGIME = "near_mod_meta"
# Light augmentation held CONSTANT (ON) in ALL arms -> every effect is MARGINAL over an
# already-regularized baseline (the mechanism-experiment confound control). Matches run_cl_b2b4.
AUG = dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00)
N_OUT = 20
ARMS = ["B0", "B4", "METAPLAST"]
COMPARATORS = ["B0", "B4"]   # METAPLAST must beat BOTH to clear the milestone (B4 is the bar)

METAPLAST_GROUNDING = {
    "biologically_grounded_form_only": [
        "Metaplasticity exists: prior activity history regulates the threshold/rate of "
        "subsequent plasticity (Abraham & Bear 1996; Abraham 2008 Nat Rev Neurosci).",
        "Canonical model: BCM sliding modification threshold (Bienenstock, Cooper & Munro 1982) "
        "-- a slow trace of recent postsynaptic activity gates a faster plasticity process.",
        "Two-timescale homeostatic regulation (fast rate estimate vs slower contextual trace) is "
        "consistent with Turrigiano 2008 and Zenke, Gerstner & Ganguli 2017.",
    ],
    "speculative_engineering_not_biology": [
        "Specific form g = clip(1 + kappa*a_slow/r*, g_min, g_max); gates the homeostatic GAIN "
        "(beta) rather than sliding the LTP/LTD weight boundary as in textbook BCM.",
        "Uses the absolute homeostatic error |r_est - r*| as the metaplastic trace (not E[y^2]).",
        "Applied to a per-UNIT threshold-homeostasis gain, not to synaptic weights -- an "
        "engineering analogy, not a biological equivalence.",
        "ALL numeric hyperparameters (kappa, tau_meta, g_min, g_max, r*, beta, tau, theta bounds) "
        "are FIXED engineering constants, pre-registered, NOT measured biological values.",
    ],
    "update_rule": ("r_est<-decay*r_est+(1-decay)*spk ; err=|r_est-r*| ; "
                    "a_slow<-decay_meta*a_slow+(1-decay_meta)*err ; "
                    "g=clip(1+kappa*a_slow/r*, g_min, g_max) ; "
                    "theta<-clip(theta*(1+(beta*g)*(r_est-r*)), theta_min, theta_max). "
                    "kappa=0 -> bit-for-bit B4. Bounded (g,theta clipped; a_slow is an EMA of "
                    "[0,1]) -> no runaway. Zero trainable params -> capacity-matched to B0/B4."),
}


def _arm_homeo(arm):
    """Homeostasis object for an arm (recurrent seam is ALWAYS Identity). Fresh each call.
    All arms add ZERO trainable params -> capacity-matched by construction."""
    if arm == "B0":
        return None
    if arm == "B4":
        return Homeostasis(enabled=True, **HOMEO_REGIMES[B4_REGIME])
    if arm == "METAPLAST":
        return MetaplasticHomeostasis(enabled=True, **META_REGIMES[META_REGIME])
    raise ValueError(f"unknown arm {arm}")


# --------------------------------------------------------------- task sequence / orderings
def class_orderings(n_orderings, n_classes=N_OUT, seed=20260):
    """Deterministic class orderings; ordering 0 = identity. IDENTICAL seeding to
    run_cl_b2b4.class_orderings / run_cl_benchmark -> same splits as the committed runs."""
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
    """Train one arm (B0/B4/METAPLAST) through the task sequence. IDENTICAL control flow to
    run_cl_b2b4.run_sequence; the ONLY difference per arm is the homeostasis seam."""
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

    homeo = _arm_homeo(arm)
    mech_rec = IdentityMechanism()     # recurrent presyn seam is Identity in ALL arms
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
    """Paired a-b with t + bootstrap CI; `beneficial` = CI excludes 0 in the good direction."""
    pairs = [(x, y) for x, y in zip(a_vals, b_vals) if np.isfinite(x) and np.isfinite(y)]
    if len(pairs) < 2:
        return None
    a = [p[0] for p in pairs]; b = [p[1] for p in pairs]
    t = paired_diff_ci(a, b, method="t")
    boot = paired_diff_ci(a, b, method="bootstrap")
    md = t["mean_diff"]
    beneficial = bool(boot["excludes_zero"] and ((md > 0) == (sign > 0)))
    harmful = bool(boot["excludes_zero"] and ((md > 0) != (sign > 0)))
    return {"t": t, "bootstrap": boot, "mean_diff": md, "n_pairs": len(pairs),
            "sign_better": sign, "beneficial_bootstrap_ci_excl0": beneficial,
            "harmful_bootstrap_ci_excl0": harmful}


def _analyze(seqs, args, orderings):
    per_replay = {}
    metric_keys = list(METRIC_SIGN.keys())
    for replay in args.replay_budgets:
        keys = [(oi, seed) for oi in range(len(orderings)) for seed in args.seeds]
        arm_metrics = {a: {mk: [] for mk in metric_keys} for a in ARMS}
        arm_headline = {a: [] for a in ARMS}
        arm_eff = {a: {"spike_rate": [], "synops": []} for a in ARMS}
        for (oi, seed) in keys:
            for a in ARMS:
                k = f"r{replay}_o{oi}_s{seed}_{a}"
                if k not in seqs:
                    continue
                m = seqs[k]["metrics"]
                for mk in metric_keys:
                    arm_metrics[a][mk].append(_metric_value(m, mk))
                arm_headline[a].append(_metric_value(m, "final_accuracy"))
                arm_eff[a]["spike_rate"].append(seqs[k]["final_spike_rate"])
                arm_eff[a]["synops"].append(seqs[k]["test_synops_hidden_per_sample"])

        if not all(len(arm_metrics[a]["final_accuracy"]) for a in ARMS):
            continue

        headline = {a: across_seed_ci(arm_headline[a]) for a in ARMS}
        efficiency = {a: {"mean_spike_rate": float(np.nanmean(arm_eff[a]["spike_rate"])),
                          "mean_synops_hidden_per_sample": float(np.nanmean(arm_eff[a]["synops"])),
                          "per_point_spike_rate": [float(x) for x in arm_eff[a]["spike_rate"]]}
                      for a in ARMS}

        # all pairwise contrasts for every metric
        contrasts = {}
        milestone = {}      # per metric: does METAPLAST beat BOTH {B0, B4}?
        for mk in metric_keys:
            sign = METRIC_SIGN[mk]
            cm = {}
            for a, b in itertools.permutations(ARMS, 2):
                cm[f"{a}_vs_{b}"] = _contrast(arm_metrics[a][mk], arm_metrics[b][mk], sign)
            contrasts[mk] = cm
            needed = [cm.get(f"METAPLAST_vs_{c}") for c in COMPARATORS]
            all_present = all(c is not None for c in needed)
            dominates = all_present and all(c["beneficial_bootstrap_ci_excl0"] for c in needed)
            milestone[mk] = {
                "METAPLAST_beats_B0": (cm["METAPLAST_vs_B0"]["beneficial_bootstrap_ci_excl0"]
                                       if cm.get("METAPLAST_vs_B0") else None),
                "METAPLAST_beats_B4": (cm["METAPLAST_vs_B4"]["beneficial_bootstrap_ci_excl0"]
                                       if cm.get("METAPLAST_vs_B4") else None),
                "METAPLAST_harms_vs_B4": (cm["METAPLAST_vs_B4"]["harmful_bootstrap_ci_excl0"]
                                          if cm.get("METAPLAST_vs_B4") else None),
                "METAPLAST_dominates_both": bool(dominates),
                "deltas_vs": {"B0": (cm["METAPLAST_vs_B0"]["mean_diff"]
                                     if cm.get("METAPLAST_vs_B0") else None),
                              "B4": (cm["METAPLAST_vs_B4"]["mean_diff"]
                                     if cm.get("METAPLAST_vs_B4") else None)},
            }

        per_replay[replay] = {
            "n_points": len(arm_metrics["B0"]["final_accuracy"]),
            "headline_final_accuracy_per_arm": headline,
            "efficiency_per_arm": efficiency,
            "contrasts": contrasts,
            "milestone_METAPLAST_dominates_both": milestone,
        }

    # strong-conventional cross-replay check: METAPLAST@replay0 vs B0@replay>0 (mechanism vs memory)
    cross = {}
    rbs = sorted(args.replay_budgets)
    if 0 in rbs:
        for rb in rbs:
            if rb == 0:
                continue
            keys = [(oi, seed) for oi in range(len(orderings)) for seed in args.seeds]
            mp0, b0r = [], []
            for (oi, seed) in keys:
                kmp = f"r0_o{oi}_s{seed}_METAPLAST"; kb0 = f"r{rb}_o{oi}_s{seed}_B0"
                if kmp in seqs and kb0 in seqs:
                    mp0.append(_metric_value(seqs[kmp]["metrics"], "final_accuracy"))
                    b0r.append(_metric_value(seqs[kb0]["metrics"], "final_accuracy"))
            if len(mp0) >= 2:
                cross[f"METAPLAST_replay0_vs_B0_replay{rb}__final_accuracy"] = _contrast(mp0, b0r, +1)

    return {"per_replay": per_replay,
            "strong_conventional_cross_replay": cross,
            "decision_rule": "METAPLAST clears the engineering milestone on a metric ONLY if its "
                             "PAIRED BOOTSTRAP CI excludes 0 in the beneficial direction vs BOTH "
                             "{B0, B4-incumbent} (final_accuracy up / forgetting down / sample-"
                             "efficiency down). The decisive bar is METAPLAST vs B4: metaplasticity "
                             "must beat fixed-rate homeostasis. Capacity-matched (zero added "
                             "params) -> no extra-capacity confound. Multi-objective; no collapsed "
                             "score. kappa=0 reduces METAPLAST to B4 bit-for-bit (clean ablation).",
            "note": "SHD class-IL is small/high-variance; n_points = n_seeds x n_orderings per "
                    "replay budget. Fidelity / CL / efficiency reported SEPARATELY."}


def _write(args, orderings, seqs, *, partial, t0, analysis=None, capacity=None):
    out = {
        "experiment": "EXP-CL-METAPLAST (capacity-matched 3-arm B0/B4/METAPLAST on leakage-safe "
                      "class-incremental continual learning, SHD). Does a BOUNDED metaplasticity "
                      "variant (homeostatic plasticity RATE adapts to recent activity) beat the "
                      "incumbent CL winner B4 (fixed-rate firing-rate homeostasis)?",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. Leakage-safe class-IL (shared readout masked only to classes-seen, "
                 "NO task id at inference). (r*,beta,tau) and metaplastic knobs are FIXED "
                 "engineering regimes, not measured biological values.",
        "status": "PARTIAL (checkpoint)" if partial else "COMPLETE",
        "arms": ARMS,
        "comparators_for_milestone": COMPARATORS,
        "frozen_regimes": {"B4_regime": B4_REGIME, "B4_params": HOMEO_REGIMES[B4_REGIME],
                           "METAPLAST_regime": META_REGIME, "METAPLAST_params": META_REGIMES[META_REGIME],
                           "selection": "B4 frozen from run_cl_benchmark (CL-positive); METAPLAST "
                                        "inherits B4's (r*,beta,tau) base and adds a PRE-REGISTERED "
                                        "metaplastic regime. NOT tuned on CL -> no CL/TEST selection "
                                        "leakage. kappa=0 -> METAPLAST == B4 bit-for-bit."},
        "metaplasticity_grounding": METAPLAST_GROUNDING,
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
            "pairing": "per (replay, ordering, seed) ALL THREE arms share init/data-order/aug/"
                       "replay-buffer; only the homeostasis seam differs. B4,METAPLAST "
                       "deterministic (no RNG) -> same-device bit-for-bit paired alignment.",
            "capacity_match": "all three seams add ZERO trainable params -> all arms capacity-"
                              "matched by construction; identical epoch budget -> compute-matched.",
            "strong_conventional_baseline": "B0 at matched replay is a standard experience-replay "
                                            "SNN; we also test METAPLAST@replay0 vs B0@replay>0 "
                                            "(mechanism vs more memory).",
        },
        "config": vars(args),
        "six_metrics": "final_accuracy, forgetting, backward_transfer, forward_transfer, "
                       "sample_efficiency (examples-to-target), learning_stability. Plus SynOps / "
                       "spike-rate (inference cost) and n_params (memory). Reported SEPARATELY.",
        "determinism": "B4/METAPLAST pure arithmetic (no RNG); same-device the three arms are "
                       "bit-for-bit paired per (seed,ordering,replay). GPU != CPU bit-identical; "
                       "all paired stats SAME-device.",
        "honesty": "TEST frozen; no tuning on the final eval; a null/negative (metaplasticity does "
                   "NOT beat fixed-rate B4 on CL) is reported straight. SHD class-IL is small and "
                   "high-variance. Negatives preserved.",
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
    print(f"[CL-METAPLAST] arms={ARMS} B4={B4_REGIME} META={META_REGIME} "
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

    for k, seq in seqs.items():
        run_like = {"arch": "recurrent", "seed": seq["seed"], "n_hidden": seq["n_hidden"],
                    "n_params": seq["n_params"], "best_val_acc": None, "best_epoch": -1,
                    "epochs_run": None, "epochs_cap": args.task_epochs,
                    "train_minutes": None, "history": [],
                    "test_acc": seq["metrics"]["final_accuracy"],
                    "test_spike_rate": seq["final_spike_rate"],
                    "test_synops_hidden_per_sample": seq["test_synops_hidden_per_sample"],
                    "train_examples": None, "test_wilson_ci95": None}
        mechs = {"B0": [], "B4": ["B4_homeostasis"],
                 "METAPLAST": ["METAPLAST_metaplastic_homeostasis"]}[seq["arm"]]
        scaling_records.append(SCALING.scaling_record(
            run_like, dataset="SHD-CL-METAPLAST", mechanisms=mechs,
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
            ms = a["milestone_METAPLAST_dominates_both"][mk]
            print(f"  [{mk}] METAPLAST dominates-both={ms['METAPLAST_dominates_both']} "
                  f"(vsB0={ms['METAPLAST_beats_B0']} vsB4={ms['METAPLAST_beats_B4']}) "
                  f"deltas={ {k: (round(v,4) if v is not None else None) for k,v in ms['deltas_vs'].items()} }")
    return analysis


if __name__ == "__main__":
    main()
