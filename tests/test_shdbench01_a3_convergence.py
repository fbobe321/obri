"""Unit tests for EXP-SHDBENCH01 A3 (convergence, n>=16).

Covers the A3 deliverable contract:
  - the convergence protocol matches B4-CONFIRM Study B (so its seeds reuse bit-exact): train on
    the reduced split, early-stop on the speaker-disjoint val, up to conv_max_epochs,
  - CTRL is plain B0 (bit-exact) and MECH is the FROZEN near_mod B4 (deterministic, no RNG),
  - no test leakage: early-stop uses the val; the runner loads 'test' once (final eval),
  - the MDE helper is correct (power accounting).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_a3_convergence.py -q
"""
import os
import inspect
import math

import numpy as np
import torch

from benchmark import snn_model as SM
from benchmark import run_shdbench01_a3_convergence as RUN


def test_frozen_regime_is_near_mod():
    assert RUN.FROZEN_REGIME == "near_mod"
    from benchmark.mechanisms import HOMEO_REGIMES
    assert HOMEO_REGIMES["near_mod"] == {"r_star": 0.18, "beta": 0.10, "tau": 20.0}


def test_mech_is_b4_and_ctrl_is_b0_bit_exact():
    x = (torch.rand(3, 50, 700) > 0.6).float()
    mech = SM.build_model(arch="recurrent", n_hidden=64, seed=5, homeostasis=RUN._make_homeostasis())
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    mech.train(); base.train()
    assert not torch.equal(mech(x), base(x))
    base2 = SM.build_model(arch="recurrent", n_hidden=64, seed=5); base2.train()
    assert torch.equal(base(x), base2(x))      # plain-B0 CTRL deterministic


def test_mde_helper():
    # MDE = t_crit * sd / sqrt(n)
    assert abs(RUN._mde(0.08, 16, 2.131) - (2.131 * 0.08 / 4.0)) < 1e-9
    assert RUN._mde(0.08, 0, 2.131) is None


def test_no_test_leakage_single_test_load_and_val_earlystop():
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    conv = inspect.getsource(RUN.convergence_refit_and_test)
    # early-stop monitor is the speaker-disjoint val (Xval/yval), TEST only for the final evaluate
    assert "Xval" in conv and "yval" in conv
    assert conv.count("evaluate(model, Xte, yte") == 1, "test used once (final eval) per seed"


def test_protocol_matches_study_b_defaults():
    """conv protocol defaults must match B4-CONFIRM Study B for bit-exact reuse (50 ep, pat 10)."""
    import argparse
    # read the argparse defaults from the source (no run needed)
    src = inspect.getsource(RUN.main)
    assert '"--conv_max_epochs", type=int, default=50' in src
    assert '"--conv_patience", type=int, default=10' in src


def test_convergence_smoke_synthetic(monkeypatch):
    monkeypatch.setattr(RUN, "CKPT_DIR", None)
    rng = np.random.default_rng(0)
    Xtr = (rng.random((16, 6, 700)) > 0.9).astype(np.uint8)
    ytr = rng.integers(0, 20, size=16)
    Xval = (rng.random((8, 6, 700)) > 0.9).astype(np.uint8)
    yval = rng.integers(0, 20, size=8)
    Xte = (rng.random((8, 6, 700)) > 0.9).astype(np.uint8)
    yte = rng.integers(0, 20, size=8)
    runs, acc, _ = RUN.convergence_refit_and_test(
        "MECH", [0], Xtr_red=Xtr, ytr_red=ytr, Xval=Xval, yval=yval, Xte=Xte, yte=yte,
        binarize=True, surr_scale=5.0, max_epochs=2, patience=1, batch=8, lr=2e-3,
        max_minutes=1.0, threads=1, n_hidden=8, log=lambda *a, **k: None)
    assert len(runs) == 1 and 0.0 <= acc[0] <= 1.0
    assert runs[0]["epochs_cap"] == 2 and runs[0]["arm"] == "MECH"
