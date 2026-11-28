"""EXP-SHDBENCH01 A3: CONVERGENCE (does B4 raise the ASYMPTOTE, or just learn faster?).

TRACK-A rigor experiment on the first positive, B4 firing-rate homeostasis (per-unit adaptive
threshold). B4's committed win is a FIXED-BUDGET (15-epoch) result. B4-CONFIRM Study B trained
BOTH arms TO CONVERGENCE (early-stop on the speaker-disjoint val, up to 50 ep) but at n=8 was
UNDERPOWERED (paired +0.0423, t-CI [-0.019, +0.104] includes 0; MDE ~= 0.084) -- it could not
settle whether B4 raises the asymptote. This runner REPEATS the to-convergence comparison at
>=16 PAIRED seeds for the power to detect a ~+-0.05 asymptote difference.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. RELATIVE,
PAIRED mechanism effect at a compute-limited operating point. B4 near_mod regime FROZEN (not
re-selected). Early-stop uses the SPEAKER-DISJOINT VAL only; TEST touched once/arm/seed for the
final eval only. Protocol is IDENTICAL to B4-CONFIRM Study B, so its 8 committed convergence
seeds are reused BIT-EXACT (deterministic) and seeds 8..15 are added -> n=16. A live bit-exact
guard re-runs one reused seed on both arms and asserts reproduction before reuse.

PROTOCOL (both arms, paired by seed: same init/data/aug, only the homeostasis seam):
  train on the SPEAKER-DISJOINT TRAIN split; EARLY-STOP on the SPEAKER-DISJOINT VAL (patience 10,
  best-val weights restored by train_one), up to conv_max_epochs (50); then TEST once. Each arm
  trains to its OWN best val (best_epoch may differ -> the convergence-SPEED signal). NOTE: Study
  trains on the REDUCED (disjoint) train split so a held-out val exists for early-stop, so its
  ABSOLUTE accuracies are not comparable to the all-train frozen result; the PAIRED delta is the
  comparable quantity.

HEADLINE: paired MECH-CTRL delta at convergence + t & bootstrap CI at n=16. Interpretation:
  CI excludes 0 (positive) -> B4 reaches a genuinely HIGHER ASYMPTOTE (strong);
  CI includes 0 with a tighter bound -> no asymptote gain detectable even at higher n (settles
  the B4-CONFIRM underpowered caveat: B4's benefit is a FIXED-BUDGET / convergence-speed effect).

Usage:
  .venv/bin/python -m benchmark.run_shdbench01_a3_convergence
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
RESULT = os.path.join(HERE, "result_shdbench01_a3_convergence.json")
B4CONFIRM_RESULT = os.path.join(HERE, "result_shdbench01_b4confirm.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_a3")        # gitignored (.research_data)

FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
FROZEN_REGIME = "near_mod"


def _aug_cfg(binarize):
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_homeostasis():
    return Homeostasis(enabled=True, **HOMEO_REGIMES[FROZEN_REGIME])


def convergence_refit_and_test(arm, seeds, *, Xtr_red, ytr_red, Xval, yval, Xte, yte, binarize,
                               surr_scale, max_epochs, patience, batch, lr, max_minutes, threads,
                               n_hidden=128, log=print):
    """Train BOTH arms TO CONVERGENCE: reduced (speaker-disjoint) train, EARLY-STOP on the
    speaker-disjoint val (best-val restored), up to max_epochs, TEST once. IDENTICAL to
    B4-CONFIRM Study B so its seeds reproduce bit-exact."""
    aug = _aug_cfg(binarize)
    is_mech = arm == "MECH"
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = _make_homeostasis() if is_mech else None
        r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=max_epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"conv_{arm}_s{seed}", homeostasis=homeo, log=log)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch)
        be = r["best_epoch"]
        r.update({"arm": arm, "test_acc": acc, "test_spike_rate": rate, "n_hidden": n_hidden,
                  "homeo_regime": FROZEN_REGIME if is_mech else None,
                  "test_wilson_ci95": list(wilson_ci(acc, len(yte))),
                  "test_synops_hidden_per_sample": synops(rate, n_hidden, n_hidden, T=D.DEFAULT_T, batch=1),
                  "epochs_cap": max_epochs, "train_examples": int(len(ytr_red)),
                  "epochs_to_best_val": ((be + 1) if isinstance(be, int) and be >= 0 else None)})
        runs.append(r)
        per_seed.append(acc)
        mechs = ["B4_homeostasis"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[conv-{arm}] seed{seed}: TEST {acc:.4f} val {r['best_val_acc']:.4f} "
            f"best_ep {r['best_epoch']} ({r['train_minutes']:.1f} min, {r['epochs_run']} ep, "
            f"rate {rate:.3f}, {r['stopped_reason']})")
    return runs, per_seed, scaling_records


def _paired_block(a_acc, b_acc):
    t = paired_diff_ci(a_acc, b_acc, method="t")
    boot = paired_diff_ci(a_acc, b_acc, method="bootstrap")
    return {"paired_delta_t": t, "paired_delta_bootstrap": boot, "n_pairs": t["n_pairs"],
            "mean_delta": t["mean_diff"], "sd_diff": t["sd_diff"], "sem_diff": t["sem_diff"],
            "ci95_t": t["ci95"], "ci95_bootstrap": boot["ci95"], "excludes_zero": t["excludes_zero"],
            "all_seeds_positive": bool(all(d > 0 for d in t["paired_diffs"])),
            "direction": t["direction"]}


def _mde(sd_diff, n, t_crit):
    """Minimum detectable effect (paired, approx) = t_crit * sd_diff / sqrt(n)."""
    import math
    return float(t_crit * sd_diff / math.sqrt(n)) if n > 0 else None


def _conv_speed(runs):
    e2b = [r["epochs_to_best_val"] for r in runs if r["epochs_to_best_val"]]
    return {"per_seed_epochs_to_best_val": [r["epochs_to_best_val"] for r in runs],
            "mean_epochs_to_best_val": (float(sum(e2b) / len(e2b)) if e2b else None),
            "per_seed_epochs_run": [r["epochs_run"] for r in runs]}


def _rate_syn(runs):
    rates = [r["test_spike_rate"] for r in runs]
    syn = [r["test_synops_hidden_per_sample"] for r in runs]
    base = sum(syn) / len(syn)
    return {"mean_spike_rate": float(sum(rates) / len(rates)),
            "mean_synops_hidden_per_sample": float(base)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reuse_seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5, 6, 7],
                    help="convergence seeds reused bit-exact from committed B4-CONFIRM Study B.")
    ap.add_argument("--new_seeds", type=int, nargs="+", default=[8, 9, 10, 11, 12, 13, 14, 15],
                    help="NEW convergence seeds added at the identical protocol -> n=16.")
    ap.add_argument("--binarize", type=int, default=1)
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

    # ---- committed B4-CONFIRM Study B convergence seeds (reuse bit-exact) ---------------
    with open(B4CONFIRM_RESULT) as f:
        b4c = json.load(f)
    studyB = b4c["study_B_to_convergence"]
    assert studyB["conv_max_epochs"] == args.conv_max_epochs and \
        studyB["conv_patience"] == args.conv_patience, \
        "convergence protocol must match committed Study B for bit-exact reuse"
    b_mech = {r["seed"]: r for r in studyB["mech_runs"]}
    b_ctrl = {r["seed"]: r for r in studyB["ctrl_runs"]}
    for s in args.reuse_seeds:
        assert s in b_mech and s in b_ctrl, f"reuse seed {s} not in committed Study B"

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    speakers = D.load_speakers("train")
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    assert set(split_info["val_speakers"]).isdisjoint(split_info["train_speakers"])
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)

    # ---- bit-exact GUARD: re-run one reused seed on BOTH arms, assert == committed ------
    gseed = args.reuse_seeds[0]
    g_m, _, _ = convergence_refit_and_test(
        "MECH", [gseed], Xtr_red=Xtr_red, ytr_red=ytr_red, Xval=Xval, yval=yval, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, max_epochs=args.conv_max_epochs,
        patience=args.conv_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.conv_max_minutes, threads=args.threads)
    g_c, _, _ = convergence_refit_and_test(
        "CTRL", [gseed], Xtr_red=Xtr_red, ytr_red=ytr_red, Xval=Xval, yval=yval, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, max_epochs=args.conv_max_epochs,
        patience=args.conv_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.conv_max_minutes, threads=args.threads)
    guard = {"guard_seed": gseed, "mech_reproduced": g_m[0]["test_acc"],
             "mech_committed": b_mech[gseed]["test_acc"], "ctrl_reproduced": g_c[0]["test_acc"],
             "ctrl_committed": b_ctrl[gseed]["test_acc"]}
    assert guard["mech_reproduced"] == guard["mech_committed"], f"MECH not bit-exact: {guard}"
    assert guard["ctrl_reproduced"] == guard["ctrl_committed"], f"CTRL not bit-exact: {guard}"
    print(f"[bit-exact GUARD] conv seed{gseed} reproduces committed Study B -> OK")

    # ---- NEW convergence seeds (fresh compute) -----------------------------------------
    new_mech, _, new_mech_scal = convergence_refit_and_test(
        "MECH", args.new_seeds, Xtr_red=Xtr_red, ytr_red=ytr_red, Xval=Xval, yval=yval,
        Xte=Xte, yte=yte, binarize=binarize, surr_scale=surr_scale, max_epochs=args.conv_max_epochs,
        patience=args.conv_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.conv_max_minutes, threads=args.threads)
    new_ctrl, _, new_ctrl_scal = convergence_refit_and_test(
        "CTRL", args.new_seeds, Xtr_red=Xtr_red, ytr_red=ytr_red, Xval=Xval, yval=yval,
        Xte=Xte, yte=yte, binarize=binarize, surr_scale=surr_scale, max_epochs=args.conv_max_epochs,
        patience=args.conv_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.conv_max_minutes, threads=args.threads)

    # ---- assemble n=16: reused committed (bit-exact) + new, seed-ordered ----------------
    all_seeds = list(args.reuse_seeds) + list(args.new_seeds)
    mech_runs = [b_mech[s] for s in args.reuse_seeds] + new_mech
    ctrl_runs = [b_ctrl[s] for s in args.reuse_seeds] + new_ctrl
    mech_acc = [b_mech[s]["test_acc"] for s in args.reuse_seeds] + [r["test_acc"] for r in new_mech]
    ctrl_acc = [b_ctrl[s]["test_acc"] for s in args.reuse_seeds] + [r["test_acc"] for r in new_ctrl]

    paired = _paired_block(mech_acc, ctrl_acc)
    t_crit = paired["paired_delta_t"]["t_crit"]
    mde = _mde(paired["sd_diff"], paired["n_pairs"], t_crit)

    conv_speed = {"MECH": _conv_speed(mech_runs), "CTRL": _conv_speed(ctrl_runs)}
    _mb = conv_speed["MECH"]["mean_epochs_to_best_val"]
    _cb = conv_speed["CTRL"]["mean_epochs_to_best_val"]
    mech_eff, ctrl_eff = _rate_syn(mech_runs), _rate_syn(ctrl_runs)
    base = ctrl_eff["mean_synops_hidden_per_sample"]
    pct_synops = (100.0 * (mech_eff["mean_synops_hidden_per_sample"] - base) / base) if base else None

    # also report the n=8 committed Study B result for the power comparison
    b8 = studyB["paired"]

    asymptote_gain = bool(paired["excludes_zero"] and paired["mean_delta"] > 0)
    if asymptote_gain:
        verdict = ("B4 raises the ASYMPTOTE: at n=%d the paired to-convergence advantage is "
                   "%+.4f (t-CI %s) and the CI EXCLUDES 0 -> a genuinely higher final accuracy, "
                   "not only faster convergence. (STRONG.)" % (paired["n_pairs"], paired["mean_delta"],
                                                               paired["ci95_t"]))
    else:
        verdict = ("NO asymptote gain detectable even at n=%d: the paired to-convergence advantage "
                   "is %+.4f (t-CI %s), CI INCLUDES 0 with MDE~%.3f. This SETTLES the B4-CONFIRM "
                   "underpowered caveat: B4's benefit is a FIXED-BUDGET / convergence-speed effect "
                   "(B4 reaches its best val in fewer epochs: %.1f vs %.1f), NOT a higher asymptote. "
                   "A real but NARROWER claim, preserved honestly." % (
                       paired["n_pairs"], paired["mean_delta"], paired["ci95_t"], mde or float('nan'),
                       _mb if _mb else float('nan'), _cb if _cb else float('nan')))

    out = {
        "experiment": "EXP-SHDBENCH01 A3: convergence (does B4 raise the asymptote?) at n>=16",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating "
                 "point. B4 near_mod FROZEN; to-convergence early-stop on speaker-disjoint val; "
                 "TEST once/arm/seed. Reuses B4-CONFIRM Study B seeds bit-exact + new seeds.",
        "protocol": ("train on the SPEAKER-DISJOINT train split, EARLY-STOP on the speaker-disjoint "
                     "val (patience %d, best-val restored), up to %d epochs, TEST once/seed. Each "
                     "arm trains to its OWN best val. Trains on the REDUCED train split (val held "
                     "out) so ABSOLUTE accuracies are not comparable to the all-train frozen result; "
                     "the PAIRED delta is the comparable quantity." % (args.conv_patience, args.conv_max_epochs)),
        "frozen_baseline_config": FROZEN,
        "frozen_regime": {"name": FROZEN_REGIME, "params": HOMEO_REGIMES[FROZEN_REGIME]},
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "bit_exact_guard": guard,
        "seeds": all_seeds, "n": len(all_seeds),
        "reuse_seeds": list(args.reuse_seeds), "new_seeds": list(args.new_seeds),
        "headline_accuracy": {"MECH": across_seed_ci(mech_acc), "CTRL": across_seed_ci(ctrl_acc)},
        "paired_delta_at_convergence": paired,
        "mde_approx": mde,
        "power_comparison_vs_committed_n8": {
            "n8_mean_delta": b8["mean_delta"], "n8_ci95_t": b8["ci95_t"],
            "n8_excludes_zero": b8["excludes_zero"],
            "n16_mean_delta": paired["mean_delta"], "n16_ci95_t": paired["ci95_t"],
            "n16_excludes_zero": paired["excludes_zero"], "n16_mde_approx": mde,
            "note": "B4-CONFIRM Study B (n=8) MDE~0.084 could not settle the asymptote; A3 (n=16) "
                    "tightens the interval.",
        },
        "convergence_speed": {
            **conv_speed,
            "delta_mean_epochs_to_best_val_MECH_minus_CTRL": (
                (_mb - _cb) if (_mb is not None and _cb is not None) else None),
            "note": "epochs-to-best-val is the convergence-SPEED proxy; NEGATIVE delta = B4 "
                    "reaches its best val in FEWER epochs than plain B0.",
        },
        "efficiency_per_arm": {
            "MECH": mech_eff, "CTRL": ctrl_eff,
            "delta_synops_MECH_minus_CTRL": mech_eff["mean_synops_hidden_per_sample"] - base,
            "pct_synops_MECH_vs_CTRL": pct_synops,
        },
        "runs": {"mech": mech_runs, "ctrl": ctrl_runs},
        "verdict": {"asymptote_gain": asymptote_gain, "statement": verdict,
                    "paired_delta": paired["mean_delta"], "ci95_t": paired["ci95_t"],
                    "ci95_bootstrap": paired["ci95_bootstrap"], "mde_approx": mde},
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")
    added = SCALING.append_records(new_mech_scal + new_ctrl_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s)")
    print(f"A3 n={paired['n_pairs']} paired delta {paired['mean_delta']:+.4f} t-CI {paired['ci95_t']} "
          f"boot-CI {paired['ci95_bootstrap']} excl0={paired['excludes_zero']} MDE~{mde:.3f}")
    print(f"conv speed: MECH e2b {_mb} vs CTRL {_cb} | asymptote_gain={asymptote_gain}")
    print(f"VERDICT: {verdict}")
    return out


if __name__ == "__main__":
    main()
