"""EXP-SHDBENCH01 (MODIFY sub-step): STRENGTHEN the Phase-A recurrent B0 baseline.

Goal (ENGINEERING-UTILITY ONLY; no biological-fidelity claim; in-silico != biological):
lift the recurrent B0 TEST accuracy from the Phase-A ~55% toward the literature ~71%,
so the gated B1-B5 mechanism campaign runs against a literature-credible baseline.

Levers (all reuse-first, minimal):
  1. Light TRAIN-ONLY augmentation (temporal jitter + channel dropout [+ optional noise]).
  2. Surrogate-gradient steepness (SurrGradSpike.scale) swept in {5, 10, 20}.
  3. Count-vs-binary binning A/B (binarize=False recovers the ~28% extra spikes).
  4. A slightly longer / bounded schedule for the frozen config.

METHODOLOGY (non-negotiable):
  * ALL config selection on the VALIDATION split ONLY (stratified 90/10 of TRAIN, seed 0).
  * The official TEST set is NOT used for any selection/tuning/early-stopping.
  * Pick the single best config on VAL, FREEZE it, evaluate on TEST ONCE with >=3 seeds,
    report mean + t-CI (metrics.across_seed_ci) + per-seed + the honest val->test gap.
  * Augmentation is a training regularizer; it NEVER touches val/test data.
  * Recurrent arch kept comparable to Phase A B0 (hidden 128) -> drop-in B0.

BOUNDS: selection sweep capped at <= ~15 runs with a cumulative wall-clock guard; each
run early-stops + checkpoints; total bounded. Predeclared bounds are reported when hit.

Usage:
  python -m benchmark.run_modify --seeds 0 1 2
"""
import os
import json
import time
import argparse

import numpy as np

from . import shd_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import wilson_ci, across_seed_ci, synops, hardware_accounting_spec
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_shdbench01_modify.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_modify")      # gitignored (.research_data)

PHASE_A_RECURRENT_TEST = 0.5536     # Phase-A B0 headline (result_shdbench01_baseline.json)
LITERATURE_RECURRENT_TEST = 0.71    # Cramer et al. 2020 recurrent SNN SHD test accuracy
GO_TARGET = 0.68                    # "ideally >= ~68%" strengthened-baseline bar

# The augmentation recipe used by the "on" cells (cheap; Cramer-style).
AUG_ON = dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.0)


def _aug_cfg(on, binarize):
    if not on:
        return AugmentConfig(enabled=False)
    return AugmentConfig(enabled=True, binarize=binarize, **AUG_ON)


def _load_split(binarize, log=print):
    """Load TRAIN (-> train/val via stratified seed-0 split) for a given binning.

    Returns (Xtr, ytr, Xval, yval). TEST is NOT loaded here (leakage-proof by construction)."""
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=log)
    tr_idx, val_idx = D.stratified_val_split(ytr_full, val_frac=0.1, seed=0)
    return (Xtr_full[tr_idx], ytr_full[tr_idx],
            Xtr_full[val_idx], ytr_full[val_idx])


def select_best_config(train_val_by_bin, *, scales, aug_options, epochs, patience,
                       batch, lr, max_minutes, sweep_budget_min, threads, log=print):
    """VALIDATION-ONLY config selection. Takes NO test data (structurally leakage-free).

    `train_val_by_bin` maps binarize(bool) -> (Xtr, ytr, Xval, yval). Sweeps
    binning x augmentation x surrogate-scale, trains one seed-0 model per cell, and
    selects argmax VALIDATION accuracy. A cumulative wall-clock guard caps the sweep.

    Returns (best_config_dict, sweep_table, budget_note).
    """
    sweep = []
    t_sweep0 = time.time()
    budget_note = "sweep completed within budget"
    skipped = []
    cells = [(b, a, s) for b in (True, False) for a in aug_options for s in scales]
    for (binarize, aug_on, scale) in cells:
        elapsed_sweep = (time.time() - t_sweep0) / 60.0
        if elapsed_sweep >= sweep_budget_min:
            skipped.append({"binarize": binarize, "aug_on": aug_on, "surr_scale": scale})
            continue
        Xtr, ytr, Xval, yval = train_val_by_bin[binarize]
        aug = _aug_cfg(aug_on, binarize)
        tag = f"sweep_{'cnt' if not binarize else 'bin'}_aug{int(aug_on)}_sc{scale}"
        r = train_one(Xtr, ytr, Xval, yval, arch="recurrent", n_hidden=128, seed=0,
                      epochs=epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=scale, ckpt_tag=tag, log=log)
        r.pop("_model", None)
        cell = {
            "binarize": binarize, "aug_on": aug_on, "surr_scale": scale,
            "augment": aug.to_dict(),
            "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
            "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
            "train_minutes": r["train_minutes"],
        }
        sweep.append(cell)
        log(f"[sweep] bin={binarize} aug={aug_on} scale={scale} -> VAL {r['best_val_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")
    if skipped:
        budget_note = (f"sweep wall-clock guard ({sweep_budget_min} min) hit; "
                       f"{len(skipped)} cell(s) skipped: {skipped}")
        log(f"[sweep] BUDGET GUARD hit: skipped {len(skipped)} cell(s)")

    # selection: argmax validation accuracy (tie-break: simpler = binary, scale nearer 10)
    best = max(sweep, key=lambda c: (c["val_acc"], c["binarize"], -abs(c["surr_scale"] - 10)))
    best_config = {
        "arch": "recurrent", "n_hidden": 128,
        "binarize": best["binarize"], "aug_on": best["aug_on"],
        "surr_scale": best["surr_scale"], "augment": best["augment"],
        "selected_on": "validation_only", "selection_val_acc": best["val_acc"],
    }
    return best_config, sweep, budget_note


def evaluate_frozen_on_test(best_config, seeds, *, epochs, patience, batch, lr,
                            max_minutes, threads, log=print):
    """Train the FROZEN config for each seed and evaluate on the official TEST set ONCE each.

    TEST is loaded here and used only for the final reported number. Returns
    (per_run results, per_seed_test accs, scaling_records)."""
    binarize = best_config["binarize"]
    Xtr, ytr, Xval, yval = _load_split(binarize, log=log)
    Xte, yte = D.load_binned("test", binarize=binarize, log=log)     # FINAL eval only
    aug = _aug_cfg(best_config["aug_on"], binarize)
    runs, per_seed_test, scaling_records = [], [], []
    for seed in seeds:
        r = train_one(Xtr, ytr, Xval, yval, arch="recurrent", n_hidden=128, seed=seed,
                      epochs=epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=best_config["surr_scale"],
                      ckpt_tag=f"frozen_s{seed}", log=log)
        model = r.pop("_model")
        test_acc, test_rate = evaluate(model, Xte, yte, batch=batch)   # TEST — once
        r["test_acc"] = test_acc
        r["test_spike_rate"] = test_rate
        r["test_wilson_ci95"] = list(wilson_ci(test_acc, len(yte)))
        r["test_synops_hidden_per_sample"] = synops(test_rate, 128, 128, T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = epochs
        r["train_examples"] = int(len(ytr))
        r["val_test_gap"] = round(r["best_val_acc"] - test_acc, 4)
        runs.append(r)
        per_seed_test.append(test_acc)
        # passive scaling record (mechanisms=[] — these knobs are NOT biological mechanisms)
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=[], n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[frozen] seed{seed}: VAL {r['best_val_acc']:.4f} TEST {test_acc:.4f} "
            f"gap {r['val_test_gap']:+.4f} ({r['train_minutes']:.1f} min, {r['stopped_reason']})")
    return runs, per_seed_test, scaling_records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--scales", type=float, nargs="+", default=[5.0, 10.0, 20.0])
    ap.add_argument("--sweep_epochs", type=int, default=45)
    ap.add_argument("--sweep_patience", type=int, default=8)
    ap.add_argument("--sweep_max_minutes", type=float, default=5.0)
    ap.add_argument("--sweep_budget_min", type=float, default=50.0)
    ap.add_argument("--frozen_epochs", type=int, default=70)
    ap.add_argument("--frozen_patience", type=int, default=12)
    ap.add_argument("--frozen_max_minutes", type=float, default=8.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()

    # Load both binnings' TRAIN (-> train/val). TEST is loaded only inside the frozen eval.
    D.write_manifest(log=print)
    train_val_by_bin = {b: _load_split(b) for b in (True, False)}
    for b in (True, False):
        Xtr, ytr, Xval, yval = train_val_by_bin[b]
        print(f"[data bin={b}] train {len(ytr)} val {len(yval)}")

    # ---- VALIDATION-ONLY selection sweep -------------------------------------
    best_config, sweep, budget_note = select_best_config(
        train_val_by_bin, scales=args.scales, aug_options=[False, True],
        epochs=args.sweep_epochs, patience=args.sweep_patience, batch=args.batch,
        lr=args.lr, max_minutes=args.sweep_max_minutes,
        sweep_budget_min=args.sweep_budget_min, threads=args.threads)
    print(f"[FROZEN CONFIG] {json.dumps(best_config)}")

    # ---- FROZEN config: TEST once, >=3 seeds ---------------------------------
    frozen_runs, per_seed_test, scaling_records = evaluate_frozen_on_test(
        best_config, args.seeds, epochs=args.frozen_epochs, patience=args.frozen_patience,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)

    headline = across_seed_ci(per_seed_test)
    mean_val = float(np.mean([r["best_val_acc"] for r in frozen_runs]))
    val_test_gap = round(mean_val - headline["mean"], 4)

    go = headline["mean"] > PHASE_A_RECURRENT_TEST and headline["per_seed_min"] > PHASE_A_RECURRENT_TEST
    hit_target = headline["mean"] >= GO_TARGET
    decision = "GO" if go else "NO-GO"

    out = {
        "experiment": "EXP-SHDBENCH01 (MODIFY: strengthen recurrent B0 baseline)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != biological.",
        "methodology": {
            "selection": "VALIDATION-ONLY (stratified 90/10 of TRAIN, seed 0); TEST never used for selection.",
            "frozen_eval": "single best VAL config frozen, evaluated on official TEST once per seed (>=3 seeds).",
            "augmentation": "TRAIN minibatches only; strict no-op when disabled; never applied to val/test.",
            "arch": "recurrent LIF, hidden=128 (drop-in Phase-A B0).",
        },
        "config": vars(args),
        "aug_recipe_on": AUG_ON,
        "val_selection_sweep": sweep,
        "sweep_budget_note": budget_note,
        "frozen_config": best_config,
        "frozen_runs": frozen_runs,
        "frozen_mean_val_acc": mean_val,
        "headline_test_accuracy_across_seeds": headline,
        "val_test_gap_mean": val_test_gap,
        "comparisons": {
            "phase_a_recurrent_test": PHASE_A_RECURRENT_TEST,
            "literature_recurrent_test": LITERATURE_RECURRENT_TEST,
            "go_target": GO_TARGET,
            "strengthened_test_mean": headline["mean"],
            "delta_vs_phase_a": round(headline["mean"] - PHASE_A_RECURRENT_TEST, 4),
            "gap_to_literature": round(LITERATURE_RECURRENT_TEST - headline["mean"], 4),
        },
        "decision": {
            "go_nogo": decision,
            "hit_68_target": bool(hit_target),
            "criterion": "recurrent TEST clearly above Phase-A 55% (all seeds), ideally >= ~68%.",
            "all_seeds_above_phase_a": bool(headline["per_seed_min"] > PHASE_A_RECURRENT_TEST),
        },
        "literature_reference": {
            "source": "Cramer, Stoeckel, Baumbach, Billaudelle, Schmitt, Schemmel, Zenke (2020), "
                      "IEEE TNNLS 10.1109/TNNLS.2020.3044364.",
            "recurrent_snn_test_acc": "~71%",
            "augmented_recurrent_upper": "~83%",
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    # passive scaling log + dashboard (secondary observation; still single-size -> WATCH ONLY)
    added = SCALING.append_records(scaling_records)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print(f"HEADLINE strengthened TEST: {headline['mean']:.4f} +/- {headline['sem']:.4f} "
          f"(t-CI {headline['ci95']}) seeds={headline['per_seed']}")
    print(f"vs Phase-A {PHASE_A_RECURRENT_TEST:.3f} | literature {LITERATURE_RECURRENT_TEST:.3f} "
          f"| val->test gap {val_test_gap:+.4f} | DECISION {decision}")
    return out


if __name__ == "__main__":
    main()
