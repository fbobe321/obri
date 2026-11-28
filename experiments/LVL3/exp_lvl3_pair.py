#!/usr/bin/env python3
"""LVL3-pair — connected-pair held-out validation (PRD v1.4 roadmap, Level 3).

A biologically characterized connected human pair: drive the synapse with the
presynaptic train and predict the POSTSYNAPTIC per-pulse amplitude trajectory it
has never been fit to. This is the controlled validation the project lead asked
to establish BEFORE adding model complexity. Scope is honest: the medium Allen
Synaptic Physiology DB stores per-pulse postsynaptic amplitudes, not raw traces
(raw traces are full-tier / unauthorized) — so the observable is the per-pulse
amplitude trajectory, not the waveform.

Design — Leave-One-Frequency-Out (LOFO): for each human pair with >=4 induction
frequencies, hold out one frequency, fit the release model (TM single / two-pool)
to the trial-averaged normalized per-pulse trajectories at the OTHER frequencies,
and predict the held-out frequency's full 8-pulse induction trajectory. The
presynaptic train is the measured regular induction train (ISI = 1000/freq ms).

Controlled baseline ladder + biological ceiling:
  * fixed              — no STP (ratio == 1): electrical-only null.
  * copy-nearest-freq  — predict the measured trajectory of the nearest TRAINED
                         frequency (tests whether TM frequency-extrapolation beats
                         naive copying).
  * single_tm (3p) / two_pool (5p) — the release models.
  * biological ceiling — split-half RMSE between two halves of the held-out
                         frequency's trials (what the data can validate).

Metric: RMSE across induction pulses 2..8 of the pulse-1-normalized amplitude.

Usage:  .venv/bin/python experiments/LVL3/exp_lvl3_pair.py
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
FREQS = [10.0, 20.0, 50.0, 100.0, 200.0]
RNG = np.random.default_rng(0)


def trials_8(cond):
    """Per-trial 8-pulse induction arrays with a usable (non-zero) pulse 1."""
    out = []
    for t in cond.get("single_trials", []):
        a = t["dec_amp"][:8]
        if None in a:
            continue
        a = np.array(a, float)
        if abs(a[0]) < 1e-9:
            continue
        out.append(a)
    return out


def norm_traj(arrs):
    """Trial-averaged trajectory normalized to pulse 1 (8 pulses)."""
    m = np.mean(arrs, axis=0)
    return m / m[0]


def model_traj(model, params, freq):
    isi = 1000.0 / freq
    t = [i * isi for i in range(8)]
    relfn = {"single_tm": sm.rel_single_tm, "two_pool": sm.rel_two_pool}[model]
    a = np.asarray(relfn(t, *params), float)
    return a / a[0]


def fit(model, train):
    lb, ub = sm.BOUNDS[model]; x0 = sm.X0[model]

    def resid(p):
        r = []
        for f, meas in train:
            pred = model_traj(model, p, f)
            r.extend((pred[1:] - meas[1:]).tolist())      # pulses 2..8
        return r
    return least_squares(resid, x0, bounds=(lb, ub), max_nfev=200).x


def rmse(pred, meas):
    return float(np.sqrt(np.mean((pred[1:] - meas[1:]) ** 2)))


def main() -> int:
    d = json.load(open(DATA))
    per_model = {m: [] for m in ("fixed", "copy_nearest", "single_tm", "two_pool")}
    per_scalar = {m: [] for m in ("fixed", "copy_nearest", "single_tm", "two_pool")}
    ceiling, ceiling_scalar = [], []
    heldout_freqs = []                       # held-out frequency per eval (index-aligned)
    n_pairs, n_evals = 0, 0

    for r in d["connections"]:
        c = r.get("conditions", {}).get(CLAMP, {})
        freq_data = {}
        for f in FREQS:
            arrs = trials_8(c.get(str(int(f)), {}))
            if len(arrs) >= 6:                         # enough trials to split-half
                freq_data[f] = arrs
        if len(freq_data) < 4:
            continue
        n_pairs += 1
        meas = {f: norm_traj(a) for f, a in freq_data.items()}
        avail = sorted(freq_data)

        for hf in avail:
            train = [(f, meas[f]) for f in avail if f != hf]
            m_meas = meas[hf]
            # models
            p_tm = fit("single_tm", train)
            p_tp = fit("two_pool", train)
            per_model["single_tm"].append(rmse(model_traj("single_tm", p_tm, hf), m_meas))
            per_model["two_pool"].append(rmse(model_traj("two_pool", p_tp, hf), m_meas))
            per_model["fixed"].append(rmse(np.ones(8), m_meas))
            # copy nearest trained frequency
            nf = min((f for f in avail if f != hf), key=lambda f: abs(f - hf))
            per_model["copy_nearest"].append(rmse(meas[nf], m_meas))
            # biological ceiling: split-half RMSE at the held-out frequency
            arrs = freq_data[hf]
            idx = RNG.permutation(len(arrs))
            h1 = [arrs[i] for i in idx[: len(arrs) // 2]]
            h2 = [arrs[i] for i in idx[len(arrs) // 2:]]
            ceiling.append(rmse(norm_traj(h1), norm_traj(h2)))
            # scalar induction metric (V-038 style): mean(pulses 5-8)/pulse1
            def sc(traj):
                return float(np.mean(traj[4:8]))
            ms = sc(m_meas)
            per_scalar["fixed"].append(abs(1.0 - ms))
            per_scalar["copy_nearest"].append(abs(sc(meas[nf]) - ms))
            per_scalar["single_tm"].append(abs(sc(model_traj("single_tm", p_tm, hf)) - ms))
            per_scalar["two_pool"].append(abs(sc(model_traj("two_pool", p_tp, hf)) - ms))
            ceiling_scalar.append(abs(sc(norm_traj(h1)) - sc(norm_traj(h2))))
            heldout_freqs.append(hf)
            n_evals += 1

    def summ(v):
        v = np.array(v)
        meds = [np.median(RNG.choice(v, len(v))) for _ in range(2000)]
        return {"median": round(float(np.median(v)), 4),
                "lo": round(float(np.percentile(meds, 2.5)), 4),
                "hi": round(float(np.percentile(meds, 97.5)), 4), "n": len(v)}

    results = {m: summ(v) for m, v in per_model.items()}
    ceil = summ(ceiling)
    scalar_results = {m: summ(v) for m, v in per_scalar.items()}
    scalar_ceil = summ(ceiling_scalar)

    # held-out HIGH frequencies only (>=100 Hz) — where depression is informative
    hfreq = np.array(heldout_freqs)
    hi = hfreq >= 100.0
    results_high, scalar_high = None, None
    if hi.sum() >= 5:
        results_high = {m: summ([v for v, h in zip(per_model[m], hi) if h])
                        for m in per_model}
        results_high["_n"] = int(hi.sum())
        scalar_high = {m: summ([v for v, h in zip(per_scalar[m], hi) if h]) for m in per_scalar}
        scalar_high["_n"] = int(hi.sum())

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="LVL3 connected-pair LOFO validation")
    with reg.run("LVL3-pair", title="Connected-pair held-out LOFO (postsynaptic amplitude trajectory)",
                 seed=0, params={"clamp": CLAMP, "n_pairs": n_pairs, "n_heldout_evals": n_evals,
                                 "metric": "pulse1-normalized induction-trajectory RMSE"}) as run:
        metrics = {"n_pairs": n_pairs, "n_heldout_evals": n_evals,
                   "heldout_rmse": results, "biological_ceiling_rmse": ceil,
                   "heldout_high_freq_only": results_high,
                   "scalar_induction_abs_err": scalar_results,
                   "scalar_induction_ceiling": scalar_ceil,
                   "scalar_induction_high_freq_only": scalar_high}
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "connected_pair_LOFO",
                    f"held-out trajectory RMSE: single_tm={results['single_tm']['median']} "
                    f"two_pool={results['two_pool']['median']} vs fixed={results['fixed']['median']} "
                    f"copy_nearest={results['copy_nearest']['median']}; ceiling={ceil['median']}",
                    validated_against="biological_recording",
                    note="drive synapse with presynaptic train, predict held-out postsynaptic "
                         "per-pulse amplitude trajectory; amplitude-level (raw traces full-tier only)")
        p = reg.add_artifact(run, "exp_lvl3_pair.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  {n_pairs} human pairs, {n_evals} leave-one-frequency-out evaluations (clamp {CLAMP})")
    print(f"  held-out induction-trajectory RMSE (pulse-1 normalized), median [95% CI]:")
    for m in ("fixed", "copy_nearest", "single_tm", "two_pool"):
        s = results[m]
        print(f"    {m:13}: {s['median']}  [{s['lo']}, {s['hi']}]")
    print(f"    biological ceiling (split-half): {ceil['median']}  [{ceil['lo']}, {ceil['hi']}]")
    if results_high:
        print(f"\n  HELD-OUT HIGH FREQ ONLY (>=100 Hz, n={results_high['_n']}) — trajectory RMSE:")
        for m in ("fixed", "copy_nearest", "single_tm", "two_pool"):
            s = results_high[m]
            print(f"    {m:13}: {s['median']}  [{s['lo']}, {s['hi']}]")
    print(f"\n  SCALAR induction |error| (mean pulses 5-8 / pulse1; V-038-style), median [95% CI]:")
    for m in ("fixed", "copy_nearest", "single_tm", "two_pool"):
        s = scalar_results[m]
        print(f"    {m:13}: {s['median']}  [{s['lo']}, {s['hi']}]")
    print(f"    scalar ceiling (split-half): {scalar_ceil['median']}  [{scalar_ceil['lo']}, {scalar_ceil['hi']}]")
    if scalar_high:
        print(f"  SCALAR, HIGH FREQ ONLY (>=100 Hz, n={scalar_high['_n']}):")
        for m in ("fixed", "copy_nearest", "single_tm", "two_pool"):
            s = scalar_high[m]
            print(f"    {m:13}: {s['median']}  [{s['lo']}, {s['hi']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
