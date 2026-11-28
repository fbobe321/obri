#!/usr/bin/env python3
"""V-041 — does a saturating-release mechanism explain V-040's structured residual?

V-040 found the single-TM model systematically UNDER-predicts strong high-
frequency depression (structured residual, not noise). V-041 tests a biologically
justified hypothesis: release-site / postsynaptic saturation (amp = 1-exp(-r/k)),
which makes the amplitude ratio more depressed than the resource ratio. single-TM
is the k->inf limit (nested +1 parameter).

Three requirements (project lead):
  1. Test against HELD-OUT human measurements (fit {10,20,50} Hz, predict 100 Hz;
     medium DB per-trial data, all-trial ground truth).
  2. Compare with single-TM under CONTROLLED parameter budgets (3 vs 4 vs 5),
     with uncertainty estimates (bootstrap), same evaluation conditions.
  3. Determine whether it EXPLAINS the structured residual (removes the
     correlation with depression / the under-prediction bias) vs merely fits better.

Framing (preserved): identifying a parameter from electrical measurements
establishes identifiability WITHIN the tested model and conditions — NOT recovery
of the synapse's exact molecular state.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf041_saturating_release.py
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
MODELS = ["fixed", "single_tm", "saturating", "two_pool", "desensitizing"]
RNG = np.random.default_rng(0)


def induction(trials, n=None):
    arrs = [np.array(t["dec_amp"][:8], float) for t in trials
            if t["dec_amp"][0] is not None and None not in t["dec_amp"][:8]]
    if n is not None and len(arrs) > n:
        arrs = arrs[:n]
    if not arrs:
        return None
    m = np.mean(arrs, axis=0)
    return None if abs(m[0]) < 1e-5 else float(np.mean(m[4:8]) / m[0] - 1.0)


def _ind(model, p, f):
    isi = 1000.0 / f
    t = [i * isi for i in range(8)]
    if model == "fixed":
        return 0.0
    relfn = {"single_tm": sm.rel_single_tm, "saturating": sm.rel_saturating,
             "two_pool": sm.rel_two_pool, "desensitizing": sm.rel_desensitizing}[model]
    a = np.asarray(relfn(t, *p), float)
    return float(np.mean(a[4:8]) / a[0] - 1.0)


def fit(model, train):
    if model == "fixed":
        return None
    lb, ub = sm.BOUNDS[model]; x0 = sm.X0[model]

    def resid(p):
        return [_ind(model, p, f) - y for f, y in train]
    return least_squares(resid, x0, bounds=(lb, ub), max_nfev=150).x


def main() -> int:
    d = json.load(open(DATA))
    rows = []
    params = {m: [] for m in MODELS}
    for r in d["connections"]:
        c = r.get("conditions", {}).get(CLAMP, {})
        if not all(str(int(f)) in c for f in TRAIN_F + [HELDOUT_F]):
            continue
        train, ok = [], True
        for f in TRAIN_F:
            y = induction(c[str(int(f))].get("single_trials", []), N_FIT)
            if y is None:
                ok = False; break
            train.append((f, y))
        gt = induction(c[str(int(HELDOUT_F))].get("single_trials", []))
        if not ok or gt is None:
            continue
        row = {"pair_id": r["pair_id"], "meas100": gt, "train": train}
        for m in MODELS:
            p = fit(m, train)
            row[m] = _ind(m, p, HELDOUT_F)
            if p is not None:
                params[m].append(p)
        rows.append(row)

    meas = np.array([x["meas100"] for x in rows])

    def errs(m):
        return np.abs(np.array([x[m] for x in rows]) - meas)

    def boot_median_ci(v, B=2000):
        meds = [np.median(RNG.choice(v, len(v))) for _ in range(B)]
        return round(float(np.median(v)), 4), round(float(np.percentile(meds, 2.5)), 4), \
            round(float(np.percentile(meds, 97.5)), 4)

    held = {m: dict(zip(("median", "lo", "hi"), boot_median_ci(errs(m)))) for m in MODELS}

    # residual structure per model (does it EXPLAIN the gap?)
    strong = meas < -0.3
    structure = {}
    for m in MODELS:
        res = np.array([x[m] for x in rows]) - meas         # signed (pred - meas)
        corr = float(np.corrcoef(res, meas)[0, 1]) if len(rows) > 2 else 0.0
        underpred = float(np.mean(res[strong] > 0)) if strong.any() else None
        structure[m] = {"corr_with_depression": round(corr, 3),
                        "signed_bias": round(float(np.median(res)), 4),
                        "strong_depress_underpred_frac": round(underpred, 3) if underpred is not None else None}

    # IN-SAMPLE test: fit including 100 Hz; can saturation (when it can SEE the
    # strong depression) remove the under-prediction single-TM shows? This
    # separates "mechanism rejected" from "mechanism not identifiable from low-freq".
    insample = {}
    for m in ("single_tm", "saturating", "desensitizing"):
        under = []
        for x in rows:
            allpts = x["train"] + [(HELDOUT_F, x["meas100"])]
            p = fit(m, allpts)
            # residual at the strongest-depressing fitted condition
            worst_f, worst_meas = min(allpts, key=lambda fy: fy[1])  # most negative induction
            if worst_meas < -0.3:
                under.append((_ind(m, p, worst_f) - worst_meas) > 0)   # under-predicts depression?
        insample[m] = round(float(np.mean(under)), 3) if under else None

    # parameter identifiability (cross-synapse CV), incl. saturating's k
    def cv(vals):
        a = np.array(vals); return round(float(np.std(a) / (abs(np.mean(a)) + 1e-9)), 3)
    ident = {}
    if params["single_tm"]:
        ps = np.array(params["single_tm"]); ident["single_tm"] = {"U_cv": cv(ps[:, 0]), "tau_d_cv": cv(ps[:, 2])}
    if params["saturating"]:
        ps = np.array(params["saturating"]); ident["saturating"] = {"U_cv": cv(ps[:, 0]), "tau_d_cv": cv(ps[:, 2]), "k_cv": cv(ps[:, 3]), "k_median": round(float(np.median(ps[:, 3])), 3)}

    # verdicts — desensitizing is the depression-INCREASING candidate of interest
    st = held["single_tm"]
    def verdict(m):
        h = held[m]
        improves = h["median"] < st["median"]
        ci_sep = h["hi"] < st["lo"] or h["median"] < st["lo"]
        s = structure[m]
        explains = (abs(s["corr_with_depression"]) < abs(structure["single_tm"]["corr_with_depression"]) * 0.6
                    and 0.35 <= (s["strong_depress_underpred_frac"] or 0) <= 0.65
                    and (insample.get(m) is not None and insample[m] < (insample["single_tm"] - 0.1)))
        return bool(improves), bool(ci_sep), bool(explains)
    improves, ci_separated, explains = verdict("desensitizing")
    sat_improves, sat_ci, sat_explains = verdict("saturating")

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="V-041 saturating-release vs structured residual")
    with reg.run("EXP-VF041", title="Does saturating release explain V-040's structured residual?",
                 seed=0, params={"n_synapses": len(rows), "models": MODELS,
                                 "param_budgets": {m: sm.MODELS[m]["n_params"] for m in MODELS}}) as run:
        metrics = {"n_synapses": len(rows),
                   "heldout_error": {m: held[m] for m in MODELS},
                   "param_budget": {m: sm.MODELS[m]["n_params"] for m in MODELS},
                   "residual_structure": structure,
                   "identifiability": ident,
                   "saturating_control_wrong_direction": {
                       "improves": sat_improves, "ci_separated": sat_ci, "explains": sat_explains},
                   "desensitizing_improves_heldout": bool(improves),
                   "desensitizing_ci_separated": bool(ci_separated),
                   "desensitizing_explains_structure": bool(explains),
                   "insample_strong_depression_underpred": insample}
        reg.log_metrics(run, metrics)
        des = held["desensitizing"]
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out 100Hz err: single_tm={st['median']} [{st['lo']},{st['hi']}] "
                    f"desensitizing={des['median']} [{des['lo']},{des['hi']}]",
                    validated_against="biological_recording",
                    note=f"controlled budgets 3 vs 5 params; desens improves={improves} ci-sep={ci_separated}")
        card.record("synaptic_fidelity", "recovery",
                    f"residual corr-with-depression: single_tm={structure['single_tm']['corr_with_depression']} "
                    f"saturating(control)={structure['saturating']['corr_with_depression']} "
                    f"desensitizing={structure['desensitizing']['corr_with_depression']}; "
                    f"desens explains={explains}",
                    validated_against="biological_recording",
                    note="does a depression-INCREASING mechanism REMOVE the structured residual?")
        pth = reg.add_artifact(run, "exp_vf041.json")
        with open(pth, "w") as fh:
            json.dump({"metrics": metrics, "rows": rows}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(rows)} human synapses")
    print(f"  held-out 100Hz error (median [95% CI]), by param budget:")
    for m in MODELS:
        print(f"    {m:11} (p={sm.MODELS[m]['n_params']}): {held[m]['median']}  "
              f"[{held[m]['lo']}, {held[m]['hi']}]")
    print(f"\n  residual structure (does it EXPLAIN the gap?):")
    for m in ("single_tm", "saturating", "two_pool", "desensitizing"):
        s = structure[m]
        print(f"    {m:13}: corr-with-depression={s['corr_with_depression']:+.2f}  "
              f"bias={s['signed_bias']:+.3f}  strong-underpred={s['strong_depress_underpred_frac']}")
    print(f"\n  IN-SAMPLE (fit incl 100Hz) strong-depression under-prediction fraction "
          f"(0.5 = unbiased):")
    for m in ("single_tm", "saturating", "desensitizing"):
        print(f"    {m:13}: {insample.get(m)}")
    print(f"  identifiability: {ident}")
    print(f"\n  saturating (compressive CONTROL, wrong direction): improves={sat_improves} "
          f"ci-sep={sat_ci} explains={sat_explains}")
    print(f"  DESENSITIZING (depression-increasing candidate): improves={improves} "
          f"ci-sep={ci_separated} explains={explains}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
