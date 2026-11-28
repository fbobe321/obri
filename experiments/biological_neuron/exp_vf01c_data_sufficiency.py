#!/usr/bin/env python3
"""EXP-VF01c — how much data identifies a faithful synapse? (PRD v1.3)

The project lead's question: if we observe a biological synapse under k different
stimulation conditions, can we reconstruct a model that PREDICTS a held-out
condition — and how does prediction improve as k grows?

For each human synapse with measured short-term depression at several
frequencies (Allen Synaptic Physiology, 10/20/25/50/100 Hz), we:
  - choose k TRAIN frequencies and one HELD-OUT frequency,
  - fit a release model to {initial, induction} at the k train frequencies,
  - predict induction at the held-out frequency,
sweeping k = 1, 2, 3 (all combinations, capped). Baselines: fixed (no chemistry,
0 params) and two_pool (5 params). This is genuine HELD-OUT prediction (the
held-out frequency is never used in the fit) — unlike the joint-fit residual.

Answer sought: the number of observation conditions at which a chemical model's
held-out prediction (a) improves and (b) overtakes the trivial fixed baseline —
i.e. the experimental information required to identify a faithful synapse. This
is the direct connection to non-destructive reconstruction.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf01c_data_sufficiency.py
"""

from __future__ import annotations

import itertools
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

DATA = os.path.join(ROOT, "data", "raw", "aisynphys", "measured_synapses_expanded.json")
MAX_COMBOS = 4          # cap train-frequency combinations per (synapse, held-out, k)
N_PULSES = 8


def times(freq):
    isi = 1000.0 / freq
    return [i * isi for i in range(N_PULSES)]


def model_metrics(model, params, freq):
    if model == "fixed":
        return 0.0, 0.0
    relfn = sm.rel_single_tm if model == "single_tm" else sm.rel_two_pool
    a = np.asarray(relfn(times(freq), *params), float)
    return float(np.mean(a[1:4]) / a[0] - 1), float(np.mean(a[4:8]) / a[0] - 1)


def fit(model, train):
    """train: list of (freq, initial, induction). Fit to {initial, induction}."""
    if model == "fixed":
        return None
    lb, ub = sm.BOUNDS[model]; x0 = sm.X0[model]

    def resid(p):
        r = []
        for f, ini, ind in train:
            mi, md = model_metrics(model, p, f)
            r += [mi - ini, md - ind]
        return r
    return least_squares(resid, x0, bounds=(lb, ub), max_nfev=200).x


def load_human():
    d = json.load(open(DATA))
    recs = d["connections"] if isinstance(d, dict) and "connections" in d else (
        d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list)))
    out = []
    for r in recs:
        if r.get("organism") != "human":
            continue
        m = r.get("measured")
        if not m or not m.get("dynamics_qc_pass", True):
            continue
        bf = m.get("stp_by_frequency_hz") or {}
        pts = {}
        for f, e in bf.items():
            if not isinstance(e, dict):
                continue
            ini = (e.get("stp_initial") or {}).get("mean")
            ind = (e.get("stp_induction") or {}).get("mean")
            if ini is not None and ind is not None:
                pts[float(f)] = (ini, ind)
        if len(pts) >= 2:
            out.append(pts)
    return out


def main() -> int:
    if not os.path.exists(DATA):
        print("expanded dataset not found"); return 1
    syns = load_human()
    models = ["fixed", "single_tm", "two_pool"]
    # held-out induction error aggregated by k
    err = {mdl: {1: [], 2: [], 3: []} for mdl in models}
    wins = {1: [0, 0], 2: [0, 0], 3: [0, 0]}   # [single_tm beats fixed, total] per k

    for pts in syns:
        freqs = sorted(pts)
        for held in freqs:
            others = [f for f in freqs if f != held]
            for k in (1, 2, 3):
                if k > len(others):
                    continue
                combos = list(itertools.combinations(others, k))[:MAX_COMBOS]
                for combo in combos:
                    train = [(f, pts[f][0], pts[f][1]) for f in combo]
                    meas_ind = pts[held][1]
                    e_by = {}
                    for mdl in models:
                        p = fit(mdl, train)
                        _, pred = model_metrics(mdl, p, held)
                        e = abs(pred - meas_ind)
                        err[mdl][k].append(e)
                        e_by[mdl] = e
                    wins[k][1] += 1
                    if e_by["single_tm"] < e_by["fixed"]:
                        wins[k][0] += 1

    summary = {mdl: {k: {"median_heldout_err": round(float(np.median(v)), 4),
                         "n": len(v)} for k, v in err[mdl].items() if v}
               for mdl in models}
    winfrac = {k: (round(wins[k][0] / wins[k][1], 3) if wins[k][1] else None)
               for k in (1, 2, 3)}
    # smallest k at which single_tm's median held-out error beats fixed
    crossover = None
    for k in (1, 2, 3):
        if summary["single_tm"].get(k) and summary["fixed"].get(k):
            if summary["single_tm"][k]["median_heldout_err"] < summary["fixed"][k]["median_heldout_err"]:
                crossover = k; break

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-VF01c data-sufficiency for synapse identification")
    with reg.run("EXP-VF01c", title="How many conditions identify a faithful synapse?",
                 seed=0, params={"n_human_synapses": len(syns), "k_values": [1, 2, 3],
                                 "source": "Allen Synaptic Physiology (human)"}) as run:
        metrics = {"n_human_synapses": len(syns), "by_model_by_k": summary,
                   "single_tm_beats_fixed_fraction_by_k": winfrac,
                   "crossover_k_single_tm_beats_fixed": crossover}
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out induction err by #conditions k: single_tm "
                    f"{[summary['single_tm'].get(k,{}).get('median_heldout_err') for k in (1,2,3)]} "
                    f"vs fixed {[summary['fixed'].get(k,{}).get('median_heldout_err') for k in (1,2,3)]}",
                    validated_against="biological_recording",
                    note=f"held-out frequency prediction; chemistry overtakes fixed at k={crossover}")
        card.record("functional_fidelity", "generalization",
                    f"single_tm beats fixed in fraction {winfrac} of cases by k",
                    validated_against="biological_recording",
                    note="data-sufficiency curve: observation conditions needed to identify a synapse")
        pth = reg.add_artifact(run, "exp_vf01c.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(syns)} human synapses")
    print(f"  held-out induction error vs #train conditions k (median):")
    print(f"    {'k':>3}  {'fixed':>8}  {'single_tm':>10}  {'two_pool':>9}  {'single>fixed frac':>18}")
    for k in (1, 2, 3):
        fx = summary["fixed"].get(k, {}).get("median_heldout_err")
        st = summary["single_tm"].get(k, {}).get("median_heldout_err")
        tp = summary["two_pool"].get(k, {}).get("median_heldout_err")
        print(f"    {k:>3}  {fx!s:>8}  {st!s:>10}  {tp!s:>9}  {winfrac[k]!s:>18}")
    print(f"\n  chemistry (single_tm) overtakes the fixed baseline at k = {crossover} conditions")
    print(f"  => a faithful synapse needs >= {crossover} stimulation conditions to identify"
          if crossover else "  => chemistry did not overtake fixed within k<=3 (needs more conditions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
