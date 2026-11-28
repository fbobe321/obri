"""Fast invariant tests for EXP-PL06 (stability & continual learning).

These do NOT re-run the full experiment (that is run_pl06.py). They test the PL06-specific
contributions -- the no-stabilization rule variants and the stability/locality invariants -- on
small SYNTHETIC weight matrices so the suite stays fast and does not depend on connectome
extraction or spiking runs. plastic_synapse.py / baseline.py / run_pl04.py are imported read-only.
"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL01"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL04"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL06"))

import run_pl06 as P6  # noqa: E402
from projectv.circuits.plastic_synapse import PlasticityParams  # noqa: E402


def _toy(n_pre=40, n_post=2, seed=0):
    """Small synthetic KC->MBON structure: column-normalised w0 + per-synapse bouton strength."""
    rng = np.random.default_rng(seed)
    raw = rng.random((n_pre, n_post)) * (rng.random((n_pre, n_post)) < 0.5)  # sparse-ish
    raw[0] = raw.max() + 1.0  # guarantee at least one strong bouton
    w0 = raw / np.where(raw.sum(0, keepdims=True) == 0, 1.0, raw.sum(0, keepdims=True))
    bouton = raw / raw.max()
    kc = (raw[:, 0] > 0).astype(np.float64)  # a "CS+" code = KCs with a synapse onto MBON0
    da = np.ones(n_post)
    return w0, bouton, kc, da


def test_stabilized_rules_stay_physical():
    """Built-in soft-bounded rules stay inside [0,2], finite, non-negative over many episodes."""
    w0, bouton, kc, da = _toy()
    act = P6.P.reachable_mask(kc)
    for name in ("three_factor", "magnitude_dependent", "hebbian"):
        rule = P6.make_rule_ext(name, w0, bouton, PlasticityParams(seed=0, eta=P6.LEARN_ETA))
        for _ in range(80):
            P6.episode(rule, kc, da)
        fm = P6.failure_modes(rule, act)
        assert fm["physical"], f"{name} left the physical band: {fm}"
        assert np.isfinite(rule.g).all()


def test_unregulated_hebb_runs_away():
    """Pure additive Hebb WITHOUT the soft bound must blow up (the §10 instability we must show)."""
    w0, bouton, kc, da = _toy()
    act = P6.P.reachable_mask(kc)
    rule = P6.make_rule_ext("hebbian_nostab", w0, bouton, PlasticityParams(seed=0, eta=P6.LEARN_ETA))
    for _ in range(80):
        P6.episode(rule, kc, da)
    fm = P6.failure_modes(rule, act)
    assert fm["runaway"] or fm["out_of_band"], f"expected instability, got {fm}"
    assert float(np.abs(rule.g).max()) > 2.0


def test_nostab_depression_goes_nonphysical_negative():
    """Depression without the soft floor drives gains negative (sign-inverted) -- a failure mode a
    magnitude homeostat (synaptic scaling) cannot repair; only the weight-dependent floor can."""
    w0, bouton, kc, da = _toy()
    act = P6.P.reachable_mask(kc)
    rule = P6.make_rule_ext("three_factor_nostab", w0, bouton, PlasticityParams(seed=0, eta=P6.LEARN_ETA))
    for _ in range(80):
        P6.episode(rule, kc, da, scale=True)  # even WITH synaptic scaling
    fm = P6.failure_modes(rule, act)
    assert fm["negative_gain"], "expected sign-inverted gains that scaling cannot fix"


def test_da_gated_retention_is_perfect():
    """DA-gated rule: presenting CS+ UNPAIRED (da=0) after training changes NOTHING (no intrinsic
    forgetting -- the PL04 negative, carried here as a continual-learning stability property)."""
    w0, bouton, kc, da = _toy()
    rule = P6.make_rule_ext("magnitude_dependent", w0, bouton, PlasticityParams(seed=0, eta=P6.LEARN_ETA))
    for _ in range(20):
        P6.episode(rule, kc, da)
    g_trained = rule.g.copy()
    for _ in range(20):
        P6.episode(rule, kc, np.zeros_like(da))  # unreinforced
    assert np.array_equal(rule.g, g_trained), "DA-gated rule drifted without reinforcement"


def test_competition_is_local_no_catastrophic_overwrite():
    """Training a second association B changes ONLY the synapses B shares with A; A-only synapses
    are untouched -> graceful, overlap-proportional coexistence (not catastrophic overwrite)."""
    w0, bouton, kc_A, da = _toy()
    # B activates a disjoint-ish set of KCs (shares only the first few with A)
    kc_B = np.zeros_like(kc_A)
    a_idx = np.where(kc_A > 0)[0]
    kc_B[a_idx[: len(a_idx) // 2]] = 1.0            # overlap = first half of A
    kc_B[np.where(kc_A == 0)[0][:5]] = 1.0          # plus some B-only KCs
    rule = P6.make_rule_ext("three_factor", w0, bouton, PlasticityParams(seed=0, eta=P6.LEARN_ETA))
    for _ in range(20):
        P6.episode(rule, kc_A, da)
    g_afterA = rule.g.copy()
    for _ in range(20):
        P6.episode(rule, kc_B, da)
    dg = rule.g - g_afterA
    a_only = P6.P.reachable_mask(kc_A) & (~P6.P.reachable_mask(kc_B))
    assert np.abs(dg[a_only]).max() <= 1e-9, "B overwrote A-only synapses (locality violated)"


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
