#!/usr/bin/env python3
"""Real assertions for EXP-DURST01 (Durst 2022 direct optical-release re-analysis).

Run: .venv/bin/python -m pytest tests/test_durst01.py -q
 or: .venv/bin/python tests/test_durst01.py

Covers the directive's required checks:
  - the Zenodo data is NOT committed to git (gitignored; manifest-only provenance);
  - the result DISTINGUISHES directly-measured biology from model-inferred parameters;
  - optical measurement assumptions are CHARACTERIZED, not assumed immune;
  - the work is labeled RE-ANALYSIS-GRADE (figure-level, not raw reconstruction);
  - no biological parameter recovery is claimed from model-generated observations;
  - the electrical-vs-optical degeneracy result is actually computed and is internally honest
    (electrical single-condition does NOT identify n; optical reduces-but-does-not-eliminate).
"""
import os, json, subprocess, importlib.util
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPDIR = os.path.join(ROOT, "experiments", "EXP-DURST01")
RESULT = os.path.join(EXPDIR, "result_durst01.json")
DATA_DIR = os.path.join(ROOT, ".research_data", "durst")

spec = importlib.util.spec_from_file_location("exp_durst01", os.path.join(EXPDIR, "exp_durst01.py"))
exp = importlib.util.module_from_spec(spec); spec.loader.exec_module(exp)


def load_result():
    assert os.path.exists(RESULT), "result_durst01.json must exist (run exp_durst01.py)"
    return json.load(open(RESULT))


# -------------------------------------------------------------- data NOT committed to git
def test_zenodo_data_not_committed():
    """The Durst Zenodo files must never be tracked by git; only the manifest is."""
    # .research_data must be gitignored
    gi = open(os.path.join(ROOT, ".gitignore")).read()
    assert ".research_data" in gi, ".research_data must be gitignored"
    # git must not track any file under .research_data/durst
    tracked = subprocess.run(
        ["git", "ls-files", ".research_data/"], cwd=ROOT,
        capture_output=True, text=True).stdout.strip()
    assert tracked == "", f"Zenodo data must NOT be committed, found tracked: {tracked!r}"
    # the raw xlsx/pdf blobs must not be anywhere in the committed experiment dir
    for f in os.listdir(EXPDIR):
        assert not f.endswith((".xlsx", ".pdf", ".xls")), f"raw data blob committed: {f}"


def test_result_declares_data_uncommitted_and_reanalysis():
    da = load_result()["data_access"]
    assert da["data_committed_to_git"] is False
    assert da["raw_imaging_present"] is False
    assert da["per_trial_amplitude_arrays_present"] is True
    assert da["is_reanalysis_not_reconstruction"] is True
    assert da["grade"].startswith("figure-level")


# -------------------------------------------------------- distinguishes measured vs inferred
def test_distinguishes_measured_vs_inferred():
    r = load_result()
    mvi = r["measured_vs_inferred"]
    # the hidden model parameters must be in the INFERRED bucket, never the measured bucket
    for p in ("release-site number n", "per-vesicle pves", "quantal size q"):
        assert p in mvi["model_inferred"], f"{p} must be labeled model-inferred"
        assert p not in mvi["directly_measured"]
    # genuinely measured quantities must be in the MEASURED bucket
    for m in ("per-bouton mean", "noise-corrected variance"):
        assert m in mvi["directly_measured"]
    assert mvi["no_biological_parameter_recovery_claimed"] is True
    assert mvi["reanalysis_not_independent_reconstruction"] is True
    # the published fit must be explicitly labeled a model inference / cross-reference, not truth
    lab = r["STEP4_published_fit_crossref"]["label"].lower()
    assert "inferred" in lab and ("not ground truth" in lab or "cross-reference" in lab)


def test_measured_stats_are_real_numbers():
    """STEP1 must carry per-bouton MEASURED stats (mean, noise-corrected variance, SNR) for 27
    boutons at both Ca conditions - the directly-observed quantities."""
    per = load_result()["STEP1_measured_release_stats"]["per_bouton"]
    assert len(per) == 27
    for rec in per:
        for cond in ("1mM", "4mM"):
            c = rec[cond]
            for k in ("mean", "var_release", "var_noise", "snr", "n_trials"):
                assert k in c
            assert c["n_trials"] >= 200


# ---------------------------------------- optical assumptions characterized, NOT assumed immune
def test_optical_assumptions_characterized_not_immune():
    r = load_result()
    a = r["STEP5_optical_assumptions"]
    # threshold sensitivity actually swept (>=3 thresholds) and shows non-zero dependence
    sw = a["detection_threshold_sensitivity"]["sweep"]
    assert len(sw) >= 3
    assert a["detection_threshold_sensitivity"]["median_1mM_failfrac_range_over_thresholds"] > 0.0
    # SNR characterized and the low-SNR problem quantified (NOT assumed away)
    assert a["snr"]["n_boutons_snr_below_2_at_1mM"] > 0
    # saturation characterized
    assert "saturation" in a and "median_amp_max_4mM" in a["saturation"]
    # model-dependence acknowledged + reanalysis-grade flag set
    assert "assume" in a["model_dependence"].lower() or "assumption" in a["model_dependence"].lower()
    assert a["reanalysis_grade"] is True
    assert r["provenance"]["optical_assumptions_characterized_not_assumed_immune"] is True


# ------------------------------------------------- degeneracy result computed and internally honest
def test_electrical_single_condition_is_degenerate():
    """The electrical single-condition {M,V} family must be reported as NOT identifying n
    (every N admits a fitting p) - the SYNSNN03/SYNSNN01 degeneracy, actually computed."""
    el = load_result()["STEP3_degeneracy_electrical_vs_optical"]["electrical_single_condition"]
    assert el["n_identified"] is False
    Ns = [f["N"] for f in el["family"]]
    assert len(set(Ns)) >= 5  # a real spread of N values all fitting the same {M,V}
    # cross-check the math: each (N,pves) must reproduce V/M^2 = (1-p)/(Np)
    vm2 = el["VM2"]
    for f in el["family"]:
        N, p = f["N"], f["pves"]
        assert abs((1 - p) / (N * p) - vm2) < 1e-6


def test_optical_reduces_but_does_not_eliminate():
    """Honest both-sided result: optical adds q/variance/Ca-lever (reduces degeneracy) but does
    NOT cleanly recover n from amplitude statistics alone (does not eliminate)."""
    d = load_result()["STEP3_degeneracy_electrical_vs_optical"]
    tp = d["optical_twopoint_mpfa"]
    # population quantal-size scale recovered (mine ~ published, within 2x)
    assert 0.5 < tp["q_slope_median"] / tp["published_q_median"] < 2.0
    # but n only weakly identified: physical for a MINORITY of boutons (not all 27)
    assert 0 < tp["n_physical_of_27"] < 27
    # amplitude-only ML histogram underestimates published N on the tested subset (degeneracy persists)
    ml = d["optical_ml_histogram"]
    assert ml["n_underestimating_published_N"] >= 1
    # headline must state reduce-not-eliminate
    assert "REDUCES" in d["headline"] and "not" in d["headline"].lower()


def test_ca_sweep_lever_measured():
    """The within-synapse Ca sweep (the orthogonal lever) must be DIRECTLY measured: mean and
    variance rise 1->4 mM in the large majority of boutons."""
    lv = load_result()["STEP2_ca_sweep_lever"]
    assert lv["measured"] is True
    assert lv["mean_rises_1to4mM"] >= 20
    assert lv["var_rises_1to4mM"] >= 20


def test_status_and_provenance_flags():
    r = load_result()
    assert r["status"] == "COMPLETE_REANALYSIS"
    pv = r["provenance"]
    assert pv["no_data_committed"] is True
    assert pv["reanalysis_grade"] is True
    assert pv["in_silico_or_reanalysis_not_biological_truth"] is True
    assert pv["measured_vs_inferred_distinguished"] is True


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for fn in fns:
        try:
            fn(); print("PASS", fn.__name__); passed += 1
        except Exception as e:
            print("FAIL", fn.__name__, "->", repr(e))
    print(f"\n{passed}/{len(fns)} passed")
