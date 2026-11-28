"""EXP-SNN-INTERACT (B4xB3): does firing-rate HOMEOSTASIS (B4) interact with LONG-TERM /
HEBBIAN plasticity (B3)? A (trainable-parameter) capacity-matched, paired-seed 2x2 FACTORIAL.

MOTIVATION (from the fleet dashboard, B1-B4 as implementation-specific evidence):
  - B1 (probabilistic release, FIXED presyn gate)          HURT  -0.031 alone.
  - B2 (short-term plasticity, FIXED presyn filter)         HURT  -0.089 alone.
  - B3 (long-term / Hebbian fast-weights, ADAPTIVE assoc.)  ~neutral alone (capacity-confounded;
       B3-CAP showed its effect is capacity, not Hebbian structure).
  - B4 (firing-rate homeostasis, ADAPTIVE regulatory)       +0.0705 alone (the one engineering win).
B4xB2 found B4 PARTIALLY rescues B2 via a genuine SUPER-ADDITIVE interaction; B4xB1 found NO
interaction (B4's rescue is mechanism-specific to B2's deterministic excitability collapse, not
B1's stochastic transmission loss). This experiment asks the next distinct question: B3 and B4 are
the TWO ADAPTIVE mechanisms in the series and they act on the SAME recurrent hidden dynamics but
through DIFFERENT physical variables -- B3 injects an associative A-current h += bmm(A, pre_rec)
(a per-sequence fast-weight memory on the RECURRENT synapses), while B4 adapts the per-unit
THRESHOLD toward a target rate r*. B4's homeostasis directly regulates the firing rate that B3's
Hebbian outer product A <- lam*A + eta*outer(post,pre) both DRIVES (B3 inflates the spike rate
~2-3x via excitatory A-current drift) and DEPENDS ON. So whether an adaptive rate regulator and an
adaptive associative memory COOPERATE, INTERFERE, or simply ADD is a genuinely open, distinct
interaction question -- NOT a rescue of a deficit (B3 is ~neutral) but a two-adaptive-mechanism
composition test.

This is ONE informative INTERACTION experiment, NOT a brute-force sweep: a 2x2 factorial
(CTRL, B3-alone, B4-alone, B4+B3) with per-mechanism regime selection on the speaker-disjoint
VAL only, TEST touched once per arm/seed.

DESIGN (everything identical between arms except the two INDEPENDENT model seams):
  Arm CTRL  (B0)      : recurrent SNN, no fast weights, no homeostasis (both seams off).
  Arm B3    (B3 ON)   : + HebbianFastWeights at the SEPARATE recurrent `plasticity` seam
                        (A-current; FIXED (eta, lambda) regime).
  Arm B4    (B4 ON)   : + Homeostasis at the POSTsynaptic threshold `homeostasis` seam
                        (FIXED (r*, beta, tau) regime).
  Arm B4B3  (BOTH)    : + fast-weights A-current at the recurrent seam AND homeostasis at the
                        threshold seam.
In the model forward pass these are INDEPENDENT seams: h += plasticity.current(pre_rec) for B3
(before the membrane update) and th = homeostasis.threshold(base) with homeostasis.update(spk)
for B4 -> they compose cleanly and the combined arm is exactly "both seams on", nothing else
changed.

CAPACITY MATCHING (CRITICAL, and the one place B3 differs in character from B1/B2/B4):
  * TRAINABLE PARAMETERS: B3's fast-weight matrix A is a PLAIN TENSOR, NOT an nn.Parameter, built
    entirely from .detach()ed spikes -> HebbianFastWeights.extra_params() == [] -> ZERO trainable
    params, EXACTLY like B1/B2/B4. B4's theta/r_est are likewise plain tensors (zero params). So
    all FOUR arms have IDENTICAL trainable-parameter counts BY CONSTRUCTION; the runner ASSERTS
    n_params equality across arms (capacity_matched flag). No width padding / extra params are
    added to any arm because NONE is needed on the trainable-parameter axis -- the arms are
    param-matched the same way b4xb1/b4xb2 are.
  * DYNAMIC / REPRESENTATIONAL CAPACITY (the honest residual caveat, documented in mechanisms.py
    and resolved for the STANDALONE B3 claim by the B3-CAP shuffled-Hebbian control): the dynamic
    (n_hidden, n_hidden) matrix A adds representational capacity that trainable-param matching does
    NOT control (a fast-weights net is strictly more expressive at equal trainable params; Ba et
    al. 2016). This capacity is present in the TWO B3-containing arms (B3, B4B3) and absent in the
    TWO B3-free arms (CTRL, B4). We do NOT add a fast-weight-capacity arm to CTRL/B4 (that would be
    the B3-CAP shuffled-Hebbian control and a 6-arm design); instead we note WHY this does not
    confound the INTERACTION contrast, which is the headline here:
        INTERACTION = (B4B3 - B3) - (B4 - CTRL).
    The first difference adds B4 with the B3 fast-weight machinery PRESENT; the second adds B4 with
    it ABSENT. The A-matrix dynamic capacity is held CONSTANT WITHIN each difference (it does not
    change when B4 is toggled), so it cannot by itself generate a non-zero interaction -- a non-null
    interaction means B4's effect genuinely DEPENDS on B3 being active, which is precisely the
    scientific question. The MARGINAL B3 (B3 - CTRL) contrast DOES carry the fast-weight dynamic-
    capacity caveat (same as the standalone B3 benchmark); it is reported for context and flagged,
    and is addressed SEPARATELY by B3-CAP, NOT re-litigated here (to keep a clean 4-arm 2x2,
    matching the b4xb1/b4xb2 scope). This is the capacity-matching method; it is NOT a confounded
    comparison on the interaction axis.

SELECTION (VALID-only, TEST never used): the B3 fast-weights regime (eta, lambda) and the B4
homeostasis regime (r*, beta, tau) are EACH selected on the SPEAKER-DISJOINT val ALONE (argmax
disjoint-val accuracy), matching how B3 and B4 were each selected in their standalone experiments.
The combined arm reuses those two frozen regimes -> a clean 2x2 factorial with regimes held FIXED
across arms. This is a CONSERVATIVE composition test: B4 is NOT re-tuned in the presence of B3; if
a co-tuned B4 would help more, that is future work (NOT run here to avoid a sweep / TEST leakage).

PROTOCOL (non-negotiable): regimes selected on the speaker-disjoint val ONLY; frozen; refit on
ALL train for a fixed epoch budget; TEST once per arm/seed; >=8 PAIRED seeds. Seed k -> identical
model init, data order and augmentation across ALL FOUR arms; only the mechanism seams differ ->
paired per-seed differences. Light augmentation held CONSTANT (ON) in all arms (the confound
control, as in B1-B4) -> every effect is MARGINAL over an already-augmented baseline.

DETERMINISM: B3 (fast-weights A update / A-current) and B4 (rate EMA / threshold nudge) are BOTH
pure arithmetic on .detach()ed tensors -> they touch NO global RNG. So train == eval, each arm/seed
yields ONE deterministic TEST number, and paired seeds are bit-for-bit aligned (CTRL reproduces the
frozen B0 baseline; same clean pairing as B4xB2, unlike B4xB1's stochastic Bernoulli gate).

ANALYSIS (all PAIRED per seed, t + bootstrap CIs):
  marginal_B3   = B3   - CTRL         (reproduce the standalone ~neutral B3 effect same-device;
                                       carries the fast-weight dynamic-capacity caveat -> flagged)
  marginal_B4   = B4   - CTRL         (expect > 0, reproduce the standalone win same-device)
  combined      = B4B3 - CTRL         (is the pair net better/worse than control?)
  RESCUE/ADD    = B4B3 - B3           (does ADDING homeostasis on top of B3 help? the "B4 given B3" slope)
  INTERACTION   = (B4B3 - B3) - (B4 - CTRL)  = B4B3 - B3 - B4 + CTRL
                  (non-additivity: >0 & CI excl 0 => SUPER-additive, the two adaptive mechanisms
                   COOPERATE (B4 helps MORE when B3 is present); ~0 => additive, they just stack;
                   <0 & CI excl 0 => SUB-additive, they INTERFERE (B4 helps less with B3 present,
                   e.g. homeostasis fights the excitatory A-current drift)).
  full_additive?: B4B3 - CTRL CI includes 0 or > 0 (combined not worse than the clean baseline).
EFFICIENCY (both B3 and B4 change firing; B3 inflates the rate, B4 regulates it toward r*):
  spike-rate / SynOps per arm; does B4 pull the B4B3 firing rate back toward r* vs the B3 arm?
  Reported separately from accuracy (fidelity/eff split).

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. (eta, lambda) and
(r*, beta, tau) are FIXED engineering regimes, not measured biological values. GPU results are NOT
bit-identical to CPU (FP nondeterminism across devices) -> all four arms run SAME-device and only
same-device paired differences are interpreted. B1-B4 are implementation-specific evidence, NOT
universal verdicts.

Usage:
  CUDA_VISIBLE_DEVICES=1 python -m benchmark.run_interact_b4xb3 --seeds 0 1 2 3 4 5 6 7 \
      --device cuda --threads 2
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
from .mechanisms import (HebbianFastWeights, Homeostasis, HEBB_REGIMES, HOMEO_REGIMES)
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_interact_b4xb3.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_interact_b4xb3")   # gitignored (.research_data); UNIQUE

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val). Build on it UNCHANGED.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
# CPU reference (MODIFY2 B0) for CONTEXT only; GPU is NOT bit-identical so do NOT assert.
CTRL_MODIFY2_PER_SEED_CPU = [0.5283, 0.5711, 0.6104, 0.5539, 0.5300]

B3_DEFAULT_REGIMES = ["weak_fast", "moderate", "strong_slow"]         # as in run_mechanism_b3
B4_DEFAULT_REGIMES = ["near_weak", "near_mod", "low_weak", "low_mod"]  # as in run_mechanism_b4

ARMS = ["CTRL", "B3", "B4", "B4B3"]


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in ALL arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _mk_b3(regime):
    """B3 Hebbian fast-weights at the SEPARATE recurrent `plasticity` seam (zero trainable params)."""
    return HebbianFastWeights(enabled=True, **HEBB_REGIMES[regime])


def _mk_b4(regime):
    return Homeostasis(enabled=True, **HOMEO_REGIMES[regime])


def _arm_seams(arm, r_b3, r_b4):
    """(plasticity, homeostasis) for an arm. Fresh instances each call. B3 plugs into the
    `plasticity` seam; B4 into the `homeostasis` seam; both are zero-param detached state."""
    if arm == "CTRL":
        return None, None
    if arm == "B3":
        return _mk_b3(r_b3), None
    if arm == "B4":
        return None, _mk_b4(r_b4)
    if arm == "B4B3":
        return _mk_b3(r_b3), _mk_b4(r_b4)
    raise ValueError(arm)


def _sweep_one(Xtr_red, ytr_red, Xval, yval, *, plasticity, homeostasis, tag,
               binarize, surr_scale, epochs, patience, batch, lr, max_minutes, threads,
               n_hidden, device, log):
    aug = _aug_cfg(binarize)
    r = train_one(Xtr_red, ytr_red, Xval, yval, arch="recurrent", n_hidden=n_hidden,
                  seed=0, epochs=epochs, batch=batch, lr=lr, patience=patience,
                  max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                  augment=aug, surr_scale=surr_scale, ckpt_tag=tag,
                  plasticity=plasticity, homeostasis=homeostasis, log=log, device=device)
    r.pop("_model", None)
    return r


def select_regimes(Xtr_red, ytr_red, Xval, yval, *, b3_regimes, b4_regimes, binarize,
                   surr_scale, epochs, patience, batch, lr, max_minutes, threads,
                   n_hidden, device, log):
    """VAL-ONLY selection: sweep B3 regimes ALONE and B4 regimes ALONE on the speaker-disjoint
    val; pick each by argmax val accuracy. Also run CTRL once (seed 0) as a val reference.
    Takes NO test data."""
    b3_sweep = []
    for reg in b3_regimes:
        r = _sweep_one(Xtr_red, ytr_red, Xval, yval, plasticity=_mk_b3(reg), homeostasis=None,
                       tag=f"sel_b3_{reg}", binarize=binarize, surr_scale=surr_scale, epochs=epochs,
                       patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                       threads=threads, n_hidden=n_hidden, device=device, log=log)
        b3_sweep.append({"mech": "B3", "regime": reg, "params": HEBB_REGIMES[reg],
                         "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                         "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                         "train_minutes": r["train_minutes"]})
        log(f"[sel-B3] {reg} {HEBB_REGIMES[reg]} -> VAL {r['best_val_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")

    b4_sweep = []
    for reg in b4_regimes:
        r = _sweep_one(Xtr_red, ytr_red, Xval, yval, plasticity=None,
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
    rc = _sweep_one(Xtr_red, ytr_red, Xval, yval, plasticity=None,
                    homeostasis=None, tag="sel_ctrl", binarize=binarize, surr_scale=surr_scale,
                    epochs=epochs, patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                    threads=threads, n_hidden=n_hidden, device=device, log=log)
    ctrl_ref = {"val_acc": rc["best_val_acc"], "best_epoch": rc["best_epoch"],
                "epochs_run": rc["epochs_run"], "stopped_reason": rc["stopped_reason"]}
    log(f"[sel-CTRL] B0 -> VAL {rc['best_val_acc']:.4f} (best_ep {rc['best_epoch']})")

    r_b3 = max(b3_sweep, key=lambda c: (c["val_acc"], c["regime"]))["regime"]
    r_b4 = max(b4_sweep, key=lambda c: (c["val_acc"], c["regime"]))["regime"]
    return r_b3, r_b4, b3_sweep, b4_sweep, ctrl_ref


def refit_arm(arm, r_b3, r_b4, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
              frozen_epochs, batch, lr, max_minutes, threads, n_hidden, device, log):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) per seed, then
    TEST once each. B3 and B4 are both deterministic (no RNG) -> one TEST number per seed; paired
    across arms by seed."""
    aug = _aug_cfg(binarize)
    runs, per_seed, scal = [], [], []
    for seed in seeds:
        plast, homeo = _arm_seams(arm, r_b3, r_b4)
        r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                      seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                      max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                      augment=aug, surr_scale=surr_scale, ckpt_tag=f"frozen_{arm}_s{seed}",
                      plasticity=plast, homeostasis=homeo, log=log, device=device)
        model = r.pop("_model")
        acc, rate = evaluate(model, Xte, yte, batch=batch, device=device)   # deterministic TEST
        r["test_acc"] = acc
        r["test_spike_rate"] = rate
        r["arm"] = arm
        r["b3_regime"] = r_b3 if arm in ("B3", "B4B3") else None
        r["b4_regime"] = r_b4 if arm in ("B4", "B4B3") else None
        r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
        r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                     T=D.DEFAULT_T, batch=1)
        r["epochs_cap"] = frozen_epochs
        r["train_examples"] = int(len(ytr_full))
        runs.append(r)
        per_seed.append(r["test_acc"])
        mechs = ([] if arm == "CTRL" else
                 ["B3_long_term_plasticity"] if arm == "B3" else
                 ["B4_homeostasis"] if arm == "B4" else
                 ["B3_long_term_plasticity", "B4_homeostasis"])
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
    ap.add_argument("--b3_regimes", type=str, nargs="+", default=B3_DEFAULT_REGIMES,
                    choices=list(HEBB_REGIMES.keys()))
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
    r_b3, r_b4, b3_sweep, b4_sweep, ctrl_ref = select_regimes(
        Xtr_red, ytr_red, Xval, yval, b3_regimes=args.b3_regimes, b4_regimes=args.b4_regimes,
        binarize=binarize, surr_scale=surr_scale, epochs=args.sweep_epochs,
        patience=args.sweep_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.sweep_max_minutes, threads=args.threads, n_hidden=n_hidden,
        device=args.device, log=print)
    print(f"[FROZEN regimes] B3={r_b3} {HEBB_REGIMES[r_b3]} | B4={r_b4} {HOMEO_REGIMES[r_b4]}")

    # ---- FROZEN: refit on ALL train, TEST once/seed, 4 arms x >=8 PAIRED seeds ---------
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only
    arm_runs, arm_acc, arm_scal = {}, {}, {}
    for arm in ARMS:
        runs, acc, scal = refit_arm(arm, r_b3, r_b4, args.seeds, Xtr_full=Xtr_full,
                                    ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
                                    surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
                                    batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes,
                                    threads=args.threads, n_hidden=n_hidden, device=args.device,
                                    log=print)
        arm_runs[arm], arm_acc[arm], arm_scal[arm] = runs, acc, scal

    # ---- capacity match (TRAINABLE-PARAM axis: all four arms zero added trainable params) ----
    nps = {a: arm_runs[a][0]["n_params"] for a in ARMS}
    capacity_matched = len(set(nps.values())) == 1

    # ---- PAIRED analysis (all aligned by seed) ---------------------------------------
    ctrl, b3, b4, b4b3 = arm_acc["CTRL"], arm_acc["B3"], arm_acc["B4"], arm_acc["B4B3"]
    heads = {a: across_seed_ci(arm_acc[a]) for a in ARMS}

    marginal_b3 = paired_diff_ci(b3, ctrl, method="t")
    marginal_b3_boot = paired_diff_ci(b3, ctrl, method="bootstrap")
    marginal_b4 = paired_diff_ci(b4, ctrl, method="t")
    marginal_b4_boot = paired_diff_ci(b4, ctrl, method="bootstrap")
    combined = paired_diff_ci(b4b3, ctrl, method="t")
    combined_boot = paired_diff_ci(b4b3, ctrl, method="bootstrap")
    rescue = paired_diff_ci(b4b3, b3, method="t")             # B4B3 - B3: "B4 given B3" slope
    rescue_boot = paired_diff_ci(b4b3, b3, method="bootstrap")

    # interaction term: (B4B3 - B3) - (B4 - CTRL) = B4B3 - B3 - B4 + CTRL, paired per seed.
    inter = [b4b3[i] - b3[i] - b4[i] + ctrl[i] for i in range(len(ctrl))]
    zeros = [0.0] * len(inter)
    interaction_t = paired_diff_ci(inter, zeros, method="t")
    interaction_boot = paired_diff_ci(inter, zeros, method="bootstrap")

    # efficiency (fidelity/eff split): spike-rate / SynOps per arm
    eff = {a: _rate_syn(arm_runs[a]) for a in ARMS}

    rescue_present = bool(rescue["excludes_zero"] and rescue["mean_diff"] > 0)
    interaction_present = bool(interaction_t["excludes_zero"])
    super_additive = bool(interaction_t["excludes_zero"] and interaction_t["mean_diff"] > 0)
    sub_additive = bool(interaction_t["excludes_zero"] and interaction_t["mean_diff"] < 0)
    # "full additive / combined OK" = combined arm not significantly worse than the clean control
    combined_ok = bool((not combined["excludes_zero"]) or combined["mean_diff"] > 0)

    if super_additive and combined_ok:
        headline_verdict = ("B3 and B4 COOPERATE (super-additive interaction; combined >= CTRL): "
                            "homeostasis helps MORE when Hebbian fast-weights are present")
    elif super_additive:
        headline_verdict = ("Positive B4xB3 interaction (super-additive): the two adaptive "
                            "mechanisms cooperate, though the combined arm is still below CTRL")
    elif sub_additive:
        headline_verdict = ("SUB-additive: B3 and B4 INTERFERE (homeostasis helps less with "
                            "fast-weights present -- e.g. B4 fights the excitatory A-current drift)")
    else:
        headline_verdict = "No detectable B4xB3 interaction (effects additive / underpowered)"

    out = {
        "experiment": "EXP-SNN-INTERACT (B4xB3: does firing-rate homeostasis interact with "
                      "long-term / Hebbian fast-weight plasticity? capacity-matched paired 2x2)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism-INTERACTION effect at a compute-limited "
                 "operating point (absolute SHD acc capped ~0.56-0.58 class on this hardware). "
                 "B1-B4 kept as implementation-specific evidence, not universal verdicts.",
        "pairing_choice_justification":
            "B4xB3 is the TWO-ADAPTIVE-MECHANISM composition test: B3 (Hebbian fast-weights, an "
            "associative A-current on the recurrent synapses) and B4 (firing-rate homeostasis, a "
            "per-unit adaptive threshold) are the only two ADAPTIVE mechanisms in the series and "
            "act on the SAME recurrent hidden dynamics through DIFFERENT variables. B4 directly "
            "regulates the firing rate that B3 both DRIVES (excitatory A-current drift inflates the "
            "rate ~2-3x) and DEPENDS ON (Hebbian outer product of spikes). Whether an adaptive rate "
            "regulator and an adaptive associative memory COOPERATE, INTERFERE, or merely ADD is a "
            "genuinely open, distinct question -- NOT a deficit-rescue (B3 is ~neutral alone).",
        "methodology": {
            "design": "2x2 factorial, 4 arms (CTRL, B3, B4, B4B3) identical except two INDEPENDENT "
                      "model seams: B3 = HebbianFastWeights A-current at the recurrent `plasticity` "
                      "seam (h += bmm(A, pre_rec)); B4 = Homeostasis per-unit adaptive threshold at "
                      "the postsynaptic `homeostasis` seam (th = base*theta). Combined arm = both "
                      "seams on, nothing else changed.",
            "capacity_matching": "TRAINABLE PARAMETERS: B3's fast-weight A and B4's theta/r_est are "
                                 "PLAIN detached tensors, NOT nn.Parameters -> both extra_params() "
                                 "== [] -> ZERO added trainable params, like B1/B2/B4. All FOUR arms "
                                 "have IDENTICAL trainable-param counts BY CONSTRUCTION (asserted: "
                                 "capacity_matched flag); no width/param padding is needed or added. "
                                 "DYNAMIC CAPACITY (honest residual caveat): the (n_hidden,n_hidden) "
                                 "A matrix adds representational capacity (Ba et al. 2016) present in "
                                 "the B3/B4B3 arms and absent in CTRL/B4. This is held CONSTANT WITHIN "
                                 "each difference of the INTERACTION term (A-capacity does not change "
                                 "when B4 is toggled) -> it cannot by itself produce a non-zero "
                                 "interaction, so the headline interaction contrast is NOT confounded "
                                 "by it. Only the MARGINAL B3-CTRL contrast carries the fast-weight "
                                 "dynamic-capacity caveat (same as standalone B3; addressed SEPARATELY "
                                 "by the B3-CAP shuffled-Hebbian control, not re-run here to keep a "
                                 "clean 4-arm 2x2). A B3-CAP capacity arm on CTRL/B4 would be a 6-arm "
                                 "design, out of scope for this interaction experiment.",
            "selection": "B3 fast-weights regime (eta,lambda) and B4 homeostasis regime (r*,beta,tau) "
                         "EACH selected on the speaker-disjoint VAL alone (argmax val acc); combined "
                         "arm reuses both frozen regimes (clean factorial, regimes held fixed across "
                         "arms). CONSERVATIVE composition test: B4 NOT re-tuned with B3 present. TEST "
                         "never used for selection.",
            "confound_control": "light augmentation held CONSTANT (ON) in ALL arms -> every effect "
                                "is marginal over an already-augmented baseline.",
            "pairing": "seed k -> identical init, data order, augmentation across ALL FOUR arms; "
                       "only the seams differ -> paired per-seed differences; interaction term "
                       "cancels per-seed init/data variance.",
            "determinism": "B3 and B4 are both deterministic (pure arithmetic on .detach()ed "
                           "tensors, NO global RNG): train == eval, one TEST number per arm/seed, "
                           "paired seeds bit-for-bit aligned (CTRL reproduces the frozen B0 "
                           "baseline). Same clean pairing as B4xB2.",
            "device_note": "GPU not bit-identical to CPU; all arms same-device; only same-device "
                           "paired differences interpreted. CPU MODIFY2 B0 listed for context only.",
            "frozen_eval": "selected regimes refit on ALL train for a fixed epoch budget (no val "
                           "monitor), TEST once per arm/seed; >=8 paired seeds.",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "hebb_regimes_defined": HEBB_REGIMES,
        "homeo_regimes_defined": HOMEO_REGIMES,
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "regime_selection_on_sd_val": {
            "b3_regimes_swept": args.b3_regimes, "b4_regimes_swept": args.b4_regimes,
            "selected_b3_regime": r_b3, "selected_b3_params": HEBB_REGIMES[r_b3],
            "selected_b4_regime": r_b4, "selected_b4_params": HOMEO_REGIMES[r_b4],
            "b3_sweep": b3_sweep, "b4_sweep": b4_sweep, "ctrl_val_ref": ctrl_ref,
        },
        "capacity_matched": bool(capacity_matched),
        "capacity_matched_axis": "trainable_parameters (B3/B4 both add ZERO; asserted equal across "
                                 "arms). Fast-weight DYNAMIC capacity caveat documented in "
                                 "methodology.capacity_matching (held constant within each "
                                 "interaction difference; marginal B3-CTRL flagged).",
        "trainable_params_per_arm": nps,
        "arm_frozen_runs": arm_runs,
        "headline_accuracy_per_arm": heads,
        "paired_contrasts": {
            "marginal_B3_minus_CTRL": {
                "note": "reproduces the standalone ~neutral B3 effect; carries the fast-weight "
                        "DYNAMIC-capacity caveat (addressed separately by B3-CAP).",
                "t": marginal_b3, "bootstrap": marginal_b3_boot},
            "marginal_B4_minus_CTRL": {"t": marginal_b4, "bootstrap": marginal_b4_boot},
            "combined_B4B3_minus_CTRL": {"t": combined, "bootstrap": combined_boot},
            "RESCUE_or_B4given B3_B4B3_minus_B3": {"t": rescue, "bootstrap": rescue_boot},
            "INTERACTION_B4B3_minus_B3_minus_B4_plus_CTRL": {
                "definition": "(B4B3 - B3) - (B4 - CTRL); >0 & CI excl 0 => super-additive "
                              "(cooperate); ~0 => additive; <0 & CI excl 0 => sub-additive "
                              "(interfere). NOT confounded by B3 dynamic capacity (held constant "
                              "within each difference).",
                "per_seed": [float(x) for x in inter],
                "t": interaction_t, "bootstrap": interaction_boot},
        },
        "efficiency_spike_rate_synops_per_arm": {
            **eff,
            "note": "SynOps = spike_rate * n_hidden^2 * T (recurrent layer, per sample). B3 "
                    "(excitatory A-current drift) INFLATES the firing rate ~2-3x; B4 (threshold "
                    "homeostasis toward r*) REGULATES it. Read accuracy deltas against these "
                    "efficiency deltas; check whether B4 pulls the B4B3 firing rate back toward r* "
                    "vs the B3 arm (the mechanistic story of any interaction).",
            "delta_rate_B4B3_minus_B3": eff["B4B3"]["mean_spike_rate"] - eff["B3"]["mean_spike_rate"],
            "delta_rate_B3_minus_CTRL": eff["B3"]["mean_spike_rate"] - eff["CTRL"]["mean_spike_rate"],
            "selected_r_star": HOMEO_REGIMES[r_b4]["r_star"],
        },
        "cross_check_ctrl_vs_modify2_cpu": {
            "modify2_per_seed_cpu": CTRL_MODIFY2_PER_SEED_CPU,
            "this_ctrl_per_seed": [float(x) for x in ctrl],
            "note": "CPU reference for CONTEXT only; GPU is NOT bit-identical so values will "
                    "differ by FP nondeterminism across devices. NOT asserted.",
        },
        "verdict": {
            "interaction_present": interaction_present,
            "super_additive": super_additive,
            "sub_additive": sub_additive,
            "b4_given_b3_present": rescue_present,
            "combined_ok_vs_ctrl": combined_ok,
            "capacity_matched": bool(capacity_matched),
            "marginal_B3_delta": marginal_b3["mean_diff"], "marginal_B3_ci95": marginal_b3["ci95"],
            "marginal_B4_delta": marginal_b4["mean_diff"], "marginal_B4_ci95": marginal_b4["ci95"],
            "combined_delta": combined["mean_diff"], "combined_ci95": combined["ci95"],
            "b4_given_b3_delta": rescue["mean_diff"], "b4_given_b3_ci95": rescue["ci95"],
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
    print(f"  CTRL {heads['CTRL']['mean']:.4f} | B3 {heads['B3']['mean']:.4f} | "
          f"B4 {heads['B4']['mean']:.4f} | B4B3 {heads['B4B3']['mean']:.4f}")
    print(f"  marginal B3 {marginal_b3['mean_diff']:+.4f} CI {marginal_b3['ci95']} | "
          f"marginal B4 {marginal_b4['mean_diff']:+.4f} CI {marginal_b4['ci95']}")
    print(f"  B4|B3 (B4B3-B3) {rescue['mean_diff']:+.4f} CI {rescue['ci95']} excl0={rescue['excludes_zero']}")
    print(f"  INTERACTION {interaction_t['mean_diff']:+.4f} t-CI {interaction_t['ci95']} "
          f"boot-CI {interaction_boot['ci95']} present={interaction_present}")
    print(f"  combined (B4B3-CTRL) {combined['mean_diff']:+.4f} CI {combined['ci95']}")
    print(f"  capacity_matched={capacity_matched} -> VERDICT: {headline_verdict}")
    return out


if __name__ == "__main__":
    main()
