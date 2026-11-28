"""Fast invariants for EXP-PL04 (learning + retention via the circuit's OWN local rule).

These tests do NOT run the spiking circuit (that is exercised by the runner); they lock in the
cheap, deterministic plasticity-level guarantees PL04 relies on, on a small synthetic KC->MBON
matrix: no-backprop locality, dopamine-gating, the stationary (fixed) control, trace-clearing,
and the bidirectional sign-split of the magnitude-dependent rule vs the depression-only
three-factor rule. Run: .venv/bin/python -m pytest tests/test_pl04.py -q
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL04"))

from projectv.circuits.plastic_synapse import (  # noqa: E402
    PlasticityParams, baseline_gain_weights, make_rule,
)
from run_pl04 import clear_traces, present  # noqa: E402  (reuse the runner's learning loop)


def _toy():
    # 6 KCs x 2 MBONs; a spread of bouton (contact) strengths so strong vs weak boutons exist.
    W = np.array([[10.0, 8.0], [1.0, 1.0], [6.0, 5.0], [1.0, 2.0], [9.0, 7.0], [1.0, 1.0]])
    w0, bouton = baseline_gain_weights(W)
    kc = np.array([1.0, 1.0, 1.0, 0.0, 0.0, 0.0])      # CS+ active KCs = {0,1,2}
    da = np.array([1.0, 1.0])                           # compartmental dopamine (both MBONs)
    return w0, bouton, kc, da


def test_fixed_rule_is_stationary():
    w0, bouton, kc, da = _toy()
    r = make_rule("fixed", w0, bouton, PlasticityParams(eta=0.02))
    g0 = r.g.copy()
    for _ in range(10):
        present(r, kc, da)
    assert np.array_equal(r.g, g0), "fixed rule must never change weights (stationary control)"


def test_da_gating_no_dopamine_no_change():
    w0, bouton, kc, da = _toy()
    for name in ("three_factor", "magnitude_dependent"):
        r = make_rule(name, w0, bouton, PlasticityParams(eta=0.02))
        g0 = r.g.copy()
        for _ in range(10):
            present(r, kc, np.zeros_like(da))          # odor alone, no reinforcement
        assert np.array_equal(r.g, g0), f"{name}: odor-alone (DA=0) must not change weights"


def test_locality_no_backprop():
    # Only the presynaptically-active KC rows may change; silent KCs stay exactly at baseline.
    w0, bouton, kc, da = _toy()
    r = make_rule("magnitude_dependent", w0, bouton, PlasticityParams(eta=0.02))
    g0 = r.g.copy()
    for _ in range(5):
        present(r, kc, da)
    silent = np.where(kc == 0)[0]
    assert np.allclose(r.g[silent], g0[silent]), "silent-KC synapse rows must be untouched (locality)"
    active = np.where(kc > 0)[0]
    assert not np.allclose(r.g[active], g0[active]), "active-KC rows should learn"


def test_clear_traces_preserves_gain():
    w0, bouton, kc, da = _toy()
    r = make_rule("magnitude_dependent", w0, bouton, PlasticityParams(eta=0.02))
    for _ in range(3):
        present(r, kc, da)
    g = r.g.copy()
    clear_traces(r)
    assert np.array_equal(r.g, g), "clear_traces must not touch the gain (the memory)"
    assert np.allclose(r.a_pre, 0) and np.allclose(r.ca, 0), "fast traces must be cleared"


def test_bidirectional_vs_unidirectional_sign_structure():
    w0, bouton, kc, da = _toy()
    act = kc > 0
    # three-factor: depression only
    uni = make_rule("three_factor", w0, bouton, PlasticityParams(eta=0.02))
    g0 = uni.g.copy()
    for _ in range(12):
        present(uni, kc, da)
    dg_uni = (uni.g - g0)[act]
    assert (dg_uni <= 1e-9).all() and (dg_uni < -1e-6).any(), "three_factor must depress only"
    # magnitude-dependent: BOTH signs (strong boutons depress, weak potentiate)
    bi = make_rule("magnitude_dependent", w0, bouton, PlasticityParams(eta=0.02))
    g0b = bi.g.copy()
    for _ in range(12):
        present(bi, kc, da)
    dg_bi = (bi.g - g0b)[act]
    assert (dg_bi > 1e-6).any() and (dg_bi < -1e-6).any(), "magnitude_dependent must be bidirectional"


def test_weights_stay_bounded():
    w0, bouton, kc, da = _toy()
    for name in ("three_factor", "magnitude_dependent"):
        r = make_rule(name, w0, bouton, PlasticityParams(eta=0.5))  # 25x default -> stress
        for _ in range(50):
            present(r, kc, da)
        assert np.isfinite(r.g).all()
        assert r.g.min() >= r.p.g_min - 1e-9 and r.g.max() <= r.p.g_max + 1e-9
