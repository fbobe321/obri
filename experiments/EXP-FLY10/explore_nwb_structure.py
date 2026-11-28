"""EXP-FLY10 step 1 -- Inventory DANDI 001869 NWB structure for a SEGMENTED / higher-SNR
functional representation beyond the raw acquisition voxel stream.

EXP-FLY08d found NO reproducible loom-evoked response in the raw ~1.88 Hz VOXEL stream and
GATED the matched test. Its diagnosis: the authors' ROI-segmented pipeline (not the raw voxel
stream) is likely required. THIS script asks whether the public 001869 release actually carries
such an ROI product -- processing/ophys RoiResponseSeries / Fluorescence / DfOverF,
ImageSegmentation / PlaneSegmentation masks, or any pre-extracted ROI table.

Streamed only (HTTP range requests); metadata/structure only. Writes a JSON inventory.
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "results", "fly")
os.makedirs(RES, exist_ok=True)

from projectv.living import fly_nwb as fn  # noqa: E402

DS_1869 = dict(dandiset="001869", version="draft")
ASSET_226 = "9a58bf7a-65ee-43e0-9ad7-2cc17a22f48e"  # sub-fly-226_ses-20240403-0.nwb (FLY08d session)

# keywords that signal a segmented / ROI functional product
ROI_HINTS = ("roi", "fluorescence", "dfoverf", "dff", "segmentation", "planesegmentation",
             "roiresponse", "ophys", "imagesegmentation", "pixel_mask", "voxel_mask",
             "image_mask", "neuron", "trace", "cell")


def walk(h, max_entries=20000):
    """Walk the HDF5 tree; return list of (path, kind, shape, dtype)."""
    rows = []
    import h5py

    def _v(name, obj):
        if isinstance(obj, h5py.Dataset):
            rows.append((name, "dataset", tuple(obj.shape), str(obj.dtype)))
        else:
            rows.append((name, "group", None, None))
        return None if len(rows) < max_entries else True

    h.visititems(_v)
    return rows


def attrs_of(node):
    out = {}
    for k, v in node.attrs.items():
        try:
            if isinstance(v, bytes):
                v = v.decode()
            elif hasattr(v, "tolist"):
                v = v.tolist()
            out[k] = v
        except Exception:
            out[str(k)] = str(v)
    return out


def inventory_asset(asset_id, label):
    rep = {"asset_id": asset_id, "label": label}
    h, fh = fn.open_nwb(fn.s3_url(asset_id, **DS_1869))
    rep["root_attrs"] = {k: attrs_of(h).get(k) for k in ("nwb_version",)}
    rep["top_level_groups"] = list(h.keys())

    # processing modules (where ophys / ROI products live in NWB)
    proc = {}
    if "processing" in h:
        for mod in h["processing"]:
            node = h["processing"][mod]
            children = list(node.keys()) if hasattr(node, "keys") else []
            proc[mod] = children
    rep["processing_modules"] = proc

    # acquisition contents (series names + shapes)
    acq = {}
    if "acquisition" in h:
        for name in h["acquisition"]:
            node = h["acquisition"][name]
            if hasattr(node, "keys") and "data" in node:
                d = node["data"]
                acq[name] = {"shape": tuple(d.shape), "dtype": str(d.dtype),
                             "neurodata_type": attrs_of(node).get("neurodata_type")}
            else:
                acq[name] = {"neurodata_type": attrs_of(node).get("neurodata_type")}
    rep["acquisition"] = acq

    # full walk, filtered to ROI-relevant paths
    rows = walk(h)
    rep["n_tree_entries"] = len(rows)
    roi_rows = []
    for name, kind, shape, dtype in rows:
        low = name.lower()
        if any(k in low for k in ROI_HINTS):
            roi_rows.append({"path": name, "kind": kind, "shape": shape, "dtype": dtype})
    rep["roi_candidate_paths"] = roi_rows

    # neurodata_type census across all groups (identifies RoiResponseSeries etc. even w/o keyword)
    ndt = {}
    import h5py
    for name, kind, shape, dtype in rows:
        if kind == "group":
            try:
                t = attrs_of(h[name]).get("neurodata_type")
                if t:
                    ndt.setdefault(t, []).append(name)
            except Exception:
                pass
    rep["neurodata_type_census"] = {t: paths[:8] for t, paths in sorted(ndt.items())}
    rep["http_requests"] = int(fh.nreq)
    return rep


def main():
    report = {"experiment": "EXP-FLY10", "dandiset": "001869",
              "question": "does the public release carry an ROI-segmented / higher-SNR functional product?"}

    # list all assets (which sessions carry what)
    assets = fn.list_assets(**DS_1869)
    nwb = [(p, s, i) for p, s, i in assets if p.endswith(".nwb")]
    report["n_assets_total"] = len(assets)
    report["n_nwb_assets"] = len(nwb)
    report["assets"] = [{"path": p, "size_gb": round(s / 1e9, 1), "asset_id": i}
                        for p, s, i in sorted(nwb)]

    # deep-inventory the FLY08d session first
    report["session_226"] = inventory_asset(ASSET_226, "sub-fly-226_ses-20240403-0.nwb")

    out = os.path.join(os.path.dirname(__file__), "nwb_structure_inventory.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2, default=str)
    print(json.dumps({k: v for k, v in report.items() if k != "session_226"}, indent=2, default=str))
    s = report["session_226"]
    print("\n=== session_226 ===")
    print("top_level_groups:", s["top_level_groups"])
    print("processing_modules:", json.dumps(s["processing_modules"], indent=2))
    print("acquisition:", json.dumps(s["acquisition"], indent=2, default=str))
    print("neurodata_type_census:", json.dumps(s["neurodata_type_census"], indent=2, default=str))
    print("roi_candidate_paths (n=%d):" % len(s["roi_candidate_paths"]))
    for r in s["roi_candidate_paths"]:
        print("  ", r["path"], r["kind"], r["shape"], r["dtype"])
    print(f"\n[written] {out}  (http_requests session_226={s['http_requests']})")


if __name__ == "__main__":
    main()
