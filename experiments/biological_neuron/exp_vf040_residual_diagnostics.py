#!/usr/bin/env python3
"""V-040 — diagnose the ~0.21 residual held-out model-error floor (PRD v1.3).

V-038 found held-out prediction of 100 Hz induction plateaus at ~0.21 even with
many trials — a residual MODEL error, not pure noise. Before adding complexity,
we diagnose WHERE the error is and whether it is STRUCTURED (implicating a
specific mechanism) or unstructured (irreducible / noise-like). "Do not add
complexity merely to reduce the error."

For each human synapse (medium DB, per-trial): fit single-TM to {10,20,50} Hz
induction, predict held-out 100 Hz induction; compare to the all-trial ground
truth. Analyse the signed residual (pred - measured) by connection type,
facilitation vs depression, and depression magnitude; test for systematic bias.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf040_residual_diagnostics.py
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
N_FIT = 16


def induction(trials, n=None):
    arrs = [np.array(t["dec_amp"][:8], float) for t in trials
            if t["dec_amp"][0] is not None and None not in t["dec_amp"][:8]]
    if n is not None and len(arrs) > n:
        arrs = arrs[:n]
    if not arrs:
        return None
    m = np.mean(arrs, axis=0)
    if abs(m[0]) < 1e-5:
        return None
    return float(np.mean(m[4:8]) / m[0] - 1.0)


def model_induction(p, f):
    isi = 1000.0 / f
    a = np.asarray(sm.rel_single_tm([i * isi for i in range(8)], *p), float)
    return float(np.mean(a[4:8]) / a[0] - 1.0)


def main() -> int:
    d = json.load(open(DATA))
    rows = []
    for r in d["connections"]:
        c = r.get("conditions", {}).get(CLAMP, {})
        if not all(str(int(f)) in c for f in TRAIN_F + [HELDOUT_F]):
            continue
        train = []
        ok = True
        for f in TRAIN_F:
            y = induction(c[str(int(f))].get("single_trials", []), N_FIT)
            if y is None:
                ok = False; break
            train.append((f, y))
        gt = induction(c[str(int(HELDOUT_F))].get("single_trials", []))
        if not ok or gt is None:
            continue

        def resid(p):
            return [model_induction(p, f) - y for f, y in train]
        p = least_squares(resid, sm.X0["single_tm"], bounds=sm.BOUNDS["single_tm"],
                          max_nfev=120).x
        pred = model_induction(p, HELDOUT_F)
        ind50 = dict(train)[50.0]
        rows.append({"pair_id": r["pair_id"], "type": r["connection_type"],
                     "meas100": gt, "pred100": pred, "resid": pred - gt,
                     "facilitating": ind50 > 0, "ind50": ind50})

    res = np.array([x["resid"] for x in rows])
    meas = np.array([x["meas100"] for x in rows])
    absres = np.abs(res)

    def med(mask):
        v = absres[mask]
        return round(float(np.median(v)), 4) if len(v) else None
    ex = np.array([str(x["type"]).split()[0] == "ex" for x in rows])   # presynaptic class
    fac = np.array([x["facilitating"] for x in rows])

    # structure: is there systematic bias, and does residual scale with depression?
    signed_median = float(np.median(res))
    # correlation of signed residual with measured depression (meas100)
    corr = float(np.corrcoef(res, meas)[0, 1]) if len(rows) > 2 else 0.0
    # for strongly-depressing synapses (meas100 < -0.3): does model under-predict depression?
    strong = meas < -0.3
    underpredict_frac = float(np.mean(res[strong] > 0)) if strong.any() else None

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="V-040 residual diagnostics")
    with reg.run("EXP-VF040", title="Diagnose the residual held-out model-error floor",
                 seed=0, params={"n_synapses": len(rows), "heldout_hz": HELDOUT_F}) as run:
        metrics = {
            "n_synapses": len(rows),
            "median_abs_residual": round(float(np.median(absres)), 4),
            "median_signed_residual_bias": round(signed_median, 4),
            "abs_residual_by_type": {"excitatory": med(ex), "inhibitory": med(~ex)},
            "abs_residual_by_dynamics": {"facilitating": med(fac), "depressing": med(~fac)},
            "corr_residual_vs_measured_depression": round(corr, 3),
            "strongly_depressing_underpredicted_fraction": underpredict_frac,
            "interpretation": None,
        }
        # honest interpretation
        structured = (abs(signed_median) > 0.05 or abs(corr) > 0.3)
        if structured and corr < -0.3:
            interp = ("STRUCTURED: residual correlates with measured depression "
                      "(the model systematically mispredicts strongly-depressing "
                      "synapses) -> a mechanism gap (e.g. saturating/fast depression "
                      "or release-site saturation), NOT pure noise.")
        elif structured:
            interp = ("STRUCTURED: systematic bias present -> a mechanism/metric gap, "
                      "not pure noise.")
        else:
            interp = ("UNSTRUCTURED: no strong systematic bias or correlation -> the "
                      "residual is largely noise/heterogeneity; more mechanism unlikely "
                      "to help without more precise data.")
        metrics["interpretation"] = interp
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"residual |{metrics['median_abs_residual']}| bias "
                    f"{metrics['median_signed_residual_bias']} corr-with-depression {corr:.2f}",
                    validated_against="biological_recording",
                    note=interp[:120])
        pth = reg.add_artifact(run, "exp_vf040.json")
        with open(pth, "w") as fh:
            json.dump({"metrics": metrics, "rows": rows}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(rows)} human synapses")
    print(f"  median |residual| held-out 100Hz = {metrics['median_abs_residual']}")
    print(f"  signed-residual bias (pred-meas)  = {signed_median:+.3f}")
    print(f"  |residual| by type: ex={metrics['abs_residual_by_type']['excitatory']} "
          f"in={metrics['abs_residual_by_type']['inhibitory']}")
    print(f"  |residual| by dynamics: facilitating={metrics['abs_residual_by_dynamics']['facilitating']} "
          f"depressing={metrics['abs_residual_by_dynamics']['depressing']}")
    print(f"  corr(signed residual, measured depression) = {corr:+.2f}")
    print(f"  strongly-depressing synapses under-predicted (model less depressed): "
          f"{underpredict_frac}")
    print(f"\n  DIAGNOSIS: {interp}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
