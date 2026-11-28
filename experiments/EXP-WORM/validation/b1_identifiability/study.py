"""EXP-WORM / B1 IDENTIFIABILITY STUDY — the recovery sweep + report.

Runs the four-run factorial (worlds.build_factorial) through the leakage-safe ValidationHarness
on a SMALL grid of planted worlds, applies the observable classifier, and measures how often the
factorial RECOVERS the hypothesis that actually generated the data. Reports per-cell recovery,
the confusion matrix, and the signal / sample-size thresholds at which recovery becomes reliable.

!!! SYNTHETIC design-validation only. NOT biological evidence. Launches no biological experiment.

Run:  experiments/EXP-WORM/external/venv-eworm/bin/python \
          validation/b1_identifiability/study.py [--quick]
"""
from __future__ import annotations

import json
import os
import sys
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
sys.path.insert(0, HERE)

import _bootstrap  # noqa: F401
from harness import ValidationHarness
import worlds as W


def _silent(*a, **k):
    pass


def run_world(hypothesis, seed, k=40, review_hook=None, **world_kw):
    """Plant one world, run all four harness runs, return (predicted_label, go, deltas, abs, meta).
    `abs` = each arm's ABSOLUTE held correlation (for the ceiling-referenced classifier variant)."""
    world = W.make_world(hypothesis, seed=seed, **world_kw)
    runs = W.build_factorial(world, k=k)
    go, deltas, abss = {}, {}, {}
    for r in runs:
        h = ValidationHarness(r["manifest"], r["obs"], review_hook=review_hook, log=_silent)
        rec = h.run(r["arms"], r["nulls"])
        # a "GO" (held delta>0, CI excludes 0, beats MATCHED decisive null) == property helps
        go[r["name"]] = rec.decision.startswith("GO")
        deltas[r["name"]] = rec.benchmark.primary.delta_mean
        abss[r["name"] + ":model"] = rec.benchmark.primary.model.value
        abss[r["name"] + ":base"] = rec.benchmark.primary.baseline.value
    # anatomy absolute (gap floor) and +AB absolute (does the gap actually CLOSE?)
    abss["anatomy"] = abss["AB:base"]
    abss["AB"] = abss["AB:model"]
    return W.classify(go), go, deltas, abss, world.meta


# --------------------------------------------------------------------------- #
# Sweep
# --------------------------------------------------------------------------- #
def classify_ceiling(go, abss, tau=0.8):
    """Ceiling-referenced VARIANT classifier. The observable classifier (worlds.classify) cannot
    tell H-model from H-weights because true weights beat their shuffle even through an
    unmodellable structural transform. This variant adds an ABSOLUTE 'gap actually closed'
    criterion: +AB must reach held correlation >= tau. Its cost (the honest caveat) is that tau
    is a ceiling ASSUMPTION not available from the real data. H-model = a property helps but the
    gap does NOT close."""
    helpsAB = go["AB"]
    closed = abss.get("AB", 0.0) >= tau
    if not helpsAB and not go["A"] and not go["B"]:
        return "H-model"
    if not closed:
        return "H-model"          # helps but gap not closed -> structural residual
    if helpsAB and go["SYN"]:
        return "H-more"
    if (go["A"] or helpsAB) and not go["SYN"]:
        return "H-weights"
    return "ambiguous"


def sweep(seeds, grid, k=40, tau=0.8):
    """grid = list of dicts of world kwargs (noise/signal/n_sources/kappa/...). For every
    (hypothesis, grid-cell, seed) run the factorial and tally recovery under BOTH the observable
    classifier and the ceiling-referenced variant."""
    results = []
    confusion = defaultdict(lambda: defaultdict(int))        # observable: true -> predicted
    confusion_c = defaultdict(lambda: defaultdict(int))      # ceiling variant
    cell = defaultdict(lambda: defaultdict(int))             # (cell_key, true) -> predicted -> n
    t0 = time.time()
    total = len(W.HYPOTHESES) * len(grid) * len(seeds)
    done = 0
    for cfg in grid:
        ckey = json.dumps(cfg, sort_keys=True)
        for truth in W.HYPOTHESES:
            for s in seeds:
                pred, go, deltas, abss, meta = run_world(truth, s, k=k, **cfg)
                pred_c = classify_ceiling(go, abss, tau=tau)
                confusion[truth][pred] += 1
                confusion_c[truth][pred_c] += 1
                cell[(ckey, truth)][pred] += 1
                results.append(dict(truth=truth, pred=pred, pred_ceiling=pred_c, seed=s, cfg=cfg,
                                    go=go, deltas=deltas, abs=abss,
                                    correct=bool(pred == truth)))
                done += 1
        print(f"  [{done}/{total}] cell={cfg} elapsed={time.time()-t0:.1f}s", flush=True)
    return dict(results=results, confusion={k: dict(v) for k, v in confusion.items()},
                confusion_ceiling={k: dict(v) for k, v in confusion_c.items()},
                cell={k: dict(v) for k, v in cell.items()}, wall_s=time.time() - t0, tau=tau)


def _acc(confusion):
    per = {}
    for truth, preds in confusion.items():
        n = sum(preds.values())
        per[truth] = dict(n=n, correct=preds.get(truth, 0),
                          acc=round(preds.get(truth, 0) / n, 3) if n else None,
                          preds=preds)
    allc = sum(p.get(t, 0) for t, p in confusion.items())
    alln = sum(sum(p.values()) for p in confusion.values())
    return per, (round(allc / alln, 3) if alln else None)


def main(quick=False):
    # --- small, BOUNDED scenario grid (no unbounded sweeps) ---
    if quick:
        seeds = list(range(4)); K = 20
        grid = [dict(noise=0.15, signal=1.0, n_sources=60, kappa=2.0),
                dict(noise=0.15, signal=0.3, n_sources=60, kappa=2.0)]
    else:
        seeds = list(range(12)); K = 40
        grid = [
            # baseline favourable regime
            dict(noise=0.15, signal=1.0, n_sources=60, kappa=2.0),
            # weaker discriminating signal (power stress on H-weights/H-more)
            dict(noise=0.15, signal=0.5, n_sources=60, kappa=2.0),
            dict(noise=0.15, signal=0.3, n_sources=60, kappa=2.0),
            # smaller sample (power stress)
            dict(noise=0.15, signal=1.0, n_sources=30, kappa=2.0),
            dict(noise=0.15, signal=1.0, n_sources=90, kappa=2.0),
            # higher observation noise
            dict(noise=0.35, signal=1.0, n_sources=60, kappa=2.0),
            # H-model structural dominance sweep (kappa): can H-model be told from H-weights?
            dict(noise=0.15, signal=1.0, n_sources=60, kappa=0.5),
            dict(noise=0.15, signal=1.0, n_sources=60, kappa=1.0),
            dict(noise=0.15, signal=1.0, n_sources=60, kappa=4.0),
        ]
    print(f"B1 identifiability sweep: {len(W.HYPOTHESES)} hyps x {len(grid)} cells x "
          f"{len(seeds)} seeds x 4 runs x K={K} nulls  (SYNTHETIC)", flush=True)
    out = sweep(seeds, grid, k=K)
    per, overall = _acc(out["confusion"])
    per_c, overall_c = _acc(out["confusion_ceiling"])

    # per-cell recovery for the threshold read-out
    cell_acc = {}
    for (ckey, truth), preds in out["cell"].items():
        n = sum(preds.values())
        cell_acc.setdefault(ckey, {})[truth] = dict(
            acc=round(preds.get(truth, 0) / n, 3) if n else None, preds=preds, n=n)

    summary = dict(synthetic=True,
                   observable_classifier=dict(overall_recovery=overall, per_hypothesis=per,
                                              confusion=out["confusion"]),
                   ceiling_classifier=dict(tau=out["tau"], overall_recovery=overall_c,
                                           per_hypothesis=per_c,
                                           confusion=out["confusion_ceiling"]),
                   cell_recovery=cell_acc, wall_s=round(out["wall_s"], 1),
                   note="SYNTHETIC design-validation of the B1 factorial. NOT biological evidence.")

    outdir = os.path.join(HERE, "outputs")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "b1_identifiability_summary.json")
    with open(path, "w") as f:
        json.dump(summary, f, indent=2, sort_keys=True)

    print("\n======= RECOVERY: OBSERVABLE classifier (delta-vs-matched-control only) =======")
    print(f"overall recovery accuracy = {overall}   (chance ~0.33)")
    for t in W.HYPOTHESES:
        print(f"  {t:10s}: acc={per[t]['acc']}  preds={per[t]['preds']}")
    print("\n======= RECOVERY: CEILING-REFERENCED variant (adds absolute gap-closed tau) =======")
    print(f"tau={out['tau']}  overall recovery accuracy = {overall_c}")
    for t in W.HYPOTHESES:
        print(f"  {t:10s}: acc={per_c[t]['acc']}  preds={per_c[t]['preds']}")
    print(f"\nwall={out['wall_s']:.1f}s  wrote {path}")
    return summary


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
