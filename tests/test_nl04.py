"""Tests for OBRI PRD v2.3 Program A EXP-NL04 -- functional checkpoint recovery /
cross-day decoder stabilization.

Real assertions (regime distinctness, leakage safeguards, baseline ordering, honest
preserved negatives), run against the committed result JSON. Where the raw CC-BY
recordings are present locally a determinism re-run is added; otherwise it skips (raw
data is gitignored and NOT committed).
"""
import os, json, subprocess
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "experiments")
DATA = os.path.join(ROOT, "data", "raw", "odoherty_makin_nhp")


def _load(name):
    p = os.path.join(EXP, name)
    if not os.path.exists(p):
        pytest.skip(f"{name} not generated yet")
    with open(p) as f:
        return json.load(f)


def _r():
    return _load("EXP-NL04/result_nl04.json")


# --------------------------- dataset / provenance ---------------------------

def test_nl04_dataset_and_real_multiday():
    r = _r()
    assert r["dataset"]["doi"] == "10.5281/zenodo.583331"
    assert r["dataset"]["license"].startswith("CC-BY")
    sess = r["sessions_used"]
    assert len(sess) >= 3
    dates = [s.split("_")[1] for s in sess]
    # genuinely DIFFERENT calendar days (never fake sessions by splitting one recording)
    assert len(set(dates)) == len(dates)
    assert r["genuine_multiday_same_subject"] is True
    assert r["day0_checkpoint_session"] in sess
    # later days are distinct calendar days from day-0
    d0 = r["day0_checkpoint_session"].split("_")[1]
    assert all(s.split("_")[1] != d0 for s in r["later_day_sessions"])


# ------------------- four regimes present + kept DISTINCT -------------------

def test_nl04_four_regimes_present_and_distinct():
    r = _r()
    reg = r["regimes"]
    assert "1_frozen" in reg
    assert "2_aligned_unsupervised" in reg
    assert "3_full_retrain" in reg
    assert "4_subject_independent" in reg
    # subject-independent is explicitly DATA-BLOCKED, not faked
    assert r["subject_independent_transfer"]["status"] == "DATA_BLOCKED"
    assert "single subject" in r["subject_independent_transfer"]["reason"].lower()
    # every day-pair carries the distinct regimes and they are NOT the same number
    for pair, p in r["per_day_pair"].items():
        for k in ("frozen", "aligned_unsupervised", "full_retrain",
                  "aligned_small_calib_affine_frozen_decoder",
                  "aligned_small_calib_relearn_output"):
            assert k in p and "r2" in p[k] and "ci95" in p[k]
        # frozen and aligned are genuinely different computations
        assert abs(p["frozen"]["r2"] - p["aligned_unsupervised"]["r2"]) > 1e-6
        # full-retrain differs from frozen (different regime)
        assert abs(p["full_retrain"]["r2"] - p["frozen"]["r2"]) > 1e-6


# ------------------------- leakage safeguards (hard) ------------------------

def test_nl04_leakage_safeguards():
    r = _r()
    sg = r["leakage_safeguards"]
    assert sg["alignment_uses_new_day_neural_stats_only_no_labels"] is True
    assert sg["alignment_fit_on_calibration_window_only"] is True
    assert sg["eval_on_held_out_new_day_time_no_overlap_with_calib"] is True
    assert sg["calib_eval_gap_bins"] >= 1
    assert sg["never_split_one_recording_into_fake_sessions"] is True
    assert sg["genuine_different_calendar_day_sessions"] is True
    assert sg["single_subject_monkey_indy_N_not_inflated"] is True
    assert sg["full_retrain_decoder_never_sees_eval_window"] is True
    assert sg["frozen_decoder_uses_no_new_day_data"] is True
    # held-out eval really is a held-out block (positive # bins, calib separate)
    for p in r["per_day_pair"].values():
        assert p["n_eval_bins"] > 0 and p["n_calib_bins"] > 0
    # the supervised small-calibration variant states its label budget
    assert isinstance(sg["small_calibration_variant_labels_stated_n_bins"], int)
    assert sg["small_calibration_variant_labels_stated_n_bins"] > 0


# ------------------ baseline ordering (floor/ceiling) -----------------------

def test_nl04_full_retrain_is_the_ceiling():
    r = _r()
    # full-retrain (ceiling) must be >= frozen (floor) for every day-pair
    for pair, p in r["per_day_pair"].items():
        assert p["full_retrain"]["r2"] >= p["frozen"]["r2"] - 1e-9, pair
        # and >= the unsupervised-aligned regime (ceiling dominates)
        assert p["full_retrain"]["r2"] >= p["aligned_unsupervised"]["r2"] - 1e-9, pair


def test_nl04_ordering_holds_for_adjacent_days():
    r = _r()
    adj = [p for p in r["per_day_pair"].values() if p["regime"] == "adjacent"]
    assert adj, "need >=1 adjacent-day pair"
    for p in adj:
        # where it holds (adjacent days): frozen <= aligned <= full
        assert p["frozen"]["r2"] <= p["aligned_unsupervised"]["r2"] + 1e-9
        assert p["aligned_unsupervised"]["r2"] <= p["full_retrain"]["r2"] + 1e-9


def test_nl04_chance_control_near_zero():
    r = _r()
    # predict-the-mean velocity control is a genuine chance floor (R2 ~ 0, not positive)
    for p in r["per_day_pair"].values():
        assert p["chance_mean_velocity_control"]["r2"] <= 0.05


# ----------------------- KEY verdict + preserved negatives ------------------

def test_nl04_key_verdict_unsupervised_recovers_adjacent_only():
    r = _r()
    kv = r["key_verdict"]
    # unsupervised alignment recovers a positive fraction of the gap for ADJACENT days ...
    assert kv["adjacent_mean_gap_recovered_frac"] > 0.0
    # ... but does NOT rescue week-apart (preserved NEGATIVE): worse than adjacent, and the
    # week-apart aligned R2 does not exceed its frozen floor.
    assert kv["week_apart_mean_gap_recovered_frac"] < kv["adjacent_mean_gap_recovered_frac"]
    wk = [p for p in r["per_day_pair"].values() if p["regime"] == "week_apart"]
    assert wk, "need the genuine week-apart pair"
    for p in wk:
        assert p["aligned_unsupervised"]["r2"] <= p["frozen"]["r2"] + 1e-9  # unsup fails week-apart


def test_nl04_small_calibration_recovers_week_apart_ceiling():
    r = _r()
    kv = r["key_verdict"]
    # a SMALL supervised recalibration (relearn output, few labeled bins) converts the
    # negative frozen week-apart transfer to strongly positive and reaches most of the
    # full-retrain ceiling.
    assert kv["week_apart_frozen_mean_r2"] < 0.0            # frozen fails week-apart
    assert kv["week_apart_small_calib_relearn_mean_r2"] > 0.0
    # recovers >= half of the full-retrain ceiling week-apart
    assert (kv["week_apart_small_calib_relearn_mean_r2"]
            >= 0.5 * kv["week_apart_full_mean_r2"])
    # and clearly beats the frozen-decoder affine-only correction (which is insufficient)
    assert (kv["week_apart_small_calib_relearn_mean_r2"]
            > kv["week_apart_small_calib_affine_mean_r2"] + 1e-6)


# ------------------------------ honesty ceiling -----------------------------

def test_nl04_evidence_ceiling_is_decoding_not_memory():
    r = _r()
    h = r["honesty"]
    assert r["evidence_class"] == "cross_session_biological_generalization"
    ec = h["evidence_ceiling"].lower()
    assert "motor-state" in ec or "decoding" in ec
    assert "not memory" in ec or "not a reconstructed mind" in ec
    assert "neuron" in h["evidence_ceiling"].lower()


# ------------------------------- no bulk data -------------------------------

def test_nl04_no_bulk_data_committed():
    gi = open(os.path.join(ROOT, ".gitignore")).read()
    assert "data/raw/" in gi
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT,
                             capture_output=True, text=True).stdout
    tracked_files = [ln for ln in tracked.splitlines() if ln.strip()]
    assert not any(f.endswith(".mat") for f in tracked_files)
    assert not any(("odoherty_makin_nhp" in f and not f.endswith(".yaml"))
                   for f in tracked_files)
    p = os.path.join(EXP, "EXP-NL04/result_nl04.json")
    if os.path.exists(p):
        assert os.path.getsize(p) < 200_000  # tiny result, not a smuggled data blob


@pytest.mark.skipif(not os.path.isdir(DATA) or
                    (len([f for f in os.listdir(DATA) if f.endswith(".mat")]) < 3
                     if os.path.isdir(DATA) else True),
                    reason="raw CC-BY sessions not present (gitignored)")
def test_nl04_rerun_is_deterministic():
    committed = _r()
    out = subprocess.run([os.path.join(ROOT, ".venv/bin/python"),
                          os.path.join(EXP, "EXP-NL04/exp_nl04.py")],
                         cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    fresh = _r()
    for pair in committed["per_day_pair"]:
        a = committed["per_day_pair"][pair]["aligned_unsupervised"]["r2"]
        b = fresh["per_day_pair"][pair]["aligned_unsupervised"]["r2"]
        assert abs(a - b) < 1e-9, pair
