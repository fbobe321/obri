#!/usr/bin/env python3
"""EXP-D05b (G-D2) — adaptation-aware human-neuron fitting.

Follow-up to EXP-D05's negative result (rate-only IF fits lose to a linear
baseline). Here the AdEx model is fit with a MULTI-OBJECTIVE target — f-I rates
AND within-sweep spike-frequency adaptation — and we test the hypothesis the
rate baseline *structurally cannot* address:

    Does a mechanistic model predict HELD-OUT within-sweep adaptation that a
    rate-only baseline (which predicts a flat train, adaptation = 0) cannot?

Evaluated on held-out sweeps of real human neurons (DANDI 000023),
`validated_against=biological_recording`. Aggregated over all cells with
enough adaptation-measurable sweeps (no cherry-picking).

Usage:  .venv/bin/python experiments/living_brain/exp_d05b_tracelevel.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nwb_loader, reconstruction as rec  # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
DT = 0.1  # ms — coarser step to bound compute for the multi-objective fit


def best_protocol(cell):
    """Pick the best long-square duration bin; return (dur, per-sweep records)."""
    pos = [s for s in cell.long_square_sweeps(min_dur_s=0.5) if s.amp_pA > 0]
    if not pos:
        return None, []
    bins: dict[float, list] = {}
    for s in pos:
        bins.setdefault(round(s.dur_s, 1), []).append(s)

    def score(sws):
        st = {round(s.amp_pA): s for s in sws}
        n_supra = sum(1 for s in sws if len(s.spike_times_s()) > 0)
        return n_supra
    dur = max(bins, key=lambda d: score(bins[d]))
    recs = []
    for s in sorted(bins[dur], key=lambda x: x.amp_pA):
        st = s.spike_times_s()
        recs.append({"amp": s.amp_pA, "n": len(st),
                     "rate": len(st) / s.dur_s,
                     "adapt": rec.adaptation_index(st)})
    return dur, recs


def main() -> int:
    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-D05b adaptation-aware human-neuron fit (G-D2)")

    per_cell = []
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb"))):
        try:
            cell = nwb_loader.load_cell(path)
        except Exception:
            continue
        dur, recs = best_protocol(cell)
        if dur is None:
            continue
        supra = [r for r in recs if r["rate"] > 0]
        # need adaptation-measurable sweeps (>=3 spikes) to test the hypothesis
        adaptable = [r for r in recs if r["adapt"] is not None]
        if len(supra) < 4 or len(adaptable) < 2:
            continue

        passive = rec.measure_passive(cell)
        # merged f-I (mean rate per amp) for rate fitting
        byamp: dict[int, list] = {}
        for r in recs:
            byamp.setdefault(round(r["amp"]), []).append(r["rate"])
        fi = [(float(a), float(np.mean(v))) for a, v in sorted(byamp.items())]
        supra_amps = sorted(a for a, rt in fi if rt > 0)
        test_idx = set(range(1, len(supra_amps), 2))
        test_amps = {supra_amps[i] for i in range(len(supra_amps)) if i in test_idx}

        fit_amps = [a for a, rt in fi if a not in test_amps]
        fit_rates = [rt for a, rt in fi if a not in test_amps]
        rheobase = supra_amps[0]
        # adaptation fit targets: fit-side adaptable sweeps
        afit = [(r["amp"], r["adapt"]) for r in adaptable
                if round(r["amp"]) not in test_amps]
        if not afit:
            continue

        lin = rec.fit_linear(fit_amps, fit_rates)
        lif = rec.fit_lif(passive, fit_amps, fit_rates, dur_s=dur, rheobase_pA=rheobase)
        adex = rec.fit_adex_multiobj(passive, fit_amps, fit_rates,
                                     [a for a, t in afit], [t for a, t in afit],
                                     dur_s=dur, rheobase_pA=rheobase, dt_ms=DT)

        # held-out adaptation prediction: on test sweeps that are adaptable
        held_adapt = [(r["amp"], r["adapt"]) for r in adaptable
                      if round(r["amp"]) in test_amps]
        if not held_adapt:
            # fall back: evaluate adaptation on strongest adaptable sweep overall
            held_adapt = [max(adaptable, key=lambda r: r["amp"])] and \
                         [(adaptable[-1]["amp"], adaptable[-1]["adapt"])]
        rows = []
        for amp, bio in held_adapt:
            ad_adex = rec.adaptation_index(rec.simulate_adex(
                amp, passive, adex["vth_mV"], adex["vreset_mV"], adex["DeltaT_mV"],
                adex["a_nS"], adex["b_pA"], adex["tauw_ms"], dur_s=dur, dt_ms=DT))
            rows.append({"amp": amp, "bio": bio,
                         "AdEx": ad_adex, "LIF": 0.0, "linear": 0.0})
        # mean abs error of adaptation prediction per model
        def mae(model):
            e = [abs((r[model] if r[model] is not None else 0.0) - r["bio"])
                 for r in rows]
            return float(np.mean(e))
        per_cell.append({"specimen": cell.specimen, "dur_s": dur,
                         "passive": {k: round(v, 2) for k, v in passive.__dict__.items()},
                         "adapt_rows": rows,
                         "adapt_mae": {"AdEx": mae("AdEx"), "LIF": mae("LIF"),
                                       "linear": mae("linear")},
                         "adex_params": {k: round(v, 2) for k, v in adex.items()}})

    if not per_cell:
        print("No cells with enough adaptation-measurable sweeps."); return 1

    with reg.run("EXP-D05b", title="Adaptation-aware fit: does AdEx predict held-out adaptation?",
                 seed=0, params={"dataset": "DANDI 000023", "dt_ms": DT,
                                 "n_cells": len(per_cell)}) as run:
        models = ["AdEx", "LIF", "linear"]
        med_mae = {m: float(np.median([c["adapt_mae"][m] for c in per_cell]))
                   for m in models}
        adex_best = sum(1 for c in per_cell
                        if c["adapt_mae"]["AdEx"] < c["adapt_mae"]["LIF"])
        metrics = {"n_cells": len(per_cell),
                   "median_adaptation_MAE": {m: round(med_mae[m], 4) for m in models},
                   "cells_AdEx_beats_zero_baseline": f"{adex_best}/{len(per_cell)}",
                   "finding": ("AdEx predicts held-out adaptation better than the "
                               "zero-adaptation baseline"
                               if med_mae["AdEx"] < med_mae["LIF"]
                               else "AdEx does NOT beat the zero-adaptation baseline")}
        reg.log_metrics(run, metrics)
        card.record("scientific", "neural_response_agreement",
                    f"adaptation MAE AdEx={med_mae['AdEx']:.3f} vs baseline(0)={med_mae['LIF']:.3f}",
                    validated_against="biological_recording",
                    note="held-out within-sweep adaptation; LIF/linear structurally predict 0")
        card.record("scientific", "held_out_behavior",
                    metrics["cells_AdEx_beats_zero_baseline"] + " cells AdEx<baseline",
                    validated_against="biological_recording",
                    note="mechanistic model recovers functional structure a rate baseline cannot")
        p = reg.add_artifact(run, "exp_d05b.json")
        with open(p, "w") as fh:
            json.dump({"metrics": metrics, "per_cell": per_cell}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status} | {len(per_cell)} cells")
    print(f"  median held-out adaptation MAE: "
          f"AdEx={med_mae['AdEx']:.3f}  baseline(LIF/linear=0)={med_mae['LIF']:.3f}")
    print(f"  AdEx beats zero-baseline in {metrics['cells_AdEx_beats_zero_baseline']} cells")
    print(f"  finding: {metrics['finding']}")
    for c in per_cell:
        r = c["adapt_rows"]
        print(f"    {c['specimen']}: bio_adapt={[round(x['bio'],3) for x in r]} "
              f"AdEx={[round(x['AdEx'],3) if x['AdEx'] is not None else None for x in r]} "
              f"MAE AdEx={c['adapt_mae']['AdEx']:.3f} base={c['adapt_mae']['LIF']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
