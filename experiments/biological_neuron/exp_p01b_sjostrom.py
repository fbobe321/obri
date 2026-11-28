#!/usr/bin/env python3
"""EXP-P01b — can a calcium plasticity model reproduce Sjostrom frequency-dependence?

Resolves the EXP-P01 negative with REAL data. Sjostrom et al. 2001 (rat V1 L5)
measured LTP/LTD magnitude as a joint function of pairing frequency and spike
timing. The hallmark: post-before-pre (Dt=-10 ms) gives LTD at low frequency but
flips to LTP at >=40 Hz (timing dependence collapses). A pair-based STDP rule
with a fixed Dt window CANNOT produce this flip; a calcium-based model can, in
principle, because calcium accumulates at high frequency.

We fit each model to the 10 measured (frequency, Dt) points (SEM-weighted) and
test (a) fit quality and (b) the qualitative LTD->LTP transition at Dt=-10.

Models: Graupner-Brunel calcium; pair-based STDP (online); timing-only STDP
(frequency-independent control); fixed (no plasticity).

HONESTY: Sjostrom data are RODENT (rat V1), plot-digitized summary means+-SEM ->
cross-species, `reference_simulation` / INFERRED-for-human. This is a
reproduction/expressiveness test (fit all points), not held-out prediction; and
no native-human plasticity data exists to validate against. Negative results preserved.

Usage:  .venv/bin/python experiments/biological_neuron/exp_p01b_sjostrom.py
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

from projectv.synapses.plasticity import STDP, GraupnerBrunel   # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

DATA = os.path.join(ROOT, "data", "raw", "plasticity", "measured_plasticity.json")
DT = 0.5
N_PAIRS = 60


def _spike_masks(freq, dt_lag, dt_ms):
    """Return (pre_steps, post_steps, n_steps) for a 60-pairing protocol.

    freq>=10 Hz: continuous train. freq<10 Hz: independent — a short window per
    pairing (inter-pairing gap >> time constants, handled by resetting fast
    state between windows in the runner)."""
    period = 1000.0 / freq
    offset = 40.0
    if freq >= 10:
        pre = [i * period + offset for i in range(N_PAIRS)]
        post = [p + dt_lag for p in pre]
        tmax = pre[-1] + max(0, dt_lag) + 120.0
        return ({int(round(t / dt_ms)) for t in pre},
                {int(round(t / dt_ms)) for t in post},
                int(tmax / dt_ms), False)
    # independent: single 150 ms window repeated
    W = 150.0
    pre = offset
    post = offset + dt_lag
    return ({int(round(pre / dt_ms))}, {int(round(post / dt_ms))},
            int(W / dt_ms), True)


def run_gb(params, freq, dt_lag):
    C_pre, C_post, theta_d, theta_p, tau_rho, _scale = params
    pre, post, n, independent = _spike_masks(freq, dt_lag, DT)
    g = GraupnerBrunel(rho0=0.5, tau_ca_ms=20.0, C_pre=C_pre, C_post=C_post,
                       delay_ms=0.0, theta_p=theta_p, theta_d=theta_d,
                       gamma_p=200.0, gamma_d=100.0, tau_rho_ms=tau_rho)
    reps = N_PAIRS if independent else 1
    for _ in range(reps):
        if independent:
            g.c = 0.0; g._pending = []
        for k in range(n):
            g.step(DT, k in pre, k in post)
    return g.rho - 0.5


def run_stdp(params, freq, dt_lag, timing_only=False):
    A_plus, A_minus, _scale = params
    if timing_only:                                  # frequency-independent control
        s = STDP(w0=0.5, A_plus=A_plus, A_minus=A_minus)
        return N_PAIRS * s.pair(float(dt_lag))
    pre, post, n, independent = _spike_masks(freq, dt_lag, DT)
    s = STDP(w0=0.5, w_min=-1e9, w_max=1e9, A_plus=A_plus, A_minus=A_minus)
    reps = N_PAIRS if independent else 1
    for _ in range(reps):
        if independent:
            s.pre_trace = 0.0; s.post_trace = 0.0
        for k in range(n):
            s.step(DT, k in pre, k in post)
    return s.w - 0.5


def main() -> int:
    d = json.load(open(DATA))
    pts = d["datasets"]["frequency_timing"]["points"]
    freqs = np.array([p["freq_hz"] for p in pts])
    lags = np.array([p["dt_ms"] for p in pts])
    meas = np.array([p["mean_change"] for p in pts])
    sem = np.array([max(p["sem"], 0.05) for p in pts])

    def fit(runner, x0, lb, ub, n_extra):
        def resid(x):
            scale = x[-1]
            pred = np.array([runner(x, freqs[i], lags[i]) for i in range(len(pts))])
            return (scale * pred - meas) / sem
        r = least_squares(resid, x0, bounds=(lb, ub), max_nfev=250)
        pred = np.array([r.x[-1] * runner(r.x, freqs[i], lags[i]) for i in range(len(pts))])
        wrmse = float(np.sqrt(np.mean(((pred - meas) / sem) ** 2)))
        return r.x, pred, wrmse

    # Graupner-Brunel calcium
    gb_x, gb_pred, gb_wrmse = fit(
        run_gb, [1.0, 2.0, 1.0, 1.3, 2000.0, 1.0],
        [0.1, 0.1, 0.3, 0.5, 100.0, 0.01], [5, 8, 3, 4, 20000, 100], 5)
    # pair-STDP (online; frequency dependence only via trace overlap)
    st_x, st_pred, st_wrmse = fit(
        lambda x, f, dl: run_stdp(x, f, dl), [0.01, 0.012, 1.0],
        [0.0, 0.0, 0.01], [1.0, 1.0, 100.0], 2)
    # timing-only STDP control (frequency-independent)
    to_x, to_pred, to_wrmse = fit(
        lambda x, f, dl: run_stdp(x, f, dl, timing_only=True), [0.01, 0.012, 1.0],
        [0.0, 0.0, 0.01], [1.0, 1.0, 100.0], 2)
    # fixed: no plasticity
    fixed_wrmse = float(np.sqrt(np.mean((meas / sem) ** 2)))

    # qualitative transition test: Dt=-10 should flip LTD(low f) -> LTP(high f)
    def change_at(pred, f, dl):
        idx = [i for i in range(len(pts)) if freqs[i] == f and lags[i] == dl]
        return pred[idx[0]] if idx else None
    def flips(pred):
        lo = change_at(pred, 0.1, -10); hi = change_at(pred, 50, -10)
        return (lo is not None and hi is not None and lo < 0 < hi)
    meas_flips = flips(meas)
    gb_flips = flips(gb_pred); st_flips = flips(st_pred); to_flips = flips(to_pred)

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-P01b Sjostrom frequency-dependent plasticity")
    with reg.run("EXP-P01b", title="Calcium vs STDP vs Sjostrom frequency-dependence",
                 seed=0, params={"source": "Sjostrom 2001 (rat V1, digitized)",
                                 "n_points": len(pts), "n_pairs": N_PAIRS}) as run:
        metrics = {
            "weighted_rmse": {"fixed": round(fixed_wrmse, 3),
                              "pair_stdp": round(st_wrmse, 3),
                              "timing_only_stdp": round(to_wrmse, 3),
                              "calcium_graupner_brunel": round(gb_wrmse, 3)},
            "reproduces_LTD_to_LTP_flip_at_dt-10": {
                "measured": bool(meas_flips), "calcium": bool(gb_flips),
                "pair_stdp": bool(st_flips), "timing_only": bool(to_flips)},
            "calcium_pred": {f"{freqs[i]:g}Hz_dt{lags[i]:+d}": round(float(gb_pred[i]), 3)
                             for i in range(len(pts))},
            "measured": {f"{freqs[i]:g}Hz_dt{lags[i]:+d}": meas[i] for i in range(len(pts))},
        }
        reg.log_metrics(run, metrics)
        card.record("learning_fidelity", "stdp_curve",
                    f"Sjostrom fit weighted-RMSE: calcium={gb_wrmse:.2f} "
                    f"pair_stdp={st_wrmse:.2f} timing_only={to_wrmse:.2f} fixed={fixed_wrmse:.2f}",
                    validated_against="reference_simulation",
                    note="RODENT (rat V1), cross-species; reproduction fit, not held-out")
        card.record("learning_fidelity", "acquisition_rate",
                    f"LTD->LTP flip at dt=-10 reproduced: calcium={gb_flips} "
                    f"pair_stdp={st_flips} (measured={meas_flips})",
                    validated_against="reference_simulation",
                    note="the hallmark frequency-dependence pair-STDP structurally cannot produce")
        pth = reg.add_artifact(run, "exp_p01b.json")
        with open(pth, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  Sjostrom fit (SEM-weighted RMSE; lower better):")
    print(f"    fixed(no plasticity) = {fixed_wrmse:.2f}")
    print(f"    pair-STDP            = {st_wrmse:.2f}")
    print(f"    timing-only STDP     = {to_wrmse:.2f}")
    print(f"    calcium (G-B)        = {gb_wrmse:.2f}")
    print(f"  LTD->LTP flip at dt=-10 (low->high freq): measured={meas_flips}  "
          f"calcium={gb_flips}  pair-STDP={st_flips}  timing-only={to_flips}")
    print(f"  calcium pred at dt=-10: 0.1Hz={change_at(gb_pred,0.1,-10):+.2f}  "
          f"50Hz={change_at(gb_pred,50,-10):+.2f}  (measured -0.29 -> +0.75)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
