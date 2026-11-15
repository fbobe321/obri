#!/usr/bin/env python3
"""EXP-HUM09b helper: bounded download of ADDITIONAL human icephys cells from DANDI 000023.

Raises n beyond the 9 locally-cached NWBs so the cell-class test has more power. Assets are
~20 MB each (checked via the DANDI API), so a bounded batch is cheap. Raw NWBs land in
data/raw/dandi_000023_extra/ which is GITIGNORED (data/raw/) and NOT committed.

Run: .venv/bin/python experiments/EXP-HUM09b/fetch_extra_cells.py [max_download]
"""
from __future__ import annotations

import glob
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LOCAL = os.path.join(ROOT, "data", "raw", "dandi_000023")
EXTRA = os.path.join(ROOT, "data", "raw", "dandi_000023_extra")
API = "https://api.dandiarchive.org/api/dandisets/000023/versions/draft/assets/"


def existing_subjects() -> set:
    subs = set()
    for p in glob.glob(os.path.join(LOCAL, "*.nwb")):
        b = os.path.basename(p)
        subs.add(b.split("_")[0])        # sub-XXXX
    for p in glob.glob(os.path.join(EXTRA, "*.nwb")):
        subs.add(os.path.basename(p).split("_")[0])
    return subs


def main() -> int:
    max_dl = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    os.makedirs(EXTRA, exist_ok=True)
    have = existing_subjects()
    print(f"already have {len(have)} subjects locally; downloading up to {max_dl} new assets")
    url = API + "?page_size=100"
    got = 0
    seen_pages = 0
    while url and got < max_dl and seen_pages < 6:
        with urllib.request.urlopen(url, timeout=60) as r:
            d = json.load(r)
        seen_pages += 1
        for a in d["results"]:
            if got >= max_dl:
                break
            path = a["path"]
            sub = os.path.basename(path).split("_")[0]
            if sub in have:
                continue
            if not path.endswith(".nwb"):
                continue
            dest = os.path.join(EXTRA, os.path.basename(path))
            if os.path.exists(dest):
                have.add(sub); continue
            dl = f"https://api.dandiarchive.org/api/assets/{a['asset_id']}/download/"
            try:
                urllib.request.urlretrieve(dl, dest)
            except Exception as e:
                print(f"  FAIL {path}: {e!r}")
                continue
            have.add(sub)
            got += 1
            print(f"  [{got}] {os.path.basename(path)} ({a['size']/1e6:.1f} MB)", flush=True)
        url = d.get("next")
    print(f"downloaded {got} new assets into {EXTRA}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
