"""EXP-SHDBENCH01 B4-CONFIRM: decisive robustness replication of the B4 homeostasis POSITIVE.

B4 (firing-rate homeostasis / per-unit adaptive threshold) was the FIRST mechanism in the
SHDBENCH01 series to HELP accuracy: paired MECH-CTRL = +0.0883 (t-CI excludes 0), all 5/5
seeds positive, AND -9.8% SynOps (efficiency-positive). Before that positive is treated as
settled it must survive two stress tests the original agent flagged. This runner executes BOTH
on the SAME frozen near_mod regime (r*=0.18, beta=0.10, tau=20) with NO re-selection.

  (A) MORE SEEDS  -- does +0.088 survive n>=10 at the SAME fixed-budget protocol? Reuse the
      committed 5 paired seeds (bit-exact) and add >=5 new, all at the fixed 15-epoch refit on
      ALL train. Report paired MECH-CTRL delta + t & bootstrap CI at n>=10.

  (B) TO-CONVERGENCE -- is the gain a convergence-SPEED artifact or a real ASYMPTOTE gain? The
      original used a FIXED 15-epoch refit and B4 converged faster. Re-train BOTH arms to
      convergence: up to conv_max_epochs with EARLY-STOPPING on the SPEAKER-DISJOINT VAL
      (patience ~10) so each arm trains to its OWN best val, then eval TEST once. >=8 paired
      seeds. If the advantage SHRINKS to ~0 at convergence -> B4 helped UNDER A FIXED COMPUTE
      BUDGET (faster convergence/stabilization), NOT a higher asymptote. If it PERSISTS at
      convergence (CI excludes 0) -> B4 reaches a genuinely higher asymptote.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. RELATIVE,
PAIRED mechanism effect at a compute-limited operating point. TEST is touched ONLY for the
final eval, never for selection / early-stop / regime choice; the near_mod regime is FROZEN
(no re-selection on anything); early-stop in (B) uses the SPEAKER-DISJOINT VAL only.

The sign is NOT tuned toward: a shrink-to-zero at convergence is a VALUABLE, PRESERVED finding
(a real but narrower claim), not a failure. Both outcomes reported plainly.

Usage:
  .venv/bin/python -m benchmark.run_mechanism_b4confirm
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
RESULT = os.path.join(HERE, "result_shdbench01_b4confirm.json")
B4_RESULT = os.path.join(HERE, "result_shdbench01_b4.json")       # committed B4 (reuse source)
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_b4confirm")             # gitignored (.research_data)

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val) -- IDENTICAL to B4. Unchanged.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)

# FROZEN homeostasis regime -- selected ONCE on the speaker-disjoint val in the original B4 run.
# NO re-selection here. r*=0.18, beta=0.10, tau=20.
FROZEN_REGIME = "near_mod"

# Original B4 committed per-seed TEST (seeds 0..4) -- loaded from B4_RESULT at runtime; these
# literals are the expected bit-for-bit reference for the live determinism guard.
B4_MECH_PER_SEED = [0.661660777385159, 0.7000883392226148, 0.6183745583038869,
                    0.6554770318021201, 0.5993816254416962]
B4_CTRL_PER_SEED = [0.5282685512367491, 0.571113074204947, 0.6104240282685512,
                    0.553886925795053, 0.5300353356890459]
CTRL_MODIFY2_PER_SEED = [0.5283, 0.5711, 0.6104, 0.5539, 0.5300]   # 4-dp cross-check


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in BOTH arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_homeostasis():
    """Fresh frozen-regime Homeostasis (B4) for the MECH arm's POSTsynaptic seam."""
    return Homeostasis(enabled=True, **HOMEO_REGIMES[FROZEN_REGIME])


def _finalize_run(r, arm, Xte, yte, *, is_mech, n_hidden, epochs_cap, train_examples):
    """Attach TEST eval + efficiency fields to a train_one result dict (shared by both studies)."""
    model = r.pop("_model")
    acc, rate = evaluate(model, Xte, yte, batch=256)      # deterministic TEST eval (final only)
    r["test_acc"] = acc
    r["test_spike_rate"] = rate
    r["arm"] = arm
    r["homeo_regime"] = FROZEN_REGIME if is_mech else None
    r["homeo_params"] = HOMEO_REGIMES[FROZEN_REGIME] if is_mech else None
    r["test_wilson_ci95"] = list(wilson_ci(acc, len(yte)))
    r["test_synops_hidden_per_sample"] = synops(rate, n_hidden, n_hidden, T=D.DEFAULT_T, batch=1)
    r["epochs_cap"] = epochs_cap
    r["train_examples"] = int(train_examples)
    return r


def frozen_refit_and_test(arm, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
                          frozen_epochs, batch, lr, max_minutes, threads, n_hidden=128, log=print):
    """STUDY A: FIXED-budget refit on ALL train (no val monitor, fixed epoch budget) per seed,
    then TEST once each -- IDENTICAL to the original B4 frozen protocol (so reused + new seeds
    are drawn from the same distribution). arm in {MECH, CTRL}; paired seeds across arms."""
    aug = _aug_cfg(binarize)
    is_mech = arm == "MECH"
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = _make_homeostasis() if is_mech else None
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"A_frozen_{arm}_s{seed}", homeostasis=homeo, log=log)
        r = _finalize_run(r, arm, Xte, yte, is_mech=is_mech, n_hidden=n_hidden,
                          epochs_cap=frozen_epochs, train_examples=len(ytr_full))
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ["B4_homeostasis"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[A-frozen-{arm}] seed{seed}: TEST {r['test_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, rate {r['test_spike_rate']:.3f}, "
            f"{r['epochs_run']} ep, {r['stopped_reason']})")
    return runs, per_seed, scaling_records


def convergence_refit_and_test(arm, seeds, *, Xtr_red, ytr_red, Xval, yval, Xte, yte, binarize,
                               surr_scale, max_epochs, patience, batch, lr, max_minutes, threads,
                               n_hidden=128, log=print):
    """STUDY B: train BOTH arms TO CONVERGENCE -- train on the SPEAKER-DISJOINT train split,
    EARLY-STOP on the SPEAKER-DISJOINT val (patience; best-val weights restored by train_one),
    up to max_epochs, then TEST once. The val NEVER leaks into TEST; TEST touched once/seed.
    Each arm trains to its OWN best val (best_epoch may differ between arms -> that is the
    convergence-speed signal). Paired seeds across arms (same init/data/aug; only the seam)."""
    aug = _aug_cfg(binarize)
    is_mech = arm == "MECH"
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = _make_homeostasis() if is_mech else None
        r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=max_epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"B_conv_{arm}_s{seed}", homeostasis=homeo, log=log)
        r = _finalize_run(r, arm, Xte, yte, is_mech=is_mech, n_hidden=n_hidden,
                          epochs_cap=max_epochs, train_examples=len(ytr_red))
        # epochs-to-best-val = convergence-SPEED proxy (best_epoch selected on the disjoint val)
        be = r["best_epoch"]
        r["epochs_to_best_val"] = (be + 1) if isinstance(be, int) and be >= 0 else None
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ["B4_homeostasis"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[B-conv-{arm}] seed{seed}: TEST {r['test_acc']:.4f} val {r['best_val_acc']:.4f} "
            f"best_ep {r['best_epoch']} ({r['train_minutes']:.1f} min, {r['epochs_run']} ep run, "
            f"rate {r['test_spike_rate']:.3f}, {r['stopped_reason']})")
    return runs, per_seed, scaling_records


def _rate_syn(runs):
    rates = [r["test_spike_rate"] for r in runs]
    syn = [r["test_synops_hidden_per_sample"] for r in runs]
    return {"mean_spike_rate": float(sum(rates) / len(rates)),
            "mean_synops_hidden_per_sample": float(sum(syn) / len(syn)),
            "per_seed_spike_rate": [float(x) for x in rates],
            "per_seed_synops": [float(x) for x in syn]}


def _efficiency_block(mech_runs, ctrl_runs):
    me, ce = _rate_syn(mech_runs), _rate_syn(ctrl_runs)
    base = ce["mean_synops_hidden_per_sample"]
    return {
        "MECH": me, "CTRL": ce,
        "delta_spike_rate_MECH_minus_CTRL": me["mean_spike_rate"] - ce["mean_spike_rate"],
        "delta_synops_MECH_minus_CTRL": me["mean_synops_hidden_per_sample"] - base,
        "pct_synops_MECH_vs_CTRL": (100.0 * (me["mean_synops_hidden_per_sample"] - base) / base
                                    if base else None),
    }


def _paired_block(mech_acc, ctrl_acc):
    t = paired_diff_ci(mech_acc, ctrl_acc, method="t")
    boot = paired_diff_ci(mech_acc, ctrl_acc, method="bootstrap")
    return {
        "MECH_headline": across_seed_ci(mech_acc), "CTRL_headline": across_seed_ci(ctrl_acc),
        "paired_delta_MECH_minus_CTRL_t": t,
        "paired_delta_MECH_minus_CTRL_bootstrap": boot,
        "n_pairs": t["n_pairs"],
        "mean_delta": t["mean_diff"],
        "ci95_t": t["ci95"], "ci95_bootstrap": boot["ci95"],
        "excludes_zero": t["excludes_zero"],
        "all_seeds_positive": bool(all(d > 0 for d in t["paired_diffs"])),
        "direction": t["direction"],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse_seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4],
                    help="Study A: seeds reused bit-exact from the committed B4 result.")
    ap.add_argument("--new_seeds", type=int, nargs="+", default=[5, 6, 7, 8, 9],
                    help="Study A: NEW seeds added at the same fixed-budget protocol.")
    ap.add_argument("--conv_seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5, 6, 7],
                    help="Study B: paired seeds trained to convergence (>=8).")
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=15.0)
    ap.add_argument("--conv_max_epochs", type=int, default=50)
    ap.add_argument("--conv_patience", type=int, default=10)
    ap.add_argument("--conv_max_minutes", type=float, default=40.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)
    surr_scale = FROZEN["surr_scale"]

    # ---- committed B4 result: reuse source + bit-exact reference -----------------------
    with open(B4_RESULT) as f:
        b4 = json.load(f)
    assert b4["regime_selection_on_sd_val"]["selected_regime"] == FROZEN_REGIME, \
        "committed B4 regime must be the frozen near_mod regime"
    b4_mech_runs = {r["seed"]: r for r in b4["mech_frozen_runs"]}
    b4_ctrl_runs = {r["seed"]: r for r in b4["ctrl_frozen_runs"]}

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    speakers = D.load_speakers("train")
    assert len(speakers) == len(ytr_full)

    # ---- SPEAKER-DISJOINT split (IDENTICAL to B4; used ONLY for Study B early-stop) -----
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    assert set(split_info["val_speakers"]).isdisjoint(split_info["train_speakers"])
    print(f"[speaker-disjoint] val speakers {split_info['val_speakers']} "
          f"({len(yval)} trials) | train {len(ytr_red)} | classes both sides: "
          f"{split_info['all_classes_both_sides']}")

    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only

    # =====================================================================================
    # STUDY A -- MORE SEEDS at the fixed 15-epoch refit (reuse committed 0-4 + new 5-9)
    # =====================================================================================
    print("\n=== STUDY A: MORE SEEDS (fixed-budget) ===")
    # live bit-exact determinism GUARD: re-run the first reuse seed on BOTH arms and assert it
    # reproduces the committed TEST number to full precision (CTRL + MECH deterministic pairing).
    guard_seed = args.reuse_seeds[0]
    g_mech_runs, _, _ = frozen_refit_and_test(
        "MECH", [guard_seed], Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)
    g_ctrl_runs, _, _ = frozen_refit_and_test(
        "CTRL", [guard_seed], Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)
    guard = {
        "guard_seed": guard_seed,
        "mech_reproduced": g_mech_runs[0]["test_acc"],
        "mech_committed": b4_mech_runs[guard_seed]["test_acc"],
        "ctrl_reproduced": g_ctrl_runs[0]["test_acc"],
        "ctrl_committed": b4_ctrl_runs[guard_seed]["test_acc"],
    }
    assert guard["mech_reproduced"] == guard["mech_committed"], \
        f"MECH seed{guard_seed} NOT bit-exact: {guard['mech_reproduced']} != {guard['mech_committed']}"
    assert guard["ctrl_reproduced"] == guard["ctrl_committed"], \
        f"CTRL seed{guard_seed} NOT bit-exact: {guard['ctrl_reproduced']} != {guard['ctrl_committed']}"
    print(f"[bit-exact GUARD] seed{guard_seed} MECH {guard['mech_reproduced']:.6f}=="
          f"{guard['mech_committed']:.6f} ; CTRL {guard['ctrl_reproduced']:.6f}=="
          f"{guard['ctrl_committed']:.6f}  OK")

    # NEW seeds (fresh compute) at the identical fixed-budget protocol
    a_mech_new, a_mech_new_acc, a_mech_scal = frozen_refit_and_test(
        "MECH", args.new_seeds, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)
    a_ctrl_new, a_ctrl_new_acc, a_ctrl_scal = frozen_refit_and_test(
        "CTRL", args.new_seeds, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)

    # assemble n>=10: reuse committed 0-4 (bit-exact) + new 5-9, seed-ordered
    a_mech_runs = [b4_mech_runs[s] for s in args.reuse_seeds] + a_mech_new
    a_ctrl_runs = [b4_ctrl_runs[s] for s in args.reuse_seeds] + a_ctrl_new
    a_mech_acc = [b4_mech_runs[s]["test_acc"] for s in args.reuse_seeds] + a_mech_new_acc
    a_ctrl_acc = [b4_ctrl_runs[s]["test_acc"] for s in args.reuse_seeds] + a_ctrl_new_acc
    a_seeds = list(args.reuse_seeds) + list(args.new_seeds)
    studyA = {
        "protocol": "fixed-budget refit on ALL train, 15-epoch cap (no val monitor), TEST "
                    "once/seed -- IDENTICAL to the original B4 frozen protocol.",
        "seeds": a_seeds, "n": len(a_seeds),
        "reuse_seeds": list(args.reuse_seeds), "new_seeds": list(args.new_seeds),
        "bit_exact_guard": guard,
        "paired": _paired_block(a_mech_acc, a_ctrl_acc),
        "efficiency_spike_rate_synops_per_arm": _efficiency_block(a_mech_runs, a_ctrl_runs),
        "mech_runs": a_mech_runs, "ctrl_runs": a_ctrl_runs,
        "cross_check_ctrl_vs_modify2": {
            "modify2_per_seed": CTRL_MODIFY2_PER_SEED,
            "this_ctrl_reuse_per_seed": [b4_ctrl_runs[s]["test_acc"] for s in args.reuse_seeds],
        },
    }
    pa = studyA["paired"]
    print(f"[STUDY A] n={studyA['n']} paired delta {pa['mean_delta']:+.4f} "
          f"t-CI {pa['ci95_t']} boot-CI {pa['ci95_bootstrap']} excludes_0={pa['excludes_zero']} "
          f"all_pos={pa['all_seeds_positive']} -> {pa['direction'].upper()}")

    # =====================================================================================
    # STUDY B -- TO CONVERGENCE (early-stop on the speaker-disjoint val; eval TEST once)
    # =====================================================================================
    print("\n=== STUDY B: TO-CONVERGENCE (early-stop on speaker-disjoint val) ===")
    b_mech_runs, b_mech_acc, b_mech_scal = convergence_refit_and_test(
        "MECH", args.conv_seeds, Xtr_red=Xtr_red, ytr_red=ytr_red, Xval=Xval, yval=yval,
        Xte=Xte, yte=yte, binarize=binarize, surr_scale=surr_scale,
        max_epochs=args.conv_max_epochs, patience=args.conv_patience, batch=args.batch,
        lr=args.lr, max_minutes=args.conv_max_minutes, threads=args.threads)
    b_ctrl_runs, b_ctrl_acc, b_ctrl_scal = convergence_refit_and_test(
        "CTRL", args.conv_seeds, Xtr_red=Xtr_red, ytr_red=ytr_red, Xval=Xval, yval=yval,
        Xte=Xte, yte=yte, binarize=binarize, surr_scale=surr_scale,
        max_epochs=args.conv_max_epochs, patience=args.conv_patience, batch=args.batch,
        lr=args.lr, max_minutes=args.conv_max_minutes, threads=args.threads)

    def _conv_speed(runs):
        e2b = [r["epochs_to_best_val"] for r in runs if r["epochs_to_best_val"]]
        return {"per_seed_epochs_to_best_val": [r["epochs_to_best_val"] for r in runs],
                "mean_epochs_to_best_val": (float(sum(e2b) / len(e2b)) if e2b else None),
                "per_seed_epochs_run": [r["epochs_run"] for r in runs]}
    conv_speed = {"MECH": _conv_speed(b_mech_runs), "CTRL": _conv_speed(b_ctrl_runs)}
    _mb, _cb = conv_speed["MECH"]["mean_epochs_to_best_val"], conv_speed["CTRL"]["mean_epochs_to_best_val"]
    studyB = {
        "protocol": "train on the SPEAKER-DISJOINT train split, EARLY-STOP on the "
                    "SPEAKER-DISJOINT val (patience %d, best-val weights restored), up to %d "
                    "epochs, TEST once/seed. Each arm trains to its OWN best val. TEST never "
                    "used for early-stop. Note: Study B trains on the reduced (disjoint) train "
                    "split so a held-out val exists for early-stop, so its ABSOLUTE accuracies "
                    "are not directly comparable to Study A (all-train); the PAIRED delta is "
                    "the comparable quantity." % (args.conv_patience, args.conv_max_epochs),
        "seeds": list(args.conv_seeds), "n": len(args.conv_seeds),
        "conv_max_epochs": args.conv_max_epochs, "conv_patience": args.conv_patience,
        "paired": _paired_block(b_mech_acc, b_ctrl_acc),
        "convergence_speed": {
            **conv_speed,
            "delta_mean_epochs_to_best_val_MECH_minus_CTRL": (
                (_mb - _cb) if (_mb is not None and _cb is not None) else None),
            "note": "epochs-to-best-val is the convergence-SPEED proxy; a NEGATIVE delta means "
                    "MECH (B4) reaches its best val in FEWER epochs than CTRL.",
        },
        "efficiency_spike_rate_synops_per_arm": _efficiency_block(b_mech_runs, b_ctrl_runs),
        "mech_runs": b_mech_runs, "ctrl_runs": b_ctrl_runs,
    }
    pb = studyB["paired"]
    print(f"[STUDY B] n={studyB['n']} paired delta {pb['mean_delta']:+.4f} "
          f"t-CI {pb['ci95_t']} boot-CI {pb['ci95_bootstrap']} excludes_0={pb['excludes_zero']} "
          f"all_pos={pb['all_seeds_positive']} -> {pb['direction'].upper()}")

    # =====================================================================================
    # VERDICT -- robustness of the fixed-budget positive + convergence interpretation
    # =====================================================================================
    a_robust = bool(pa["excludes_zero"] and pa["mean_delta"] > 0)
    b_persists = bool(pb["excludes_zero"] and pb["mean_delta"] > 0)
    if b_persists:
        conv_verdict = "asymptote_gain"
        conv_statement = ("B4 reaches a genuinely HIGHER ASYMPTOTE: the paired advantage "
                          "PERSISTS when both arms train to convergence (CI excludes 0).")
    else:
        conv_verdict = "fixed_budget_speed_only"
        conv_statement = ("B4 helps UNDER A FIXED COMPUTE BUDGET (faster convergence / "
                          "stabilization), NOT a higher asymptote: at convergence the paired "
                          "advantage is not distinguishable from 0 (CI includes 0). A real but "
                          "NARROWER claim -- preserved honestly, not a failure.")

    out = {
        "experiment": "EXP-SHDBENCH01 B4-CONFIRM (robustness replication of the B4 firing-rate "
                      "homeostasis POSITIVE: more seeds + to-convergence)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico "
                 "!= biological. RELATIVE, PAIRED mechanism effect at a compute-limited "
                 "operating point. Two stress tests on the FROZEN near_mod regime (r*=0.18, "
                 "beta=0.10, tau=20); NO re-selection; TEST touched once/arm/seed for final "
                 "eval only; Study-B early-stop uses the SPEAKER-DISJOINT VAL only.",
        "frozen_regime": {"name": FROZEN_REGIME, "params": HOMEO_REGIMES[FROZEN_REGIME],
                          "selected_in": "original B4 run (committed), NOT re-selected here"},
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "original_b4_positive": {
            "paired_delta": b4["headline"]["paired_delta_MECH_minus_CTRL_t"]["mean_diff"],
            "ci95_t": b4["headline"]["paired_delta_MECH_minus_CTRL_t"]["ci95"],
            "mech_per_seed": B4_MECH_PER_SEED, "ctrl_per_seed": B4_CTRL_PER_SEED,
            "delta_synops_MECH_minus_CTRL": b4["efficiency_spike_rate_synops_per_arm"][
                "delta_synops_MECH_minus_CTRL"],
        },
        "study_A_more_seeds": studyA,
        "study_B_to_convergence": studyB,
        "verdict": {
            "A_fixed_budget_positive_robust_at_n>=10": a_robust,
            "A_statement": (f"At n={studyA['n']} the fixed-budget paired advantage is "
                            f"{pa['mean_delta']:+.4f} (t-CI {pa['ci95_t']}), "
                            f"{'ROBUST (CI excludes 0, positive)' if a_robust else 'NOT robust (CI includes 0)'}."),
            "B_convergence_verdict": conv_verdict,
            "B_statement": conv_statement,
            "B_paired_delta_at_convergence": pb["mean_delta"],
            "B_ci95_t": pb["ci95_t"],
            "efficiency_note": ("Study A SynOps delta "
                                f"{studyA['efficiency_spike_rate_synops_per_arm']['pct_synops_MECH_vs_CTRL']:+.1f}% ; "
                                "Study B SynOps delta "
                                f"{studyB['efficiency_spike_rate_synops_per_arm']['pct_synops_MECH_vs_CTRL']:+.1f}% "
                                "(negative = fewer SynOps for B4 = efficiency-positive)."),
            "revised_B4_verdict": (
                "B4 firing-rate homeostasis is a ROBUST fixed-budget POSITIVE" if a_robust else
                "B4's fixed-budget positive did NOT replicate at n>=10") + "; " + (
                "and reaches a higher asymptote (persists to convergence)." if b_persists else
                "but the gain is a FIXED-COMPUTE-BUDGET / convergence-speed effect, not a "
                "higher asymptote (shrinks to ~0 at convergence)."),
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    # scaling: append NEW Study-A seeds + ALL Study-B seeds (committed B4 seeds 0-4 already
    # logged; dedup skips them). Study B records carry epochs_cap=conv_max_epochs + reduced
    # train_examples -> distinct dedup key from Study A, no collision.
    added = SCALING.append_records(a_mech_scal + a_ctrl_scal + b_mech_scal + b_ctrl_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print(f"\nVERDICT A (more seeds): robust_at_n>=10={a_robust} | "
          f"delta {pa['mean_delta']:+.4f} t-CI {pa['ci95_t']}")
    print(f"VERDICT B (convergence): {conv_verdict} | delta {pb['mean_delta']:+.4f} "
          f"t-CI {pb['ci95_t']} | {conv_statement}")
    return out


if __name__ == "__main__":
    main()
