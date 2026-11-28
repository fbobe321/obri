#!/usr/bin/env python3
"""V-043 — richer neuron model for the EXP-NF01 fidelity gaps (PRD v1.4 follow-up).

EXP-NF01 exposed three gaps on human cell 676839274: (1) active subthreshold
behaviour (passive residual 8.6x the biological noise floor), (2) under-captured
sustained-firing adaptation, (3) catastrophic over-firing on a strong ramp. This
experiment asks which biologically justified mechanism explains gaps (2)/(3), and
— per the project lead's critical requirement — whether any improvement carries
over to HELD-OUT recordings WITHOUT degrading what already works (in-range
counts). It deliberately separates a FITTING limitation from a MISSING mechanism:

  M1  AdEx, spike-count fit            (= the EXP-NF01 baseline)
  M2  AdEx, adaptation-AWARE fit       (same model, better objective — is the gap
                                        just a fitting limitation?)
  M3  AdEx + adaptive threshold (AdEx-AT), adaptation-aware fit  (new mechanism:
                                        Na slow-inactivation accommodation; is the
                                        gap a MISSING mechanism?)

The ramp is NEVER used for fitting (fit on long-square only, predict the ramp).
We do NOT assert the ramp gap is depolarisation block specifically — AdEx-AT is
an accommodation mechanism; we test whether it generalizes.

Gap (1) is addressed by a diagnostic (what conductance class does the subthreshold
residual implicate?), not a refit — a focused, honest step, not a claim.

Usage:  .venv/bin/python experiments/V-043/exp_v043_richer_neuron.py
"""

from __future__ import annotations

import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nwb_loader, reconstruction as rec    # noqa: E402
from projectv.cellular import traces                             # noqa: E402
from projectv.validation import functional as fn                 # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402
from projectv.validation.fitting import fit_spike_model          # noqa: E402

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    return ("noise" if "NSD" in s else "ramp" if ("RP25" in s or "RAMP" in s)
            else "longsq" if "LSFINEST" in s else "subthr" if "SUBTHRESHOLD" in s else "other")


def downsample(sw):
    factor = max(1, int(round(sw.rate_hz / TARGET_RATE)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float); v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    return {"i": i[:n], "v": v[:n], "rate": rate, "dt_s": 1.0 / rate, "amp": round(sw.amp_pA),
            "dur_s": sw.dur_s, "onset_s": sw.onset_s,
            "bio_idx": traces.spike_indices_from_v(v[:n], rate),
            "nbio": int(len(traces.spike_indices_from_v(v[:n], rate)))}


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV
    g: dict[str, list] = {}
    for sw in cell.sweeps:
        g.setdefault(classify(sw.stim_name), []).append(downsample(sw))
    longsq = sorted(g.get("longsq", []), key=lambda s: s["amp"])
    ramp, noise = g.get("ramp", []), g.get("noise", [])

    def adex_idx(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    def adexat_idx(x, s):
        return traces.simulate_adex_at_trace(s["i"], s["dt_s"], passive, *x)[1]

    AD_B = list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                    [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0]))
    AT_B = AD_B + [(0.0, 20.0), (20.0, 2000.0)]

    # Derivative-free global fit (differential evolution): the integer spike-count
    # objective has NO usable numerical gradient, so gradient methods stall at the
    # seed. Shared, tested fitter (projectv/validation/fitting.py).
    def fit(train, idx_fn, bounds, adapt_w=0.0, maxiter=6, popsize=4):
        return fit_spike_model(train, idx_fn, bounds, adapt_weight=adapt_w,
                               maxiter=maxiter, popsize=popsize)

    ADAPT_W = 8.0
    models = {
        "M1_adex_count": (adex_idx, AD_B, 0.0),
        "M2_adex_adaptfit": (adex_idx, AD_B, ADAPT_W),
        "M3_adexat_adaptfit": (adexat_idx, AT_B, ADAPT_W),
    }

    # Single interleaved split: fit on train (6), hold out in-range counts (5);
    # the RAMP is held out from EITHER split, so one fit serves both tests.
    test_idx = list(range(1, len(longsq), 2))
    cv_test = [longsq[i] for i in test_idx]
    cv_train = [longsq[i] for i in range(len(longsq)) if i not in test_idx]

    full_fit = {name: fit(cv_train, idx_fn, bounds, aw)
                for name, (idx_fn, bounds, aw) in models.items()}

    ramp_rate_bio = float(np.mean([s["nbio"] / s["dur_s"] for s in ramp])) if ramp else None
    ramp_out, adapt_out, inrange = {}, {}, {}
    for name, (idx_fn, _b, _a) in models.items():
        p = full_fit[name]
        rr = [len(idx_fn(p, s)) / s["dur_s"] for s in ramp]
        ramp_out[name] = round(float(np.mean(rr)), 2) if rr else None
        a = [fn.isi_adaptation_index(idx_fn(p, s) / s["rate"]) for s in cv_test if s["nbio"] >= 4]
        a = [x for x in a if x is not None]
        adapt_out[name] = round(float(np.median(a)), 3) if a else None
        errs = [abs(len(idx_fn(p, s)) - s["nbio"]) for s in cv_test]
        inrange[name] = round(float(np.median(errs)), 2)
    bio_adapt = [fn.isi_adaptation_index(s["bio_idx"] / s["rate"]) for s in cv_test if s["nbio"] >= 4]
    bio_adapt = round(float(np.median([x for x in bio_adapt if x is not None])), 3)

    # ---- gap (1) diagnostic: what does the subthreshold residual implicate? ---
    sub_diag = None
    if noise:
        res_v_corr, res_dvdt_corr = [], []
        for s in noise:
            V = traces.simulate_passive_trace(s["i"], s["dt_s"], passive)
            n = min(len(V), len(s["v"]))
            resid = V[:n] - s["v"][:n]                    # model - bio
            vb = s["v"][:n]
            dv = np.gradient(vb)
            if np.std(resid) > 0 and np.std(vb) > 0:
                res_v_corr.append(float(np.corrcoef(resid, vb)[0, 1]))
            if np.std(resid) > 0 and np.std(dv) > 0:
                res_dvdt_corr.append(float(np.corrcoef(resid, dv)[0, 1]))
        sub_diag = {"resid_vs_voltage_corr": round(float(np.median(res_v_corr)), 3) if res_v_corr else None,
                    "resid_vs_dvdt_corr": round(float(np.median(res_dvdt_corr)), 3) if res_dvdt_corr else None}

    # ---- verdicts (held-out, non-degradation) --------------------------------
    base_ramp = ramp_out["M1_adex_count"]
    base_inrange = inrange["M1_adex_count"]

    def closes_ramp(name):
        return ramp_out[name] is not None and ramp_rate_bio is not None and \
            ramp_out[name] < 0.5 * base_ramp          # at least halves the over-firing
    def degrades_inrange(name):
        return inrange[name] > base_inrange + 1.0     # >1 spike worse than baseline

    verdicts = {name: {"ramp_rate_hz": ramp_out[name], "inrange_count_err": inrange[name],
                       "adaptation": adapt_out[name],
                       "closes_ramp_gap": closes_ramp(name),
                       "degrades_inrange": degrades_inrange(name)}
                for name in models}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"V-043 richer neuron model ({cell.specimen})")
    with reg.run("V-043", title="Richer neuron model vs EXP-NF01 gaps (held-out, non-degradation)",
                 seed=0, params={"specimen": cell.specimen, "adapt_weight": ADAPT_W,
                                 "n_longsq": len(longsq), "n_ramp": len(ramp)}) as run:
        metrics = {"cell": cell.specimen, "bio_ramp_rate_hz": ramp_rate_bio,
                   "bio_adaptation": bio_adapt, "verdicts": verdicts,
                   "subthreshold_residual_diagnostic": sub_diag,
                   "fitted_params": {k: list(v) for k, v in full_fit.items()}}
        reg.log_metrics(run, metrics)
        for name in models:
            v = verdicts[name]
            card.record("functional_fidelity", name,
                        f"ramp={v['ramp_rate_hz']}Hz (bio {ramp_rate_bio}) "
                        f"inrange_err={v['inrange_count_err']} adapt={v['adaptation']}",
                        validated_against="biological_recording",
                        note=f"closes_ramp={v['closes_ramp_gap']} degrades_inrange={v['degrades_inrange']}")
        p = reg.add_artifact(run, "exp_v043.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print(f"  bio: ramp rate {ramp_rate_bio} Hz, within-step adaptation {bio_adapt}")
    print(f"\n  {'model':20} {'ramp Hz':>8} {'inrange_err':>11} {'adapt':>7} {'closes_ramp':>11} {'degrades':>9}")
    for name in models:
        v = verdicts[name]
        print(f"  {name:20} {str(v['ramp_rate_hz']):>8} {str(v['inrange_count_err']):>11} "
              f"{str(v['adaptation']):>7} {str(v['closes_ramp_gap']):>11} {str(v['degrades_inrange']):>9}")
    print(f"\n  (bio ramp {ramp_rate_bio} Hz, bio adaptation {bio_adapt}; adaptation <0 = slowing)")
    if sub_diag:
        print(f"  subthreshold residual diagnostic: corr(resid,V)={sub_diag['resid_vs_voltage_corr']} "
              f"corr(resid,dV/dt)={sub_diag['resid_vs_dvdt_corr']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
