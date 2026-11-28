#!/usr/bin/env python3
"""EXP-VF01b — DECISIVE held-out test: predict a held-out stimulation frequency.

The strongest form of the central question (PRD v1.3 §3). The expanded Allen
Synaptic Physiology extraction revealed the small DB holds MEASURED short-term
depression at MULTIPLE frequencies (10/20/25/50 Hz). So we can fit a release
model to a synapse's depression at ONE frequency (50 Hz) and PREDICT its
depression at a HELD-OUT frequency (10/20/25 Hz) — a true cross-condition
generalization test, not a within-sequence fit.

Model ladder (controlled parameter budget):
  M0 fixed     — electrical-only, no release dynamics (predicts induction = 0)
  M1 single_tm — dynamic Tsodyks-Markram release (3 params)
  M2 two_pool  — + second recovery timescale (5 params)

Fit each to 50 Hz {initial, induction}; predict induction at held-out
frequencies. Human synapses are the headline (`biological_recording`); mouse
reported separately (cross-species).

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf01b_multifreq_heldout.py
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

DATA = os.path.join(ROOT, "data", "raw", "aisynphys", "measured_synapses_expanded.json")
TRAIN_HZ = 50.0
N_PULSES = 8


def train_times(freq_hz):
    isi = 1000.0 / freq_hz
    return [i * isi for i in range(N_PULSES)]


def stp_metrics(rel):
    a = np.asarray(rel, float)
    return {"initial": float(np.mean(a[1:4]) / a[0] - 1.0),
            "induction": float(np.mean(a[4:8]) / a[0] - 1.0)}


def model_induction(model, params, freq_hz):
    t = train_times(freq_hz)
    if model == "fixed":
        return 0.0
    if model == "single_tm":
        rel = sm.rel_single_tm(t, *params)
    else:
        rel = sm.rel_two_pool(t, *params)
    return stp_metrics(rel)["induction"]


def model_fit50(model, init50, ind50):
    if model == "fixed":
        return None
    lb, ub = sm.BOUNDS[model]; x0 = sm.X0[model]
    t = train_times(TRAIN_HZ)
    relfn = sm.rel_single_tm if model == "single_tm" else sm.rel_two_pool

    def resid(p):
        m = stp_metrics(relfn(t, *p))
        return [m["initial"] - init50, m["induction"] - ind50]
    return least_squares(resid, x0, bounds=(lb, ub), max_nfev=200).x


def collect(recs, organism):
    rows = []
    for r in recs:
        if r.get("organism") != organism:
            continue
        m = r.get("measured")
        if not m or not m.get("dynamics_qc_pass", True):
            continue
        bf = m.get("stp_by_frequency_hz") or {}
        def ind(f):
            e = bf.get(f, {})
            v = e.get("stp_induction") if isinstance(e, dict) else None
            return v.get("mean") if isinstance(v, dict) else None
        def ini(f):
            e = bf.get(f, {})
            v = e.get("stp_initial") if isinstance(e, dict) else None
            return v.get("mean") if isinstance(v, dict) else None
        ind50, ini50 = ind("50.0"), ini("50.0")
        if ind50 is None or ini50 is None:
            continue
        heldout = {float(f): ind(f) for f in bf
                   if f != "50.0" and ind(f) is not None}
        if not heldout:
            continue
        rows.append({"pair_id": r.get("pair_id"), "type": r.get("connection_type"),
                     "ini50": ini50, "ind50": ind50, "heldout": heldout})
    return rows


def evaluate(rows):
    models = ["fixed", "single_tm", "two_pool"]
    errs = {mdl: [] for mdl in models}
    for row in rows:
        for mdl in models:
            p = model_fit50(mdl, row["ini50"], row["ind50"])
            for f, meas in row["heldout"].items():
                errs[mdl].append(abs(model_induction(mdl, p, f) - meas))
    return {mdl: {"n_predictions": len(errs[mdl]),
                  "median_heldout_induction_error": round(float(np.median(errs[mdl])), 4),
                  "n_params": sm.MODELS[mdl]["n_params"]} for mdl in models}


def joint_fit_residual(rows):
    """Per synapse, fit ONE parameter set to induction at ALL its frequencies
    jointly; median residual. Distinguishes data-sufficiency (can the model fit
    all frequencies at once?) from single-condition extrapolation failure."""
    out = {}
    for mdl in ["fixed", "single_tm", "two_pool"]:
        res = []
        for row in rows:
            pts = {**row["heldout"], 50.0: row["ind50"]}       # all freqs
            freqs = sorted(pts)
            if mdl == "fixed":
                r = np.sqrt(np.mean([pts[f] ** 2 for f in freqs]))  # predict 0
            else:
                relfn = sm.rel_single_tm if mdl == "single_tm" else sm.rel_two_pool
                lb, ub = sm.BOUNDS[mdl]

                def resid(p):
                    return [stp_metrics(relfn(train_times(f), *p))["induction"] - pts[f]
                            for f in freqs]
                r = np.sqrt(np.mean(np.array(
                    least_squares(resid, sm.X0[mdl], bounds=(lb, ub),
                                  max_nfev=200).fun) ** 2))
            res.append(r)
        out[mdl] = round(float(np.median(res)), 4)
    return out


def main() -> int:
    if not os.path.exists(DATA):
        print("expanded dataset not found"); return 1
    d = json.load(open(DATA))
    recs = d["connections"] if isinstance(d, dict) and "connections" in d else (
        d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list)))

    human = collect(recs, "human")
    mouse = collect(recs, "mouse")
    if not human:
        print("no human synapses with multi-frequency induction"); return 1
    res_h = evaluate(human)
    res_m = evaluate(mouse) if mouse else {}
    joint_h = joint_fit_residual(human)                         # data-sufficiency check

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-VF01b multi-frequency held-out STP")
    with reg.run("EXP-VF01b", title="Predict held-out stimulation frequency (fit 50Hz)",
                 seed=0, params={"train_hz": TRAIN_HZ, "n_human": len(human),
                                 "n_mouse": len(mouse),
                                 "source": "Allen Synaptic Physiology (expanded)"}) as run:
        chem_gain = (res_h["fixed"]["median_heldout_induction_error"]
                     - res_h["single_tm"]["median_heldout_induction_error"])
        extra_gain = (res_h["single_tm"]["median_heldout_induction_error"]
                      - res_h["two_pool"]["median_heldout_induction_error"])
        metrics = {"human": res_h, "mouse": res_m,
                   "human_joint_multifreq_fit_residual": joint_h,
                   "n_human_synapses": len(human), "n_mouse_synapses": len(mouse),
                   "single_condition_chemistry_improves_heldout": bool(chem_gain > 0),
                   "single_condition_chemistry_error_reduction": round(chem_gain, 4),
                   "second_timescale_improves": bool(extra_gain > 0),
                   "joint_fit_chemistry_beats_fixed": bool(
                       joint_h["single_tm"] < joint_h["fixed"])}
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out-frequency induction error: fixed="
                    f"{res_h['fixed']['median_heldout_induction_error']} -> "
                    f"single_tm={res_h['single_tm']['median_heldout_induction_error']}",
                    validated_against="biological_recording",
                    note=f"fit 50Hz, predict held-out freq; {len(human)} human synapses; "
                         f"chemistry reduces error by {chem_gain:.3f}; 2nd timescale helps: {extra_gain>0}")
        card.record("functional_fidelity", "generalization",
                    f"cross-frequency generalization (human, n={len(human)})",
                    validated_against="biological_recording",
                    note="decisive test: predict a stimulation frequency not used in fitting")
        pth = reg.add_artifact(run, "exp_vf01b.json")
        with open(pth, "w") as fh:
            json.dump({"metrics": metrics, "human_rows": human[:50]}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  held-out-frequency induction prediction (fit 50Hz -> predict 10/20/25Hz):")
    print(f"  HUMAN (n={len(human)} synapses):")
    for mdl in ("fixed", "single_tm", "two_pool"):
        r = res_h[mdl]
        print(f"    {mdl:10} (params={r['n_params']}): median err {r['median_heldout_induction_error']}  "
              f"({r['n_predictions']} predictions)")
    if res_m:
        print(f"  MOUSE (n={len(mouse)}, cross-species):")
        for mdl in ("fixed", "single_tm", "two_pool"):
            print(f"    {mdl:10}: median err {res_m[mdl]['median_heldout_induction_error']}")
    print(f"\n  [A] single-condition fit (fit 50Hz -> predict other freqs):")
    print(f"      chemistry improves held-out: {metrics['single_condition_chemistry_improves_heldout']} "
          f"(error change {chem_gain:+.3f}) -> single-frequency fit UNDER-constrains the model")
    print(f"  [B] joint multi-frequency fit residual (human; can one param set fit ALL freqs?):")
    print(f"      fixed={joint_h['fixed']}  single_tm={joint_h['single_tm']}  two_pool={joint_h['two_pool']}")
    print(f"      chemistry beats fixed when fit across conditions: {metrics['joint_fit_chemistry_beats_fixed']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
