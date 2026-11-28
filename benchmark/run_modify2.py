"""EXP-SHDBENCH01 (MODIFY2): strengthen the recurrent B0 baseline using a
SPEAKER-DISJOINT validation split so augmentation is val-SELECTABLE without test leakage.

WHY (fix for the prior MODIFY NO-GO, commit 622b51c):
  The prior selection carved val from TRAIN with a stratified split -> val shared ALL 10
  train speakers, so it was BLIND to SHD's held-out-speaker generalization gap. SHD's
  TEST is a set of *different speakers*; the train->test gap is a GENERALIZATION gap.
  Augmentation (the literature's 71%->83% lever) targets unseen-speaker generalization,
  so a speaker-sharing val never selects it. Here the val is SPEAKER-DISJOINT: ~2 of the
  10 train speakers are held out ENTIRELY for validation. If augmentation genuinely helps
  generalization, it is now selectable -- and the official TEST set is STILL never used
  for any selection/tuning/early-stopping.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological.

METHODOLOGY (non-negotiable):
  * SELECTION on the SPEAKER-DISJOINT val ONLY (held-out train speakers). TEST untouched.
  * Early stopping (in the sweep) uses that speaker-disjoint val.
  * Pick the single best config on the disjoint val, FREEZE it (incl. the epoch budget),
    then refit on ALL 10 TRAIN speakers for that frozen epoch budget and evaluate on the
    official TEST set ONCE per seed with >=5 seeds. Report mean + t-CI + per-seed and the
    speaker-disjoint-val -> test gap (a key proxy-faithfulness diagnostic).
  * Augmentation is a TRAIN-only regularizer; NEVER applied to val/test.
  * Recurrent arch hidden=128 -> drop-in B0 for the B1-B5 mechanism matrix.

BOUNDS: sweep capped to <= ~12 runs with a cumulative wall-clock guard; each run
early-stops + checkpoints; final seeds bounded. Predeclared bounds are reported if hit.

Usage:
  .venv/bin/python -m benchmark.run_modify2 --seeds 0 1 2 3 4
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
RESULT = os.path.join(HERE, "result_shdbench01_modify2.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_modify2")        # gitignored (.research_data)

PHASE_A_RECURRENT_TEST = 0.5536     # Phase-A B0 headline (result_shdbench01_baseline.json)
PRIOR_MODIFY_TEST = 0.5857          # prior MODIFY (stratified-val) headline, NO-GO
PRIOR_MODIFY_GAP = 0.1811           # prior MODIFY stratified-val -> test gap
LITERATURE_RECURRENT_TEST = 0.71    # Cramer et al. 2020 recurrent SNN SHD test accuracy
GO_TARGET = 0.68                    # "ideally >= ~68%" strengthened-baseline bar

# Augmentation recipes tried in the "on" sweep cells (cheap; Cramer-style, TRAIN-only).
AUG_RECIPES = {
    "off":   dict(jitter_bins=0, channel_drop_prob=0.00, noise_prob=0.00),
    "light": dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
    "med":   dict(jitter_bins=3, channel_drop_prob=0.15, noise_prob=0.02),
}


def _aug_cfg(name, binarize):
    r = AUG_RECIPES[name]
    if name == "off":
        return AugmentConfig(enabled=False)
    return AugmentConfig(enabled=True, binarize=binarize, **r)


def _load_train_and_speakers(binarize, log=print):
    """Load TRAIN binned X/y + per-sample speaker ids. TEST is NOT loaded here."""
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=log)
    speakers = D.load_speakers("train")
    assert len(speakers) == len(ytr_full), "speaker/label length mismatch"
    return Xtr_full, ytr_full, speakers


def select_best_config(Xtr_red, ytr_red, Xval, yval, *, binarize, scales, aug_names,
                       epochs, patience, batch, lr, max_minutes, sweep_budget_min,
                       threads, log=print):
    """SPEAKER-DISJOINT-VAL-ONLY config selection. Takes NO test data.

    Sweeps augmentation x surrogate-scale on the reduced-train partition, early-stopping
    on the speaker-disjoint val, and selects argmax DISJOINT-VAL accuracy. A cumulative
    wall-clock guard caps the sweep. Returns (best_config, sweep_table, budget_note)."""
    sweep = []
    t0 = time.time()
    budget_note = "sweep completed within budget"
    skipped = []
    cells = [(a, s) for a in aug_names for s in scales]
    for (aug_name, scale) in cells:
        if (time.time() - t0) / 60.0 >= sweep_budget_min:
            skipped.append({"aug": aug_name, "surr_scale": scale})
            continue
        aug = _aug_cfg(aug_name, binarize)
        tag = f"sweep_sd_aug{aug_name}_sc{scale}"
        r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=128, seed=0,
                      epochs=epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=scale, ckpt_tag=tag, log=log)
        r.pop("_model", None)
        sweep.append({
            "aug": aug_name, "aug_on": aug_name != "off", "surr_scale": scale,
            "augment": aug.to_dict(),
            "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
            "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
            "train_minutes": r["train_minutes"],
        })
        log(f"[sweep-SD] aug={aug_name} scale={scale} -> DISJOINT-VAL "
            f"{r['best_val_acc']:.4f} ({r['train_minutes']:.1f} min, {r['stopped_reason']})")
    if skipped:
        budget_note = (f"sweep wall-clock guard ({sweep_budget_min} min) hit; "
                       f"{len(skipped)} cell(s) skipped: {skipped}")
        log(f"[sweep-SD] BUDGET GUARD hit: skipped {len(skipped)} cell(s)")

    # selection: argmax disjoint-val accuracy (tie-break: no-aug simpler, scale nearer 10)
    best = max(sweep, key=lambda c: (c["val_acc"], not c["aug_on"], -abs(c["surr_scale"] - 10)))
    best_config = {
        "arch": "recurrent", "n_hidden": 128, "binarize": binarize,
        "aug": best["aug"], "aug_on": best["aug_on"], "surr_scale": best["surr_scale"],
        "augment": best["augment"],
        "selected_on": "speaker_disjoint_val_only",
        "selection_val_acc": best["val_acc"],
        "selection_best_epoch": best["best_epoch"],
    }
    return best_config, sweep, budget_note


def evaluate_frozen_on_test(best_config, seeds, *, Xtr_full, ytr_full, frozen_epochs,
                            batch, lr, max_minutes, threads, log=print):
    """Refit the FROZEN config on ALL 10 TRAIN speakers (no val monitor, fixed epoch
    budget from the disjoint-val selection) for each seed, then evaluate on the official
    TEST set ONCE each. TEST is loaded here and used only for the final reported number."""
    binarize = best_config["binarize"]
    Xte, yte = D.load_binned("test", binarize=binarize, log=log)      # FINAL eval only
    aug = _aug_cfg(best_config["aug"], binarize)
    runs, per_seed_test, scaling_records = [], [], []
    for seed in seeds:
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=128,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr,
                      patience=10**9, max_minutes=max_minutes, ckpt_dir=CKPT_DIR,
                      n_threads=threads, augment=aug, surr_scale=best_config["surr_scale"],
                      ckpt_tag=f"frozen_sd_s{seed}", log=log)
        model = r.pop("_model")
        test_acc, test_rate = evaluate(model, Xte, yte, batch=batch)   # TEST — once
        r["test_acc"] = test_acc
        r["test_spike_rate"] = test_rate
        r["test_wilson_ci95"] = list(wilson_ci(test_acc, len(yte)))
        r["test_synops_hidden_per_sample"] = synops(test_rate, 128, 128, T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr_full))
        r["sd_val_test_gap"] = round(best_config["selection_val_acc"] - test_acc, 4)
        runs.append(r)
        per_seed_test.append(test_acc)
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=[], n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[frozen-SD] seed{seed}: TEST {test_acc:.4f} "
            f"SDval->test gap {r['sd_val_test_gap']:+.4f} "
            f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")
    return runs, per_seed_test, scaling_records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--scales", type=float, nargs="+", default=[5.0, 10.0])
    ap.add_argument("--aug_names", type=str, nargs="+", default=["off", "light", "med"])
    ap.add_argument("--binarize", type=int, default=1)      # 1=binary (Phase-A default)
    ap.add_argument("--n_val_speakers", type=int, default=2)
    ap.add_argument("--split_seed", type=int, default=0)
    ap.add_argument("--sweep_epochs", type=int, default=45)
    ap.add_argument("--sweep_patience", type=int, default=8)
    ap.add_argument("--sweep_max_minutes", type=float, default=6.0)
    ap.add_argument("--sweep_budget_min", type=float, default=55.0)
    ap.add_argument("--frozen_epochs", type=int, default=0)  # 0 => freeze from selection
    ap.add_argument("--frozen_epochs_cap", type=int, default=40)
    ap.add_argument("--frozen_max_minutes", type=float, default=8.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)

    D.write_manifest(log=print)
    Xtr_full, ytr_full, speakers = _load_train_and_speakers(binarize)

    # ---- SPEAKER-DISJOINT split (faithful unseen-speaker proxy; TEST untouched) ------
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=args.n_val_speakers, seed=args.split_seed)
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    assert set(split_info["val_speakers"]).isdisjoint(split_info["train_speakers"])
    print(f"[speaker-disjoint] train speakers {split_info['train_speakers']} "
          f"({len(ytr_red)} trials) | val speakers {split_info['val_speakers']} "
          f"({len(yval)} trials) | classes both sides: {split_info['all_classes_both_sides']}")

    # ---- SPEAKER-DISJOINT-VAL-ONLY selection sweep ----------------------------------
    best_config, sweep, budget_note = select_best_config(
        Xtr_red, ytr_red, Xval, yval, binarize=binarize, scales=args.scales,
        aug_names=args.aug_names, epochs=args.sweep_epochs, patience=args.sweep_patience,
        batch=args.batch, lr=args.lr, max_minutes=args.sweep_max_minutes,
        sweep_budget_min=args.sweep_budget_min, threads=args.threads)
    aug_selected = best_config["aug_on"]
    print(f"[FROZEN CONFIG] {json.dumps(best_config)}  augmentation_selected={aug_selected}")

    # Freeze the epoch budget from the winning disjoint-val run (bounded).
    if args.frozen_epochs > 0:
        frozen_epochs = args.frozen_epochs
    else:
        be = best_config["selection_best_epoch"]
        frozen_epochs = int(min(args.frozen_epochs_cap, max(5, (be + 1) if be and be >= 0 else 20)))
    print(f"[frozen epochs] refit-on-all-train budget = {frozen_epochs} "
          f"(from selection best_epoch={best_config['selection_best_epoch']})")

    # ---- FROZEN config: refit on ALL 10 train speakers, TEST once, >=5 seeds ---------
    frozen_runs, per_seed_test, scaling_records = evaluate_frozen_on_test(
        best_config, args.seeds, Xtr_full=Xtr_full, ytr_full=ytr_full,
        frozen_epochs=frozen_epochs, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)

    headline = across_seed_ci(per_seed_test)
    sd_val = best_config["selection_val_acc"]
    sd_val_test_gap = round(sd_val - headline["mean"], 4)

    go = headline["mean"] > PHASE_A_RECURRENT_TEST and headline["per_seed_min"] > PHASE_A_RECURRENT_TEST
    hit_target = headline["mean"] >= GO_TARGET
    decision = "GO" if go else "NO-GO"

    out = {
        "experiment": "EXP-SHDBENCH01 (MODIFY2: speaker-disjoint-val strengthened recurrent B0)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != biological.",
        "methodology": {
            "selection": "SPEAKER-DISJOINT val ONLY (whole train speakers held out); TEST never used for selection.",
            "why_speaker_disjoint": "SHD TEST = different speakers; the train->test gap is a speaker-generalization "
                                    "gap. A stratified val (prior MODIFY) shares all train speakers and is BLIND to it, "
                                    "so augmentation (the unseen-speaker lever) is never selected. A speaker-disjoint "
                                    "val makes augmentation val-selectable WITHOUT touching TEST.",
            "frozen_eval": "winning config refit on ALL 10 train speakers for a frozen epoch budget (from disjoint-val "
                           "selection), evaluated on official TEST once per seed (>=5 seeds).",
            "augmentation": "TRAIN minibatches only; strict no-op when disabled; never applied to val/test.",
            "arch": "recurrent LIF, hidden=128 (drop-in Phase-A B0).",
        },
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "aug_recipes": AUG_RECIPES,
        "sd_val_selection_sweep": sweep,
        "sweep_budget_note": budget_note,
        "augmentation_selected_on_sd_val": bool(aug_selected),
        "frozen_config": best_config,
        "frozen_epoch_budget": frozen_epochs,
        "frozen_runs": frozen_runs,
        "headline_test_accuracy_across_seeds": headline,
        "sd_val_acc_selected": sd_val,
        "sd_val_test_gap": sd_val_test_gap,
        "comparisons": {
            "phase_a_recurrent_test": PHASE_A_RECURRENT_TEST,
            "prior_modify_test": PRIOR_MODIFY_TEST,
            "prior_modify_val_test_gap": PRIOR_MODIFY_GAP,
            "literature_recurrent_test": LITERATURE_RECURRENT_TEST,
            "go_target": GO_TARGET,
            "strengthened_test_mean": headline["mean"],
            "delta_vs_phase_a": round(headline["mean"] - PHASE_A_RECURRENT_TEST, 4),
            "delta_vs_prior_modify": round(headline["mean"] - PRIOR_MODIFY_TEST, 4),
            "gap_to_literature": round(LITERATURE_RECURRENT_TEST - headline["mean"], 4),
            "gap_change_vs_prior": round(sd_val_test_gap - PRIOR_MODIFY_GAP, 4),
        },
        "decision": {
            "go_nogo": decision,
            "hit_68_target": bool(hit_target),
            "criterion": "recurrent TEST robustly above Phase-A 0.554 across ALL seeds with reduced "
                         "variance, ideally >= ~0.65-0.68.",
            "all_seeds_above_phase_a": bool(headline["per_seed_min"] > PHASE_A_RECURRENT_TEST),
            "std_vs_prior": {"this": headline["std"], "prior_modify_std": 0.0752},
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

    added = SCALING.append_records(scaling_records)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print(f"HEADLINE strengthened TEST: {headline['mean']:.4f} +/- {headline['sem']:.4f} "
          f"(t-CI {headline['ci95']}) seeds={headline['per_seed']}")
    print(f"aug_selected={aug_selected} | vs Phase-A {PHASE_A_RECURRENT_TEST:.3f} "
          f"prior-MODIFY {PRIOR_MODIFY_TEST:.3f} | SDval->test gap {sd_val_test_gap:+.4f} "
          f"(prior {PRIOR_MODIFY_GAP:+.4f}) | DECISION {decision}")
    return out


if __name__ == "__main__":
    main()
