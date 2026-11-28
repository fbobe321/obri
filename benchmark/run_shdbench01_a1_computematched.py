"""EXP-SHDBENCH01 A1: COMPUTE-MATCHED B0 (does B4's edge survive EQUAL/GREATER COMPUTE?).

TRACK-A rigor experiment on the first positive engineering result, B4 firing-rate
homeostasis (per-unit adaptive threshold). The committed B4 positive is a FIXED-BUDGET win
(both arms 15 epochs): MECH 0.647 vs CTRL 0.559, paired +0.0705 at n=10 (B4-CONFIRM Study A).
A natural objection: B4's win may be "B4 reaches its best in fewer epochs" -- i.e. a
compute-efficiency / convergence effect rather than a free accuracy win. This runner gives the
PLAIN B0 control MATCHED-OR-GREATER computational resources and re-tests.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. RELATIVE,
PAIRED mechanism effect at a compute-limited operating point. The near_mod regime (r*=0.18,
beta=0.10, tau=20) is FROZEN (selected on the speaker-disjoint val in the original B4 run); NO
re-selection here. TEST is touched ONCE per arm/seed for the final eval only. No test-tuning:
the extra-epoch count and the wider width are set a priori by an explicit COMPUTE rule, never
chosen on test; a speaker-disjoint-val diagnostic documents where plain B0 peaks.

"COMPUTE" is defined EXPLICITLY and reported per arm (two channels):
  * TRAINING compute proxy  = epochs * ( n_in*H + H*H )        (recurrent fwd+bwd dominant term;
                              B4's per-step homeostasis EMA is O(H) and negligible vs H^2)
  * INFERENCE compute       = SynOps = spike_rate * H*H * T    (measured per arm)

ARMS (all refit on the FULL train set, FIXED epoch budget, no val monitor, TEST once/seed --
IDENTICAL recipe to the committed B4 frozen protocol; paired by seed: same init/data/aug, only
the listed difference):
  MECH          : B4 near_mod @ 15 ep               -- B4's operating point (reused bit-exact).
  CTRL_iso      : plain B0 h128 @ 15 ep             -- equal-ITERATION anchor (= MODIFY2 B0).
  CTRL_cm_epochs: plain B0 h128 @ EXTRA_EPOCHS ep   -- (a) TRAINING-compute >= B4: B0 given
                                                       ~1.5x B4's training FLOPs (more epochs).
  CTRL_cm_wide  : plain B0 hWIDE  @ 15 ep           -- (b) WIDER B0: more capacity AND more
                                                       train+inference compute than B4.

Both compute-matched controls are given STRICTLY MORE compute than B4 (B4 is the CHEAPER arm:
fewer SynOps). So the test is conservative: if B4 still beats them, its edge is not merely
"plain B0 needs more compute/capacity".

HEADLINES: B4 - CTRL_cm_epochs (training-FLOP matched) and B4 - CTRL_cm_wide (wider/capacity),
paired delta + t & bootstrap CI; plus the B4 - CTRL_iso anchor. Interpretation: delta ~0 ->
B4's accuracy edge is a compute-efficiency / convergence effect (not a free win); delta still
>0 (CI excludes 0) -> B4 beats equal-or-greater compute.

Usage:
  .venv/bin/python -m benchmark.run_shdbench01_a1_computematched
"""
import os
import json
import time
import argparse

from . import shd_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import wilson_ci, across_seed_ci, paired_diff_ci, synops, hardware_accounting_spec
from .mechanisms import Homeostasis, HOMEO_REGIMES
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_shdbench01_a1_computematched.json")
B4_RESULT = os.path.join(HERE, "result_shdbench01_b4.json")
B4CONFIRM_RESULT = os.path.join(HERE, "result_shdbench01_b4confirm.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_a1")        # gitignored (.research_data)

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val) -- IDENTICAL to B4. Unchanged.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
FROZEN_REGIME = "near_mod"       # FROZEN; NOT re-selected here


def _aug_cfg(binarize):
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_homeostasis():
    return Homeostasis(enabled=True, **HOMEO_REGIMES[FROZEN_REGIME])


def _train_compute_proxy(epochs, n_hidden, n_in=D.N_INPUT_CHANNELS):
    """Dominant recurrent fwd+bwd cost proxy: epochs * (n_in*H + H*H) (per training example,
    constant factors dropped). Used only for RELATIVE compute ratios between arms."""
    return float(epochs * (n_in * n_hidden + n_hidden * n_hidden))


def refit_and_test(arm, seeds, *, is_mech, n_hidden, epochs, Xtr_full, ytr_full, Xte, yte,
                   binarize, surr_scale, batch, lr, max_minutes, threads, log=print):
    """Refit on ALL train for a FIXED epoch budget (no val monitor), TEST once/seed."""
    aug = _aug_cfg(binarize)
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = _make_homeostasis() if is_mech else None
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"{arm}_h{n_hidden}_e{epochs}_s{seed}", homeostasis=homeo, log=log)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch)
        r["test_acc"] = acc
        r["test_spike_rate"] = rate
        r["arm"] = arm
        r["n_hidden"] = n_hidden
        r["homeo_regime"] = FROZEN_REGIME if is_mech else None
        r["test_wilson_ci95"] = list(wilson_ci(acc, len(yte)))
        r["test_synops_hidden_per_sample"] = synops(rate, n_hidden, n_hidden, T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = epochs
        r["train_examples"] = int(len(ytr_full))
        r["train_compute_proxy"] = _train_compute_proxy(epochs, n_hidden)
        runs.append(r)
        per_seed.append(acc)
        mechs = ["B4_homeostasis"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[{arm}] seed{seed}: TEST {acc:.4f} (h{n_hidden}, {epochs}ep, "
            f"{r['train_minutes']:.1f} min, rate {rate:.3f}, {r['stopped_reason']})")
    return runs, per_seed, scaling_records


def val_epoch_diagnostic(Xtr_red, ytr_red, Xval, yval, *, n_hidden, max_epochs, binarize,
                         surr_scale, batch, lr, max_minutes, threads, log=print):
    """SPEAKER-DISJOINT-VAL ONLY: plain B0 trained up to max_epochs with the val monitored every
    epoch (NO early stop, patience huge) to DOCUMENT where plain B0 peaks on held-out speakers.
    Reads NO test data. Directional diagnostic only (n=1, seed 0)."""
    aug = _aug_cfg(binarize)
    r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden, seed=0,
                  epochs=max_epochs, batch=batch, lr=lr, patience=10**9, max_minutes=max_minutes,
                  ckpt_dir=CKPT_DIR, n_threads=threads, augment=aug, surr_scale=surr_scale,
                  ckpt_tag=f"valdiag_b0_h{n_hidden}", homeostasis=None, log=log)
    r.pop("_model", None)
    curve = [{"epoch": h["epoch"], "val_acc": h["val_acc"]} for h in r["history"]]
    return {"n_hidden": n_hidden, "max_epochs": max_epochs, "best_epoch": r["best_epoch"],
            "best_val_acc": r["best_val_acc"], "val_curve": curve,
            "note": "plain B0 on the speaker-disjoint TRAIN split, val monitored every epoch "
                    "(no early stop); best_epoch = where held-out-speaker val peaks. n=1, "
                    "directional; reads NO test data."}


def _paired_block(a_acc, b_acc):
    t = paired_diff_ci(a_acc, b_acc, method="t")
    boot = paired_diff_ci(a_acc, b_acc, method="bootstrap")
    return {"paired_delta_t": t, "paired_delta_bootstrap": boot,
            "n_pairs": t["n_pairs"], "mean_delta": t["mean_diff"],
            "ci95_t": t["ci95"], "ci95_bootstrap": boot["ci95"],
            "excludes_zero": t["excludes_zero"],
            "all_seeds_positive": bool(all(d > 0 for d in t["paired_diffs"])),
            "direction": t["direction"]}


def _rate_syn(runs):
    rates = [r["test_spike_rate"] for r in runs]
    syn = [r["test_synops_hidden_per_sample"] for r in runs]
    tc = [r["train_compute_proxy"] for r in runs]
    wall = [r["train_minutes"] for r in runs]
    return {"mean_spike_rate": float(sum(rates) / len(rates)),
            "mean_synops_hidden_per_sample": float(sum(syn) / len(syn)),
            "mean_train_compute_proxy": float(sum(tc) / len(tc)),
            "mean_train_minutes": float(sum(wall) / len(wall)),
            "n_hidden": runs[0]["n_hidden"], "epochs_cap": runs[0]["epochs_cap"],
            "n_params": runs[0]["n_params"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5, 6, 7])
    ap.add_argument("--extra_epochs", type=int, default=23,
                    help="CTRL_cm_epochs budget (~1.5x B4 training compute at the same width).")
    ap.add_argument("--wide_hidden", type=int, default=160,
                    help="CTRL_cm_wide width (> B4's h128 -> more capacity + more compute).")
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=20.0)
    ap.add_argument("--val_diag_epochs", type=int, default=30)
    ap.add_argument("--val_diag_max_minutes", type=float, default=15.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)
    surr_scale = FROZEN["surr_scale"]
    H0 = FROZEN["n_hidden"]

    # ---- committed B4 frozen seeds (reuse bit-exact; B4 is deterministic) --------------
    with open(B4CONFIRM_RESULT) as f:
        b4c = json.load(f)
    a_mech = {r["seed"]: r for r in b4c["study_A_more_seeds"]["mech_runs"]}
    a_ctrl = {r["seed"]: r for r in b4c["study_A_more_seeds"]["ctrl_runs"]}
    for s in args.seeds:
        assert s in a_mech and s in a_ctrl, f"seed {s} not in committed B4-CONFIRM Study A"

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    speakers = D.load_speakers("train")
    assert len(speakers) == len(ytr_full)
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)      # FINAL eval only

    # ---- bit-exact GUARD: re-run seed0 MECH@15 + CTRL@15, assert == committed ----------
    gseed = args.seeds[0]
    g_mech, g_mech_acc, _ = refit_and_test(
        "MECH", [gseed], is_mech=True, n_hidden=H0, epochs=args.frozen_epochs,
        Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)
    g_ctrl, g_ctrl_acc, _ = refit_and_test(
        "CTRL_iso", [gseed], is_mech=False, n_hidden=H0, epochs=args.frozen_epochs,
        Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)
    guard = {"guard_seed": gseed,
             "mech_reproduced": g_mech_acc[0], "mech_committed": a_mech[gseed]["test_acc"],
             "ctrl_reproduced": g_ctrl_acc[0], "ctrl_committed": a_ctrl[gseed]["test_acc"]}
    assert guard["mech_reproduced"] == guard["mech_committed"], f"MECH not bit-exact: {guard}"
    assert guard["ctrl_reproduced"] == guard["ctrl_committed"], f"CTRL not bit-exact: {guard}"
    print(f"[bit-exact GUARD] seed{gseed} MECH/CTRL reproduce committed B4 -> OK")

    # ---- MECH + CTRL_iso: reuse committed bit-exact per-seed (seeds already deterministic) --
    mech_runs = [a_mech[s] for s in args.seeds]
    ctrl_iso_runs = [a_ctrl[s] for s in args.seeds]
    mech_acc = [a_mech[s]["test_acc"] for s in args.seeds]
    ctrl_iso_acc = [a_ctrl[s]["test_acc"] for s in args.seeds]
    # attach compute proxies to the reused dicts (they lack it)
    for r in mech_runs:
        r.setdefault("train_compute_proxy", _train_compute_proxy(args.frozen_epochs, H0))
    for r in ctrl_iso_runs:
        r.setdefault("train_compute_proxy", _train_compute_proxy(args.frozen_epochs, H0))

    # ---- val diagnostic (where plain B0 peaks on held-out speakers) --------------------
    val_diag = val_epoch_diagnostic(
        Xtr_red, ytr_red, Xval, yval, n_hidden=H0, max_epochs=args.val_diag_epochs,
        binarize=binarize, surr_scale=surr_scale, batch=args.batch, lr=args.lr,
        max_minutes=args.val_diag_max_minutes, threads=args.threads)
    print(f"[val-diag] plain B0 h{H0} peaks at epoch {val_diag['best_epoch']} "
          f"(val {val_diag['best_val_acc']:.4f}) over {args.val_diag_epochs} ep")

    # ---- CTRL_cm_epochs: plain B0 h128 @ extra_epochs (training-FLOP >= B4) -------------
    cm_ep_runs, cm_ep_acc, cm_ep_scal = refit_and_test(
        "CTRL_cm_epochs", args.seeds, is_mech=False, n_hidden=H0, epochs=args.extra_epochs,
        Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)

    # ---- CTRL_cm_wide: plain B0 wider @ 15 ep (more capacity + compute) ----------------
    cm_wide_runs, cm_wide_acc, cm_wide_scal = refit_and_test(
        "CTRL_cm_wide", args.seeds, is_mech=False, n_hidden=args.wide_hidden,
        epochs=args.frozen_epochs, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)

    # ---- paired analyses ----------------------------------------------------------------
    anchor = _paired_block(mech_acc, ctrl_iso_acc)
    cm_epochs = _paired_block(mech_acc, cm_ep_acc)
    cm_wide = _paired_block(mech_acc, cm_wide_acc)

    mech_eff = _rate_syn(mech_runs)
    ctrl_iso_eff = _rate_syn(ctrl_iso_runs)
    cm_ep_eff = _rate_syn(cm_ep_runs)
    cm_wide_eff = _rate_syn(cm_wide_runs)
    b4_tc = mech_eff["mean_train_compute_proxy"]

    def _compute_ratio(eff):
        return {"train_compute_ratio_vs_B4": eff["mean_train_compute_proxy"] / b4_tc,
                "synops_ratio_vs_B4": eff["mean_synops_hidden_per_sample"] / mech_eff["mean_synops_hidden_per_sample"],
                "n_params": eff["n_params"], "epochs": eff["epochs_cap"], "n_hidden": eff["n_hidden"]}

    def _verdict(pb, label):
        if pb["excludes_zero"] and pb["mean_delta"] > 0:
            return f"B4 BEATS {label} (CI excludes 0, +{pb['mean_delta']:.4f}): edge survives this compute match."
        if pb["excludes_zero"] and pb["mean_delta"] < 0:
            return f"B4 LOSES to {label} ({pb['mean_delta']:+.4f}): the compute match overturns the edge."
        return (f"B4 ~ {label} (CI includes 0, {pb['mean_delta']:+.4f}): the accuracy edge is "
                f"a compute-efficiency / convergence effect, not distinguishable from a free win.")

    out = {
        "experiment": "EXP-SHDBENCH01 A1: compute-matched B0 (does B4's edge survive equal/greater compute?)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating "
                 "point. B4 near_mod regime FROZEN (not re-selected); TEST touched once/arm/seed.",
        "compute_definition": {
            "training_compute_proxy": "epochs * (n_in*H + H*H) per training example (recurrent "
                                      "fwd+bwd dominant term; B4's homeostasis EMA is O(H), negligible vs H^2).",
            "inference_compute": "SynOps = spike_rate * H*H * T (measured per arm).",
            "both_controls_get_more_compute_than_B4": True,
            "no_test_tuning": "extra_epochs and wide_hidden are a-priori compute-overshoot rules; "
                              "the val diagnostic (speaker-disjoint val) documents where plain B0 "
                              "peaks; TEST is never used to choose epochs or width.",
        },
        "frozen_baseline_config": FROZEN,
        "frozen_regime": {"name": FROZEN_REGIME, "params": HOMEO_REGIMES[FROZEN_REGIME]},
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "bit_exact_guard": guard,
        "arms": {
            "MECH": {"desc": "B4 near_mod @ 15 ep (reused bit-exact)", **_rate_syn(mech_runs)},
            "CTRL_iso": {"desc": "plain B0 h128 @ 15 ep (equal-iteration anchor = MODIFY2 B0)",
                         **_rate_syn(ctrl_iso_runs), "compute_vs_B4": _compute_ratio(ctrl_iso_eff)},
            "CTRL_cm_epochs": {"desc": f"plain B0 h128 @ {args.extra_epochs} ep (training-FLOP >= B4)",
                               **_rate_syn(cm_ep_runs), "compute_vs_B4": _compute_ratio(cm_ep_eff)},
            "CTRL_cm_wide": {"desc": f"plain B0 h{args.wide_hidden} @ 15 ep (wider: more capacity + compute)",
                             **_rate_syn(cm_wide_runs), "compute_vs_B4": _compute_ratio(cm_wide_eff)},
        },
        "headline_accuracy": {
            "MECH": across_seed_ci(mech_acc), "CTRL_iso": across_seed_ci(ctrl_iso_acc),
            "CTRL_cm_epochs": across_seed_ci(cm_ep_acc), "CTRL_cm_wide": across_seed_ci(cm_wide_acc),
        },
        "paired_B4_minus_control": {
            "anchor_B4_minus_CTRL_iso": anchor,
            "A1a_B4_minus_CTRL_cm_epochs": cm_epochs,
            "A1b_B4_minus_CTRL_cm_wide": cm_wide,
        },
        "val_epoch_diagnostic_plain_B0": val_diag,
        "runs": {"mech": mech_runs, "ctrl_iso": ctrl_iso_runs,
                 "ctrl_cm_epochs": cm_ep_runs, "ctrl_cm_wide": cm_wide_runs},
        "verdict": {
            "anchor": _verdict(anchor, "CTRL_iso (equal iterations)"),
            "A1a_training_flop_matched": _verdict(cm_epochs, f"CTRL_cm_epochs ({args.extra_epochs} ep, "
                                                  f"{cm_epochs['n_pairs']} seeds)"),
            "A1b_wider_higher_compute": _verdict(cm_wide, f"CTRL_cm_wide (h{args.wide_hidden})"),
            "overall": None,   # filled below
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    survives = (cm_epochs["excludes_zero"] and cm_epochs["mean_delta"] > 0) and \
               (cm_wide["excludes_zero"] and cm_wide["mean_delta"] > 0)
    partially = (cm_epochs["mean_delta"] > 0) or (cm_wide["mean_delta"] > 0)
    out["verdict"]["overall"] = (
        "B4's accuracy edge SURVIVES compute-matching on BOTH channels (more epochs AND a wider "
        "net): B4 beats a plain B0 given strictly greater compute. Not merely a compute effect."
        if survives else
        "B4's accuracy edge does NOT cleanly survive compute-matching: at least one compute-"
        "matched B0 is statistically indistinguishable from B4 -> the edge is substantially a "
        "compute-efficiency / convergence effect (B4 reaches a comparable point with fewer "
        "SynOps and faster convergence), not a free accuracy win."
        if partially else
        "A compute-matched plain B0 matches or exceeds B4 -> B4's fixed-budget win is a compute-"
        "efficiency / convergence effect, not an accuracy advantage at equal/greater compute.")

    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")
    added = SCALING.append_records(cm_ep_scal + cm_wide_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s)")
    print(f"ANCHOR B4-CTRL_iso delta {anchor['mean_delta']:+.4f} CI {anchor['ci95_t']}")
    print(f"A1a B4-CTRL_cm_epochs({args.extra_epochs}ep) delta {cm_epochs['mean_delta']:+.4f} "
          f"CI {cm_epochs['ci95_t']} excl0={cm_epochs['excludes_zero']}")
    print(f"A1b B4-CTRL_cm_wide(h{args.wide_hidden}) delta {cm_wide['mean_delta']:+.4f} "
          f"CI {cm_wide['ci95_t']} excl0={cm_wide['excludes_zero']}")
    print(f"OVERALL: {out['verdict']['overall']}")
    return out


if __name__ == "__main__":
    main()
