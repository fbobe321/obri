"""EXP-SHDBENCH01 (B4): firing-rate homeostasis / synaptic scaling (per-unit adaptive
threshold) vs a capacity-matched B0 control.

FOURTH biological-MECHANISM benchmark on the strengthened recurrent B0 baseline, and the
SECOND ADAPTIVE (online) mechanism — after B3 (Hebbian fast weights) and categorically
different from the FIXED presynaptic filters B1 (probabilistic release) and B2 (short-term
plasticity), which both came back as trustworthy NEGATIVES. Same rigor as B1/B2/B3. A VALID
RELATIVE comparison at a COMPUTE-LIMITED operating point (absolute SHD accuracy capped ~0.56
on this 4-core CPU; established and fine). We measure the RELATIVE, PAIRED marginal effect of
the mechanism, NOT a literature-absolute number.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. The
config-blind multiplicative firing-rate homeostasis of EXP-SYNSNN05 (Turrigiano 1998/2008
synaptic scaling; Zenke-Gerstner 2013 rate detector) is a reference for the FORM of the
control law only; (r*, beta, tau) here are FIXED engineering hyperparameters (a homeostatic
regime), not measured biological values.

DESIGN (everything identical between arms except the homeostasis seam):
  Arm MECH (B4 ON) : recurrent SNN + per-unit firing-rate Homeostasis at the SEPARATE
                     POSTsynaptic `homeostasis` seam on the hidden units (presyn mechanisms
                     and the B3 plasticity seam = off). Each unit carries a multiplicative
                     threshold gain theta tracking its online firing rate toward a FIXED
                     target r*: theta <- theta*(1+beta*(r_est-r*)) (down-regulate above r*,
                     up-regulate below). A FIXED (r*, beta, tau) regime (ZERO trainable params)
                     SELECTED on the SPEAKER-DISJOINT val only. theta is DETACHED inference-
                     time state (updated from .detach()ed spikes) -> NO second BPTT pathway;
                     weights CO-ADAPT with B4 on.
  Arm CTRL (B0)    : identical recurrent SNN, no homeostasis, SAME hidden, SAME params,
                     SAME light augmentation, SAME surrogate scale -> capacity-matched.

CONFOUND CONTROL: light augmentation held CONSTANT (ON) in BOTH arms, so B4's effect is its
MARGINAL contribution OVER an already-augmented baseline.

PROTOCOL (non-negotiable): regime selected on the speaker-disjoint val ONLY; frozen; refit
on ALL train; TEST once per seed; >=5 paired seeds. PAIRED per-seed difference (MECH-CTRL)
with a paired t + bootstrap CI. A mechanism "helps" only if the paired CI excludes 0.
TEST is touched ONLY for the final eval, never for selection / early-stop / regime choice.

B4 is ADAPTIVE and directly changes firing rate -> the EFFICIENCY axis (spike-rate / SynOps)
matters: homeostasis that LOWERS firing toward a target could trade accuracy for efficiency,
or stabilize training. Tested honestly; positive / negative / neutral all valid; the sign is
NOT tuned toward. If B4 HELPS (paired CI excludes 0, >0) it is the FIRST mechanism to help
accuracy in the series -> FLAG PROMINENTLY.

BOUNDS: <= ~16 training runs total; each early-stops/caps wall-clock + checkpoints. B4 is O(n)
per step (a per-unit EMA + threshold update), cheaper than B3's bmm, so frozen caps let BOTH
arms complete the full fixed epoch budget (fair comparison).
  regime sweep (MECH, seed0): 4 runs ; CTRL efficiency (seed0): 1 run ; MECH frozen: 5 ;
  CTRL frozen: 5  => 15 runs.

Usage:
  .venv/bin/python -m benchmark.run_mechanism_b4 --seeds 0 1 2 3 4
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
RESULT = os.path.join(HERE, "result_shdbench01_b4.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_b4")        # gitignored (.research_data)

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val). Build on it UNCHANGED.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
CTRL_MODIFY2_PER_SEED = [0.5283, 0.5711, 0.6104, 0.5539, 0.5300]   # sanity cross-check (bit-for-bit)

# Firing-rate-homeostasis (r*, beta) regimes swept on the speaker-disjoint val (default: all 4).
DEFAULT_REGIMES = ["near_weak", "near_mod", "low_weak", "low_mod"]


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in BOTH arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_homeostasis(regime_name):
    """Fresh Homeostasis (B4) for the MECH arm's POSTsynaptic `homeostasis` seam."""
    params = HOMEO_REGIMES[regime_name]
    return Homeostasis(enabled=True, **params)


def select_regime(Xtr_red, ytr_red, Xval, yval, *, regimes, binarize, surr_scale,
                  epochs, patience, batch, lr, max_minutes, threads, n_hidden=128, log=print,
                  device="cpu"):
    """SPEAKER-DISJOINT-VAL-ONLY selection of the homeostasis regime for the MECH arm.
    Takes NO test data.

    Also runs the CTRL arm (B0) once at seed 0 for the paired LEARNING-EFFICIENCY
    comparison (epochs/examples-to-best-val). Returns (best_regime, sweep, ctrl_eff)."""
    aug = _aug_cfg(binarize)
    sweep = []
    for regime in regimes:
        homeo = _make_homeostasis(regime)
        r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                      seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale, ckpt_tag=f"sel_b4_{regime}",
                      homeostasis=homeo, log=log, device=device)
        r.pop("_model", None)
        e2b = (r["best_epoch"] + 1) if r["best_epoch"] is not None and r["best_epoch"] >= 0 else None
        sweep.append({"arm": "MECH", "regime": regime, "params": HOMEO_REGIMES[regime],
                      "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                      "epochs_to_best_val": e2b,
                      "examples_to_best_val": (e2b * len(ytr_red)) if e2b else None,
                      "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                      "train_minutes": r["train_minutes"]})
        log(f"[sel-B4] regime={regime} {HOMEO_REGIMES[regime]} -> DISJOINT-VAL {r['best_val_acc']:.4f} "
            f"(best_ep {r['best_epoch']}, {r['train_minutes']:.1f} min, {r['stopped_reason']})")

    # CTRL (B0) once, seed 0, same val-monitored budget -> paired efficiency reference.
    rc = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                   seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                   max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                   augment=aug, surr_scale=surr_scale, ckpt_tag="sel_ctrl_b4",
                   homeostasis=None, log=log, device=device)
    rc.pop("_model", None)
    e2b_c = (rc["best_epoch"] + 1) if rc["best_epoch"] is not None and rc["best_epoch"] >= 0 else None
    ctrl_eff = {"arm": "CTRL", "regime": None, "val_acc": rc["best_val_acc"],
                "best_epoch": rc["best_epoch"], "epochs_to_best_val": e2b_c,
                "examples_to_best_val": (e2b_c * len(ytr_red)) if e2b_c else None,
                "epochs_run": rc["epochs_run"], "stopped_reason": rc["stopped_reason"],
                "train_minutes": rc["train_minutes"]}
    log(f"[sel-CTRL] B0 -> DISJOINT-VAL {rc['best_val_acc']:.4f} (best_ep {rc['best_epoch']})")

    # selection: argmax disjoint-val accuracy (tie-break: alphabetical regime name = stable)
    best = max(sweep, key=lambda c: (c["val_acc"], c["regime"]))
    return best["regime"], sweep, ctrl_eff


def refit_and_test(arm, regime, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
                   frozen_epochs, batch, lr, max_minutes, threads, n_hidden=128, log=print,
                   device="cpu"):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) per seed,
    then TEST once each. arm in {"MECH","CTRL"}. Paired seeds across arms.
    B4 is deterministic (no RNG) -> a single TEST number per seed (no eval-convention split)."""
    aug = _aug_cfg(binarize)
    is_mech = arm == "MECH"
    runs, per_seed, scaling_records = [], [], []
    for seed in seeds:
        homeo = _make_homeostasis(regime) if is_mech else None
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale,
                      ckpt_tag=f"frozen_b4_{arm}_s{seed}", homeostasis=homeo, log=log,
                      device=device)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch, device=device)   # deterministic TEST eval
        r["test_acc"] = acc
        r["test_spike_rate"] = rate
        r["arm"] = arm
        r["homeo_regime"] = regime if is_mech else None
        r["homeo_params"] = HOMEO_REGIMES[regime] if is_mech else None
        r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
        r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                     T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr_full))
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ["B4_homeostasis"] if is_mech else []
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=mechs, n_in=D.N_INPUT_CHANNELS, n_out=20))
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
    ap.add_argument("--sweep_epochs", type=int, default=45)
    ap.add_argument("--sweep_patience", type=int, default=8)
    ap.add_argument("--sweep_max_minutes", type=float, default=7.0)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=15.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--device", type=str, default="cpu",
                    help="cpu (default, bit-identical to committed results) | cuda (GPU). "
                         "GPU results are NOT bit-identical to CPU (FP nondeterminism across "
                         "devices); paired MECH/CTRL comparisons must be SAME-device.")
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

    # ---- REGIME SELECTION on the speaker-disjoint val ONLY (+ CTRL efficiency ref) ----
    best_regime, sweep, ctrl_eff = select_regime(
        Xtr_red, ytr_red, Xval, yval, regimes=args.regimes, binarize=binarize,
        surr_scale=surr_scale, epochs=args.sweep_epochs, patience=args.sweep_patience,
        batch=args.batch, lr=args.lr, max_minutes=args.sweep_max_minutes, threads=args.threads,
        device=args.device)
    mech_eff = next(s for s in sweep if s["regime"] == best_regime)
    print(f"[FROZEN regime] selected on speaker-disjoint val = {best_regime} "
          f"{HOMEO_REGIMES[best_regime]} (val_acc {mech_eff['val_acc']:.4f})")

    # ---- FROZEN: refit on ALL train, TEST once/seed, >=5 PAIRED seeds -----------------
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only
    mech_runs, mech_acc, mech_scal = refit_and_test(
        "MECH", best_regime, args.seeds, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads,
        device=args.device)
    ctrl_runs, ctrl_acc, ctrl_scal = refit_and_test(
        "CTRL", best_regime, args.seeds, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte,
        binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
        batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes, threads=args.threads,
        device=args.device)

    # ---- PAIRED analysis (seed k -> same init/data/aug; only the homeostasis seam differs) --
    mech_head = across_seed_ci(mech_acc)
    ctrl_head = across_seed_ci(ctrl_acc)
    paired_t = paired_diff_ci(mech_acc, ctrl_acc, method="t")
    paired_boot = paired_diff_ci(mech_acc, ctrl_acc, method="bootstrap")

    capacity_matched = (mech_runs[0]["n_params"] == ctrl_runs[0]["n_params"])
    verdict = paired_t["direction"]      # helps / hurts / neutral

    # spike-rate / SynOp efficiency per arm (homeostasis directly changes firing rate)
    def _rate_syn(runs):
        rates = [r["test_spike_rate"] for r in runs]
        syn = [r["test_synops_hidden_per_sample"] for r in runs]
        return {"mean_spike_rate": float(sum(rates) / len(rates)),
                "mean_synops_hidden_per_sample": float(sum(syn) / len(syn)),
                "per_seed_spike_rate": [float(x) for x in rates],
                "per_seed_synops": [float(x) for x in syn]}
    mech_eff_rs = _rate_syn(mech_runs)
    ctrl_eff_rs = _rate_syn(ctrl_runs)

    flagged = bool(paired_t["excludes_zero"] and paired_t["mean_diff"] > 0)

    out = {
        "experiment": "EXP-SHDBENCH01 (B4: firing-rate homeostasis / synaptic scaling "
                      "(per-unit adaptive threshold) vs capacity-matched B0)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico "
                 "!= biological. RELATIVE, PAIRED mechanism effect at a compute-limited "
                 "operating point (absolute SHD acc capped ~0.56 on this 4-core CPU). SECOND "
                 "ADAPTIVE mechanism (online per-unit threshold homeostasis toward a target "
                 "firing rate), after B3 and unlike the FIXED filters B1/B2.",
        "methodology": {
            "design": "Two arms identical except the homeostasis seam. MECH = Homeostasis "
                      "(per-unit multiplicative threshold gain theta tracking the online firing "
                      "rate toward a fixed target r*) at the SEPARATE POSTsynaptic `homeostasis` "
                      "seam (presyn mechanisms / B3 plasticity = off); CTRL = no homeostasis. "
                      "FIXED (r*, beta, tau) regime -> ZERO trainable params -> capacity-matched "
                      "by construction.",
            "seam": "postsynaptic `homeostasis` seam only (thresh_eff = base_thresh * theta used "
                    "in BOTH the soft-reset term and spike_fn(mem - thresh_eff)); presyn and B3 "
                    "plasticity seams off. theta, r_est are per-unit (batch, n_hidden) vectors, "
                    "reset to (1, r*) per sequence.",
            "control_law": "config-blind multiplicative homeostasis (EXP-SYNSNN05 form): after "
                           "the post spike, r_est <- decay*r_est + (1-decay)*spk (EMA, "
                           "decay=exp(-1/tau)); theta <- theta*(1+beta*(r_est-r*)); theta clipped "
                           "to [theta_min, theta_max]. A unit ABOVE r* raises its threshold "
                           "(down-regulate); BELOW r* lowers it (up-regulate) -> pushes every "
                           "unit toward the single fixed target rate r*.",
            "bptt_safety": "theta and r_est are updated ONLY from .detach()ed post spikes -> they "
                           "carry NO slow-weight gradient and are never optimized (no "
                           "nn.Parameter). thresh_eff is a detached (constant) per-unit threshold; "
                           "its VALUE shifts the membrane so the forward spikes train the slow "
                           "weights co-adapt to, but theta is never differentiated -> SINGLE BPTT "
                           "pathway, no gradient double-counting. Inference-time adaptation on top "
                           "of BPTT-trained slow weights.",
            "confound_control": "light augmentation held CONSTANT (ON) in BOTH arms -> B4's "
                                "effect is its MARGINAL contribution OVER an already-augmented "
                                "baseline.",
            "selection": "homeostasis regime selected on the SPEAKER-DISJOINT val ONLY; TEST "
                         "never used for selection / early-stop / regime choice.",
            "determinism": "B4 is deterministic (no RNG): the r_est / theta updates are pure "
                           "arithmetic on detached tensors, touching NO global RNG, so train == "
                           "eval (one TEST number per seed) and paired seeds stay bit-for-bit "
                           "aligned (CTRL reproduces the frozen B0 baseline).",
            "pairing": "seed k -> identical model init, data order and augmentation across arms; "
                       "the ONLY difference is the homeostasis seam -> paired per-seed difference.",
            "frozen_eval": "winning regime refit on ALL train for a fixed epoch budget (no val "
                           "monitor), TEST once per seed (>=5 paired seeds). Walltime caps set so "
                           "BOTH arms complete the full fixed epoch budget (fair comparison).",
            "co_adaptation": "slow weights train WITH B4 active (adaptive threshold present every "
                             "forward), so the comparison is co-adapted MECH vs co-adapted CTRL, "
                             "not a post-hoc bolt-on.",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "homeo_regimes_defined": HOMEO_REGIMES,
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "regime_selection_on_sd_val": {"regimes_swept": args.regimes,
                                       "selected_regime": best_regime,
                                       "selected_params": HOMEO_REGIMES[best_regime],
                                       "sweep": sweep},
        "capacity_matched": bool(capacity_matched),
        "trainable_params": {"MECH": mech_runs[0]["n_params"], "CTRL": ctrl_runs[0]["n_params"]},
        "mech_frozen_runs": mech_runs,
        "ctrl_frozen_runs": ctrl_runs,
        "headline": {
            "MECH": mech_head, "CTRL": ctrl_head,
            "paired_delta_MECH_minus_CTRL_t": paired_t,
            "paired_delta_MECH_minus_CTRL_bootstrap": paired_boot,
        },
        "efficiency_spike_rate_synops_per_arm": {
            "MECH": mech_eff_rs, "CTRL": ctrl_eff_rs,
            "delta_spike_rate_MECH_minus_CTRL": mech_eff_rs["mean_spike_rate"] - ctrl_eff_rs["mean_spike_rate"],
            "delta_synops_MECH_minus_CTRL": mech_eff_rs["mean_synops_hidden_per_sample"] - ctrl_eff_rs["mean_synops_hidden_per_sample"],
            "note": "SynOps = spike_rate * n_hidden * n_hidden * T (recurrent layer, per sample). "
                    "Homeostasis directly changes firing rate: a target BELOW baseline lowers the "
                    "spike rate (fewer SynOps -> cheaper inference) while a near-baseline target "
                    "stabilizes it. Read the accuracy delta against this efficiency delta.",
        },
        "learning_efficiency": {
            "note": "epochs/examples-to-best-val from the SPEAKER-DISJOINT-val-monitored "
                    "selection runs (seed 0, paired: same data/init, only the homeostasis "
                    "seam differs). n=1 (selection stage); directional only.",
            "MECH_best_regime": mech_eff, "CTRL": ctrl_eff,
            "delta_epochs_to_best_val_MECH_minus_CTRL": (
                (mech_eff["epochs_to_best_val"] - ctrl_eff["epochs_to_best_val"])
                if mech_eff["epochs_to_best_val"] and ctrl_eff["epochs_to_best_val"] else None),
        },
        "cross_check_ctrl_vs_modify2": {
            "modify2_per_seed": CTRL_MODIFY2_PER_SEED,
            "this_ctrl_per_seed": ctrl_acc,
            "note": "CTRL reuses the frozen MODIFY2 B0 config/seeds; values should match "
                    "bit-for-bit (B4 adds no RNG and CTRL has no homeostasis, so pairing is exact).",
        },
        "verdict": {
            "metric": "paired MECH-CTRL delta",
            "mean_delta": paired_t["mean_diff"],
            "ci95_t": paired_t["ci95"],
            "ci95_bootstrap": paired_boot["ci95"],
            "excludes_zero": paired_t["excludes_zero"],
            "decision": verdict,
            "flag_first_mechanism_to_help": flagged,
            "statement": f"B4 firing-rate homeostasis (per-unit adaptive threshold) is "
                         f"{verdict.upper()} relative to the capacity-matched control at this "
                         f"compute-limited operating point, with augmentation held constant "
                         f"(paired delta {paired_t['mean_diff']:+.4f}, t-CI {paired_t['ci95']}). "
                         f"Spike-rate MECH {mech_eff_rs['mean_spike_rate']:.3f} vs CTRL "
                         f"{ctrl_eff_rs['mean_spike_rate']:.3f} (efficiency axis).",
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

    print(f"HEADLINE: MECH {mech_head['mean']:.4f} vs CTRL {ctrl_head['mean']:.4f} "
          f"| paired delta {paired_t['mean_diff']:+.4f} t-CI {paired_t['ci95']} "
          f"boot-CI {paired_boot['ci95']} | excludes_0={paired_t['excludes_zero']} -> {verdict.upper()}")
    print(f"regime={best_regime} | capacity_matched={capacity_matched} | aug held constant=True "
          f"| FLAG_helps={flagged}")
    print(f"spike-rate: MECH {mech_eff_rs['mean_spike_rate']:.3f} | CTRL {ctrl_eff_rs['mean_spike_rate']:.3f} "
          f"| SynOps MECH {mech_eff_rs['mean_synops_hidden_per_sample']:.0f} vs CTRL "
          f"{ctrl_eff_rs['mean_synops_hidden_per_sample']:.0f}")
    return out


if __name__ == "__main__":
    main()
