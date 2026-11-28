"""Light tests for EXP-HUM06 (Allen same-cell morphology + ephys).

These are skipped automatically if the (gitignored) Allen raw downloads are not
present — run `experiments/EXP-HUM06/acquire.py` first. They check the ephys
loader, the SWC/morphology constraint, and the result-artifact schema; they do
NOT re-run the (minutes-long) NEURON fit.
"""
import importlib.util
import json
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
EXP = os.path.join(ROOT, "experiments", "EXP-HUM06")
RAW = os.path.join(ROOT, "data", "raw", "allen_celltypes")
SPECIMEN = "531526539"


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


have_nwb = os.path.exists(os.path.join(RAW, f"{SPECIMEN}_ephys.nwb"))
have_swc = os.path.exists(os.path.join(RAW, f"{SPECIMEN}_recon.swc"))


def test_manifest_present_and_wellformed():
    mp = os.path.join(ROOT, "data-manifests", "allen_celltypes_subset.json")
    assert os.path.exists(mp), "run experiments/EXP-HUM06/acquire.py"
    m = json.load(open(mp))
    assert "Allen" in m["source"]
    assert m["cells"], "manifest lists no cells"
    for c in m["cells"]:
        assert c["swc"]["wkf_id"] and c["ephys_nwb"]["wkf_id"]
        assert len(c["swc"]["sha256"]) == 64 and len(c["ephys_nwb"]["sha256"]) == 64


@pytest.mark.skipif(not have_nwb, reason="Allen raw ephys NWB not downloaded")
def test_allen_loader_reads_longsquare():
    al = _load_mod("al", os.path.join(EXP, "allen_loader.py"))
    cell = al.load_allen_cell(os.path.join(RAW, f"{SPECIMEN}_ephys.nwb"), specimen=SPECIMEN)
    assert "Homo" in cell.species
    ls = cell.long_square_sweeps(min_dur_s=0.5)
    assert len(ls) >= 10
    # subthreshold (hyperpolarizing) and suprathreshold sweeps both present
    assert any(s.amp_pA < 0 for s in ls)
    supra = [s for s in ls if len(s.spike_times_s()) > 0]
    assert len(supra) >= 4
    # SI-unit sanity: resting potential in a physiological range (mV, not V)
    vr = ls[0].features()["vrest_mV"]
    assert -95 < vr < -45, f"vrest {vr} out of range — conversion bug?"


@pytest.mark.skipif(not (have_nwb and have_swc), reason="Allen raw data not downloaded")
def test_morphology_is_measured_constraint():
    """SWC loads into NEURON with real geometry; implied C ~ measured C."""
    al = _load_mod("al", os.path.join(EXP, "allen_loader.py"))
    mm = _load_mod("mm", os.path.join(EXP, "morph_model.py"))
    from projectv.living import reconstruction as rec
    cell = al.load_allen_cell(os.path.join(RAW, f"{SPECIMEN}_ephys.nwb"), specimen=SPECIMEN)
    passive = rec.measure_passive(cell)
    model = mm.MorphologyConstrainedModel(os.path.join(RAW, f"{SPECIMEN}_recon.swc"),
                                          vrest_mV=passive.vrest_mV)
    assert model.n_sections > 50, "SWC did not import a multicompartment tree"
    assert model.total_area_um2 > 1000
    implied_C = model.total_area_um2 * 1e-8 * 1.0 * 1e6   # cm=1 uF/cm^2 -> pF
    # morphology-derived capacitance within a factor ~3 of the electrically
    # measured C: morphology is a *meaningful* measured constraint, not arbitrary
    assert 0.3 < implied_C / passive.C_pF < 3.0, (implied_C, passive.C_pF)
    # a single forward sim runs and returns a soma voltage trace
    s = cell.long_square_sweeps(min_dur_s=0.5)[-1]
    V, idx, v_bio, r = model.simulate(s, 6e-5, 0.2, 0.03)
    assert len(V) == len(v_bio) and len(V) > 100


@pytest.mark.skipif(not os.path.exists(os.path.join(EXP, "results", f"result_{SPECIMEN}.json")),
                    reason="run_hum06 result not generated yet")
def test_result_schema():
    r = json.load(open(os.path.join(EXP, "results", f"result_{SPECIMEN}.json")))
    assert r["morphology"]["measured"] is True
    for key in ("morph_model", "adex_point_model", "verdict"):
        assert key in r
    assert r["adex_point_model"]["morphology"] == "NONE (point model)"
    for mdl in ("morph_model", "adex_point_model"):
        for metric in ("sub_corr", "sub_rmse_mV", "gamma", "count_err"):
            assert metric in r[mdl]["heldout"]
    assert "not_evaluable" in r["scope"]  # E3 honesty preserved
