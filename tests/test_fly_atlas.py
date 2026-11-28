"""Unit tests for projectv/living/fly_atlas.py (OBRI EXP-FLY07 anatomical registration).

Tests the registration primitives (anatomical normalization, shared grid binning,
cross-modality voxel assignment) and, when the FlyWire annotation table is present, the
anatomical correctness of the connectome-side mapping (sugar pathway -> ventral/SEZ).
Annotation-dependent tests skip cleanly if the gitignored raw data is absent.
"""
from __future__ import annotations

import os

import numpy as np
import pytest

from projectv.living import fly_atlas as fa

HAVE = fa.annotations_available()
req = pytest.mark.skipif(not HAVE, reason="FlyWire annotation table not downloaded (gitignored)")

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
_SUGAR_SPIKES = os.path.join(_ROOT, "results", "fly", "sugarR_bounded_n2.parquet")

# Two of the central-brain sugar-pathway neurons that DO carry a brain soma (the 21 driven
# gustatory receptor neurons are peripheral and have no brain soma -> NaN coords):
SUGAR_IDS = [720575940624963786, 720575940630233916, 720575940637568838,
             720575940638202345, 720575940617000768]


# --------------------------------------------------------------- frame / binning (no data needed)
def test_anatframe_unit_and_flip():
    fr = fa.AnatFrame(bounds={"ML": (0, 10), "DV": (0, 10), "AP": (0, 10)}, grid=(2, 2, 2))
    assert fr.unit("ML", 0.0) == pytest.approx(0.0)
    assert fr.unit("ML", 10.0) == pytest.approx(1.0)
    assert fr.unit("ML", 15.0) == pytest.approx(1.0)      # clipped
    frf = fa.AnatFrame(bounds=fr.bounds, grid=(2, 2, 2), flip=(True, False, False))
    assert frf.unit("ML", 0.0) == pytest.approx(1.0)       # flipped


def test_grid_region_indexing_and_nan():
    fr = fa.AnatFrame(bounds={"ML": (0, 1), "DV": (0, 1), "AP": (0, 1)}, grid=(2, 2, 2))
    assert fr.n_regions == 8
    assert int(fr.region(0.1, 0.1, 0.1)) == 0             # corner bin
    assert int(fr.region(0.9, 0.9, 0.9)) == 7             # opposite corner
    assert int(fr.region(np.nan, 0.5, 0.5)) == -1         # NaN -> unmapped
    # every in-range point lands in a valid region
    r = fr.region(*[np.random.rand(500) for _ in range(3)])
    assert r.min() >= 0 and r.max() < 8


def test_calcium_voxel_regions_cover_grid():
    fr = fa.AnatFrame(bounds={"ML": (0, 1), "DV": (0, 1), "AP": (0, 1)}, grid=(3, 3, 3))
    reg = fa.calcium_voxel_regions(fr, shape_xyz=(256, 128, 49),
                                   grid_spacing_um=(2.55, 2.67, 5.0))
    assert reg.shape == (256, 128, 49)
    # a whole-brain FOV should populate all 27 regions
    assert len(np.unique(reg)) == 27
    assert reg.min() == 0 and reg.max() == 26


def test_calcium_flip_is_mirror():
    fr = fa.AnatFrame(bounds={"ML": (0, 1), "DV": (0, 1), "AP": (0, 1)}, grid=(3, 1, 1))
    base = fa.calcium_voxel_regions(fr, (9, 1, 1), (1.0, 1.0, 1.0))
    flipped = fa.calcium_voxel_regions(fr, (9, 1, 1), (1.0, 1.0, 1.0), flip=(True, False, False))
    assert list(flipped.ravel()) == list(base.ravel()[::-1])


# --------------------------------------------------------------- annotation-backed (data needed)
@req
def test_annotations_load_and_provenance():
    ann = fa.load_annotations()
    assert len(ann) > 100_000
    assert {"soma_x", "soma_y", "soma_z", "super_class"}.issubset(ann.columns)
    prov = fa.provenance()
    assert prov["registration_grade"] == "R2"
    assert prov["flywire_release"] == "783"
    assert prov["available"] is True


@req
def test_superclass_mapping_and_unmapped():
    sc = fa.superclass_of(SUGAR_IDS + [1])   # 1 is not a real root id
    assert sc[-1] == "unmapped"
    assert all(s != "unmapped" for s in sc[:-1])


@req
def test_assign_regions_anat_grid():
    ids = fa.load_annotations()["root_id"].values[:2000]
    reg, fr = fa.assign_regions(ids, "anat_grid", grid=(3, 3, 3))
    assert fr.n_regions == 27
    assert reg.shape == (2000,)
    assert (reg >= 0).mean() > 0.8          # most neurons mapped
    assert reg.max() < 27


@req
@pytest.mark.skipif(not os.path.exists(_SUGAR_SPIKES),
                    reason="EXP-FLY02 sugarR spikes not present (results/, gitignored)")
def test_sugar_pathway_is_ventral_sez():
    """Anatomical-correctness control: the sugar-pathway neurons that FIRE in the EXP-FLY02
    activation sit in the ventral brain (SEZ), i.e. normalized DV well above the population
    median. Validates the registration is anatomically meaningful, independent of any recording.
    (The 21 driven GRNs themselves are peripheral with no brain soma; the firing downstream
    pathway is what localizes to the SEZ.)"""
    import pandas as pd
    ann = fa.load_annotations()
    fr = fa.anat_grid_frame(grid=(3, 3, 3))
    active = pd.read_parquet(_SUGAR_SPIKES)["flywire_id"].unique()
    sc = fa.soma_coords(active).dropna()
    dv = fr.unit("DV", sc["soma_y"].values)   # higher = more ventral (SEZ)
    pop_dv = fr.unit("DV", ann.dropna(subset=["soma_y"])["soma_y"].values)
    assert np.median(dv) > np.median(pop_dv) + 0.2   # ~0.88 vs ~0.63
