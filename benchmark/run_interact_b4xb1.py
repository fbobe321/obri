"""EXP-SNN-INTERACT (B4xB1): does firing-rate HOMEOSTASIS (B4) RESCUE the deficit that
FIXED probabilistic synaptic release (B1) adds? A capacity-matched, paired-seed 2x2 FACTORIAL.

MOTIVATION (from the fleet dashboard, B1-B4 as implementation-specific evidence):
  - B1 (probabilistic release, FIXED presyn Bernoulli gate)  HURT  -0.031 alone.
  - B2 (short-term plasticity, FIXED presyn filter)          HURT  -0.089 alone  (the B4xB2 test).
  - B4 (firing-rate homeostasis, ADAPTIVE regulatory)        +0.0705 alone (the one engineering win).
The B4xB2 experiment found B4 PARTIALLY rescues B2 via a genuine SUPER-ADDITIVE interaction.
This experiment REOPENS B1 as an UNRESOLVED mechanism family and asks the analogous question:
does adaptive firing-rate homeostasis (B4) also RESCUE B1's standalone deficit? B1 acts at the
SAME RECURRENT PRESYN seam as B2 (mechanism_rec), but by a DIFFERENT physical mechanism -- an
i.i.d. Bernoulli(Pr) multiplicative gate (stochastic dropout of recurrent spikes) rather than a
deterministic resource-depletion filter. B1 is a WEAKER perturbation (-0.031 vs B2 -0.089) and
is STOCHASTIC during training (a regularizer), so whether homeostasis rescues a stochastic gate
the way it rescues a deterministic one is a genuinely open, distinct question.

This is ONE informative INTERACTION experiment, NOT a brute-force sweep: a 2x2 factorial
(CTRL, B1-alone, B4-alone, B4+B1) with per-mechanism regime selection on the speaker-disjoint
VAL only, TEST touched once per arm/seed.

DESIGN (everything identical between arms except the two mechanism seams; both seams add ZERO
trainable params -> all four arms are CAPACITY-MATCHED by construction):
  Arm CTRL  (B0)      : recurrent SNN, no release gate, no homeostasis (IdentityMechanism rec).
  Arm B1    (B1 ON)   : + ProbabilisticRelease at the RECURRENT presyn seam (FIXED Pr).
  Arm B4    (B4 ON)   : + Homeostasis at the POSTsynaptic threshold seam (FIXED (r*,beta,tau)).
  Arm B4B1  (BOTH)    : + release gate at the recurrent seam AND homeostasis at the threshold seam.
These are INDEPENDENT seams in the model forward pass (pre_rec = mechanism_rec.apply(spk) for
B1; th = homeostasis.threshold(base) + homeostasis.update(spk) for B4) -> they compose cleanly
and the combined arm is exactly "both seams on", nothing else changed.

SELECTION (VALID-only, TEST never used): the B1 release probability Pr and the B4 homeostasis
regime are EACH selected on the SPEAKER-DISJOINT val ALONE (argmax disjoint-val accuracy),
matching how B1 (Pr sweep) and B4 (regime sweep) were each selected in their standalone
experiments. The combined arm reuses those two frozen hyperparameters -> a clean 2x2 factorial
with regimes held FIXED across arms. This is a CONSERVATIVE rescue test: B4 is NOT re-tuned in
the presence of B1; if "homeostasis as-is" already rescues, that is a strong result; if not, a
co-tuned B4 might still help (flagged as future work, NOT run here to avoid a sweep / TEST leak).

PROTOCOL (non-negotiable): Pr / regime selected on the speaker-disjoint val ONLY; frozen; refit
on ALL train for a fixed epoch budget; TEST once per arm/seed; >=8 PAIRED seeds. Seed k -> identical
model init, data order and augmentation across ALL FOUR arms; only the mechanism seams differ ->
paired per-seed differences. Light augmentation held CONSTANT (ON) in all arms (the confound
control, as in B1-B4) -> every effect is MARGINAL over an already-augmented baseline.

B1 DETERMINISM / PAIRING NUANCE (differs from B4xB2, where both mechanisms were RNG-free): B1's
Bernoulli release gate uses a PRIVATE CPU torch.Generator (seeded per forward from (seed, call
index)), so it does NOT perturb the GLOBAL torch RNG that drives model init / data order /
augmentation. Therefore the CTRL and B4 arms (IdentityMechanism rec, no release RNG) stay
bit-for-bit paired with the init/data/aug of the B1 and B4B1 arms, and the B1 and B4B1 arms share
the SAME release stream (same seed, same call pattern). The ONLY per-arm difference is the
intended seam. Training is STOCHASTIC (Bernoulli) for B1/B4B1; at TEST the HEADLINE convention is
the deterministic EXPECTED release (scale presyn by Pr, dropout-style), so each arm/seed yields ONE
deterministic headline TEST number. A secondary STOCHASTIC-eval number is also reported for the
B1-containing arms (honesty), but the paired contrasts use the EXPECTED-eval headline throughout.

ANALYSIS (all PAIRED per seed, t + bootstrap CIs):
  marginal_B1   = B1   - CTRL         (expect < 0, reproduce the standalone deficit same-device)
  marginal_B4   = B4   - CTRL         (expect > 0, reproduce the standalone win same-device)
  combined      = B4B1 - CTRL         (is the pair net better/worse than control?)
  RESCUE        = B4B1 - B1           (does ADDING homeostasis to B1 recover accuracy? >0 = rescue)
  INTERACTION   = (B4B1 - B1) - (B4 - CTRL)  = B4B1 - B1 - B4 + CTRL
                  (non-additivity: >0 & CI excl 0 => SUPER-ADDITIVE, B4 helps MORE when B1 is
                   present than it does alone = a genuine rescue beyond B4's own benefit; ~0 =>
                   effects are additive, homeostasis just adds its usual benefit on top of B1's
                   deficit; <0 => sub-additive / interference).
  full_rescue?  : B4B1 - CTRL CI includes 0 or > 0 (combined not worse than the clean baseline).
EFFICIENCY (both B1 and B4 change firing): spike-rate / SynOps per arm; does B4 pull the firing
rate back toward r* in the PRESENCE of B1? Reported separately from accuracy (fidelity/eff split).

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. Pr and
(r*,beta,tau) are FIXED engineering hyperparameters, not measured biological values. GPU results
are NOT bit-identical to CPU (FP nondeterminism across devices) -> all four arms run SAME-device
and only same-device paired differences are interpreted. B1-B4 are implementation-specific
evidence, NOT universal verdicts.

Usage:
  python -m benchmark.run_interact_b4xb1 --seeds 0 1 2 3 4 5 6 7 --device cuda --threads 2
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
from .mechanisms import (ProbabilisticRelease, IdentityMechanism, Homeostasis,
                         HOMEO_REGIMES)
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_interact_b4xb1.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_interact_b4xb1")   # gitignored (.research_data); UNIQUE

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val). Build on it UNCHANGED.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
# CPU reference (MODIFY2 B0) for CONTEXT only; GPU is NOT bit-identical so do NOT assert.
CTRL_MODIFY2_PER_SEED_CPU = [0.5283, 0.5711, 0.6104, 0.5539, 0.5300]

B1_DEFAULT_PRS = [0.5, 0.7, 0.9]                                     # as in run_mechanism (B1)
B4_DEFAULT_REGIMES = ["near_weak", "near_mod", "low_weak", "low_mod"]  # as in run_mechanism_b4

ARMS = ["CTRL", "B1", "B4", "B4B1"]


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in ALL arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _mk_b1(pr, seed):
    """B1 probabilistic release at the RECURRENT presyn seam. Fresh per call (seeded gate)."""
    return ProbabilisticRelease(pr=pr, seed=seed, enabled=True)


def _mk_b4(regime):
    return Homeostasis(enabled=True, **HOMEO_REGIMES[regime])


def _arm_seams(arm, pr, r_b4, seed):
    """(mechanism_rec, homeostasis) for an arm. Fresh instances each call. B1 gate seeded by the
    ARM seed (paired: B1 and B4B1 share the release stream; CTRL/B4 have no release RNG)."""
    if arm == "CTRL":
        return IdentityMechanism(), None
    if arm == "B1":
        return _mk_b1(pr, seed), None
    if arm == "B4":
        return IdentityMechanism(), _mk_b4(r_b4)
    if arm == "B4B1":
        return _mk_b1(pr, seed), _mk_b4(r_b4)
    raise ValueError(arm)


def _set_eval_stochastic(model, flag):
    """Toggle stochastic-vs-expected eval on any ProbabilisticRelease seam of `model`."""
    for m in (getattr(model, "mechanism", None), getattr(model, "mechanism_rec", None)):
        if isinstance(m, ProbabilisticRelease):
            m.eval_stochastic = bool(flag)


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


def select_regimes(Xtr_red, ytr_red, Xval, yval, *, b1_prs, b4_regimes, binarize,
                   surr_scale, epochs, patience, batch, lr, max_minutes, threads,
                   n_hidden, device, log):
    """VAL-ONLY selection: sweep B1 release probabilities ALONE and B4 regimes ALONE on the
    speaker-disjoint val; pick each by argmax val accuracy. Val acc uses model.eval() ->
    B1 EXPECTED release (matching how B1's Pr was selected standalone). Also run CTRL once
    (seed 0) as a val reference. Takes NO test data."""
    b1_sweep = []
    for pr in b1_prs:
        r = _sweep_one(Xtr_red, ytr_red, Xval, yval, mechanism_rec=_mk_b1(pr, seed=0),
                       homeostasis=None, tag=f"sel_b1_pr{pr}", binarize=binarize,
                       surr_scale=surr_scale, epochs=epochs, patience=patience, batch=batch, lr=lr,
                       max_minutes=max_minutes, threads=threads, n_hidden=n_hidden, device=device,
                       log=log)
        b1_sweep.append({"mech": "B1", "pr": pr, "val_acc": r["best_val_acc"],
                         "best_epoch": r["best_epoch"], "epochs_run": r["epochs_run"],
                         "stopped_reason": r["stopped_reason"], "train_minutes": r["train_minutes"]})
        log(f"[sel-B1] Pr={pr} -> VAL {r['best_val_acc']:.4f} "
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

    # selection: argmax disjoint-val accuracy (B1 tie-break higher Pr = milder perturbation).
    b1_pr = max(b1_sweep, key=lambda c: (c["val_acc"], c["pr"]))["pr"]
    r_b4 = max(b4_sweep, key=lambda c: (c["val_acc"], c["regime"]))["regime"]
    return b1_pr, r_b4, b1_sweep, b4_sweep, ctrl_ref


def refit_arm(arm, b1_pr, r_b4, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
              frozen_epochs, batch, lr, max_minutes, threads, n_hidden, device, log):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) per seed, then
    TEST once each. Headline TEST = EXPECTED release (deterministic); for B1-containing arms also
    a STOCHASTIC-eval secondary. Paired across arms by seed."""
    aug = _aug_cfg(binarize)
    has_b1 = arm in ("B1", "B4B1")
    runs, per_seed, scal = [], [], []
    for seed in seeds:
        mech_rec, homeo = _arm_seams(arm, b1_pr, r_b4, seed)
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale, ckpt_tag=f"frozen_{arm}_s{seed}",
                      mechanism_rec=mech_rec, homeostasis=homeo, log=log, device=device)
        model = r.pop("_model")
        _set_eval_stochastic(model, False)                       # HEADLINE: expected release
        acc, rate = evaluate(model, Xte, yte, batch=batch, device=device)
        r["test_acc"] = acc
        r["test_spike_rate"] = rate
        if has_b1:                                               # secondary stochastic-eval
            _set_eval_stochastic(model, True)
            acc_s, rate_s = evaluate(model, Xte, yte, batch=batch, device=device)
            _set_eval_stochastic(model, False)
            r["test_acc_stochastic_eval"] = acc_s
            r["test_spike_rate_stochastic_eval"] = rate_s
        r["arm"] = arm
        r["b1_pr"] = b1_pr if has_b1 else None
        r["b4_regime"] = r_b4 if arm in ("B4", "B4B1") else None
        r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
        r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                     T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr_full))
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ([] if arm == "CTRL" else
                 ["B1_probabilistic_release"] if arm == "B1" else
                 ["B4_homeostasis"] if arm == "B4" else
                 ["B1_probabilistic_release", "B4_homeostasis"])
        scal.append(SCALING.scaling_record(r, dataset="SHD", mechanisms=mechs,
                                           n_in=D.N_INPUT_CHANNELS, n_out=20))
        extra = (f" | stoch {r['test_acc_stochastic_eval']:.4f}" if has_b1 else "")
        log(f"[frozen-{arm}] seed{seed}: TEST(expected) {r['test_acc']:.4f}{extra} "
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
    ap.add_argument("--b1_prs", type=float, nargs="+", default=B1_DEFAULT_PRS)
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
    b1_pr, r_b4, b1_sweep, b4_sweep, ctrl_ref = select_regimes(
        Xtr_red, ytr_red, Xval, yval, b1_prs=args.b1_prs, b4_regimes=args.b4_regimes,
        binarize=binarize, surr_scale=surr_scale, epochs=args.sweep_epochs,
        patience=args.sweep_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.sweep_max_minutes, threads=args.threads, n_hidden=n_hidden,
        device=args.device, log=print)
    print(f"[FROZEN regimes] B1 Pr={b1_pr} | B4={r_b4} {HOMEO_REGIMES[r_b4]}")

    # ---- FROZEN: refit on ALL train, TEST once/seed, 4 arms x >=8 PAIRED seeds ---------
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only
    arm_runs, arm_acc, arm_scal = {}, {}, {}
    for arm in ARMS:
        runs, acc, scal = refit_arm(arm, b1_pr, r_b4, args.seeds, Xtr_full=Xtr_full,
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
    ctrl, b1, b4, b4b1 = arm_acc["CTRL"], arm_acc["B1"], arm_acc["B4"], arm_acc["B4B1"]
    heads = {a: across_seed_ci(arm_acc[a]) for a in ARMS}

    marginal_b1 = paired_diff_ci(b1, ctrl, method="t")
    marginal_b1_boot = paired_diff_ci(b1, ctrl, method="bootstrap")
    marginal_b4 = paired_diff_ci(b4, ctrl, method="t")
    marginal_b4_boot = paired_diff_ci(b4, ctrl, method="bootstrap")
    combined = paired_diff_ci(b4b1, ctrl, method="t")
    combined_boot = paired_diff_ci(b4b1, ctrl, method="bootstrap")
    rescue = paired_diff_ci(b4b1, b1, method="t")             # B4B1 - B1: does B4 recover B1?
    rescue_boot = paired_diff_ci(b4b1, b1, method="bootstrap")

    # interaction term: (B4B1 - B1) - (B4 - CTRL) = B4B1 - B1 - B4 + CTRL, paired per seed.
    inter = [b4b1[i] - b1[i] - b4[i] + ctrl[i] for i in range(len(ctrl))]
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
        headline_verdict = ("B4 homeostasis RESCUES B1's deficit (super-additive; combined "
                            "recovers to >=CTRL)")
    elif rescue_present and super_additive:
        headline_verdict = ("B4 homeostasis PARTIALLY rescues B1 (super-additive interaction; "
                            "combined still below CTRL)")
    elif rescue_present and not interaction_present:
        headline_verdict = ("B4 improves the B1 arm but ADDITIVELY (no interaction): homeostasis "
                            "adds its usual benefit on top of B1's deficit, not a special rescue")
    elif super_additive:
        headline_verdict = "Positive B4xB1 interaction (super-additive) but rescue CI not clean"
    elif interaction_present and interaction_t["mean_diff"] < 0:
        headline_verdict = "SUB-additive: B4 and B1 INTERFERE (homeostasis helps less with B1 present)"
    else:
        headline_verdict = "No detectable B4xB1 interaction (effects additive / underpowered)"

    out = {
        "experiment": "EXP-SNN-INTERACT (B4xB1: does firing-rate homeostasis rescue the "
                      "deficit fixed probabilistic release adds? capacity-matched paired 2x2)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism-INTERACTION effect at a compute-limited "
                 "operating point (absolute SHD acc capped ~0.58 class on this hardware). B1-B4 "
                 "kept as implementation-specific evidence, not universal verdicts.",
        "pairing_choice_justification":
            "B4xB1 REOPENS B1 (probabilistic synaptic release) as an unresolved family and tests "
            "whether adaptive homeostasis (B4) rescues B1's standalone deficit (-0.031), analogous "
            "to the B4xB2 super-additive partial rescue. B1 acts at the SAME recurrent presyn seam "
            "as B2 (mechanism_rec) but by a STOCHASTIC Bernoulli(Pr) gate (a dropout-style "
            "regularizer during training), a weaker and physically distinct perturbation vs B2's "
            "deterministic resource depletion -> a genuinely open, separate rescue question.",
        "methodology": {
            "design": "2x2 factorial, 4 arms (CTRL, B1, B4, B4B1) identical except two INDEPENDENT "
                      "model seams: B1 = ProbabilisticRelease (Bernoulli(Pr)) at the recurrent "
                      "presyn seam (mechanism_rec); B4 = Homeostasis per-unit adaptive threshold at "
                      "the postsynaptic seam. Both seams add ZERO trainable params -> all arms "
                      "capacity-matched by construction. Combined arm = both seams on, nothing "
                      "else changed.",
            "selection": "B1 release prob Pr and B4 homeostasis regime EACH selected on the "
                         "speaker-disjoint VAL alone (argmax val acc; B1 val acc via expected "
                         "release / model.eval()); combined arm reuses both frozen hyperparameters "
                         "(clean factorial, regimes fixed across arms). CONSERVATIVE rescue test: "
                         "B4 NOT re-tuned with B1 present. TEST never used for selection.",
            "confound_control": "light augmentation held CONSTANT (ON) in ALL arms -> every effect "
                                "is marginal over an already-augmented baseline (and B1 stochastic "
                                "release is itself a regularizer -> this isolates its marginal "
                                "effect beyond augmentation).",
            "pairing": "seed k -> identical init, data order, augmentation across ALL FOUR arms; "
                       "only the seams differ -> paired per-seed differences; interaction term "
                       "cancels per-seed init/data variance.",
            "determinism": "B1's Bernoulli gate uses a PRIVATE CPU generator (seeded per forward "
                           "from (seed, call index)) -> it does NOT perturb the global RNG driving "
                           "init/data/aug, so CTRL/B4 stay paired-exact with B1/B4B1 and B1/B4B1 "
                           "share one release stream. Training stochastic for B1/B4B1; TEST "
                           "headline = deterministic EXPECTED release (one number/arm/seed); "
                           "stochastic-eval reported secondary for B1-containing arms.",
            "device_note": "GPU not bit-identical to CPU; all arms same-device; only same-device "
                           "paired differences interpreted. CPU MODIFY2 B0 listed for context only.",
            "frozen_eval": "selected regimes refit on ALL train for a fixed epoch budget (no val "
                           "monitor), TEST once per arm/seed; >=8 paired seeds.",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "homeo_regimes_defined": HOMEO_REGIMES,
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "regime_selection_on_sd_val": {
            "b1_prs_swept": args.b1_prs, "b4_regimes_swept": args.b4_regimes,
            "selected_b1_pr": b1_pr,
            "selected_b4_regime": r_b4, "selected_b4_params": HOMEO_REGIMES[r_b4],
            "b1_sweep": b1_sweep, "b4_sweep": b4_sweep, "ctrl_val_ref": ctrl_ref,
        },
        "capacity_matched": bool(capacity_matched),
        "trainable_params_per_arm": nps,
        "arm_frozen_runs": arm_runs,
        "headline_accuracy_per_arm": heads,
        "paired_contrasts": {
            "marginal_B1_minus_CTRL": {"t": marginal_b1, "bootstrap": marginal_b1_boot},
            "marginal_B4_minus_CTRL": {"t": marginal_b4, "bootstrap": marginal_b4_boot},
            "combined_B4B1_minus_CTRL": {"t": combined, "bootstrap": combined_boot},
            "RESCUE_B4B1_minus_B1": {"t": rescue, "bootstrap": rescue_boot},
            "INTERACTION_B4B1_minus_B1_minus_B4_plus_CTRL": {
                "definition": "(B4B1 - B1) - (B4 - CTRL); >0 & CI excl 0 => super-additive rescue; "
                              "~0 => additive; <0 => interference.",
                "per_seed": [float(x) for x in inter],
                "t": interaction_t, "bootstrap": interaction_boot},
        },
        "efficiency_spike_rate_synops_per_arm": {
            **eff,
            "note": "SynOps = spike_rate * n_hidden^2 * T (recurrent layer, per sample). Both B1 "
                    "(Bernoulli gating of recurrent drive) and B4 (threshold homeostasis toward "
                    "r*) change firing. Read accuracy deltas against these efficiency deltas; check "
                    "whether B4 pulls the B4B1 firing rate back toward r* vs the B1 arm.",
            "delta_rate_B4B1_minus_B1": eff["B4B1"]["mean_spike_rate"] - eff["B1"]["mean_spike_rate"],
            "delta_rate_B1_minus_CTRL": eff["B1"]["mean_spike_rate"] - eff["CTRL"]["mean_spike_rate"],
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
            "marginal_B1_delta": marginal_b1["mean_diff"], "marginal_B1_ci95": marginal_b1["ci95"],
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
    print(f"  CTRL {heads['CTRL']['mean']:.4f} | B1 {heads['B1']['mean']:.4f} | "
          f"B4 {heads['B4']['mean']:.4f} | B4B1 {heads['B4B1']['mean']:.4f}")
    print(f"  marginal B1 {marginal_b1['mean_diff']:+.4f} CI {marginal_b1['ci95']} | "
          f"marginal B4 {marginal_b4['mean_diff']:+.4f} CI {marginal_b4['ci95']}")
    print(f"  RESCUE (B4B1-B1) {rescue['mean_diff']:+.4f} CI {rescue['ci95']} excl0={rescue['excludes_zero']}")
    print(f"  INTERACTION {interaction_t['mean_diff']:+.4f} t-CI {interaction_t['ci95']} "
          f"boot-CI {interaction_boot['ci95']} present={interaction_present}")
    print(f"  combined (B4B1-CTRL) {combined['mean_diff']:+.4f} CI {combined['ci95']}")
    print(f"  capacity_matched={capacity_matched} -> VERDICT: {headline_verdict}")
    return out


if __name__ == "__main__":
    main()
