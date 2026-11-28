#!/usr/bin/env python3
"""V-047 — voltage-dependent slow-inactivation accommodation (PRD v1.4).

V-046 showed a single adaptive threshold CANNOT represent both this neuron's
step f-I and its ramp accommodation (the steps-vs-ramp tradeoff is fundamental to
that form). V-047 tests a different candidate: a slow VOLTAGE-LEVEL-dependent
inactivation of spike generation (`traces.simulate_adex_block_trace`). The ramp
reaches far higher current/voltage (~800 pA) than any step (<=290 pA); a mechanism
that inactivates only at those high voltages should suppress ramp firing while
sparing steps — distinguishing slow-ramp from fast-step drive by VOLTAGE LEVEL,
which the adaptive-threshold (spike-triggered) could not.

This is a CANDIDATE, not an assertion of depolarisation block. We fit all 9
parameters jointly to {interleaved step-train + ramp1} and evaluate on the
held-out second ramp (rate) + held-out interleaved step counts. Does it predict
the held-out ramp AND preserve held-out step counts (resolving V-046's tradeoff)?

Usage:  .venv/bin/python experiments/V-047/exp_v047_block_accommodation.py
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
    ramp1 = downsample(ramps[0], 2500.0)
    ramp2 = downsample(ramps[1], 10000.0)
    test_idx = list(range(1, len(longsq), 2))
    step_test = [longsq[i] for i in test_idx]
    step_train = [longsq[i] for i in range(len(longsq)) if i not in test_idx]

    def adex_idx(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    def block_idx(x, s):
        return traces.simulate_adex_block_trace(s["i"], s["dt_s"], passive, *x)[1]

    AD_B = list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                    [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0]))
    BLK_B = AD_B + [(EL + 5, EL + 80), (1.0, 20.0), (20.0, 2000.0)]   # v_half, k_block, tau_block

    # baseline: AdEx fit to steps only (over-fires ramp, preserves steps)
    m_adex = fit_spike_model(step_train, adex_idx, AD_B, maxiter=6, popsize=4)
    # candidate: block model jointly fit to steps + ramp1
    m_block = fit_spike_model(step_train + [ramp1], block_idx, BLK_B, maxiter=6, popsize=4)

    bio_ramp2 = round(ramp2["nbio"] / ramp2["dur_s"], 2)

    def rate2(idx_fn, p):
        return round(len(idx_fn(p, ramp2)) / ramp2["dur_s"], 2)

    def serr(idx_fn, p):
        return round(float(np.median([abs(len(idx_fn(p, s)) - s["nbio"]) for s in step_test])), 2)

    res = {
        "bio_ramp2_rate_hz": bio_ramp2,
        "adex_steps_only": {"ramp2_rate_hz": rate2(adex_idx, m_adex), "heldout_step_err": serr(adex_idx, m_adex)},
        "block_joint": {"ramp2_rate_hz": rate2(block_idx, m_block), "heldout_step_err": serr(block_idx, m_block)},
        "v046_reference": {"joint_adexAT_ramp2_hz": 0.45, "joint_adexAT_step_err": 8.0},
        "fitted_block": list(m_block),
    }
    b = res["block_joint"]
    res["ramp_near_biological"] = bool(b["ramp2_rate_hz"] <= max(2.0, 3 * bio_ramp2))
    res["steps_preserved"] = bool(b["heldout_step_err"] <= 3.0)
    res["tradeoff_resolved"] = bool(res["ramp_near_biological"] and res["steps_preserved"])

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"V-047 voltage-dependent block accommodation ({cell.specimen})")
    with reg.run("V-047", title="Voltage-dependent slow-inactivation accommodation (held-out)",
                 seed=0, params={"specimen": cell.specimen, "n_longsq": len(longsq)}) as run:
        reg.log_metrics(run, res)
        card.record("functional_fidelity", "voltage_block_accommodation",
                    f"held-out ramp2 bio={bio_ramp2}Hz block_joint={b['ramp2_rate_hz']}Hz "
                    f"step_err={b['heldout_step_err']} (AdEx steps-only ramp="
                    f"{res['adex_steps_only']['ramp2_rate_hz']}Hz err={res['adex_steps_only']['heldout_step_err']})",
                    validated_against="biological_recording",
                    note=f"tradeoff_resolved={res['tradeoff_resolved']} "
                         f"(V-046 adaptive-threshold joint: ramp 0.45Hz but step_err 8)")
        p = reg.add_artifact(run, "exp_v047.json")
        with open(p, "w") as fh:
            json.dump(res, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print(f"  held-out ramp2 bio rate = {bio_ramp2} Hz")
    print(f"    AdEx (steps only):       ramp2 {res['adex_steps_only']['ramp2_rate_hz']} Hz   step_err {res['adex_steps_only']['heldout_step_err']}")
    print(f"    BLOCK (joint steps+ramp): ramp2 {b['ramp2_rate_hz']} Hz   step_err {b['heldout_step_err']}")
    print(f"    vs V-046 adaptive-threshold joint: ramp 0.45 Hz but step_err 8")
    print(f"    ramp_near_biological={res['ramp_near_biological']}  steps_preserved={res['steps_preserved']}"
          f"  TRADEOFF_RESOLVED={res['tradeoff_resolved']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
