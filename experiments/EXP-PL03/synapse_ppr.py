"""EXP-PL03 — minimal KC->MBON synapse with an EPSC-amplitude + PPR readout.

THE OBSERVATION / RELEASE model for the held-out Yamada-2024 prediction test. It is kept
STRICTLY SEPARATE from the plasticity rule (PRD v2.1 §4.4): the plasticity rule
(``projectv/circuits/plastic_synapse.py``, reused READ-ONLY) changes a per-synapse GAIN
``g``; this module turns that gain into the two things Yamada actually MEASURED at the
KC -> MBON-gamma1pedc output synapse under whole-cell voltage clamp:

  * EPSC amplitude (first-pulse response), and
  * PPR = EPSC2 / EPSC1 (paired-pulse ratio).

WHY A RELEASE-PROBABILITY MODEL (the non-circular pivot). PPR is a standard PRESYNAPTIC
readout: it indexes release probability ``p`` through vesicle depletion. We model one
presynaptic release-probability variable ``p`` that BOTH observables depend on:

    EPSC1(p)  = A * p                         (A = N * q, release-site count x quantal size)
    EPSC2(p)  = A * p * (1 - p * c)           (second pulse: pool partially depleted/recovered)
    PPR(p)    = EPSC2 / EPSC1 = 1 - p * c      (c = exp(-dt_pp / tau_recovery) in (0,1))

Consequences (the physiology PRIOR, NOT fit to Yamada):
  * PPR is a MONOTONICALLY DECREASING function of p.
  * DEPRESSION (p down) -> EPSC down AND PPR UP.
  * POTENTIATION (p up) -> EPSC up AND PPR DOWN.
So EPSC-sign and PPR-direction are LOCKED together through the single latent ``p``. This
coupling is the justified presynaptic prior; its one magnitude parameter ``x = p0*c`` is
CALIBRATED ONLY on the cAMP/LTD arm, then the LTP arm's PPR is a forced extrapolation.

MAPPING plasticity gain -> release probability. A presynaptic plasticity acts on ``p``:
    p(g) = clip(p0 * g, eps, p_cap)
so a gain g (g=1 naive) scales the release probability, bounded at a physiological ceiling
p_cap <= 1 (a release probability cannot exceed 1 -- this ceiling is real physics and does
real work in the LTP extrapolation). On the LTD arm g<1 so no clipping and EPSC_ratio == g
exactly; the plasticity rule therefore carries the EPSC magnitude and this model carries PPR.

SUMMARY-QUALIFIED. Every target this model is compared against is a PUBLISHED SUMMARY SCALAR
(mean +/- SEM, N=5-7/condition; Yamada 2024 J Physiol, JP285745) -- NOT a raw trace. All
claims carry the "summary-level, not raw-trace-validated" qualifier (data audit commit
12b151c; docs/research/FLY_PLASTICITY_DATA.md).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class ReleaseModel:
    """One-presynaptic-variable release model giving EPSC amplitude + PPR from a gain.

    Parameters
    ----------
    p0 : baseline release probability (naive, g=1).
    c  : paired-pulse depletion/recovery factor exp(-dt_pp/tau_rec) in (0,1); larger c =>
         more paired-pulse depression at a given p (lower PPR).
    p_cap : physiological ceiling on release probability (<=1).

    The PPR RATIO (change relative to baseline) depends on p0 and c ONLY through the single
    product ``x = p0*c`` (until the p_cap ceiling bites), so ``x`` is the lone coupling
    parameter calibrated on the LTD arm.
    """
    p0: float = 0.7
    c: float = 0.8
    p_cap: float = 0.98

    # ---- derived ---------------------------------------------------------
    @property
    def x(self) -> float:
        """Coupling product x = p0*c (the single LTD-fit parameter)."""
        return self.p0 * self.c

    def p_of_gain(self, g: float) -> float:
        """Release probability under a presynaptic plasticity gain g (bounded at p_cap)."""
        return float(np.clip(self.p0 * g, 1e-9, self.p_cap))

    def epsc1(self, g: float) -> float:
        """First-pulse EPSC amplitude (arbitrary A=1 scale)."""
        return self.p_of_gain(g)

    def ppr(self, g: float) -> float:
        """Paired-pulse ratio PPR = 1 - p*c under gain g."""
        return 1.0 - self.p_of_gain(g) * self.c

    def epsc_ratio(self, g: float) -> float:
        """EPSC amplitude relative to naive (g=1)."""
        return self.epsc1(g) / self.epsc1(1.0)

    def ppr_ratio(self, g: float) -> float:
        """PPR relative to naive (g=1). >1 = PPR increase, <1 = PPR decrease."""
        return self.ppr(g) / self.ppr(1.0)

    def readout(self, g: float) -> dict:
        return {
            "gain": round(float(g), 4),
            "release_prob": round(self.p_of_gain(g), 4),
            "epsc_ratio": round(self.epsc_ratio(g), 4),
            "epsc_pct": round(100.0 * (self.epsc_ratio(g) - 1.0), 1),
            "ppr": round(self.ppr(g), 4),
            "ppr_ratio": round(self.ppr_ratio(g), 4),
            "ppr_pct": round(100.0 * (self.ppr_ratio(g) - 1.0), 1),
            "capped": bool(self.p0 * g > self.p_cap + 1e-12),
        }


def ppr_ratio_from_x(x: float, g: float) -> float:
    """Closed-form PPR ratio ignoring the p_cap ceiling: (1 - x*g)/(1 - x).

    Valid while 1 - x*g > 0 (i.e. g < 1/x); beyond that the release probability would
    exceed 1 and the p_cap ceiling of ``ReleaseModel`` takes over. Used for the LTD-arm
    calibration (g<1, always valid) and to expose the extrapolation analytically."""
    return (1.0 - x * g) / (1.0 - x)


def fit_coupling_x(ltd_points, x_grid=None):
    """Calibrate the single coupling parameter x = p0*c on the cAMP/LTD arm ONLY.

    ltd_points : list of (gain, ppr_ratio_observed). ``gain`` is the EPSC ratio produced by
                 the plasticity rule on that depression condition (EPSC_ratio == g for g<1);
                 ``ppr_ratio_observed`` is the published summary PPR change (e.g. +91% -> 1.91).

    Returns (x_hat, rmse, per_point) minimising squared error in PPR ratio. This uses NO LTP
    information -- the LTP arm is strictly held out.
    """
    if x_grid is None:
        x_grid = np.linspace(0.01, 0.95, 9401)
    best_x, best_err = None, np.inf
    for x in x_grid:
        err = 0.0
        for g, ppr_obs in ltd_points:
            err += (ppr_ratio_from_x(x, g) - ppr_obs) ** 2
        if err < best_err:
            best_err, best_x = err, float(x)
    rmse = float(np.sqrt(best_err / len(ltd_points)))
    per_point = [
        {"gain": round(g, 4), "ppr_ratio_obs": ppr_obs,
         "ppr_ratio_pred": round(ppr_ratio_from_x(best_x, g), 4)}
        for g, ppr_obs in ltd_points
    ]
    return best_x, rmse, per_point


def implied_gain_from_ppr(x: float, ppr_ratio: float) -> float:
    """Invert the calibrated coupling: what presynaptic (release-prob) EPSC ratio does an
    observed PPR ratio imply?  From (1 - x*g)/(1 - x) = ppr_ratio ->
        g = (1 - ppr_ratio*(1 - x)) / x .
    Used for the internal-consistency check on the LTP arm (does the modest observed PPR
    decrease imply as much potentiation as the observed EPSC increase?)."""
    return (1.0 - ppr_ratio * (1.0 - x)) / x
