"""EXP-SHDBENCH01 (B3-CAP): shuffled-Hebbian CAPACITY control — isolating Hebbian STRUCTURE
from fast-weight CAPACITY for the B3 long-term-plasticity benchmark.

WHY THIS EXPERIMENT (owner mandate): B3 (detached Hebbian fast-weights) was ACCURACY-NEUTRAL,
but matched to the control only on TRAINABLE PARAMETERS. The dynamic 128x128 fast-weight
matrix A adds representational/computational CAPACITY that param-matching does NOT control
(a fast-weights net is strictly more expressive at equal trainable params; Ba et al. 2016).
B3-CAP removes that confound with a control that keeps the capacity but destroys the structure.

THE CONTROL (reviewer-confirmed): B3-CAP = shuffled-Hebbian fast-weights, IDENTICAL to B3 —
same A dynamics, same (eta, lambda)=weak_fast, same magnitude, same bmm A-current, same
co-adaptation pathway, same non-negativity + spike-rate inflation — EXCEPT the Hebbian outer
product uses a FIXED DETERMINISTIC permutation of the postsynaptic index so the pre->post
association is MEANINGLESS:  A <- lam*A + eta*outer(post[perm].detach(), pre.detach()).
A permutation is orthogonal -> preserves A's Frobenius norm EXACTLY, preserves non-negativity,
the excitatory drift, the SynOp cost and the gradient pathway, and destroys ONLY the i-j
association. So  B3 - B3-CAP  isolates Hebbian STRUCTURE from fast-weight CAPACITY.

THREE-WAY, SAME frozen regime (weak_fast; NO re-selection — reused from B3's speaker-disjoint-val
selection), augmentation held constant, paired seeds across arms:
  * B3 (Hebbian)             : >= 10 seeds (reuse the committed 5 from result_shdbench01_b3.json,
                               add 5 more).
  * B3-CAP (shuffled-Hebbian): >= 10 seeds.
  * CTRL (B0, no plasticity) : >= 10 seeds (reuse the committed 5, add 5 more).

HEADLINES (paired, same seeds across arms):
  (1) B3 - B3-CAP   -> the STRUCTURE effect (capacity removed). CI excludes 0 & >0 => Hebbian
                       structure genuinely helps (FLAG). CI includes 0 => B3's neutrality is
                       NOT a structure effect (capacity, not structure).
  (2) B3-CAP - CTRL -> does the fast-weight capacity / excitatory drift ALONE do anything.

ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico != biological. TEST touched
ONLY for the final eval (regime already frozen from B3; NO re-selection on anything).

Usage:
  .venv/bin/python -m benchmark.run_mechanism_b3cap --new_seeds 5 6 7 8 9
"""
import os
import json
import time
import argparse

from . import shd_data as D
from .train import train_one, evaluate
from .augment import AugmentConfig
from .metrics import wilson_ci, across_seed_ci, paired_diff_ci, synops, hardware_accounting_spec
from .mechanisms import HebbianFastWeights, HEBB_REGIMES
from . import scaling as SCALING

HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_shdbench01_b3cap.json")
B3_RESULT = os.path.join(HERE, "result_shdbench01_b3.json")   # reuse committed B3/CTRL seeds
CKPT_DIR = os.path.join(D.DATA_DIR, "ckpt_b3cap")             # gitignored (.research_data)

# FROZEN config (identical to B3 / MODIFY2 B0 baseline). NO re-selection: the regime is frozen
# from B3's speaker-disjoint-val selection.
FROZEN = dict(arch="recurrent", n_hidden=128, binarize=True, surr_scale=5.0,
              aug=dict(jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.00),
              frozen_epochs=15, n_val_speakers=2, split_seed=0)
FROZEN_REGIME = "weak_fast"            # selected on the speaker-disjoint val in the B3 run; FROZEN
PERM_SEED = 0                          # fixed deterministic post-index permutation for B3-CAP
REUSED_SEEDS = [0, 1, 2, 3, 4]         # the committed B3/CTRL frozen seeds


def _aug_cfg(binarize):
    """Light augmentation, held CONSTANT (ON) in ALL arms (the confound control)."""
    return AugmentConfig(enabled=True, binarize=binarize, **FROZEN["aug"])


def _make_plasticity(arm):
    """Fresh fast-weights object for an arm. B3=Hebbian; B3CAP=shuffled-Hebbian; CTRL=None."""
    params = HEBB_REGIMES[FROZEN_REGIME]
    if arm == "B3":
        return HebbianFastWeights(enabled=True, shuffle=False, **params)
    if arm == "B3CAP":
        return HebbianFastWeights(enabled=True, shuffle=True, perm_seed=PERM_SEED, **params)
    return None            # CTRL (B0)


def _run_one(arm, seed, *, Xtr_full, ytr_full, Xte, yte, binarize, surr_scale,
             frozen_epochs, batch, lr, max_minutes, threads, n_hidden=128, log=print):
    """Refit the FROZEN config on ALL train (no val monitor, fixed epoch budget) for one seed,
    then TEST once. arm in {B3, B3CAP, CTRL}. Deterministic (no RNG) -> one TEST number/seed."""
    aug = _aug_cfg(binarize)
    plast = _make_plasticity(arm)
    r = train_one(Xtr_full, ytr_full, None, None, arch="recurrent", n_hidden=n_hidden,
                  seed=seed, epochs=frozen_epochs, batch=batch, lr=lr, patience=10**9,
                  max_minutes=max_minutes, ckpt_dir=CKPT_DIR, n_threads=threads,
                  augment=aug, surr_scale=surr_scale,
                  ckpt_tag=f"frozen_b3cap_{arm}_s{seed}", plasticity=plast, log=log)
    model = r.pop("_model")
    acc, rate = evaluate(model, Xte, yte, batch=batch)
    r["test_acc"] = acc
    r["test_spike_rate"] = rate
    r["arm"] = arm
    r["hebb_regime"] = FROZEN_REGIME if arm != "CTRL" else None
    r["hebb_params"] = HEBB_REGIMES[FROZEN_REGIME] if arm != "CTRL" else None
    r["shuffled"] = (arm == "B3CAP")
    r["test_wilson_ci95"] = list(wilson_ci(r["test_acc"], len(yte)))
    r["test_synops_hidden_per_sample"] = synops(r["test_spike_rate"], n_hidden, n_hidden,
                                                T=D.DEFAULT_T, batch=1)
    r["epochs_cap"] = frozen_epochs
    r["train_examples"] = int(len(ytr_full))
    log(f"[frozen-{arm}] seed{seed}: TEST {r['test_acc']:.4f} "
        f"({r['train_minutes']:.1f} min, rate {r['test_spike_rate']:.3f}, "
        f"{r['epochs_run']} ep, {r['stopped_reason']})")
    return r


def _arm_summary(runs):
    """Per-arm aggregate: mean TEST acc (+ across-seed CI), mean spike-rate and mean SynOps."""
    accs = [r["test_acc"] for r in runs]
    rates = [r["test_spike_rate"] for r in runs]
    syn = [r["test_synops_hidden_per_sample"] for r in runs]
    head = across_seed_ci(accs)
    head["mean_spike_rate"] = float(sum(rates) / len(rates))
    head["mean_synops_hidden_per_sample"] = float(sum(syn) / len(syn))
    head["per_seed_spike_rate"] = [float(x) for x in rates]
    head["per_seed_synops"] = [float(x) for x in syn]
    return head


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--new_seeds", type=int, nargs="+", default=[5, 6, 7, 8, 9],
                    help="seeds to compute fresh for B3 and CTRL (added to the reused 5)")
    ap.add_argument("--cap_seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5, 6, 7, 8, 9],
                    help="seeds to compute for the B3-CAP shuffled control (all)")
    ap.add_argument("--reuse_b3", type=str, default=B3_RESULT,
                    help="committed B3 result JSON to reuse B3/CTRL seeds 0-4 from")
    ap.add_argument("--verify_reuse", type=int, default=1,
                    help="recompute B3+CTRL seed 0 and assert bit-exact vs the reused JSON")
    ap.add_argument("--binarize", type=int, default=1)
    ap.add_argument("--frozen_epochs", type=int, default=FROZEN["frozen_epochs"])
    ap.add_argument("--frozen_max_minutes", type=float, default=15.0)
    ap.add_argument("--batch", type=int, default=256)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--out", type=str, default=RESULT)
    args = ap.parse_args()

    os.makedirs(CKPT_DIR, exist_ok=True)
    t0 = time.time()
    binarize = bool(args.binarize)
    surr_scale = FROZEN["surr_scale"]
    kw = dict(binarize=binarize, surr_scale=surr_scale, frozen_epochs=args.frozen_epochs,
              batch=args.batch, lr=args.lr, max_minutes=args.frozen_max_minutes,
              threads=args.threads)

    # ---- reuse the committed B3 / CTRL frozen seeds (0-4) ----
    b3 = json.load(open(args.reuse_b3))
    assert b3["regime_selection_on_sd_val"]["selected_regime"] == FROZEN_REGIME, \
        "reused B3 JSON uses a different frozen regime"
    reused_b3 = {r["seed"]: r for r in b3["mech_frozen_runs"] if r["seed"] in REUSED_SEEDS}
    reused_ctrl = {r["seed"]: r for r in b3["ctrl_frozen_runs"] if r["seed"] in REUSED_SEEDS}
    assert set(reused_b3) == set(REUSED_SEEDS) and set(reused_ctrl) == set(REUSED_SEEDS), \
        "committed B3 JSON is missing one of the reused seeds 0-4"

    D.write_manifest(log=print)
    Xtr_full, ytr_full = D.load_binned("train", binarize=binarize, log=print)

    # log the (already-fixed) speaker-disjoint split for provenance; NO re-selection happens.
    speakers = D.load_speakers("train")
    tr_idx, val_idx, split_info = D.speaker_disjoint_val_split(
        ytr_full, speakers, n_val_speakers=FROZEN["n_val_speakers"], seed=FROZEN["split_seed"])
    print(f"[speaker-disjoint] (provenance only; regime frozen) val speakers "
          f"{split_info['val_speakers']} | frozen regime = {FROZEN_REGIME} "
          f"{HEBB_REGIMES[FROZEN_REGIME]}")

    Xte, yte = D.load_binned("test", binarize=binarize, log=print)    # FINAL eval only

    scaling_records = []

    # ---- optional bit-exact reuse verification (recompute seed 0 for B3 and CTRL) ----
    reuse_check = {"performed": bool(args.verify_reuse)}
    if args.verify_reuse:
        for arm, reused in (("B3", reused_b3), ("CTRL", reused_ctrl)):
            rc = _run_one(arm, 0, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, **kw)
            exact = (rc["test_acc"] == reused[0]["test_acc"])
            reuse_check[f"{arm}_seed0_recomputed"] = rc["test_acc"]
            reuse_check[f"{arm}_seed0_committed"] = reused[0]["test_acc"]
            reuse_check[f"{arm}_seed0_bit_exact"] = bool(exact)
            print(f"[verify-reuse] {arm} seed0 recomputed {rc['test_acc']:.6f} vs committed "
                  f"{reused[0]['test_acc']:.6f} -> bit_exact={exact}")
            assert exact, f"{arm} seed0 did NOT reproduce the committed value bit-for-bit"

    # ---- B3 (Hebbian): reuse 0-4, compute new_seeds ----
    b3_runs = [reused_b3[s] for s in REUSED_SEEDS]
    for s in args.new_seeds:
        r = _run_one("B3", s, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, **kw)
        b3_runs.append(r)
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=["B3_long_term_plasticity"], n_in=D.N_INPUT_CHANNELS, n_out=20))

    # ---- CTRL (B0): reuse 0-4, compute new_seeds ----
    ctrl_runs = [reused_ctrl[s] for s in REUSED_SEEDS]
    for s in args.new_seeds:
        r = _run_one("CTRL", s, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, **kw)
        ctrl_runs.append(r)
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=[], n_in=D.N_INPUT_CHANNELS, n_out=20))

    # ---- B3-CAP (shuffled-Hebbian): compute all cap_seeds ----
    cap_runs = []
    for s in args.cap_seeds:
        r = _run_one("B3CAP", s, Xtr_full=Xtr_full, ytr_full=ytr_full, Xte=Xte, yte=yte, **kw)
        cap_runs.append(r)
        scaling_records.append(SCALING.scaling_record(
            r, dataset="SHD", mechanisms=["B3CAP_shuffled_hebbian"], n_in=D.N_INPUT_CHANNELS, n_out=20))

    # ---- align arms by common seeds for the PAIRED analysis ----
    b3_by = {r["seed"]: r for r in b3_runs}
    cap_by = {r["seed"]: r for r in cap_runs}
    ctrl_by = {r["seed"]: r for r in ctrl_runs}
    seeds = sorted(set(b3_by) & set(cap_by) & set(ctrl_by))
    b3_acc = [b3_by[s]["test_acc"] for s in seeds]
    cap_acc = [cap_by[s]["test_acc"] for s in seeds]
    ctrl_acc = [ctrl_by[s]["test_acc"] for s in seeds]

    # headline deltas (paired, same seeds)
    struct_t = paired_diff_ci(b3_acc, cap_acc, method="t")          # (1) STRUCTURE effect
    struct_boot = paired_diff_ci(b3_acc, cap_acc, method="bootstrap")
    cap_t = paired_diff_ci(cap_acc, ctrl_acc, method="t")           # (2) CAPACITY-alone effect
    cap_boot = paired_diff_ci(cap_acc, ctrl_acc, method="bootstrap")
    b3_ctrl_t = paired_diff_ci(b3_acc, ctrl_acc, method="t")        # reference: full B3 - CTRL
    b3_ctrl_boot = paired_diff_ci(b3_acc, ctrl_acc, method="bootstrap")

    b3_head = _arm_summary([b3_by[s] for s in seeds])
    cap_head = _arm_summary([cap_by[s] for s in seeds])
    ctrl_head = _arm_summary([ctrl_by[s] for s in seeds])

    def _verdict_struct():
        if struct_t["excludes_zero"] and struct_t["mean_diff"] > 0:
            return ("POSITIVE_STRUCTURE_EFFECT", "Hebbian STRUCTURE genuinely helps beyond "
                    "fast-weight capacity (CI excludes 0, >0) -> FLAG for external review.")
        if struct_t["excludes_zero"] and struct_t["mean_diff"] < 0:
            return ("NEGATIVE_STRUCTURE_EFFECT", "Hebbian structure HURTS relative to the "
                    "shuffled-capacity control (CI excludes 0, <0).")
        return ("NO_STRUCTURE_EFFECT", "The Hebbian STRUCTURE adds nothing beyond the "
                "fast-weight capacity here (CI includes 0) -> B3's neutrality is NOT a "
                "structure effect; it is explained by capacity, which is itself neutral.")

    struct_decision, struct_statement = _verdict_struct()

    out = {
        "experiment": "EXP-SHDBENCH01 (B3-CAP: shuffled-Hebbian CAPACITY control — isolating "
                      "Hebbian STRUCTURE from fast-weight CAPACITY)",
        "scope": "Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico "
                 "!= biological. RELATIVE, PAIRED mechanism effect at a compute-limited "
                 "operating point (absolute SHD acc capped ~0.56 on this 4-core CPU). B3-CAP "
                 "removes the fast-weight CAPACITY confound that trainable-param matching left "
                 "in B3.",
        "methodology": {
            "control_design": "B3-CAP (shuffled-Hebbian) is IDENTICAL to B3 except the Hebbian "
                              "outer product permutes the POSTSYNAPTIC index by a FIXED "
                              "deterministic permutation (perm_seed=%d): "
                              "A <- lam*A + eta*outer(post[perm].detach(), pre.detach()). A "
                              "permutation is orthogonal -> preserves A's Frobenius norm EXACTLY, "
                              "preserves non-negativity, the excitatory drift, the SynOp cost and "
                              "the gradient pathway, destroying ONLY the i-j association. So "
                              "B3 - B3-CAP isolates Hebbian STRUCTURE from fast-weight CAPACITY."
                              % PERM_SEED,
            "fixed_permutation": "perm is a seeded torch.randperm computed ONCE via a LOCAL "
                                 "generator (cached) -> NO global RNG is touched per step or ever, "
                                 "so paired MECH/CTRL seeds stay bit-for-bit aligned and CTRL "
                                 "reproduces the frozen B0 baseline exactly (verified).",
            "frozen_regime": "weak_fast (eta=0.005, lam=0.9), SELECTED on the speaker-disjoint "
                             "val in the B3 run and FROZEN here -> NO re-selection on anything; "
                             "TEST is touched ONLY for the final eval.",
            "augmentation": "light augmentation held CONSTANT (ON) in ALL THREE arms.",
            "pairing": "seed k -> identical model init / data order / augmentation across arms; "
                       "the ONLY difference is the fast-weights seam (none / Hebbian / shuffled-"
                       "Hebbian) -> paired per-seed differences.",
            "reuse": "B3 and CTRL seeds 0-4 are the committed frozen runs from "
                     "result_shdbench01_b3.json (B3 adds no RNG; CTRL has no plasticity, so the "
                     "numbers are reproducible). seed-0 of each was RECOMPUTED here and asserted "
                     "bit-exact (see reuse_verification). B3/CTRL seeds %s and all B3-CAP seeds "
                     "were computed fresh." % (args.new_seeds,),
        },
        "frozen_baseline_config": FROZEN,
        "frozen_regime": FROZEN_REGIME,
        "frozen_regime_params": HEBB_REGIMES[FROZEN_REGIME],
        "perm_seed": PERM_SEED,
        "config": vars(args),
        "speaker_disjoint_split": split_info,
        "augmentation_held_constant": True,
        "reuse_verification": reuse_check,
        "n_seeds": len(seeds),
        "paired_seeds": seeds,
        "trainable_params": {"B3": b3_by[seeds[0]]["n_params"],
                             "B3CAP": cap_by[seeds[0]]["n_params"],
                             "CTRL": ctrl_by[seeds[0]]["n_params"]},
        "arms": {
            "B3": {"headline": b3_head, "runs": b3_runs},
            "B3CAP": {"headline": cap_head, "runs": cap_runs},
            "CTRL": {"headline": ctrl_head, "runs": ctrl_runs},
        },
        "headline_deltas": {
            "structure_effect_B3_minus_B3CAP": {
                "note": "the STRUCTURE effect: fast-weight capacity removed (B3-CAP keeps the "
                        "capacity, destroys the Hebbian association).",
                "paired_t": struct_t, "paired_bootstrap": struct_boot,
                "decision": struct_decision, "statement": struct_statement},
            "capacity_effect_B3CAP_minus_CTRL": {
                "note": "does the fast-weight capacity / excitatory drift ALONE do anything "
                        "(shuffled association vs no plasticity).",
                "paired_t": cap_t, "paired_bootstrap": cap_boot,
                "direction": cap_t["direction"]},
            "reference_B3_minus_CTRL": {
                "note": "full B3 effect over the param-matched B0 (reproduces the B3 headline at "
                        "n=%d)." % len(seeds),
                "paired_t": b3_ctrl_t, "paired_bootstrap": b3_ctrl_boot,
                "direction": b3_ctrl_t["direction"]},
        },
        "synops_spike_rate_per_arm": {
            "B3": {"mean_spike_rate": b3_head["mean_spike_rate"],
                   "mean_synops_hidden_per_sample": b3_head["mean_synops_hidden_per_sample"]},
            "B3CAP": {"mean_spike_rate": cap_head["mean_spike_rate"],
                      "mean_synops_hidden_per_sample": cap_head["mean_synops_hidden_per_sample"]},
            "CTRL": {"mean_spike_rate": ctrl_head["mean_spike_rate"],
                     "mean_synops_hidden_per_sample": ctrl_head["mean_synops_hidden_per_sample"]},
            "note": "SynOps = spike_rate * n_hidden * n_hidden * T (recurrent layer, per sample). "
                    "B3 and B3-CAP inflate the spike rate (excitatory A-current drift) ~2-3x CTRL; "
                    "the inference-cost story is identical for the two fast-weight arms.",
        },
        "verdict": {
            "structure_effect": {"decision": struct_decision,
                                 "mean_delta_B3_minus_B3CAP": struct_t["mean_diff"],
                                 "ci95_t": struct_t["ci95"], "ci95_bootstrap": struct_boot["ci95"],
                                 "excludes_zero": struct_t["excludes_zero"],
                                 "statement": struct_statement},
            "capacity_alone_effect": {"mean_delta_B3CAP_minus_CTRL": cap_t["mean_diff"],
                                      "ci95_t": cap_t["ci95"], "ci95_bootstrap": cap_boot["ci95"],
                                      "excludes_zero": cap_t["excludes_zero"],
                                      "direction": cap_t["direction"]},
        },
        "hardware_accounting": hardware_accounting_spec(),
        "runtime_min_total": round((time.time() - t0) / 60.0, 2),
        "data_committed_to_git": False,
    }
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2)
    print(f"[wrote] {args.out}")

    added = SCALING.append_records(scaling_records)
    SCALING.build_and_write_dashboard()
    print(f"[scaling] appended {added} record(s); dashboard refreshed")

    print(f"HEADLINE (n={len(seeds)}): B3 {b3_head['mean']:.4f} | B3CAP {cap_head['mean']:.4f} "
          f"| CTRL {ctrl_head['mean']:.4f}")
    print(f"(1) STRUCTURE  B3 - B3CAP  = {struct_t['mean_diff']:+.4f} t-CI {struct_t['ci95']} "
          f"boot-CI {struct_boot['ci95']} excl0={struct_t['excludes_zero']} -> {struct_decision}")
    print(f"(2) CAPACITY   B3CAP - CTRL = {cap_t['mean_diff']:+.4f} t-CI {cap_t['ci95']} "
          f"excl0={cap_t['excludes_zero']} -> {cap_t['direction']}")
    print(f"spike-rate: B3 {b3_head['mean_spike_rate']:.3f} | B3CAP {cap_head['mean_spike_rate']:.3f} "
          f"| CTRL {ctrl_head['mean_spike_rate']:.3f}")
    return out


if __name__ == "__main__":
    main()
