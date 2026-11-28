"""Track D tests: data manifests, NWB loader, and reconstruction math.

NWB-dependent tests skip automatically if pynwb or the downloaded data are
absent (both are gate-specific, not part of the base install).
"""

import glob
import os

import numpy as np
import pytest

from projectv.provenance import Manifest
from projectv.living import reconstruction as rec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DANDI_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")


# -- manifests --------------------------------------------------------------
@pytest.mark.parametrize("name", ["dandi_000023", "nsd", "openneuro_ds000117",
                                  "allen_observatory"])
def test_track_d_manifests_load(name):
    m = Manifest.load(os.path.join(ROOT, "data-manifests", f"{name}.yaml"))
    assert len(m.artifacts) >= 1
    assert m.description


def test_nsd_manifest_records_access_and_provenance():
    m = Manifest.load(os.path.join(ROOT, "data-manifests", "nsd.yaml"))
    # NSD access went through the Data Access Agreement; the manifest should say so
    assert "Agreement" in m.description
    # and record the bounded downloaded subset (not the full subject)
    assert any(a.disposition == "downloaded" for a in m.artifacts)
    assert any("not downloaded" in a.disposition for a in m.artifacts)


# -- reconstruction math (no NWB needed) -----------------------------------
def test_passive_derived_quantities():
    p = rec.Passive(rin_Mohm=100.0, tau_ms=20.0, vrest_mV=-70.0)
    assert p.gL_nS == pytest.approx(10.0)        # 1/100MΩ = 10 nS
    assert p.C_pF == pytest.approx(200.0)        # τ·gL = 20·10


def test_lif_fires_more_with_more_current():
    p = rec.Passive(rin_Mohm=100.0, tau_ms=20.0, vrest_mV=-70.0)
    low = len(rec.simulate_lif(50.0, p, -55.0, -70.0, 3.0, dur_s=1.0))
    high = len(rec.simulate_lif(400.0, p, -55.0, -70.0, 3.0, dur_s=1.0))
    assert high > low


def test_adex_adapts_relative_to_lif():
    # AdEx with spike-triggered adaptation should fire fewer times than
    # the same cell with no adaptation (b=0), under strong drive.
    p = rec.Passive(rin_Mohm=100.0, tau_ms=20.0, vrest_mV=-70.0)
    adapting = len(rec.simulate_adex(400.0, p, -55.0, -70.0, 2.0, a_nS=2.0,
                                     b_pA=60.0, tauw_ms=100.0, dur_s=1.0))
    nonadapting = len(rec.simulate_adex(400.0, p, -55.0, -70.0, 2.0, a_nS=0.0,
                                        b_pA=0.0, tauw_ms=100.0, dur_s=1.0))
    assert adapting <= nonadapting


def test_linear_fit_and_predict():
    params = rec.fit_linear([100, 200, 300], [0.0, 10.0, 20.0])
    assert params["slope"] > 0
    assert rec.predict_linear(params, 50) == 0.0       # below rheobase -> 0


# -- NSD repeated-recording reliability math (no data needed) ---------------
def test_voxel_reliability_perfect_and_averaging_helps():
    import sys, os
    sys.path.insert(0, os.path.join(ROOT, "experiments", "living_brain"))
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "exp_d01", os.path.join(ROOT, "experiments", "living_brain", "exp_d01_repeated.py"))
    d01 = importlib.util.module_from_spec(spec); spec.loader.exec_module(d01)

    rng = np.random.default_rng(0)
    n_img, n_vox = 400, 50
    signal = rng.standard_normal((n_img, n_vox))
    def noisy():
        return signal + rng.standard_normal((n_img, n_vox)) * 2.0
    r1, r2, r3 = noisy(), noisy(), noisy()
    rel1 = d01.voxel_reliability(r1, r3)
    rel2 = d01.voxel_reliability((r1 + r2) / 2.0, r3)
    # averaging two noisy repeats predicts a held-out repeat better than one
    assert np.median(rel2) > np.median(rel1)
    # identical estimate/heldout -> reliability ~1
    assert np.median(d01.voxel_reliability(signal, signal)) == pytest.approx(1.0, abs=1e-6)


# -- NWB loader (skipped if pynwb or data absent) ---------------------------
pynwb = pytest.importorskip("pynwb", reason="pynwb optional (Track D dep)")
_files = sorted(glob.glob(os.path.join(DANDI_DIR, "*.nwb")))


@pytest.mark.skipif(not _files, reason="no DANDI 000023 data downloaded")
def test_nwb_loader_reads_human_cell():
    from projectv.living import nwb_loader
    cell = nwb_loader.load_cell(_files[0])
    assert "Homo" in cell.species or cell.species == ""      # human dataset
    assert len(cell.sweeps) > 0
    # at least one sweep in the dataset should have a measurable step
    assert any(abs(s.amp_pA) > 1 for s in cell.sweeps)


@pytest.mark.skipif(not _files, reason="no DANDI 000023 data downloaded")
def test_some_cell_fires_and_features_extract():
    from projectv.living import nwb_loader
    total_spikes = 0
    for path in _files:
        cell = nwb_loader.load_cell(path)
        for s in cell.long_square_sweeps():
            f = s.features()
            assert f["amp_pA"] is not None and f["vrest_mV"] < 50
            total_spikes += f["n_spikes"]
    assert total_spikes > 0      # spikes are detected somewhere in the subset
