#!/usr/bin/env python3
"""EXP-LEARN00 bounded NWB structure probe (DANDI 001425 BraiDyn-BC).

ONE bounded read. Opens a single PUBLIC NWB blob over HTTP byte-range using
remfile (chunk-cached) + h5py, and lists the internal HDF5 structure
(names / shapes / dtypes) plus tiny metadata slices (trial-table columns,
a few behavior/lever rows, imaging dataset SHAPES). It NEVER materializes the
multi-GB imaging stack.

Evidence class: data_characterization. No modeling, no biological claim.
Usage: nwb_bounded_probe.py <s3_or_http_url>
"""
import sys, json, remfile, h5py

URL = sys.argv[1]
report = {"url": URL, "root_keys": [], "datasets": [], "trials": {},
          "general": {}, "groups": {}}

rf = remfile.File(URL)
with h5py.File(rf, "r") as h:
    report["root_keys"] = list(h.keys())
    # full dataset inventory (names/shapes/dtypes only -- NO values read)
    def visit(name, obj):
        if isinstance(obj, h5py.Dataset):
            report["datasets"].append(
                {"path": name, "shape": list(obj.shape), "dtype": str(obj.dtype)})
    h.visititems(visit)

    # session-level metadata
    for k in ("session_description", "session_start_time", "identifier"):
        if k in h:
            try:
                v = h[k][()]
                report["general"][k] = v.decode() if hasattr(v, "decode") else str(v)
            except Exception:
                pass
    g = h.get("general")
    if g:
        for k in ("experiment_description", "session_id", "institution", "lab"):
            if k in g:
                try:
                    v = g[k][()]
                    report["general"][k] = v.decode() if hasattr(v, "decode") else str(v)
                except Exception:
                    pass
        subj = g.get("subject")
        if subj:
            for k in subj:
                try:
                    v = subj[k][()]
                    report["general"]["subject/" + k] = v.decode() if hasattr(v, "decode") else str(v)
                except Exception:
                    pass

    # trial / interval tables -> columns + n_rows + tiny peek (first 3 rows)
    iv = h.get("intervals")
    if iv:
        for tname in iv:
            t = iv[tname]
            cols = [c for c in t if isinstance(t[c], h5py.Dataset)]
            n = t["start_time"].shape[0] if "start_time" in t else (
                t[cols[0]].shape[0] if cols else 0)
            entry = {"columns": cols, "n_rows": int(n)}
            for c in ("start_time", "stop_time"):
                if c in t:
                    entry[c + "_first3"] = [float(x) for x in t[c][:3]]
            report["trials"][tname] = entry

    # top-level container listings (behavior / imaging / stimulus module names)
    for grp in ("acquisition", "stimulus", "processing", "analysis"):
        gg = h.get(grp)
        if gg:
            listing = {}
            for k in gg:
                sub = gg[k]
                listing[k] = list(sub.keys()) if isinstance(sub, h5py.Group) else "dataset"
            report["groups"][grp] = listing

print(json.dumps(report, indent=1, default=str))
