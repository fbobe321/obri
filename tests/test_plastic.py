"""Tests for the graded-plasticity model (EXP-TC06)."""
import numpy as np

from projectv.generative.plastic import make_plastic_reference, simulate_plastic


def _block(amp, ms, dt=10.0):
    return np.tile(np.array(amp, float), (int(ms / dt), 1))


def test_deterministic_and_bounded():
    p = make_plastic_reference(K=3, seed=0)
    stim = _block([0.8, 0.8, 0], 2000)
    a = simulate_plastic(p, stim, 10.0, record_M=False)
    b = simulate_plastic(p, stim, 10.0, record_M=False)
    assert np.allclose(a["E"], b["E"])
    assert a["E"].min() >= 0 and a["E"].max() <= 1.0001


def test_no_self_connection_plasticity():
    p = make_plastic_reference(K=3, seed=0)
    out = simulate_plastic(p, _block([0.9, 0.9, 0.9], 3000), 10.0)
    M = out["M"]
    assert np.allclose(np.diagonal(M[-1]), 0.0)          # no autapse growth (latching guard)


def test_learning_grows_then_forgets():
    p = make_plastic_reference(K=3, seed=0)
    # co-activate pops 0,1 -> M[1,0] grows; then rest -> decays
    stim = np.concatenate([_block([0, 0, 0], 500), _block([1.0, 1.0, 0], 3000),
                           _block([0, 0, 0], 12000)])
    out = simulate_plastic(p, stim, 10.0)
    M01 = out["M"][:, 1, 0]
    peak = M01[int(3500 / 10.0)]
    end = M01[-1]
    assert peak > 0.1                                     # learning occurred
    assert end < 0.5 * peak                               # forgetting occurred during rest


def test_quiescent_rest():
    p = make_plastic_reference(K=3, seed=0)
    out = simulate_plastic(p, _block([0, 0, 0], 3000), 10.0, record_M=False)
    assert out["E"].mean() < 0.05                         # near-silent without drive
