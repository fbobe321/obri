"""EXP-WORM / B1 DESIGN-VALIDATION (ON-6) — PARTS 2 & 3.

!!! SYNTHETIC design-validation only. NOT biological evidence. Launches no biological experiment.

PART 2 — add H-observation as a 4th ground-truth world and quantify the 4-way confusion matrix
         {H-weights, H-more, H-model, H-observation} under the honest OBSERVABLE classifier.
         H-observation = the limit is the READOUT (a slow-indicator temporal integrator that
         bleeds past conditions into each measurement): the weight-driven signal is REAL and
         RELIABLE (high test-retest) but the discriminative part is integrated away before it is
         observed, so no measured property closes the gap.

PART 3 — implement + evaluate the three proposed H-model rescue fixes:
   (a) MEASURED absolute-ceiling anchor: an intra-"animal" noise ceiling (test-retest reliability
       from repeat measurements) so "gap closed" is MEASURED, not an assumed tau. A property-set
       closes the gap iff its held corr reaches beta * (measured ceiling).
   (b) MODEL-CLASS-EXPANSION arm: fit a strictly larger mechanism family (one-hop + a saturating
       second-hop + baseline) train-only; the gap is model-structural (H-model) iff a measured
       property does NOT close it but the richer model DOES; it is observation-limited
       (H-observation) iff even the richer model cannot reach the reliable ceiling. (This arm
       deliberately spends EXTRA degrees of freedom — it is a separate test, not an equal-DOF
       factorial arm; that is its cost.)
   (c) explicit asymmetric power/MDE PRE-REGISTRATION: a null / gap-open verdict is only asserted
       if a pre-registered POSITIVE CONTROL (a gap-closing property at the same N/noise) would
       have been detected; otherwise the verdict is withheld as 'inconclusive(underpowered)'.

Run:  .../venv-eworm/bin/python b1_identifiability/rescue.py [--quick]
"""
from __future__ import annotations

import os
import sys

# Deterministic reproducibility: worlds.make_world seeds its RNG with hash(hypothesis), which
# Python randomises per-process unless PYTHONHASHSEED is fixed (an ON-1 property). When run AS A
# SCRIPT, re-exec once with a fixed hash seed so every run reproduces identical worlds + numbers.
# Gated on __main__ so importing this module (e.g. from the test runner) never re-execs. (We do
# not modify the reused worlds.py/study.py; this only pins the interpreter for our driver.)
if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable, *sys.argv])

import json
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
sys.path.insert(0, HERE)

import _bootstrap  # noqa: F401
from harness import ValidationHarness
import worlds as W

BETA = 0.9                      # "gap closed" = reach BETA * (measured reliability ceiling)
FOUR = W.HYPOTHESES_4


def _silent(*a, **k):
    pass


# --------------------------------------------------------------------------- #
# Per-world measurements the fixes need
# --------------------------------------------------------------------------- #
def noise_ceiling(world) -> float:
    """Fix (a): the intra-'animal' MEASURED ceiling = mean test-retest reliability over held
    sources (correlation between two independent-noise repeats of the same condition). This is
    the achievable-correlation ceiling the real experiment CAN supply (unlike ON-1's assumed
    tau). Requires make_world(..., n_repeats>=2)."""
    cs = [W._corr(world.Y_rep[s][0], world.Y_rep[s][1]) for s in world.held_ids]
    return float(np.mean(cs)) if cs else float("nan")


def expansion_held_corr(world) -> float:
    """Fix (b): held correlation of a MODEL-CLASS-EXPANSION fit. The richer family adds a
    saturating SECOND-HOP regressor (outside the one-hop-linear set) plus the baseline, fit
    train-only (3 free coefficients -> strictly more DOF than the factorial's 1). It can express
    the H-model structural deficiency; it still cannot express the H-observation readout
    transform (cross-condition temporal bleed), which depends on OTHER conditions' stimuli it is
    never given."""
    M = world.A_anat * world.W_meas
    b = world.b_meas
    F, T = [], []
    for sid in world.train_ids:
        f1, f2 = W.second_hop_basis(M, world.X[sid])
        F.append(np.column_stack([f1, f2, b]))
        T.append(world.Y[sid])
    coef, *_ = np.linalg.lstsq(np.vstack(F), np.concatenate(T), rcond=None)
    cs = []
    for sid in world.held_ids:
        f1, f2 = W.second_hop_basis(M, world.X[sid])
        pred = coef[0] * f1 + coef[1] * f2 + coef[2] * b
        cs.append(W._corr(pred, world.Y[sid]))
    return float(np.mean(cs))


def run_world4(truth, seed, k=40, **world_kw):
    """Plant a world (any of the 4 truths), run the four-run factorial through the leakage-safe
    harness, and additionally measure the fix-(a) ceiling and fix-(b) expansion. Returns a dict."""
    world = W.make_world(truth, seed=seed, n_repeats=2, **world_kw)
    runs = W.build_factorial(world, k=k)
    go, abss = {}, {}
    for r in runs:
        rec = ValidationHarness(r["manifest"], r["obs"], log=_silent).run(r["arms"], r["nulls"])
        go[r["name"]] = rec.decision.startswith("GO")
        abss[r["name"]] = rec.benchmark.primary.model.value
    return dict(truth=truth, go=go, absAB=abss["AB"], c_star=noise_ceiling(world),
                exp_corr=expansion_held_corr(world), meta=world.meta)


# --------------------------------------------------------------------------- #
# Classifiers: observable (honest) + the three fixes
# --------------------------------------------------------------------------- #
def classify_observable(go) -> str:
    """ON-1's honest classifier — reads ONLY the four GO flags. It can never OUTPUT
    'H-observation': the readout limit is invisible to the matched-control factorial."""
    return W.classify(go)


def classify_fix_a(go, absAB, c_star, beta=BETA) -> str:
    """Fix (a): add the MEASURED gap-closed criterion. Separates gap-closed {H-weights, H-more}
    from gap-open, but a single gap-open bucket still cannot say WHY (model vs observable)."""
    helps = go["A"] or go["B"] or go["AB"]
    closed = absAB >= beta * c_star
    if closed:
        if go["AB"] and go["SYN"]:
            return "H-more"
        if (go["A"] or go["AB"]) and not go["SYN"]:
            return "H-weights"
        return "ambiguous"
    return "gap-open(H-model|H-observation)"      # helps-or-not, but the gap is NOT closed


def classify_fix_b(go, absAB, c_star, exp_corr, beta=BETA) -> str:
    """Fix (a)+(b): the MEASURED ceiling tells gap-closed from gap-open; the MODEL-EXPANSION arm
    then splits gap-open into H-model (a richer MODEL closes it) vs H-observation (even the richer
    model cannot reach the reliable ceiling -> the limit is the observable)."""
    closed_ab = absAB >= beta * c_star
    if closed_ab:
        if go["AB"] and go["SYN"]:
            return "H-more"
        if (go["A"] or go["AB"]) and not go["SYN"]:
            return "H-weights"
        return "ambiguous"
    return "H-model" if (exp_corr >= beta * c_star) else "H-observation"


def positive_control_power(N, noise, seeds, k, beta=BETA, bar=0.9, **fixed):
    """Fix (c): pre-registered POSITIVE CONTROL. Estimate the fraction of H-weights worlds at this
    (N, noise) whose +AB actually closes the measured ceiling AND beats its matched null. If this
    is below `bar`, the design is UNDERPOWERED to detect a gap-closing property, so a null /
    gap-open verdict must be withheld rather than asserted as H-model."""
    ok = 0
    nh = max(4, round(N * 0.34))
    for s in seeds:
        r = run_world4("H-weights", s, k=k, n_sources=N, n_held=nh, noise=noise, **fixed)
        ok += int(r["go"]["A"] and (r["absAB"] >= beta * r["c_star"]))
    frac = ok / len(seeds)
    return dict(detect_frac=round(frac, 3), adequately_powered=bool(frac >= bar))


def classify_fix_c(observable_verdict, adequately_powered) -> str:
    """Fix (c): gate the OBSERVABLE classifier's NULL ('H-model') output on pre-registered power.
    A null is only asserted if a pre-registered positive control would have been detected;
    otherwise it is withheld as 'inconclusive(underpowered)'. This isolates fix (c)'s marginal
    value: it protects ONLY against a false H-model coming from LOW POWER (the 'nothing helps'
    null). It CANNOT touch the high-power structural confound (where the factorial confidently
    says 'a property helps' -> H-weights), so by itself it does NOT restore H-model identifiability."""
    if observable_verdict == "H-model" and not adequately_powered:
        return "inconclusive(underpowered)"
    return observable_verdict


# --------------------------------------------------------------------------- #
# Driver: 4-way confusion for observable / fix(a) / fix(b)
# --------------------------------------------------------------------------- #
def confusion_grid(seeds, grid, k=40):
    """grid: list of (truth, world_kw) scenario cells. Returns confusion matrices for each of the
    three classifiers plus per-cell diagnostics (ceiling, +AB, expansion)."""
    conf = {name: defaultdict(lambda: defaultdict(int))
            for name in ("observable", "fix_a", "fix_b")}
    diag = []
    t0 = time.time()
    done = 0
    total = len(grid) * len(seeds)
    for truth, kw in grid:
        rows = []
        for s in seeds:
            r = run_world4(truth, s, k=k, **kw)
            vo = classify_observable(r["go"])
            va = classify_fix_a(r["go"], r["absAB"], r["c_star"])
            vb = classify_fix_b(r["go"], r["absAB"], r["c_star"], r["exp_corr"])
            conf["observable"][truth][vo] += 1
            conf["fix_a"][truth][va] += 1
            conf["fix_b"][truth][vb] += 1
            rows.append(r)
            done += 1
        diag.append(dict(truth=truth, kw=kw,
                         c_star=round(float(np.mean([x["c_star"] for x in rows])), 3),
                         absAB=round(float(np.mean([x["absAB"] for x in rows])), 3),
                         exp_corr=round(float(np.mean([x["exp_corr"] for x in rows])), 3)))
        print(f"  [{done}/{total}] {truth} {kw} t={time.time()-t0:.0f}s", flush=True)
    # jsonify
    out = {}
    for name, c in conf.items():
        out[name] = {t: dict(v) for t, v in c.items()}
    return out, diag


def _recovery(conf):
    """Per-truth recovery = fraction landing on the CORRECT label. For fix_a, H-model and
    H-observation 'correct' = the merged gap-open bucket (fix_a cannot separate them)."""
    per = {}
    for truth, preds in conf.items():
        n = sum(preds.values())
        if truth in ("H-model", "H-observation") and any(k.startswith("gap-open") for k in preds):
            correct = sum(v for k, v in preds.items() if k.startswith("gap-open"))
        else:
            correct = preds.get(truth, 0)
        per[truth] = dict(n=n, correct=correct, acc=round(correct / n, 3) if n else None,
                          preds=preds)
    return per


def main(quick=False):
    seeds = list(range(4 if quick else 12))
    K = 20 if quick else 40
    FAV = dict(signal=1.0, n_sources=60, noise=0.15)
    # 4-way scenario grid: H-model across structural dominance kappa; H-observation across
    # readout-integration severity. (kappa inert for the first two; obs_integration inert except
    # for H-observation.)
    if quick:
        grid = [("H-weights", {**FAV, "kappa": 2.0}),
                ("H-more", {**FAV, "kappa": 2.0, "baseline_amp": 1.0}),
                ("H-model", {**FAV, "kappa": 2.0}),
                ("H-observation", {**FAV, "obs_integration": 6})]
    else:
        grid = [("H-weights", {**FAV, "kappa": 2.0}),
                ("H-more", {**FAV, "kappa": 2.0, "baseline_amp": 1.0})]
        grid += [("H-model", {**FAV, "kappa": kp}) for kp in (0.5, 1.0, 2.0, 4.0)]
        grid += [("H-observation", {**FAV, "obs_integration": m}) for m in (2, 4, 6, 10)]

    print(f"B1 4-WAY confusion + fix evaluation: {len(grid)} cells x {len(seeds)} seeds, K={K} "
          f"(SYNTHETIC)", flush=True)
    conf, diag = confusion_grid(seeds, grid, k=K)

    rec = {name: _recovery(conf[name]) for name in conf}

    # ---- fix (c) demo: well-powered vs underpowered design ----
    print("\n  [fix-c demo] estimating pre-registered positive-control power ...", flush=True)
    dseeds = list(range(4 if quick else 10))
    wellcfg = dict(N=60, noise=0.15, signal=1.0, kappa=2.0)
    undercfg = dict(N=12, noise=3.0, signal=0.3, kappa=2.0)
    well = positive_control_power(wellcfg["N"], wellcfg["noise"], dseeds, K,
                                  signal=wellcfg["signal"], kappa=wellcfg["kappa"])
    under = positive_control_power(undercfg["N"], undercfg["noise"], dseeds, K,
                                   signal=undercfg["signal"], kappa=undercfg["kappa"])
    # a TRUE H-weights world in the underpowered regime: does the observable spuriously say the
    # null bucket (H-model), and does fix (c) correctly withhold it?
    demo_rows = []
    for truth in ("H-weights", "H-model"):
        for label, cfg, power in (("well-powered", wellcfg, well),
                                  ("underpowered", undercfg, under)):
            vos, vcs = [], []
            nh = max(4, round(cfg["N"] * 0.34))
            for s in dseeds:
                r = run_world4(truth, s, k=K, n_sources=cfg["N"], n_held=nh, noise=cfg["noise"],
                               signal=cfg["signal"], kappa=cfg["kappa"])
                vo = classify_observable(r["go"])
                vc = classify_fix_c(vo, power["adequately_powered"])
                vos.append(vo); vcs.append(vc)
            demo_rows.append(dict(truth=truth, regime=label, power=power,
                                  observable=dict(_tally(vos)), fix_c=dict(_tally(vcs))))

    summary = dict(synthetic=True, beta=BETA, seeds=len(seeds), K=K,
                   note="SYNTHETIC 4-way confusion + 3-fix evaluation. NOT biological evidence.",
                   confusion=conf, recovery=rec, diagnostics=diag,
                   fix_c_demo=dict(well_powered=well, underpowered=under, rows=demo_rows))

    outdir = os.path.join(HERE, "outputs"); os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "b1_rescue_summary.json")
    with open(path, "w") as f:
        json.dump(summary, f, indent=2, sort_keys=True)

    # ---- report ----
    print("\n===== PART 2: 4-WAY CONFUSION — OBSERVABLE classifier (what the experiment sees) =====")
    _print_conf(conf["observable"], rec["observable"])
    print("\n===== PART 3 fix (a): MEASURED noise-ceiling anchor =====")
    _print_conf(conf["fix_a"], rec["fix_a"])
    print("\n===== PART 3 fix (a)+(b): + MODEL-CLASS-EXPANSION arm =====")
    _print_conf(conf["fix_b"], rec["fix_b"])
    print("\n===== PART 3 fix (c): asymmetric power/MDE pre-registration (demo) =====")
    print(f"  positive-control power  well-powered(N={wellcfg['N']},noise={wellcfg['noise']})={well}"
          f"   underpowered(N={undercfg['N']},noise={undercfg['noise']},signal={undercfg['signal']})"
          f"={under}")
    for d in demo_rows:
        print(f"  true={d['truth']:9s} {d['regime']:12s} observable={d['observable']}  "
              f"fix_c={d['fix_c']}")
    print(f"\nwrote {path}")
    return summary


def _tally(xs):
    t = defaultdict(int)
    for x in xs:
        t[x] += 1
    return t


def _print_conf(conf, rec):
    for truth in FOUR:
        if truth in conf:
            print(f"  true {truth:14s} acc={rec[truth]['acc']}  -> {dict(conf[truth])}")


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
