"""Unit tests for EXP-SHDBENCH01 B1 (probabilistic synaptic release).

Covers the B1 deliverable contract:
  - ProbabilisticRelease is a STRICT no-op when disabled (returns the input object),
  - Pr=1 -> pass-through, Pr=0 -> all presynaptic spikes gated,
  - expected-eval convention = scale by Pr; stochastic-eval = Bernoulli sampling,
  - adds ZERO trainable params -> a B0 control at the same size is capacity-matched,
  - the paired-difference helper (metrics.paired_diff_ci) is correct,
  - the runner's Pr-SELECTION path reads NO test data (no leakage),
  - train_one forwards a recurrent mechanism and B0 stays a bit-exact no-op.

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_b1.py -q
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
from benchmark import run_mechanism as RUN
from benchmark import shd_data as D


# --------------------------------------------------------------- strict no-op when disabled
def test_probabilistic_release_strict_noop_when_disabled():
    m = MECH.ProbabilisticRelease(pr=0.5, seed=0, enabled=False)
    x = torch.rand(4, 8)
    out = m.apply(x)
    assert out is x                       # SAME object: strict no-op (bit-exact)


# --------------------------------------------------------------- Pr=1 pass-through, Pr=0 all gated
def test_pr_one_is_passthrough_training():
    m = MECH.ProbabilisticRelease(pr=1.0, seed=3, enabled=True)
    m.on_forward(True)                    # training -> Bernoulli gating
    m.reset_state(5, 8, torch.device("cpu"))
    x = (torch.rand(5, 8) > 0.3).float()
    out = m.apply(x)
    assert torch.equal(out, x)            # rand in [0,1) always < 1.0 -> every spike passes


def test_pr_zero_gates_everything_training():
    m = MECH.ProbabilisticRelease(pr=0.0, seed=3, enabled=True)
    m.on_forward(True)
    m.reset_state(5, 8, torch.device("cpu"))
    x = torch.ones(5, 8)
    out = m.apply(x)
    assert torch.count_nonzero(out) == 0  # rand < 0.0 never -> all gated to zero


# --------------------------------------------------------------- inference conventions
def test_expected_eval_scales_by_pr():
    m = MECH.ProbabilisticRelease(pr=0.7, seed=1, enabled=True)
    m.on_forward(False)                   # eval + eval_stochastic=False -> expected release
    m.reset_state(4, 8, torch.device("cpu"))
    x = (torch.rand(4, 8) > 0.5).float()
    out = m.apply(x)
    assert torch.allclose(out, x * 0.7)   # deterministic expected release, no RNG


def test_stochastic_eval_is_bernoulli_not_scaling():
    m = MECH.ProbabilisticRelease(pr=0.5, seed=1, enabled=True, eval_stochastic=True)
    m.on_forward(False)                   # eval, but stochastic kept
    m.reset_state(6, 16, torch.device("cpu"))
    x = torch.ones(6, 16)
    out = m.apply(x)
    uniq = set(torch.unique(out).tolist())
    assert uniq <= {0.0, 1.0}             # Bernoulli mask on ones -> {0,1}, NOT a 0.5 scaling
    assert 0.0 in uniq                    # some gated (Pr=0.5, 96 draws)


def test_training_mode_differs_from_expected_eval():
    # Same instance: training draws Bernoulli; eval(expected) scales -> they differ.
    x = torch.ones(8, 32)
    m = MECH.ProbabilisticRelease(pr=0.6, seed=7, enabled=True)
    m.on_forward(True); m.reset_state(8, 32, torch.device("cpu"))
    train_out = m.apply(x)
    m.on_forward(False); m.reset_state(8, 32, torch.device("cpu"))
    eval_out = m.apply(x)
    assert not torch.allclose(train_out, eval_out)


# --------------------------------------------------------------- capacity-matched (zero params)
def test_zero_trainable_params_capacity_matched():
    assert MECH.ProbabilisticRelease(pr=0.7).extra_params() == []
    ctrl = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          mechanism_rec=MECH.IdentityMechanism())
    mech = SM.build_model(arch="recurrent", n_hidden=64, seed=0,
                          mechanism_rec=MECH.ProbabilisticRelease(pr=0.7, seed=0, enabled=True))
    assert SM.count_params(mech) == SM.count_params(ctrl)   # identical trainable params


def test_release_changes_forward_but_disabled_is_bit_exact():
    x = (torch.rand(3, 20, 700) > 0.9).float()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=5)   # identity in+rec
    off = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                         mechanism_rec=MECH.ProbabilisticRelease(pr=0.5, seed=0, enabled=False))
    on = SM.build_model(arch="recurrent", n_hidden=32, seed=5,
                        mechanism_rec=MECH.ProbabilisticRelease(pr=0.5, seed=0, enabled=True))
    for m in (base, off, on):
        m.train()
    o_base, o_off, o_on = base(x), off(x), on(x)
    assert torch.equal(o_base, o_off)          # disabled release == B0, bit-exact
    assert not torch.equal(o_base, o_on)       # enabled release changes the forward pass


# --------------------------------------------------------------- paired-difference helper
def test_paired_diff_ci_known_case_and_direction():
    a = [0.60, 0.62, 0.61, 0.59, 0.63]
    b = [0.55, 0.57, 0.56, 0.54, 0.58]        # a_i - b_i == +0.05 for every pair
    r = MET.paired_diff_ci(a, b, method="t")
    assert abs(r["mean_diff"] - 0.05) < 1e-9
    assert r["sd_diff"] < 1e-9                 # zero-variance differences
    assert r["excludes_zero"] and r["direction"] == "helps"
    # a neutral case: differences straddle 0 with spread -> CI includes 0
    rn = MET.paired_diff_ci([0.50, 0.60, 0.40], [0.52, 0.48, 0.55], method="t")
    assert not rn["excludes_zero"] and rn["direction"] == "neutral"


def test_paired_diff_ci_is_paired_not_unpaired():
    # Perfectly correlated shift -> paired CI tight & excludes 0 even though arms overlap.
    a = [0.40, 0.50, 0.60, 0.70, 0.80]
    b = [0.38, 0.48, 0.58, 0.68, 0.78]        # constant +0.02
    r = MET.paired_diff_ci(a, b, method="bootstrap")
    assert r["excludes_zero"] and r["mean_diff"] > 0


# --------------------------------------------------------------- no test leakage in selection
def test_selection_reads_no_test_data(monkeypatch):
    """Pr SELECTION must never read the TEST split. We monkeypatch the loaders to EXPLODE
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
    best_pr, sweep, ctrl_eff = RUN.select_release_prob(
        Xtr, ytr, Xval, yval, prs=[0.7], binarize=True, surr_scale=5.0,
        epochs=1, patience=1, batch=8, lr=2e-3, max_minutes=1.0, threads=1, n_hidden=8,
        log=lambda *a, **k: None)
    assert best_pr == 0.7 and len(sweep) == 1 and ctrl_eff["arm"] == "CTRL"


def test_runner_loads_test_only_in_final_eval():
    """Source-level guard: the ONLY load_binned("test") in the runner is the final eval,
    and the selection function body never references the test split."""
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    sel_src = inspect.getsource(RUN.select_release_prob)
    # the selection function body loads NO data and never references the test tensors.
    assert "load_binned" not in sel_src, "selection must not load any split"
    assert "Xte" not in sel_src and "yte" not in sel_src, "selection must not see test tensors"


def test_train_one_accepts_recurrent_mechanism_smoke():
    rng = np.random.default_rng(1)
    X = (rng.random((16, 6, 700)) > 0.9).astype(np.uint8)
    y = rng.integers(0, 20, size=16)
    r = T.train_one(X, y, None, None, arch="recurrent", n_hidden=8, seed=0, epochs=1,
                    batch=8, lr=2e-3, patience=10**9, max_minutes=1.0, n_threads=1,
                    mechanism_rec=MECH.ProbabilisticRelease(pr=0.7, seed=0, enabled=True),
                    log=lambda *a, **k: None)
    assert r["arch"] == "recurrent" and r["best_val_acc"] is None   # no-val refit path
