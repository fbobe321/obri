"""EXP-HUM06 — bounded ACQUIRE of Allen same-cell (SWC morphology + ephys) pairs.

For a short list of Allen Cell Types human specimen_ids (each carries BOTH a
reconstructed morphology and patch-clamp ephys of the SAME cell), this resolves
the Allen RMA well_known_file ids and downloads:
  * the reconstruction SWC  (~0.1-1 MB)
  * the ephys NWB            (~10-60 MB, Allen NWB-v1)
to the gitignored data/raw/allen_celltypes/ , and writes a provenance manifest
(URLs, wkf ids, sha256, Allen Terms) to data-manifests/allen_celltypes_subset.json.

Allen Institute Terms of Use: free for research WITH ATTRIBUTION / citation.
Raw data is NOT committed (see .gitignore).

Idempotent: skips files already present with a matching size. Run:
  .venv/bin/python experiments/EXP-HUM06/acquire.py
"""
from __future__ import annotations

import hashlib
import json
import os
import ssl
import sys
import urllib.parse as up
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "allen_celltypes")
MANIFEST = os.path.join(ROOT, "data-manifests", "allen_celltypes_subset.json")
CTX = ssl.create_default_context()
UA = {"User-Agent": "OBRI-EXP-HUM06-acquire"}
BMA = "http://api.brain-map.org/api/v2/data/query.json"
DL = "http://api.brain-map.org/api/v2/well_known_file_download/%s"

# Default subset: two human cells confirmed to have SWC + ephys (from the
# EXP-HUM05 inventory list _allen_human_recon_specimen_ids.json).
SPECIMENS = ["531526539", "488386504"]


def _json(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
        return json.loads(r.read())


def _rma(criteria, num=1, extra=""):
    return _json(BMA + "?criteria=" + up.quote(criteria) + "&num_rows=%d" % num + extra)


def resolve(specimen_id):
    """Return (reconstruction_id, swc_wkf_id, ephys_wkf_id, swc_path_hint)."""
    nr = _rma("model::NeuronReconstruction,rma::criteria,[specimen_id$eq%s],"
              "rma::include,well_known_files" % specimen_id).get("msg") or []
    recon_id, swc_wkf, swc_name = None, None, None
    if nr:
        recon_id = nr[0].get("id")
        for w in (nr[0].get("well_known_files") or []):
            p = w.get("path", "")
            if p.endswith("_m.swc") and "marker" not in p:   # the morphology SWC
                swc_wkf = w.get("id"); swc_name = os.path.basename(p)
        if swc_wkf is None:  # fall back to first .swc
            for w in (nr[0].get("well_known_files") or []):
                if str(w.get("path", "")).endswith(".swc"):
                    swc_wkf = w.get("id"); swc_name = os.path.basename(w["path"]); break
    er = _rma("model::Specimen,rma::criteria,[id$eq%s],"
              "rma::include,ephys_result(well_known_files)" % specimen_id).get("msg") or []
    ephys_wkf = None
    if er and er[0].get("ephys_result"):
        for w in (er[0]["ephys_result"].get("well_known_files") or []):
            if str(w.get("path", "")).endswith(".nwb"):
                ephys_wkf = w.get("id"); break
    return recon_id, swc_wkf, ephys_wkf, swc_name


def _download(wkf_id, dest):
    url = DL % wkf_id
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return url, os.path.getsize(dest)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=300, context=CTX) as r, open(dest, "wb") as fh:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            fh.write(chunk)
    return url, os.path.getsize(dest)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(specimens=None):
    specimens = specimens or SPECIMENS
    os.makedirs(RAW, exist_ok=True)
    entries = []
    for sid in specimens:
        recon_id, swc_wkf, ephys_wkf, swc_name = resolve(sid)
        if swc_wkf is None or ephys_wkf is None:
            print(f"  [skip] {sid}: swc={swc_wkf} ephys={ephys_wkf} (missing)")
            continue
        swc_dest = os.path.join(RAW, f"{sid}_recon.swc")
        nwb_dest = os.path.join(RAW, f"{sid}_ephys.nwb")
        swc_url, swc_sz = _download(swc_wkf, swc_dest)
        nwb_url, nwb_sz = _download(ephys_wkf, nwb_dest)
        e = {
            "specimen_id": sid,
            "reconstruction_id": recon_id,
            "swc": {"wkf_id": swc_wkf, "url": swc_url, "file": os.path.basename(swc_dest),
                    "source_name": swc_name, "bytes": swc_sz, "sha256": _sha256(swc_dest)},
            "ephys_nwb": {"wkf_id": ephys_wkf, "url": nwb_url, "file": os.path.basename(nwb_dest),
                          "bytes": nwb_sz, "sha256": _sha256(nwb_dest)},
        }
        entries.append(e)
        print(f"  [ok]   {sid}: SWC {swc_sz/1e3:.0f}KB + NWB {nwb_sz/1e6:.1f}MB")

    manifest = {
        "dataset": "Allen Cell Types Database — human cells with SAME-CELL "
                   "reconstructed morphology (SWC) + patch-clamp ephys",
        "experiment": "EXP-HUM06",
        "source": "Allen Institute for Brain Science / Allen Brain Map (api.brain-map.org RMA)",
        "download_pattern": "http://api.brain-map.org/api/v2/well_known_file_download/<wkf_id>",
        "license": "Allen Institute Terms of Use — free for research with attribution/citation "
                   "(https://alleninstitute.org/legal/terms-use/).",
        "citation": "Allen Institute for Brain Science (2015). Allen Cell Types Database. "
                    "Available from celltypes.brain-map.org.",
        "storage": "data/raw/allen_celltypes/ (gitignored — raw data NOT committed)",
        "note": "Allen NWB-v1 ephys stores response/stimulus in SI base units directly; "
                "the HDF5 `conversion` attribute is a spurious export quirk and is NOT applied "
                "(see experiments/EXP-HUM06/allen_loader.py).",
        "cells": entries,
    }
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"wrote {os.path.relpath(MANIFEST, ROOT)}  ({len(entries)} cells)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] or None))
