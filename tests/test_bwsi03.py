"""Fast invariants for EXP-BWSI03 (synaptic weight decomposition W0..W5).

These lock in the load-bearing claims WITHOUT running the spiking circuit (a tiny synthetic
KC->MBON matrix stands in for a trained compartment):

  (1) NO ground-truth leakage -- each level's checkpoint stores ONLY its own variables; the scalar
      (W1) checkpoint does NOT contain the raw contacts / gain / true bouton it is meant to abstract.
  (2) W1 scalar efficacy is SUFFICIENT for the PRIOR (linear) readout -- reconstructs it exactly,
      and BEATS the W0 population-average floor.
  (3) The headline DISSOCIATION: for the bidirectional magnitude-dependent (Davidson) rule a scalar
      (W1) is sufficient for the prior response but NOT for CONTINUED learning (its reconstructed
      presynaptic bouton / plasticity-sign crossover is corrupted, so new learning diverges from
      GT), whereas the pre/post decomposition (W2) recovers the true bouton and matches GT exactly.
      For the three_factor rule (no presynaptic sign variable; multiplicative depression) W1 already
      matches GT for continued learning -- the gap is rule-dependent, reported not averaged away.
  (4) RICHER-IS-NOT-BETTER -- W3/W4/W5 reconstruct a behaviourally identical rule to W2 (preserved
      negative; complexity not inflated), and storage increases monotonically along the ladder.

Frozen plastic_synapse reused READ-ONLY. Run: .venv/bin/python -m pytest tests/test_bwsi03.py -q
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-BWSI03"),
          os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from projectv.circuits.plastic_synapse import (  # noqa: E402
    PlasticityParams, baseline_gain_weights, make_rule,
)
from run_pl04 import present  # noqa: E402  (numpy local-learning step; no spiking)
import exp_bwsi03 as E  # noqa: E402


# --------------------------------------------------------------------------------------------
def _toy_gt(rule_name, seed=0):
    """A tiny synthetic 'trained' KC->MBON circuit: varied raw contacts (so bouton != w_eff) and a
    structured learned gain (a subset of KCs depressed) -- enough to exercise the full ladder."""
    rng = np.random.default_rng(seed)
    n_kc, n_mbon = 24, 2
    raw = np.zeros((n_kc, n_mbon))
    # sparse, strongly-varying contacts (orders of magnitude) so raw != col-normalised efficacy
    for j in range(n_mbon):
        rows = rng.choice(n_kc, size=16, replace=False)
        raw[rows, j] = rng.choice([1.0, 2.0, 5.0, 20.0, 60.0], size=16)
    w0, bouton = baseline_gain_weights(raw)
    params = PlasticityParams(seed=seed, eta=0.05)
    rule = make_rule(rule_name, w0, bouton, params)
    sel = np.where(raw[:, 0] > 0)[0][:6]
    rule.g[sel, :] *= 0.5                      # a structured "learned" depression
    gt = {"raw": raw, "w0": w0, "g": rule.g.copy(),
          "location": E._location_weights(raw),
          "stp_u": np.full(w0.shape, 0.5), "stp_x": np.ones(w0.shape),
          "receptor_mod": rule.receptor_mod.copy(), "ca": rule.ca.copy()}
    return gt, params


def _toy_kc(gt, seed):
    """A binary KC activation pattern (an 'odor') over the toy circuit."""
    rng = np.random.default_rng(seed)
    k = np.zeros(gt["raw"].shape[0])
    k[rng.choice(gt["raw"].shape[0], size=8, replace=False)] = 1.0
    return k


# --------------------------------------------------------------------------------------------
def test_no_ground_truth_leakage():
    """Each level's checkpoint contains ONLY its allowed variables; the scalar (W1) checkpoint does
    NOT carry the raw contacts / gain / true bouton it is supposed to abstract."""
    gt, _ = _toy_gt("magnitude_dependent")
    for level in E.LEVELS:
        cp = E.encode_checkpoint(level, gt)
        assert set(cp) <= E.ALLOWED_KEYS[level], f"{level} leaked keys {set(cp) - E.ALLOWED_KEYS[level]}"
        assert E._assert_no_leakage(cp)
    w1 = E.encode_checkpoint("W1", gt)
    assert "raw_contacts" not in w1 and "gain" not in w1          # the abstracted quantities
    # the stored scalar efficacy is NOT the raw contact matrix (no backdoor to the decomposition)
    assert not np.array_equal(w1["w_eff"], gt["raw"])
    w0cp = E.encode_checkpoint("W0", gt)
    assert np.isscalar(w0cp["pop_avg_efficacy"]) and "w_eff" not in w0cp  # no individualized strength
    # a checkpoint carrying an illegal key is rejected
    bad = dict(w1); bad["raw_contacts"] = gt["raw"]
    try:
        E._assert_no_leakage(bad)
        raise AssertionError("leak check should have failed")
    except AssertionError as e:
        assert "leaked keys" in str(e)


def test_W1_scalar_sufficient_for_prior_linear_readout_and_beats_floor():
    """W1 reconstructs the PRIOR linear readout EXACTLY (and so does W2); the W0 population-average
    floor does NOT -- establishing 'beats floor' as a real bar."""
    gt, params = _toy_gt("three_factor")
    kc = _toy_kc(gt, seed=3)
    gt_ro = kc @ (gt["g"] * gt["w0"])                            # per-MBON readout vector
    for level in ("W1", "W2", "W3", "W4", "W5"):
        rule = E.reconstruct_rule(E.encode_checkpoint(level, gt), "three_factor", params)
        assert np.allclose(kc @ rule.weights(), gt_ro, atol=1e-12), f"{level} prior readout not exact"
    floor = E.reconstruct_rule(E.encode_checkpoint("W0", gt), "three_factor", params)
    assert np.abs(kc @ floor.weights() - gt_ro).max() > 1e-6, "W0 floor must NOT reproduce the memory"


def test_W2_recovers_true_bouton_W1_corrupts_it():
    """The pre/post decomposition (W2) recovers the presynaptic bouton (and the magnitude-split
    crossover theta) EXACTLY; the scalar (W1) must infer bouton from the efficacy and gets it wrong
    -- the mechanism of the continued-learning gap for the Davidson rule."""
    gt, params = _toy_gt("magnitude_dependent")
    _, bouton_true = baseline_gain_weights(gt["raw"])
    r2 = E.reconstruct_rule(E.encode_checkpoint("W2", gt), "magnitude_dependent", params)
    r1 = E.reconstruct_rule(E.encode_checkpoint("W1", gt), "magnitude_dependent", params)
    assert np.allclose(r2.bouton, bouton_true)                   # W2: exact presynaptic scale
    assert not np.allclose(r1.bouton, bouton_true)               # W1: corrupted
    assert abs(r2.theta - np.median([  # W2 theta sits where GT's does
        params.ca_gain * params.tau_ca * params.ca_ref_activity * b
        for b in bouton_true[bouton_true > 0]])) < 1e-9
    assert abs(r1.theta - r2.theta) > 1e-9                       # W1 magnitude-split crossover is off


def test_continued_learning_gap_is_rule_dependent():
    """HEADLINE. From the checkpoint, continue learning a NEW memory and compare to the GT circuit
    learning the same memory:
      * magnitude_dependent (bidirectional; sign set by presynaptic bouton): W2 matches GT, W1 does
        NOT -> scalar insufficient for continued learning (needs the pre/post decomposition);
      * three_factor (multiplicative depression; no presynaptic sign variable): W1 already matches
        GT -> no gap. Reported per rule (not averaged away)."""
    new_kc = None
    d = np.array([1.0, 1.0])

    def continue_from(rule):
        for _ in range(8):
            present(rule, new_kc, d)
            present(rule, new_kc_minus, np.zeros_like(d))
        return rule.weights().copy()

    # magnitude_dependent: W1 diverges from GT, W2 matches GT
    gt, params = _toy_gt("magnitude_dependent", seed=1)
    new_kc = _toy_kc(gt, seed=11); new_kc_minus = _toy_kc(gt, seed=12)
    gt_rule = make_rule("magnitude_dependent", gt["w0"], baseline_gain_weights(gt["raw"])[1], params)
    gt_rule.g = gt["g"].copy()
    w_gt = continue_from(gt_rule)
    w_w2 = continue_from(E.reconstruct_rule(E.encode_checkpoint("W2", gt), "magnitude_dependent", params))
    w_w1 = continue_from(E.reconstruct_rule(E.encode_checkpoint("W1", gt), "magnitude_dependent", params))
    w_w0 = continue_from(E.reconstruct_rule(E.encode_checkpoint("W0", gt), "magnitude_dependent", params))
    assert np.allclose(w_w2, w_gt, atol=1e-9), "W2 must reproduce GT continued learning"
    assert not np.allclose(w_w1, w_gt, atol=1e-6), "W1 scalar must DIVERGE from GT continued learning"
    assert not np.allclose(w_w0, w_gt, atol=1e-6), "W0 floor must diverge from GT continued learning"
    # W1's continued-learning error exceeds W2's by a clear margin
    assert np.abs(w_w1 - w_gt).max() > 10 * np.abs(w_w2 - w_gt).max() + 1e-9

    # three_factor: W1 already matches GT (multiplicative depression commutes through g/w0 split)
    gt2, params2 = _toy_gt("three_factor", seed=1)
    new_kc = _toy_kc(gt2, seed=11); new_kc_minus = _toy_kc(gt2, seed=12)
    g2 = make_rule("three_factor", gt2["w0"], baseline_gain_weights(gt2["raw"])[1], params2)
    g2.g = gt2["g"].copy()
    w_gt2 = continue_from(g2)
    w_w1_2 = continue_from(E.reconstruct_rule(E.encode_checkpoint("W1", gt2), "three_factor", params2))
    assert np.allclose(w_w1_2, w_gt2, atol=1e-9), "three_factor: scalar W1 matches GT continued learning"


def test_richer_than_W2_adds_storage_not_fidelity():
    """W3/W4/W5 reconstruct a behaviourally IDENTICAL rule to W2 (the GT model has no location term
    and does not store the memory in STP/biochemistry), while storage increases monotonically along
    the ladder -- the preserved 'richer is not better' negative."""
    gt, params = _toy_gt("magnitude_dependent")
    r2 = E.reconstruct_rule(E.encode_checkpoint("W2", gt), "magnitude_dependent", params)
    for level in ("W3", "W4", "W5"):
        r = E.reconstruct_rule(E.encode_checkpoint(level, gt), "magnitude_dependent", params)
        assert np.allclose(r.weights(), r2.weights()) and np.allclose(r.bouton, r2.bouton)
    sizes = [E.storage_bytes(E.encode_checkpoint(lv, gt))["total_bytes"] for lv in E.LEVELS]
    assert all(b <= a for a, b in zip(sizes[1:], sizes[:-1])), "storage must be non-decreasing"
    assert sizes[E.LEVELS.index("W2")] > sizes[E.LEVELS.index("W1")], "W2 stores more than W1"
