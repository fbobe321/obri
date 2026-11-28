"""Unit tests for EXP-SHDBENCH01 A2 (set-point control: dynamic regulation vs rate constraint).

Covers the A2 deliverable contract:
  - CONTROL VALIDITY of StaticThreshold: a CONSTANT uniform threshold gain with NO feedback
    (update() is a strict no-op -> theta never changes), zero trainable params, deterministic
    (no global RNG perturbation; train == eval),
  - gain=1.0 -> bit-exact B0 (the control reduces to the baseline); gain>1 -> raises the
    effective threshold and LOWERS the firing rate (a genuine rate CONSTRAINT),
  - the control differs from B4 ONLY in being static (no r_est->theta adaptation),
  - no test leakage: the gain is tuned on the val path only; the runner's single TEST load is
    the final eval.

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_a2_setpoint.py -q
"""
import os
import inspect

import numpy as np
import torch

from benchmark import snn_model as SM
from benchmark import run_shdbench01_a2_setpoint as RUN

ST = RUN.StaticThreshold


def _spikes(b=3, t=60, c=700, density=0.4, seed=0):
    g = torch.Generator().manual_seed(seed)
    return (torch.rand(b, t, c, generator=g) > (1 - density)).float()


# --------------------------------------------------------------- gain=1 == B0 bit-exact
def test_static_gain1_is_bit_exact_b0():
    x = _spikes()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=5)
    stat = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                          homeostasis=ST(gain=1.0, enabled=True))
    base.train(); stat.train()
    assert torch.equal(base(x), stat(x))            # constant gain 1 -> no threshold change


def test_static_gain_gt1_changes_forward_and_lowers_rate():
    x = _spikes()
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    stat = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                          homeostasis=ST(gain=1.3, enabled=True))
    base.train(); stat.train()
    ob, os_ = base(x), stat(x)
    assert not torch.equal(ob, os_)                 # higher constant threshold changes forward
    base(x); rate_base = base.last_spike_rate
    stat(x); rate_stat = stat.last_spike_rate
    assert rate_stat < rate_base                    # g>1 raises threshold -> fewer spikes (constraint)


# --------------------------------------------------------------- NO feedback (pure constraint)
def test_update_is_strict_noop_no_feedback():
    """The control has NO set-point feedback: update() must not change theta (unlike B4)."""
    st = ST(gain=1.2, enabled=True)
    st.reset_state(2, 5, torch.device("cpu"))
    before = st.theta.clone()
    for _ in range(50):
        st.update(torch.ones(2, 5))                 # drive hard; B4 would move theta, static must not
    assert torch.equal(st.theta, before)            # theta is a CONSTANT gain, no regulation
    assert abs(float(st.theta.unique().item()) - 1.2) < 1e-6   # one constant gain everywhere


def test_zero_trainable_params_capacity_matched():
    assert ST(gain=1.2).extra_params() == []
    ctrl = SM.build_model(arch="recurrent", n_hidden=64, seed=0)
    stat = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          homeostasis=ST(gain=1.2, enabled=True))
    assert SM.count_params(stat) == SM.count_params(ctrl)


def test_static_does_not_perturb_global_rng():
    """Pure arithmetic -> consumes NO global RNG (paired CTRL/MECH seeds stay bit-exact)."""
    x = _spikes(b=2, t=30, seed=1)
    torch.manual_seed(321)
    base = SM.build_model(arch="recurrent", n_hidden=16, seed=1)
    base.train(); base(x)
    after_base = torch.randn(5)
    torch.manual_seed(321)
    stat = SM.build_model(arch="recurrent", n_hidden=16, seed=1,
                          homeostasis=ST(gain=1.25, enabled=True))
    stat.train(); stat(x)
    after_stat = torch.randn(5)
    assert torch.equal(after_base, after_stat)


def test_static_deterministic_train_equals_eval():
    x = _spikes(b=3, t=30, seed=2)
    m = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                       homeostasis=ST(gain=1.2, enabled=True))
    m.train(); o_tr = m(x)
    m.eval(); o_ev = m(x)
    assert torch.equal(o_tr, o_ev)


def test_param_validation():
    import pytest
    with pytest.raises(ValueError):
        ST(gain=0.0)


# --------------------------------------------------------------- no test leakage
def test_tuning_reads_no_test_and_single_test_load():
    """Gain tuning must not touch TEST; the runner loads 'test' exactly once (final eval)."""
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    tune_src = inspect.getsource(RUN.tune_static_gain)
    assert "load_binned" not in tune_src and "Xte" not in tune_src and "yte" not in tune_src, \
        "gain tuning must not reference the test split"


def test_rate_target_derived_from_b4_not_test_run():
    """The rate target is taken from the COMMITTED B4 result (mech test spike rate), not a fresh
    test-set probe during tuning -> source references the committed result file."""
    src = inspect.getsource(RUN.main)
    assert "a_mech[s][\"test_spike_rate\"]" in src or "test_spike_rate" in src
    assert "B4CONFIRM_RESULT" in inspect.getsource(RUN)


def test_tune_and_refit_smoke_synthetic(monkeypatch):
    """Tiny synthetic smoke: tuning picks the grid gain whose val rate is closest to target, and
    refit_and_test runs MECH/STATIC/CTRL arms, reading only the arrays passed in (no global load)."""
    monkeypatch.setattr(RUN, "CKPT_DIR", None)
    rng = np.random.default_rng(0)
    Xtr = (rng.random((16, 6, 700)) > 0.9).astype(np.uint8)
    ytr = rng.integers(0, 20, size=16)
    Xval = (rng.random((8, 6, 700)) > 0.9).astype(np.uint8)
    yval = rng.integers(0, 20, size=8)
    g, sweep = RUN.tune_static_gain(Xtr, ytr, Xval, yval, target_rate=0.15,
                                    grid=[1.0, 1.3], binarize=True, surr_scale=5.0, epochs=1,
                                    batch=8, lr=2e-3, max_minutes=1.0, threads=1, n_hidden=8,
                                    log=lambda *a, **k: None)
    assert g in (1.0, 1.3) and len(sweep) == 2
    runs, acc, _ = RUN.refit_and_test(
        "STATIC", [0], homeo_factory=lambda: ST(gain=g, enabled=True), Xtr_full=Xtr, ytr_full=ytr,
        Xte=Xval, yte=yval, binarize=True, surr_scale=5.0, epochs=1, batch=8, lr=2e-3,
        max_minutes=1.0, threads=1, n_hidden=8, log=lambda *a, **k: None)
    assert len(runs) == 1 and 0.0 <= acc[0] <= 1.0
    assert runs[0]["n_params"] == SM.count_params(SM.build_model("recurrent", n_hidden=8, seed=0))
