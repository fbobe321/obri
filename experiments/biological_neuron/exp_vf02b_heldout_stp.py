#!/usr/bin/env python3
"""EXP-VF02b — held-out short-term-plasticity prediction (Track C, PRD v1.3).

Beyond EXP-VF02 (which FIT each synapse's PPR). Here we fit a release model to a
synapse's TRAIN depression (PPR + steady-state induction at 50 Hz) and then
PREDICT a HELD-OUT quantity — the 250 ms recovery — never used in the fit.
Compares model complexity:

  * single-pool Tsodyks-Markram (one depression timescale tau_d), vs
  * two-timescale depression (fast + slow resource pools).

Question (PRD v1.3 #1): does added mechanism (a second recovery timescale)
improve prediction of real human synaptic responses it was NOT fitted to?

DATA: Allen Synaptic Physiology small DB, 20 human TCx/MTG synapses
(`data/raw/aisynphys/measured_dynamics.json`). Only 50 Hz exists in the small
DB, so this is a single-frequency induction→recovery held-out test (the
strongest the data allows; multi-frequency would need the full DB).

CAVEAT: aisynphys' exact STP metric definitions may differ slightly from the
fractional-change definitions used here; absolute errors carry that caveat, but
the single-vs-two-pool COMPARISON is internally valid (identical definitions +
protocol for both). Measured values are `biological_recording`.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf02b_heldout_stp.py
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

from projectv.synapses.chemical import TsodyksMarkram            # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402

DATA = os.path.join(ROOT, "data", "raw", "aisynphys", "measured_dynamics.json")
TRAIN_MS = [i * 20.0 for i in range(8)]          # 8 pulses @ 50 Hz
RECOVERY_MS = TRAIN_MS[-1] + 250.0               # recovery pulse 250 ms later
TIMES = TRAIN_MS + [RECOVERY_MS]


def metrics_from_rel(a):
    """(ppr, induction, recovery) fractional metrics from per-pulse release a."""
    ppr = a[1] / a[0]
    induction = float(np.mean(a[4:8]) / a[0] - 1.0)
    recovery = a[8] / a[0] - 1.0
    return ppr, induction, recovery


def rel_single(U, tau_f, tau_d):
    tm = TsodyksMarkram(U, tau_f, tau_d)
    return [tm.release(t) for t in TIMES]


def rel_two_pool(U, tau_f, a_frac, tau_d1, tau_d2):
    u, x1, x2, last, out = U, 1.0, 1.0, None, []
    for t in TIMES:
        if last is not None:
            dt = t - last
            u = u * np.exp(-dt / tau_f); u = u + U * (1 - u)
            x1 = x1 * np.exp(-dt / tau_d1) + (1 - np.exp(-dt / tau_d1))
            x2 = x2 * np.exp(-dt / tau_d2) + (1 - np.exp(-dt / tau_d2))
        avail = a_frac * x1 + (1 - a_frac) * x2
        rel = u * avail
        x1 -= u * x1; x2 -= u * x2
        out.append(rel); last = t
    return out


def fit_single(ppr_t, ind_t):
    def resid(x):
        p, i, _ = metrics_from_rel(rel_single(*x))
        return [p - ppr_t, i - ind_t]
    r = least_squares(resid, [0.4, 100.0, 400.0],
                      bounds=([0.05, 5, 20], [0.95, 2000, 3000]), max_nfev=200)
    return r.x


def fit_two_pool(ppr_t, ind_t):
    def resid(x):
        p, i, _ = metrics_from_rel(rel_two_pool(*x))
        return [p - ppr_t, i - ind_t]
    r = least_squares(resid, [0.4, 100.0, 0.5, 100.0, 1500.0],
                      bounds=([0.05, 5, 0, 20, 400], [0.95, 2000, 1, 500, 6000]),
                      max_nfev=300)
    return r.x


def main() -> int:
    if not os.path.exists(DATA):
        print("measured_dynamics.json not found"); return 1
    d = json.load(open(DATA))
    recs = d["connections"] if isinstance(d, dict) and "connections" in d else (
        d if isinstance(d, list) else next(v for v in d.values() if isinstance(v, list)))

    rows = []
    for r in recs:
        m = r.get("measured_50hz", r.get("measured_dynamics", {}))
        ppr = m.get("paired_pulse_ratio_50hz") or m.get("ppr_50hz")
        ind = m.get("stp_induction_50hz")
        rec = m.get("stp_recovery_250ms")
        if ppr is None or ind is None or rec is None:
            continue
        # fit to {ppr, induction}; PREDICT recovery (held out)
        xs = fit_single(ppr, ind)
        _, _, rec_s = metrics_from_rel(rel_single(*xs))
        xt = fit_two_pool(ppr, ind)
        _, _, rec_t = metrics_from_rel(rel_two_pool(*xt))
        rows.append({"pair_id": r.get("pair_id"), "type": r.get("connection_type"),
                     "measured_recovery": round(rec, 4),
                     "pred_recovery_single": round(rec_s, 4),
                     "pred_recovery_two_pool": round(rec_t, 4),
                     "err_single": round(abs(rec_s - rec), 4),
                     "err_two_pool": round(abs(rec_t - rec), 4)})
    if not rows:
        print("no synapses with ppr+induction+recovery"); return 1

    es = np.array([x["err_single"] for x in rows])
    et = np.array([x["err_two_pool"] for x in rows])
    med_s, med_t = float(np.median(es)), float(np.median(et))
    two_pool_better = int((et < es).sum())

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-VF02b held-out STP recovery prediction")
    with reg.run("EXP-VF02b", title="Held-out STP: fit train depression, predict 250ms recovery",
                 seed=0, params={"n_synapses": len(rows), "frequency_hz": 50,
                                 "source": "Allen Synaptic Physiology (human)"}) as run:
        metrics = {
            "n_human_synapses": len(rows),
            "median_recovery_pred_error_single_pool": round(med_s, 4),
            "median_recovery_pred_error_two_pool": round(med_t, 4),
            "two_pool_better_in_n": f"{two_pool_better}/{len(rows)}",
            "rows": rows,
        }
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "recovery",
                    f"held-out recovery pred error: single={med_s:.3f} two-pool={med_t:.3f}",
                    validated_against="biological_recording",
                    note=f"fit PPR+induction, predict 250ms recovery (held out); "
                         f"{len(rows)} human synapses; two-pool better in {two_pool_better}")
        card.record("synaptic_fidelity", "short_term_plasticity",
                    "single vs two-timescale depression compared on held-out recovery",
                    validated_against="biological_recording",
                    note="PRD v1.3 model-complexity question on measured human data")
        pth = reg.add_artifact(run, "exp_vf02b.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(rows)} human synapses")
    print(f"  held-out 250ms-recovery prediction error (|model - measured|):")
    print(f"    single-pool TM : median {med_s:.3f}")
    print(f"    two-timescale  : median {med_t:.3f}")
    print(f"    two-pool better in {two_pool_better}/{len(rows)} synapses")
    print(f"  => added mechanism {'improves' if med_t < med_s else 'does NOT improve'} "
          f"held-out recovery prediction")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
