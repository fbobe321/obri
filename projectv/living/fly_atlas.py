"""Connectome -> brain-region atlas for anatomically-justified registration (OBRI EXP-FLY07).

Goal (PRD v2.0, primary v2.0 objective): move from "arbitrary super-pixel" comparison toward
an ANATOMICALLY JUSTIFIED regional correspondence (R2) between the FlyWire connectome (the
Shiu LIF model's 127,400 neurons) and the DANDI 000727 whole-brain calcium recording.

The Shiu connectivity files (``external/shiu/*completeness*.csv``, ``*connectivity*.parquet``)
carry ONLY FlyWire root IDs + edges -- NO per-neuron region, neuropil, or coordinate. To place
each neuron in the brain we attach the public FlyWire neuron-annotation table (Schlegel et al.,
*Nature* 2024; extended by Berg et al. 2025) which gives, per root ID:

    soma_x, soma_y, soma_z   (soma position, FAFB 4x4x40 nm voxel space)
    super_class, cell_class  (hierarchical cell-type class: optic/central/sensory/...)
    side, top_nt             (soma/nerve side; top predicted neurotransmitter)

Provenance (bounded network acquisition, raw kept OUT of git -- PRD §15.3):
    source  : github.com/flyconnectome/flywire_annotations
              supplemental_files/Supplemental_file1_neuron_annotations.tsv
    release : FlyWire materialization 783
    license : CC-BY 4.0 (cite Schlegel et al. 2024; Dorkenwald et al. 2024)
    local   : data/raw/flywire/  (gitignored); manifest data-manifests/flywire_annotations.yaml

REGISTRATION GRADE (honest, PRD §7 / AC-06): **R2** -- coarse regional correspondence by
anatomical soma position, oriented to canonical axes. It is NOT R3/R4: the connectome fly and
the recording fly are DIFFERENT individuals, the calcium is unsegmented voxel data, and the two
coordinate frames are aligned only by normalized anatomical axes + extent (not a warped
template). Cross-individual L/R, D/V, A/P orientation carries a flip ambiguity, documented and
tested as a sensitivity analysis -- never fit to the recording.

Two region schemes are provided, both reusable by the recording side via the SAME binning:
    * "superclass" : FlyWire cell-type super_class (optic/central/sensory/...). Cell-class, not
                     spatial -- not directly comparable to voxel positions; provided for context.
    * "anat_grid"  : soma coords normalized to canonical anatomical axes (ML, DV, AP), each to
                     [0,1] by robust percentiles of the reference population, then binned into an
                     n_ml x n_dv x n_ap grid. ``physical_to_anat_unit`` + ``grid_region`` are the
                     SHARED primitives the calcium voxels are mapped through, so region k on the
                     connectome side and region k on the recording side name the SAME normalized
                     anatomical location. THIS is the anatomically-justified scheme (R2).

Axis convention (documented, not fit):
    FAFB soma_x -> ML (medio-lateral, widest extent ~780 um)
    FAFB soma_y -> DV (dorso-ventral; HIGHER y = more VENTRAL = toward SEZ)
    FAFB soma_z -> AP (antero-posterior section axis)
    DANDI 000727 functional volume axes (X=256,Y=128,Z=49 @ 2.55/2.67/5.0 um,
      FOV 654x342x245 um): X->ML, Y->DV, Z->AP  (matched by extent + imaging convention).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Iterable, Sequence

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_RAW_DIR = os.path.join(ROOT, "data", "raw", "flywire")
_COMPACT = os.path.join(_RAW_DIR, "neuron_annotations_compact.parquet")
_TSV = os.path.join(_RAW_DIR, "Supplemental_file1_neuron_annotations.tsv")

ANNOTATION_URL = ("https://raw.githubusercontent.com/flyconnectome/flywire_annotations/"
                  "main/supplemental_files/Supplemental_file1_neuron_annotations.tsv")
ANNOTATION_SHA256 = "b214970b55d2fbe0853bba536fdcb9e28730f4eb7ab06f600491df795da683cd"
FLYWIRE_RELEASE = "783"
REGISTRATION_GRADE = "R2"
REGISTRATION_GRADE_NOTE = (
    "R2 = coarse regional correspondence by anatomical soma position (canonical ML/DV/AP axes). "
    "Different individuals + unsegmented voxel recording => never R3/R4; cross-individual axis "
    "orientation carries a flip ambiguity (documented, tested as sensitivity, never fit)."
)

# Axis mapping: name -> (annotation soma column, calcium functional-volume axis index).
# Calcium functional data is (T, X=0, Y=1, Z=2); grid_spacing (2.55, 2.67, 5.0) um.
AXES = ("ML", "DV", "AP")
_SOMA_COL = {"ML": "soma_x", "DV": "soma_y", "AP": "soma_z"}
_CALCIUM_AXIS = {"ML": 0, "DV": 1, "AP": 2}   # index into (X, Y, Z) spatial dims


# --------------------------------------------------------------------------- load annotations
@lru_cache(maxsize=1)
def load_annotations() -> pd.DataFrame:
    """Load the FlyWire neuron-annotation table (root_id-indexed). Prefers the compact parquet
    cache; falls back to the raw TSV. Raises a clear error (with the fetch command) if neither
    is present -- the raw file is gitignored and acquired out-of-band."""
    if os.path.exists(_COMPACT):
        df = pd.read_parquet(_COMPACT)
    elif os.path.exists(_TSV):
        df = pd.read_csv(_TSV, sep="\t",
                         usecols=["root_id", "soma_x", "soma_y", "soma_z",
                                  "super_class", "cell_class", "side", "top_nt"],
                         dtype={"root_id": "Int64"})
        df = df.dropna(subset=["root_id"]).copy()
        df["root_id"] = df["root_id"].astype("int64")
    else:
        raise FileNotFoundError(
            "FlyWire annotation table not found. Acquire it (bounded, gitignored):\n"
            f"  mkdir -p {_RAW_DIR}\n"
            f"  curl -L -o {_TSV} '{ANNOTATION_URL}'\n"
            f"  (sha256 {ANNOTATION_SHA256}); see data-manifests/flywire_annotations.yaml")
    return df.set_index("root_id", drop=False)


def annotations_available() -> bool:
    return os.path.exists(_COMPACT) or os.path.exists(_TSV)


# ----------------------------------------------------------------- shared anatomical primitives
@dataclass(frozen=True)
class AnatFrame:
    """A canonical anatomical normalization frame: per-axis (lo, hi) robust bounds and the grid
    shape. ``physical_to_anat_unit`` maps a physical coordinate on an axis to [0,1]; ``grid_region``
    bins a (ML,DV,AP) unit-cube point into a flat region index. Both the connectome soma coords
    and the calcium voxel physical coords are passed through the SAME frame so region indices
    correspond anatomically."""

    bounds: dict            # {"ML": (lo, hi), "DV": (lo, hi), "AP": (lo, hi)} in each side's units
    grid: tuple             # (n_ml, n_dv, n_ap)
    flip: tuple = (False, False, False)   # per-axis orientation flip (ML, DV, AP)

    def unit(self, axis: str, values) -> np.ndarray:
        lo, hi = self.bounds[axis]
        v = (np.asarray(values, float) - lo) / (hi - lo if hi > lo else 1.0)
        v = np.clip(v, 0.0, 1.0)
        if self.flip[AXES.index(axis)]:
            v = 1.0 - v
        return v

    def region(self, ml_u, dv_u, ap_u) -> np.ndarray:
        """Flat region index from unit-cube coords (each in [0,1]). -1 for any NaN coord."""
        n_ml, n_dv, n_ap = self.grid
        u = (np.asarray(ml_u, float), np.asarray(dv_u, float), np.asarray(ap_u, float))
        ok = np.isfinite(u[0]) & np.isfinite(u[1]) & np.isfinite(u[2])
        safe = [np.where(ok, np.clip(c, 0.0, 1.0), 0.0) for c in u]
        bi = np.minimum((safe[0] * n_ml).astype(np.int64), n_ml - 1)
        bj = np.minimum((safe[1] * n_dv).astype(np.int64), n_dv - 1)
        bk = np.minimum((safe[2] * n_ap).astype(np.int64), n_ap - 1)
        idx = (bi * n_dv + bj) * n_ap + bk
        return np.where(ok, idx, -1)

    @property
    def n_regions(self) -> int:
        return int(np.prod(self.grid))


def reference_bounds(df: pd.DataFrame, pct=(1.0, 99.0),
                     exclude_superclass=("optic",)) -> dict:
    """Robust per-axis (lo, hi) bounds from annotation soma coords, excluding (by default) the
    optic lobes so the central-brain frame is not dominated by the huge lateral optic masses.
    These define the connectome-side anatomical frame."""
    sub = df
    if exclude_superclass:
        sub = df[~df["super_class"].isin(exclude_superclass)]
    sub = sub.dropna(subset=list(_SOMA_COL.values()))
    b = {}
    for ax, col in _SOMA_COL.items():
        lo, hi = np.percentile(sub[col].values, pct)
        b[ax] = (float(lo), float(hi))
    return b


# --------------------------------------------------------------------- connectome-side mapping
def superclass_of(ids: Sequence[int]) -> np.ndarray:
    """FlyWire super_class per neuron id ('unmapped' if the id is absent from the 783 table)."""
    ann = load_annotations()
    sc = ann["super_class"].reindex(np.asarray(ids, dtype="int64"))
    return sc.fillna("unmapped").to_numpy()


def soma_coords(ids: Sequence[int]) -> pd.DataFrame:
    """Per-neuron soma coords (soma_x/y/z) for the given ids; NaN where unmapped / no soma."""
    ann = load_annotations()
    return ann.reindex(np.asarray(ids, dtype="int64"))[list(_SOMA_COL.values())]


def anat_grid_frame(grid=(3, 3, 3), flip=(False, False, False)) -> AnatFrame:
    """Build the connectome anatomical frame (reference bounds from the annotation population)."""
    ann = load_annotations()
    return AnatFrame(bounds=reference_bounds(ann), grid=tuple(grid), flip=tuple(flip))


def assign_regions(ids: Sequence[int], scheme: str = "anat_grid",
                   grid=(3, 3, 3), frame: AnatFrame | None = None,
                   flip=(False, False, False)):
    """Map neuron ids -> region labels.

    scheme="anat_grid": soma coords -> canonical ML/DV/AP unit cube -> flat grid region index
                        (int; -1 if the neuron is unmapped or lacks a soma). Returns
                        (regions:int[N], frame:AnatFrame).
    scheme="superclass": FlyWire super_class string per neuron (cell-class, not spatial).
                        Returns (regions:str[N], None).
    """
    ids = np.asarray(ids, dtype="int64")
    if scheme == "superclass":
        return superclass_of(ids), None
    if scheme != "anat_grid":
        raise ValueError(f"unknown scheme {scheme!r} (use 'anat_grid' or 'superclass')")
    fr = frame or anat_grid_frame(grid=grid, flip=flip)
    sc = soma_coords(ids)
    ml = fr.unit("ML", sc["soma_x"].values)
    dv = fr.unit("DV", sc["soma_y"].values)
    ap = fr.unit("AP", sc["soma_z"].values)
    # NaN soma -> keep NaN so region() yields -1
    nan = sc["soma_x"].isna().values | sc["soma_y"].isna().values | sc["soma_z"].isna().values
    ml = np.where(nan, np.nan, ml); dv = np.where(nan, np.nan, dv); ap = np.where(nan, np.nan, ap)
    return fr.region(ml, dv, ap), fr


# ------------------------------------------------------------------------ recording-side mapping
def calcium_voxel_regions(frame: AnatFrame, shape_xyz, grid_spacing_um,
                          calcium_bounds: dict | None = None,
                          flip=(False, False, False)):
    """Assign every functional-imaging voxel to the SAME anatomical grid region used for the
    connectome. The calcium volume has its OWN physical extent, so we normalize the calcium
    axes to [0,1] by the calcium FOV (or supplied bounds) and reuse the connectome frame's grid
    + flips. This is the cross-modality registration step: anatomical axis + extent alignment
    (R2), NOT a warped template.

    shape_xyz        : (X, Y, Z) spatial dims of the functional volume
    grid_spacing_um  : (dx, dy, dz) voxel size in microns (for physical coords; cancels in [0,1])
    Returns region_index array of shape (X, Y, Z) (int; grid region per voxel).
    """
    X, Y, Z = shape_xyz
    # physical voxel-center coords per axis (um); normalized to [0,1] by FOV extent
    def axis_unit(n, d, ax_name):
        c = (np.arange(n) + 0.5) * d
        if calcium_bounds and ax_name in calcium_bounds:
            lo, hi = calcium_bounds[ax_name]
        else:
            lo, hi = c.min(), c.max()
        u = np.clip((c - lo) / (hi - lo if hi > lo else 1.0), 0.0, 1.0)
        if flip[AXES.index(ax_name)]:
            u = 1.0 - u
        return u
    ux = axis_unit(X, grid_spacing_um[0], "ML")
    uy = axis_unit(Y, grid_spacing_um[1], "DV")
    uz = axis_unit(Z, grid_spacing_um[2], "AP")
    MLg, DVg, APg = np.meshgrid(ux, uy, uz, indexing="ij")
    return frame.region(MLg, DVg, APg)


# ----------------------------------------------------------------------------------- provenance
def provenance() -> dict:
    ann_ok = annotations_available()
    n = int(len(load_annotations())) if ann_ok else 0
    return {
        "source": "github.com/flyconnectome/flywire_annotations",
        "file": "supplemental_files/Supplemental_file1_neuron_annotations.tsv",
        "url": ANNOTATION_URL,
        "flywire_release": FLYWIRE_RELEASE,
        "sha256": ANNOTATION_SHA256,
        "citation": ("Schlegel et al., Nature 2024 (FlyWire annotations); "
                     "Dorkenwald et al., Nature 2024 (FlyWire connectome); CC-BY 4.0"),
        "local_raw": "data/raw/flywire/ (gitignored)",
        "manifest": "data-manifests/flywire_annotations.yaml",
        "registration_grade": REGISTRATION_GRADE,
        "registration_grade_note": REGISTRATION_GRADE_NOTE,
        "n_annotated_neurons": n,
        "available": ann_ok,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(provenance(), indent=2))
    if annotations_available():
        ids = load_annotations()["root_id"].values[:1000]
        reg, fr = assign_regions(ids, "anat_grid", grid=(3, 3, 3))
        print("example: 3x3x3 grid, n_regions =", fr.n_regions,
              "| mapped", int((reg >= 0).sum()), "/", len(ids))
