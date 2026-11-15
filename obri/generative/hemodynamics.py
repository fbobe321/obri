"""Neural activity -> fMRI BOLD observation model (OBRI PRD v1.7, EXP-GN03).

Two forms, both implemented; which one is *validated against biology* depends on
the data (see docs/research/GENERATIVE_FMRI_DATA.md):

  * canonical_hrf / convolve_bold : continuous BOLD time-series (needs time-series data)
  * balloon_windkessel            : nonlinear neurovascular ODE (Friston 2003)
  * integrated_response           : SCALAR per-trial amplitude for GLM-beta data

Honesty (PRD §7.5): the observation model can mask errors in the neural simulator
(e.g. changing HRF time constants to fix a BOLD fit without fixing dynamics). So the
hemodynamic parameters are held in a constrained physiological range and, for the
trial-response experiment, the mapping is a FIXED positive gain (no per-trial HRF
tuning). Units: time in seconds; neural drive dimensionless (population activity).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


# --------------------------------------------------------------------------- #
# Canonical double-gamma HRF (SPM-style), for time-series data.
# --------------------------------------------------------------------------- #
def canonical_hrf(tr: float = 1.0, duration: float = 32.0,
                  peak: float = 6.0, undershoot: float = 16.0,
                  peak_disp: float = 1.0, under_disp: float = 1.0,
                  ratio: float = 6.0) -> np.ndarray:
    """SPM canonical HRF sampled every `tr` seconds, normalized to unit sum."""
    from math import gamma as _gamma
    t = np.arange(0.0, duration + 1e-9, tr)

    def _g(t, a, b):
        return (b ** a) * (t ** (a - 1)) * np.exp(-b * t) / _gamma(a)

    a1, a2 = peak / peak_disp, undershoot / under_disp
    hrf = _g(t, a1, 1.0 / peak_disp) - _g(t, a2, 1.0 / under_disp) / ratio
    s = hrf.sum()
    return hrf / s if s != 0 else hrf


def convolve_bold(neural: np.ndarray, tr: float = 1.0,
                  hrf: np.ndarray | None = None) -> np.ndarray:
    """Convolve a neural drive time-series (per `tr`) with the HRF -> BOLD, same length."""
    if hrf is None:
        hrf = canonical_hrf(tr=tr)
    neural = np.asarray(neural, dtype=float)
    out = np.convolve(neural, hrf, mode="full")[: neural.shape[0]]
    return out


# --------------------------------------------------------------------------- #
# Balloon-Windkessel nonlinear hemodynamics (Friston et al., 2003).
# --------------------------------------------------------------------------- #
@dataclass
class BalloonParams:
    kappa: float = 0.65    # 1/s  signal decay
    gamma: float = 0.41    # 1/s  flow-dependent elimination
    tau: float = 0.98      # s    hemodynamic transit time
    alpha: float = 0.32    # Grubb's exponent (stiffness)
    E0: float = 0.34       # resting oxygen extraction fraction
    V0: float = 0.02       # resting blood volume fraction
    # BOLD signal weights (3T-ish; Obata/Friston)
    k1: float = None       # filled from E0 if None
    k2: float = 1.0
    k3: float = 1.0

    def weights(self):
        k1 = 7.0 * self.E0 if self.k1 is None else self.k1
        return k1, self.k2, self.k3


def balloon_windkessel(neural: np.ndarray, dt: float,
                       p: BalloonParams | None = None) -> np.ndarray:
    """Integrate the Balloon-Windkessel model; return BOLD %-change time-series.

    `neural` is the (dimensionless) neuronal drive sampled every `dt` seconds.
    Forward Euler with a small dt (<= ~0.05 s) is stable for default params.
    State: s (vasodilatory signal), f (inflow), v (volume), q (deoxyHb).
    """
    p = p or BalloonParams()
    k1, k2, k3 = p.weights()
    z = np.asarray(neural, dtype=float)
    n = z.shape[0]
    s = 0.0
    f = 1.0
    v = 1.0
    q = 1.0
    bold = np.empty(n)
    for i in range(n):
        ds = z[i] - p.kappa * s - p.gamma * (f - 1.0)
        df = s
        fv = v ** (1.0 / p.alpha)                       # outflow
        # oxygen extraction as a function of inflow
        E = 1.0 - (1.0 - p.E0) ** (1.0 / max(f, 1e-6))
        dv = (f - fv) / p.tau
        dq = (f * E / p.E0 - fv * q / max(v, 1e-6)) / p.tau
        s += dt * ds
        f += dt * df
        v += dt * dv
        q += dt * dq
        f = max(f, 1e-6)
        v = max(v, 1e-6)
        q = max(q, 1e-6)
        bold[i] = p.V0 * (k1 * (1.0 - q) + k2 * (1.0 - q / v) + k3 * (1.0 - v))
    return bold * 100.0                                  # -> percent signal change


# --------------------------------------------------------------------------- #
# Trial-response scalar readout (for GLM-beta data — our current NSD assets).
# --------------------------------------------------------------------------- #
def hrf_gain(tr: float = 1.0) -> float:
    """Integral of the (positive) canonical HRF impulse response == DC gain.

    For GLM-beta (trial-amplitude) data there is no measured time course to predict,
    so the defensible observation model is a FIXED positive gain applied to the
    integrated neural drive during the trial. This returns that gain (1.0 by
    construction, since canonical_hrf is unit-sum) so callers are explicit.
    """
    return float(canonical_hrf(tr=tr).sum())


def integrated_response(neural_per_trial: np.ndarray, gain: float = 1.0) -> np.ndarray:
    """SCALAR predicted beta per trial = gain * integrated neural drive.

    `neural_per_trial` is the summed/averaged population drive attributable to a
    trial (shape (n_trials,) or (n_trials, n_pop)). No per-trial HRF tuning (PRD
    §7.5): the hemodynamic transform is a single fixed gain, so improvements must
    come from the NEURAL model, not from reshaping the observation.
    """
    return gain * np.asarray(neural_per_trial, dtype=float)
