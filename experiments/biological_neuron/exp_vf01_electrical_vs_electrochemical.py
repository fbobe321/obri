#!/usr/bin/env python3
"""EXP-VF01 — does neurochemistry improve prediction of real biological behaviour?

The central Project V question (PRD v1.3 §3). A controlled model ladder of
increasing chemistry predicts real human synaptic short-term dynamics:

  M0 fixed      — electrical-only synapse (no release dynamics), 0 STP params
  M1 single_tm  — dynamic calcium-dependent release (Tsodyks-Markram), 3 params
  M2 two_pool   — + second recovery timescale, 5 params

evaluated against MEASURED human synapses (Allen Synaptic Physiology) under two
held-out protocols, with parameter budgets controlled:

  A. within-synapse held-out: fit each synapse to {PPR, induction}, PREDICT the
     held-out {recovery}. (M0 has no STP params; predicts no change.)
  B. cross-synapse generalization: fit ONE shared population parameter set per
     model on a TRAIN half of synapses, predict ALL metrics {PPR, induction,
     recovery} of the held-out TEST half.

Success is NOT predetermined: report where chemistry helps, where it doesn't,
and what the data cannot distinguish. Measured values -> biological_recording.

CAVEAT: single frequency (50 Hz) only in the small DB; "receptor-aware" models
cannot be distinguished from STP-only amplitude ratios (needs isolated-current
data) — reported, not modelled here.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf01_electrical_vs_electrochemical.py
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

# prefer the expanded dataset if a parallel agent produced it; else the 20-synapse set
CANDIDATES = [
    os.path.join(ROOT, "data", "raw", "aisynphys", "measured_synapses_expanded.json"),
    os.path.join(ROOT, "data", "raw", "aisynphys", "measured_dynamics.json"),
]
TIMES = sm.train_times_ms(50.0, 8, 250.0)


def load_synapses():
    for path in CANDIDATES:
        if os.path.exists(path):
            d = json.load(open(path))
            recs = d["connections"] if isinstance(d, dict) and "connections" in d else (
                d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list)))
            out = []
            for r in recs:
                m = r.get("measured_50hz", r.get("measured_dynamics", r.get("measurements", {})))
                ppr = m.get("paired_pulse_ratio_50hz")
                ind = m.get("stp_induction_50hz")
                rec = m.get("stp_recovery_250ms")
                if None in (ppr, ind, rec):
                    continue
                out.append({"pair_id": r.get("pair_id"), "organism": r.get("organism", "?"),
                            "type": r.get("connection_type"),
                            "ppr": float(ppr), "induction_ratio": 1 + float(ind),
                            "recovery_ratio": 1 + float(rec)})
            if out:
                return os.path.basename(path), out
    return None, []


def fit_within(model, syn):
    """Fit model to {ppr, induction}; return predicted recovery_ratio (held out)."""
    if model == "fixed":
        return sm.MODELS[model]["metrics"](None, TIMES)["recovery_ratio"]
    mfn, lb, ub, x0 = sm.MODELS[model]["metrics"], *sm.BOUNDS[model], sm.X0[model]

    def resid(p):
        mm = mfn(p, TIMES)
        return [mm["ppr"] - syn["ppr"], mm["induction_ratio"] - syn["induction_ratio"]]
    p = least_squares(resid, x0, bounds=(lb, ub), max_nfev=200).x
    return mfn(p, TIMES)["recovery_ratio"]


def fit_population(model, train):
    """Fit ONE shared parameter set to all train synapses' 3 metrics."""
    if model == "fixed":
        return None
    mfn, lb, ub, x0 = sm.MODELS[model]["metrics"], *sm.BOUNDS[model], sm.X0[model]

    def resid(p):
        mm = mfn(p, TIMES)
        r = []
        for s in train:
            r += [mm["ppr"] - s["ppr"], mm["induction_ratio"] - s["induction_ratio"],
                  mm["recovery_ratio"] - s["recovery_ratio"]]
        return r
    return least_squares(resid, x0, bounds=(lb, ub), max_nfev=300).x


def main() -> int:
    src, syns = load_synapses()
    if not syns:
        print("no measured synapse data"); return 1
    models = ["fixed", "single_tm", "two_pool"]

    # A. within-synapse held-out recovery prediction
    within = {}
    for mdl in models:
        errs = [abs(fit_within(mdl, s) - s["recovery_ratio"]) for s in syns]
        within[mdl] = {"median_recovery_err": round(float(np.median(errs)), 4),
                       "n_params": sm.MODELS[mdl]["n_params"]}

    # B. cross-synapse generalization (interleaved train/test)
    train = [s for i, s in enumerate(syns) if i % 2 == 0]
    test = [s for i, s in enumerate(syns) if i % 2 == 1]
    cross = {}
    for mdl in models:
        p = fit_population(mdl, train)
        mm = sm.MODELS[mdl]["metrics"](p, TIMES)
        errs = {"ppr": [], "induction_ratio": [], "recovery_ratio": []}
        for s in test:
            for k in errs:
                errs[k].append(abs(mm[k] - s[k]))
        cross[mdl] = {"n_params": sm.MODELS[mdl]["n_params"],
                      "median_err": {k: round(float(np.median(v)), 4) for k, v in errs.items()},
                      "overall_median_err": round(float(np.median(
                          errs["ppr"] + errs["induction_ratio"] + errs["recovery_ratio"])), 4)}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-VF01 electrical-only vs electrochemical")
    with reg.run("EXP-VF01", title="Does neurochemistry improve held-out biological prediction?",
                 seed=0, params={"data": src, "n_synapses": len(syns),
                                 "models": models, "frequency_hz": 50}) as run:
        # does chemistry help? (M1 vs M0 on held-out recovery, and cross-synapse)
        within_gain = within["fixed"]["median_recovery_err"] - within["single_tm"]["median_recovery_err"]
        cross_gain = cross["fixed"]["overall_median_err"] - cross["single_tm"]["overall_median_err"]
        extra_gain = cross["single_tm"]["overall_median_err"] - cross["two_pool"]["overall_median_err"]
        metrics = {"data_source": src, "n_synapses": len(syns),
                   "within_synapse_heldout_recovery": within,
                   "cross_synapse_generalization": cross,
                   "chemistry_improves_heldout_recovery": bool(within_gain > 0),
                   "chemistry_improves_cross_synapse": bool(cross_gain > 0),
                   "second_timescale_improves_cross_synapse": bool(extra_gain > 0)}
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out recovery err: fixed={within['fixed']['median_recovery_err']} "
                    f"-> single_tm={within['single_tm']['median_recovery_err']}",
                    validated_against="biological_recording",
                    note=f"chemistry (dynamic release) improves held-out prediction: {within_gain>0}; "
                         f"2nd timescale helps cross-synapse: {extra_gain>0}; n={len(syns)} human synapses")
        card.record("functional_fidelity", "generalization",
                    f"cross-synapse overall err: fixed={cross['fixed']['overall_median_err']} "
                    f"single_tm={cross['single_tm']['overall_median_err']} "
                    f"two_pool={cross['two_pool']['overall_median_err']}",
                    validated_against="biological_recording",
                    note="shared population params; parameter budgets 0/3/5")
        pth = reg.add_artifact(run, "exp_vf01.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | data={src}, n={len(syns)}")
    print("\n  A. within-synapse held-out RECOVERY error (fit PPR+induction, predict recovery):")
    for mdl in models:
        print(f"    {mdl:10} (params={within[mdl]['n_params']}): {within[mdl]['median_recovery_err']}")
    print("\n  B. cross-synapse generalization (shared pop params; median err on held-out synapses):")
    for mdl in models:
        c = cross[mdl]
        print(f"    {mdl:10} (params={c['n_params']}): overall {c['overall_median_err']}  {c['median_err']}")
    print(f"\n  chemistry improves held-out recovery: {metrics['chemistry_improves_heldout_recovery']}")
    print(f"  chemistry improves cross-synapse:     {metrics['chemistry_improves_cross_synapse']}")
    print(f"  second timescale improves cross-synapse: {metrics['second_timescale_improves_cross_synapse']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
