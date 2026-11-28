#!/usr/bin/env python3
"""V-039 — which recovery-interval measurements identify tau_d? (PRD v1.3)

V-038 found the depression recovery timescale tau_d is NOT identifiable from
multi-frequency induction (CV ~1.1 even at 32 trials). Hypothesis: recovery-
interval measurements (variable post-train delays) are the protocol that
constrains tau_d. We test this against WITHHELD biological recovery delays.

Data: Allen Synaptic Physiology expanded extraction, human synapses with
measured recovery at >=3 delays (0.25-4 s) after a 50 Hz induction train
(`data/raw/aisynphys/measured_synapses_expanded.json`).

Two fits per synapse:
  A. induction-only  — fit TM to {initial, induction} at 50 Hz.
  B. +recovery       — fit TM to {initial, induction, recovery at non-held-out delays}.
Both predict a HELD-OUT recovery delay. Compare (i) held-out recovery prediction
error and (ii) tau_d identifiability (cross-synapse CV). `biological_recording`.

Usage:  .venv/bin/python experiments/biological_neuron/exp_vf039_recovery_tau.py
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
from projectv.synapses import stp_models as sm                   # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402

DATA = os.path.join(ROOT, "data", "raw", "aisynphys", "measured_synapses_expanded.json")
FREQ = 50.0


def train_ms():
    isi = 1000.0 / FREQ
    return [i * isi for i in range(8)]


def model_metrics(params, recov_delays_s):
    """initial, induction, and recovery at each delay, from a TM parameter set."""
    U, tau_f, tau_d = params
    base = train_ms()
    # induction/initial from the 8-pulse train
    tm = TsodyksMarkram(U, tau_f, tau_d)
    rel = [tm.release(t) for t in base]
    a = np.asarray(rel, float)
    initial = float(np.mean(a[1:4]) / a[0] - 1)
    induction = float(np.mean(a[4:8]) / a[0] - 1)
    recov = {}
    for D in recov_delays_s:
        tm2 = TsodyksMarkram(U, tau_f, tau_d)
        r = [tm2.release(t) for t in base + [base[-1] + D * 1000.0]]
        recov[D] = float(r[-1] / r[0] - 1)
    return initial, induction, recov


def load():
    d = json.load(open(DATA))
    recs = d["connections"] if "connections" in d else next(v for v in d.values() if isinstance(v, list))
    out = []
    for r in recs:
        if r.get("organism") != "human" or not r.get("measured"):
            continue
        bf = (r["measured"].get("stp_by_frequency_hz") or {}).get(str(FREQ)) or \
             (r["measured"].get("stp_by_frequency_hz") or {}).get("50.0") or {}
        ini = (bf.get("stp_initial") or {}).get("mean")
        ind = (bf.get("stp_induction") or {}).get("mean")
        rbd = bf.get("stp_recovery_by_delay_s") or {}
        rec = {float(k): (v.get("mean") if isinstance(v, dict) else None) for k, v in rbd.items()}
        rec = {k: v for k, v in rec.items() if v is not None}
        if ini is None or ind is None or len(rec) < 3:
            continue
        out.append({"pair_id": r["pair_id"], "initial": ini, "induction": ind,
                    "recovery": rec})
    return out


def fit(targets_fn):
    """targets_fn(params) -> residual list. Returns fitted params."""
    lb, ub = sm.BOUNDS["single_tm"]
    return least_squares(targets_fn, sm.X0["single_tm"], bounds=(lb, ub), max_nfev=150).x


def main() -> int:
    syns = load()
    if not syns:
        print("no synapses with recovery-by-delay"); return 1

    errA, errB, tauA, tauB = [], [], [], []
    for s in syns:
        delays = sorted(s["recovery"])
        held = delays[-1]                      # hold out the longest delay
        train_delays = delays[:-1]

        # A: induction-only fit
        def residA(p):
            ini, ind, _ = model_metrics(p, [])
            return [ini - s["initial"], ind - s["induction"]]
        pA = fit(residA)
        _, _, recA = model_metrics(pA, [held])
        errA.append(abs(recA[held] - s["recovery"][held])); tauA.append(pA[2])

        # B: induction + recovery(non-held-out) fit
        def residB(p):
            ini, ind, rec = model_metrics(p, train_delays)
            r = [ini - s["initial"], ind - s["induction"]]
            r += [rec[D] - s["recovery"][D] for D in train_delays]
            return r
        pB = fit(residB)
        _, _, recB = model_metrics(pB, [held])
        errB.append(abs(recB[held] - s["recovery"][held])); tauB.append(pB[2])

    def cv(x):
        x = np.array(x); return float(np.std(x) / (np.mean(x) + 1e-9))
    medA, medB = float(np.median(errA)), float(np.median(errB))
    cvA, cvB = cv(tauA), cv(tauB)

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="V-039 recovery-interval identifiability of tau_d")
    with reg.run("EXP-VF039", title="Do recovery-interval measurements identify tau_d?",
                 seed=0, params={"n_synapses": len(syns), "freq_hz": FREQ,
                                 "held_out": "longest recovery delay"}) as run:
        metrics = {
            "n_synapses": len(syns),
            "heldout_recovery_error": {"induction_only": round(medA, 4),
                                       "plus_recovery": round(medB, 4)},
            "tau_d_cross_synapse_CV": {"induction_only": round(cvA, 3),
                                       "plus_recovery": round(cvB, 3)},
            "recovery_data_improves_heldout": bool(medB < medA),
            "recovery_data_tightens_tau_d": bool(cvB < cvA),
        }
        reg.log_metrics(run, metrics)
        card.record("synaptic_fidelity", "recovery",
                    f"held-out recovery-delay error: induction-only={medA:.3f} "
                    f"+recovery={medB:.3f}",
                    validated_against="biological_recording",
                    note=f"withheld longest recovery delay; {len(syns)} human synapses")
        card.record("synaptic_fidelity", "short_term_plasticity",
                    f"tau_d identifiability (cross-synapse CV): induction-only={cvA:.2f} "
                    f"+recovery={cvB:.2f}",
                    validated_against="biological_recording",
                    note="which protocol identifies the depression recovery timescale")
        pth = reg.add_artifact(run, "exp_vf039.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(syns)} human synapses")
    print(f"  held-out recovery-delay prediction error (withheld longest delay):")
    print(f"    induction-only fit : {medA:.3f}")
    print(f"    + recovery-interval: {medB:.3f}   (improves: {medB < medA})")
    print(f"  tau_d cross-synapse CV (lower = more identifiable):")
    print(f"    induction-only : {cvA:.2f}")
    print(f"    + recovery     : {cvB:.2f}   (tighter: {cvB < cvA})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
