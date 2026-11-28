"""Unit tests for EXP-SHDBENCH01 B2 (short-term plasticity, Tsodyks-Markram).

Covers the B2 deliverable contract:
  - ShortTermPlasticity is a STRICT no-op when disabled (returns the input object),
  - a DEPRESSING synapse reduces transmission under a high-rate burst (TM dynamics sanity),
  - a FACILITATING synapse increases transmission across a burst (opposite sign),
  - adds ZERO trainable params -> a B0 control at the same size is capacity-matched,
  - CTRL is bit-for-bit vs the B0 baseline (disabled STP == B0; and no RNG perturbation),
  - B2 is deterministic: train == eval (no eval-convention split),
  - the runner's regime-SELECTION path reads NO test data (no leakage).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_b2.py -q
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
from benchmark import run_mechanism_b2 as RUN
from benchmark import shd_data as D


# --------------------------------------------------------------- strict no-op when disabled
def test_stp_strict_noop_when_disabled():
    m = MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1, tau_fac=0.0, enabled=False)
    x = torch.rand(4, 8)
    out = m.apply(x)
    assert out is x                       # SAME object: strict no-op (bit-exact)


# --------------------------------------------------------------- depressing synapse: burst depression
def test_depressing_synapse_reduces_transmission_in_burst():
    """A depressing TM synapse (tau_fac=0, U=0.5) transmits LESS on each successive spike
    of a sustained high-rate burst (resources x deplete faster than they recover)."""
    m = MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1, tau_fac=0.0, dt=1e-2, enabled=True)
    m.on_forward(True)
    m.reset_state(1, 1, torch.device("cpu"))
    spike = torch.ones(1, 1)
    amps = [float(m.apply(spike)[0, 0]) for _ in range(8)]   # 8 consecutive spikes
    # strictly decreasing transmitted amplitude across the burst -> depression
    assert all(amps[i + 1] < amps[i] for i in range(len(amps) - 1)), amps
    assert amps[-1] < 0.6 * amps[0]       # substantial depression by end of burst
    # tau_fac=0 -> facilitation fully decays each step, so u_fac==U every spike; first
    # amplitude is U*x with x=1 (resources full) -> exactly U.
    assert abs(amps[0] - 0.5) < 1e-6


# --------------------------------------------------------------- facilitating synapse: opposite sign
def test_facilitating_synapse_increases_transmission_early_in_burst():
    """A facilitating TM synapse (low U, large tau_fac) transmits MORE on the 2nd spike
    than the 1st (utilization u climbs) -> opposite sign to depression."""
    m = MECH.ShortTermPlasticity(U=0.15, tau_rec=0.05, tau_fac=0.2, dt=1e-2, enabled=True)
    m.on_forward(True)
    m.reset_state(1, 1, torch.device("cpu"))
    spike = torch.ones(1, 1)
    a0 = float(m.apply(spike)[0, 0])
    a1 = float(m.apply(spike)[0, 0])
    assert a1 > a0                        # facilitation dominates early


# --------------------------------------------------------------- non-spiking units untouched
def test_nonspiking_units_pass_zero_and_keep_state():
    m = MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1, tau_fac=0.0, enabled=True)
    m.on_forward(True)
    m.reset_state(2, 4, torch.device("cpu"))
    x = torch.zeros(2, 4)
    out = m.apply(x)
    assert torch.count_nonzero(out) == 0  # no spikes -> zero transmitted, no depletion


# --------------------------------------------------------------- deterministic: train == eval
def test_stp_deterministic_train_equals_eval():
    """No RNG: the same spike pattern yields identical output in train and eval mode."""
    x = (torch.rand(3, 20, 700) > 0.9).float()
    on_tr = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                           mechanism_rec=MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1,
                                                                  tau_fac=0.0, enabled=True))
    on_tr.train()
    o_train = on_tr(x)
    on_tr.eval()
    o_eval = on_tr(x)
    assert torch.equal(o_train, o_eval)   # deterministic -> train == eval, bit-exact


# --------------------------------------------------------------- capacity-matched (zero params)
def test_zero_trainable_params_capacity_matched():
    assert MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1, tau_fac=0.0).extra_params() == []
    ctrl = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          mechanism_rec=MECH.IdentityMechanism())
    mech = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          mechanism_rec=MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1,
                                                                 tau_fac=0.0, enabled=True))
    assert SM.count_params(mech) == SM.count_params(ctrl)   # identical trainable params


# --------------------------------------------------------------- CTRL bit-for-bit vs B0 baseline
def test_disabled_stp_is_bit_exact_b0_and_enabled_changes_forward():
    x = (torch.rand(3, 20, 700) > 0.9).float()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=5)   # identity in+rec
    off = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                         mechanism_rec=MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1,
                                                                tau_fac=0.0, enabled=False))
    on = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                        mechanism_rec=MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1,
                                                               tau_fac=0.0, enabled=True))
    for m in (base, off, on):
        m.train()
    o_base, o_off, o_on = base(x), off(x), on(x)
    assert torch.equal(o_base, o_off)          # disabled STP == B0, bit-exact
    assert not torch.equal(o_base, o_on)       # enabled STP changes the forward pass


def test_stp_forward_does_not_perturb_global_rng():
    """Running an ENABLED-STP forward must leave the global torch RNG stream where a B0
    forward would -> paired CTRL seeds reproduce the baseline bit-for-bit."""
    x = (torch.rand(2, 15, 700) > 0.9).float()
    torch.manual_seed(123)
    base = SM.build_model(arch="recurrent", n_hidden=16, seed=1)
    base.train(); base(x)
    after_base = torch.randn(5)                 # RNG draw after a B0 forward
    torch.manual_seed(123)
    on = SM.build_model(arch="recurrent", n_hidden=16, seed=1,
                        mechanism_rec=MECH.ShortTermPlasticity(U=0.5, tau_rec=0.1,
                                                               tau_fac=0.0, enabled=True))
    on.train(); on(x)
    after_on = torch.randn(5)                   # RNG draw after an STP forward
    assert torch.equal(after_base, after_on)    # STP consumed NO global RNG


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
        Xtr, ytr, Xval, yval, regimes=["depressing_fast"], binarize=True, surr_scale=5.0,
        epochs=1, patience=1, batch=8, lr=2e-3, max_minutes=1.0, threads=1, n_hidden=8,
        log=lambda *a, **k: None)
    assert best_regime == "depressing_fast" and len(sweep) == 1 and ctrl_eff["arm"] == "CTRL"


def test_runner_loads_test_only_in_final_eval():
    """Source-level guard: the ONLY load_binned("test") in the runner is the final eval,
    and the selection function body never references the test split."""
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    sel_src = inspect.getsource(RUN.select_regime)
    assert "load_binned" not in sel_src, "selection must not load any split"
    assert "Xte" not in sel_src and "yte" not in sel_src, "selection must not see test tensors"
