#!/usr/bin/env python3
"""Stream ONLY the processed ROI + cue series for the selected flies (bounded; no movie).

Caches to /tmp/newdata01_cache.npz (NOT committed; raw stays off-repo). Reads two small
HDF5 datasets per session via HTTP range requests.
"""
from __future__ import annotations
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from verify_000289 import RangeFile, resolve_url


def stream_one(asset_id):
    import h5py
    f = RangeFile(resolve_url(asset_id))
    h = h5py.File(f, "r")
    roi = h["processing/ophys/Fluorescence/RoiResponseSeries/data"][:].astype(float)
    cue = h["processing/behavior/Position/SpatialSeries/data"][:].astype(float)
    nreq = f.nreq
    return roi, cue, nreq


def main():
    picks = json.load(open("/tmp/picks.json"))
    out = {}
    for i, p in enumerate(picks):
        try:
            roi, cue, nreq = stream_one(p["asset_id"])
            out[p["sub"]] = {"roi": roi, "cue": cue}
            print(f"[{i+1}/{len(picks)}] {p['sub']} roi{roi.shape} cue{cue.shape} "
                  f"cue[{np.nanmin(cue):.2f},{np.nanmax(cue):.2f}] ({nreq} reqs)")
        except Exception as e:
            print(f"[{i+1}/{len(picks)}] {p['sub']} FAILED: {e}")
        sys.stdout.flush()
    # save
    np.savez("/tmp/newdata01_cache.npz",
             **{f"{s}__roi": d["roi"] for s, d in out.items()},
             **{f"{s}__cue": d["cue"] for s, d in out.items()})
    print(f"[cache] saved {len(out)} flies to /tmp/newdata01_cache.npz")
    os._exit(0)


if __name__ == "__main__":
    main()
