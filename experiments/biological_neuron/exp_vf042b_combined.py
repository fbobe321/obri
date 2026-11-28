#!/usr/bin/env python3
"""V-042(b) — does a BETTER-CONSTRAINED / COMBINED depression-increasing mechanism
explain V-040's structured residual on HELD-OUT human measurements?

Background:
  * V-040: single-TM UNDER-predicts strong 100 Hz depression (structured residual,
    corr(residual, depression) ~ -0.31; ~77% of strongly-depressing synapses
    under-predicted).
  * V-041: saturating release ELIMINATED (compressive, wrong direction). A
    desensitization add-on (release x D, D drops a FIXED fraction per spike) was
    directionally correct but INSUFFICIENT (held-out CIs overlapped single-TM;
    structure only partially removed).
  * V-042(a): the 100 Hz residual is MECHANISTIC, not a deconvolution artifact.

This experiment (V-042b) tests a genuinely COUPLED combined mechanism and a
jointly-constrained reduced variant:
  * combined (5p): TM release depletion r=u*x multiplied by a desensitization
    factor D that is driven down in proportion to the transmitter RELEASED
    (D <- D*(1 - d*r)), not by a fixed fraction — so depletion and desensitization
    are mechanistically coupled. single_tm is the d->0 limit.
  * combined_tied (4p): same, with desensitization recovery TIED to the vesicle
    recovery timescale (tau_des = tau_d) to remove the tau_des/tau_d redundancy
    that low-frequency data cannot resolve. A better-constrained 4-param model.

Three requirements (unchanged from V-041):
  1. HELD-OUT human measurements (fit {10,20,50} Hz induction, predict 100 Hz).
  2. CONTROLLED parameter budgets (single_tm 3p vs desensitizing 5p vs combined 5p
     vs combined_tied 4p) with bootstrap 95% CIs on held-out median |error|.
  3. Decide EXPLAINS (removes the structured residual: corr-with-depression and
     strong-depression under-prediction) vs merely FITS BETTER.

Framing (preserved): constraining/rejecting a mechanism from these ELECTRICAL
measurements establishes identifiability WITHIN the tested model + conditions, NOT
recovery of the synapse's molecular state. Negative results are preserved honestly.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf042b_combined.py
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
# controlled ladder of parameter budgets (depression-increasing candidates in bold):
#   single_tm 3p (baseline) | desensitizing 5p (V-041) | combined 5p | combined_tied 4p
MODELS = ["fixed", "single_tm", "desensitizing", "combined_tied", "combined", "two_pool"]
RELFN = {"single_tm": sm.rel_single_tm, "saturating": sm.rel_saturating,
         "two_pool": sm.rel_two_pool, "desensitizing": sm.rel_desensitizing,
         "combined": sm.rel_combined, "combined_tied": sm.rel_combined_tied}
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
    a = np.asarray(RELFN[model](t, *p), float)
    return float(np.mean(a[4:8]) / a[0] - 1.0)


def fit(model, train):
    if model == "fixed":
        return None
    lb, ub = sm.BOUNDS[model]; x0 = sm.X0[model]

    def resid(p):
        return [_ind(model, p, f) - y for f, y in train]
    return least_squares(resid, x0, bounds=(lb, ub), max_nfev=200).x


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

    # paired bootstrap: does combined/combined_tied/desensitizing BEAT single_tm
    # on the SAME synapses? (delta of median |error| vs single_tm, 95% CI)
    def paired_delta_ci(m, B=2000):
        em, es = errs(m), errs("single_tm")
        n = len(em); idx = np.arange(n)
        d0 = float(np.median(em) - np.median(es))
        deltas = []
        for _ in range(B):
            s = RNG.choice(idx, n)
            deltas.append(np.median(em[s]) - np.median(es[s]))
        return (round(d0, 4), round(float(np.percentile(deltas, 2.5)), 4),
                round(float(np.percentile(deltas, 97.5)), 4))
    paired = {m: dict(zip(("delta_vs_single_tm", "lo", "hi"), paired_delta_ci(m)))
              for m in ("desensitizing", "combined_tied", "combined")}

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

    # IN-SAMPLE test: fit including 100 Hz. If the mechanism, when it can SEE the
    # strong depression, STILL under-predicts it, the model form cannot represent
    # it (rejected) rather than merely being unidentifiable from low-freq data.
    insample = {}
    for m in ("single_tm", "desensitizing", "combined_tied", "combined"):
        under = []
        for x in rows:
            allpts = x["train"] + [(HELDOUT_F, x["meas100"])]
            p = fit(m, allpts)
            worst_f, worst_meas = min(allpts, key=lambda fy: fy[1])  # most negative induction
            if worst_meas < -0.3:
                under.append((_ind(m, p, worst_f) - worst_meas) > 0)   # under-predicts depression?
        insample[m] = round(float(np.mean(under)), 3) if under else None

    # parameter identifiability (cross-synapse CV) of the coupling parameter d
    def cv(vals):
        a = np.array(vals); return round(float(np.std(a) / (abs(np.mean(a)) + 1e-9)), 3)
    ident = {}
    for m in ("single_tm", "combined_tied", "combined"):
        if params[m]:
            ps = np.array(params[m])
            e = {"U_cv": cv(ps[:, 0]), "tau_d_cv": cv(ps[:, 2])}
            if m in ("combined", "combined_tied"):
                e["d_cv"] = cv(ps[:, 3]); e["d_median"] = round(float(np.median(ps[:, 3])), 3)
            ident[m] = e

    # verdicts — EXPLAINS requires: held-out improvement AND structure removed AND
    # in-sample able to represent the strong depression.
    st = held["single_tm"]
    s_single = structure["single_tm"]

    def verdict(m):
        h = held[m]
        improves = h["median"] < st["median"]
        # CI separation: paired delta CI strictly below 0 is the honest test
        ci_sep = paired[m]["hi"] < 0.0 if m in paired else (h["hi"] < st["lo"])
        s = structure[m]
        explains = (abs(s["corr_with_depression"]) < abs(s_single["corr_with_depression"]) * 0.6
                    and 0.35 <= (s["strong_depress_underpred_frac"] or 0) <= 0.65
                    and (insample.get(m) is not None and insample[m] < (insample["single_tm"] - 0.1)))
        return bool(improves), bool(ci_sep), bool(explains)

    verdicts = {m: dict(zip(("improves", "ci_separated", "explains"), verdict(m)))
                for m in ("desensitizing", "combined_tied", "combined")}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="V-042b combined release-depletion + desensitization vs structured residual")
    with reg.run("EXP-VF042B", title="Does a combined depression-increasing mechanism explain the structured residual?",
                 seed=0, params={"n_synapses": len(rows), "models": MODELS,
                                 "param_budgets": {m: sm.MODELS[m]["n_params"] for m in MODELS}}) as run:
        metrics = {"n_synapses": len(rows),
                   "heldout_error": {m: held[m] for m in MODELS},
                   "param_budget": {m: sm.MODELS[m]["n_params"] for m in MODELS},
                   "paired_delta_vs_single_tm": paired,
                   "residual_structure": structure,
                   "identifiability": ident,
                   "insample_strong_depression_underpred": insample,
                   "verdicts": verdicts}
        reg.log_metrics(run, metrics)
        cb = held["combined"]; ct = held["combined_tied"]
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out 100Hz err: single_tm={st['median']} [{st['lo']},{st['hi']}] "
                    f"combined_tied(4p)={ct['median']} [{ct['lo']},{ct['hi']}] "
                    f"combined(5p)={cb['median']} [{cb['lo']},{cb['hi']}]",
                    validated_against="biological_recording",
                    note=f"controlled budgets 3/4/5 params; paired delta combined={paired['combined']}")
        card.record("synaptic_fidelity", "recovery",
                    f"residual corr-with-depression: single_tm={s_single['corr_with_depression']} "
                    f"combined_tied={structure['combined_tied']['corr_with_depression']} "
                    f"combined={structure['combined']['corr_with_depression']}; "
                    f"combined explains={verdicts['combined']['explains']}",
                    validated_against="biological_recording",
                    note="does a COUPLED depression-increasing mechanism REMOVE the structured residual?")
        pth = reg.add_artifact(run, "exp_vf042b.json")
        with open(pth, "w") as fh:
            json.dump({"metrics": metrics, "rows": rows}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(rows)} human synapses")
    print(f"  held-out 100Hz error (median [95% CI]), by param budget:")
    for m in MODELS:
        print(f"    {m:14} (p={sm.MODELS[m]['n_params']}): {held[m]['median']}  "
              f"[{held[m]['lo']}, {held[m]['hi']}]")
    print(f"\n  paired delta of median |error| vs single_tm (negative = better; CI excludes 0 => separated):")
    for m in ("desensitizing", "combined_tied", "combined"):
        p = paired[m]
        print(f"    {m:14}: {p['delta_vs_single_tm']:+.4f}  [{p['lo']:+.4f}, {p['hi']:+.4f}]")
    print(f"\n  residual structure (does it EXPLAIN the gap?):")
    for m in ("single_tm", "desensitizing", "combined_tied", "combined", "two_pool"):
        s = structure[m]
        print(f"    {m:14}: corr-with-depression={s['corr_with_depression']:+.2f}  "
              f"bias={s['signed_bias']:+.3f}  strong-underpred={s['strong_depress_underpred_frac']}")
    print(f"\n  IN-SAMPLE (fit incl 100Hz) strong-depression under-prediction fraction (0.5 = unbiased):")
    for m in ("single_tm", "desensitizing", "combined_tied", "combined"):
        print(f"    {m:14}: {insample.get(m)}")
    print(f"\n  identifiability (coupling param d): {ident}")
    print(f"\n  VERDICTS (improves / ci-separated / explains):")
    for m in ("desensitizing", "combined_tied", "combined"):
        v = verdicts[m]
        print(f"    {m:14}: improves={v['improves']}  ci-sep={v['ci_separated']}  explains={v['explains']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
