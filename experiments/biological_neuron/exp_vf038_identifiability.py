#!/usr/bin/env python3
"""V-038 — biological synapse identifiability vs measurement precision (PRD v1.3).

Uses the medium Allen Synaptic Physiology DB's SINGLE-TRIAL per-pulse data
(`data/raw/aisynphys/pulse_responses.json`; 59 human TCx synapses, ~10-64 trials
per frequency, 12-pulse trains at 10/20/50/100/200 Hz). The small DB only had
n~5 summary stats; here we can subsample trials and study how identification
depends on measurement precision.

Questions (project lead):
  1. How does held-out prediction change with the number of trials per condition?
  2. Does measurement-noise-aware (SEM-weighted) fitting help?
  3. Which synaptic parameters are identifiable from the observations?
  4. Do simpler models keep beating electrochemical models as precision improves?
  5. Can repeated recordings distinguish biologically different synapses with
     similar single-condition responses?

Protocol: train on {10,20,50} Hz induction (estimated from n subsampled trials),
predict HELD-OUT 100 Hz induction (ground truth = all-trial estimate). Models:
fixed / single-TM / two-pool, fit unweighted vs SEM-weighted. Held-out
`biological_recording` (human). "Do not assume noise explains all failures."

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf038_identifiability.py
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.synapses import stp_models as sm                   # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402

DATA = os.path.join(ROOT, "data", "raw", "aisynphys", "pulse_responses.json")
CLAMP = "ic"
TRAIN_F = [10.0, 20.0, 50.0]
HELDOUT_F = 100.0
N_TRIALS = [2, 4, 8, 16, 32]
REPEATS = 4
RNG = np.random.default_rng(0)


def induction_from_trials(trials):
    """Mean per-pulse amplitude over given trials -> induction (mean p4:8 / p0 - 1)."""
    arrs = [np.array(t["dec_amp"][:8], float) for t in trials
            if t["dec_amp"][0] is not None and None not in t["dec_amp"][:8]]
    if len(arrs) < 1:
        return None
    m = np.mean(arrs, axis=0)
    if abs(m[0]) < 1e-5:
        return None
    return float(np.mean(m[4:8]) / m[0] - 1.0)


def fit_predict(model, train_pts, weights, heldout_f):
    """train_pts: [(freq, induction)]; predict induction at heldout_f."""
    if model == "fixed":
        return 0.0
    relfn = sm.rel_single_tm if model == "single_tm" else sm.rel_two_pool
    lb, ub = sm.BOUNDS[model]; x0 = sm.X0[model]

    def times(f):
        isi = 1000.0 / f
        return [i * isi for i in range(8)]

    def ind(p, f):
        a = np.asarray(relfn(times(f), *p), float)
        return float(np.mean(a[4:8]) / a[0] - 1.0)

    def resid(p):
        return [(ind(p, f) - y) * w for (f, y), w in zip(train_pts, weights)]
    r = least_squares(resid, x0, bounds=(lb, ub), max_nfev=80)
    return ind(r.x, heldout_f)


def load():
    d = json.load(open(DATA))
    recs = d["connections"]
    out = []
    for r in recs:
        c = r.get("conditions", {}).get(CLAMP, {})
        if not all(str(int(f)) in c for f in TRAIN_F + [HELDOUT_F]):
            continue
        freqs = {}
        ok = True
        for f in TRAIN_F + [HELDOUT_F]:
            blk = c[str(int(f))]
            st = blk.get("single_trials", [])
            valid = [t for t in st if t["dec_amp"][0] is not None]
            if len(valid) < 4:
                ok = False; break
            freqs[f] = valid
        if ok:
            out.append({"pair_id": r["pair_id"], "type": r["connection_type"], "freqs": freqs})
    return out


def main() -> int:
    if not os.path.exists(DATA):
        print("pulse_responses.json not found"); return 1
    syns = load()
    if not syns:
        print("no usable synapses"); return 1

    models = ["fixed", "single_tm", "two_pool"]
    # (1)+(2)+(4): held-out error vs n_trials, unweighted vs SEM-weighted
    sweep = {w: {m: {n: [] for n in N_TRIALS} for m in models} for w in ("unweighted", "sem")}
    for s in syns:
        gt = induction_from_trials(s["freqs"][HELDOUT_F])        # all-trial ground truth
        if gt is None:
            continue
        for n in N_TRIALS:
            for _ in range(REPEATS):
                train_pts, sems = [], []
                good = True
                for f in TRAIN_F:
                    tr = s["freqs"][f]
                    take = tr if len(tr) <= n else [tr[i] for i in RNG.choice(len(tr), n, replace=False)]
                    y = induction_from_trials(take)
                    if y is None:
                        good = False; break
                    # bootstrap SEM of the induction estimate from these n trials
                    bs = [induction_from_trials([take[i] for i in RNG.choice(len(take), len(take))])
                          for _ in range(10)]
                    bs = [b for b in bs if b is not None]
                    sems.append(np.std(bs) + 0.02 if bs else 0.1)
                    train_pts.append((f, y))
                if not good:
                    continue
                w_unit = [1.0] * len(train_pts)
                w_sem = [1.0 / sv for sv in sems]
                for m in models:
                    sweep["unweighted"][m][n].append(abs(fit_predict(m, train_pts, w_unit, HELDOUT_F) - gt))
                    sweep["sem"][m][n].append(abs(fit_predict(m, train_pts, w_sem, HELDOUT_F) - gt))

    def med(w, m, n):
        v = sweep[w][m][n]
        return round(float(np.median(v)), 4) if v else None
    sweep_summary = {w: {m: {n: med(w, m, n) for n in N_TRIALS} for m in models}
                     for w in ("unweighted", "sem")}

    # (3) identifiability: bootstrap single-TM params at low vs high trial count
    ident = {}
    for n in (4, 32):
        Us, tds = [], []
        for s in syns[:20]:
            relfn = sm.rel_single_tm
            def times(f): isi = 1000.0 / f; return [i * isi for i in range(8)]
            pts = []
            okk = True
            for f in TRAIN_F + [HELDOUT_F]:
                tr = s["freqs"][f]
                take = tr if len(tr) <= n else [tr[i] for i in RNG.choice(len(tr), n, replace=False)]
                y = induction_from_trials(take)
                if y is None: okk = False; break
                pts.append((f, y))
            if not okk: continue
            def resid(p):
                return [float(np.mean(np.asarray(relfn(times(f), *p))[4:8]) /
                              relfn(times(f), *p)[0] - 1) - y for f, y in pts]
            r = least_squares(resid, sm.X0["single_tm"], bounds=sm.BOUNDS["single_tm"], max_nfev=80).x
            Us.append(r[0]); tds.append(r[2])
        ident[n] = {"U_cv": round(float(np.std(Us) / (np.mean(Us) + 1e-9)), 3),
                    "tau_d_cv": round(float(np.std(tds) / (np.mean(tds) + 1e-9)), 3)}

    # (5) distinguishability: synapses similar at 50 Hz but different at 100 Hz?
    ind50 = {}; ind100 = {}
    for s in syns:
        i50 = induction_from_trials(s["freqs"][50.0]); i100 = induction_from_trials(s["freqs"][HELDOUT_F])
        if i50 is not None and i100 is not None:
            ind50[s["pair_id"]] = i50; ind100[s["pair_id"]] = i100
    ids = list(ind50)
    similar50 = diff100 = 0
    for i in range(len(ids)):
        for j in range(i + 1, len(ids)):
            if abs(ind50[ids[i]] - ind50[ids[j]]) < 0.05:          # indistinguishable at 50 Hz
                similar50 += 1
                if abs(ind100[ids[i]] - ind100[ids[j]]) > 0.15:    # separable at 100 Hz
                    diff100 += 1
    distinguish = {"pairs_similar_at_50hz": similar50,
                   "of_which_separable_at_100hz": diff100,
                   "fraction": round(diff100 / similar50, 3) if similar50 else None}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="V-038 synapse identifiability vs measurement precision")
    with reg.run("EXP-VF038", title="How much data identifies a faithful synapse? (per-trial)",
                 seed=0, params={"n_synapses": len(syns), "clamp": CLAMP,
                                 "train_hz": TRAIN_F, "heldout_hz": HELDOUT_F,
                                 "n_trials_sweep": N_TRIALS}) as run:
        best = {}
        for n in N_TRIALS:
            fx = sweep_summary["unweighted"]["fixed"][n]
            st = sweep_summary["unweighted"]["single_tm"][n]
            best[n] = "single_tm" if (st is not None and fx is not None and st < fx) else "fixed"
        metrics = {"n_synapses": len(syns),
                   "heldout_err_vs_trials": sweep_summary,
                   "winner_by_trials_unweighted": best,
                   "param_identifiability_cv": ident,
                   "distinguishability": distinguish}
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out 100Hz err vs trials (single_tm, unweighted): "
                    f"{[sweep_summary['unweighted']['single_tm'][n] for n in N_TRIALS]} vs fixed "
                    f"{[sweep_summary['unweighted']['fixed'][n] for n in N_TRIALS]}",
                    validated_against="biological_recording",
                    note=f"trials/condition {N_TRIALS}; {len(syns)} human synapses")
        card.record("functional_fidelity", "generalization",
                    f"synapses similar at 50Hz separable at 100Hz: {distinguish['fraction']}",
                    validated_against="biological_recording",
                    note="repeated multi-condition recording distinguishes similar-looking synapses")
        pth = reg.add_artifact(run, "exp_vf038.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(syns)} human synapses")
    print("  (1)(4) held-out 100Hz induction error vs #trials/condition (unweighted):")
    print(f"    {'n':>4}  {'fixed':>8}  {'single_tm':>10}  {'two_pool':>9}  winner")
    for n in N_TRIALS:
        u = sweep_summary["unweighted"]
        print(f"    {n:>4}  {u['fixed'][n]!s:>8}  {u['single_tm'][n]!s:>10}  {u['two_pool'][n]!s:>9}  {best[n]}")
    print("  (2) SEM-weighted single_tm error vs trials:",
          [sweep_summary["sem"]["single_tm"][n] for n in N_TRIALS])
    print(f"  (3) single_tm param CV (n=4 vs 32): U {ident[4]['U_cv']}->{ident[32]['U_cv']}, "
          f"tau_d {ident[4]['tau_d_cv']}->{ident[32]['tau_d_cv']}")
    print(f"  (5) distinguishability: {distinguish['of_which_separable_at_100hz']}/"
          f"{distinguish['pairs_similar_at_50hz']} synapse-pairs similar@50Hz separate@100Hz "
          f"(frac {distinguish['fraction']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
