"""EXP-WORM / B1 DESIGN-VALIDATION (ON-6) — PART 1: FULL POWER / SIZING GRID for the DECIDABLE
CORE (H-weights vs H-more).

!!! SYNTHETIC design-validation only. NOT biological evidence. Launches no biological experiment.

ON-1 established that H-weights vs H-more is the part of the B1 factorial that IS identifiable
(1.00/1.00 recovery in the favourable regime), while H-model is confounded. Before the owner funds
B1, they need the concrete SIZE of a decidable experiment: how many "animals" (sources/conditions)
and how large an effect (the second measured property's contribution) are needed for RELIABLE
(>=0.9) recovery of the H-weights-vs-H-more distinction.

The discriminator for this pair is the SYNERGY run (does adding the REAL second property beat a
DOF-matched shuffled one?). Its power is driven by:
  * N      = sample size  (n_sources -> held partition the paired bootstrap scores over),
  * effect = `baseline_amp` (the magnitude of the 2nd property B, the H-more discriminator), and
  * noise  = observation-noise sd.
`signal` (overall weight-field scale) and `kappa` do not gate this pair (kappa==0 for both worlds);
they are held fixed here. We sweep N x effect (grid A) and N x noise (grid B) at fixed other knobs,
with many seeds for tight Wilson CIs, and read off the minimum-N and minimum-detectable-effect
(MDE) contours at the 0.9 reliability bar.

Run:  .../venv-eworm/bin/python b1_identifiability/sizing.py [--quick]
"""
from __future__ import annotations

import os
import sys

# Deterministic reproducibility (see rescue.py): when run AS A SCRIPT, pin PYTHONHASHSEED so
# make_world's hash(hypothesis) RNG seed is stable across processes. Gated on __main__ so import
# never re-execs.
if __name__ == "__main__" and os.environ.get("PYTHONHASHSEED") != "0":
    os.environ["PYTHONHASHSEED"] = "0"
    os.execv(sys.executable, [sys.executable, *sys.argv])

import json
import math
import time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))
sys.path.insert(0, HERE)

import _bootstrap  # noqa: F401
import study
import worlds as W

PAIR = ("H-weights", "H-more")


def _n_held(n_sources: int) -> int:
    """Held partition grows with sample size (so 'more animals' tightens the held endpoint)."""
    return max(5, round(n_sources * 0.34))


def wilson(k: int, n: int, z: float = 1.96):
    """Wilson 95% CI for a binomial proportion (robust at the 0/ n and n/n edges)."""
    if n == 0:
        return (None, None, None)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (round(p, 4), round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4))


def run_grid(seeds, k, n_grid, effect_grid, noise_grid, fixed, label):
    """Full-crossed (N x effect x noise) recovery for BOTH worlds in the pair. Each seed's two
    worlds are classified ONCE and reused for the per-hypothesis and joint tallies. Returns a
    list of per-cell records. `fixed` supplies signal/kappa (inert for this pair)."""
    recs = []
    t0 = time.time()
    total = len(n_grid) * len(effect_grid) * len(noise_grid)
    done = 0
    for noise in noise_grid:
        for eff in effect_grid:
            for N in n_grid:
                cfg = dict(n_sources=N, n_held=_n_held(N), noise=noise,
                           baseline_amp=eff, **fixed)
                hits = {t: 0 for t in PAIR}
                joint = 0
                for s in seeds:
                    preds = {}
                    for t in PAIR:
                        p, *_ = study.run_world(t, s, k=k, **cfg)
                        preds[t] = p
                        hits[t] += int(p == t)
                    joint += int(preds["H-weights"] == "H-weights"
                                 and preds["H-more"] == "H-more")
                per = {}
                for t in PAIR:
                    pp, lo, hi = wilson(hits[t], len(seeds))
                    per[t] = dict(correct=hits[t], n=len(seeds), acc=pp, ci=[lo, hi])
                jp, jlo, jhi = wilson(joint, len(seeds))
                recs.append(dict(grid=label, N=N, n_held=_n_held(N), effect=eff, noise=noise,
                                 per_hypothesis=per,
                                 joint=dict(correct=joint, n=len(seeds), acc=jp, ci=[jlo, jhi])))
                done += 1
                print(f"  [{label} {done}/{total}] N={N} eff={eff} noise={noise} "
                      f"Hw={per['H-weights']['acc']} Hm={per['H-more']['acc']} "
                      f"joint={jp}  t={time.time()-t0:.0f}s", flush=True)
    return recs


def _min_n_for(recs, bar=0.9):
    """For each (effect,noise) read the smallest N whose joint recovery CI-lower-bound >= bar
    (a conservative 'reliably >=0.9' criterion), and also the point-estimate crossing."""
    out = {}
    by = defaultdict(dict)
    for r in recs:                      # dedupe overlapping (N,effect,noise) cells across grids
        by[(r["effect"], r["noise"])][r["N"]] = r
    for key, rowmap in by.items():
        rows = sorted(rowmap.values(), key=lambda r: r["N"])
        min_pt = next((r["N"] for r in rows if (r["joint"]["acc"] or 0) >= bar), None)
        min_cl = next((r["N"] for r in rows
                       if r["joint"]["ci"][0] is not None and r["joint"]["ci"][0] >= bar), None)
        out[f"effect={key[0]},noise={key[1]}"] = dict(min_N_point=min_pt, min_N_ci_lower=min_cl,
                                                      curve=[(r["N"], r["joint"]["acc"]) for r in rows])
    return out


def _mde_for(recs, bar=0.9):
    """For each (N,noise) read the smallest effect whose joint recovery CI-lower-bound >= bar."""
    out = {}
    by = defaultdict(list)
    for r in recs:
        by[(r["N"], r["noise"])].append(r)
    for key, rows in by.items():
        rows = sorted(rows, key=lambda r: r["effect"])
        mde_pt = next((r["effect"] for r in rows if (r["joint"]["acc"] or 0) >= bar), None)
        mde_cl = next((r["effect"] for r in rows
                       if r["joint"]["ci"][0] is not None and r["joint"]["ci"][0] >= bar), None)
        out[f"N={key[0]},noise={key[1]}"] = dict(MDE_point=mde_pt, MDE_ci_lower=mde_cl,
                                                 curve=[(r["effect"], r["joint"]["acc"]) for r in rows])
    return out


def main(quick=False):
    if quick:
        seeds = list(range(6)); K = 20
        n_grid = [15, 30, 60]; effect_grid = [0.25, 0.5, 1.0]; noise_grid = [0.15]
    else:
        seeds = list(range(40)); K = 40
        n_grid = [12, 18, 24, 36, 48, 72]
        effect_grid = [0.2, 0.35, 0.5, 0.75, 1.0]
        noise_grid = [0.15]                     # grid A: N x effect at low noise
    fixed = dict(signal=1.0, kappa=0.0)
    print(f"B1 SIZING grid A (N x effect): {len(n_grid)}x{len(effect_grid)} cells x "
          f"{len(seeds)} seeds, K={K}  (SYNTHETIC)", flush=True)
    gridA = run_grid(seeds, K, n_grid, effect_grid, noise_grid, fixed, "A")

    # grid B: N x noise at a fixed modest effect (stress the readout-noise axis)
    if quick:
        noiseB = [0.15, 0.35]; effB = [0.5]
    else:
        noiseB = [0.15, 0.35, 0.5]; effB = [0.5]
    print(f"B1 SIZING grid B (N x noise @ effect={effB[0]}): {len(n_grid)}x{len(noiseB)} cells",
          flush=True)
    gridB = run_grid(seeds, K, n_grid, effB, noiseB, fixed, "B")

    summary = dict(
        synthetic=True,
        note="SYNTHETIC power/sizing for the DECIDABLE CORE (H-weights vs H-more). NOT biology.",
        seeds=len(seeds), K=K, n_held_rule="max(5, round(0.34*N))",
        gridA=gridA, gridB=gridB,
        min_N_contour=_min_n_for(gridA + gridB, bar=0.9),
        MDE_contour=_mde_for(gridA, bar=0.9))

    outdir = os.path.join(HERE, "outputs"); os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "b1_sizing_summary.json")
    with open(path, "w") as f:
        json.dump(summary, f, indent=2, sort_keys=True)

    print("\n===== MINIMUM N for reliable (>=0.9, CI-lower) H-weights-vs-H-more recovery =====")
    for key, v in sorted(summary["min_N_contour"].items()):
        print(f"  {key:28s}: min_N(point)={v['min_N_point']}  min_N(CI-lower>=0.9)="
              f"{v['min_N_ci_lower']}   curve(N,acc)={v['curve']}")
    print("\n===== MDE (minimum 2nd-property effect) for >=0.9 recovery at each N (noise=0.15) =====")
    for key, v in sorted(summary["MDE_contour"].items()):
        print(f"  {key:22s}: MDE(point)={v['MDE_point']}  MDE(CI-lower)={v['MDE_ci_lower']}")
    print(f"\nwrote {path}")
    return summary


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
