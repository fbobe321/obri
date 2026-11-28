"""Unit tests for the SSC (Spiking Speech Commands) loader — EXP-SHDBENCH01 TRANSFER.

Covers the loader deliverable contract (shapes, determinism, hygiene):
  - stratified_subset is deterministic, balanced, and bounded per class (no data needed),
  - the subset signature is stable + collision-resistant across different subsets,
  - SSC binning reuses shd_data.bin_sample bit-for-bit (same 700-channel binning),
  - DATA-GATED (skipped if .research_data/ssc not downloaded): load_binned returns
    dense (N, T, 700) uint8 with binary spikes, is cache-deterministic, covers all 35
    classes in a stratified subset, speakers decode to str, class_names has 35 entries,
  - the native train/valid/test splits are speaker-DISJOINT (0 shared speakers),
  - DATA HYGIENE: the SSC data dir is gitignored and nothing under it is tracked.

Run:
  .venv/bin/python -m pytest tests/test_ssc.py -q
"""
import os
import subprocess

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from benchmark import ssc_data as D
from benchmark import shd_data as SHD


# --------------------------------------------------------------- no-data (synthetic) tests
def test_stratified_subset_deterministic_balanced_bounded():
    labels = np.repeat(np.arange(D.N_CLASSES), 50)        # 50 per class
    a = D.stratified_subset(labels, n_per_class=7, seed=0)
    b = D.stratified_subset(labels, n_per_class=7, seed=0)
    assert np.array_equal(a, b)                            # deterministic
    assert np.array_equal(a, np.sort(a))                  # sorted
    counts = np.bincount(labels[a], minlength=D.N_CLASSES)
    assert set(counts.tolist()) == {7}                    # exactly 7 per class, all classes
    # a different seed draws a different (but same-size) subset
    c = D.stratified_subset(labels, n_per_class=7, seed=1)
    assert c.size == a.size and not np.array_equal(a, c)


def test_stratified_subset_caps_at_available():
    labels = np.array([0, 0, 0, 1, 1])                    # class 0 has 3, class 1 has 2
    idx = D.stratified_subset(labels, n_per_class=10, seed=0)
    assert sorted(labels[idx].tolist()) == [0, 0, 0, 1, 1]  # takes all when fewer than asked


def test_subset_signature_stable_and_distinct():
    assert D._subset_sig(None) == "full"
    s1 = D._subset_sig(np.array([3, 1, 2]))
    s1b = D._subset_sig(np.array([3, 1, 2]))
    s2 = D._subset_sig(np.array([3, 1, 4]))
    assert s1 == s1b and s1 != s2 and s1.startswith("n3_")


def test_binning_reuses_shd_bin_sample():
    # SSC must bin identically to SHD (same cochlea channels) — reuse, not re-implement.
    assert D.bin_sample is SHD.bin_sample
    times = np.array([0.0, 0.105, 0.999])
    units = np.array([0, 350, 699])
    out = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=True)
    assert out.shape == (100, 700) and out.dtype == np.uint8
    assert out[0, 0] == 1 and out[10, 350] == 1 and out[99, 699] == 1
    assert int(out.sum()) == 3


def test_data_dir_is_gitignored():
    """HYGIENE: the SSC data dir must be gitignored and have NO tracked files."""
    ci = subprocess.run(["git", "check-ignore", ".research_data/ssc/"],
                        cwd=ROOT, capture_output=True, text=True)
    assert ci.returncode == 0 and ".research_data" in ci.stdout     # ignored
    ls = subprocess.run(["git", "ls-files", ".research_data/"],
                        cwd=ROOT, capture_output=True, text=True)
    assert ls.stdout.strip() == ""                                  # nothing tracked


# --------------------------------------------------------------- data-gated tests
_HAVE_DATA = all(os.path.exists(D._h5_path(s)) for s in D.FILES)
needs_data = pytest.mark.skipif(not _HAVE_DATA, reason="SSC not downloaded (.research_data/ssc)")


@needs_data
def test_load_binned_shapes_and_binary_hygiene():
    import h5py
    with h5py.File(D._h5_path("valid"), "r") as f:
        y_all = np.asarray(f["labels"][:], dtype=np.int64)
    sub = D.stratified_subset(y_all, n_per_class=2, seed=0)
    X, y = D.load_binned("valid", subset_idx=sub, use_cache=False, log=lambda *a: None)
    assert X.shape == (sub.size, D.DEFAULT_T, D.N_INPUT_CHANNELS)
    assert X.dtype == np.uint8 and int(X.max()) <= 1          # binary binning
    assert y.shape == (sub.size,) and y.min() >= 0 and y.max() <= 34
    assert (np.bincount(y, minlength=35) > 0).sum() == 35     # all 35 classes represented


@needs_data
def test_load_binned_cache_deterministic():
    import h5py
    with h5py.File(D._h5_path("valid"), "r") as f:
        y_all = np.asarray(f["labels"][:], dtype=np.int64)
    sub = D.stratified_subset(y_all, n_per_class=2, seed=3)
    X1, y1 = D.load_binned("valid", subset_idx=sub, use_cache=True, log=lambda *a: None)
    X2, y2 = D.load_binned("valid", subset_idx=sub, use_cache=True, log=lambda *a: None)
    assert np.array_equal(X1, X2) and np.array_equal(y1, y2)  # cache round-trip identical


@needs_data
def test_native_splits_are_speaker_disjoint():
    s = {sp: set(D.load_speakers(sp).tolist()) for sp in D.FILES}
    assert len(s["train"] & s["valid"]) == 0
    assert len(s["train"] & s["test"]) == 0
    assert len(s["valid"] & s["test"]) == 0


@needs_data
def test_class_names_and_speaker_decode():
    names = D.class_names()
    assert len(names) == 35 and all(isinstance(n, str) for n in names)
    spk = D.load_speakers("valid")
    assert spk.dtype.kind in ("U", "S", "O") and isinstance(str(spk[0]), str)
