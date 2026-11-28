"""EXP-FLY10 step 1b -- Scan ALL 10 DANDI 001869 sessions for any segmented/ROI functional
product, and dump the full group/dataset contents of processing/ analysis/ stimulus/ for the
FLY08d session. Metadata only, streamed."""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.living import fly_nwb as fn  # noqa: E402

DS = dict(dandiset="001869", version="draft")
ROI_TYPES = {"RoiResponseSeries", "Fluorescence", "DfOverF", "ImageSegmentation",
             "PlaneSegmentation", "OnePhotonSeries"}


def attrs(node):
    out = {}
    for k, v in node.attrs.items():
        try:
            out[k] = v.decode() if isinstance(v, bytes) else (v.tolist() if hasattr(v, "tolist") else v)
        except Exception:
            out[str(k)] = str(v)
    return out


def dump_group(h, path):
    """Return nested dict of a group's children (name -> type/shape)."""
    if path not in h:
        return "<absent>"
    node = h[path]
    if not hasattr(node, "keys"):
        return {"dataset_shape": tuple(node.shape), "dtype": str(node.dtype)}
    out = {}
    import h5py
    for k in node.keys():
        child = node[k]
        if isinstance(child, h5py.Dataset):
            out[k] = {"dataset": tuple(child.shape), "dtype": str(child.dtype)}
        else:
            out[k] = {"group_neurodata_type": attrs(child).get("neurodata_type"),
                      "children": list(child.keys())}
    return out


def census_roi_types(h):
    hits = []
    import h5py

    def _v(name, obj):
        if not isinstance(obj, h5py.Dataset):
            t = attrs(obj).get("neurodata_type")
            if t in ROI_TYPES:
                hits.append({"path": name, "type": t, "children": list(obj.keys())})
        return None

    h.visititems(_v)
    return hits


def main():
    assets = [(p, s, i) for p, s, i in fn.list_assets(**DS) if p.endswith(".nwb")]
    assets.sort()
    report = {"experiment": "EXP-FLY10", "scan": "all 10 sessions for ROI/segmented products"}
    per = []
    for p, s, aid in assets:
        row = {"path": p, "asset_id": aid}
        try:
            h, fh = fn.open_nwb(fn.s3_url(aid, **DS))
            row["top_level_groups"] = list(h.keys())
            row["processing_children"] = list(h["processing"].keys()) if "processing" in h else "<no processing>"
            row["analysis_children"] = list(h["analysis"].keys()) if "analysis" in h else "<no analysis>"
            row["stimulus_children"] = list(h["stimulus"].keys()) if "stimulus" in h else "<no stimulus>"
            row["roi_type_hits"] = census_roi_types(h)
            row["http_requests"] = int(fh.nreq)
        except Exception as e:
            row["error"] = repr(e)
        per.append(row)
        print(json.dumps(row, indent=2, default=str))
    report["sessions"] = per

    # deep dump of the three non-acquisition containers for the FLY08d session
    aid226 = "9a58bf7a-65ee-43e0-9ad7-2cc17a22f48e"
    h, fh = fn.open_nwb(fn.s3_url(aid226, **DS))
    deep = {}
    for g in ("processing", "analysis", "stimulus", "general"):
        deep[g] = dump_group(h, g)
    report["session_226_deep"] = deep
    print("\n=== session_226 deep (processing/analysis/stimulus/general) ===")
    print(json.dumps(deep, indent=2, default=str))

    out = os.path.join(os.path.dirname(__file__), "all_sessions_scan.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2, default=str)
    print(f"\n[written] {out}")


if __name__ == "__main__":
    main()
