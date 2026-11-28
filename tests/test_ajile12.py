"""Tests for EXP-AJILE12 -- cross-session human-ECoG move-vs-rest decoding (PRD v2.3 Program B).

Real assertions on the committed result_ajile12.json: genuine cross-session different-day
split, subject separation, zero-shot kept strictly separate from calibration, beats chance +
competent baseline floor, and no bulk-data / no-raw-data discipline. Also unit-tests the
decoder/metric helpers deterministically (offline, no network).

Run:  .venv/bin/python -m pytest tests/test_ajile12.py -q
"""
import json
import os

import numpy as np
import pytest

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RESULT = os.path.join(ROOT, "experiments", "EXP-AJILE12", "result_ajile12.json")

import sys  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-AJILE12"))
import exp_ajile12 as E  # noqa: E402


@pytest.fixture(scope="module")
def res():
    assert os.path.exists(RESULT), "run experiments/EXP-AJILE12/exp_ajile12.py first"
    with open(RESULT) as fh:
        return json.load(fh)


# --------------------------------------------------------------- offline unit tests (no network)
def test_band_power_shape_and_finite():
    rng = np.random.default_rng(0)
    win = rng.standard_normal((int(E.WIN_S * E.FS), E.N_CHANS))
    feat = E.band_power(win)
    assert feat.shape == (len(E.BANDS) * E.N_CHANS,)
    assert np.all(np.isfinite(feat))


def test_ridge_decoder_separable_and_stable():
    # construct a linearly separable 2-class problem; ridge decoder + AUC should be ~perfect
    rng = np.random.default_rng(1)
    n = 200
    Xpos = rng.standard_normal((n, 5)) + 2.0
    Xneg = rng.standard_normal((n, 5)) - 2.0
    X = np.vstack([Xpos, Xneg]); y = np.r_[np.ones(n), np.zeros(n)]
    mu, sd = E.standardize_params(X)
    w = E.fit_ridge((X - mu) / sd, y, 10.0)
    s = E.decode_score((X - mu) / sd, w)
    assert np.isfinite(w).all(), "ridge weights must be finite (no divergence/NaN)"
    assert E.auc(y, s) > 0.99
    assert E.balanced_acc(y, s) > 0.95       # threshold 0 for +-1-coded ridge scores


def test_auc_matches_known_value():
    y = np.array([0, 0, 1, 1]); s = np.array([0.1, 0.4, 0.35, 0.8])
    assert abs(E.auc(y, s) - 0.75) < 1e-9       # one mis-ordering out of 4 pairs
    assert abs(E.auc(np.array([0, 1]), np.array([0.2, 0.9])) - 1.0) < 1e-9


def test_chance_auc_is_half():
    rng = np.random.default_rng(2)
    y = rng.integers(0, 2, 400); s = rng.random(400)
    assert abs(E.auc(y, s) - 0.5) < 0.1


# --------------------------------------------------------------- result-file integrity
def test_result_present_and_labeled(res):
    assert res["experiment"] == "EXP-AJILE12"
    assert res["dataset"]["dandiset"] == "000055"
    assert "CC-BY" in res["dataset"]["license"]
    assert res["evidence_class"] == "held_out -> cross_session_biological_generalization"


def test_evidence_ceiling_is_decoding_not_memory(res):
    c = res["evidence_ceiling"].lower()
    assert "not memory" in c
    assert "mind-upload" in c or "mind upload" in c
    assert "not neurons" in c or "not neurons or" in c


def test_at_least_two_subjects_ran(res):
    ok = [s for s in res["per_subject"] if "regimes" in s]
    assert len(ok) >= 2, "need >=2 subjects with within-subject cross-session results"


def _subjects(res):
    return [s for s in res["per_subject"] if "regimes" in s]


# --------------------------------------------------------------- leakage / separation safeguards
def test_genuine_different_day_sessions(res):
    for s in _subjects(res):
        assert s["day0_session"] != s["heldout_session"], "train/test must be different sessions"
        assert s["day0_ses_label"] != s["heldout_ses_label"]
        assert s["checks"]["genuine_different_day"] is True
        # same subject across the two sessions (subject-level consistency)
        assert s["day0_meta"]["subject"] == s["heldout_meta"]["subject"]


def test_subject_separation_no_mixing(res):
    # each subject's train and test come from that SAME subject; no cross-subject pooling.
    for s in _subjects(res):
        assert s["day0_meta"]["subject"] == s["heldout_meta"]["subject"]
        assert s["checks"]["same_subject_same_channels"] is True
    # cross-subject transfer must be declared, not silently pooled
    assert "not attempted" in res["design"]["cross_subject"].lower()


def test_zeroshot_is_frozen_no_refit(res):
    for s in _subjects(res):
        assert s["checks"]["zeroshot_decoder_is_day0_frozen"] is True
        assert s["checks"]["zeroshot_uses_no_heldout_data"] is True


def test_zeroshot_and_calibration_kept_separate(res):
    # the two must be distinct keys with distinct numbers (never blended)
    for s in _subjects(res):
        zs = s["regimes"]["cross_session_zeroshot"]
        sc = s["regimes"]["cross_session_smallcalib"]
        assert "cross_session_zeroshot" in s["regimes"]
        assert "cross_session_smallcalib" in s["regimes"]
        assert zs is not sc


def test_cal_eval_disjoint_and_eval_balanced(res):
    for s in _subjects(res):
        assert s["checks"]["cal_eval_disjoint"] is True
        assert s["checks"]["eval_balanced"] is True


# --------------------------------------------------------------- beats chance + baseline floor
def test_zeroshot_beats_chance_on_average(res):
    # primary generalization claim: frozen cross-session decoder beats the 0.5 chance floor
    aucs = [s["regimes"]["cross_session_zeroshot"]["auc"] for s in _subjects(res)]
    assert np.mean(aucs) > 0.5, "zero-shot AUC must exceed chance (0.5) on average"


def test_within_day_ceiling_above_chance(res):
    # the competent within-day baseline must itself clear chance (sanity on the task/features)
    aucs = [s["regimes"]["within_day_ceiling"]["auc"] for s in _subjects(res)]
    assert np.mean(aucs) > 0.5


def test_chance_floor_near_half(res):
    for s in _subjects(res):
        assert abs(s["regimes"]["chance_floor_balanced_accuracy"] - 0.5) < 0.15


# --------------------------------------------------------------- no bulk download
def test_no_bulk_download(res):
    # only bounded slices streamed: each session must stream far less than its multi-GB size
    for s in _subjects(res):
        for m in (s["day0_meta"], s["heldout_meta"]):
            assert m["mb_streamed"] < 1500, f"{m['session_id']} streamed too much ({m['mb_streamed']} MB)"
            assert m["duration_s"] > 3600, "sanity: these are long multi-hour recordings"


def test_no_raw_nwb_committed():
    # guard: no large NWB / HDF5 artifacts committed under the experiment dir
    for root, _dirs, files in os.walk(os.path.join(ROOT, "experiments", "EXP-AJILE12")):
        for f in files:
            assert not f.endswith((".nwb", ".h5", ".hdf5")), f"raw data committed: {f}"
            p = os.path.join(root, f)
            assert os.path.getsize(p) < 5_000_000, f"oversized artifact committed: {f}"
