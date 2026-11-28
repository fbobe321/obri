"""DANDI Archive access (FR-D01, FR-D08).

Dependency-free (urllib) client for listing and downloading DANDI assets, with
resume support, size/integrity checks, and provenance capture. We avoid the
`dandi` CLI (heavy) and talk to the public REST API directly.

Download URL pattern (follows a redirect to S3):
    {API}/dandisets/{ds}/versions/{ver}/assets/{asset_id}/download/
"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request

API = "https://api.dandiarchive.org/api"
_HEADERS = {"User-Agent": "projectv/0.1 (whole-brain-emulation research)"}


def _get(url: str, timeout: int = 90) -> dict:
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as fh:
        return json.load(fh)


def version_info(dandiset: str, version: str) -> dict:
    return _get(f"{API}/dandisets/{dandiset}/versions/{version}/info/")


def list_assets(dandiset: str, version: str) -> list[dict]:
    """All assets (path, size, asset_id) for a dandiset version."""
    url = (f"{API}/dandisets/{dandiset}/versions/{version}/assets/?page_size=1000")
    out: list[dict] = []
    while url:
        d = _get(url)
        for a in d["results"]:
            out.append({"path": a["path"], "size": a.get("size", 0),
                        "asset_id": a["asset_id"]})
        url = d.get("next")
    return out


def asset_download_url(dandiset: str, version: str, asset_id: str) -> str:
    return (f"{API}/dandisets/{dandiset}/versions/{version}/assets/"
            f"{asset_id}/download/")


def download_asset(dandiset: str, version: str, asset: dict, dest_dir: str,
                   *, chunk: int = 1 << 20, verbose: bool = True) -> str:
    """Download one asset to dest_dir/<basename>, resuming if partial.

    Verifies the final size against the manifest size. Returns the local path.
    """
    os.makedirs(dest_dir, exist_ok=True)
    fname = os.path.basename(asset["path"])
    dest = os.path.join(dest_dir, fname)
    expected = asset.get("size", 0)

    if os.path.exists(dest) and expected and os.path.getsize(dest) == expected:
        if verbose:
            print(f"  [skip] {fname} already complete ({expected/1e6:.1f} MB)")
        return dest

    url = asset_download_url(dandiset, version, asset["asset_id"])
    resume_from = os.path.getsize(dest) if os.path.exists(dest) else 0
    req = urllib.request.Request(url, headers=dict(_HEADERS))
    mode = "wb"
    if resume_from and expected and resume_from < expected:
        req.add_header("Range", f"bytes={resume_from}-")
        mode = "ab"
        if verbose:
            print(f"  [resume] {fname} from {resume_from/1e6:.1f} MB")

    with urllib.request.urlopen(req, timeout=300) as resp, open(dest, mode) as out:
        got = resume_from
        while True:
            buf = resp.read(chunk)
            if not buf:
                break
            out.write(buf)
            got += len(buf)
    final = os.path.getsize(dest)
    if expected and final != expected:
        raise IOError(f"{fname}: size mismatch (got {final}, expected {expected})")
    if verbose:
        print(f"  [done] {fname} ({final/1e6:.1f} MB)")
    return dest
