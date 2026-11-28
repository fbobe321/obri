"""Unit tests for EXP-SHDBENCH01 MODIFY sub-step (strengthened recurrent B0 baseline).

Covers the deliverable's required hygiene properties:
  - augmentation is a STRICT no-op when disabled, and CHANGES train batches when enabled;
  - augmentation is never wired into the val/test path (evaluate takes no augment arg);
  - the validation-only selection function reads NO test data (leakage-proof by signature);
  - count binning recovers >1 spike per (time, channel) bin that binary binning discards.

Offline/synthetic (no download needed), except one real-data check that skips if the
gitignored SHD is absent.

Run: .venv/bin/python -m pytest tests/test_shdbench01_modify.py -q
"""
import os
import inspect

import numpy as np
import pytest
import torch

from benchmark import shd_data as D
from benchmark import augment as AUG
from benchmark import train as T
from benchmark import run_modify as RM

SHD_PRESENT = os.path.exists(os.path.join(D.DATA_DIR, "shd_train.h5"))


def _batch(seed=0):
    g = torch.Generator().manual_seed(seed)
    return (torch.rand(5, 100, 700, generator=g) < 0.08).float()


# --------------------------------------------------------------- augmentation no-op
def test_augment_disabled_is_strict_noop_same_object():
    x = _batch()
    g = torch.Generator().manual_seed(1)
    cfg = AUG.AugmentConfig(enabled=False, jitter_bins=3, channel_drop_prob=0.5, noise_prob=0.2)
    assert AUG.augment_batch(x, cfg, g) is x            # disabled -> same object (strict)
    assert AUG.augment_batch(x, None, g) is x           # None -> same object


def test_augment_all_zero_magnitudes_is_noop():
    x = _batch()
    g = torch.Generator().manual_seed(1)
    cfg = AUG.AugmentConfig(enabled=True, jitter_bins=0, channel_drop_prob=0.0, noise_prob=0.0)
    assert cfg.is_noop()
    assert AUG.augment_batch(x, cfg, g) is x


# --------------------------------------------------------------- augmentation changes batches
def test_augment_enabled_changes_train_batch_but_preserves_shape():
    x = _batch()
    g = torch.Generator().manual_seed(7)
    cfg = AUG.AugmentConfig(enabled=True, jitter_bins=2, channel_drop_prob=0.10, noise_prob=0.0)
    out = AUG.augment_batch(x, cfg, g)
    assert out.shape == x.shape
    assert not torch.equal(out, x)                       # enabled -> actually perturbs


def test_temporal_jitter_shifts_time_axis():
    # a single spike at t=10; jitter must be able to move it in time, zero-filled (no wrap)
    x = torch.zeros(8, 20, 4)
    x[:, 10, 0] = 1.0
    g = torch.Generator().manual_seed(3)
    cfg = AUG.AugmentConfig(enabled=True, jitter_bins=3, channel_drop_prob=0.0, noise_prob=0.0)
    out = AUG.augment_batch(x, cfg, g)
    assert out.shape == x.shape
    assert float(out.sum()) <= float(x.sum()) + 1e-6     # jitter never ADDS spikes (may drop at edges)
    # at least one sample's spike landed off t=10
    peak_times = out[:, :, 0].argmax(dim=1)
    assert not torch.all(peak_times == 10)


def test_channel_dropout_only_removes_spikes():
    x = _batch()
    g = torch.Generator().manual_seed(5)
    cfg = AUG.AugmentConfig(enabled=True, jitter_bins=0, channel_drop_prob=0.5, noise_prob=0.0)
    out = AUG.augment_batch(x, cfg, g)
    assert float(out.sum()) < float(x.sum())             # dropout strictly removes mass here
    assert torch.all(out <= x + 1e-6)                    # never adds


def test_additive_noise_adds_spikes_and_binary_clamps():
    x = torch.zeros(4, 50, 100)
    g = torch.Generator().manual_seed(9)
    cfg = AUG.AugmentConfig(enabled=True, jitter_bins=0, channel_drop_prob=0.0,
                            noise_prob=0.2, binarize=True)
    out = AUG.augment_batch(x, cfg, g)
    assert float(out.sum()) > 0.0                        # noise spikes inserted
    assert float(out.max()) <= 1.0                       # binary binning clamps to 1


# --------------------------------------------------------- augmentation NOT on val/test path
def test_evaluate_has_no_augment_argument():
    # the eval path structurally cannot augment: evaluate() takes no augment parameter.
    params = inspect.signature(T.evaluate).parameters
    assert "augment" not in params
    assert not any("aug" in p for p in params)


def test_train_one_augment_defaults_off():
    # train_one must default to NO augmentation (so existing callers are unaffected).
    assert inspect.signature(T.train_one).parameters["augment"].default is None


# --------------------------------------------------------- val selection reads NO test data
def test_select_best_config_takes_no_test_data():
    params = list(inspect.signature(RM.select_best_config).parameters)
    joined = " ".join(params).lower()
    assert "test" not in joined and "xte" not in joined and "yte" not in joined
    # its first positional arg is the train/val-by-binning map, not anything test-derived
    assert params[0] == "train_val_by_bin"


def test_load_split_helper_does_not_load_test():
    # _load_split must only touch the TRAIN file (val is carved from TRAIN), never test.
    src = inspect.getsource(RM._load_split)
    assert 'load_binned("test"' not in src and "load_binned('test'" not in src


def test_only_frozen_eval_loads_test():
    # the ONLY place that loads the official test split is the frozen-eval function.
    assert 'load_binned("test"' in inspect.getsource(RM.evaluate_frozen_on_test)
    assert 'load_binned("test"' not in inspect.getsource(RM.select_best_config)


# --------------------------------------------------------- count binning recovers >1 spikes
def test_count_binning_recovers_multiple_spikes_synthetic():
    # three spikes in the SAME 10 ms bin + channel: counts -> 3, binary -> 1.
    times = np.array([0.001, 0.004, 0.008])
    units = np.array([42, 42, 42])
    cnt = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=False)
    binr = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=True)
    assert int(cnt.max()) == 3 and int(binr.max()) == 1
    assert cnt.sum() > binr.sum()


@pytest.mark.skipif(not SHD_PRESENT, reason="SHD not downloaded (gitignored)")
def test_count_binning_recovers_more_spikes_on_real_shd():
    Xb, _ = D.load_binned("test", binarize=True)
    Xc, _ = D.load_binned("test", binarize=False)
    assert int(Xb.max()) == 1 and int(Xc.max()) > 1       # counts keep multiplicity
    assert float(Xc.sum()) > float(Xb.sum())              # recovers discarded spikes
