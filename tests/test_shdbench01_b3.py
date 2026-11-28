"""Unit tests for EXP-SHDBENCH01 B3 (long-term / Hebbian plasticity, detached fast weights).

Covers the B3 deliverable contract:
  - the plasticity seam is a STRICT no-op when absent OR disabled (B0 bit-for-bit, and the
    existing B1/B2 paths stay bit-exact),
  - an ENABLED B3 forward changes the forward pass (associative A-current is injected),
  - the fast-weight matrix A accumulates Hebbian structure (outer(post, pre)) and decays,
  - A is DETACHED (requires_grad False; no slow-weight gradient through A) and the B3 update
    perturbs NO global RNG (paired CTRL reproduces baseline bit-for-bit),
  - the A-current nonetheless passes gradient to the slow weights (co-adaptation is wired),
  - B3 adds ZERO trainable params -> a B0 control at the same size is capacity-matched,
  - B3 is deterministic: train == eval (no eval-convention split),
  - the runner's regime-SELECTION path reads NO test data (no leakage).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_b3.py -q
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
from benchmark import metrics as MET
from benchmark import train as T
from benchmark import run_mechanism_b3 as RUN
from benchmark import shd_data as D


# --------------------------------------------------------------- strict no-op: absent & disabled
def test_absent_plasticity_is_bit_exact_b0():
    """No plasticity object -> the recurrent forward is bit-for-bit the B0 baseline."""
    x = (torch.rand(3, 40, 700) > 0.9).float()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=5)                 # no plasticity
    also = SM.build_model(arch="recurrent", n_hidden=32, seed=5, plasticity=None)
    base.train(); also.train()
    assert torch.equal(base(x), also(x))


def test_disabled_plasticity_is_bit_exact_b0_and_enabled_changes_forward():
    # dense drive + enough steps so the hidden layer actually spikes (otherwise pre_rec=0
    # and B3 is a legitimate no-op). n_hidden=64, T=60, density ~0.4 -> healthy recurrent rate.
    x = (torch.rand(3, 60, 700) > 0.6).float()
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    off = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                         plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=False))
    on = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                        plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True))
    for m in (base, off, on):
        m.train()
    o_base, o_off, o_on = base(x), off(x), on(x)
    assert torch.equal(o_base, o_off)          # disabled plasticity == B0, bit-exact
    assert not torch.equal(o_base, o_on)       # enabled fast weights change the forward pass


def test_b1_b2_paths_stay_bit_exact_with_plasticity_seam_present():
    """The new seam must not perturb the existing B1 / B2 presyn mechanisms (no plasticity
    passed -> identical to pre-B3 behaviour). B2 is deterministic so we can assert equality."""
    x = (torch.rand(3, 40, 700) > 0.9).float()
    # B2 (STP) at the recurrent presyn seam, NO plasticity -> unchanged by the B3 seam.
    stp = lambda: MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1, tau_fac=0.0, enabled=True)
    a = SM.build_model(arch="recurrent", n_hidden=32, seed=7, mechanism_rec=stp())
    b = SM.build_model(arch="recurrent", n_hidden=32, seed=7, mechanism_rec=stp(), plasticity=None)
    a.train(); b.train()
    assert torch.equal(a(x), b(x))


# --------------------------------------------------------------- A accumulates Hebbian structure
def test_A_accumulates_hebbian_outer_product_and_decays():
    """A <- lam*A + eta*outer(post, pre): entry (i,j) grows iff post_i & pre_j co-fire, and
    decays by lam each step."""
    p = MECH.HebbianFastWeights(eta=0.1, lam=0.5, enabled=True)
    p.reset_state(1, 4, torch.device("cpu"))
    assert torch.count_nonzero(p.A) == 0                      # A := 0 at sequence start
    pre = torch.tensor([[1., 0., 1., 0.]])
    post = torch.tensor([[1., 1., 0., 0.]])
    p.update(pre, post)
    # co-active (post_i=1, pre_j=1): (0,0),(0,2),(1,0),(1,2) -> eta
    for (i, j) in [(0, 0), (0, 2), (1, 0), (1, 2)]:
        assert abs(float(p.A[0, i, j]) - 0.1) < 1e-6
    assert abs(float(p.A[0, 2, 0])) < 1e-9                    # post_2=0 -> no accumulation
    # second step, no spikes -> pure decay by lam
    z = torch.zeros(1, 4)
    p.update(z, z)
    assert abs(float(p.A[0, 0, 0]) - 0.05) < 1e-6             # 0.1 * lam(0.5)


def test_A_current_matches_bmm_form():
    """The A-current is current_i = sum_j A[i,j] pre_j (= bmm(A, pre))."""
    p = MECH.HebbianFastWeights(eta=1.0, lam=0.9, enabled=True)
    p.reset_state(1, 3, torch.device("cpu"))
    p.A = torch.tensor([[[1., 2., 0.], [0., 0., 3.], [4., 0., 0.]]])
    pre = torch.tensor([[1., 1., 1.]])
    cur = p.current(pre)
    assert torch.allclose(cur, torch.tensor([[3., 3., 4.]]))  # row sums over active pre


# --------------------------------------------------------------- A is detached (BPTT-safety)
def test_A_is_detached_no_grad():
    """A is built from .detach()ed spikes -> requires_grad is False (no slow-weight grad)."""
    p = MECH.HebbianFastWeights(eta=0.1, lam=0.9, enabled=True)
    p.reset_state(2, 5, torch.device("cpu"))
    pre = torch.rand(2, 5, requires_grad=True)
    post = torch.rand(2, 5, requires_grad=True)
    p.update(pre, post)
    assert p.A.requires_grad is False
    # the stored A carries no graph back to pre/post
    assert p.A.grad_fn is None


def test_b3_forward_does_not_perturb_global_rng():
    """An ENABLED-B3 forward must leave the global torch RNG stream where a B0 forward would
    -> paired CTRL seeds reproduce the baseline bit-for-bit."""
    x = (torch.rand(2, 30, 700) > 0.9).float()
    torch.manual_seed(321)
    base = SM.build_model(arch="recurrent", n_hidden=16, seed=1)
    base.train(); base(x)
    after_base = torch.randn(5)
    torch.manual_seed(321)
    on = SM.build_model(arch="recurrent", n_hidden=16, seed=1,
                        plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True))
    on.train(); on(x)
    after_on = torch.randn(5)
    assert torch.equal(after_base, after_on)   # B3 consumed NO global RNG (pure arithmetic)


def test_a_current_passes_gradient_to_slow_weights():
    """Co-adaptation is wired: with fast weights ON, w_rec still receives a gradient (the
    A-current passes gradient to pre_rec even though A itself is detached)."""
    x = (torch.rand(2, 25, 700) > 0.9).float()
    y = torch.randint(0, 20, (2,))
    m = SM.build_model(arch="recurrent", n_hidden=24, seed=3,
                       plasticity=MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True))
    m.train()
    loss = torch.nn.functional.cross_entropy(m(x), y)
    loss.backward()
    assert m.w_rec.grad is not None and float(m.w_rec.grad.abs().sum()) > 0.0


# --------------------------------------------------------------- deterministic: train == eval
def test_b3_deterministic_train_equals_eval():
    """No RNG: the same spike pattern yields identical output in train and eval mode."""
    x = (torch.rand(3, 30, 700) > 0.9).float()
    mdl = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                         plasticity=MECH.HebbianFastWeights(eta=0.03, lam=0.95, enabled=True))
    mdl.train()
    o_train = mdl(x)
    mdl.eval()
    o_eval = mdl(x)
    assert torch.equal(o_train, o_eval)


# --------------------------------------------------------------- capacity-matched (zero params)
def test_zero_trainable_params_capacity_matched():
    assert MECH.HebbianFastWeights(eta=0.02, lam=0.95).extra_params() == []
    ctrl = SM.build_model(arch="recurrent", n_hidden=64, seed=0)
    mech = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          plasticity=MECH.HebbianFastWeights(eta=0.02, lam=0.95, enabled=True))
    assert SM.count_params(mech) == SM.count_params(ctrl)   # identical trainable params


# --------------------------------------------------------------- param validation
def test_param_validation():
    with pytest.raises(ValueError):
        MECH.HebbianFastWeights(eta=-0.1)
    with pytest.raises(ValueError):
        MECH.HebbianFastWeights(lam=1.0)        # lambda must be < 1
    with pytest.raises(ValueError):
        MECH.HebbianFastWeights(lam=-0.1)


# --------------------------------------------------------------- no test leakage in selection
def test_selection_reads_no_test_data(monkeypatch):
    """Regime SELECTION must never read the TEST split. We monkeypatch the loaders to EXPLODE
    on any 'test' access and run a tiny selection on synthetic arrays; it must not raise."""
    def _boom_load(split, *a, **k):
        assert split != "test", "selection touched the TEST split -> leakage!"
        raise AssertionError("selection must not call load_binned at all")

    def _boom_speakers(split, *a, **k):
        raise AssertionError("selection must not call load_speakers")

    monkeypatch.setattr(D, "load_binned", _boom_load)
    monkeypatch.setattr(D, "load_speakers", _boom_speakers)
    monkeypatch.setattr(RUN, "CKPT_DIR", None)   # no checkpoint writes in the unit test

    rng = np.random.default_rng(0)
    Xtr = (rng.random((16, 6, 700)) > 0.9).astype(np.uint8)
    ytr = rng.integers(0, 20, size=16)
    Xval = (rng.random((8, 6, 700)) > 0.9).astype(np.uint8)
    yval = rng.integers(0, 20, size=8)
    best_regime, sweep, ctrl_eff = RUN.select_regime(
        Xtr, ytr, Xval, yval, regimes=["weak_fast"], binarize=True, surr_scale=5.0,
        epochs=1, patience=1, batch=8, lr=2e-3, max_minutes=1.0, threads=1, n_hidden=8,
        log=lambda *a, **k: None)
    assert best_regime == "weak_fast" and len(sweep) == 1 and ctrl_eff["arm"] == "CTRL"


def test_runner_loads_test_only_in_final_eval():
    """Source-level guard: the ONLY load_binned("test") in the runner is the final eval,
    and the selection function body never references the test split."""
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    sel_src = inspect.getsource(RUN.select_regime)
    assert "load_binned" not in sel_src, "selection must not load any split"
    assert "Xte" not in sel_src and "yte" not in sel_src, "selection must not see test tensors"
