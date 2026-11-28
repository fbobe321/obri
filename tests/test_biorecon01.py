#!/usr/bin/env python3
"""Real assertions for EXP-BIORECON01 (calibration decomposition: dispersion vs structural bias).

Run: .venv/bin/python -m pytest tests/test_biorecon01.py -q

These lock the structural claims (NOT cosmetic): raw coverage reproduces MMCOMBO01's sub-nominal
numbers; grouped-CV split-conformal with a SCALAR correction, learned on TRAIN synapses and tested
on DISJOINT held-out synapses, restores ~nominal coverage (=> the residual is REPAIRABLE DISPERSION,
not per-synapse heterogeneity); recentering (B) adds nothing material over rescaling (A) (=> no
material structural bias); and the honest WIDTH cost differs by channel.  Deterministic (SEED=0).
"""
import json, os, subprocess, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP = os.path.join(ROOT, "experiments", "EXP-BIORECON01", "exp_biorecon01.py")
RES = os.path.join(ROOT, "experiments", "EXP-BIORECON01", "result_biorecon01.json")
PY = os.path.join(ROOT, ".venv", "bin", "python")
DATA = [os.path.join(ROOT, ".research_data", "durst", "Fig 6 Data 1 and 4 mM Ca2+.xlsx"),
        os.path.join(ROOT, ".research_data", "synphys", "synphys_r2.1_small.sqlite")]
HAVE_DATA = all(os.path.exists(p) for p in DATA)


@pytest.fixture(scope="module")
def result():
    if not HAVE_DATA:
        pytest.skip("real data not present in .research_data/ (gitignored, never committed)")
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    subprocess.run([PY, EXP], check=True, cwd=ROOT, env=env)
    return json.load(open(RES))


def test_status_ok_and_no_simulation(result):
    assert result["status"] == "OK"
    # BIORECON01 is REAL-only: no synthetic/simulation arm anywhere.
    blob = json.dumps(result).lower()
    assert "simulation" not in blob or "in-silico-free" in blob


def test_data_never_committed():
    # The HARD rule: no real data file is tracked by git.
    out = subprocess.run(["git", "ls-files", ".research_data/"], cwd=ROOT,
                         capture_output=True, text=True).stdout.strip()
    assert out == "", f"real data must NOT be committed, found: {out}"


def test_raw_coverage_reproduces_mmcombo01_subnominal(result):
    # The premise: combined coverage was sub-nominal (MMCOMBO01: Durst ~0.81, Allen ~0.75).
    d = result["durst_optical_plus_Ca"]["raw_coverage"]
    a = result["allen_electrical_plus_STP"]["raw_coverage"]
    assert 0.70 <= d <= 0.90, d
    assert 0.68 <= a <= 0.82, a
    assert d < 0.95 and a < 0.95   # genuinely sub-nominal (the problem being decomposed)


def test_grouped_cv_conformal_restores_nominal_both_datasets(result):
    # The core claim: a SCALAR correction learned on TRAIN synapses generalizes to DISJOINT
    # held-out synapses and restores ~nominal coverage => repairable dispersion, NOT per-synapse
    # heterogeneity (which a scalar could not transfer).
    for k in ("durst_optical_plus_Ca", "allen_electrical_plus_STP"):
        cov = result[k]["repair_A_dispersion_only"]["coverage"]
        assert cov >= 0.93, (k, cov)
        assert result[k]["verdict"] == "REPAIRABLE_DISPERSION", (k, result[k]["verdict"])


def test_repair_improves_over_raw(result):
    for k in ("durst_optical_plus_Ca", "allen_electrical_plus_STP"):
        raw = result[k]["raw_coverage"]
        rep = result[k]["repair_A_dispersion_only"]["coverage"]
        assert rep > raw + 0.08, (k, raw, rep)


def test_recentering_adds_nothing_material_over_rescaling(result):
    # Repair B (recenter+rescale) vs A (rescale only): if B >> A, there'd be a structural bias.
    # Here A already reaches nominal, so B must not be materially better (no material bias).
    for k in ("durst_optical_plus_Ca", "allen_electrical_plus_STP"):
        a = result[k]["repair_A_dispersion_only"]["coverage"]
        b = result[k]["repair_B_recenter_plus_rescale"]["coverage"]
        assert b <= a + 0.03, (k, a, b)


def test_width_cost_is_reported_and_channel_dependent(result):
    # Honest cost of calibration: the interval must widen; the electrical (Allen) channel costs
    # much more interval width than the optical (Durst) channel to reach the same calibration.
    wd = result["durst_optical_plus_Ca"]["repair_A_dispersion_only"]["median_width_vs_raw"]
    wa = result["allen_electrical_plus_STP"]["repair_A_dispersion_only"]["median_width_vs_raw"]
    assert wd > 1.0 and wa > 1.0            # calibration always costs some width
    assert wa > wd                          # electrical amplitude domain is the costlier channel


def test_bias_is_small_even_where_significant(result):
    # Allen shows a statistically-significant but tiny bias; Durst none. Either way |rel_bias|<5%.
    for k in ("durst_optical_plus_Ca", "allen_electrical_plus_STP"):
        rb = abs(result[k]["diagnostics"]["relative_bias_measured"])
        assert rb < 0.05, (k, rb)


def test_measured_inferred_split_present(result):
    mi = result["measured_vs_inferred"]
    assert any("V_obs" in m for m in mi["measured"])
    assert any("binomial" in i.lower() for i in mi["inferred"])
    assert "MEASURED" in mi["calibration_source"]


def test_deterministic(result):
    # Re-run and check the headline coverages are bit-stable (SEED=0).
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    subprocess.run([PY, EXP], check=True, cwd=ROOT, env=env)
    r2 = json.load(open(RES))
    for k in ("durst_optical_plus_Ca", "allen_electrical_plus_STP"):
        assert result[k]["raw_coverage"] == r2[k]["raw_coverage"]
        assert result[k]["repair_A_dispersion_only"]["coverage"] == \
            r2[k]["repair_A_dispersion_only"]["coverage"]
