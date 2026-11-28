"""EXP-HUM07 — bounded inventory of DANDI 001850 (human cortical organoid: MEA + GCaMP8s).

Metadata-only probe. REUSES projectv.living.fly_nwb.HTTPRangeFile (organism-agnostic HTTP-range
HDF5 streaming) to read NWB metadata + tiny slices over S3. Downloads NOTHING large.

DANDI:001850 "3D uEFPocket for Multimodal Communications with Brain Organoids"
(Stein Lab, UNC Chapel Hill). 23 assets / ~19.68 GB / version 'draft' (only version; status Invalid).

Two NWB families:
  (A) BIDS-organized sub-hCO-MEA-Fluidpocket-3/  -> 5 sessions, *_ecephys+ophys.nwb, dated 2026-02-16.
      Carry electrode table (18 ch) + stimulation_epochs + GCaMP8s OnePhotonSeries. Exactly ONE
      (Exp11, ses-20260216T154348) also carries the raw ElectricalSeries (30 kHz x 18 ch) ->
      the only session with simultaneous MEA RECORDING + calcium of the same organoid.
  (B) Loose root-level *.nwb + same-basename *.tif (pre-BIDS). Calcium-only (OnePhotonSeries),
      no electrode table, no stim metadata (protocol encoded only in the filename). The .tif is the
      raw microscope export of the same calcium movie.

Run:  .venv/bin/python experiments/EXP-HUM07/inventory_001850.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from projectv.living import fly_nwb  # noqa: E402  (reuse HTTPRangeFile / list_assets / open_nwb)

DANDISET = "001850"
VERSION = "draft"


def _dec(v):
    if isinstance(v, bytes):
        return v.decode()
    if isinstance(v, np.ndarray):
        return [_dec(x) for x in v.tolist()]
    return v


def _get(h, path, default=None):
    try:
        return _dec(h[path][()])
    except Exception:
        return default


def characterize(h) -> dict:
    """Summarize one 001850 NWB: calcium (ophys), MEA (ecephys), stim, subject. Metadata only."""
    rec = {
        "identifier": _get(h, "identifier"),
        "session_description": _get(h, "session_description"),
        "session_start_time": _get(h, "session_start_time"),
        "nwb_core_version": next(iter(h.get("specifications", {}).get("core", {}).keys()), None),
        "subject": {k: _get(h, f"general/subject/{k}")
                    for k in ("subject_id", "species", "age", "sex", "description")},
        "calcium_ophys": None,
        "mea_ecephys": None,
        "stimulation_epochs": None,
    }
    # --- calcium (ophys) ---
    ops = h.get("acquisition", {}).get("OnePhotonSeries")
    if ops is not None and "data" in ops:
        d = ops["data"]
        cal = {"series_type": "OnePhotonSeries(raw, unsegmented)",
               "shape": tuple(d.shape), "dtype": str(d.dtype),
               "data_unit": dict(d.attrs).get("unit")}
        if "timestamps" in ops:
            ts = ops["timestamps"]
            cal["n_frames"] = int(ts.shape[0])
            if ts.shape[0] > 1:
                cal["frame_dt_s"] = float(ts[1] - ts[0])
                cal["frame_rate_hz_effective"] = round(1.0 / float(ts[1] - ts[0]), 3)
                cal["duration_s"] = float(ts[-1])
        ip = "general/optophysiology/ImagingPlane"
        cal["imaging_rate_attr_hz"] = _get(h, f"{ip}/imaging_rate")
        cal["indicator"] = _get(h, f"{ip}/indicator")
        cal["excitation_lambda_nm"] = _get(h, f"{ip}/excitation_lambda")
        cal["emission_lambda_nm"] = _get(h, f"{ip}/GCaMP8s_channel/emission_lambda")
        cal["location"] = _get(h, f"{ip}/location")
        cal["imaging_plane_desc"] = _get(h, f"{ip}/description")
        cal["grid_spacing_m"] = _get(h, f"{ip}/grid_spacing")  # None => no physical voxel size
        cal["segmented_rois"] = "PlaneSegmentation" in str(list(h.get("processing", {}).keys()))
        rec["calcium_ophys"] = cal
    # --- MEA (ecephys) ---
    et = "general/extracellular_ephys/electrodes"
    if et in h:
        cols = list(h[et].keys())
        mea = {"n_electrodes": int(h[f"{et}/id"].shape[0]),
               "electrode_table_columns": cols,
               "has_xyz_coords": any(c in cols for c in ("x", "y", "z", "rel_x", "rel_y")),
               "channel_name": _get(h, f"{et}/channel_name"),
               "group_color": _get(h, f"{et}/group_color"),
               "location": _get(h, f"{et}/location")}
        es = h.get("acquisition", {}).get("ElectricalSeries")
        if es is not None and "data" in es:
            d = es["data"]
            st = es.get("starting_time")
            mea["electrical_series"] = {
                "present": True, "shape": tuple(d.shape), "dtype": str(d.dtype),
                "data_unit": dict(d.attrs).get("unit"),
                "sampling_rate_hz": float(dict(st.attrs).get("rate")) if st is not None else None,
                "starting_time_s": float(st[()]) if st is not None else None,
                "duration_s": (tuple(d.shape)[0] / float(dict(st.attrs).get("rate")))
                              if st is not None else None,
            }
        else:
            mea["electrical_series"] = {"present": False}
        rec["mea_ecephys"] = mea
    # --- stimulation ---
    se = "intervals/stimulation_epochs"
    if se in h:
        rec["stimulation_epochs"] = {c: _get(h, f"{se}/{c}") for c in h[se].keys()
                                     if c not in ("group", "group_index")}
    return rec


def main():
    assets = fly_nwb.list_assets(DANDISET, VERSION)
    nwbs = sorted([(p, s, i) for p, s, i in assets if p.endswith(".nwb")])
    tifs = sorted([(p, s, i) for p, s, i in assets if p.endswith(".tif")])
    out = {"dandiset": DANDISET, "version": VERSION,
           "n_assets": len(assets), "n_nwb": len(nwbs), "n_tif": len(tifs),
           "total_bytes": sum(s for _, s, _ in assets),
           "tif_assets": [{"path": p, "size_mb": round(s / 1e6, 1)} for p, s, _ in tifs],
           "nwb": []}
    total_reqs = 0
    for p, s, aid in nwbs:
        url = fly_nwb.s3_url(aid, DANDISET, VERSION)
        h, f = fly_nwb.open_nwb(url)
        rec = characterize(h)
        rec["path"] = p
        rec["size_mb"] = round(s / 1e6, 1)
        rec["asset_id"] = aid
        rec["http_requests"] = f.nreq
        total_reqs += f.nreq
        out["nwb"].append(rec)
        print(f"[ok] {p.split('/')[-1]:65s} req={f.nreq}")
    out["total_http_requests"] = total_reqs
    dest = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory_001850.json")
    with open(dest, "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    print(f"\nwrote {dest}  (total HTTP range requests: {total_reqs}; no bulk download)")


if __name__ == "__main__":
    main()
