#!/usr/bin/env python3
"""V-045 — does a DIFFERENT mechanism CLASS than desensitization explain V-040's
structured residual (amplitudes don't drop ENOUGH at HIGH frequency)?

Background (ESTABLISHED, not re-derived here):
  * V-040: single-TM UNDER-predicts strong 100 Hz depression (structured residual,
    corr(residual, depression) ~ -0.31; ~77-93% of strongly-depressing synapses
    under-predicted).
  * V-041/V-042b: postsynaptic desensitization (fixed-fraction, release-coupled,
    and jointly-tied variants) is directionally correct but INSUFFICIENT on
    held-out data; even the IN-SAMPLE control (fit INCLUDING 100 Hz) still
    under-predicts strong depression ~90% -> the model FORM, not low-freq
    identifiability, is the limit. two_pool (SLOW extra timescale) does not help.

V-045 tests two biologically justified candidates that live OUTSIDE the
desensitization class, both nested to single_tm at a limiting parameter:
  * fast_refractory (5p): a FAST, MULTIPLICATIVE second depression variable
    (release-site refractoriness / two-step priming, tau_r ~ 10-50 ms). Distinct
    from two_pool's ADDITIVE slow pool: it bites specifically when ISI < tau_r, so
    it adds HIGH-FREQUENCY-specific depression. f -> 0 => single_tm.
  * use_dependent (5p): the baseline release probability U itself declines with
    recent release (Ca-channel inactivation / high-Pr pool run-down) and recovers
    with tau_u, feeding back through U_eff into the TM recursion. g -> 0 => single_tm.

Requirements (unchanged across the V-04x line):
  1. HELD-OUT human measurements (fit {10,20,50} Hz induction, predict 100 Hz;
     57 human temporal-cortex synapses, Allen Synaptic Physiology medium DB).
  2. CONTROLLED parameter budgets (single_tm 3p baseline vs new 5p candidates vs
     the already-rejected desensitizing 5p / two_pool 5p) with bootstrap 95% CIs
     on held-out median |error| AND a PAIRED bootstrap delta vs single_tm.
  3. EXPLAINS (removes the structured residual: corr-with-depression and
     strong-depression under-prediction fraction) vs merely FITS BETTER, PLUS the
     IN-SAMPLE control: when the model can SEE the 100 Hz point, can its FORM
     represent the strong depression at all?

Framing (preserved): constraining or rejecting a mechanism from these ELECTRICAL
measurements establishes identifiability WITHIN the tested models + conditions,
NOT recovery of the synapse's molecular state. Negative results are kept honestly.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf045_fast_depression.py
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
# controlled ladder of budgets; new V-045 candidates alongside the prior baselines:
MODELS = ["fixed", "single_tm", "fast_refractory", "use_dependent",
          "desensitizing", "two_pool"]
NEW = ["fast_refractory", "use_dependent"]          # the V-045 candidates under test
RELFN = {"single_tm": sm.rel_single_tm, "two_pool": sm.rel_two_pool,
         "desensitizing": sm.rel_desensitizing,
         "fast_refractory": sm.rel_fast_refractory,
         "use_dependent": sm.rel_use_dependent}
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

    # paired bootstrap: does each candidate BEAT single_tm on the SAME synapses?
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
              for m in NEW + ["desensitizing", "two_pool"]}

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

    # IN-SAMPLE control: fit INCLUDING 100 Hz. If a candidate STILL under-predicts
    # the strongest depression when it can SEE it, the model FORM cannot represent
    # it (rejected), not merely unidentifiable from low-freq data.
    insample = {}
    for m in ["single_tm"] + NEW + ["desensitizing"]:
        under = []
        for x in rows:
            allpts = x["train"] + [(HELDOUT_F, x["meas100"])]
            p = fit(m, allpts)
            worst_f, worst_meas = min(allpts, key=lambda fy: fy[1])  # most negative induction
            if worst_meas < -0.3:
                under.append((_ind(m, p, worst_f) - worst_meas) > 0)   # under-predicts depression?
        insample[m] = round(float(np.mean(under)), 3) if under else None

    # parameter identifiability (cross-synapse CV) of the new mechanism parameters
    def cv(vals):
        a = np.array(vals); return round(float(np.std(a) / (abs(np.mean(a)) + 1e-9)), 3)
    ident = {}
    if params["fast_refractory"]:
        ps = np.array(params["fast_refractory"])
        ident["fast_refractory"] = {"U_cv": cv(ps[:, 0]), "tau_d_cv": cv(ps[:, 2]),
                                    "f_cv": cv(ps[:, 3]), "f_median": round(float(np.median(ps[:, 3])), 3),
                                    "tau_r_cv": cv(ps[:, 4]), "tau_r_median": round(float(np.median(ps[:, 4])), 2)}
    if params["use_dependent"]:
        ps = np.array(params["use_dependent"])
        ident["use_dependent"] = {"U_cv": cv(ps[:, 0]), "tau_d_cv": cv(ps[:, 2]),
                                  "g_cv": cv(ps[:, 3]), "g_median": round(float(np.median(ps[:, 3])), 3),
                                  "tau_u_cv": cv(ps[:, 4]), "tau_u_median": round(float(np.median(ps[:, 4])), 2)}

    # verdicts — EXPLAINS requires held-out improvement with CI separation AND the
    # structured residual removed AND the in-sample form able to represent it.
    st = held["single_tm"]
    s_single = structure["single_tm"]

    def verdict(m):
        h = held[m]
        improves = h["median"] < st["median"]
        ci_sep = paired[m]["hi"] < 0.0 if m in paired else (h["hi"] < st["lo"])
        s = structure[m]
        explains = (abs(s["corr_with_depression"]) < abs(s_single["corr_with_depression"]) * 0.6
                    and 0.35 <= (s["strong_depress_underpred_frac"] or 0) <= 0.65
                    and (insample.get(m) is not None and insample[m] < (insample["single_tm"] - 0.1)))
        return bool(improves), bool(ci_sep), bool(explains)

    verdicts = {m: dict(zip(("improves", "ci_separated", "explains"), verdict(m))) for m in NEW}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="V-045 fast release-site refractoriness / use-dependent Pr vs structured residual")
    with reg.run("EXP-VF045", title="Does a non-desensitization mechanism explain V-040's high-freq residual?",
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
        fr = held["fast_refractory"]; ud = held["use_dependent"]
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"held-out 100Hz err: single_tm={st['median']} [{st['lo']},{st['hi']}] "
                    f"fast_refractory(5p)={fr['median']} [{fr['lo']},{fr['hi']}] "
                    f"use_dependent(5p)={ud['median']} [{ud['lo']},{ud['hi']}]",
                    validated_against="biological_recording",
                    note=f"controlled budgets 3 vs 5 params; paired delta fast_refractory={paired['fast_refractory']}")
        card.record("synaptic_fidelity", "recovery",
                    f"residual corr-with-depression: single_tm={s_single['corr_with_depression']} "
                    f"fast_refractory={structure['fast_refractory']['corr_with_depression']} "
                    f"use_dependent={structure['use_dependent']['corr_with_depression']}; "
                    f"fast_refractory explains={verdicts['fast_refractory']['explains']} "
                    f"in-sample underpred single_tm={insample['single_tm']} "
                    f"fast_refractory={insample['fast_refractory']}",
                    validated_against="biological_recording",
                    note="does a FAST / use-dependent (non-desensitization) mechanism REMOVE the structured residual?")
        pth = reg.add_artifact(run, "exp_vf045.json")
        with open(pth, "w") as fh:
            json.dump({"metrics": metrics, "rows": rows}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(rows)} human synapses")
    print(f"  held-out 100Hz error (median [95% CI]), by param budget:")
    for m in MODELS:
        print(f"    {m:16} (p={sm.MODELS[m]['n_params']}): {held[m]['median']}  "
              f"[{held[m]['lo']}, {held[m]['hi']}]")
    print(f"\n  paired delta of median |error| vs single_tm (negative = better; CI excludes 0 => separated):")
    for m in NEW + ["desensitizing", "two_pool"]:
        p = paired[m]
        print(f"    {m:16}: {p['delta_vs_single_tm']:+.4f}  [{p['lo']:+.4f}, {p['hi']:+.4f}]")
    print(f"\n  residual structure (does it EXPLAIN the gap?):")
    for m in ["single_tm"] + NEW + ["desensitizing", "two_pool"]:
        s = structure[m]
        print(f"    {m:16}: corr-with-depression={s['corr_with_depression']:+.2f}  "
              f"bias={s['signed_bias']:+.3f}  strong-underpred={s['strong_depress_underpred_frac']}")
    print(f"\n  IN-SAMPLE control (fit incl 100Hz) strong-depression under-prediction fraction (0.5 = unbiased):")
    for m in ["single_tm"] + NEW + ["desensitizing"]:
        print(f"    {m:16}: {insample.get(m)}")
    print(f"\n  identifiability (new mechanism params): {ident}")
    print(f"\n  VERDICTS (improves / ci-separated / explains):")
    for m in NEW:
        v = verdicts[m]
        print(f"    {m:16}: improves={v['improves']}  ci-sep={v['ci_separated']}  explains={v['explains']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
