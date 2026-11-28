"""Tests for OBRI PRD v2.3 Program A experiments NL01/NL02/NL03.

Real assertions (leakage-safeguard + baseline-superiority checks), run against the
committed result JSONs. Where the raw CC-BY recordings are present locally the tests
additionally re-run a bounded slice to confirm determinism; otherwise that part skips
(the raw data is gitignored and NOT committed).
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


# --------------------------- NL01 representation ---------------------------

def test_nl01_information_retention_and_held_out():
    r = _load("EXP-NL01/result_nl01.json")
    assert r["dataset"]["doi"] == "10.5281/zenodo.583331"
    assert r["dataset"]["license"].startswith("CC-BY")
    # held-out future-time functional readout must be meaningfully > a single unit
    fr = r["functional_readout_velocity_decode"]
    assert fr["raw_rates_r2"] > 0.3
    assert fr["raw_rates_r2"] > fr["single_best_unit_r2"] + 0.2
    # variance explained must rise monotonically with k (information characterisation)
    cum = [s["cum_var_explained"] for s in r["stage_B_pca_latent"]]
    assert all(b >= a - 1e-9 for a, b in zip(cum, cum[1:]))
    # low-dim latent must LOSE some functional info vs full rates (honest)
    best_latent = max(s["heldout_velocity_decode_r2_mean"] for s in r["stage_B_pca_latent"])
    assert best_latent < fr["raw_rates_r2"] + 1e-6
    assert r["leakage_safeguards"]["pca_fa_fit_on_train_time_only"] is True


# ----------------- NL02 missing-channel reconstruction (core) ----------------

def test_nl02_has_both_heldout_axes():
    r = _load("EXP-NL02/result_nl02.json")
    # BOTH held-out axes present and separate
    assert "A_channel_wise_heldout" in r
    assert "B1_time_wise_heldout_future_block" in r
    assert "B2_time_wise_heldout_interior_gaps" in r
    sg = r["leakage_safeguards"]
    assert sg["channel_and_time_held_out_separately"] is True
    assert sg["future_time_test_block_no_overlap"] is True
    # all required competent baselines present
    req = {"channel_mean", "temporal_interpolation", "linear_ridge",
           "factor_analysis", "reduced_rank_regression"}
    assert req.issubset(set(sg["competent_baselines_included"]))


def test_nl02_beats_channel_mean_and_linear():
    r = _load("EXP-NL02/result_nl02.json")
    h = r["headline"]
    # core claim: cross-channel reconstruction beats channel-mean AND the linear floor
    assert h["beats_channel_mean"] is True
    assert h["beats_linear_floor"] is True
    assert h["best_unseen_channel_r2"] > h["channel_mean_unseen_r2"] + 0.05
    assert h["best_unseen_channel_r2"] > 0.1          # a real, positive reconstruction
    # channel-mean baseline is ~chance (near zero / negative) on genuinely-unseen time
    assert h["channel_mean_unseen_r2"] < 0.05


def test_nl02_seen_beats_unseen_and_temporal_loses():
    r = _load("EXP-NL02/result_nl02.json")
    # seen (in-sample) >= genuinely-unseen (future) -> no optimistic leakage into "unseen"
    chan = r["A_channel_wise_heldout"]["by_smooth_width"]
    hw = str(r["A_channel_wise_heldout"]["headline_timescale_w"])
    lin = chan[hw]["linear_ridge"]
    assert lin["seen_train_time"]["r2_mean"] >= \
        lin["genuinely_unseen_future_time"]["r2_mean"] - 1e-6
    # cross-channel reconstruction beats temporal interpolation baselines
    b1 = r["B1_time_wise_heldout_future_block"]["by_smooth_width"]["5"]
    assert b1["linear_ridge"]["mean"] > b1["temporal_interp_holdlast"]["mean"]
    b2 = r["B2_time_wise_heldout_interior_gaps"]["r2_mean_ci95"]
    assert b2["cross_channel_linear"]["mean"] > b2["temporal_interpolation_two_edge"]["mean"]


def test_nl02_honesty_channel_not_neuron():
    r = _load("EXP-NL02/result_nl02.json")
    s = r["honesty"]["scientific_restriction"].lower()
    assert "not" in s and "neuron" in s and "channel" in s


# --------------------- NL03 cross-day stability (real days) --------------------

def test_nl03_uses_real_multiday_sessions():
    r = _load("EXP-NL03/result_nl03.json")
    sess = r["sessions_used"]
    assert len(sess) >= 3
    dates = [s.split("_")[1] for s in sess]
    # genuinely DIFFERENT calendar days (never fake sessions by splitting one recording)
    assert len(set(dates)) == len(dates)
    assert r["genuine_multiday_same_subject"] is True
    sg = r["leakage_safeguards"]
    assert sg["never_split_one_recording_into_fake_sessions"] is True
    assert sg["cross_day_decoder_never_trained_on_test_day"] is True
    assert sg["single_subject_monkey_indy_N_not_inflated"] is True


def test_nl03_reports_honest_drift():
    r = _load("EXP-NL03/result_nl03.json")
    dt = r["decoder_transfer"]
    # within-day decoding works; cross-day DEGRADES (the honest drift)
    assert dt["mean_within_day_r2"] > 0.3
    assert dt["mean_within_day_r2"] > dt["mean_cross_day_r2"]
    assert dt["mean_degradation_r2"] > 0.0
    # representation drift must track decoder drift (corroboration), strong positive corr
    al = r["representation_alignment"]
    assert al["subspace_overlap_vs_decoder_transfer_corr"] > 0.5
    assert 0.0 <= al["mean_subspace_overlap"] <= 1.0


# ------------------------------- no bulk data -------------------------------

def test_no_bulk_data_committed():
    # raw recordings must be gitignored and NOT tracked
    gi = open(os.path.join(ROOT, ".gitignore")).read()
    assert "data/raw/" in gi
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT,
                             capture_output=True, text=True).stdout
    # No raw recording files tracked (bulk-data guard). The tiny provenance manifest
    # data-manifests/odoherty_makin_nhp.yaml IS required by PRD v2.3 §9 and is allowed.
    tracked_files = [ln for ln in tracked.splitlines() if ln.strip()]
    assert not any(f.endswith(".mat") for f in tracked_files)
    assert not any(f.startswith("data/raw/") for f in tracked_files)
    assert not any(("odoherty_makin_nhp" in f and not f.endswith(".yaml")) for f in tracked_files)
    # each committed result JSON is tiny (not a smuggled data blob)
    for j in ["EXP-NL01/result_nl01.json", "EXP-NL02/result_nl02.json",
              "EXP-NL03/result_nl03.json"]:
        p = os.path.join(EXP, j)
        if os.path.exists(p):
            assert os.path.getsize(p) < 200_000


@pytest.mark.skipif(not os.path.isdir(DATA) or
                    len([f for f in os.listdir(DATA) if f.endswith(".mat")]) < 3
                    if os.path.isdir(DATA) else True,
                    reason="raw CC-BY sessions not present (gitignored)")
def test_nl03_rerun_is_deterministic():
    # re-run NL03 end-to-end and confirm the committed headline reproduces
    committed = _load("EXP-NL03/result_nl03.json")
    out = subprocess.run([os.path.join(ROOT, ".venv/bin/python"),
                          os.path.join(EXP, "EXP-NL03/exp_nl03.py")],
                         cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr[-2000:]
    fresh = _load("EXP-NL03/result_nl03.json")
    a = committed["decoder_transfer"]["mean_within_day_r2"]
    b = fresh["decoder_transfer"]["mean_within_day_r2"]
    assert abs(a - b) < 1e-9
