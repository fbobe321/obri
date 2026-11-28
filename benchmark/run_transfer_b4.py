"""EXP-SHDBENCH01 TRANSFER (B4 -> SSC): does firing-rate homeostasis transfer BEYOND SHD?

On SHD, B4 (per-unit firing-rate homeostasis / adaptive threshold) gave a fixed-budget
accuracy win + a ~15-18% SynOps reduction vs a capacity-matched B0 control. QUESTION: does
that transfer to ANOTHER temporal benchmark? This runner replicates the SHD B4 design on
SSC (Spiking Speech Commands) — the same Zenke-lab HDF5 family, but HARDER (35 classes,
~75k train) and with NATIVE SPEAKER-DISJOINT train/valid/test splits.

ENGINEERING-UTILITY ONLY, and SCOPING: this measures whether the SHD-observed B4 effect
REPLICATES on SSC under the SAME paired protocol. No general-superiority claim. In-silico
!= biological. The (r*, beta, tau) regimes are FIXED engineering hyperparameters selected
on the SSC VALID split only, never on TEST.

DESIGN (identical between arms except the homeostasis seam; mirrors run_mechanism_b4):
  Arm MECH (B4 ON) : recurrent SNN + per-unit firing-rate Homeostasis at the POSTsynaptic
                     `homeostasis` seam (presyn + B3 plasticity seams off). FIXED (r*,beta,tau)
                     regime (ZERO trainable params) SELECTED on the SSC VALID split only.
  Arm CTRL (B0)    : identical recurrent SNN, no homeostasis, SAME hidden/params/aug/surr
                     -> capacity-matched by construction.

WHY SSC's NATIVE VALID (not a carved split): SSC ships train/valid/test that are fully
speaker-DISJOINT (verified: 0 shared speakers across any pair), so the native VALID is
already a faithful unseen-speaker selection set. The official TEST set is touched ONLY for
the final per-seed number, never for selection / early-stop / regime choice.

CPU-BOUNDED COMPUTE (the serialization constraint): the full SSC train binned dense is ~5 GB,
so we train on a STRATIFIED SUBSET (balanced per class, fixed seed) — documented size. This
keeps the task on <=2 CPU threads within a bounded wall-clock. The subset is the unit of
compute the director budgets; it is NOT a biological or absolute-accuracy claim.

PROTOCOL (non-negotiable, mirrors SHD B4): regime selected on VALID ONLY; frozen; refit on
the train subset (no val monitor, fixed epoch budget); TEST once per seed; >=5 paired seeds.
PAIRED per-seed difference (MECH-CTRL) with a paired t + bootstrap CI. B4 "helps" only if the
paired CI excludes 0. Efficiency axis (spike-rate / SynOps) reported alongside accuracy.

SMOKE MODE (`--smoke`): tiny subset / 1 seed / few epochs / small hidden, to prove the
pipeline runs end-to-end (<~5 min). NOT a result. The scale run is HELD for CPU (director).

Usage:
  # scoping smoke test (what this scoping pass runs):
  .venv/bin/python -m benchmark.run_transfer_b4 --smoke
  # full campaign (HELD for CPU; director launches once Track A frees the cores):
  .venv/bin/python -m benchmark.run_transfer_b4 --seeds 0 1 2 3 4
"""
import os
import json
import time
import argparse

from . import ssc_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import wilson_ci, across_seed_ci, paired_diff_ci, synops, hardware_accounting_spec
from .mechanisms import Homeostasis, HOMEO_REGIMES
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_sscbench_transfer_b4.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_transfer_b4")        # gitignored (.research_data/ssc)

N_OUT = D.N_CLASSES          # 35

# Frozen config carried from the SHD B4 operating point (aug / surr_scale / hidden / epochs).
# Absolute SSC accuracy is NOT the target; the PAIRED MECH-CTRL delta is. Subset sizes are the
# CPU-bound knob (full train is ~5 GB dense). VALID is SSC's native speaker-disjoint split.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15,
              train_per_class=200,     # 200*35 = 7000 train trials (~SHD train size) -> ~0.5 GB
              valid_per_class=60,      # 60*35  = 2100 valid trials (speaker-disjoint selection)
              test_per_class=120,      # 120*35 = 4200 test trials (final eval only)
              subset_seed=0)

DEFAULT_REGIMES = ["near_weak", "near_mod", "low_weak", "low_mod"]


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in BOTH arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_homeostasis(regime_name):
    return Homeostasis(enabled=True, **HOMEO_REGIMES[regime_name])


def load_subsets(binarize, train_per_class, valid_per_class, test_per_class, subset_seed, log=print):
    """Bin STRATIFIED subsets of SSC train/valid/test (CPU-RAM bound). Returns tensors+meta.

    Subsets are drawn per class with a fixed seed (determinism) directly from each split's
    labels. VALID and TEST are SSC's NATIVE speaker-disjoint splits — TEST used for the final
    number only, VALID for regime selection only."""
    import numpy as np
    import h5py
    meta = {}
    sel = {}
    for split, npc in (("train", train_per_class), ("valid", valid_per_class),
                       ("test", test_per_class)):
        with h5py.File(D._h5_path(split), "r") as f:
            y_all = np.asarray(f["labels"][:], dtype=np.int64)
        idx = D.stratified_subset(y_all, n_per_class=npc, seed=subset_seed)
        sel[split] = idx
        meta[split] = {"n_per_class_requested": int(npc), "n_trials": int(idx.size)}
        log(f"[ssc-subset] {split}: {idx.size} trials ({npc}/class req)")
    Xtr, ytr = D.load_binned("train", binarize=binarize, subset_idx=sel["train"], log=log)
    Xval, yval = D.load_binned("valid", binarize=binarize, subset_idx=sel["valid"], log=log)
    Xte, yte = D.load_binned("test", binarize=binarize, subset_idx=sel["test"], log=log)
    return (Xtr, ytr, Xval, yval, Xte, yte), meta


def select_regime(Xtr, ytr, Xval, yval, *, regimes, binarize, surr_scale, n_hidden,
                  epochs, patience, batch, lr, max_minutes, threads, device="cpu", log=print):
    """VALID-ONLY selection of the homeostasis regime (+ CTRL efficiency ref at seed 0).
    Takes NO test data. Returns (best_regime, sweep, ctrl_eff)."""
    aug = _aug_cfg(binarize)
    sweep = []
    for regime in regimes:
        r = train_one(Xtr, ytr, Xval, yval, arch="recurrent", n_hidden=n_hidden, n_out=N_OUT,
                      seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale, ckpt_tag=f"sel_tb4_{regime}",
                      homeostasis=_make_homeostasis(regime), device=device, log=log)
        r.pop("_model", None)
        e2b = (r["best_epoch"] + 1) if r["best_epoch"] is not None and r["best_epoch"] >= 0 else None
        sweep.append({"arm": "MECH", "regime": regime, "params": HOMEO_REGIMES[regime],
                      "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                      "epochs_to_best_val": e2b,
                      "examples_to_best_val": (e2b * len(ytr)) if e2b else None,
                      "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                      "train_minutes": r["train_minutes"]})
        log(f"[sel-TB4] regime={regime} {HOMEO_REGIMES[regime]} -> VALID {r['best_val_acc']:.4f} "
            f"(best_ep {r['best_epoch']}, {r['train_minutes']:.1f} min, {r['stopped_reason']})")

    rc = train_one(Xtr, ytr, Xval, yval, arch="recurrent", n_hidden=n_hidden, n_out=N_OUT,
                   seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                   max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                   augment=aug, surr_scale=surr_scale, ckpt_tag="sel_ctrl_tb4",
                   homeostasis=None, device=device, log=log)
    rc.pop("_model", None)
    e2b_c = (rc["best_epoch"] + 1) if rc["best_epoch"] is not None and rc["best_epoch"] >= 0 else None
    ctrl_eff = {"arm": "CTRL", "regime": None, "val_acc": rc["best_val_acc"],
                "best_epoch": rc["best_epoch"], "epochs_to_best_val": e2b_c,
                "examples_to_best_val": (e2b_c * len(ytr)) if e2b_c else None,
                "epochs_run": rc["epochs_run"], "stopped_reason": rc["stopped_reason"],
                "train_minutes": rc["train_minutes"]}
    log(f"[sel-CTRL] B0 -> VALID {rc['best_val_acc']:.4f} (best_ep {rc['best_epoch']})")
    best = max(sweep, key=lambda c: (c["val_acc"], c["regime"]))
    return best["regime"], sweep, ctrl_eff


def refit_and_test(arm, regime, seeds, *, Xtr, ytr, Xte, yte, binarize, surr_scale, n_hidden,
                   frozen_epochs, batch, lr, max_minutes, threads, device="cpu", log=print):
    """Refit the FROZEN config on the train subset (no val monitor, fixed epoch budget) per
    seed, then TEST once each. arm in {MECH, CTRL}. Paired seeds across arms."""
    aug = _aug_cfg(binarize)
    is_mech = arm == "MECH"
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = _make_homeostasis(regime) if is_mech else None
        r = train_one(Xtr, ytr, None, None, arch="recurrent", n_hidden=n_hidden, n_out=N_OUT,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"frozen_tb4_{arm}_s{seed}", homeostasis=homeo, device=device, log=log)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch, device=device)
        r["test_acc"] = acc
        r["test_spike_rate"] = rate
        r["arm"] = arm
        r["homeo_regime"] = regime if is_mech else None
        r["homeo_params"] = HOMEO_REGIMES[regime] if is_mech else None
        r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
        r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                     T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr))
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ["B4_homeostasis"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SSC", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=N_OUT))
        log(f"[frozen-{arm}] seed{seed}: TEST {r['test_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, rate {r['test_spike_rate']:.3f}, "
            f"{r['epochs_run']} ep, {r['stopped_reason']})")
    return runs, per_seed, scaling_records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--regimes", type=str, nargs="+", default=DEFAULT_REGIMES,
                    choices=list(HOMEO_REGIMES.keys()))
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--n_hidden", type=int, default=FROZEN["n_hidden"])
    ap.add_argument("--train_per_class", type=int, default=FROZEN["train_per_class"])
    ap.add_argument("--valid_per_class", type=int, default=FROZEN["valid_per_class"])
    ap.add_argument("--test_per_class", type=int, default=FROZEN["test_per_class"])
    ap.add_argument("--sweep_epochs", type=int, default=30)
    ap.add_argument("--sweep_patience", type=int, default=8)
    ap.add_argument("--sweep_max_minutes", type=float, default=12.0)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=25.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=2)        # <=2 threads (serialization guard)
    ap.add_argument("--out", type=str, default=RESULT)
    ap.add_argument("--device", type=str, default="cpu",
                    help="cpu (default, bit-identical) | cuda. GPU results are NOT bit-identical "
                         "to CPU (cross-device FP); same-device paired MECH-CTRL stats remain valid.")
    ap.add_argument("--smoke", action="store_true",
                    help="tiny end-to-end pipeline check (<~5 min); NOT a result")
    args = ap.parse_args()

    if args.smoke:                                            # tiny, pipeline-only
        args.seeds = [0]
        args.regimes = ["near_weak", "low_mod"]
        args.n_hidden = 64
        args.train_per_class = 15
        args.valid_per_class = 8
        args.test_per_class = 8
        args.sweep_epochs = 2
        args.sweep_patience = 2
        args.sweep_max_minutes = 2.0
        args.frozen_epochs = 2
        args.frozen_max_minutes = 2.0
        args.out = os.path.join(HERE, "result_sscbench_transfer_b4_smoke.json")

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)
    surr_scale = FROZEN["surr_scale"]

    D.write_manifest(log=print)
    (Xtr, ytr, Xval, yval, Xte, yte), subset_meta = load_subsets(
        binarize, args.train_per_class, args.valid_per_class, args.test_per_class,
        FROZEN["subset_seed"], log=print)
    print(f"[subsets] train {len(ytr)} | valid {len(yval)} (native speaker-disjoint) "
          f"| test {len(yte)} (final eval only)")

    best_regime, sweep, ctrl_eff = select_regime(
        Xtr, ytr, Xval, yval, regimes=args.regimes, binarize=binarize, surr_scale=surr_scale,
        n_hidden=args.n_hidden, epochs=args.sweep_epochs, patience=args.sweep_patience,
        batch=args.batch, lr=args.lr, max_minutes=args.sweep_max_minutes, threads=args.threads,
        device=args.device)
    mech_eff = next(s for s in sweep if s["regime"] == best_regime)
    print(f"[FROZEN regime] selected on SSC VALID = {best_regime} "
          f"{HOMEO_REGIMES[best_regime]} (val_acc {mech_eff['val_acc']:.4f})")

    mech_runs, mech_acc, mech_scal = refit_and_test(
        "MECH", best_regime, args.seeds, Xtr=Xtr, ytr=ytr, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, n_hidden=args.n_hidden, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads,
        device=args.device)
    ctrl_runs, ctrl_acc, ctrl_scal = refit_and_test(
        "CTRL", best_regime, args.seeds, Xtr=Xtr, ytr=ytr, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, n_hidden=args.n_hidden, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads,
        device=args.device)

    mech_head = across_seed_ci(mech_acc)
    ctrl_head = across_seed_ci(ctrl_acc)
    paired_t = paired_diff_ci(mech_acc, ctrl_acc, method="t")
    paired_boot = paired_diff_ci(mech_acc, ctrl_acc, method="bootstrap")
    capacity_matched = (mech_runs[0]["n_params"] == ctrl_runs[0]["n_params"])
    verdict = paired_t["direction"]

    def _rate_syn(runs):
        rates = [r["test_spike_rate"] for r in runs]
        syn = [r["test_synops_hidden_per_sample"] for r in runs]
        return {"mean_spike_rate": float(sum(rates) / len(rates)),
                "mean_synops_hidden_per_sample": float(sum(syn) / len(syn)),
                "per_seed_spike_rate": [float(x) for x in rates],
                "per_seed_synops": [float(x) for x in syn]}
    mech_eff_rs = _rate_syn(mech_runs)
    ctrl_eff_rs = _rate_syn(ctrl_runs)
    syn_rel = ((mech_eff_rs["mean_synops_hidden_per_sample"] - ctrl_eff_rs["mean_synops_hidden_per_sample"])
               / ctrl_eff_rs["mean_synops_hidden_per_sample"] if ctrl_eff_rs["mean_synops_hidden_per_sample"] else None)
    flagged = bool(paired_t["excludes_zero"] and paired_t["mean_diff"] > 0)

    out = {
        "experiment": "EXP-SHDBENCH01 TRANSFER (B4 firing-rate homeostasis -> SSC)",
        "question": "Does the SHD-observed B4 effect (fixed-budget accuracy win + SynOps "
                    "reduction vs capacity-matched B0) REPLICATE on SSC?",
        "scope": "Engineering-utility SCOPING transfer test. No general-superiority claim; "
                 "in-silico != biological. RELATIVE, PAIRED mechanism effect at a compute-"
                 "limited operating point on a STRATIFIED SSC subset (CPU-bounded). TEST "
                 "touched only for the final per-seed number.",
        "dataset": {
            "name": "Spiking Speech Commands (SSC)", "n_classes": N_OUT,
            "n_input_channels": D.N_INPUT_CHANNELS,
            "native_splits_speaker_disjoint": True,
            "selection_split": "native VALID (speaker-disjoint)",
            "final_eval_split": "native TEST (speaker-disjoint, used once per seed)",
            "subset_meta": subset_meta, "subset_seed": FROZEN["subset_seed"],
            "cpu_ram_note": "full train binned dense ~5 GB; a stratified subset is the compute unit.",
        },
        "methodology": {
            "design": "Two arms identical except the B4 homeostasis seam; capacity-matched "
                      "(B4 has zero trainable params). Mirrors run_mechanism_b4 (SHD).",
            "selection": "homeostasis regime selected on SSC VALID only; TEST never used for "
                         "selection / early-stop / regime choice.",
            "confound_control": "light augmentation held CONSTANT (ON) in BOTH arms.",
            "pairing": "seed k -> identical init/data order/aug across arms; only the "
                       "homeostasis seam differs -> paired per-seed difference.",
            "frozen_eval": "winning regime refit on the train SUBSET for a fixed epoch budget "
                           "(no val monitor), TEST once per seed (>=5 paired seeds for scale run).",
            "determinism": "B4 touches no global RNG -> CTRL reproduces the B0 baseline and "
                           "paired seeds stay bit-for-bit aligned.",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "smoke": bool(args.smoke),
        "homeo_regimes_defined": HOMEO_REGIMES,
        "augmentation_held_constant": True,
        "regime_selection_on_valid": {"regimes_swept": args.regimes, "selected_regime": best_regime,
                                      "selected_params": HOMEO_REGIMES[best_regime], "sweep": sweep},
        "capacity_matched": bool(capacity_matched),
        "trainable_params": {"MECH": mech_runs[0]["n_params"], "CTRL": ctrl_runs[0]["n_params"]},
        "mech_frozen_runs": mech_runs,
        "ctrl_frozen_runs": ctrl_runs,
        "headline": {"MECH": mech_head, "CTRL": ctrl_head,
                     "paired_delta_MECH_minus_CTRL_t": paired_t,
                     "paired_delta_MECH_minus_CTRL_bootstrap": paired_boot},
        "efficiency_spike_rate_synops_per_arm": {
            "MECH": mech_eff_rs, "CTRL": ctrl_eff_rs,
            "delta_spike_rate_MECH_minus_CTRL": mech_eff_rs["mean_spike_rate"] - ctrl_eff_rs["mean_spike_rate"],
            "delta_synops_MECH_minus_CTRL": mech_eff_rs["mean_synops_hidden_per_sample"] - ctrl_eff_rs["mean_synops_hidden_per_sample"],
            "rel_synops_MECH_vs_CTRL": syn_rel,
            "note": "SynOps = spike_rate * n_hidden^2 * T (recurrent layer, per sample). Compare "
                    "the accuracy delta against this efficiency delta (B4 directly changes firing rate).",
        },
        "learning_efficiency": {
            "note": "epochs/examples-to-best-val from the VALID-monitored selection runs "
                    "(seed 0, paired). n=1; directional only.",
            "MECH_best_regime": mech_eff, "CTRL": ctrl_eff,
            "delta_epochs_to_best_val_MECH_minus_CTRL": (
                (mech_eff["epochs_to_best_val"] - ctrl_eff["epochs_to_best_val"])
                if mech_eff["epochs_to_best_val"] and ctrl_eff["epochs_to_best_val"] else None),
        },
        "verdict": {
            "metric": "paired MECH-CTRL delta (SSC TEST)",
            "mean_delta": paired_t["mean_diff"], "ci95_t": paired_t["ci95"],
            "ci95_bootstrap": paired_boot["ci95"], "excludes_zero": paired_t["excludes_zero"],
            "decision": verdict, "flag_transfer_positive": flagged,
            "statement": f"B4 firing-rate homeostasis is {verdict.upper()} on SSC relative to "
                         f"the capacity-matched control at this compute-limited operating point "
                         f"(paired delta {paired_t['mean_diff']:+.4f}, t-CI {paired_t['ci95']}). "
                         f"Spike-rate MECH {mech_eff_rs['mean_spike_rate']:.3f} vs CTRL "
                         f"{ctrl_eff_rs['mean_spike_rate']:.3f}; rel SynOps "
                         f"{(syn_rel*100 if syn_rel is not None else float('nan')):+.1f}%.",
            "caveat": "SMOKE run proves the pipeline only; a transfer verdict requires the "
                      "held full >=5-seed campaign." if args.smoke else
                      "Scoping replication under the SHD paired protocol; not a general claim.",
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    if not args.smoke:        # keep the shared scaling dashboard clean of smoke numbers
        added = SCALING.append_records(mech_scal + ctrl_scal)
        SCALING.build_and_write_dashboard()
        print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print(f"HEADLINE: MECH {mech_head['mean']:.4f} vs CTRL {ctrl_head['mean']:.4f} "
          f"| paired delta {paired_t['mean_diff']:+.4f} t-CI {paired_t['ci95']} "
          f"| excludes_0={paired_t['excludes_zero']} -> {verdict.upper()}")
    print(f"regime={best_regime} | capacity_matched={capacity_matched} | smoke={args.smoke} "
          f"| FLAG_transfer_positive={flagged}")
    print(f"spike-rate: MECH {mech_eff_rs['mean_spike_rate']:.3f} | CTRL {ctrl_eff_rs['mean_spike_rate']:.3f} "
          f"| rel SynOps {(syn_rel*100 if syn_rel is not None else float('nan')):+.1f}%")
    return out


if __name__ == "__main__":
    main()
