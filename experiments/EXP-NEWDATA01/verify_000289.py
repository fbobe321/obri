#!/usr/bin/env python3
"""EXP-NEWDATA01 — retrievability + evoked-signal verification for DANDI 000289.

OBRI PRD v2.2 Program F (data discovery). Verifies, by BOUNDED HTTP range streaming
(nothing downloaded in bulk), that DANDI 000289 ("Two-photon calcium imaging of EPG
cells ... presented with cues of varying reliability"; Basnak et al.) is a publicly
retrievable, SENSORY-EVOKED fly calcium recording with USABLE STIMULUS TIMING and
SEGMENTED IDENTIFIED-CELL responses.

Why this matters: EXP-FLY12/EXP-FLY08c asserted that "no streamable sensory-evoked
whole-brain fly calcium with usable stimulus timing exists" in the public record, so a
held-out biological ACTIVITY prediction for the FLY11/FLY12 sensory-entry program was
"not runnable". 000289 falsifies that premise for the central-complex (visual-cue ->
ER/ring -> EPG ring-attractor) pathway: the cue azimuth is co-recorded at the imaging
rate and the EPG population response is segmented into ROIs.

This script proves (a) retrievability (streams the NWB header in a handful of range
requests) and (b) a real stimulus-locked evoked signal (held-out circular decode of cue
azimuth from the EPG ROI population, vs a shuffled-cue null) -- ordering-independent, so
it does not depend on the (unknown here) PB-glomerulus -> EPG-wedge ROI mapping.

Run:  .venv/bin/python experiments/EXP-NEWDATA01/verify_000289.py
Requires: h5py, numpy (both in .venv). Streams only; writes nothing large.
"""
from __future__ import annotations
import io, json, os, sys, urllib.request
import numpy as np

UA = {"User-Agent": "obri/0.1 (DANDI 000289; CC-BY-4.0; discovery)"}
API = "https://api.dandiarchive.org/api/dandisets/000289/versions/draft"


def _get(url):
    return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60))


class RangeFile(io.RawIOBase):
    """Seekable read-only file over HTTP range requests (presigned S3 GET; no HEAD).

    Mirrors projectv/living/fly_nwb.HTTPRangeFile but gets size from a 1-byte ranged
    GET's Content-Range, because DANDI's presigned S3 URLs reject HEAD (403).
    """

    def __init__(self, url, block=1 << 20):
        self.url = url; self.block = block; self.pos = 0; self.cache = {}; self.nreq = 0
        r = urllib.request.urlopen(
            urllib.request.Request(url, headers={**UA, "Range": "bytes=0-0"}), timeout=60)
        self.size = int(r.headers.get("Content-Range").split("/")[1])

    def readable(self): return True
    def seekable(self): return True
    def seek(self, o, w=0):
        self.pos = o if w == 0 else (self.pos + o if w == 1 else self.size + o); return self.pos
    def tell(self): return self.pos
    def readinto(self, b):
        out = self.read(len(b)); b[:len(out)] = out; return len(out)

    def _fetch(self, bi):
        if bi in self.cache: return self.cache[bi]
        a = bi * self.block; b = min(a + self.block, self.size) - 1
        d = urllib.request.urlopen(
            urllib.request.Request(self.url, headers={**UA, "Range": f"bytes={a}-{b}"}),
            timeout=90).read()
        self.nreq += 1
        if len(self.cache) > 512: self.cache.clear()
        self.cache[bi] = d; return d

    def read(self, n=-1):
        if n < 0: n = self.size - self.pos
        n = min(n, self.size - self.pos); res = bytearray(); p = self.pos
        while len(res) < n:
            bi = p // self.block; off = p % self.block; d = self._fetch(bi)
            take = d[off:off + (n - len(res))]
            if not take: break
            res += take; p += len(take)
        self.pos = p; return bytes(res)


def smallest_asset():
    assets, page = [], 1
    while True:
        a = _get(f"{API}/assets/?page_size=100&page={page}")
        assets += a["results"]
        if not a.get("next"): break
        page += 1
    return sorted(assets, key=lambda r: r["size"]), assets


def resolve_url(asset_id):
    url = f"{API}/assets/{asset_id}/download/"
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).geturl()


def main():
    import h5py
    assets_sorted, allassets = smallest_asset()
    n_sub = len({p.split("/")[0] for p in (r["path"] for r in allassets)})
    sizes = sorted(r["size"] / 1e9 for r in allassets)
    print(f"[inventory] {len(allassets)} assets, {n_sub} subjects (flies); "
          f"file size GB min/med/max = {sizes[0]:.2f}/{sizes[len(sizes)//2]:.2f}/{sizes[-1]:.2f}")

    a = assets_sorted[0]
    print(f"[probe] smallest asset: {a['path']} ({a['size']/1e9:.2f} GB)")
    url = resolve_url(a["asset_id"])
    f = RangeFile(url)
    h = h5py.File(f, "r")

    ip = h["acquisition/TwoPhotonSeries/imaging_plane"]
    print(f"[header] indicator={ip['indicator'][()]!r} location={ip['location'][()]!r} "
          f"rate={float(ip['imaging_rate'][()])} Hz  "
          f"session={h['session_description'][()]!r}")
    roi = h["processing/ophys/Fluorescence/RoiResponseSeries/data"][:].astype(float)
    cue = h["processing/behavior/Position/SpatialSeries/data"][:].astype(float)
    print(f"[header] segmented ROIs: RoiResponseSeries {roi.shape}; cue (azimuth, rad) {cue.shape} "
          f"range [{np.nanmin(cue):.2f},{np.nanmax(cue):.2f}]")

    # Ordering-independent evoked-signal proof: held-out circular decode of cue from ROIs.
    m = np.all(np.isfinite(roi), 1) & np.isfinite(cue)
    roi, cue = roi[m], cue[m]
    X = (roi - roi.mean(0)) / (roi.std(0) + 1e-9)
    X = np.column_stack([X, np.ones(len(X))])
    Y = np.column_stack([np.sin(cue), np.cos(cue)])
    idx = np.arange(len(X)); rng = np.random.default_rng(0); rng.shuffle(idx)
    tr, te = idx[:len(X) // 2], idx[len(X) // 2:]
    beta, *_ = np.linalg.lstsq(X[tr], Y[tr], rcond=None)
    pred = X[te] @ beta
    predang = np.arctan2(pred[:, 0], pred[:, 1])
    err = np.angle(np.exp(1j * (predang - cue[te])))
    mae = float(np.mean(np.abs(err)) * 180 / np.pi)
    cs = cue[te].copy(); rng.shuffle(cs)
    nmae = float(np.mean(np.abs(np.angle(np.exp(1j * (predang - cs))))) * 180 / np.pi)
    print(f"[evoked] held-out circular decode of cue azimuth from EPG ROIs: "
          f"MAE {mae:.0f} deg  vs shuffled-cue null {nmae:.0f} deg  (chance ~90 deg)")
    print(f"[stream] total range requests: {f.nreq} (nothing downloaded in bulk)")
    verdict = "PASS: retrievable + stimulus-locked evoked signal present" if mae < nmae - 10 \
        else "WEAK: signal not clearly above null in this session"
    print(f"[verdict] {verdict}")
    sys.stdout.flush()
    os._exit(0)  # avoid h5py teardown segfault over the custom range file


if __name__ == "__main__":
    main()
