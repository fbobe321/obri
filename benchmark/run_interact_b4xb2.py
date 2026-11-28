"""EXP-SNN-INTERACT (B4xB2): does firing-rate HOMEOSTASIS (B4) RESCUE the instability that
FIXED short-term plasticity (B2) adds? A capacity-matched, paired-seed 2x2 FACTORIAL.

MOTIVATION (from the fleet dashboard, B1-B4 as implementation-specific evidence):
  - B1 (probabilistic release, FIXED presyn filter)      HURT  -0.031 alone.
  - B2 (short-term plasticity, FIXED presyn filter)       HURT  -0.089 alone  <- biggest deficit.
  - B4 (firing-rate homeostasis, ADAPTIVE regulatory)     +0.0705 alone (the one engineering win).
The single highest-value OPEN interaction question: can the adaptive regulatory mechanism (B4)
RECOVER the accuracy a fixed mechanism destroys? We pick B4xB2 (NOT B4xB1) because B2 has the
LARGEST standalone deficit (most room to rescue) and because B2 acts at the RECURRENT PRESYN seam
-- it perturbs recurrent transmission (the TM u*x gate scales recurrent drive), the exact firing
dynamics B4's per-unit threshold homeostasis regulates toward a target rate r*. If homeostasis
rescues ANY fixed mechanism, B2 is the cleanest and most informative test. Deterministic (no RNG)
-> bit-for-bit paired arms.

This is ONE informative INTERACTION experiment, NOT a brute-force sweep: a 2x2 factorial
(CTRL, B2-alone, B4-alone, B4+B2) with per-mechanism regime selection on the speaker-disjoint
VAL only, TEST touched once per arm/seed.

DESIGN (everything identical between arms except the two mechanism seams; both seams add ZERO
trainable params -> all four arms are CAPACITY-MATCHED by construction):
  Arm CTRL  (B0)      : recurrent SNN, no STP, no homeostasis (IdentityMechanism on both seams).
  Arm B2    (B2 ON)   : + ShortTermPlasticity at the RECURRENT presyn seam (FIXED TM regime).
  Arm B4    (B4 ON)   : + Homeostasis at the POSTsynaptic threshold seam (FIXED (r*,beta,tau)).
  Arm B4B2  (BOTH)    : + STP at the recurrent seam AND homeostasis at the threshold seam.
These are INDEPENDENT seams in the model forward pass (pre_rec = mechanism_rec.apply(spk) for
B2; th = homeostasis.threshold(base) + homeostasis.update(spk) for B4) -> they compose cleanly
and the combined arm is exactly "both seams on", nothing else changed.

SELECTION (VALID-only, TEST never used): the B2 TM regime and the B4 homeostasis regime are EACH
selected on the SPEAKER-DISJOINT val ALONE (argmax disjoint-val accuracy), matching how B2 and B4
were each selected in their standalone experiments. The combined arm reuses those two frozen
regimes -> a clean 2x2 factorial with regimes held FIXED across arms. This is a CONSERVATIVE
rescue test: B4 is NOT re-tuned in the presence of B2; if "homeostasis as-is" already rescues,
that is a strong result; if not, a co-tuned B4 might still help (flagged as future work, NOT run
here to avoid a sweep / TEST leakage).

PROTOCOL (non-negotiable): regimes selected on the speaker-disjoint val ONLY; frozen; refit on
ALL train for a fixed epoch budget; TEST once per arm/seed; >=8 PAIRED seeds. Seed k -> identical
model init, data order and augmentation across ALL FOUR arms; only the mechanism seams differ ->
paired per-seed differences. Light augmentation held CONSTANT (ON) in all arms (the confound
control, as in B1-B4) -> every effect is MARGINAL over an already-augmented baseline.

ANALYSIS (all PAIRED per seed, t + bootstrap CIs):
  marginal_B2   = B2   - CTRL         (expect < 0, reproduce the standalone deficit same-device)
  marginal_B4   = B4   - CTRL         (expect > 0, reproduce the standalone win same-device)
  combined      = B4B2 - CTRL         (is the pair net better/worse than control?)
  RESCUE        = B4B2 - B2           (does ADDING homeostasis to B2 recover accuracy? >0 = rescue)
  INTERACTION   = (B4B2 - B2) - (B4 - CTRL)  = B4B2 - B2 - B4 + CTRL
                  (non-additivity: >0 & CI excl 0 => SUPER-ADDITIVE, B4 helps MORE when B2 is
                   present than it does alone = a genuine rescue beyond B4's own benefit; ~0 =>
                   effects are additive, homeostasis just adds its usual benefit on top of B2's
                   deficit; <0 => sub-additive / interference).
  full_rescue?  : B4B2 - CTRL CI includes 0 or > 0 (combined not worse than the clean baseline).
EFFICIENCY (both B2 and B4 change firing): spike-rate / SynOps per arm; does B4 pull the firing
rate back toward r* in the PRESENCE of B2? Reported separately from accuracy (fidelity/CL/eff split).

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. (U,tau_rec,tau_fac)
and (r*,beta,tau) are FIXED engineering regimes, not measured biological values. GPU results are
NOT bit-identical to CPU (FP nondeterminism across devices) -> all four arms run SAME-device and
only same-device paired differences are interpreted.

Usage:
  python -m benchmark.run_interact_b4xb2 --seeds 0 1 2 3 4 5 6 7 --device cuda --threads 2
"""
import os
import json
import time
import argparse

from . import shd_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import (wilson_ci, across_seed_ci, paired_diff_ci, synops,
                      hardware_accounting_spec)
from .mechanisms import (ShortTermPlasticity, IdentityMechanism, Homeostasis,
                         STP_REGIMES, HOMEO_REGIMES)
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_interact_b4xb2.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_interact_b4xb2")   # gitignored (.research_data)

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val). Build on it UNCHANGED.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
# CPU reference (MODIFY2 B0) for CONTEXT only; GPU is NOT bit-identical so do NOT assert.
CTRL_MODIFY2_PER_SEED_CPU = [0.5283, 0.5711, 0.6104, 0.5539, 0.5300]

B2_DEFAULT_REGIMES = ["depressing_fast", "facilitating", "mixed"]   # as in run_mechanism_b2
B4_DEFAULT_REGIMES = ["near_weak", "near_mod", "low_weak", "low_mod"]  # as in run_mechanism_b4
STP_DT = 1e-2   # SNN step (10 ms); must match snn_model dt so TM taus are in real seconds.

ARMS = ["CTRL", "B2", "B4", "B4B2"]


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in ALL arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _mk_b2(regime):
    return ShortTermPlasticity(dt=STP_DT, enabled=True, **STP_REGIMES[regime])


def _mk_b4(regime):
    return Homeostasis(enabled=True, **HOMEO_REGIMES[regime])


def _arm_seams(arm, r_b2, r_b4):
    """(mechanism_rec, homeostasis) for an arm. Fresh instances each call."""
    if arm == "CTRL":
        return IdentityMechanism(), None
    if arm == "B2":
        return _mk_b2(r_b2), None
    if arm == "B4":
        return IdentityMechanism(), _mk_b4(r_b4)
    if arm == "B4B2":
        return _mk_b2(r_b2), _mk_b4(r_b4)
    raise ValueError(arm)


def _sweep_one(Xtr_red, ytr_red, Xval, yval, *, mechanism_rec, homeostasis, tag,
               binarize, surr_scale, epochs, patience, batch, lr, max_minutes, threads,
               n_hidden, device, log):
    aug = _aug_cfg(binarize)
    r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                  seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                  max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                  augment=aug, surr_scale=surr_scale, ckpt_tag=tag,
                  mechanism_rec=mechanism_rec, homeostasis=homeostasis, log=log, device=device)
    r.pop("_model", None)
    return r


def select_regimes(Xtr_red, ytr_red, Xval, yval, *, b2_regimes, b4_regimes, binarize,
                   surr_scale, epochs, patience, batch, lr, max_minutes, threads,
                   n_hidden, device, log):
    """VAL-ONLY selection: sweep B2 regimes ALONE and B4 regimes ALONE on the speaker-disjoint
    val; pick each by argmax val accuracy. Also run CTRL once (seed 0) as a val reference.
    Takes NO test data."""
    b2_sweep = []
    for reg in b2_regimes:
        r = _sweep_one(Xtr_red, ytr_red, Xval, yval, mechanism_rec=_mk_b2(reg), homeostasis=None,
                       tag=f"sel_b2_{reg}", binarize=binarize, surr_scale=surr_scale, epochs=epochs,
                       patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                       threads=threads, n_hidden=n_hidden, device=device, log=log)
        b2_sweep.append({"mech": "B2", "regime": reg, "params": STP_REGIMES[reg],
                         "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                         "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                         "train_minutes": r["train_minutes"]})
        log(f"[sel-B2] {reg} {STP_REGIMES[reg]} -> VAL {r['best_val_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")

    b4_sweep = []
    for reg in b4_regimes:
        r = _sweep_one(Xtr_red, ytr_red, Xval, yval, mechanism_rec=IdentityMechanism(),
                       homeostasis=_mk_b4(reg), tag=f"sel_b4_{reg}", binarize=binarize,
                       surr_scale=surr_scale, epochs=epochs, patience=patience, batch=batch, lr=lr,
                       max_minutes=max_minutes, threads=threads, n_hidden=n_hidden, device=device,
                       log=log)
        b4_sweep.append({"mech": "B4", "regime": reg, "params": HOMEO_REGIMES[reg],
                         "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                         "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                         "train_minutes": r["train_minutes"]})
        log(f"[sel-B4] {reg} {HOMEO_REGIMES[reg]} -> VAL {r['best_val_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")

    # CTRL reference on val (seed 0)
    rc = _sweep_one(Xtr_red, ytr_red, Xval, yval, mechanism_rec=IdentityMechanism(),
                    homeostasis=None, tag="sel_ctrl", binarize=binarize, surr_scale=surr_scale,
                    epochs=epochs, patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                    threads=threads, n_hidden=n_hidden, device=device, log=log)
    ctrl_ref = {"val_acc": rc["best_val_acc"], "best_epoch": rc["best_epoch"],
                "epochs_run": rc["epochs_run"], "stopped_reason": rc["stopped_reason"]}
    log(f"[sel-CTRL] B0 -> VAL {rc['best_val_acc']:.4f} (best_ep {rc['best_epoch']})")

    r_b2 = max(b2_sweep, key=lambda c: (c["val_acc"], c["regime"]))["regime"]
    r_b4 = max(b4_sweep, key=lambda c: (c["val_acc"], c["regime"]))["regime"]
    return r_b2, r_b4, b2_sweep, b4_sweep, ctrl_ref


def refit_arm(arm, r_b2, r_b4, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
              frozen_epochs, batch, lr, max_minutes, threads, n_hidden, device, log):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) per seed, then
    TEST once each. Deterministic arms -> one TEST number per seed; paired across arms by seed."""
    aug = _aug_cfg(binarize)
    runs, per_seed, scal = [], [], []
    for seed in seeds:
        mech_rec, homeo = _arm_seams(arm, r_b2, r_b4)
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale, ckpt_tag=f"frozen_{arm}_s{seed}",
                      mechanism_rec=mech_rec, homeostasis=homeo, log=log, device=device)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch, device=device)   # deterministic TEST
        r["test_acc"] = acc
        r["test_spike_rate"] = rate
        r["arm"] = arm
        r["b2_regime"] = r_b2 if arm in ("B2", "B4B2") else None
        r["b4_regime"] = r_b4 if arm in ("B4", "B4B2") else None
        r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
        r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                     T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr_full))
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ([] if arm == "CTRL" else
                 ["B2_short_term_plasticity"] if arm == "B2" else
                 ["B4_homeostasis"] if arm == "B4" else
                 ["B2_short_term_plasticity", "B4_homeostasis"])
        scal.append(SCALING.scaling_record(r, dataset="SHD", mechanisms=mechs,
                                           n_in=D.N_INPUT_CHANNELS, n_out=20))
        log(f"[frozen-{arm}] seed{seed}: TEST {r['test_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, rate {r['test_spike_rate']:.3f}, "
            f"{r['epochs_run']} ep, {r['stopped_reason']})")
    return runs, per_seed, scal


def _rate_syn(runs):
    rates = [r["test_spike_rate"] for r in runs]
    syn = [r["test_synops_hidden_per_sample"] for r in runs]
    return {"mean_spike_rate": float(sum(rates) / len(rates)),
            "mean_synops_hidden_per_sample": float(sum(syn) / len(syn)),
            "per_seed_spike_rate": [float(x) for x in rates],
            "per_seed_synops": [float(x) for x in syn]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5, 6, 7])
    ap.add_argument("--b2_regimes", type=str, nargs="+", default=B2_DEFAULT_REGIMES,
                    choices=list(STP_REGIMES.keys()))
    ap.add_argument("--b4_regimes", type=str, nargs="+", default=B4_DEFAULT_REGIMES,
                    choices=list(HOMEO_REGIMES.keys()))
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--sweep_epochs", type=int, default=45)
    ap.add_argument("--sweep_patience", type=int, default=8)
    ap.add_argument("--sweep_max_minutes", type=float, default=7.0)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=15.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--device", type=str, default="cpu",
                    help="cpu (bit-identical to committed CPU results) | cuda (GPU). GPU is NOT "
                         "bit-identical to CPU; all four arms run SAME-device and only same-device "
                         "paired differences are interpreted.")
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)
    surr_scale = FROZEN["surr_scale"]
    n_hidden = FROZEN["n_hidden"]

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)
    speakers = D.load_speakers("train")
    assert len(speakers) == len(ytr_full)

    # ---- SPEAKER-DISJOINT split (unseen-speaker proxy; TEST untouched) ---------------
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    Xtr_red, ytr_red = Xtr_full[tr_idx], ytr_full[tr_idx]
    Xval, yval = Xtr_full[val_idx], ytr_full[val_idx]
    assert set(split_info["val_speakers"]).isdisjoint(split_info["train_speakers"])
    print(f"[speaker-disjoint] val speakers {split_info['val_speakers']} "
          f"({len(yval)} trials) | classes both sides: {split_info['all_classes_both_sides']}")

    # ---- REGIME SELECTION on the speaker-disjoint val ONLY ----------------------------
    r_b2, r_b4, b2_sweep, b4_sweep, ctrl_ref = select_regimes(
        Xtr_red, ytr_red, Xval, yval, b2_regimes=args.b2_regimes, b4_regimes=args.b4_regimes,
        binarize=binarize, surr_scale=surr_scale, epochs=args.sweep_epochs,
        patience=args.sweep_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.sweep_max_minutes, threads=args.threads, n_hidden=n_hidden,
        device=args.device, log=print)
    print(f"[FROZEN regimes] B2={r_b2} {STP_REGIMES[r_b2]} | B4={r_b4} {HOMEO_REGIMES[r_b4]}")

    # ---- FROZEN: refit on ALL train, TEST once/seed, 4 arms x >=8 PAIRED seeds ---------
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only
    arm_runs, arm_acc, arm_scal = {}, {}, {}
    for arm in ARMS:
        runs, acc, scal = refit_arm(arm, r_b2, r_b4, args.seeds, Xtr_full=Xtr_full,
                                    ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
                                    surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
                                    batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes,
                                    threads=args.threads, n_hidden=n_hidden, device=args.device,
                                    log=print)
        arm_runs[arm], arm_acc[arm], arm_scal[arm] = runs, acc, scal

    # ---- capacity match (all four arms: zero added trainable params) ------------------
    nps = {a: arm_runs[a][0]["n_params"] for a in ARMS}
    capacity_matched = len(set(nps.values())) == 1

    # ---- PAIRED analysis (all aligned by seed) ---------------------------------------
    ctrl, b2, b4, b4b2 = arm_acc["CTRL"], arm_acc["B2"], arm_acc["B4"], arm_acc["B4B2"]
    heads = {a: across_seed_ci(arm_acc[a]) for a in ARMS}

    marginal_b2 = paired_diff_ci(b2, ctrl, method="t")
    marginal_b2_boot = paired_diff_ci(b2, ctrl, method="bootstrap")
    marginal_b4 = paired_diff_ci(b4, ctrl, method="t")
    marginal_b4_boot = paired_diff_ci(b4, ctrl, method="bootstrap")
    combined = paired_diff_ci(b4b2, ctrl, method="t")
    combined_boot = paired_diff_ci(b4b2, ctrl, method="bootstrap")
    rescue = paired_diff_ci(b4b2, b2, method="t")             # B4B2 - B2: does B4 recover B2?
    rescue_boot = paired_diff_ci(b4b2, b2, method="bootstrap")

    # interaction term: (B4B2 - B2) - (B4 - CTRL) = B4B2 - B2 - B4 + CTRL, paired per seed.
    inter = [b4b2[i] - b2[i] - b4[i] + ctrl[i] for i in range(len(ctrl))]
    zeros = [0.0] * len(inter)
    interaction_t = paired_diff_ci(inter, zeros, method="t")
    interaction_boot = paired_diff_ci(inter, zeros, method="bootstrap")

    # efficiency (fidelity/eff split): spike-rate / SynOps per arm
    eff = {a: _rate_syn(arm_runs[a]) for a in ARMS}

    rescue_present = bool(rescue["excludes_zero"] and rescue["mean_diff"] > 0)
    interaction_present = bool(interaction_t["excludes_zero"])
    super_additive = bool(interaction_t["excludes_zero"] and interaction_t["mean_diff"] > 0)
    # "full rescue" = combined arm not significantly worse than the clean control
    full_rescue = bool((not combined["excludes_zero"]) or combined["mean_diff"] > 0)

    if rescue_present and full_rescue and super_additive:
        headline_verdict = ("B4 homeostasis RESCUES B2's deficit (super-additive; combined "
                            "recovers to >=CTRL)")
    elif rescue_present and super_additive:
        headline_verdict = ("B4 homeostasis PARTIALLY rescues B2 (super-additive interaction; "
                            "combined still below CTRL)")
    elif rescue_present and not interaction_present:
        headline_verdict = ("B4 improves the B2 arm but ADDITIVELY (no interaction): homeostasis "
                            "adds its usual benefit on top of B2's deficit, not a special rescue")
    elif super_additive:
        headline_verdict = "Positive B4xB2 interaction (super-additive) but rescue CI not clean"
    elif interaction_present and interaction_t["mean_diff"] < 0:
        headline_verdict = "SUB-additive: B4 and B2 INTERFERE (homeostasis helps less with B2 present)"
    else:
        headline_verdict = "No detectable B4xB2 interaction (effects additive / underpowered)"

    out = {
        "experiment": "EXP-SNN-INTERACT (B4xB2: does firing-rate homeostasis rescue the "
                      "instability fixed short-term plasticity adds? capacity-matched paired 2x2)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism-INTERACTION effect at a compute-limited "
                 "operating point (absolute SHD acc capped ~0.56 class on this hardware). B1-B4 "
                 "kept as implementation-specific evidence, not universal verdicts.",
        "pairing_choice_justification":
            "B4xB2 chosen over B4xB1: B2 has the LARGEST standalone deficit (-0.089 vs B1 -0.031) "
            "-> most room to test rescue; B2 acts at the RECURRENT presyn seam (TM u*x scales "
            "recurrent drive) -> it perturbs exactly the firing dynamics B4's per-unit threshold "
            "homeostasis regulates toward r*; both deterministic -> bit-for-bit paired arms. The "
            "single most informative rescue pairing.",
        "methodology": {
            "design": "2x2 factorial, 4 arms (CTRL, B2, B4, B4B2) identical except two INDEPENDENT "
                      "model seams: B2 = ShortTermPlasticity at the recurrent presyn seam "
                      "(mechanism_rec); B4 = Homeostasis per-unit adaptive threshold at the "
                      "postsynaptic seam. Both seams add ZERO trainable params -> all arms "
                      "capacity-matched by construction. Combined arm = both seams on, nothing "
                      "else changed.",
            "selection": "B2 TM regime and B4 homeostasis regime EACH selected on the "
                         "speaker-disjoint VAL alone (argmax val acc); combined arm reuses both "
                         "frozen regimes (clean factorial, regimes held fixed across arms). "
                         "CONSERVATIVE rescue test: B4 NOT re-tuned with B2 present. TEST never "
                         "used for selection.",
            "confound_control": "light augmentation held CONSTANT (ON) in ALL arms -> every effect "
                                "is marginal over an already-augmented baseline.",
            "pairing": "seed k -> identical init, data order, augmentation across ALL FOUR arms; "
                       "only the seams differ -> paired per-seed differences; interaction term "
                       "cancels per-seed init/data variance.",
            "determinism": "B2 and B4 are both deterministic (no RNG): train == eval, one TEST "
                           "number per arm/seed; paired seeds bit-for-bit aligned.",
            "device_note": "GPU not bit-identical to CPU; all arms same-device; only same-device "
                           "paired differences interpreted. CPU MODIFY2 B0 listed for context only.",
            "frozen_eval": "selected regimes refit on ALL train for a fixed epoch budget (no val "
                           "monitor), TEST once per arm/seed; >=8 paired seeds.",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "stp_regimes_defined": STP_REGIMES,
        "homeo_regimes_defined": HOMEO_REGIMES,
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "regime_selection_on_sd_val": {
            "b2_regimes_swept": args.b2_regimes, "b4_regimes_swept": args.b4_regimes,
            "selected_b2_regime": r_b2, "selected_b2_params": STP_REGIMES[r_b2],
            "selected_b4_regime": r_b4, "selected_b4_params": HOMEO_REGIMES[r_b4],
            "b2_sweep": b2_sweep, "b4_sweep": b4_sweep, "ctrl_val_ref": ctrl_ref,
        },
        "capacity_matched": bool(capacity_matched),
        "trainable_params_per_arm": nps,
        "arm_frozen_runs": arm_runs,
        "headline_accuracy_per_arm": heads,
        "paired_contrasts": {
            "marginal_B2_minus_CTRL": {"t": marginal_b2, "bootstrap": marginal_b2_boot},
            "marginal_B4_minus_CTRL": {"t": marginal_b4, "bootstrap": marginal_b4_boot},
            "combined_B4B2_minus_CTRL": {"t": combined, "bootstrap": combined_boot},
            "RESCUE_B4B2_minus_B2": {"t": rescue, "bootstrap": rescue_boot},
            "INTERACTION_B4B2_minus_B2_minus_B4_plus_CTRL": {
                "definition": "(B4B2 - B2) - (B4 - CTRL); >0 & CI excl 0 => super-additive rescue; "
                              "~0 => additive; <0 => interference.",
                "per_seed": [float(x) for x in inter],
                "t": interaction_t, "bootstrap": interaction_boot},
        },
        "efficiency_spike_rate_synops_per_arm": {
            **eff,
            "note": "SynOps = spike_rate * n_hidden^2 * T (recurrent layer, per sample). Both B2 "
                    "(presyn gating of recurrent drive) and B4 (threshold homeostasis toward r*) "
                    "change firing. Read accuracy deltas against these efficiency deltas; check "
                    "whether B4 pulls the B4B2 firing rate back toward r* vs the B2 arm.",
            "delta_rate_B4B2_minus_B2": eff["B4B2"]["mean_spike_rate"] - eff["B2"]["mean_spike_rate"],
            "delta_rate_B2_minus_CTRL": eff["B2"]["mean_spike_rate"] - eff["CTRL"]["mean_spike_rate"],
            "selected_r_star": HOMEO_REGIMES[r_b4]["r_star"],
        },
        "cross_check_ctrl_vs_modify2_cpu": {
            "modify2_per_seed_cpu": CTRL_MODIFY2_PER_SEED_CPU,
            "this_ctrl_per_seed": [float(x) for x in ctrl],
            "note": "CPU reference for CONTEXT only; GPU is NOT bit-identical so values will "
                    "differ by FP nondeterminism across devices. NOT asserted.",
        },
        "verdict": {
            "rescue_present": rescue_present,
            "interaction_present": interaction_present,
            "super_additive": super_additive,
            "full_rescue_to_ctrl": full_rescue,
            "capacity_matched": bool(capacity_matched),
            "marginal_B2_delta": marginal_b2["mean_diff"], "marginal_B2_ci95": marginal_b2["ci95"],
            "marginal_B4_delta": marginal_b4["mean_diff"], "marginal_B4_ci95": marginal_b4["ci95"],
            "combined_delta": combined["mean_diff"], "combined_ci95": combined["ci95"],
            "rescue_delta": rescue["mean_diff"], "rescue_ci95": rescue["ci95"],
            "interaction_delta": interaction_t["mean_diff"], "interaction_ci95": interaction_t["ci95"],
            "interaction_ci95_bootstrap": interaction_boot["ci95"],
            "statement": headline_verdict,
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    all_scal = [rec for a in ARMS for rec in arm_scal[a]]
    added = SCALING.append_records(all_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print("HEADLINE (paired, same-device):")
    print(f"  CTRL {heads['CTRL']['mean']:.4f} | B2 {heads['B2']['mean']:.4f} | "
          f"B4 {heads['B4']['mean']:.4f} | B4B2 {heads['B4B2']['mean']:.4f}")
    print(f"  marginal B2 {marginal_b2['mean_diff']:+.4f} CI {marginal_b2['ci95']} | "
          f"marginal B4 {marginal_b4['mean_diff']:+.4f} CI {marginal_b4['ci95']}")
    print(f"  RESCUE (B4B2-B2) {rescue['mean_diff']:+.4f} CI {rescue['ci95']} excl0={rescue['excludes_zero']}")
    print(f"  INTERACTION {interaction_t['mean_diff']:+.4f} t-CI {interaction_t['ci95']} "
          f"boot-CI {interaction_boot['ci95']} present={interaction_present}")
    print(f"  combined (B4B2-CTRL) {combined['mean_diff']:+.4f} CI {combined['ci95']}")
    print(f"  capacity_matched={capacity_matched} -> VERDICT: {headline_verdict}")
    return out


if __name__ == "__main__":
    main()
