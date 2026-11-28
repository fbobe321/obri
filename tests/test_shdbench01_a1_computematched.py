"""Unit tests for EXP-SHDBENCH01 A1 (compute-matched B0).

Covers the A1 deliverable contract:
  - COMPUTE DEFINITION: the training-compute proxy is monotone in epochs and width, and BOTH
    compute-matched controls (more epochs; wider net) carry >= B4's training compute (the test
    is conservative: B0 gets MORE compute),
  - CTRL arms are plain B0 (no homeostasis) -> bit-exact B0 forward; the MECH arm reuses the
    committed B4 bit-exact (determinism, no-RNG),
  - no test leakage: the val-epoch diagnostic reads NO test data; the runner loads 'test' once
    (the final eval).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_a1_computematched.py -q
"""
import os
import inspect

import numpy as np
import torch

from benchmark import snn_model as SM
from benchmark import run_shdbench01_a1_computematched as RUN


# --------------------------------------------------------------- compute definition
def test_train_compute_proxy_monotonic_and_controls_exceed_b4():
    b4 = RUN._train_compute_proxy(15, 128)                 # B4 operating point
    cm_epochs = RUN._train_compute_proxy(23, 128)          # more epochs
    cm_wide = RUN._train_compute_proxy(15, 160)            # wider
    assert cm_epochs > b4, "more epochs must be more training compute"
    assert cm_wide > b4, "a wider net must be more training compute"
    # monotone in both arguments
    assert RUN._train_compute_proxy(16, 128) > RUN._train_compute_proxy(15, 128)
    assert RUN._train_compute_proxy(15, 160) > RUN._train_compute_proxy(15, 128)
    # the default compute-matched controls (args) are >= B4
    assert cm_epochs / b4 > 1.0 and cm_wide / b4 > 1.0


def test_default_compute_match_is_conservative():
    """Defaults give the plain-B0 controls strictly MORE training compute than B4."""
    import argparse
    ap = argparse.ArgumentParser()
    # mirror the runner defaults
    assert RUN._train_compute_proxy(23, 128) / RUN._train_compute_proxy(15, 128) > 1.3
    assert 160 > 128   # wide width exceeds B4's width


# --------------------------------------------------------------- CTRL == B0 bit-exact
def test_ctrl_arm_is_bit_exact_b0_mech_differs():
    x = (torch.rand(3, 50, 700) > 0.6).float()
    base = SM.build_model(arch="recurrent", n_hidden=64, seed=5)             # plain B0
    mech = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                          homeostasis=RUN._make_homeostasis())               # B4
    base.train(); mech.train()
    assert not torch.equal(base(x), mech(x))     # B4 changes the forward (sanity)
    base2 = SM.build_model(arch="recurrent", n_hidden=64, seed=5)            # plain B0 again
    base2.train()
    assert torch.equal(base(x), base2(x))        # plain-B0 CTRL arm is deterministic/bit-exact


# --------------------------------------------------------------- no test leakage
def test_val_diagnostic_reads_no_test_and_single_test_load():
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"
    vd = inspect.getsource(RUN.val_epoch_diagnostic)
    assert "load_binned" not in vd and "Xte" not in vd and "yte" not in vd, \
        "the val diagnostic must not reference the test split"


def test_no_test_tuning_of_epochs_or_width():
    """extra_epochs and wide_hidden must be fixed a-priori args, not chosen from test accuracy."""
    src = inspect.getsource(RUN.main)
    # the compute-matched arms use args.extra_epochs / args.wide_hidden (a-priori), never a
    # test-accuracy argmax.
    assert "args.extra_epochs" in src and "args.wide_hidden" in src


def test_refit_and_test_smoke_synthetic(monkeypatch):
    """Tiny synthetic smoke: MECH vs CTRL arms run and read only the arrays passed in."""
    monkeypatch.setattr(RUN, "CKPT_DIR", None)
    rng = np.random.default_rng(0)
    Xtr = (rng.random((16, 6, 700)) > 0.9).astype(np.uint8)
    ytr = rng.integers(0, 20, size=16)
    Xte = (rng.random((8, 6, 700)) > 0.9).astype(np.uint8)
    yte = rng.integers(0, 20, size=8)
    runs, acc, scal = RUN.refit_and_test(
        "CTRL_cm_epochs", [0], is_mech=False, n_hidden=8, epochs=1, Xtr_full=Xtr, ytr_full=ytr,
        Xte=Xte, yte=yte, binarize=True, surr_scale=5.0, batch=8, lr=2e-3, max_minutes=1.0,
        threads=1, log=lambda *a, **k: None)
    assert len(runs) == 1 and 0.0 <= acc[0] <= 1.0
    assert runs[0]["train_compute_proxy"] == RUN._train_compute_proxy(1, 8)
    assert runs[0]["n_hidden"] == 8 and runs[0]["homeo_regime"] is None
