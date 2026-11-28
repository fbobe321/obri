#!/usr/bin/env python3
"""V-044 — constrain the ramp-accommodation mechanism with ramp data (PRD v1.4).

V-043 found the ramp over-firing is NOT closed by an adaptive-threshold
accommodation mechanism when it is fit only to long-square STEP data — the
accommodation regime is not identifiable from steps. V-044 tests the direct
consequence: if we INCLUDE a ramp in training, does the accommodation mechanism
then predict a HELD-OUT ramp without degrading step fidelity?

PART A — ramp-accommodation identifiability. Cell 676839274 has 2 identical ramp
sweeps. We fit three models and evaluate on held-out ramp2 (rate) + held-out
interleaved step counts:
  M_adex            AdEx, fit to steps              (no accommodation mechanism)
  M_at_steps        AdEx+adaptive-threshold, steps  (= V-043: over-fires ramp)
  M_at_steps_ramp   AdEx+adaptive-threshold, steps + ramp1  (accommodation now
                    constrained by ramp data) -> does it predict held-out ramp2?

PART B — subthreshold outward conductance. The EXP-NF01 noise residual correlates
with voltage (0.95). Fit a 1-parameter depolarisation-activated outward rectifier
on subthreshold STEPS, then test on held-out NOISE: does the 1.77 mV residual
shrink toward the 0.206 mV biological floor WITHOUT degrading the step fit?

Preserves EXP-NF01/V-043 framing: identifiability within the tested model +
conditions, not recovery of the cell's molecular state.

Usage:  .venv/bin/python experiments/V-044/exp_v044_accommodation.py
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
from projectv.validation.fitting import fit_spike_model          # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402
from scipy.optimize import minimize_scalar                       # noqa: E402

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    return ("noise" if "NSD" in s else "ramp" if ("RP25" in s or "RAMP" in s)
            else "longsq" if "LSFINEST" in s else "subthr" if "SUBTHRESHOLD" in s else "other")


def downsample(sw, target_rate):
    factor = max(1, int(round(sw.rate_hz / target_rate)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float); v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    bio_idx = traces.spike_indices_from_v(v[:n], rate)
    return {"i": i[:n], "v": v[:n], "rate": rate, "dt_s": 1.0 / rate, "amp": round(sw.amp_pA),
            "dur_s": sw.dur_s, "onset_s": sw.onset_s, "bio_idx": bio_idx, "nbio": int(len(bio_idx))}


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV
    g: dict[str, list] = {}
    for sw in cell.sweeps:
        g.setdefault(classify(sw.stim_name), []).append(sw)
    longsq = sorted((downsample(s, 10000.0) for s in g.get("longsq", [])), key=lambda s: s["amp"])
    subthr = [downsample(s, 10000.0) for s in g.get("subthr", [])]
    ramps = g.get("ramp", [])
    noise = [downsample(s, 10000.0) for s in g.get("noise", [])]
    if len(ramps) < 2 or len(longsq) < 5:
        print("cell lacks ramp repeats / long-square"); return 1

    ramp1_fit = downsample(ramps[0], 5000.0)         # cheaper rate for fitting
    ramp2 = downsample(ramps[1], 10000.0)            # held-out, full rate
    test_idx = list(range(1, len(longsq), 2))
    step_test = [longsq[i] for i in test_idx]
    step_train = [longsq[i] for i in range(len(longsq)) if i not in test_idx]

    def adex_idx(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    def adexat_idx(x, s):
        return traces.simulate_adex_at_trace(s["i"], s["dt_s"], passive, *x)[1]

    AD_B = list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                    [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0]))
    AT_B = AD_B + [(0.0, 20.0), (20.0, 2000.0)]

    # ---- PART A fits ----------------------------------------------------
    # 1) fit the AdEx core to steps; 2) with the core fixed, fit ONLY the 2
    # accommodation params (vt_jump, tau_vt) to steps-only vs steps+ramp. Fitting
    # just the accommodation params against the ramp is cheap and isolates the
    # identifiability question directly (does ramp data constrain accommodation?).
    m_adex = fit_spike_model(step_train, adex_idx, AD_B, maxiter=6, popsize=4)
    core = list(m_adex)
    ACC_B = [(0.0, 20.0), (20.0, 2000.0)]

    def at_fixed(acc, s):
        return traces.simulate_adex_at_trace(s["i"], s["dt_s"], passive,
                                             *core, acc[0], acc[1])[1]
    acc_steps = fit_spike_model(step_train, at_fixed, ACC_B, maxiter=6, popsize=6)
    acc_ramp = fit_spike_model(step_train + [ramp1_fit], at_fixed, ACC_B, maxiter=6, popsize=6)
    m_at_steps = core + list(acc_steps)
    m_at_ramp = core + list(acc_ramp)

    def ramp2_rate(idx_fn, p):
        return round(len(idx_fn(p, ramp2)) / ramp2["dur_s"], 2)

    def step_err(idx_fn, p):
        return round(float(np.median([abs(len(idx_fn(p, s)) - s["nbio"]) for s in step_test])), 2)

    bio_ramp2 = round(ramp2["nbio"] / ramp2["dur_s"], 2)
    partA = {
        "bio_ramp2_rate_hz": bio_ramp2,
        "M_adex_steps": {"ramp2_rate_hz": ramp2_rate(adex_idx, m_adex),
                         "heldout_step_err": step_err(adex_idx, m_adex)},
        "M_at_steps": {"ramp2_rate_hz": ramp2_rate(adexat_idx, m_at_steps),
                       "heldout_step_err": step_err(adexat_idx, m_at_steps)},
        "M_at_steps_ramp": {"ramp2_rate_hz": ramp2_rate(adexat_idx, m_at_ramp),
                            "heldout_step_err": step_err(adexat_idx, m_at_ramp)},
    }
    base_err = partA["M_adex_steps"]["heldout_step_err"]
    r = partA["M_at_steps_ramp"]
    partA["verdict"] = {
        "ramp_closed": bool(r["ramp2_rate_hz"] < 0.5 * partA["M_at_steps"]["ramp2_rate_hz"]),
        "near_biological": bool(r["ramp2_rate_hz"] <= max(2.0, 3 * bio_ramp2)),
        "degrades_steps": bool(r["heldout_step_err"] > base_err + 1.0),
    }

    # ---- PART B: subthreshold outward rectifier -------------------------
    partB = None
    if noise and subthr:
        def step_rmse(gr):
            e = []
            for s in subthr:
                V = traces.simulate_passive_rectifier_trace(s["i"], s["dt_s"], passive, gr)
                n = min(len(V), len(s["v"])); e.append(np.mean((V[:n] - s["v"][:n]) ** 2))
            return float(np.mean(e))
        gr = float(minimize_scalar(step_rmse, bounds=(0.0, 20.0), method="bounded").x)
        # held-out NOISE prediction with the fitted rectifier vs passive
        rect_rmse, pass_rmse = [], []
        for s in noise:
            Vr = traces.simulate_passive_rectifier_trace(s["i"], s["dt_s"], passive, gr)
            Vp = traces.simulate_passive_trace(s["i"], s["dt_s"], passive)
            n = min(len(Vr), len(s["v"]))
            rect_rmse.append(float(np.sqrt(np.mean((Vr[:n] - s["v"][:n]) ** 2))))
            pass_rmse.append(float(np.sqrt(np.mean((Vp[:n] - s["v"][:n]) ** 2))))
        partB = {"g_rect_nS": round(gr, 3),
                 "passive_noise_rmse_mV": round(float(np.median(pass_rmse)), 3),
                 "rectifier_noise_rmse_mV": round(float(np.median(rect_rmse)), 3),
                 "biological_floor_mV": 0.206,
                 "improves": bool(np.median(rect_rmse) < np.median(pass_rmse) - 0.05)}

    # ---- register -------------------------------------------------------
    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"V-044 accommodation identifiability ({cell.specimen})")
    with reg.run("V-044", title="Constrain ramp accommodation + subthreshold conductance (held-out)",
                 seed=0, params={"specimen": cell.specimen, "n_longsq": len(longsq),
                                 "n_ramp": len(ramps), "n_noise": len(noise)}) as run:
        metrics = {"cell": cell.specimen, "partA_ramp_accommodation": partA,
                   "partB_subthreshold_rectifier": partB,
                   "fitted": {"adex": list(m_adex), "at_steps": list(m_at_steps),
                              "at_steps_ramp": list(m_at_ramp)}}
        reg.log_metrics(run, metrics)
        card.record("functional_fidelity", "ramp_accommodation_identifiability",
                    f"held-out ramp2 bio={bio_ramp2}Hz; AdEx-AT steps-only="
                    f"{partA['M_at_steps']['ramp2_rate_hz']}Hz steps+ramp="
                    f"{r['ramp2_rate_hz']}Hz; step_err {base_err}->{r['heldout_step_err']}",
                    validated_against="biological_recording",
                    note=f"ramp_closed={partA['verdict']['ramp_closed']} "
                         f"degrades_steps={partA['verdict']['degrades_steps']}")
        if partB:
            card.record("functional_fidelity", "subthreshold_outward_rectifier",
                        f"held-out noise RMSE passive={partB['passive_noise_rmse_mV']} -> "
                        f"rectifier={partB['rectifier_noise_rmse_mV']} mV (floor {partB['biological_floor_mV']})",
                        validated_against="biological_recording",
                        note=f"g_rect={partB['g_rect_nS']}nS fit on subthreshold steps; improves={partB['improves']}")
        p = reg.add_artifact(run, "exp_v044.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print(f"\n  PART A — ramp accommodation (held-out ramp2 bio rate = {bio_ramp2} Hz):")
    print(f"    {'model':18} {'ramp2 Hz':>9} {'heldout step err':>17}")
    for k in ("M_adex_steps", "M_at_steps", "M_at_steps_ramp"):
        print(f"    {k:18} {partA[k]['ramp2_rate_hz']:>9} {partA[k]['heldout_step_err']:>17}")
    print(f"    verdict: {partA['verdict']}")
    if partB:
        print(f"\n  PART B — subthreshold outward rectifier (g_rect={partB['g_rect_nS']} nS):")
        print(f"    held-out noise RMSE: passive={partB['passive_noise_rmse_mV']} mV -> "
              f"rectifier={partB['rectifier_noise_rmse_mV']} mV  (floor {partB['biological_floor_mV']}; "
              f"improves={partB['improves']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
