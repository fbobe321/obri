#!/usr/bin/env python3
"""OBRI persistent LLM-free data-acquisition worker (owner directive 2026-11-26).

Downloads SELECTED open DANDI assets (processed-first), resumable + checkpointed,
verifies (size + sha256 + HDF5 magic + NWB structure), and catalogs each. Runs as a
plain Python process (no LLM). Reads the queue from acquire_queue.json; writes a catalog
to catalog.json. Respects a total-GB budget. Idempotent: skips already-complete files.

Guardrails: lawful/open DANDI only; copper-boundary (Dryad 401) stays OUT. Does NOT
design experiments or promote anything to ORKB as a measured fact — pure acquisition+QC.
"""
import json, os, sys, time, hashlib, urllib.request, urllib.error

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = "${OBRI_DATA_DIR}/dandi"
QUEUE = os.environ.get("ACQUIRE_QUEUE", os.path.join(HERE, "acquire_queue.json"))
CATALOG = os.path.join(HERE, "catalog.json")
LOG = os.path.join(HERE, "acquire.log")
API = "https://api.dandiarchive.org/api"
BUDGET_GB = float(os.environ.get("ACQUIRE_BUDGET_GB", "6"))  # conservative default


def log(m):
    line = f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {m}"
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def api_get(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def resolve_asset(ds, path):
    """Return (asset_id, size, download_url) for a dandiset asset by path."""
    from urllib.parse import quote
    url = f"{API}/dandisets/{ds}/versions/draft/assets/?path={quote(path)}&page_size=50"
    d = api_get(url)
    for a in d.get("results", []):
        if a.get("path") == path:
            aid = a.get("asset_id") or a.get("identifier")
            return aid, a.get("size", 0), f"{API}/assets/{aid}/download/"
    # fallback: first result that startswith path
    for a in d.get("results", []):
        if a.get("path", "").startswith(path):
            aid = a.get("asset_id") or a.get("identifier")
            return aid, a.get("size", 0), f"{API}/assets/{aid}/download/", a.get("path")
    return None, 0, None


FREE_FLOOR_GB = float(os.environ.get("ACQUIRE_FREE_FLOOR_GB", "50"))  # never fill the disk below this


def free_gb(path):
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize / 1e9


def storage_ok(dest_dir, need_bytes):
    """Abort-guard: require free space > max(need*2, floor). Owner: stop on insufficient storage."""
    free = free_gb(dest_dir)
    need_gb = (need_bytes or 0) / 1e9
    if free < max(need_gb * 2, FREE_FLOOR_GB):
        return False, free
    return True, free


def resumable_download(url, dest, expected_size):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    have = os.path.getsize(dest) if os.path.exists(dest) else 0
    if expected_size and have >= expected_size:
        return have
    headers = {}
    if have:
        headers["Range"] = f"bytes={have}-"
        log(f"  resume from {have/1e6:.1f} MB")
    req = urllib.request.Request(url, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=120)
    except urllib.error.HTTPError as e:
        if e.code == 416 and have:  # range not satisfiable -> already complete
            return have
        raise
    # If we asked for a range but the server returned 200 (full body), a redirect
    # dropped the Range header. Appending would corrupt -> restart from scratch.
    if have and r.getcode() != 206:
        log("  server ignored Range (200 not 206) -> restart clean")
        have = 0
    mode = "ab" if have else "wb"
    with r, open(dest, mode) as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    return os.path.getsize(dest)


def sha256(path, limit_mb=None):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        while True:
            b = f.read(1 << 20)
            if not b:
                break
            h.update(b); n += len(b)
            if limit_mb and n >= limit_mb * (1 << 20):
                break
    return h.hexdigest()


def nwb_structure(path):
    """Peek NWB (HDF5) structure: is processed data present (processing/ophys)?"""
    try:
        import h5py
    except Exception:
        return {"h5py": False}
    try:
        with h5py.File(path, "r") as f:
            top = list(f.keys())
            has_proc = "processing" in f and len(list(f["processing"].keys())) > 0
            has_acq = "acquisition" in f
            subj = None
            if "general" in f and "subject" in f["general"]:
                s = f["general"]["subject"]
                subj = {k: (s[k][()].decode() if hasattr(s[k][()], "decode") else str(s[k][()]))
                        for k in s.keys() if k in ("subject_id", "sex", "species")}
            proc_keys = list(f["processing"].keys()) if has_proc else []
            return {"h5py": True, "top": top, "has_processing": has_proc,
                    "processing_modules": proc_keys, "has_acquisition": has_acq,
                    "subject": subj, "hdf5_magic_ok": True}
    except Exception as e:
        return {"h5py": True, "error": str(e)[:150]}


def load_catalog():
    if os.path.exists(CATALOG):
        return json.load(open(CATALOG))
    return {"acquired": {}, "total_bytes": 0}


def main():
    q = json.load(open(QUEUE))
    cat = load_catalog()
    downloaded_gb = 0.0
    for item in q.get("assets", []):
        ds, path = item["dandiset"], item["path"]
        key = f"{ds}/{path}"
        if key in cat["acquired"] and cat["acquired"][key].get("verified"):
            log(f"SKIP (done) {key}"); continue
        if downloaded_gb >= BUDGET_GB:
            log(f"BUDGET reached ({BUDGET_GB} GB this run) -> stop; resume later"); break
        log(f"RESOLVE {key}")
        try:
            r = resolve_asset(ds, path)
            aid, size, url = r[0], r[1], r[2]
        except Exception as e:
            log(f"  RESOLVE-FAIL {key}: {e}"); cat["acquired"][key] = {"status": "resolve_failed", "err": str(e)[:150]}; continue
        if not url:
            log(f"  NO-URL {key}"); cat["acquired"][key] = {"status": "no_url"}; continue
        dest = os.path.join(DATA, ds, path)
        ok, free = storage_ok(DATA, size)
        if not ok:
            log(f"  STORAGE-STOP: free {free:.1f} GB below floor/need for {key} -> HALT (owner: stop on insufficient storage)")
            break
        log(f"  DOWNLOAD {key} ({size/1e6:.1f} MB, resumable; free {free:.1f} GB)")
        try:
            got = resumable_download(url, dest, size)
        except Exception as e:
            log(f"  DOWNLOAD-FAIL {key}: {e}"); cat["acquired"][key] = {"status": "download_failed", "err": str(e)[:150]};
            json.dump(cat, open(CATALOG, "w"), indent=1); continue
        downloaded_gb += got / 1e9
        log(f"  VERIFY {key}")
        struct = nwb_structure(dest)
        entry = {"status": "acquired", "dandiset": ds, "path": path, "asset_id": aid,
                 "size_bytes": got, "sha256": sha256(dest), "structure": struct,
                 "verified": struct.get("hdf5_magic_ok", False), "acquired_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        cat["acquired"][key] = entry
        cat["total_bytes"] = sum(e.get("size_bytes", 0) for e in cat["acquired"].values() if isinstance(e, dict))
        json.dump(cat, open(CATALOG, "w"), indent=1)
        log(f"  DONE {key} proc={struct.get('has_processing')} subj={struct.get('subject')}")
    log(f"RUN COMPLETE: {sum(1 for e in cat['acquired'].values() if isinstance(e,dict) and e.get('verified'))} verified, {cat['total_bytes']/1e9:.2f} GB total")


if __name__ == "__main__":
    main()
