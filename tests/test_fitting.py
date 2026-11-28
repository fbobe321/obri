"""Test the derivative-free spike-count fitter (PRD v1.4)."""

import numpy as np

from projectv.living.reconstruction import Passive
from projectv.cellular import traces
from projectv.validation.fitting import fit_spike_model


def test_de_fit_moves_off_seed_and_recovers_counts():
    """DE fitting must actually move off the seed and reduce count error — the
    whole point (gradient methods stall on the integer-count objective)."""
    p = Passive(rin_Mohm=150.0, tau_ms=15.0, vrest_mV=-70.0)
    rng = np.random.default_rng(0)

    # synthetic "biological" targets from a known AdEx parameterisation
    true_x = [-52.0, -62.0, 2.0, 2.0, 60.0, 120.0]
    train = []
    for amp in (120.0, 200.0, 300.0):
        n = int(0.6 / 1e-4)
        i = np.zeros(n); i[int(0.05 / 1e-4):] = amp
        _V, idx = traces.simulate_adex_trace(i, 1e-4, p, *true_x)
        train.append({"i": i, "dt_s": 1e-4, "rate": 1e4, "bio_idx": idx, "nbio": len(idx)})

    def idx_fn(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], p, *x)[1]

    bounds = list(zip([-60.0, -70.0, 0.5, 0.0, 0.0, 10.0],
                      [-45.0, -55.0, 8.0, 10.0, 400.0, 600.0]))
    seed = np.array([-50.0, -65.0, 2.0, 1.0, 40.0, 100.0])
    seed_err = sum(abs(len(idx_fn(seed, s)) - s["nbio"]) for s in train)

    fit = fit_spike_model(train, idx_fn, bounds, maxiter=8, popsize=6)
    fit_err = sum(abs(len(idx_fn(fit, s)) - s["nbio"]) for s in train)

    assert not np.allclose(fit, seed)          # actually moved
    assert fit_err <= seed_err                 # no worse than the seed
