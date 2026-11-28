"""Streaming loader for DANDI fly calcium-imaging NWB files (OBRI PRD v2.0, EXP-FLY05/06).

DANDI 000727 ("Mapping the Neural Dynamics of Locomotion across the Drosophila Brain") stores
each fly as a ~67 GB NWB (volumetric two-photon GCaMP6f + FicTrac walking behavior). That is
far beyond local disk headroom, so this module reads HDF5 metadata and BOUNDED slices directly
over S3 via HTTP range requests (no aiohttp/s3fs needed) — nothing large is downloaded.

Honesty (PRD §4.4, §7): the imaging is volumetric VOXEL data (~2.5x2.7x5 um), NOT segmented
single neurons, and comes from a DIFFERENT fly than the FlyWire connectome. Connectome<->function
correspondence is therefore R1-R2 (regional/neuropil) at best — never R4 (same individual).
Use population/regional comparisons and quantify inter-individual uncertainty.
"""
from __future__ import annotations

import io
import json
import urllib.request

import numpy as np

_UA = {"User-Agent": "obri/0.1 (DANDI 000727; CC-BY)"}
DANDI_API = "https://api.dandiarchive.org/api/dandisets"


class HTTPRangeFile(io.RawIOBase):
    """Seekable read-only file over HTTP(S) range requests with block caching (for h5py)."""

    def __init__(self, url, block=1 << 20):
        self.url = url; self.block = block; self.pos = 0; self.cache = {}; self.nreq = 0
        head = urllib.request.Request(url, method="HEAD", headers=dict(_UA))
        self.size = int(urllib.request.urlopen(head, timeout=30).headers["Content-Length"])

    def _fetch(self, bi):
        if bi in self.cache:
            return self.cache[bi]
        a = bi * self.block; b = min(a + self.block, self.size) - 1
        req = urllib.request.Request(self.url, headers={**_UA, "Range": f"bytes={a}-{b}"})
        data = urllib.request.urlopen(req, timeout=60).read(); self.nreq += 1
        if len(self.cache) > 512:
            self.cache.clear()
        self.cache[bi] = data
        return data

    def readable(self): return True
    def seekable(self): return True

    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else (self.pos + off if whence == 1 else self.size + off)
        return self.pos

    def tell(self): return self.pos

    def readinto(self, b):
        out = self.read(len(b)); b[:len(out)] = out; return len(out)

    def read(self, n=-1):
        if n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos); res = bytearray(); p = self.pos
        while len(res) < n:
            bi = p // self.block; off = p % self.block; chunk = self._fetch(bi)[off:]
            take = chunk[:n - len(res)]; res += take; p += len(take)
            if not take:
                break
        self.pos = p
        return bytes(res)


def _gj(url, timeout=30):
    return json.loads(urllib.request.urlopen(urllib.request.Request(url, headers=dict(_UA)),
                                             timeout=timeout).read())


def list_assets(dandiset="000727", version="draft"):
    """Return [(path, size_bytes, asset_id), ...] for a dandiset (metadata only)."""
    d = _gj(f"{DANDI_API}/{dandiset}/versions/{version}/assets/?page_size=100")
    return [(a["path"], a["size"], a["asset_id"]) for a in d["results"]]


def s3_url(asset_id, dandiset="000727", version="draft"):
    meta = _gj(f"{DANDI_API}/{dandiset}/versions/{version}/assets/{asset_id}/")
    for u in meta.get("contentUrl", []):
        if "s3.amazonaws.com" in u:
            return u
    return meta["contentUrl"][0]


def open_nwb(url):
    """Open a remote NWB over HTTP range requests -> (h5py.File, HTTPRangeFile)."""
    import h5py
    f = HTTPRangeFile(url)
    return h5py.File(f, "r"), f


def inventory(h) -> dict:
    """Summarize a fly NWB: functional/anatomical imaging shapes, indicator, rate, voxel size,
    behavior streams. Reads metadata only."""
    inv = {"identifier": _try(h, "identifier"),
           "session_description": _try(h, "session_description"),
           "imaging": {}, "behavior": {}}
    acq = h.get("acquisition", {})
    for name in acq:
        node = acq[name]
        if hasattr(node, "keys") and "data" in node:
            d = node["data"]
            rec = {"shape": tuple(d.shape), "dtype": str(d.dtype)}
            ip = node.get("imaging_plane")
            if ip is not None:
                for k in ("imaging_rate", "indicator", "location", "excitation_lambda"):
                    if k in ip:
                        rec[k] = _val(ip[k])
                if "grid_spacing" in ip:
                    rec["grid_spacing_m"] = ip["grid_spacing"][()].tolist()
            if "field_of_view" in node:
                rec["field_of_view_m"] = node["field_of_view"][()].tolist()
            inv["imaging"][name] = rec
    beh = h.get("processing", {}).get("behavior", {}) if "processing" in h else {}
    for grp in beh:
        node = beh[grp]
        if hasattr(node, "keys"):
            for s in node:
                sd = node[s]
                if hasattr(sd, "keys") and "data" in sd:
                    inv["behavior"][f"{grp}/{s}"] = tuple(sd[s].shape) if False else tuple(sd["data"].shape)
    return inv


def read_functional_slice(h, series="TwoPhotonSeriesFunctionalGreen",
                          t=slice(0, 16), spatial_stride=4):
    """Bounded read of a functional calcium volume slice (streamed). Returns (T, X', Y', Z')."""
    d = h[f"acquisition/{series}/data"]
    return d[t, ::spatial_stride, ::spatial_stride, ::max(1, spatial_stride // 2)]


def _try(h, k):
    try:
        v = h[k][()]
        return v.decode() if isinstance(v, bytes) else v
    except Exception:
        return None


def _val(node):
    v = node[()]
    return v.decode() if isinstance(v, bytes) else (v.tolist() if hasattr(v, "tolist") else v)


if __name__ == "__main__":
    assets = [(p, s, i) for p, s, i in list_assets() if p.endswith(".nwb")]
    assets.sort(key=lambda a: a[1])
    path, size, aid = assets[0]
    print(f"smallest NWB: {path} ({size/1e9:.1f} GB)")
    h, f = open_nwb(s3_url(aid))
    inv = inventory(h)
    print(json.dumps(inv, indent=2, default=str))
    print(f"[http requests: {f.nreq}]")
