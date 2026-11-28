#!/usr/bin/env python3
"""EXP-N01 + EXP-N02 — trace-level reproduction & complexity ablation (G-N1/G-N2).

PRD v1.2. For one human neuron (DANDI 000023), inject the *recorded* stimulus
current into each candidate model, fit to TRAINING sweeps, and predict HELD-OUT
sweeps' voltage traces. Compare a complexity ladder:

    passive  ->  LIF  ->  AdEx  ->  Hodgkin-Huxley (NEURON)

Metrics per held-out sweep: spike-count error, Γ spike-coincidence factor,
subthreshold-Vm RMSE. Reports whether added mechanism improves held-out
prediction, versus fit parameter count and compute cost (EXP-N02 question).

Validation is against a LIVING human cell -> `validated_against=biological_recording`.
Reproducing a trace is electrical predictive fidelity under the tested
conditions, NOT biochemical/cellular equivalence (PRD §5.3).

Usage:  .venv/bin/python experiments/biological_neuron/exp_n01_n02.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nwb_loader, reconstruction as rec   # noqa: E402
from projectv.cellular import traces, hh_neuron                 # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402
from scipy.optimize import least_squares                        # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0     # Hz — downsample recordings to ~10 kHz for simulation


def load_sweeps(cell, max_dur_s=2.5):
    """Pick the best long-square protocol; return downsampled per-sweep traces."""
    pos = [s for s in cell.long_square_sweeps(min_dur_s=0.5)
           if 0.5 <= s.dur_s <= max_dur_s]
    if not pos:
        return None, []
    bins: dict[float, list] = {}
    for s in pos:
        bins.setdefault(round(s.dur_s, 1), []).append(s)
    dur = max(bins, key=lambda d: sum(len(s.spike_times_s()) > 0 for s in bins[d]))
    sws = sorted(bins[dur], key=lambda s: s.amp_pA)
    out = []
    for s in sws:
        factor = max(1, int(round(s.rate_hz / TARGET_RATE)))
        rate_ds = s.rate_hz / factor
        i_ds = np.asarray(s.i_pA[::factor], float)
        v_ds = np.asarray(s.v_mV[::factor], float)
        n = min(len(i_ds), len(v_ds))
        bio_idx = traces.spike_indices_from_v(v_ds[:n], rate_ds)
        out.append({"amp": round(s.amp_pA), "dt_s": 1.0 / rate_ds, "rate": rate_ds,
                    "i": i_ds[:n], "v": v_ds[:n], "nbio": len(bio_idx),
                    "bio_idx": bio_idx})
    return dur, out


def pick_cell():
    """Pick the cell with a SANE passive fit and the most suprathreshold sweeps.

    A valid passive fit (finite Rin in a physiological range) is required —
    otherwise the conductance models cannot be integrated (an early run picked a
    cell whose Rin fit collapsed to 0 and all models degenerated identically).
    """
    best = None
    best_score = None
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb"))):
        try:
            cell = nwb_loader.load_cell(path)
        except Exception:
            continue
        dur, sws = load_sweeps(cell)
        if not sws:
            continue
        n_supra = sum(1 for s in sws if s["nbio"] > 0)
        max_spikes = max((s["nbio"] for s in sws), default=0)
        # require enough firing (informative ablation) and real subthreshold
        # sweeps so the passive fit is measured, not a fallback default.
        n_sub = sum(1 for s in cell.long_square_sweeps()
                    if s.amp_pA < 0 and len(s.spike_times_s()) == 0)
        if n_supra < 4 or max_spikes < 5 or n_sub < 2:
            continue
        p = rec.measure_passive(cell)
        if not (10.0 <= p.rin_Mohm <= 2000.0 and 3.0 <= p.tau_ms <= 150.0):
            continue
        score = (max_spikes, n_supra)      # prefer robustly-firing cells
        if best_score is None or score > best_score:
            best_score = score
            best = (cell, sws, n_supra, dur)
    return best


def main() -> int:
    picked = pick_cell()
    if picked is None:
        print("No usable cell."); return 1
    cell, sweeps, n_supra, dur = picked
    passive = rec.measure_passive(cell)
    if n_supra < 4:
        print(f"only {n_supra} suprathreshold sweeps; need >=4"); return 1

    # train/held-out split over suprathreshold sweeps (interleaved); subthreshold
    # sweeps go to training (they constrain passive + rheobase).
    supra = [s for s in sweeps if s["nbio"] > 0]
    sub = [s for s in sweeps if s["nbio"] == 0]
    test = [s for i, s in enumerate(supra) if i % 2 == 1]
    train = sub + [s for i, s in enumerate(supra) if i % 2 == 0]

    EL, vr = passive.vrest_mV, passive.vrest_mV

    def fit_counts(sim, x0, lb, ub, nfev=60):
        def resid(x):
            return [len(sim(x, s)) - s["nbio"] for s in train]
        return least_squares(resid, x0, bounds=(lb, ub), max_nfev=nfev).x

    # --- fit each model to training sweeps (spike-count objective) ---
    lif_sim = lambda x, s: traces.simulate_lif_trace(s["i"], s["dt_s"], passive, x[0], x[1], x[2])[1]
    lif = fit_counts(lif_sim, [EL + 20, vr, 3.0], [EL + 2, vr - 10, 0.5], [EL + 45, vr + 5, 20])

    adex_sim = lambda x, s: traces.simulate_adex_trace(s["i"], s["dt_s"], passive, x[0], x[1], x[2], x[3], x[4], x[5])[1]
    adex = fit_counts(adex_sim, [EL + 20, vr, 2.0, 1.0, 40.0, 100.0],
                      [EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                      [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0])

    hh_sim = lambda x, s: hh_neuron.simulate_hh_trace(s["i"], s["dt_s"], passive, x[0], x[1])[1]
    # seed in a firing regime: with measured-passive geometry, standard HH
    # densities sit near rheobase, and a spike-count objective has no gradient
    # while stuck at 0 spikes — so start high and let the optimizer tune down.
    hh = fit_counts(hh_sim, [0.6, 0.08], [0.05, 0.01], [2.0, 0.5], nfev=60)

    # --- evaluate held-out sweeps ---
    def eval_model(kind, params):
        rows = []
        for s in test:
            if kind == "passive":
                V = traces.simulate_passive_trace(s["i"], s["dt_s"], passive); idx = np.array([])
            elif kind == "LIF":
                V, idx = traces.simulate_lif_trace(s["i"], s["dt_s"], passive, *params)
            elif kind == "AdEx":
                V, idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *params)
            else:
                V, idx = hh_neuron.simulate_hh_trace(s["i"], s["dt_s"], passive, *params)
            rows.append({
                "amp": s["amp"], "nbio": s["nbio"], "nmodel": int(len(idx)),
                "count_err": abs(int(len(idx)) - s["nbio"]),
                "gamma": traces.gamma_coincidence(s["bio_idx"], idx, s["rate"]),
                "sub_rmse": traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"]),
            })
        return rows

    t0 = time.perf_counter()
    results = {
        "passive": (0, eval_model("passive", None)),
        "LIF": (3, eval_model("LIF", lif)),
        "AdEx": (6, eval_model("AdEx", adex)),
        "HH": (2, eval_model("HH", hh)),
    }
    eval_s = time.perf_counter() - t0

    # CPU benchmark: wall-seconds per biological second for one held-out sweep
    bench = {}
    s0 = test[0]
    for kind, params in [("LIF", lif), ("AdEx", adex), ("HH", hh), ("passive", None)]:
        t = time.perf_counter()
        if kind == "passive":
            traces.simulate_passive_trace(s0["i"], s0["dt_s"], passive)
        elif kind == "LIF":
            traces.simulate_lif_trace(s0["i"], s0["dt_s"], passive, *lif)
        elif kind == "AdEx":
            traces.simulate_adex_trace(s0["i"], s0["dt_s"], passive, *adex)
        else:
            hh_neuron.simulate_hh_trace(s0["i"], s0["dt_s"], passive, *hh)
        wall = time.perf_counter() - t
        bio_s = len(s0["i"]) * s0["dt_s"]
        bench[kind] = round(wall / bio_s, 3)

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"EXP-N01/N02 trace reproduction ({cell.specimen})")

    def agg(rows, key):
        vals = [r[key] for r in rows if r[key] == r[key]]  # drop nan
        return float(np.median(vals)) if vals else float("nan")

    with reg.run("EXP-N01", title="Trace-level reproduction + complexity ablation",
                 seed=0, params={"specimen": cell.specimen, "species": cell.species,
                                 "dataset": "DANDI 000023", "step_dur_s": dur,
                                 "sim_rate_hz": TARGET_RATE,
                                 "n_train": len(train), "n_heldout": len(test),
                                 "passive": {k: round(v, 2) for k, v in passive.__dict__.items()}}) as run:
        summary = {}
        for kind, (nparam, rows) in results.items():
            summary[kind] = {
                "fit_params": nparam,
                "median_count_err": round(agg(rows, "count_err"), 2),
                "median_gamma": round(agg(rows, "gamma"), 3),
                "median_sub_rmse_mV": round(agg(rows, "sub_rmse"), 2),
                "wall_per_bio_s": bench.get(kind),
            }
        metrics = {"cell": cell.specimen, "n_heldout": len(test),
                   "per_model": summary,
                   "best_gamma_model": max(("LIF", "AdEx", "HH"),
                                           key=lambda m: summary[m]["median_gamma"])}
        reg.log_metrics(run, metrics)

        for kind in ("passive", "LIF", "AdEx", "HH"):
            s = summary[kind]
            card.record("scientific", f"{kind}_heldout_gamma", s["median_gamma"],
                        validated_against="biological_recording",
                        note=f"count_err={s['median_count_err']} sub_rmse={s['median_sub_rmse_mV']}mV "
                             f"params={s['fit_params']} wall/bio_s={s['wall_per_bio_s']}")
        card.record("engineering", "wall_clock_per_bio_second_s", bench,
                    note="CPU reference; per model")
        p = reg.add_artifact(run, "exp_n01_n02.json")
        with open(p, "w") as fh:
            json.dump({"metrics": metrics, "results":
                       {k: v[1] for k, v in results.items()},
                       "params": {"lif": list(lif), "adex": list(adex), "hh": list(hh)}},
                      fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  cell {cell.specimen} ({cell.species}); {dur}s steps; "
          f"passive Rin={passive.rin_Mohm:.0f}MΩ tau={passive.tau_ms:.1f}ms vrest={passive.vrest_mV:.1f}mV")
    print(f"  train={len(train)} sweeps, held-out={len(test)} sweeps\n")
    print(f"  {'model':8} {'params':>6} {'count_err':>9} {'gamma':>7} {'sub_rmse_mV':>11} {'wall/bio_s':>10}")
    for kind in ("passive", "LIF", "AdEx", "HH"):
        s = summary[kind]
        print(f"  {kind:8} {s['fit_params']:>6} {s['median_count_err']:>9} "
              f"{s['median_gamma']:>7} {s['median_sub_rmse_mV']:>11} {str(s['wall_per_bio_s']):>10}")
    print(f"\n  best held-out spike-coincidence model: {metrics['best_gamma_model']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
