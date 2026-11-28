#!/usr/bin/env python3
"""G-N1.0 — acquire one human neuron's reference data from the Allen Institute.

Downloads the morphology (SWC) and summary electrophysiology features of a
single, individually identified human cortical neuron, records provenance
(SHA-256, source, Allen specimen id) in a manifest, and tags every value in the
uncertainty ledger as MEASURED (biological) — these are measurements of a real
cell, the only thing that can validate Track B against living tissue.

Default specimen: 508279351 (H16.06.004.01.04.01) — a spiny (pyramidal) neuron
from human middle temporal gyrus, Allen Cell Types Database.

Usage:  .venv/bin/python experiments/gn1_0_acquire_allen.py [--specimen 508279351]
"""

from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.cellular import allen  # noqa: E402
from projectv.provenance import Manifest, Artifact, sha256_file  # noqa: E402
from projectv.uncertainty import Provenance, UncertaintyLedger  # noqa: E402

DEFAULT_SPECIMEN = 508279351

# Fit / held-out split over the biological summary features (declared BEFORE any
# fitting, per GN1_SPEC). The baseline is fit to SUBTHRESHOLD (passive) behavior
# only; all SUPRATHRESHOLD (spiking) behavior is held out — a genuine
# subthreshold->suprathreshold generalization test.
FIT_FEATURES = ["resting_potential_mV", "input_resistance_Mohm",
                "membrane_tau_ms"]
HELDOUT_FEATURES = ["rheobase_pA", "f_i_slope_Hz_per_pA", "adaptation_index"]


def acquire(specimen_id: int) -> dict:
    detail = allen.fetch_specimen_detail(specimen_id)
    feats = allen.ephys_features(detail)

    out_dir = os.path.join(ROOT, "cell_data", "allen", str(specimen_id))
    os.makedirs(out_dir, exist_ok=True)

    # --- morphology SWC ---
    wkf = detail["nrwkf__id"]
    swc_path = os.path.join(out_dir, "reconstruction.swc")
    allen.download_swc(wkf, swc_path)
    swc_summary = allen.summarize_swc(swc_path)
    swc_sha = sha256_file(swc_path)

    # --- ephys features JSON ---
    meta = {
        "specimen_id": specimen_id,
        "specimen_name": detail.get("specimen__name"),
        "species": detail.get("donor__species"),
        "structure": detail.get("structure__name"),
        "structure_acronym": detail.get("structure__acronym"),
        "dendrite_type": detail.get("tag__dendrite_type"),
        "normalized_depth": detail.get("csl__normalized_depth"),
        "source": f"Allen Cell Types Database specimen {specimen_id}",
        "api": "ApiCellTypesSpecimenDetail",
        "ephys_features": feats,
        "morphology": {"swc_well_known_file_id": wkf, **swc_summary},
        "validation_split": {"fit": FIT_FEATURES, "held_out": HELDOUT_FEATURES},
    }
    feat_path = os.path.join(out_dir, "ephys_features.json")
    with open(feat_path, "w") as fh:
        json.dump(meta, fh, indent=2)
    feat_sha = sha256_file(feat_path)

    # --- uncertainty ledger: these are MEASURED biological values ---
    led = UncertaintyLedger()
    src = f"Allen specimen {specimen_id}"
    for name, rec in feats.items():
        led.assert_(f"human_neuron.{name}", rec["value"], Provenance.MEASURED,
                    source=src, note=f"unit={rec['unit']}; one biological cell")
    led.assert_("human_neuron.morphology", swc_summary["compartment_counts"],
                Provenance.MEASURED, source=f"{src} SWC wkf {wkf}")
    led.save(os.path.join(out_dir, "uncertainty_ledger.json"))

    # --- provenance manifest (committed; data stays in gitignored cell_data/) ---
    man = Manifest(description=(
        f"Track B human neuron reference data. Specimen {specimen_id} "
        f"({detail.get('specimen__name')}), {detail.get('structure__acronym')}, "
        f"{detail.get('tag__dendrite_type')}. All values MEASURED from one "
        f"biological cell (Allen Cell Types Database). Validation split: "
        f"fit={FIT_FEATURES} held_out={HELDOUT_FEATURES}."))
    man.add(Artifact(
        name=f"allen_{specimen_id}_morphology_swc", kind="dataset",
        source=f"{allen.WKF_DOWNLOAD}{wkf}", version=str(wkf),
        sha256=swc_sha, size_bytes=os.path.getsize(swc_path),
        local_path=f"cell_data/allen/{specimen_id}/reconstruction.swc",
        disposition="downloaded",
        notes=f"human neuron morphology; {swc_summary['n_points']} points; "
              f"apical={swc_summary['has_apical']}"))
    man.add(Artifact(
        name=f"allen_{specimen_id}_ephys_features", kind="dataset",
        source=f"Allen ApiCellTypesSpecimenDetail specimen {specimen_id}",
        sha256=feat_sha, size_bytes=os.path.getsize(feat_path),
        local_path=f"cell_data/allen/{specimen_id}/ephys_features.json",
        disposition="downloaded",
        notes="summary biological ephys features (MEASURED); per-sweep NWB "
              "deferred to G-N1.2 for true held-out-sweep validation"))
    man_path = os.path.join(ROOT, "data-manifests", "track_b_cellular.yaml")
    man.save(man_path)

    return {"specimen": specimen_id, "name": detail.get("specimen__name"),
            "structure": detail.get("structure__acronym"),
            "features": {k: v["value"] for k, v in feats.items()},
            "morphology": swc_summary, "manifest": man_path,
            "data_dir": out_dir}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--specimen", type=int, default=DEFAULT_SPECIMEN)
    args = ap.parse_args()
    result = acquire(args.specimen)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
