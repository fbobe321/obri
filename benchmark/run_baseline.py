"""Run the SHDBENCH01 Phase-A baseline: recurrent B0 + feedforward control.

Multi-seed (>=3) headline accuracy with across-seed CI. The official TEST set is
evaluated ONLY here for the final reported number (never for tuning/early-stopping).

Usage:
  python -m benchmark.run_baseline --seeds 0 1 2 --epochs 60 --hidden 128
"""
import os
import json
import time
import argparse

import numpy as np

from . import shd_data as D
from .train import train_one, evaluate
from .metrics import accuracy, wilson_ci, across_seed_ci, synops, hardware_accounting_spec
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_shdbench01_baseline.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt")   # gitignored (.research_data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--hidden", type=int, default=128)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--patience", type=int, default=8)
    ap.add_argument("--max_minutes", type=float, default=40.0)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--archs", type=str, nargs="+", default=["recurrent", "feedforward"])
    ap.add_argument("--device", type=str, default="cpu",
                    help="cpu (default, bit-identical to committed results) | cuda (GPU).")
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()

    # manifest + data (cache under .research_data; never committed)
    manifest = D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train")
    Xte, yte = D.load_binned("test")
    tr_idx, val_idx = D.stratified_val_split(ytr_full, val_frac=0.1, seed=0)
    Xtr, ytr = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    print(f"[data] train {len(ytr)} val {len(yval)} test {len(yte)}")

    results = {"recurrent": [], "feedforward": []}
    per_seed_test = {"recurrent": [], "feedforward": []}
    scaling_records = []
    for arch in args.archs:
        for seed in args.seeds:
            r = train_one(Xtr, ytr, Xval, yval, arch=arch, n_hidden=args.hidden, seed=seed,
                          epochs=args.epochs, batch=args.batch, lr=args.lr, patience=args.patience,
                          max_minutes=args.max_minutes, ckpt_dir=CKPT_DIR, n_threads=args.threads,
                          device=args.device)
            model = r.pop("_model")
            # FINAL test evaluation (reported only) ----------------------------
            test_acc, test_rate = evaluate(model, Xte, yte, batch=args.batch, device=args.device)
            r["test_acc"] = test_acc
            r["test_spike_rate"] = test_rate
            r["test_wilson_ci95"] = list(wilson_ci(test_acc, len(yte)))
            r["test_synops_hidden_per_sample"] = synops(test_rate, args.hidden,
                                                        args.hidden if arch == "recurrent" else 1,
                                                        T=D.DEFAULT_T, batch=1)
            r["epochs_cap"] = args.epochs
            r["train_examples"] = int(len(ytr))
            results[arch].append(r)
            per_seed_test[arch].append(test_acc)
            # passive scaling observation (SECONDARY; records only, no training) -----
            scaling_records.append(SCALING.scaling_record(
                r, dataset="SHD", mechanisms=[], n_in=D.N_INPUT_CHANNELS, n_out=20))
            print(f"[DONE] {arch} seed{seed}: val {r['best_val_acc']:.4f} TEST {test_acc:.4f} "
                  f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")

    headline = {arch: across_seed_ci(per_seed_test[arch]) for arch in args.archs if per_seed_test[arch]}

    out = {
        "experiment": "EXP-SHDBENCH01 (Phase A baseline)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != biological.",
        "config": vars(args),
        "binning": {"T": D.DEFAULT_T, "max_time_s": D.DEFAULT_MAX_TIME, "channels": D.N_INPUT_CHANNELS,
                    "binarize": True, "val_frac": 0.1, "val_seed": 0},
        "data_summary": manifest.get("summary"),
        "literature_reference": {
            "source": "Cramer et al. 2020 IEEE TNNLS 10.1109/TNNLS.2020.3044364; Zenke & Vogels 2021",
            "feedforward_snn_test_acc": "~48%",
            "recurrent_snn_test_acc": "~71%",
            "regularized_recurrent_upper": "~83% (Zenke & Vogels 2021)",
            "note": "verified figures recorded in docs/research/SHDBENCH01_FOUNDATION_REPORT.md",
        },
        "per_arch_runs": results,
        "headline_test_accuracy_across_seeds": headline,
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    # passive scaling log + dashboard (secondary observation; no training launched)
    added = SCALING.append_records(scaling_records)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")
    for arch in headline:
        h = headline[arch]
        print(f"HEADLINE {arch}: {h['mean']:.4f} +/- {h['sem']:.4f} (CI {h['ci95']}) seeds={h['per_seed']}")
    return out


if __name__ == "__main__":
    main()
