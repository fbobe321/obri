"""EXP-SHDBENCH01 (B1): probabilistic synaptic release vs a capacity-matched control.

FIRST biological-MECHANISM benchmark on the strengthened recurrent B0 baseline. This is
a VALID RELATIVE comparison at a COMPUTE-LIMITED operating point (the absolute SHD
accuracy is capped ~0.56 on this 4-core CPU; established and fine). We measure the
RELATIVE, PAIRED marginal effect of the mechanism, NOT a literature-absolute number.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. The
measured biological release statistics do NOT transfer to a trained unit; Pr here is a
fixed engineering hyperparameter, not a measured biological value.

DESIGN (everything identical between arms except the release gate):
  Arm MECH (B1 ON) : recurrent SNN + ProbabilisticRelease at the RECURRENT presyn seam
                     (input seam = Identity). Fixed Pr (ZERO trainable params) selected on
                     the SPEAKER-DISJOINT val only. Trained stochastic (Bernoulli). At TEST:
                     EXPECTED release (scale by Pr, deterministic) is the headline inference
                     convention; a STOCHASTIC-eval number is also reported.
  Arm CTRL (B0)    : identical recurrent SNN, IdentityMechanism, SAME hidden, SAME params,
                     SAME light augmentation, SAME surrogate scale -> capacity-matched.

CONFOUND CONTROL: light augmentation is held CONSTANT (ON) in BOTH arms, so B1's effect
is its MARGINAL contribution OVER an already-augmented baseline, NOT augmentation it
happens to re-add (B1 stochastic release is itself a regularizer; this isolates whether
it helps BEYOND augmentation).

PROTOCOL (non-negotiable): Pr selected on the speaker-disjoint val ONLY; frozen; refit on
ALL train; TEST once per seed; >=5 paired seeds. PAIRED per-seed difference (MECH-CTRL)
with a paired t + bootstrap CI. A mechanism "helps" only if the paired CI excludes 0.
TEST is touched ONLY for the final eval, never for selection / early-stop / Pr choice.

BOUNDS: <= ~16 training runs total; each early-stops/caps wall-clock + checkpoints.
  Pr sweep (MECH, seed0): 3 runs ; CTRL efficiency (seed0): 1 run ; MECH frozen: 5 ;
  CTRL frozen: 5  => 14 runs. hidden=256 is SKIPPED to respect the run cap.

Usage:
  .venv/bin/python -m benchmark.run_mechanism --seeds 0 1 2 3 4
"""
import os
import json
import time
import argparse

from . import shd_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import wilson_ci, across_seed_ci, paired_diff_ci, synops, hardware_accounting_spec
from .mechanisms import ProbabilisticRelease, IdentityMechanism
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_shdbench01_b1.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_b1")        # gitignored (.research_data)

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val). Build on it UNCHANGED.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
CTRL_MODIFY2_PER_SEED = [0.5283, 0.5711, 0.6104, 0.5539, 0.5300]   # sanity cross-check


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in BOTH arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _set_eval_stochastic(model, flag):
    """Toggle stochastic-vs-expected eval on any ProbabilisticRelease seam of `model`."""
    for m in (getattr(model, "mechanism", None), getattr(model, "mechanism_rec", None)):
        if isinstance(m, ProbabilisticRelease):
            m.eval_stochastic = bool(flag)


def _make_mech(pr, seed):
    """Fresh (input, recurrent) mechanisms for one run: B1 at the RECURRENT seam only."""
    return IdentityMechanism(), ProbabilisticRelease(pr=pr, seed=seed, enabled=True)


def select_release_prob(Xtr_red, ytr_red, Xval, yval, *, prs, binarize, surr_scale,
                        epochs, patience, batch, lr, max_minutes, threads, n_hidden=128,
                        log=print):
    """SPEAKER-DISJOINT-VAL-ONLY selection of Pr for the MECH arm. Takes NO test data.

    Also runs the CTRL arm (B0) once at seed 0 for the paired LEARNING-EFFICIENCY
    comparison (epochs/examples-to-best-val). Returns (best_pr, sweep, ctrl_eff)."""
    aug = _aug_cfg(binarize)
    sweep = []
    for pr in prs:
        _, mech_rec = _make_mech(pr, seed=0)
        r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                      seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale, ckpt_tag=f"sel_b1_pr{pr}",
                      mechanism_rec=mech_rec, log=log)
        r.pop("_model", None)
        e2b = (r["best_epoch"] + 1) if r["best_epoch"] is not None and r["best_epoch"] >= 0 else None
        sweep.append({"arm": "MECH", "pr": pr, "val_acc": r["best_val_acc"],
                      "best_epoch": r["best_epoch"], "epochs_to_best_val": e2b,
                      "examples_to_best_val": (e2b * len(ytr_red)) if e2b else None,
                      "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                      "train_minutes": r["train_minutes"]})
        log(f"[sel-B1] Pr={pr} -> DISJOINT-VAL {r['best_val_acc']:.4f} "
            f"(best_ep {r['best_epoch']}, {r['train_minutes']:.1f} min, {r['stopped_reason']})")

    # CTRL (B0) once, seed 0, same val-monitored budget -> paired efficiency reference.
    rc = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                   seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                   max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                   augment=aug, surr_scale=surr_scale, ckpt_tag="sel_ctrl",
                   mechanism_rec=IdentityMechanism(), log=log)
    rc.pop("_model", None)
    e2b_c = (rc["best_epoch"] + 1) if rc["best_epoch"] is not None and rc["best_epoch"] >= 0 else None
    ctrl_eff = {"arm": "CTRL", "pr": None, "val_acc": rc["best_val_acc"],
                "best_epoch": rc["best_epoch"], "epochs_to_best_val": e2b_c,
                "examples_to_best_val": (e2b_c * len(ytr_red)) if e2b_c else None,
                "epochs_run": rc["epochs_run"], "stopped_reason": rc["stopped_reason"],
                "train_minutes": rc["train_minutes"]}
    log(f"[sel-CTRL] B0 -> DISJOINT-VAL {rc['best_val_acc']:.4f} (best_ep {rc['best_epoch']})")

    # selection: argmax disjoint-val accuracy (tie-break: higher Pr = milder perturbation)
    best = max(sweep, key=lambda c: (c["val_acc"], c["pr"]))
    return best["pr"], sweep, ctrl_eff


def _eval_test_both_conventions(model, Xte, yte, batch, is_mech):
    """TEST eval. For MECH: EXPECTED (headline) + STOCHASTIC (secondary). CTRL: one number."""
    _set_eval_stochastic(model, False)
    acc_exp, rate_exp = evaluate(model, Xte, yte, batch=batch)      # expected / deterministic
    out = {"test_acc": acc_exp, "test_spike_rate": rate_exp}
    if is_mech:
        _set_eval_stochastic(model, True)
        acc_sto, rate_sto = evaluate(model, Xte, yte, batch=batch)  # stochastic sampling at eval
        _set_eval_stochastic(model, False)
        out["test_acc_stochastic_eval"] = acc_sto
        out["test_spike_rate_stochastic_eval"] = rate_sto
    return out


def refit_and_test(arm, pr, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
                   frozen_epochs, batch, lr, max_minutes, threads, n_hidden=128, log=print):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) per seed,
    then TEST once each. arm in {"MECH","CTRL"}. Paired seeds across arms."""
    aug = _aug_cfg(binarize)
    is_mech = arm == "MECH"
    runs, per_seed_exp, per_seed_sto, scaling_records = [], [], [], []
    for seed in seeds:
        mech_rec = (ProbabilisticRelease(pr=pr, seed=seed, enabled=True) if is_mech
                    else IdentityMechanism())
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"frozen_{arm}_s{seed}", mechanism_rec=mech_rec, log=log)
        model = r.pop("_model")
        te = _eval_test_both_conventions(model, Xte, yte, batch, is_mech)
        r.update(te)
        r["arm"] = arm
        r["release_pr"] = pr if is_mech else None
        r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
        r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                     T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr_full))
        runs.append(r)
        per_seed_exp.append(r["test_acc"])
        per_seed_sto.append(r.get("test_acc_stochastic_eval"))
        mechs = ["B1_probabilistic_release"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
        extra = (f" | stoch {r['test_acc_stochastic_eval']:.4f}" if is_mech else "")
        log(f"[frozen-{arm}] seed{seed}: TEST(expected) {r['test_acc']:.4f}{extra} "
            f"({r['train_minutes']:.1f} min, rate {r['test_spike_rate']:.3f})")
    return runs, per_seed_exp, per_seed_sto, scaling_records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--prs", type=float, nargs="+", default=[0.5, 0.7, 0.9])
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--sweep_epochs", type=int, default=45)
    ap.add_argument("--sweep_patience", type=int, default=8)
    ap.add_argument("--sweep_max_minutes", type=float, default=8.0)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=8.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)
    surr_scale = FROZEN["surr_scale"]

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    speakers = D.load_speakers("train")
    assert len(speakers) == len(ytr_full)

    # ---- SPEAKER-DISJOINT split (faithful unseen-speaker proxy; TEST untouched) ------
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    assert set(split_info["val_speakers"]).isdisjoint(split_info["train_speakers"])
    print(f"[speaker-disjoint] val speakers {split_info['val_speakers']} "
          f"({len(yval)} trials) | classes both sides: {split_info['all_classes_both_sides']}")

    # ---- Pr SELECTION on the speaker-disjoint val ONLY (+ CTRL efficiency ref) --------
    best_pr, sweep, ctrl_eff = select_release_prob(
        Xtr_red, ytr_red, Xval, yval, prs=args.prs, binarize=binarize, surr_scale=surr_scale,
        epochs=args.sweep_epochs, patience=args.sweep_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.sweep_max_minutes, threads=args.threads)
    mech_eff = next(s for s in sweep if s["pr"] == best_pr)
    print(f"[FROZEN Pr] selected on speaker-disjoint val = {best_pr} "
          f"(val_acc {mech_eff['val_acc']:.4f})")

    # ---- FROZEN: refit on ALL train, TEST once/seed, >=5 PAIRED seeds -----------------
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only
    mech_runs, mech_exp, mech_sto, mech_scal = refit_and_test(
        "MECH", best_pr, args.seeds, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)
    ctrl_runs, ctrl_exp, _, ctrl_scal = refit_and_test(
        "CTRL", None, args.seeds, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads)

    # ---- PAIRED analysis (seed k -> same init/data/aug; only the release gate differs) -
    mech_head = across_seed_ci(mech_exp)
    ctrl_head = across_seed_ci(ctrl_exp)
    paired_t = paired_diff_ci(mech_exp, ctrl_exp, method="t")
    paired_boot = paired_diff_ci(mech_exp, ctrl_exp, method="bootstrap")
    # stochastic-eval headline (secondary) + its paired delta vs the SAME control.
    mech_head_sto = across_seed_ci([a for a in mech_sto if a is not None])
    paired_t_sto = paired_diff_ci(mech_sto, ctrl_exp, method="t")

    capacity_matched = (mech_runs[0]["n_params"] == ctrl_runs[0]["n_params"])
    verdict = paired_t["direction"]      # helps / hurts / neutral (expected-eval headline)

    out = {
        "experiment": "EXP-SHDBENCH01 (B1: probabilistic synaptic release vs capacity-matched B0)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico "
                 "!= biological. RELATIVE, PAIRED mechanism effect at a compute-limited "
                 "operating point (absolute SHD acc capped ~0.56 on this 4-core CPU).",
        "methodology": {
            "design": "Two arms identical except the release gate. MECH = ProbabilisticRelease "
                      "(Bernoulli(Pr)) at the RECURRENT presyn seam (input seam = Identity); "
                      "CTRL = IdentityMechanism. Fixed Pr -> ZERO trainable params -> "
                      "capacity-matched by construction.",
            "seam": "recurrent seam only (mechanism_rec); input seam = Identity.",
            "confound_control": "light augmentation held CONSTANT (ON) in BOTH arms -> B1's "
                                "effect is its MARGINAL contribution OVER an already-augmented "
                                "baseline, not augmentation it re-adds.",
            "selection": "Pr selected on the SPEAKER-DISJOINT val ONLY; TEST never used for "
                         "selection / early-stop / Pr choice.",
            "inference_convention": "headline = EXPECTED release (scale presyn by Pr, "
                                    "deterministic eval, dropout-style); secondary = STOCHASTIC "
                                    "release kept at eval. Training = Bernoulli in both.",
            "pairing": "seed k -> identical model init, data order and augmentation across arms; "
                       "the ONLY difference is the release gate -> paired per-seed difference.",
            "frozen_eval": "winning config refit on ALL train for a fixed epoch budget (no val "
                           "monitor), TEST once per seed (>=5 paired seeds).",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "pr_selection_on_sd_val": {"prs_swept": args.prs, "selected_pr": best_pr, "sweep": sweep},
        "capacity_matched": bool(capacity_matched),
        "trainable_params": {"MECH": mech_runs[0]["n_params"], "CTRL": ctrl_runs[0]["n_params"]},
        "mech_frozen_runs": mech_runs,
        "ctrl_frozen_runs": ctrl_runs,
        "headline_expected_eval": {
            "MECH": mech_head, "CTRL": ctrl_head,
            "paired_delta_MECH_minus_CTRL_t": paired_t,
            "paired_delta_MECH_minus_CTRL_bootstrap": paired_boot,
        },
        "secondary_stochastic_eval": {
            "MECH": mech_head_sto,
            "paired_delta_MECH_minus_CTRL_t": paired_t_sto,
        },
        "learning_efficiency": {
            "note": "epochs/examples-to-best-val from the SPEAKER-DISJOINT-val-monitored "
                    "selection runs (seed 0, paired: same data/init, only the release gate "
                    "differs). n=1 (selection stage); directional only.",
            "MECH_best_pr": mech_eff, "CTRL": ctrl_eff,
            "delta_epochs_to_best_val_MECH_minus_CTRL": (
                (mech_eff["epochs_to_best_val"] - ctrl_eff["epochs_to_best_val"])
                if mech_eff["epochs_to_best_val"] and ctrl_eff["epochs_to_best_val"] else None),
        },
        "cross_check_ctrl_vs_modify2": {
            "modify2_per_seed": CTRL_MODIFY2_PER_SEED,
            "this_ctrl_per_seed": ctrl_exp,
            "note": "CTRL reuses the frozen MODIFY2 B0 config/seeds; values should match closely.",
        },
        "verdict": {
            "metric": "paired MECH-CTRL delta, expected-eval headline",
            "mean_delta": paired_t["mean_diff"],
            "ci95_t": paired_t["ci95"],
            "ci95_bootstrap": paired_boot["ci95"],
            "excludes_zero": paired_t["excludes_zero"],
            "decision": verdict,
            "statement": f"B1 probabilistic release is {verdict.upper()} relative to the "
                         f"capacity-matched control at this compute-limited operating point, with "
                         f"augmentation held constant (paired delta {paired_t['mean_diff']:+.4f}, "
                         f"t-CI {paired_t['ci95']}).",
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    added = SCALING.append_records(mech_scal + ctrl_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print(f"HEADLINE (expected-eval): MECH {mech_head['mean']:.4f} vs CTRL {ctrl_head['mean']:.4f} "
          f"| paired delta {paired_t['mean_diff']:+.4f} t-CI {paired_t['ci95']} "
          f"boot-CI {paired_boot['ci95']} | excludes_0={paired_t['excludes_zero']} -> {verdict.upper()}")
    print(f"Pr={best_pr} | capacity_matched={capacity_matched} | aug held constant=True")
    return out


if __name__ == "__main__":
    main()
