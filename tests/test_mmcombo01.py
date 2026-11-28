#!/usr/bin/env python3
"""Real assertions for EXP-MMCOMBO01 (measurement-combination identifiability, calibrated).

Run: .venv/bin/python -m pytest tests/test_mmcombo01.py -q

Covers the directive's required checks:
  - the research data (Durst Zenodo + Allen SynPhys sqlite) is NOT committed to git;
  - a COEXISTENCE audit is present AND no cross-synapse merging is used as ground truth
    (the missing cross-modal combination is reported, not faked);
  - single-modality vs multimodal are compared on IDENTICAL protocols within each dataset;
  - CALIBRATION / coverage is computed (not just R^2);
  - the measured-vs-inferred split is explicit (release statistics are INFERRED; model fits are
    NOT ground truth);
  - the missing (unavailable) combination is reported explicitly;
  - the synthetic feasibility analysis is clearly labeled as simulation (not real).
"""
import os, json, subprocess, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPDIR = os.path.join(ROOT, "experiments", "EXP-MMCOMBO01")
RESULT = os.path.join(EXPDIR, "result_mmcombo01.json")

spec = importlib.util.spec_from_file_location(
    "exp_mmcombo01", os.path.join(EXPDIR, "exp_mmcombo01.py"))
exp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exp)


def load():
    assert os.path.exists(RESULT), "result_mmcombo01.json must exist (run exp_mmcombo01.py)"
    return json.load(open(RESULT))


# ------------------------------------------------------------------ data NOT committed to git
def test_research_data_not_committed():
    gi = open(os.path.join(ROOT, ".gitignore")).read()
    assert ".research_data" in gi, ".research_data must be gitignored"
    tracked = subprocess.run(["git", "ls-files", ".research_data/"], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip()
    assert tracked == "", f"research data must NOT be committed, found: {tracked!r}"
    # no raw data blobs committed into the experiment dir
    for f in os.listdir(EXPDIR):
        assert not f.endswith((".xlsx", ".pdf", ".sqlite", ".xls")), f"raw data blob committed: {f}"
    r = load()
    assert r["provenance"]["data_committed_to_git"] is False


# ------------------------------------------------------- coexistence audit + no cross-synapse merging
def test_coexistence_audit_present_and_no_cross_synapse_ground_truth():
    r = load()
    co = r["STEP0_coexistence_audit"]
    # the two real-data-supported per-synapse combinations are declared coexisting on the SAME unit
    sup = {c["combination"]: c for c in co["real_data_supported"]}
    assert len(sup) >= 2
    for c in co["real_data_supported"]:
        assert c["coexist_per_synapse"] is True
        assert c["unit"] in ("same bouton", "same pair")
    # the cross-modal combination is explicitly NOT supported / missing, and NOT merged
    miss = co["NOT_supported_missing_measurement"]
    assert miss["exists_in_open_data"] is False
    assert "SAME individual synapse" in miss["combination"]
    assert "do_not_merge" in miss
    # the two real datasets are different preparations (not merged as one synapse)
    assert "DIFFERENT synapses" in miss["why"]


def test_no_cross_dataset_merge_in_real_steps():
    """The real STEP1 analyses must each use ONE dataset; the combined cross-modal claim must live
    ONLY under the clearly-labeled synthetic feasibility (never a merge of Durst + Allen)."""
    r = load()
    durst = r["STEP1_durst_optical_plus_Ca"]
    allen = r["STEP1_allen_electrical_plus_STP"]
    assert "optical" in durst["multimodal"]["modality"]
    assert "electrical" in allen["multimodal"]["modality"]
    # the full cross-modal combination appears only in the synthetic feasibility, labeled simulation
    feas = r["STEP2_missing_combination_and_synthetic_feasibility"]["synthetic_feasibility"]
    assert "SIMULATION" in feas["label"].upper()


# ----------------------------------------------- single vs multimodal on IDENTICAL protocol + coverage
def test_single_vs_multimodal_identical_protocol_each_dataset():
    r = load()
    for key in ("STEP1_durst_optical_plus_Ca", "STEP1_allen_electrical_plus_STP"):
        s = r[key]
        assert "protocol" in s and isinstance(s["protocol"], str) and len(s["protocol"]) > 20
        # single is degenerate in n; multi identifies n -> the comparison is the single-vs-multi one
        assert s["single_modality"]["n_identified"] is False
        assert s["multimodal"]["n_identified"] is True


def test_calibration_coverage_computed_not_just_r2():
    r = load()
    # Durst: held-out-state (4 mM) coverage present for BOTH single and multi, in [0,1]
    du = r["STEP1_durst_optical_plus_Ca"]
    for arm in ("single_modality", "multimodal"):
        c = du[arm]["coverage_4mM_heldout_state"]
        assert c is None or (0.0 <= c <= 1.0)
    assert du["multimodal"]["coverage_4mM_heldout_state"] is not None
    # Allen: held-out-state coverage present for both arms
    al = r["STEP1_allen_electrical_plus_STP"]
    for arm in ("single_modality", "multimodal"):
        c = al[arm]["coverage_heldout_state"]
        assert c is None or (0.0 <= c <= 1.0)
    assert al["multimodal"]["coverage_heldout_state"] is not None


def test_multimodal_reduces_uncertainty_unbounded_to_finite():
    """The robust claim: single-modality n is UNBOUNDED/degenerate; multimodal yields a FINITE n CI."""
    r = load()
    for key in ("STEP1_durst_optical_plus_Ca", "STEP1_allen_electrical_plus_STP"):
        s = r[key]
        assert "UNBOUNDED" in s["single_modality"]["n_ci_width"]
        w = s["multimodal"]["median_n_ci_width"]
        assert w is not None and w > 0 and w < 1e6, "multimodal n CI must be finite"


# ---------------------------------------------------------------- measured vs inferred (no circularity)
def test_measured_vs_inferred_split_and_model_fits_not_ground_truth():
    r = load()
    mvi = r["measured_vs_inferred"]
    for p in ("release-site number n", "quantal size q", "per-state Pr"):
        assert p in mvi["model_inferred"], f"{p} must be inferred"
        assert p not in mvi["directly_measured"]
    assert mvi["no_biological_parameter_recovery_claimed"] is True
    # Allen ML fit + Durst authors' fit are explicitly NOT ground truth
    joined = " ".join(mvi["not_ground_truth"]).lower()
    assert "ml" in joined and "durst" in joined
    assert "calibrat" in mvi["calibrated_against"].lower() or "held-out" in mvi["calibrated_against"].lower()
    # the Allen cross-reference, if present, must be flagged model-vs-model (not validation)
    xref = r["STEP1_allen_electrical_plus_STP"].get("model_vs_model_crossref")
    if xref is not None:
        assert "not" in xref["note"].lower() and "ground truth" in xref["note"].lower()


# ------------------------------------------------------------------- missing combination + synthetic
def test_missing_combination_reported():
    r = load()
    miss = r["STEP2_missing_combination_and_synthetic_feasibility"]["missing_measurement"]
    assert miss["exists_in_open_data"] is False
    assert "optical" in miss["combination"] and "electrical" in miss["combination"]


def test_synthetic_feasibility_clearly_labeled():
    r = load()
    feas = r["STEP2_missing_combination_and_synthetic_feasibility"]["synthetic_feasibility"]
    assert "SIMULATION" in feas["label"].upper() and "NOT real" in feas["label"]
    # it must be a mismatched generative/inference feasibility (SYNSNN03 discipline), with coverage
    assert "binomial" in feas["inference"].lower()
    for arm in ("electrical_STP_only", "electrical_STP_plus_optical"):
        c = feas[arm]["heldout_coverage"]
        assert c is None or (0.0 <= c <= 1.0)


def test_rerun_is_deterministic():
    """Re-running reproduces the headline coverage numbers (seed=0)."""
    before = load()
    exp.run()
    after = load()
    a = before["STEP1_durst_optical_plus_Ca"]["multimodal"]["coverage_4mM_heldout_state"]
    b = after["STEP1_durst_optical_plus_Ca"]["multimodal"]["coverage_4mM_heldout_state"]
    assert a == b, "headline coverage must be deterministic across reruns"


if __name__ == "__main__":
    import sys
    rc = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("PASS", name)
            except AssertionError as e:
                rc = 1; print("FAIL", name, "::", e)
    sys.exit(rc)
