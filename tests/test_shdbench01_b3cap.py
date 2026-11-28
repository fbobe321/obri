"""Unit tests for EXP-SHDBENCH01 B3-CAP (shuffled-Hebbian capacity control).

B3-CAP isolates Hebbian STRUCTURE from fast-weight CAPACITY: it is IDENTICAL to B3 except
the Hebbian outer product permutes the postsynaptic index by a FIXED deterministic
permutation, so the pre->post association is meaningless while A's magnitude / Frobenius
norm / non-negativity / SynOp cost / gradient pathway are all preserved.

Covers the B3-CAP deliverable contract:
  - the shuffled control preserves A's Frobenius norm EXACTLY vs plain Hebbian, for an
    IDENTICAL (pre, post) update trajectory (orthogonality of the permutation), and the
    shuffled A is an exact ROW permutation of the Hebbian A,
  - a FIXED permutation is used (same every step; a true bijection), NO per-step RNG, and an
    enabled B3-CAP forward perturbs NO global RNG (paired CTRL reproduces baseline bit-exact),
  - B3-CAP is deterministic (train == eval; two forwards identical),
  - shuffle preserves non-negativity and adds ZERO trainable params (capacity-matched),
  - STRICT no-op when disabled (shuffle=True, enabled=False -> bit-exact B0), and CTRL
    (plasticity=None) stays bit-for-bit the B0 baseline,
  - the runner reuses the frozen weak_fast regime and reads TEST only for the final eval.

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_b3cap.py -q
"""
import os
import inspect

import numpy as np
import pytest
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from benchmark import snn_model as SM
from benchmark import mechanisms as MECH


def _run_update_traj(p, B, nH, n_steps, seed=0):
    """Drive a plasticity object with a fixed synthetic (pre, post) spike trajectory,
    returning the list of A Frobenius norms after each step."""
    p.reset_state(B, nH, torch.device("cpu"))
    g = torch.Generator().manual_seed(seed)
    norms = []
    for _ in range(n_steps):
        pre = (torch.rand(B, nH, generator=g) > 0.6).float()
        post = (torch.rand(B, nH, generator=g) > 0.6).float()
        p.update(pre, post)
        norms.append(float(torch.linalg.norm(p.A)))
    return norms


# ------------------------------------------------- orthogonality: Frobenius norm preserved
def test_shuffle_preserves_frobenius_norm_vs_hebbian():
    """For the SAME (pre, post) trajectory, the shuffled-Hebbian A has the EXACT Frobenius
    norm of the plain Hebbian A at every step (a permutation is orthogonal / norm-preserving),
    yet the two A matrices are NOT identical (the association is genuinely shuffled)."""
    B, nH, n_steps = 4, 32, 25
    kw = dict(eta=0.05, lam=0.9, enabled=True)
    ph = MECH.HebbianFastWeights(shuffle=False, **kw)
    ps = MECH.HebbianFastWeights(shuffle=True, perm_seed=0, **kw)
    nh = _run_update_traj(ph, B, nH, n_steps, seed=7)
    ns = _run_update_traj(ps, B, nH, n_steps, seed=7)       # identical trajectory (same seed)
    for a, b in zip(nh, ns):
        assert abs(a - b) <= 1e-5 * max(1.0, a)             # norms match to fp eps
    assert not torch.equal(ph.A, ps.A)                      # but A itself differs (shuffled)


def test_shuffled_A_is_exact_row_permutation_of_hebbian_A():
    """A_cap = A_hebb[:, perm, :] exactly (post-index permutation of the outer product,
    preserved under the linear decay+accumulate). This is WHY the Frobenius norm is identical
    and the i-j association is destroyed."""
    B, nH, n_steps = 3, 16, 20
    kw = dict(eta=0.03, lam=0.95, enabled=True)
    ph = MECH.HebbianFastWeights(shuffle=False, **kw)
    ps = MECH.HebbianFastWeights(shuffle=True, perm_seed=2, **kw)
    _run_update_traj(ph, B, nH, n_steps, seed=11)
    _run_update_traj(ps, B, nH, n_steps, seed=11)
    assert torch.equal(ps.A, ph.A[:, ps.perm, :])


# ------------------------------------------------- fixed permutation, no RNG, deterministic
def test_permutation_is_fixed_and_a_true_bijection():
    """The permutation is a genuine bijection of the n_hidden post indices and is the SAME
    across resets/steps (no per-step randperm)."""
    p = MECH.HebbianFastWeights(eta=0.02, lam=0.9, enabled=True, shuffle=True, perm_seed=3)
    p.reset_state(2, 48, torch.device("cpu"))
    perm1 = p.perm.clone()
    assert sorted(perm1.tolist()) == list(range(48))        # a permutation of 0..n-1
    assert not torch.equal(perm1, torch.arange(48))         # not the identity (seed 3)
    # drive several updates then reset again: the cached perm must be unchanged (fixed)
    _run_update_traj(p, 2, 48, 5, seed=1)
    p.reset_state(2, 48, torch.device("cpu"))
    assert torch.equal(p.perm, perm1)


def test_b3cap_forward_does_not_perturb_global_rng():
    """An enabled B3-CAP forward must leave the global torch RNG where a B0 forward would
    -> paired CTRL seeds reproduce the baseline bit-for-bit (the perm uses a LOCAL gen)."""
    x = (torch.rand(2, 30, 700) > 0.9).float()
    torch.manual_seed(321)
    base = SM.build_model(arch="recurrent", n_hidden=16, seed=1)
    base.train(); base(x)
    after_base = torch.randn(5)
    torch.manual_seed(321)
    cap = SM.build_model(arch="recurrent", n_hidden=16, seed=1,
                         plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True,
                                                            shuffle=True, perm_seed=0))
    cap.train(); cap(x)
    after_cap = torch.randn(5)
    assert torch.equal(after_base, after_cap)               # B3-CAP consumed NO global RNG


def test_b3cap_deterministic_train_equals_eval():
    """No RNG: the same input yields identical output in train and eval mode."""
    x = (torch.rand(3, 30, 700) > 0.85).float()
    mdl = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                         plasticity=MECH.HebbianFastWeights(eta=0.03, lam=0.95, enabled=True,
                                                            shuffle=True, perm_seed=0))
    mdl.train(); o_train = mdl(x)
    mdl.eval();  o_eval = mdl(x)
    assert torch.equal(o_train, o_eval)


# ------------------------------------------------- non-negativity preserved, capacity-matched
def test_shuffle_preserves_non_negativity():
    """Row permutation of a non-negative Hebbian update stays non-negative (the excitatory
    drift is preserved)."""
    p = MECH.HebbianFastWeights(eta=0.05, lam=0.9, enabled=True, shuffle=True, perm_seed=0)
    _run_update_traj(p, 4, 32, 30, seed=9)
    assert float(p.A.min()) >= 0.0


def test_shuffle_zero_trainable_params_capacity_matched():
    assert MECH.HebbianFastWeights(eta=0.02, lam=0.95, shuffle=True).extra_params() == []
    ctrl = SM.build_model(arch="recurrent", n_hidden=64, seed=0)
    cap = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                         plasticity=MECH.HebbianFastWeights(eta=0.02, lam=0.95, enabled=True,
                                                            shuffle=True, perm_seed=0))
    assert SM.count_params(cap) == SM.count_params(ctrl)    # identical trainable params


# ------------------------------------------------- strict no-op when disabled; CTRL bit-exact
def test_disabled_b3cap_is_bit_exact_b0():
    """shuffle=True but enabled=False -> the layer skips the seam -> bit-for-bit B0."""
    x = (torch.rand(3, 60, 700) > 0.6).float()
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    off = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                         plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=False,
                                                            shuffle=True, perm_seed=0))
    base.train(); off.train()
    assert torch.equal(base(x), off(x))


def test_enabled_b3cap_changes_forward_and_differs_from_plain_b3():
    """Enabled B3-CAP changes the forward vs B0, and (shuffled association) differs from plain
    B3 at the same (eta, lambda)."""
    x = (torch.rand(3, 60, 700) > 0.6).float()
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    b3 = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                        plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True))
    cap = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                         plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True,
                                                            shuffle=True, perm_seed=0))
    for m in (base, b3, cap):
        m.train()
    o_base, o_b3, o_cap = base(x), b3(x), cap(x)
    assert not torch.equal(o_base, o_cap)      # capacity/drift changes the forward
    assert not torch.equal(o_b3, o_cap)        # shuffled structure differs from true Hebb


def test_ctrl_plasticity_none_is_bit_exact_b0():
    """The CTRL arm (plasticity=None) is bit-for-bit the B0 baseline (reuse validity)."""
    x = (torch.rand(3, 40, 700) > 0.9).float()
    a = SM.build_model(arch="recurrent", n_hidden=48, seed=13)
    b = SM.build_model(arch="recurrent", n_hidden=48, seed=13, plasticity=None)
    a.train(); b.train()
    assert torch.equal(a(x), b(x))


# ------------------------------------------------- runner: frozen regime, no test leakage
def test_runner_reuses_frozen_weak_fast_and_reads_test_once():
    """The B3-CAP runner must NOT re-select a regime (frozen weak_fast) and must load the TEST
    split exactly once (final eval only)."""
    from benchmark import run_mechanism_b3cap as RUN
    assert RUN.FROZEN_REGIME == "weak_fast"
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    # no val-based selection anywhere (regime is frozen from B3's selection)
    assert "select_regime" not in src, "B3-CAP must not re-select any regime"
