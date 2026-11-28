#!/usr/bin/env python3
"""EXP-P01 — comparing plasticity mechanisms (Track P, PRD v1.3).

Compares two biological plasticity hypotheses on the SAME protocols:
  * pair-based STDP (Δw depends only on pre/post spike lag), and
  * calcium-based bistable plasticity (Graupner-Brunel 2012).

Two readouts:
  A. STDP window — net change vs pre/post lag Δt.
  B. Frequency dependence — pre→post pairings at fixed Δt=+10 ms repeated at
     1/10/20/50 Hz. A KNOWN biological feature (Sjöström et al. 2001, rodent
     visual cortex): low-frequency pairing yields LTD, high-frequency yields
     LTP, at the SAME positive lag. Pair-STDP cannot produce this (per-pairing
     Δw is frequency-independent); a calcium mechanism can (Ca accumulates).

HONESTY: the frequency-dependence target is RODENT (Sjöström 2001) -> a
cross-species goalpost (INFERRED for human); no human STDP dataset is loaded.
Both rules use literature parameters -> `reference_simulation`. This compares
MECHANISMS; it does not validate either against human measurement.

Usage:  .venv/bin/python experiments/biological_neuron/exp_p01_plasticity_rules.py
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.synapses.plasticity import STDP, GraupnerBrunel   # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

DT = 0.5


def run_pairings(rule, dt_lag_ms, freq_hz, n_pairs, readout):
    """Drive `rule` with n_pairs pre→post pairings (post = pre + dt_lag) at
    freq_hz; return net change in `readout(rule)` from start to end."""
    period = 1000.0 / freq_hz
    pre_t = {int(round((i * period + 50) / DT)) for i in range(n_pairs)}
    post_t = {int(round((i * period + 50 + dt_lag_ms) / DT)) for i in range(n_pairs)}
    start = readout(rule)
    n = int((n_pairs * period + 200) / DT)
    for k in range(n):
        rule.step(DT, k in pre_t, k in post_t)
    return readout(rule) - start


def main() -> int:
    lags = list(range(-60, 61, 10))
    freqs = [1, 10, 20, 50]

    # A. STDP windows (60 pairings at 1 Hz; isolated pairings)
    win_stdp, win_gb = {}, {}
    for dt in lags:
        s = STDP(w0=0.5)
        win_stdp[dt] = round(run_pairings(s, dt, 1.0, 60, lambda r: r.w), 4)
        g = GraupnerBrunel(rho0=0.5)
        win_gb[dt] = round(run_pairings(g, dt, 1.0, 60, lambda r: r.rho), 4)

    # B. frequency dependence at fixed Δt=+10 ms
    freq_stdp, freq_gb = {}, {}
    for f in freqs:
        s = STDP(w0=0.5)
        freq_stdp[f] = round(run_pairings(s, 10.0, f, 60, lambda r: r.w), 4)
        g = GraupnerBrunel(rho0=0.5)
        freq_gb[f] = round(run_pairings(g, 10.0, f, 60, lambda r: r.rho), 4)

    # does each rule show a sign change (LTD->LTP) across frequency?
    def sign_changes(d):
        vals = [d[f] for f in freqs]
        return (min(vals) < -1e-3) and (max(vals) > 1e-3)
    stdp_freq_dependent = sign_changes(freq_stdp)
    gb_freq_dependent = sign_changes(freq_gb)

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-P01 plasticity-mechanism comparison")
    with reg.run("EXP-P01", title="Pair-STDP vs calcium-based plasticity: window + frequency dependence",
                 seed=0, params={"lags_ms": lags, "freqs_hz": freqs,
                                 "target": "Sjostrom 2001 frequency dependence (rodent)"}) as run:
        metrics = {
            "stdp_window": win_stdp, "calcium_window": win_gb,
            "stdp_frequency_response": freq_stdp,
            "calcium_frequency_response": freq_gb,
            "stdp_shows_frequency_dependent_sign": stdp_freq_dependent,
            "calcium_shows_frequency_dependent_sign": gb_freq_dependent,
        }
        reg.log_metrics(run, metrics)
        card.record("learning_fidelity", "stdp_curve",
                    "both rules produce asymmetric STDP windows",
                    validated_against="inferred_equivalence",
                    note="literature rules; shapes differ between mechanisms")
        card.record("learning_fidelity", "acquisition_rate",
                    f"frequency-dependent sign change: STDP={stdp_freq_dependent} "
                    f"calcium={gb_freq_dependent}",
                    validated_against="reference_simulation",
                    note="biological target is frequency-dependent LTD->LTP (Sjostrom 2001, "
                         "RODENT -> cross-species); no human data loaded")
        pth = reg.add_artifact(run, "exp_p01.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print("  STDP window (Δw):   ", {k: win_stdp[k] for k in (-40, -10, 10, 40)})
    print("  calcium window (Δρ):", {k: win_gb[k] for k in (-40, -10, 10, 40)})
    print(f"  frequency response @Δt=+10ms (pairings 1/10/20/50 Hz):")
    print(f"    pair-STDP:   {freq_stdp}  -> freq-dependent sign change: {stdp_freq_dependent}")
    print(f"    calcium-based:{freq_gb}  -> freq-dependent sign change: {gb_freq_dependent}")
    print("  (biological target: LTD at low freq, LTP at high freq — rodent, Sjostrom 2001)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
