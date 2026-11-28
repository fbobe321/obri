"""Unit tests for EXP-SHDBENCH01 MODIFY2 (speaker-disjoint-val strengthened B0).

Covers the deliverable's required hygiene properties:
  - the speaker-disjoint split is ACTUALLY speaker-disjoint (train/val speaker sets
    are disjoint) and all 20 classes are present on BOTH sides;
  - the deterministic split is reproducible for a fixed seed;
  - the official TEST set is NEVER read during selection (leakage-proof by signature
    AND by source inspection); only the frozen-eval reads TEST;
  - augmentation is still a STRICT no-op when disabled;
  - the no-val refit path (Xval=None) trains without early stopping and keeps weights.

Synthetic checks run offline; the real-SHD speaker checks skip if the gitignored SHD
is absent.

Run: .venv/bin/python -m pytest tests/test_shdbench01_modify2.py -q
"""
import os
import inspect

import numpy as np
import pytest
import torch

from benchmark import shd_data as D
from benchmark import augment as AUG
from benchmark import train as T
from benchmark import run_modify2 as RM2

SHD_PRESENT = os.path.exists(os.path.join(D.DATA_DIR, "shd_train.h5"))


# ------------------------------------------------- speaker-disjoint split (synthetic)
def _synthetic_speaker_data(n_speakers=10, n_classes=20, per_spk_per_class=3, seed=0):
    """Each speaker utters every class (like real SHD) -> any speaker holdout is class-complete."""
    rng = np.random.default_rng(seed)
    labels, speakers = [], []
    for s in range(n_speakers):
        for c in range(n_classes):
            for _ in range(per_spk_per_class):
                labels.append(c)
                speakers.append(s)
    idx = rng.permutation(len(labels))
    return np.asarray(labels)[idx], np.asarray(speakers)[idx]


def test_split_is_actually_speaker_disjoint_and_class_complete():
    labels, speakers = _synthetic_speaker_data()
    tr, val, info = D.speaker_disjoint_val_split(labels, speakers, n_val_speakers=2, seed=0)
    tr_spk = set(speakers[tr].tolist())
    val_spk = set(speakers[val].tolist())
    assert tr_spk.isdisjoint(val_spk)                        # <-- the core property
    assert set(info["val_speakers"]) == val_spk
    assert set(info["train_speakers"]) == tr_spk
    assert len(set(labels[tr].tolist())) == D.N_CLASSES      # all 20 classes in train
    assert len(set(labels[val].tolist())) == D.N_CLASSES     # all 20 classes in val
    assert info["all_classes_both_sides"] is True
    assert set(tr).isdisjoint(set(val))                      # index partitions disjoint
    assert len(tr) + len(val) == len(labels)                 # and exhaustive


def test_split_is_deterministic_for_fixed_seed():
    labels, speakers = _synthetic_speaker_data()
    a = D.speaker_disjoint_val_split(labels, speakers, n_val_speakers=2, seed=3)
    b = D.speaker_disjoint_val_split(labels, speakers, n_val_speakers=2, seed=3)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    assert a[2]["val_speakers"] == b[2]["val_speakers"]


def test_split_rotates_to_find_class_complete_holdout():
    # classes 0..18 uttered by ALL 6 speakers; class 19 ONLY by speakers {0, 3}. A valid
    # speaker-disjoint, class-complete split must therefore put exactly one of {0,3} in
    # val and the other in train -- some 2-speaker holdouts drop class 19 and must be
    # rotated past. The function must still return a class-complete split.
    labels, speakers = [], []
    for s in range(6):
        for c in range(19):               # classes 0..18 for everyone
            labels += [c, c]; speakers += [s, s]
    for s in (0, 3):                       # class 19 ONLY from speakers 0 and 3
        labels += [19, 19]; speakers += [s, s]
    labels, speakers = np.asarray(labels), np.asarray(speakers)
    tr, val, info = D.speaker_disjoint_val_split(labels, speakers, n_val_speakers=2,
                                                 seed=0, n_classes=20)
    assert set(labels[tr].tolist()) == set(range(20))        # all 20 classes train side
    assert set(labels[val].tolist()) == set(range(20))       # all 20 classes val side
    assert set(info["train_speakers"]).isdisjoint(info["val_speakers"])
    # exactly one of the two class-19 speakers on each side (the only way to be complete)
    assert len({0, 3} & set(info["val_speakers"])) == 1
    assert len({0, 3} & set(info["train_speakers"])) == 1


# --------------------------------------------------- TEST never read during selection
def test_select_best_config_takes_no_test_data():
    params = list(inspect.signature(RM2.select_best_config).parameters)
    joined = " ".join(params).lower()
    assert "test" not in joined and "xte" not in joined and "yte" not in joined
    src = inspect.getsource(RM2.select_best_config)
    assert 'load_binned("test"' not in src and "load_binned('test'" not in src


def test_only_frozen_eval_loads_test():
    assert 'load_binned("test"' in inspect.getsource(RM2.evaluate_frozen_on_test)
    assert 'load_binned("test"' not in inspect.getsource(RM2.select_best_config)
    # the split loader + selection only touch TRAIN
    assert 'load_binned("test"' not in inspect.getsource(RM2._load_train_and_speakers)


def test_load_speakers_reads_only_train_or_test_not_during_select():
    # load_speakers is the only new h5 reader; selection never asks it for "test".
    assert 'load_speakers("test"' not in inspect.getsource(RM2.select_best_config)


# ------------------------------------------------------- augmentation still a no-op off
def test_augment_disabled_is_strict_noop():
    g = torch.Generator().manual_seed(1)
    x = (torch.rand(4, 100, 700, generator=g) < 0.08).float()
    off = RM2._aug_cfg("off", binarize=True)
    assert off.is_noop()
    assert AUG.augment_batch(x, off, g) is x
    on = RM2._aug_cfg("light", binarize=True)
    assert on.enabled and not on.is_noop()


# ------------------------------------------------------- no-val refit path (Xval=None)
def test_train_one_no_val_refit_runs_without_early_stop():
    rng = np.random.default_rng(0)
    # model defaults to n_in=700; keep T small so this stays fast.
    X = (rng.random((40, 8, 700)) < 0.05).astype(np.uint8)
    y = (np.arange(40) % 3).astype(np.int64)
    r = T.train_one(X, y, None, None, arch="recurrent", n_hidden=8, seed=0,
                    epochs=3, batch=16, lr=2e-3, patience=10**9, max_minutes=5.0,
                    ckpt_dir=None, n_threads=1)
    assert r["best_val_acc"] is None                 # no val monitor -> None
    assert r["epochs_run"] == 3                       # ran the full budget (no early stop)
    assert all(h["val_acc"] is None for h in r["history"])
    assert r["_model"] is not None


# ----------------------------------------------------------- real SHD speaker metadata
@pytest.mark.skipif(not SHD_PRESENT, reason="SHD not downloaded (gitignored)")
def test_real_shd_train_has_10_speakers_and_disjoint_split_holds():
    speakers = D.load_speakers("train")
    assert set(speakers.tolist()) == {0, 1, 2, 3, 6, 7, 8, 9, 10, 11}   # 10 train speakers
    _, labels = D.load_binned("train", binarize=True)
    tr, val, info = D.speaker_disjoint_val_split(labels, speakers, n_val_speakers=2, seed=0)
    assert set(speakers[tr].tolist()).isdisjoint(set(speakers[val].tolist()))
    assert len(set(labels[tr].tolist())) == 20 and len(set(labels[val].tolist())) == 20


@pytest.mark.skipif(not SHD_PRESENT, reason="SHD not downloaded (gitignored)")
def test_real_shd_test_has_two_unseen_speakers():
    tr_spk = set(D.load_speakers("train").tolist())
    te_spk = set(D.load_speakers("test").tolist())
    assert {4, 5} <= te_spk and {4, 5}.isdisjoint(tr_spk)   # speakers 4 & 5 unseen in train
