"""EXP-FLY07 -- Anatomically-justified connectome<->recording registration (OBRI v2.0 PRIMARY).

Establishes a REGIONAL correspondence (grade R2) between:
  * the FlyWire connectome (Shiu model, 127,400 neurons) -- each neuron placed by its soma
    coordinate (via the public FlyWire 783 annotation table; projectv.living.fly_atlas), and
  * the DANDI 000727 whole-brain GCaMP6f functional volume -- each voxel placed by its physical
    coordinate (field_of_view / grid_spacing),
both normalized to the SAME canonical anatomical axes (ML, DV, AP) and binned into one shared
grid. Region k on the connectome side and region k on the recording side then name the SAME
normalized anatomical location -- unlike the arbitrary image super-pixels of EXP-FLY08.

HONESTY (PRD §7): different individuals + unsegmented voxel recording => grade R2, never R3/R4.
The two coordinate frames are aligned only by anatomical axis identity + normalized extent
(not a warped template); cross-individual orientation carries a flip ambiguity (reported as a
sensitivity analysis, never fit to the recording).

This script builds the registration artifact + runs the anatomical-correctness control (the
EXP-FLY02 sugar pathway must localize to the ventral SEZ). It needs the FlyWire annotation table
(gitignored; see data-manifests/flywire_annotations.yaml) and only NWB *metadata* (no streaming).

Run: .venv/bin/python experiments/EXP-FLY07/build_registration.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "results", "fly")
os.makedirs(RES, exist_ok=True)

from projectv.living import fly_atlas as fa   # noqa: E402

SUGAR_SPIKES = os.path.join(RES, "sugarR_bounded_n2.parquet")
# DANDI 000727 functional-volume geometry (from EXP-FLY05/06 metadata; no streaming needed here)
CALCIUM_SHAPE_XYZ = (256, 128, 49)
CALCIUM_GRID_UM = (2.55381945, 2.67033651, 5.0)
GRID = (3, 3, 3)


def main():
    if not fa.annotations_available():
        print(json.dumps({"status": "blocked",
                          "reason": "FlyWire annotation table absent (gitignored). "
                                    "See data-manifests/flywire_annotations.yaml to acquire."}))
        return

    report = {"experiment": "EXP-FLY07", "goal": "anatomically-justified R2 registration",
              "provenance": fa.provenance(), "grid": list(GRID)}

    # ---- CONNECTOME side: every Shiu neuron -> region --------------------------------------
    comp = pd.read_csv(os.path.join(ROOT, "external", "shiu",
                                    "2023_03_23_completeness_630_final.csv"))
    shiu_ids = comp.iloc[:, 0].astype("int64").values
    frame = fa.anat_grid_frame(grid=GRID)
    reg, _ = fa.assign_regions(shiu_ids, "anat_grid", frame=frame)
    mapped = reg >= 0
    report["connectome"] = {
        "release": "630 (Shiu sugarR sim)",
        "n_neurons": int(len(shiu_ids)),
        "n_mapped_to_region": int(mapped.sum()),
        "frac_mapped": round(float(mapped.mean()), 3),
        "note": "unmapped = id absent from FlyWire 783 table (630->783 edits) or no brain soma "
                "(e.g. peripheral sensory). super_class context below.",
        "superclass_counts": {k: int(v) for k, v in
                              pd.Series(fa.superclass_of(shiu_ids)).value_counts().items()},
        "neurons_per_region": {int(r): int(c) for r, c in
                               zip(*np.unique(reg[mapped], return_counts=True))},
    }

    # ---- RECORDING side: every functional voxel -> SAME region ------------------------------
    vox_reg = fa.calcium_voxel_regions(frame, CALCIUM_SHAPE_XYZ, CALCIUM_GRID_UM)
    vr, vc = np.unique(vox_reg, return_counts=True)
    report["recording"] = {
        "dandi": "000727 sub-fly-089 functional (metadata only)",
        "shape_xyz": list(CALCIUM_SHAPE_XYZ),
        "grid_spacing_um": [round(x, 3) for x in CALCIUM_GRID_UM],
        "fov_um": [round(CALCIUM_SHAPE_XYZ[i] * CALCIUM_GRID_UM[i], 1) for i in range(3)],
        "n_voxels": int(vox_reg.size),
        "voxels_per_region": {int(r): int(c) for r, c in zip(vr, vc)},
        "n_regions_populated_both_sides": int(len(set(np.unique(reg[mapped])) & set(vr))),
    }

    # ---- ANATOMICAL-CORRECTNESS CONTROL: sugar pathway -> ventral SEZ -----------------------
    if os.path.exists(SUGAR_SPIKES):
        active = pd.read_parquet(SUGAR_SPIKES)["flywire_id"].unique()
        sc = fa.soma_coords(active).dropna()
        dv_active = frame.unit("DV", sc["soma_y"].values)
        ann = fa.load_annotations().dropna(subset=["soma_y"])
        dv_pop = frame.unit("DV", ann["soma_y"].values)
        areg, _ = fa.assign_regions(active, "anat_grid", frame=frame)
        areg = areg[areg >= 0]
        report["anatomical_control_sugar_sez"] = {
            "question": "Does the EXP-FLY02 sugar-activation pathway localize to the ventral SEZ?",
            "n_active_with_soma": int(len(sc)),
            "active_median_DV_norm": round(float(np.median(dv_active)), 3),
            "population_median_DV_norm": round(float(np.median(dv_pop)), 3),
            "active_frac_ventral_half": round(float((dv_active > 0.5).mean()), 3),
            "population_frac_ventral_half": round(float((dv_pop > 0.5).mean()), 3),
            "top_regions_active": {int(r): int(c) for r, c in
                                   zip(*np.unique(areg, return_counts=True))},
            "verdict": "PASS: sugar pathway is ventral (SEZ) -- registration is anatomically "
                       "correct, independent of the recording"
                       if np.median(dv_active) > np.median(dv_pop) + 0.2 else
                       "WEAK: sugar pathway not clearly ventral",
        }

    out = os.path.join(RES, "exp_fly07_registration.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2)
    print(json.dumps(report, indent=2))
    print(f"\n[written] {out}")


if __name__ == "__main__":
    main()
