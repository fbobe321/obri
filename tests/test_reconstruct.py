"""Tests for the multiscale reconstruction engine (EXP-TC03)."""
import numpy as np

from projectv.generative import reconstruct as rc


def test_simulate_deterministic_and_bounded():
    t = rc.make_reference(K=4, seed=0)
    stim = rc.make_stimuli(4, 10.0, n_epoch=3, seed=1)
    E1, c1 = rc.simulate(t, stim, 10.0)
    E2, c2 = rc.simulate(t, stim, 10.0)
    assert np.allclose(E1, E2) and np.allclose(c1, c2)      # deterministic
    assert E1.min() >= 0 and E1.max() <= 1.0001             # bounded activity
    assert c1.min() >= 0 and c1.max() <= 1.0001


def test_reference_is_dale_structured():
    t = rc.make_reference(K=4, seed=0)
    # last population is inhibitory -> its out-column is <= 0; excitatory cols >= 0
    assert (t.W[:, -1] <= 0).all()
    assert (t.W[:, :-1] >= 0).all()


def test_bold_pooling_reduces_channels_and_blurs():
    t = rc.make_reference(K=4, seed=0)
    stim = rc.make_stimuli(4, 10.0, n_epoch=3, seed=1)
    E, _ = rc.simulate(t, stim, 10.0)
    full = rc.to_bold(E, 10.0, tr=1.0, noise=0.0)
    pooled = rc.to_bold(E, 10.0, tr=1.0, noise=0.0, pool=np.array([[0.5, 0.5, 0, 0],
                                                                   [0, 0, 0.5, 0.5]]))
    assert full.shape[1] == 4 and pooled.shape[1] == 2      # pooling cuts channels
    assert full.shape[0] == pooled.shape[0]                 # same TRs


def test_internal_equivalence_perfect_on_identity():
    t = rc.make_reference(K=4, seed=0)
    stim = rc.make_stimuli(4, 10.0, n_epoch=2, seed=1)
    _, c = rc.simulate(t, stim, 10.0)
    ie = rc.internal_equivalence(t, t, c, c)               # truth vs itself
    assert ie["W_corr"] > 0.999
    assert ie["tau_Ca_rel_err"] < 1e-9
    assert ie["calcium_state_r"] > 0.999


def test_reconstruct_runs_and_fits_output():
    t = rc.make_reference(K=3, seed=0)
    stim = rc.make_stimuli(3, 10.0, n_epoch=2, seed=1)
    E, c = rc.simulate(t, stim, 10.0)
    best = rc.reconstruct({"E": E}, "pop", t, stim, 10.0, restarts=1, maxiter=15, seed=7)
    out = rc._corr(best["E"], E)
    assert np.isfinite(out)                                  # runs end-to-end
    assert best["params"].K == 3


def test_output_heldout_perfect_for_truth():
    t = rc.make_reference(K=4, seed=0)
    test_stim = rc.make_stimuli(4, 10.0, n_epoch=2, seed=42)
    import numpy as np
    pool = np.array([[0.6, 0.4, 0, 0], [0, 0, 0.5, 0.5]])
    # truth vs truth on held-out stimuli -> output correlation ~1
    assert rc.output_heldout(t, t, test_stim, 10.0, "bold", pool) > 0.999
    assert rc.output_heldout(t, t, test_stim, 10.0, "pop") > 0.999
