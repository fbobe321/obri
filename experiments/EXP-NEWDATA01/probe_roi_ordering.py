#!/usr/bin/env python3
"""EXP-NEWDATA01 probe: look for a ROI->PB-glomerulus/EB-wedge ORDERING in the public NWB.

Determines whether a per-ROI connectome prediction is possible (ordering present) or
whether we must use the ordering-agnostic metric (SPEC.md step 2). Streams metadata only.
"""
from __future__ import annotations
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from verify_000289 import RangeFile, smallest_asset, resolve_url  # read-only reference


def dump(h, path, depth=0, maxd=6):
    pad = "  " * depth
    try:
        node = h[path]
    except Exception as e:
        return
    if hasattr(node, "keys"):
        attrs = dict(node.attrs) if hasattr(node, "attrs") else {}
        at = {k: (v.decode() if isinstance(v, bytes) else (v.tolist() if hasattr(v, "tolist") else v)) for k, v in attrs.items()}
        print(f"{pad}{path.split('/')[-1]}/  attrs={at}")
        if depth < maxd:
            for k in node.keys():
                dump(h, f"{path}/{k}", depth + 1, maxd)
    else:
        info = f"shape={getattr(node,'shape',None)} dtype={getattr(node,'dtype',None)}"
        val = ""
        try:
            if node.shape == () or (hasattr(node,'shape') and int(np.prod(node.shape)) <= 40):
                v = node[()]
                if isinstance(v, bytes): v = v.decode()
                val = f" = {v}"
        except Exception:
            pass
        print(f"{pad}{path.split('/')[-1]}  {info}{val}")


def main():
    import h5py
    assets_sorted, allassets = smallest_asset()
    a = assets_sorted[0]
    print(f"[probe] {a['path']} ({a['size']/1e9:.2f} GB)")
    f = RangeFile(resolve_url(a["asset_id"]))
    h = h5py.File(f, "r")

    print("\n=== processing/ophys (segmentation + fluorescence) ===")
    dump(h, "processing/ophys", maxd=7)

    print("\n=== PlaneSegmentation columns (ROI table) ===")
    ps_candidates = []
    def find_ps(name, obj):
        if "PlaneSegmentation" in name:
            ps_candidates.append(name)
    h.visititems(find_ps)
    for ps in sorted(set(p.rsplit("/PlaneSegmentation",1)[0]+"/PlaneSegmentation" for p in ps_candidates)):
        print(f"  {ps}:")
        try:
            g = h[ps]
            for k in g.keys():
                nd = g[k]
                if hasattr(nd, "shape"):
                    extra=""
                    try:
                        if int(np.prod(nd.shape))<=64:
                            vv=nd[()]
                            extra=f" vals={[x.decode() if isinstance(x,bytes) else x for x in np.ravel(vv)][:40]}"
                    except Exception: pass
                    print(f"    col {k}: shape={nd.shape} dtype={nd.dtype}{extra}")
                else:
                    print(f"    grp {k}")
            print(f"    attrs={dict(g.attrs)}")
        except Exception as e:
            print(f"    err {e}")

    print("\n=== RoiResponseSeries group (rois/region, descriptions) ===")
    dump(h, "processing/ophys/Fluorescence/RoiResponseSeries", maxd=4)

    print("\n=== imaging_plane description / grid ===")
    dump(h, "acquisition/TwoPhotonSeries/imaging_plane", maxd=3)

    print("\n=== general / lab_meta / scratch ===")
    for p in ["general", "scratch", "general/devices", "general/subject"]:
        print(f"-- {p}")
        dump(h, p, maxd=3)

    print(f"\n[stream] range requests: {f.nreq}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
