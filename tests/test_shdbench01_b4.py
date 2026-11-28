"""Unit tests for EXP-SHDBENCH01 B4 (firing-rate homeostasis, per-unit adaptive threshold).

Covers the B4 deliverable contract:
  - the homeostasis seam is a STRICT no-op when absent OR disabled (B0 bit-for-bit, and the
    existing B1/B2/B3 paths stay bit-exact),
  - an ENABLED B4 forward changes the forward pass (the per-unit threshold is modulated),
  - the control law is correct: a unit firing ABOVE the target rate gets DOWN-regulated
    (theta > 1 -> higher threshold), a unit firing BELOW target gets UP-regulated (theta < 1),
  - theta is DETACHED (requires_grad False; no slow-weight gradient through theta) and the B4
    update perturbs NO global RNG (paired CTRL reproduces baseline bit-for-bit),
  - the effective threshold nonetheless passes gradient to the slow weights (co-adaptation),
  - B4 adds ZERO trainable params -> a B0 control at the same size is capacity-matched,
  - B4 is deterministic: train == eval (no eval-convention split),
  - the runner's regime-SELECTION path reads NO test data (no leakage).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_b4.py -q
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
from benchmark import run_mechanism_b4 as RUN
from benchmark import shd_data as D


# --------------------------------------------------------------- strict no-op: absent & disabled
def test_absent_homeostasis_is_bit_exact_b0():
    """No homeostasis object -> the recurrent forward is bit-for-bit the B0 baseline."""
    x = (torch.rand(3, 40, 700) > 0.9).float()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=5)                  # no homeostasis
    also = SM.build_model(arch="recurrent", n_hidden=32, seed=5, homeostasis=None)
    base.train(); also.train()
    assert torch.equal(base(x), also(x))


def test_disabled_homeostasis_is_bit_exact_b0_and_enabled_changes_forward():
    # dense drive + enough steps so the hidden layer actually spikes (otherwise theta never
    # moves and B4 is a legitimate no-op). n_hidden=64, T=60, density ~0.4 -> healthy rate.
    x = (torch.rand(3, 60, 700) > 0.6).float()
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    off = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                         homeostasis=MECH.Homeostasis(r_star=0.1, beta=0.2, enabled=False))
    on = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                        homeostasis=MECH.Homeostasis(r_star=0.1, beta=0.2, enabled=True))
    for m in (base, off, on):
        m.train()
    o_base, o_off, o_on = base(x), off(x), on(x)
    assert torch.equal(o_base, o_off)          # disabled homeostasis == B0, bit-exact
    assert not torch.equal(o_base, o_on)       # enabled adaptive threshold changes the forward


def test_b2_and_b3_paths_stay_bit_exact_with_homeostasis_seam_present():
    """The new seam must not perturb the existing B2 (STP) / B3 (plasticity) paths (no
    homeostasis passed -> identical to pre-B4 behaviour). Both are deterministic."""
    x = (torch.rand(3, 40, 700) > 0.9).float()
    stp = lambda: MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1, tau_fac=0.0, enabled=True)
    a = SM.build_model(arch="recurrent", n_hidden=32, seed=7, mechanism_rec=stp())
    b = SM.build_model(arch="recurrent", n_hidden=32, seed=7, mechanism_rec=stp(), homeostasis=None)
    a.train(); b.train()
    assert torch.equal(a(x), b(x))             # B2 path unchanged by the B4 seam
    heb = lambda: MECH.HebbianFastWeights(eta=0.05, lam=0.95, enabled=True)
    c = SM.build_model(arch="recurrent", n_hidden=32, seed=9, plasticity=heb())
    d = SM.build_model(arch="recurrent", n_hidden=32, seed=9, plasticity=heb(), homeostasis=None)
    c.train(); d.train()
    assert torch.equal(c(x), d(x))             # B3 path unchanged by the B4 seam


# --------------------------------------------------------------- control-law sanity
def test_unit_above_target_is_down_regulated_and_below_is_up_regulated():
    """theta <- theta*(1+beta*(r_est-r*)): a unit firing ABOVE r* raises its threshold
    (theta>1, down-regulate); a unit firing BELOW r* lowers it (theta<1, up-regulate)."""
    h = MECH.Homeostasis(r_star=0.2, beta=0.5, tau=5.0, enabled=True)
    h.reset_state(1, 2, torch.device("cpu"))
    assert torch.allclose(h.theta, torch.ones(1, 2))          # theta := 1 at sequence start
    # unit 0 fires every step (rate -> 1 >> r*); unit 1 never fires (rate -> 0 << r*)
    for _ in range(30):
        h.update(torch.tensor([[1.0, 0.0]]))
    assert float(h.theta[0, 0]) > 1.0                         # above target -> threshold up
    assert float(h.theta[0, 1]) < 1.0                         # below target -> threshold down
    # the effective threshold tracks theta (base * theta)
    th = h.threshold(1.0)
    assert float(th[0, 0]) > 1.0 and float(th[0, 1]) < 1.0


def test_theta_clipped_to_bounds():
    h = MECH.Homeostasis(r_star=0.0, beta=0.9, tau=1.0, theta_min=0.5, theta_max=1.5, enabled=True)
    h.reset_state(1, 1, torch.device("cpu"))
    for _ in range(200):                                       # drive theta hard upward
        h.update(torch.tensor([[1.0]]))
    assert float(h.theta[0, 0]) <= 1.5 + 1e-6                  # clamped at theta_max
    assert float(h.theta[0, 0]) >= 0.5 - 1e-6


def test_rest_rate_estimate_at_target_no_drift_without_spikes():
    """r_est rests at r*; with spikes exactly at r* each step the drive stays ~0 initially."""
    h = MECH.Homeostasis(r_star=0.3, beta=0.5, tau=10.0, enabled=True)
    h.reset_state(1, 1, torch.device("cpu"))
    assert abs(float(h.r_est[0, 0]) - 0.3) < 1e-6             # r_est := r*
    h.update(torch.tensor([[0.3]]))                           # spike "rate" exactly at target
    assert abs(float(h.theta[0, 0]) - 1.0) < 1e-6            # (r_est-r*)=0 -> theta unchanged


# --------------------------------------------------------------- theta is detached (BPTT-safety)
def test_theta_is_detached_no_grad():
    """theta/r_est are built from .detach()ed spikes -> requires_grad False (no slow grad)."""
    h = MECH.Homeostasis(r_star=0.1, beta=0.2, enabled=True)
    h.reset_state(2, 5, torch.device("cpu"))
    post = torch.rand(2, 5, requires_grad=True)
    h.update(post)
    assert h.theta.requires_grad is False
    assert h.theta.grad_fn is None
    assert h.r_est.requires_grad is False


def test_b4_forward_does_not_perturb_global_rng():
    """An ENABLED-B4 forward must leave the global torch RNG stream where a B0 forward would
    -> paired CTRL seeds reproduce the baseline bit-for-bit."""
    x = (torch.rand(2, 30, 700) > 0.9).float()
    torch.manual_seed(321)
    base = SM.build_model(arch="recurrent", n_hidden=16, seed=1)
    base.train(); base(x)
    after_base = torch.randn(5)
    torch.manual_seed(321)
    on = SM.build_model(arch="recurrent", n_hidden=16, seed=1,
                        homeostasis=MECH.Homeostasis(r_star=0.1, beta=0.2, enabled=True))
    on.train(); on(x)
    after_on = torch.randn(5)
    assert torch.equal(after_base, after_on)   # B4 consumed NO global RNG (pure arithmetic)


def test_threshold_passes_gradient_to_slow_weights():
    """Co-adaptation is wired: with homeostasis ON, w_rec still receives a gradient (the
    effective threshold shapes the forward spikes even though theta itself is detached)."""
    x = (torch.rand(2, 25, 700) > 0.9).float()
    y = torch.randint(0, 20, (2,))
    m = SM.build_model(arch="recurrent", n_hidden=24, seed=3,
                       homeostasis=MECH.Homeostasis(r_star=0.1, beta=0.2, enabled=True))
    m.train()
    loss = torch.nn.functional.cross_entropy(m(x), y)
    loss.backward()
    assert m.w_rec.grad is not None and float(m.w_rec.grad.abs().sum()) > 0.0


# --------------------------------------------------------------- deterministic: train == eval
def test_b4_deterministic_train_equals_eval():
    """No RNG: the same spike pattern yields identical output in train and eval mode."""
    x = (torch.rand(3, 30, 700) > 0.9).float()
    mdl = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                         homeostasis=MECH.Homeostasis(r_star=0.15, beta=0.1, enabled=True))
    mdl.train()
    o_train = mdl(x)
    mdl.eval()
    o_eval = mdl(x)
    assert torch.equal(o_train, o_eval)


# --------------------------------------------------------------- capacity-matched (zero params)
def test_zero_trainable_params_capacity_matched():
    assert MECH.Homeostasis(r_star=0.15, beta=0.05).extra_params() == []
    ctrl = SM.build_model(arch="recurrent", n_hidden=64, seed=0)
    mech = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          homeostasis=MECH.Homeostasis(r_star=0.15, beta=0.05, enabled=True))
    assert SM.count_params(mech) == SM.count_params(ctrl)   # identical trainable params


# --------------------------------------------------------------- param validation
def test_param_validation():
    with pytest.raises(ValueError):
        MECH.Homeostasis(r_star=1.5)            # target rate must be in [0,1]
    with pytest.raises(ValueError):
        MECH.Homeostasis(beta=-0.1)             # beta must be >= 0
    with pytest.raises(ValueError):
        MECH.Homeostasis(tau=0.0)               # tau must be > 0
    with pytest.raises(ValueError):
        MECH.Homeostasis(theta_min=2.0, theta_max=1.0)   # require min <= max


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
        Xtr, ytr, Xval, yval, regimes=["near_weak"], binarize=True, surr_scale=5.0,
        epochs=1, patience=1, batch=8, lr=2e-3, max_minutes=1.0, threads=1, n_hidden=8,
        log=lambda *a, **k: None)
    assert best_regime == "near_weak" and len(sweep) == 1 and ctrl_eff["arm"] == "CTRL"


def test_runner_loads_test_only_in_final_eval():
    """Source-level guard: the ONLY load_binned("test") in the runner is the final eval,
    and the selection function body never references the test split."""
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    sel_src = inspect.getsource(RUN.select_regime)
    assert "load_binned" not in sel_src, "selection must not load any split"
    assert "Xte" not in sel_src and "yte" not in sel_src, "selection must not see test tensors"
