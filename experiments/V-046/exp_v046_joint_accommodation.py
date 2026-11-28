#!/usr/bin/env python3
"""V-046 — joint fit of AdEx+adaptive-threshold to steps + ramp (PRD v1.4).

V-044 found: with a ramp in training the accommodation mechanism predicts the
held-out ramp (0.79 vs bio 0.61 Hz), BUT fitting only the accommodation params
(core fixed from steps) degrades held-out step counts (2 -> 8). V-046 tests
whether a JOINT fit of ALL AdEx-AT parameters to steps + ramp together resolves
the tradeoff — i.e. can one parameterization predict the held-out ramp AND
preserve held-out step counts, or is the steps-vs-ramp tension fundamental to
this mechanism form?

Fit AdEx-AT (8 params) jointly to {interleaved step-train + ramp1}; evaluate on
held-out ramp2 (rate) and held-out interleaved step counts. Compared against
V-044's fixed-core split fit.

Usage:  .venv/bin/python experiments/V-046/exp_v046_joint_accommodation.py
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

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    return ("ramp" if ("RP25" in s or "RAMP" in s) else "longsq" if "LSFINEST" in s else "other")


def downsample(sw, target_rate):
    factor = max(1, int(round(sw.rate_hz / target_rate)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float); v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    bio_idx = traces.spike_indices_from_v(v[:n], rate)
    return {"i": i[:n], "v": v[:n], "rate": rate, "dt_s": 1.0 / rate, "amp": round(sw.amp_pA),
            "dur_s": sw.dur_s, "bio_idx": bio_idx, "nbio": int(len(bio_idx))}


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV
    g: dict[str, list] = {}
    for sw in cell.sweeps:
        g.setdefault(classify(sw.stim_name), []).append(sw)
    longsq = sorted((downsample(s, 10000.0) for s in g.get("longsq", [])), key=lambda s: s["amp"])
    ramps = g.get("ramp", [])
    if len(ramps) < 2 or len(longsq) < 5:
        print("cell lacks ramp repeats / long-square"); return 1
    ramp1 = downsample(ramps[0], 2500.0)             # cheap rate for joint fitting
    ramp2 = downsample(ramps[1], 10000.0)            # held-out, full rate
    test_idx = list(range(1, len(longsq), 2))
    step_test = [longsq[i] for i in test_idx]
    step_train = [longsq[i] for i in range(len(longsq)) if i not in test_idx]

    def adexat_idx(x, s):
        return traces.simulate_adex_at_trace(s["i"], s["dt_s"], passive, *x)[1]

    AT_B = list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0, 0.0, 20.0],
                    [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0, 20.0, 2000.0]))

    # joint fit of all 8 params to steps + ramp1
    m_joint = fit_spike_model(step_train + [ramp1], adexat_idx, AT_B, maxiter=6, popsize=4)

    bio_ramp2 = round(ramp2["nbio"] / ramp2["dur_s"], 2)
    ramp2_rate = round(len(adexat_idx(m_joint, ramp2)) / ramp2["dur_s"], 2)
    step_err = round(float(np.median([abs(len(adexat_idx(m_joint, s)) - s["nbio"]) for s in step_test])), 2)

    result = {
        "bio_ramp2_rate_hz": bio_ramp2,
        "joint_fit_ramp2_rate_hz": ramp2_rate,
        "joint_fit_heldout_step_err": step_err,
        "v044_reference": {"split_fit_ramp2_hz": 0.79, "split_fit_step_err": 8.0,
                           "adex_steps_only_ramp2_hz": 22.96, "adex_steps_only_step_err": 2.0},
        "ramp_near_biological": bool(ramp2_rate <= max(2.0, 3 * bio_ramp2)),
        "steps_preserved": bool(step_err <= 3.0),
        "tradeoff_resolved": bool(ramp2_rate <= max(2.0, 3 * bio_ramp2) and step_err <= 3.0),
        "fitted_params": list(m_joint),
    }

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"V-046 joint accommodation fit ({cell.specimen})")
    with reg.run("V-046", title="Joint AdEx-AT fit to steps + ramp (held-out)",
                 seed=0, params={"specimen": cell.specimen, "n_longsq": len(longsq)}) as run:
        reg.log_metrics(run, result)
        card.record("functional_fidelity", "joint_accommodation_fit",
                    f"held-out ramp2 bio={bio_ramp2}Hz joint={ramp2_rate}Hz; step_err={step_err}",
                    validated_against="biological_recording",
                    note=f"tradeoff_resolved={result['tradeoff_resolved']} "
                         f"(V-044 split fit: ramp 0.79Hz but step_err 8)")
        p = reg.add_artifact(run, "exp_v046.json")
        with open(p, "w") as fh:
            json.dump(result, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print(f"  JOINT AdEx-AT fit to steps + ramp (held-out ramp2 bio = {bio_ramp2} Hz):")
    print(f"    held-out ramp2 rate = {ramp2_rate} Hz   held-out step err = {step_err}")
    print(f"    vs V-044 split fit: ramp 0.79 Hz but step_err 8;  AdEx steps-only: ramp 23 Hz, step_err 2")
    print(f"    ramp_near_biological={result['ramp_near_biological']}  steps_preserved={result['steps_preserved']}"
          f"  TRADEOFF_RESOLVED={result['tradeoff_resolved']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
