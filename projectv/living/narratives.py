"""Narratives (OpenNeuro ds002345) access + loaders — time-series fMRI (OBRI PRD v1.7 G6/D).

Narratives is a large naturalistic-listening fMRI dataset (Nastase et al., 2021),
**CC0** on OpenNeuro, with continuous BOLD time-series (unlike NSD's trial betas). OBRI
uses a BOUNDED subset to give the generative simulator a TEMPORAL held-out test, which
scalar NSD betas cannot provide (see docs/research/GENERATIVE_FIT_RESULTS.md).

Acquisition discipline (PRD §7.4/§14): CC0 verified; minimum subset (one short story,
a few subjects); resumable; provenance recorded in data-manifests/. Nothing bulk-archived.

Default subset: story "pieman" (short; 13 s music + 422 s story), subjects sub-001..003,
all available runs, plus the stimulus audio and participants.tsv. ~315 MB.
"""
from __future__ import annotations

import os
import re
import urllib.request

import numpy as np

S3 = "https://s3.amazonaws.com/openneuro.org"
DS = "ds002345"
_UA = {"User-Agent": "obri/0.1 (Narratives; CC0)"}


def _get(url: str, timeout: int = 60) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=dict(_UA)),
                                  timeout=timeout).read()


def list_keys(prefix: str, max_keys: int = 400):
    """S3 REST listing (public CC0 bucket) -> [(key, size_bytes), ...]."""
    url = f"{S3}/openneuro.org?list-type=2&prefix={prefix}&max-keys={max_keys}"
    # note: bucket host is openneuro.org; the REST listing endpoint differs from object GET
    xml = urllib.request.urlopen(
        urllib.request.Request(f"https://s3.amazonaws.com/openneuro.org?list-type=2"
                               f"&prefix={prefix}&max-keys={max_keys}",
                               headers=dict(_UA)), timeout=60).read().decode()
    keys = re.findall(r"<Key>([^<]+)</Key>", xml)
    sizes = [int(s) for s in re.findall(r"<Size>(\d+)</Size>", xml)]
    return list(zip(keys, sizes))


def download(key: str, dest: str, *, verbose: bool = True) -> str:
    """Resumable download of one ds002345 object by key (key relative to ds root)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        if verbose:
            print(f"  [skip] {os.path.basename(dest)}")
        return dest
    tmp = dest + ".part"
    resume = os.path.getsize(tmp) if os.path.exists(tmp) else 0
    url = f"{S3}/{DS}/{key}"
    req = urllib.request.Request(url, headers=dict(_UA))
    if resume:
        req.add_header("Range", f"bytes={resume}-")
    with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "ab" if resume else "wb") as fh:
        while True:
            buf = r.read(1 << 20)
            if not buf:
                break
            fh.write(buf)
    os.rename(tmp, dest)
    if verbose:
        print(f"  [done] {os.path.basename(dest)} ({os.path.getsize(dest)/1e6:.1f} MB)")
    return dest


def load_events(path: str):
    """Parse a BIDS events.tsv -> list of dicts (onset, duration, trial_type, stim_file)."""
    rows = []
    with open(path) as fh:
        header = fh.readline().rstrip("\n").split("\t")
        for line in fh:
            vals = line.rstrip("\n").split("\t")
            rows.append(dict(zip(header, vals)))
    return rows


def load_bold(nii_path: str):
    """Load a 4D BOLD nii.gz -> (voxels x time) float32, plus TR (s) and shape.

    Returns (data_2d, tr_s, vol_shape). No masking here; callers select voxels by
    reliability (repeat correlation) to form a data-driven responsive ROI.
    """
    import nibabel as nib
    img = nib.load(nii_path)
    arr = np.asanyarray(img.dataobj).astype(np.float32)   # (X,Y,Z,T)
    tr = float(img.header.get_zooms()[3]) if img.header.get_zooms()[3] else 1.5
    vol = arr.shape[:3]
    return arr.reshape(-1, arr.shape[3]), tr, vol


DEFAULT_SUBJECTS = ("sub-001", "sub-002", "sub-003")
DEFAULT_STORY = "pieman"


def fetch_subset(root: str, subjects=DEFAULT_SUBJECTS, story=DEFAULT_STORY,
                 verbose: bool = True) -> dict:
    """Download the bounded pieman subset into `root` (e.g. data/raw/narratives).

    Fetches, per subject, every func file whose name contains the story (BOLD+events+json),
    plus the stimulus audio and participants.tsv. Returns a provenance manifest dict.
    """
    manifest = {"dataset": DS, "license": "CC0", "source": f"{S3}/{DS}",
                "story": story, "subjects": list(subjects), "files": []}
    # root metadata
    for key in ("participants.tsv", "dataset_description.json", f"stimuli/{story}_audio.wav"):
        dest = os.path.join(root, key)
        try:
            download(key, dest, verbose=verbose)
            manifest["files"].append({"key": key, "bytes": os.path.getsize(dest)})
        except Exception as e:
            print(f"  [warn] {key}: {e}")
    # per-subject func files for the story
    for sub in subjects:
        for key, size in list_keys(f"{DS}/{sub}/func/"):
            rel = key.split(f"{DS}/")[1]
            if story in rel.lower():
                dest = os.path.join(root, rel)
                try:
                    download(rel, dest, verbose=verbose)
                    manifest["files"].append({"key": rel, "bytes": os.path.getsize(dest)})
                except Exception as e:
                    print(f"  [warn] {rel}: {e}")
    manifest["total_bytes"] = sum(f["bytes"] for f in manifest["files"])
    return manifest


if __name__ == "__main__":
    import json
    import sys
    root = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw", "narratives")
    root = os.path.abspath(root)
    m = fetch_subset(root)
    mdir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "data-manifests"))
    os.makedirs(mdir, exist_ok=True)
    with open(os.path.join(mdir, "narratives_pieman_subset.json"), "w") as fh:
        json.dump(m, fh, indent=2)
    print(f"\nNarratives pieman subset: {len(m['files'])} files, "
          f"{m['total_bytes']/1e6:.1f} MB -> {root}")
    print("status=completed")
