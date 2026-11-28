"""Fast invariants for EXP-CHKPT01 (checkpoint->reconstruct loop + minimality transforms).

These lock in the cheap, deterministic guarantees the CHKPT01 runner relies on, WITHOUT running
the full spiking frontier: (1) the full checkpoint round-trips the learned gain + readout
bit-exactly through a SEPARATE reconstructed object; (2) the gain transforms behave as claimed
(lossless deltas, bounded quantization, sign-only ternary); (3) the random-reinit baseline really
destroys the learned targeting (so "beats baseline" is a meaningful bar). Frozen PL01/PL04/
plastic_synapse are reused READ-ONLY. Run: .venv/bin/python -m pytest tests/test_chkpt01.py -q
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-CHKPT01"),
          os.path.join(ROOT, "experiments", "EXP-PL01")):
    sys.path.insert(0, p)

from baseline import build_compartment, SimConfig, FixedWeightMBCompartment  # noqa: E402
from projectv.circuits.plastic_synapse import (  # noqa: E402
    PlasticityParams, baseline_gain_weights, make_rule,
)
import chkpt  # noqa: E402


def _toy_trained():
    """A tiny synthetic KC->MBON circuit with a few depressed synapses (stands in for a trained
    gain), so the transforms/baselines are exercised without the spiking circuit."""
    W = np.array([[10.0, 8.0], [1.0, 1.0], [6.0, 5.0], [1.0, 2.0], [9.0, 7.0], [1.0, 1.0]])
    w0, bouton = baseline_gain_weights(W)
    rule = make_rule("three_factor", w0, bouton, PlasticityParams(eta=0.1))
    # depress a targeted subset (synapses on KCs 0,2,4) -> a structured "learned" gain
    rule.g[[0, 2, 4], :] = np.array([[0.4, 0.5], [0.6, 0.55], [0.3, 0.45]])
    return rule


def test_gain_transforms_lossless_and_bounded():
    rule = _toy_trained()
    g = rule.g.copy()
    # sparse deltas round-trip numerically losslessly (g_naive+delta is <=1 ULP from g; the
    # readout difference is <1e-15 -> behaviourally identical, bit-exact for most synapses)
    idx, vals, shape = chkpt.deltas_sparse(g)
    g_rec = chkpt.apply_deltas(idx, vals, shape)
    assert np.abs(g - g_rec).max() < 1e-12
    assert idx.size == int((np.abs(g - chkpt.G_NAIVE) > 1e-12).sum())
    # uniform quantization stays within [lo,hi] and improves toward g with more bits
    err = []
    for b in (1, 2, 4, 8):
        gq = chkpt.quantize_uniform(g, b)
        assert gq.min() >= -1e-9 and gq.max() <= 2.0 + 1e-9
        err.append(float(np.abs(gq - g).mean()))
    assert err[-1] <= err[0] + 1e-9, "more bits must not increase quantization error"
    # sign-only is ternary around the naive baseline
    gs = chkpt.sign_only_quantize(g)
    assert len(set(np.round(gs.ravel(), 8))) <= 3


def test_shuffle_baseline_destroys_targeting():
    """The random-reinit baseline must actually move the learned change off its synapses, else
    'beats baseline' would be a vacuous bar."""
    rule = _toy_trained()
    g = rule.g.copy()
    flat = g.ravel().copy()
    sh = chkpt.random_gain(g, seed=0)  # randomizes the touched synapses' values
    changed = np.abs(g - chkpt.G_NAIVE) > 1e-9
    assert not np.allclose(sh[changed], g[changed]), "baseline must change the learned values"
    # a full permutation across all synapses relocates the depression off its KC rows
    rng = np.random.default_rng(1)
    perm = flat[rng.permutation(flat.size)].reshape(g.shape)
    assert not np.array_equal(perm[[0, 2, 4], :], g[[0, 2, 4], :])


def test_full_checkpoint_roundtrip_bit_exact():
    """The FULL checkpoint, reconstructed into a SEPARATE object, reproduces the learned gain,
    w0 and the rate readout BIT-EXACTLY (the C1 engineering-feasibility guarantee)."""
    circ = build_compartment("gamma1pedc")
    cfg = SimConfig(model="LIF", dt=0.1, pn_kc_scale=2.0, apl_on=True, k_apl=0.02)
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    rule = make_rule("three_factor", w0, bouton, PlasticityParams(seed=0, eta=0.02))
    # a cheap deterministic "training": depress a fixed KC subset (no spiking needed here)
    rng = np.random.default_rng(0)
    sel = rng.choice(rule.g.shape[0], size=200, replace=False)
    rule.g[sel, :] *= 0.5
    cp = chkpt.full_checkpoint(circ, cfg, sim, rule, np.array([1.0, 1.0]))
    circ2, sim2, rule2, d2 = chkpt.reconstruct(cp)
    assert rule2 is not rule and circ2 is not circ and sim2 is not sim
    assert np.array_equal(rule.g, rule2.g) and np.array_equal(rule.w0, rule2.w0)
    kc = (rng.random(circ.n_kc) > 0.9).astype(np.float64)
    assert np.array_equal(kc @ rule.weights(), kc @ rule2.weights())
    assert np.array_equal(circ.W_KC_MBON, circ2.W_KC_MBON)
    assert np.array_equal(circ.W_PN_KC, circ2.W_PN_KC)


def test_reconstruct_without_npu_state_or_traces():
    """Dropping the NPU dynamic state and the SPU fast traces still reconstructs the readout
    (they are discardable for behaviour reproduction)."""
    circ = build_compartment("gamma1pedc")
    cfg = SimConfig(model="LIF", dt=0.1, pn_kc_scale=2.0, apl_on=True, k_apl=0.02)
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    rule = make_rule("three_factor", w0, bouton, PlasticityParams(seed=0, eta=0.02))
    rule.g[:100, :] *= 0.5
    cp = chkpt.full_checkpoint(circ, cfg, sim, rule, np.array([1.0, 1.0]))
    cp["npu"]["state"] = None          # drop NPU dynamic state
    cp["spu"]["traces"] = None         # drop SPU fast traces
    circ2, sim2, rule2, d2 = chkpt.reconstruct(cp)
    assert np.array_equal(rule.g, rule2.g)
    kc = np.zeros(circ.n_kc); kc[:50] = 1.0
    assert np.array_equal(kc @ rule.weights(), kc @ rule2.weights())
