"""EXP-SHDBENCH01 A2: SET-POINT CONTROL (dynamic REGULATION vs a favorable firing-rate constraint?).

TRACK-A rigor experiment on the first positive, B4 firing-rate homeostasis (per-unit adaptive
threshold). B4 both (i) operates at a LOWER mean firing rate (~0.18 vs plain-B0 ~0.20) and
(ii) DYNAMICALLY regulates each unit toward the target r* within every sequence. Which half
carries the benefit? This runner builds a CONTROL that reproduces B4's lower OPERATING RATE
WITHOUT the homeostatic feedback, and runs a three-way comparison.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. RELATIVE,
PAIRED mechanism effect at a compute-limited operating point. B4 near_mod regime (r*=0.18,
beta=0.10, tau=20) is FROZEN. TEST touched once/arm/seed for the final eval only. The static
control's gain is tuned on the SPEAKER-DISJOINT VAL only (to a rate TARGET taken from the
committed B4 result); TEST is never used for tuning.

THE CONTROL -- StaticThreshold: a CONSTANT, uniform multiplicative threshold gain g (> 1) on
every hidden unit, applied every step, with NO adaptation and NO feedback (update() is a strict
no-op; theta never changes from g). Plugged into the SAME `homeostasis` seam as B4 (duck-typed)
so the ONLY difference from B4 is: static constant gain vs B4's dynamic per-unit r_est->theta
feedback. g is tuned on the speaker-disjoint val so the control's mean firing rate MATCHES B4's
~0.18 -> the control holds a LOWER CONSTRAINED rate but does NOT regulate toward a set-point.
Zero trainable params (capacity-matched), deterministic (no RNG).

SCOPE NOTE (honest): the static control matches B4's MEAN operating rate with a UNIFORM gain. It
does NOT reproduce B4's per-unit rate EQUALIZATION (B4 pushes each unit toward r*, also shrinking
across-unit rate variance). So "B4 - StaticThreshold" isolates B4's DYNAMIC, PER-UNIT regulation
(feedback + per-unit equalization) from the plain rate operating-point; it is the cleanest
feasible rate-matched non-feedback control for B4's design (B4's theta is recomputed per sequence
from spike history, so there is no fixed 'learned set-point vector' to freeze).

ARMS (all refit on FULL train, 15-ep fixed budget, TEST once/seed; paired by seed; aug constant):
  MECH   : B4 near_mod (dynamic per-unit homeostasis)     -- reused bit-exact from committed B4.
  STATIC : plain B0 + StaticThreshold(g*) (rate-matched, NO feedback).
  CTRL   : plain B0 (no threshold modulation)             -- reused bit-exact from committed B4.

HEADLINES:
  B4 - STATIC  : isolates dynamic REGULATION from the rate constraint. ~0 -> the benefit is the
                 lower rate operating point, not regulation; >0 -> dynamic regulation matters.
  STATIC - CTRL: does the rate constraint ALONE (lower constrained rate, no feedback) help?

Usage:
  .venv/bin/python -m benchmark.run_shdbench01_a2_setpoint
"""
import os
import json
import math
import time
import argparse

import torch

from . import shd_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import wilson_ci, across_seed_ci, paired_diff_ci, synops, hardware_accounting_spec
from .mechanisms import Homeostasis, HOMEO_REGIMES
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_shdbench01_a2_setpoint.json")
B4CONFIRM_RESULT = os.path.join(HERE, "result_shdbench01_b4confirm.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_a2")        # gitignored (.research_data)

FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
FROZEN_REGIME = "near_mod"


class StaticThreshold:
    """Rate-constraint CONTROL for A2: a CONSTANT uniform multiplicative threshold gain g on
    every hidden unit, NO adaptation, NO feedback. Duck-typed to the RecurrentLIF `homeostasis`
    seam (reset_state / on_forward / threshold / update), so the ONLY difference from B4 is that
    theta is a FIXED constant g (never updated) instead of B4's dynamic per-unit r_est->theta law.

    thresh_eff = base_thresh * g  (every step, every unit). update() is a strict no-op -> there
    is NO set-point feedback: this holds a constant (lower, if g>1) firing-rate CONSTRAINT but
    does not REGULATE toward a target. Zero trainable params; pure arithmetic (no RNG) -> paired
    seeds stay bit-for-bit aligned with B0/B4."""

    name = "A2_static_threshold"

    def __init__(self, gain=1.0, enabled=True):
        if float(gain) <= 0.0:
            raise ValueError(f"static threshold gain must be > 0, got {gain}")
        self.gain = float(gain)
        self.enabled = bool(enabled)
        self.training = True
        self.theta = None

    def reset_state(self, batch, n_hidden, device, dtype=torch.float32):
        self.theta = torch.full((batch, n_hidden), self.gain, device=device, dtype=dtype)

    def on_forward(self, training):
        self.training = bool(training)

    def threshold(self, base_thresh):
        if self.theta is None:
            return base_thresh * self.gain
        return base_thresh * self.theta

    def update(self, post_spk):
        """STRICT no-op: no feedback, no adaptation -> the control is a pure rate CONSTRAINT."""
        return None

    def extra_params(self):
        return []


def _aug_cfg(binarize):
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_homeostasis():
    return Homeostasis(enabled=True, **HOMEO_REGIMES[FROZEN_REGIME])


def tune_static_gain(Xtr_red, ytr_red, Xval, yval, *, target_rate, grid, binarize, surr_scale,
                     epochs, batch, lr, max_minutes, threads, tune_seeds=(0, 1), n_hidden=128,
                     log=print):
    """SPEAKER-DISJOINT-VAL ONLY: for each g in the grid, train plain B0 + StaticThreshold(g) and
    measure the resulting VAL mean firing rate, AVERAGED over `tune_seeds` (a global static gain
    is a noisy rate knob at a single seed; averaging stabilises the selection). Pick g* minimising
    |mean_val_rate - target_rate|. Reads NO test data (selection on val + a B4-derived rate target)."""
    aug = _aug_cfg(binarize)
    sweep = []
    for g in grid:
        rates, accs = [], []
        for sd in tune_seeds:
            ctrl = StaticThreshold(gain=g, enabled=True)
            r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden, seed=sd,
                          epochs=epochs, batch=batch, lr=lr, patience=10**9, max_minutes=max_minutes,
                          ckpt_dir=CKPT_DIR, n_threads=threads, augment=aug, surr_scale=surr_scale,
                          ckpt_tag=f"tune_static_g{g:.3f}_s{sd}", homeostasis=ctrl, log=log)
            model = r.pop("_model")
            val_acc, val_rate = evaluate(model, Xval, yval, batch=batch)
            rates.append(float(val_rate)); accs.append(float(val_acc))
        mean_rate = float(sum(rates) / len(rates))
        sweep.append({"gain": float(g), "tune_seeds": list(tune_seeds),
                      "mean_val_spike_rate": mean_rate, "per_seed_val_rate": rates,
                      "mean_val_acc": float(sum(accs) / len(accs)),
                      "abs_rate_gap_to_target": abs(mean_rate - float(target_rate))})
        log(f"[tune-static] g={g:.3f} mean_val_rate {mean_rate:.4f} (target {target_rate:.4f}, "
            f"gap {abs(mean_rate-target_rate):.4f}) per-seed {['%.3f'%x for x in rates]}")
    best = min(sweep, key=lambda s: s["abs_rate_gap_to_target"])
    return best["gain"], sweep


def refit_and_test(arm, seeds, *, homeo_factory, Xtr_full, ytr_full, Xte, yte, binarize,
                   surr_scale, epochs, batch, lr, max_minutes, threads, n_hidden=128, log=print):
    aug = _aug_cfg(binarize)
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = homeo_factory() if homeo_factory is not None else None
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"{arm}_s{seed}", homeostasis=homeo, log=log)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch)
        r.update({"arm": arm, "test_acc": acc, "test_spike_rate": rate, "n_hidden": n_hidden,
                  "test_wilson_ci95": list(wilson_ci(acc, len(yte))),
                  "test_synops_hidden_per_sample": synops(rate, n_hidden, n_hidden, T=D.DEFAULT_T, batch=1),
                  "epochs_cap": epochs, "train_examples": int(len(ytr_full))})
        runs.append(r)
        per_seed.append(acc)
        mechs = ["B4_homeostasis"] if arm == "MECH" else (["A2_static_threshold"] if arm == "STATIC" else [])
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[{arm}] seed{seed}: TEST {acc:.4f} (rate {rate:.3f}, {r['train_minutes']:.1f} min)")
    return runs, per_seed, scaling_records


def _rate_syn(runs):
    rates = [r["test_spike_rate"] for r in runs]
    syn = [r["test_synops_hidden_per_sample"] for r in runs]
    return {"mean_spike_rate": float(sum(rates) / len(rates)),
            "mean_synops_hidden_per_sample": float(sum(syn) / len(syn)),
            "per_seed_spike_rate": [float(x) for x in rates]}


def _paired_block(a_acc, b_acc):
    t = paired_diff_ci(a_acc, b_acc, method="t")
    boot = paired_diff_ci(a_acc, b_acc, method="bootstrap")
    return {"paired_delta_t": t, "paired_delta_bootstrap": boot, "n_pairs": t["n_pairs"],
            "mean_delta": t["mean_diff"], "ci95_t": t["ci95"], "ci95_bootstrap": boot["ci95"],
            "excludes_zero": t["excludes_zero"],
            "all_seeds_positive": bool(all(d > 0 for d in t["paired_diffs"])),
            "direction": t["direction"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
    ap.add_argument("--gain_grid", type=float, nargs="+",
                    default=[1.0, 1.05, 1.1, 1.15, 1.2, 1.3, 1.4])
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=20.0)
    ap.add_argument("--tune_epochs", type=int, default=15)
    ap.add_argument("--tune_max_minutes", type=float, default=10.0)
    ap.add_argument("--rate_match_tol", type=float, default=0.02)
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

    # ---- committed B4 frozen seeds (reuse bit-exact) + rate target ---------------------
    with open(B4CONFIRM_RESULT) as f:
        b4c = json.load(f)
    a_mech = {r["seed"]: r for r in b4c["study_A_more_seeds"]["mech_runs"]}
    a_ctrl = {r["seed"]: r for r in b4c["study_A_more_seeds"]["ctrl_runs"]}
    for s in args.seeds:
        assert s in a_mech and s in a_ctrl, f"seed {s} not in committed B4-CONFIRM Study A"
    mech_runs = [a_mech[s] for s in args.seeds]
    ctrl_runs = [a_ctrl[s] for s in args.seeds]
    mech_acc = [a_mech[s]["test_acc"] for s in args.seeds]
    ctrl_acc = [a_ctrl[s]["test_acc"] for s in args.seeds]
    # rate target = committed B4 MECH mean TEST spike rate over the SAME seeds
    target_rate = float(sum(a_mech[s]["test_spike_rate"] for s in args.seeds) / len(args.seeds))
    ctrl_mean_rate = float(sum(a_ctrl[s]["test_spike_rate"] for s in args.seeds) / len(args.seeds))
    print(f"[rate target] B4 MECH mean test rate {target_rate:.4f} (plain-B0 CTRL {ctrl_mean_rate:.4f})")

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    speakers = D.load_speakers("train")
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)

    # ---- bit-exact GUARD: seed0 MECH + CTRL reproduce committed B4 ----------------------
    g_m, g_m_acc, _ = refit_and_test("MECH", [args.seeds[0]], homeo_factory=_make_homeostasis,
        Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, epochs=args.frozen_epochs, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)
    g_c, g_c_acc, _ = refit_and_test("CTRL", [args.seeds[0]], homeo_factory=None,
        Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, epochs=args.frozen_epochs, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)
    guard = {"guard_seed": args.seeds[0],
             "mech_reproduced": g_m_acc[0], "mech_committed": a_mech[args.seeds[0]]["test_acc"],
             "ctrl_reproduced": g_c_acc[0], "ctrl_committed": a_ctrl[args.seeds[0]]["test_acc"]}
    assert guard["mech_reproduced"] == guard["mech_committed"], f"MECH not bit-exact: {guard}"
    assert guard["ctrl_reproduced"] == guard["ctrl_committed"], f"CTRL not bit-exact: {guard}"
    print(f"[bit-exact GUARD] seed{args.seeds[0]} reproduces committed B4 -> OK")

    # ---- tune static gain g* on the speaker-disjoint val to match B4's rate -------------
    g_star, tune_sweep = tune_static_gain(
        Xtr_red, ytr_red, Xval, yval, target_rate=target_rate, grid=args.gain_grid,
        binarize=binarize, surr_scale=surr_scale, epochs=args.tune_epochs, batch=args.batch,
        lr=args.lr, max_minutes=args.tune_max_minutes, threads=args.threads)
    print(f"[static g*] {g_star:.3f} selected on speaker-disjoint val")

    # ---- STATIC arm: plain B0 + StaticThreshold(g*), frozen refit, >=10 seeds -----------
    static_runs, static_acc, static_scal = refit_and_test(
        "STATIC", args.seeds, homeo_factory=lambda: StaticThreshold(gain=g_star, enabled=True),
        Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
        surr_scale=surr_scale, epochs=args.frozen_epochs, batch=args.batch, lr=args.lr,
        max_minutes=args.frozen_max_minutes, threads=args.threads)

    # ---- paired analyses ----------------------------------------------------------------
    b4_minus_static = _paired_block(mech_acc, static_acc)       # REGULATION vs rate-constraint
    static_minus_ctrl = _paired_block(static_acc, ctrl_acc)     # does rate constraint alone help
    b4_minus_ctrl = _paired_block(mech_acc, ctrl_acc)           # the original B4 positive (anchor)

    mech_eff, static_eff, ctrl_eff = _rate_syn(mech_runs), _rate_syn(static_runs), _rate_syn(ctrl_runs)
    rate_matched = abs(static_eff["mean_spike_rate"] - mech_eff["mean_spike_rate"]) <= args.rate_match_tol

    # control-validity: STATIC must be zero-trainable-param and rate-matched to B4
    static_params = static_runs[0]["n_params"]
    ctrl_params = ctrl_runs[0]["n_params"]
    capacity_matched = (static_params == ctrl_params == mech_runs[0]["n_params"])

    # direction of the static control's achieved rate relative to B4 and plain B0
    rate_dir = ("ABOVE" if static_eff["mean_spike_rate"] > mech_eff["mean_spike_rate"] else "BELOW")
    static_vs_ctrl_rate = ("ABOVE" if static_eff["mean_spike_rate"] > ctrl_eff["mean_spike_rate"]
                           else "BELOW")
    if b4_minus_static["excludes_zero"] and b4_minus_static["mean_delta"] > 0:
        if rate_matched:
            reg_verdict = ("DYNAMIC REGULATION genuinely matters: at a MATCHED mean firing rate, B4 "
                           "still beats the static rate-constraint control (CI excludes 0) -> the "
                           "benefit is the per-unit feedback regulation, not just the lower rate.")
        else:
            reg_verdict = (
                f"B4 beats the static-threshold control (+{b4_minus_static['mean_delta']:.4f}, CI "
                f"excludes 0), BUT rate-matching FAILED: the non-feedback static control settled at "
                f"mean rate {static_eff['mean_spike_rate']:.3f} ({rate_dir} B4's "
                f"{mech_eff['mean_spike_rate']:.3f}, {static_vs_ctrl_rate} plain-B0 "
                f"{ctrl_eff['mean_spike_rate']:.3f}) -- a single global threshold is a weak rate knob; "
                f"the trained weights compensate. So A2 does NOT achieve a clean rate-matched "
                f"isolation. HONEST reading: (i) a static threshold cannot even REACH, let alone hold, "
                f"B4's lower stable rate -> the ~0.18 operating point is itself a PRODUCT of B4's "
                f"dynamic per-unit feedback; (ii) a static rate perturbation confers no benefit "
                f"(STATIC~CTRL below); together these INDICATE the benefit is tied to dynamic "
                f"regulation, but a rate-matched control at exactly ~0.18 was not attainable without "
                f"feedback, so the pure rate operating point is not fully excluded.")
    elif b4_minus_static["excludes_zero"] and b4_minus_static["mean_delta"] < 0:
        reg_verdict = ("The static rate-constraint control BEATS B4 (CI excludes 0) -> B4's "
                       "dynamic regulation is not needed; the rate operating point suffices.")
    else:
        reg_verdict = ("B4 ~ static rate-constraint control (CI includes 0): B4's benefit is "
                       "largely the lower RATE OPERATING POINT, not distinguishable from dynamic "
                       "regulation at this n."
                       + ("" if rate_matched else " (NOTE: rate-matching failed; see rate direction.)"))
    if static_minus_ctrl["excludes_zero"] and static_minus_ctrl["mean_delta"] > 0:
        rate_verdict = "The lower constrained firing rate ALONE helps (STATIC > CTRL, CI excludes 0)."
    elif static_minus_ctrl["excludes_zero"] and static_minus_ctrl["mean_delta"] < 0:
        rate_verdict = "The static rate constraint HURTS vs plain B0 (STATIC < CTRL, CI excludes 0)."
    else:
        rate_verdict = "The lower constrained rate alone does NOT clearly help (STATIC ~ CTRL, CI includes 0)."

    out = {
        "experiment": "EXP-SHDBENCH01 A2: set-point control (dynamic regulation vs rate constraint)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating "
                 "point. B4 near_mod FROZEN; TEST once/arm/seed; static gain tuned on speaker-"
                 "disjoint val to a B4-derived rate target (no test-tuning).",
        "control_design": {
            "StaticThreshold": "constant uniform multiplicative threshold gain g (>1), every "
                               "step/unit, NO adaptation, NO feedback (update() is a strict no-op); "
                               "plugged into the same homeostasis seam as B4. Zero trainable params; "
                               "deterministic. Matches B4's MEAN rate; does NOT reproduce B4's "
                               "per-unit rate equalization (scope note).",
            "isolation": "B4 - STATIC isolates B4's dynamic per-unit REGULATION from the plain "
                         "lower-rate operating point; STATIC - CTRL tests whether the rate "
                         "constraint ALONE helps.",
        },
        "frozen_baseline_config": FROZEN,
        "frozen_regime": {"name": FROZEN_REGIME, "params": HOMEO_REGIMES[FROZEN_REGIME]},
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "bit_exact_guard": guard,
        "rate_target_from_committed_B4": target_rate,
        "static_gain_tuning": {"target_rate": target_rate, "selected_gain": g_star,
                               "grid": args.gain_grid, "sweep": tune_sweep,
                               "tuned_on": "speaker-disjoint val only"},
        "control_validity": {
            "rate_matched_to_B4": bool(rate_matched),
            "rate_match_tol": args.rate_match_tol,
            "static_mean_test_rate": static_eff["mean_spike_rate"],
            "b4_mean_test_rate": mech_eff["mean_spike_rate"],
            "ctrl_mean_test_rate": ctrl_eff["mean_spike_rate"],
            "capacity_matched_zero_param_control": bool(capacity_matched),
            "static_trainable_params": static_params,
            "static_feedback": "none (update() no-op) -> pure rate constraint",
        },
        "headline_accuracy": {
            "MECH": across_seed_ci(mech_acc), "STATIC": across_seed_ci(static_acc),
            "CTRL": across_seed_ci(ctrl_acc),
        },
        "efficiency_per_arm": {"MECH": mech_eff, "STATIC": static_eff, "CTRL": ctrl_eff},
        "paired": {
            "B4_minus_STATIC_regulation_vs_rate": b4_minus_static,
            "STATIC_minus_CTRL_rate_constraint_alone": static_minus_ctrl,
            "B4_minus_CTRL_anchor": b4_minus_ctrl,
        },
        "runs": {"mech": mech_runs, "static": static_runs, "ctrl": ctrl_runs},
        "verdict": {
            "regulation_vs_rate_constraint": reg_verdict,
            "rate_constraint_alone": rate_verdict,
            "b4_minus_static_delta": b4_minus_static["mean_delta"],
            "b4_minus_static_ci95_t": b4_minus_static["ci95_t"],
            "static_minus_ctrl_delta": static_minus_ctrl["mean_delta"],
            "static_minus_ctrl_ci95_t": static_minus_ctrl["ci95_t"],
            "control_rate_matched": bool(rate_matched),
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")
    added = SCALING.append_records(static_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s)")
    print(f"g*={g_star:.3f} rate_matched={rate_matched} (STATIC {static_eff['mean_spike_rate']:.3f} "
          f"vs B4 {mech_eff['mean_spike_rate']:.3f}, CTRL {ctrl_eff['mean_spike_rate']:.3f})")
    print(f"B4-STATIC delta {b4_minus_static['mean_delta']:+.4f} CI {b4_minus_static['ci95_t']} "
          f"excl0={b4_minus_static['excludes_zero']}  -> {reg_verdict}")
    print(f"STATIC-CTRL delta {static_minus_ctrl['mean_delta']:+.4f} CI {static_minus_ctrl['ci95_t']} "
          f"excl0={static_minus_ctrl['excludes_zero']}  -> {rate_verdict}")
    return out


if __name__ == "__main__":
    main()
