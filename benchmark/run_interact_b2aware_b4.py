"""EXP-SNN-INTERACT (B2-AWARE B4 x B2): can a B2-AWARE B4 (homeostasis regime co-tuned WITH
B2 present) move B4's PARTIAL rescue of B2 toward FULL rescue, or into genuine SYNERGY?

FOLLOW-UP TO run_interact_b4xb2.py (the parent). The parent's n=16 reproduction
(result_interact_b4xb2.json) demoted the n=8 "super-additive synergy" to a NULL: at n=16 the
B4xB2 INTERACTION is ADDITIVE (t-CI and boot-CI both include 0). B4's rescue of B2 (+0.051,
robust) is just B4's ORDINARY additive benefit. CRUCIALLY, in the parent B4's regime (`low_mod`,
r*=0.10, beta=0.10) was selected STANDALONE (argmax val acc of the B4-ALONE arm), NOT co-tuned
with B2 present.

THE QUESTION (owner-want #1 SHD probe): if we instead select/co-tune B4's homeostasis regime
WITH B2 present -- i.e. pick the B4 regime that maximizes VALIDATION acc of the B4B2 arm -- does
the partial rescue move toward FULL rescue (combined B4B2-CTRL CI reaches >=0) or into genuine
SYNERGY (interaction CI excludes 0)? A B2-aware regulator might counteract B2's specific
instability better than a standalone-tuned one.

THE ONLY CHANGE vs the parent runner
------------------------------------
Everything else is IDENTICAL to run_interact_b4xb2.py (capacity-matched paired-seed 2x2 design,
VAL-only selection with TEST touched once per arm/seed, light augmentation held constant, same
contrasts). The SINGLE change: B4's homeostasis regime is selected on the speaker-disjoint VAL
**with B2 present** (argmax val acc of the B4B2 arm: B2 = selected regime, B4 = candidate cell),
instead of standalone (argmax val acc of the B4-alone arm). B2's TM regime is still selected
standalone on val, exactly as the parent. The selected B2-aware B4 regime is then used in BOTH
the B4-alone and the B4B2 frozen arms (so marginal_B4 and the interaction are computed against
the SAME co-tuned regime -- an honest factorial).

PRE-DECLARED B4 GRID (declared BEFORE running; this is a SMALL PRE-DECLARED GRID, NOT a sweep)
---------------------------------------------------------------------------------------------
    r*  in {0.10, 0.15, 0.20}
    beta in {0.10, 0.20}
    tau  fixed = 20.0   (theta_min=0.2, theta_max=5.0 -- Homeostasis defaults)
    => 6 cells:
       (r*=0.10, beta=0.10)  (r*=0.10, beta=0.20)
       (r*=0.15, beta=0.10)  (r*=0.15, beta=0.20)
       (r*=0.20, beta=0.10)  (r*=0.20, beta=0.20)
Rationale: r*=0.10 reproduces the parent's selected down-regulating target (below the ~0.20 CTRL
rate); r*=0.15, 0.20 add less-aggressive down-regulation / near-baseline targets so a B2-aware
selection can pick a HIGHER set-point if restoring firing toward baseline (not just below it) is
what rescues B2 -- the parent found the rescue was NOT a rate restoration under `low_mod`; this
grid lets a B2-aware selection test whether a different set-point does restore-and-rescue. beta
in {0.10, 0.20} spans moderate vs strong homeostatic gain. tau fixed at 20 (the standing B4
value). 6 cells is a deliberately SMALL pre-declared grid to limit selection multiplicity.

HARD RULES (non-negotiable, as the parent):
  (a) selection on VALIDATION ONLY -- TEST is touched exactly ONCE per arm/seed at the very end;
      never select on TEST.
  (b) capacity-matched -- all arms same trainable-param count (B2/B4 are zero-param regimes).
  (c) n=8 PAIRED seeds, SAME-device (GPU); interpret only same-device paired differences.
  (d) <=2 CPU threads.
  (e) preserve the negative if it is a null -- the design is NOT weakened to manufacture a
      positive. A B2-aware B4 is a STRONGER (less conservative) rescue test than the parent's
      standalone-tuned B4; if it STILL does not reach full rescue / synergy, that is an honest,
      informative strengthening of the parent's additive null.

CONTRASTS (identical to the parent, all PAIRED per seed, t + bootstrap CIs):
  marginal_B2   = B2   - CTRL
  marginal_B4   = B4   - CTRL        (B4 = B2-AWARE regime here)
  combined      = B4B2 - CTRL        (FULL rescue? CI reaches >=0)
  RESCUE        = B4B2 - B2
  INTERACTION   = (B4B2 - B2) - (B4 - CTRL) = B4B2 - B2 - B4 + CTRL
                  (>0 & CI excl 0 => SYNERGY/super-additive; ~0 => additive; <0 => interference)

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. (U,tau_rec,
tau_fac) and (r*,beta,tau) are FIXED engineering regimes, not measured biological values. GPU
is NOT bit-identical to CPU -> all four arms run SAME-device; only same-device paired differences
interpreted.

Usage:
  CUDA_VISIBLE_DEVICES=0 python -m benchmark.run_interact_b2aware_b4 \
      --seeds 0 1 2 3 4 5 6 7 --device cuda --threads 2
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
RESULT = os.path.join(HERE, "result_interact_b2aware_b4.json")
PROGRESS = os.path.join(HERE, "result_interact_b2aware_b4.progress.json")
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_interact_b2aware_b4")   # gitignored (.research_data)

# Frozen B0 baseline (MODIFY2, selected on speaker-disjoint val). Build on it UNCHANGED.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)

B2_DEFAULT_REGIMES = ["depressing_fast", "facilitating", "mixed"]   # as in run_mechanism_b2 / parent
STP_DT = 1e-2   # SNN step (10 ms); must match snn_model dt so TM taus are in real seconds.

# ----- PRE-DECLARED B4 homeostasis grid (declared BEFORE running; NOT a sweep). ----------
# r* in {0.10,0.15,0.20} x beta in {0.10,0.20}; tau fixed 20 (Homeostasis theta_min/max defaults).
# Selection is B2-AWARE: argmax VAL acc of the B4B2 arm (B2 = selected regime, B4 = this cell).
B4_GRID = [
    {"name": "r10_b10", "r_star": 0.10, "beta": 0.10, "tau": 20.0},
    {"name": "r10_b20", "r_star": 0.10, "beta": 0.20, "tau": 20.0},
    {"name": "r15_b10", "r_star": 0.15, "beta": 0.10, "tau": 20.0},
    {"name": "r15_b20", "r_star": 0.15, "beta": 0.20, "tau": 20.0},
    {"name": "r20_b10", "r_star": 0.20, "beta": 0.10, "tau": 20.0},
    {"name": "r20_b20", "r_star": 0.20, "beta": 0.20, "tau": 20.0},
]

ARMS = ["CTRL", "B2", "B4", "B4B2"]


def _ckpt_write(obj, path=PROGRESS):
    """Atomic periodic checkpoint so a detached job's progress is inspectable / crash-safe."""
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2, default=str)
    os.replace(tmp, path)


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in ALL arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _mk_b2(regime):
    return ShortTermPlasticity(dt=STP_DT, enabled=True, **STP_REGIMES[regime])


def _mk_b4_cell(cell):
    """Build a Homeostasis from a pre-declared grid cell (r_star, beta, tau)."""
    return Homeostasis(enabled=True, r_star=cell["r_star"], beta=cell["beta"], tau=cell["tau"])


def _mk_b4_params(params):
    return Homeostasis(enabled=True, r_star=params["r_star"], beta=params["beta"],
                       tau=params["tau"])


def _arm_seams(arm, r_b2, b4_params):
    """(mechanism_rec, homeostasis) for an arm. Fresh instances each call.
    r_b2 is a STP_REGIMES key; b4_params is a dict (r_star, beta, tau) from the grid."""
    if arm == "CTRL":
        return IdentityMechanism(), None
    if arm == "B2":
        return _mk_b2(r_b2), None
    if arm == "B4":
        return IdentityMechanism(), _mk_b4_params(b4_params)
    if arm == "B4B2":
        return _mk_b2(r_b2), _mk_b4_params(b4_params)
    raise ValueError(arm)


def _fit_val(Xtr_red, ytr_red, Xval, yval, *, mechanism_rec, homeostasis, tag,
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


def select_regimes(Xtr_red, ytr_red, Xval, yval, *, b2_regimes, b4_grid, binarize,
                   surr_scale, epochs, patience, batch, lr, max_minutes, threads,
                   n_hidden, device, log, progress=None):
    """VAL-ONLY selection, TEST never used.
      1) B2 STANDALONE: sweep B2 regimes alone on the speaker-disjoint val; pick argmax val acc
         (identical to the parent).
      2) B4 B2-AWARE: with the selected B2 regime FROZEN and PRESENT, sweep the pre-declared B4
         grid in the B4B2 configuration (B2 + B4 candidate) on the val; pick the B4 cell that
         maximizes the B4B2 arm's val acc. THIS is the only change vs the parent.
    Also run CTRL once (seed 0) as a val reference. Takes NO test data."""
    # ---- (1) B2 standalone selection on val ------------------------------------------
    b2_sweep = []
    for reg in b2_regimes:
        r = _fit_val(Xtr_red, ytr_red, Xval, yval, mechanism_rec=_mk_b2(reg), homeostasis=None,
                     tag=f"sel_b2_{reg}", binarize=binarize, surr_scale=surr_scale, epochs=epochs,
                     patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                     threads=threads, n_hidden=n_hidden, device=device, log=log)
        b2_sweep.append({"mech": "B2", "regime": reg, "params": STP_REGIMES[reg],
                         "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                         "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                         "train_minutes": r["train_minutes"]})
        log(f"[sel-B2] {reg} {STP_REGIMES[reg]} -> VAL {r['best_val_acc']:.4f} "
            f"({r['train_minutes']:.1f} min, {r['stopped_reason']})")
        if progress is not None:
            progress["selection"]["b2_sweep"] = b2_sweep
            _ckpt_write(progress)

    r_b2 = max(b2_sweep, key=lambda c: (c["val_acc"], c["regime"]))["regime"]
    log(f"[sel-B2 PICKED] {r_b2} {STP_REGIMES[r_b2]}")
    if progress is not None:
        progress["selection"]["selected_b2_regime"] = r_b2
        _ckpt_write(progress)

    # ---- (2) B4 B2-AWARE selection: sweep B4 grid in the B4B2 config on val ------------
    b4_sweep = []
    for cell in b4_grid:
        mech_rec = _mk_b2(r_b2)                        # B2 PRESENT (selected regime, frozen)
        homeo = _mk_b4_cell(cell)                      # B4 candidate grid cell
        r = _fit_val(Xtr_red, ytr_red, Xval, yval, mechanism_rec=mech_rec, homeostasis=homeo,
                     tag=f"sel_b4b2_{cell['name']}", binarize=binarize, surr_scale=surr_scale,
                     epochs=epochs, patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                     threads=threads, n_hidden=n_hidden, device=device, log=log)
        b4_sweep.append({"mech": "B4_in_B4B2", "cell": cell["name"],
                         "params": {"r_star": cell["r_star"], "beta": cell["beta"],
                                    "tau": cell["tau"]},
                         "val_acc": r["best_val_acc"], "best_epoch": r["best_epoch"],
                         "epochs_run": r["epochs_run"], "stopped_reason": r["stopped_reason"],
                         "train_minutes": r["train_minutes"]})
        log(f"[sel-B4|B2={r_b2}] cell {cell['name']} "
            f"(r*={cell['r_star']},beta={cell['beta']},tau={cell['tau']}) -> B4B2 VAL "
            f"{r['best_val_acc']:.4f} ({r['train_minutes']:.1f} min, {r['stopped_reason']})")
        if progress is not None:
            progress["selection"]["b4_b2aware_sweep"] = b4_sweep
            _ckpt_write(progress)

    best_cell = max(b4_sweep, key=lambda c: (c["val_acc"], c["cell"]))
    b4_params = best_cell["params"]
    log(f"[sel-B4 B2-AWARE PICKED] {best_cell['cell']} {b4_params} "
        f"(B4B2 val {best_cell['val_acc']:.4f})")

    # ---- CTRL reference on val (seed 0) ----------------------------------------------
    rc = _fit_val(Xtr_red, ytr_red, Xval, yval, mechanism_rec=IdentityMechanism(),
                  homeostasis=None, tag="sel_ctrl", binarize=binarize, surr_scale=surr_scale,
                  epochs=epochs, patience=patience, batch=batch, lr=lr, max_minutes=max_minutes,
                  threads=threads, n_hidden=n_hidden, device=device, log=log)
    ctrl_ref = {"val_acc": rc["best_val_acc"], "best_epoch": rc["best_epoch"],
                "epochs_run": rc["epochs_run"], "stopped_reason": rc["stopped_reason"]}
    log(f"[sel-CTRL] B0 -> VAL {rc['best_val_acc']:.4f} (best_ep {rc['best_epoch']})")

    return r_b2, b4_params, best_cell["cell"], b2_sweep, b4_sweep, ctrl_ref


def refit_arm(arm, r_b2, b4_params, seeds, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
              frozen_epochs, batch, lr, max_minutes, threads, n_hidden, device, log,
              progress=None):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) per seed, then
    TEST once each. Deterministic arms -> one TEST number per seed; paired across arms by seed."""
    aug = _aug_cfg(binarize)
    runs, per_seed, scal = [], [], []
    for seed in seeds:
        mech_rec, homeo = _arm_seams(arm, r_b2, b4_params)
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
        r["b4_params"] = b4_params if arm in ("B4", "B4B2") else None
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
        if progress is not None:
            progress.setdefault("frozen", {})[arm] = per_seed
            _ckpt_write(progress)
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

    progress = {"status": "running", "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "config": vars(args), "b4_grid": B4_GRID,
                "selection": {"b2_sweep": [], "b4_b2aware_sweep": []}, "frozen": {}}
    _ckpt_write(progress)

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

    # ---- REGIME SELECTION on the speaker-disjoint val ONLY (B4 is B2-AWARE) ------------
    r_b2, b4_params, b4_cell, b2_sweep, b4_sweep, ctrl_ref = select_regimes(
        Xtr_red, ytr_red, Xval, yval, b2_regimes=args.b2_regimes, b4_grid=B4_GRID,
        binarize=binarize, surr_scale=surr_scale, epochs=args.sweep_epochs,
        patience=args.sweep_patience, batch=args.batch, lr=args.lr,
        max_minutes=args.sweep_max_minutes, threads=args.threads, n_hidden=n_hidden,
        device=args.device, log=print, progress=progress)
    print(f"[FROZEN regimes] B2={r_b2} {STP_REGIMES[r_b2]} | B4(B2-aware)={b4_cell} {b4_params}")
    progress["selection"]["selected_b2_regime"] = r_b2
    progress["selection"]["selected_b4_cell"] = b4_cell
    progress["selection"]["selected_b4_params"] = b4_params
    _ckpt_write(progress)

    # ---- FROZEN: refit on ALL train, TEST once/seed, 4 arms x n PAIRED seeds -----------
    Xte, yte = D.load_binned("test", binarize=binarize, log=print)     # FINAL eval only
    arm_runs, arm_acc, arm_scal = {}, {}, {}
    for arm in ARMS:
        runs, acc, scal = refit_arm(arm, r_b2, b4_params, args.seeds, Xtr_full=Xtr_full,
                                    ytr_full=ytr_full, Xte=Xte, yte=yte, binarize=binarize,
                                    surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
                                    batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes,
                                    threads=args.threads, n_hidden=n_hidden, device=args.device,
                                    log=print, progress=progress)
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
        headline_verdict = ("B2-AWARE B4 RESCUES B2's deficit (SYNERGY; combined recovers to "
                            ">=CTRL) -- co-tuning B4 with B2 present achieves FULL rescue")
    elif rescue_present and full_rescue:
        headline_verdict = ("B2-AWARE B4 achieves FULL rescue (combined not below CTRL) but "
                            "ADDITIVELY (no synergy): co-tuning closes the gap without interaction")
    elif rescue_present and super_additive:
        headline_verdict = ("B2-AWARE B4 PARTIALLY rescues B2 via SYNERGY (super-additive "
                            "interaction; combined still below CTRL)")
    elif rescue_present and not interaction_present:
        headline_verdict = ("B2-AWARE B4 improves the B2 arm but ADDITIVELY (no synergy): even "
                            "co-tuned, homeostasis adds only its ordinary benefit -- strengthens "
                            "the parent's additive null")
    elif super_additive:
        headline_verdict = "Positive SYNERGY (super-additive) but rescue CI not clean"
    elif interaction_present and interaction_t["mean_diff"] < 0:
        headline_verdict = "SUB-additive: B2-aware B4 and B2 INTERFERE"
    else:
        headline_verdict = ("No detectable synergy even with a B2-AWARE B4 (effects additive / "
                            "underpowered) -- the co-tuned regulator does not beat additive")

    out = {
        "experiment": "EXP-SNN-INTERACT (B2-AWARE B4 x B2): can a homeostasis regime co-tuned "
                      "WITH B2 present move B4's partial rescue toward FULL rescue / SYNERGY? "
                      "capacity-matched paired 2x2; follow-up to run_interact_b4xb2.py",
        "follows_up": {
            "parent_runner": "benchmark/run_interact_b4xb2.py",
            "parent_result": "benchmark/result_interact_b4xb2.json",
            "parent_finding_n16": "INTERACTION additive (t-CI and boot-CI include 0); RESCUE "
                                  "robust (+0.051); combined still below CTRL (partial). B4 regime "
                                  "there was selected STANDALONE (low_mod, r*=0.10).",
            "this_change": "B4 homeostasis regime selected B2-AWARE: argmax VAL acc of the B4B2 "
                           "arm over a pre-declared grid (r* in {0.10,0.15,0.20} x beta in "
                           "{0.10,0.20}, tau=20). The ONLY change vs the parent.",
        },
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico != "
                 "biological. RELATIVE, PAIRED mechanism-INTERACTION effect at a compute-limited "
                 "operating point. B1-B4 kept as implementation-specific evidence, not universal "
                 "verdicts.",
        "methodology": {
            "design": "2x2 factorial, 4 arms (CTRL, B2, B4, B4B2) identical except two INDEPENDENT "
                      "model seams: B2 = ShortTermPlasticity at the recurrent presyn seam; B4 = "
                      "Homeostasis per-unit adaptive threshold at the postsynaptic seam. Both add "
                      "ZERO trainable params -> capacity-matched by construction.",
            "selection": "B2 TM regime selected STANDALONE on the speaker-disjoint VAL (argmax val "
                         "acc), as the parent. B4 homeostasis regime selected B2-AWARE: with the "
                         "selected B2 regime PRESENT, the pre-declared B4 grid is swept in the "
                         "B4B2 configuration on the VAL and the cell maximizing the B4B2 arm's val "
                         "acc is chosen. The selected B4 regime is used in BOTH the B4-alone and "
                         "B4B2 frozen arms. TEST never used for selection.",
            "pre_declared_b4_grid": B4_GRID,
            "confound_control": "light augmentation held CONSTANT (ON) in ALL arms -> every effect "
                                "is marginal over an already-augmented baseline.",
            "pairing": "seed k -> identical init, data order, augmentation across ALL FOUR arms; "
                       "only the seams differ -> paired per-seed differences.",
            "determinism": "B2 and B4 are both deterministic (no RNG): train == eval, one TEST "
                           "number per arm/seed; paired seeds bit-for-bit aligned.",
            "device_note": "GPU not bit-identical to CPU; all arms same-device; only same-device "
                           "paired differences interpreted.",
            "frozen_eval": "selected regimes refit on ALL train for a fixed epoch budget (no val "
                           "monitor), TEST once per arm/seed; n paired seeds.",
            "hard_rule_preserve_negative": "A B2-aware B4 is a STRONGER (less conservative) rescue "
                                           "test than the parent's standalone-tuned B4. If it STILL "
                                           "does not reach full rescue / synergy, the additive null "
                                           "is reported honestly, not weakened to a positive.",
        },
        "frozen_baseline_config": FROZEN,
        "config": vars(args),
        "stp_regimes_defined": STP_REGIMES,
        "homeo_regimes_defined_reference": HOMEO_REGIMES,
        "b4_grid_pre_declared": B4_GRID,
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "regime_selection_on_sd_val": {
            "b2_regimes_swept": args.b2_regimes,
            "selected_b2_regime": r_b2, "selected_b2_params": STP_REGIMES[r_b2],
            "b4_selection_is_b2_aware": True,
            "selected_b4_cell": b4_cell, "selected_b4_params": b4_params,
            "b2_sweep": b2_sweep, "b4_b2aware_sweep": b4_sweep, "ctrl_val_ref": ctrl_ref,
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
                "definition": "(B4B2 - B2) - (B4 - CTRL); >0 & CI excl 0 => SYNERGY/super-additive; "
                              "~0 => additive; <0 => interference. B4 is the B2-AWARE regime.",
                "per_seed": [float(x) for x in inter],
                "t": interaction_t, "bootstrap": interaction_boot},
        },
        "efficiency_spike_rate_synops_per_arm": {
            **eff,
            "note": "SynOps = spike_rate * n_hidden^2 * T (recurrent layer, per sample). Check "
                    "whether the B2-AWARE B4 pulls the B4B2 firing rate toward its selected r* "
                    "vs the B2 arm (and whether a higher selected r* restores firing).",
            "delta_rate_B4B2_minus_B2": eff["B4B2"]["mean_spike_rate"] - eff["B2"]["mean_spike_rate"],
            "delta_rate_B2_minus_CTRL": eff["B2"]["mean_spike_rate"] - eff["CTRL"]["mean_spike_rate"],
            "selected_r_star": b4_params["r_star"],
        },
        "verdict": {
            "rescue_present": rescue_present,
            "interaction_present": interaction_present,
            "super_additive": super_additive,
            "synergy": super_additive,
            "full_rescue_to_ctrl": full_rescue,
            "capacity_matched": bool(capacity_matched),
            "b4_selection_is_b2_aware": True,
            "selected_b4_cell": b4_cell, "selected_b4_params": b4_params,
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

    progress["status"] = "done"
    progress["verdict"] = out["verdict"]
    progress["runtime_min_total"] = out["runtime_min_total"]
    _ckpt_write(progress)

    all_scal = [rec for a in ARMS for rec in arm_scal[a]]
    added = SCALING.append_records(all_scal)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print("HEADLINE (paired, same-device):")
    print(f"  CTRL {heads['CTRL']['mean']:.4f} | B2 {heads['B2']['mean']:.4f} | "
          f"B4 {heads['B4']['mean']:.4f} | B4B2 {heads['B4B2']['mean']:.4f}")
    print(f"  B4(B2-aware)={b4_cell} {b4_params}")
    print(f"  marginal B2 {marginal_b2['mean_diff']:+.4f} CI {marginal_b2['ci95']} | "
          f"marginal B4 {marginal_b4['mean_diff']:+.4f} CI {marginal_b4['ci95']}")
    print(f"  RESCUE (B4B2-B2) {rescue['mean_diff']:+.4f} CI {rescue['ci95']} excl0={rescue['excludes_zero']}")
    print(f"  INTERACTION {interaction_t['mean_diff']:+.4f} t-CI {interaction_t['ci95']} "
          f"boot-CI {interaction_boot['ci95']} present={interaction_present}")
    print(f"  combined (B4B2-CTRL) {combined['mean_diff']:+.4f} CI {combined['ci95']} "
          f"full_rescue={full_rescue}")
    print(f"  capacity_matched={capacity_matched} -> VERDICT: {headline_verdict}")
    return out


if __name__ == "__main__":
    main()
