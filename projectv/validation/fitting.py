"""Robust fitting of spiking trace models to biological spike counts (PRD v1.4).

The per-sweep spike COUNT objective is integer-valued and piecewise-constant, so
its numerical gradient is zero almost everywhere — gradient optimizers
(`least_squares`) stall at the seed without moving. This module fits with
`differential_evolution` (derivative-free, population-based), which is robust to
that discontinuity, so the reported model really is the best fit under the budget
rather than the hand-chosen seed.

`train` items are sweep dicts carrying at least: `nbio` (biological spike count),
`bio_idx` (biological spike indices), `rate` (Hz). `idx_fn(x, sweep)` runs the
candidate model with parameter vector `x` and returns its spike indices.
"""

from __future__ import annotations

import numpy as np
from scipy.optimize import differential_evolution

from projectv.validation.functional import isi_adaptation_index


def fit_spike_model(train, idx_fn, bounds, adapt_weight: float = 0.0,
                    seed: int = 0, maxiter: int = 12, popsize: int = 8):
    """Fit a spiking trace model to per-sweep spike counts (+ optional adaptation).

    Minimizes Σ (count_model − count_bio)² over `train`, optionally plus
    `adapt_weight`²·(ISI-adaptation error)² per sweep so adaptation is actually
    engaged (otherwise count error dominates). Returns the fitted parameter vector.
    """
    def obj(x):
        tot = 0.0
        for s in train:
            idx = idx_fn(x, s)
            tot += (len(idx) - s["nbio"]) ** 2
            if adapt_weight > 0:
                ba = isi_adaptation_index(s["bio_idx"] / s["rate"])
                if ba is not None:
                    ma = isi_adaptation_index(idx / s["rate"])
                    tot += (adapt_weight * ((ma if ma is not None else 0.0) - ba)) ** 2
        return tot

    res = differential_evolution(obj, bounds, maxiter=maxiter, popsize=popsize,
                                 seed=seed, polish=False, tol=0.02,
                                 mutation=(0.3, 1.0))
    return res.x
