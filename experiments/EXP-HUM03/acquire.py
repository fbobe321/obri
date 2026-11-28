"""EXP-HUM03 — bounded, resumable acquisition of the DANDI 001336 organoid dose-response subset.

DANDI 001336 "Neuromodulation in neural organoids with shell MEAs" (human brain organoid, CC-BY),
version 0.250911.2228. Subject BO2, session W1Stim-111723 — a clean electrical-stimulation
DOSE-RESPONSE series at 5/10/20/30/40/50/60 uA (233 us pulse).

Each NWB (~0.11-0.13 GB) holds acquisition/ES (recorded response) and acquisition/ES_STIM
(stimulation signal), both shape (~2.6M, 3), float64, sampled at 30 kHz.

Downloads to the GITIGNORED dir data/raw/organoid_001336/ (resumable via HTTP Range),
and writes provenance to data-manifests/organoid_001336_subset.json.

Honesty: this is a human brain ORGANOID recording on a shell multi-electrode array. A recording
electrode is NOT a single neuron; evoked responses are electrode-level population signals.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from projectv.living.fly_nwb import list_assets, s3_url, _UA  # noqa: E402

DANDISET = "001336"
VERSION = "0.250911.2228"
SESSION = "W1Stim-111723"
RAW_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw", "organoid_001336")
MANIFEST = os.path.join(os.path.dirname(__file__), "..", "..", "data-manifests",
                        "organoid_001336_subset.json")

# amplitude (uA) parsed from the filename, e.g. "...-40uA233uS_..."
def _amp_from_path(path: str):
    import re
    m = re.search(r"-(\d+)uA", path)
    return int(m.group(1)) if m else None


def _download_resumable(url: str, dest: str, expected_size: int, retries: int = 5):
    """Download url -> dest with HTTP Range resume. Returns final size on disk."""
    part = dest + ".part"
    for attempt in range(retries):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        if have >= expected_size:
            break
        headers = dict(_UA)
        headers["Range"] = f"bytes={have}-"
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as r, open(part, "ab") as fh:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    fh.write(chunk)
        except Exception as e:  # noqa: BLE001
            print(f"    retry {attempt + 1}/{retries} after error: {e}", flush=True)
            time.sleep(2 * (attempt + 1))
            continue
    final = os.path.getsize(part)
    if final != expected_size:
        raise RuntimeError(f"size mismatch for {dest}: got {final}, expected {expected_size}")
    os.replace(part, dest)
    return final


def _sha256_head(path: str, nbytes: int = 1 << 20) -> str:
    """Cheap integrity fingerprint: sha256 of the first nbytes (HDF5 superblock region)."""
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read(nbytes))
    return h.hexdigest()


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    assets = list_assets(DANDISET, VERSION)
    subset = sorted(
        [(p, s, i) for p, s, i in assets if SESSION in p],
        key=lambda a: _amp_from_path(a[0]) or 0,
    )
    print(f"[EXP-HUM03] {len(subset)} assets for session {SESSION}")
    records = []
    total = 0
    for path, size, aid in subset:
        amp = _amp_from_path(path)
        fname = os.path.basename(path)
        dest = os.path.join(RAW_DIR, fname)
        url = s3_url(aid, DANDISET, VERSION)
        if os.path.exists(dest) and os.path.getsize(dest) == size:
            print(f"  [skip] {amp:>2} uA  {fname} (already {size/1e9:.3f} GB)")
        else:
            print(f"  [get ] {amp:>2} uA  {fname} ({size/1e9:.3f} GB) ...", flush=True)
            _download_resumable(url, dest, size)
        total += size
        records.append({
            "amplitude_uA": amp,
            "path": path,
            "local": os.path.relpath(dest, os.path.join(os.path.dirname(__file__), "..", "..")),
            "size_bytes": size,
            "asset_id": aid,
            "s3_url": url,
            "sha256_head1MiB": _sha256_head(dest),
        })
    manifest = {
        "dandiset": DANDISET,
        "version": VERSION,
        "subject": "BO2",
        "session": SESSION,
        "pulse_width_us": 233,
        "sampling_rate_hz": 30000.0,
        "license": "CC-BY",
        "dandi_url": f"https://dandiarchive.org/dandiset/{DANDISET}/{VERSION}",
        "title": "Neuromodulation in neural organoids with shell MEAs (human brain organoid)",
        "acquired_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_bytes": total,
        "n_files": len(records),
        "note": "Raw NWB are GITIGNORED (data/raw/organoid_001336/); only this manifest is committed.",
        "honesty": "Human brain ORGANOID on a shell MEA. An electrode is not a single neuron; "
                   "evoked responses are electrode-level population signals, not reconstructions.",
        "files": records,
    }
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[EXP-HUM03] total {total/1e9:.3f} GB; manifest -> {MANIFEST}")


if __name__ == "__main__":
    main()
