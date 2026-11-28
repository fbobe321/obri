"""Build the narrow external-metadata pilot catalog -> ori/registry/literature.jsonl.

Scope (bounded, per docs/PRD_ORI.md): resolve ONLY the external references that
already appear inside OBRI's own repo files -- every unique DOI, DANDI dandiset
id, and Zenodo record id grepped from docs/ and experiments/. For each unique
reference do ONE real metadata lookup:
  * DOIs            -> Crossref  (fallback: DataCite for data/preprint DOIs)
  * DANDI dandisets -> DANDI REST API
  * Zenodo records  -> Zenodo REST API

Hard honesty rules:
  * Metadata ONLY. No PDF / data downloads. Sleep between calls (rate limits).
  * Anything that fails to resolve is written with status "unverified" -- its
    metadata is NEVER fabricated.
  * Every verified record carries the source API + an ISO retrieval timestamp +
    a content-hash of the normalized metadata + which OBRI file(s) cite it.
  * Checkpoints to the jsonl AS IT GOES so partial progress survives a crash.

Run:  .venv/bin/python -m ori.ingest.build_literature [--limit N] [--refs-only]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time

import requests

from ori.provenance import content_hash

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "registry",
                   "literature.jsonl")
OUT = os.path.normpath(OUT)
UA = {"User-Agent": "OBRI-ORI-pilot/0.1 (research memory; mailto:research@example.org)"}
SLEEP = 0.5  # polite spacing between API calls

SEARCH_DIRS = ["docs", "experiments", "external", "data-manifests",
               "README.md", "CITATION.cff"]

DOI_RE = re.compile(r"10\.[0-9]{4,}/[A-Za-z0-9._;()/:+-]+")
# funder / organization DOIs are not papers -- skip them
FUNDER_PREFIXES = ("10.13039/",)


def _now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_grep(pattern):
    """Return raw matching lines from the tracked + untracked repo files."""
    try:
        out = subprocess.run(
            ["grep", "-rhoE", pattern, "--include=*.md", "--include=*.json",
             "--include=*.py", "--include=*.yaml", "--include=*.yml",
             "--include=*.cff", *SEARCH_DIRS],
            capture_output=True, text=True, timeout=120)
        return out.stdout.splitlines()
    except Exception:
        return []


def collect_refs():
    """Collect unique external refs + the OBRI files that cite each."""
    refs = {}  # key -> {"id","type","citing_files":set}

    def add(key, typ):
        refs.setdefault(key, {"id": key, "type": typ, "citing_files": set()})

    # --- DOIs ---
    for raw in git_grep(r"10\.[0-9]{4,}/[A-Za-z0-9._;()/:+-]+"):
        m = DOI_RE.search(raw)
        if not m:
            continue
        doi = m.group(0).rstrip(".,);:/")
        # normalize common trailing markers so we don't double-count / mis-resolve
        doi = re.sub(r"/full$", "", doi)             # Frontiers HTML suffix
        doi = re.sub(r"v[0-9]+(\.full)?$", "", doi)  # preprint version markers
        doi = doi.rstrip(".,);:/")
        if doi.startswith(FUNDER_PREFIXES):
            continue
        add(doi.lower(), "doi")

    # --- DANDI dandisets (only genuine 'DANDI NNNNNN' / 'dandiset NNNNNN' refs) ---
    for raw in git_grep(r"(DANDI[: ]|dandisets?[ /:]+)0[0-9]{5}"):
        m = re.search(r"0[0-9]{5}", raw)
        if m:
            add("DANDI:" + m.group(0), "dandiset")

    # --- Zenodo records ---
    for raw in git_grep(r"zenodo[._/:]+[0-9]{5,9}|record/[0-9]{5,9}"):
        m = re.search(r"[0-9]{5,9}", raw)
        if m:
            add("Zenodo:" + m.group(0), "zenodo")

    # Canonical dedup: a Zenodo/DANDI DOI IS the same artifact as the bare
    # record id, so drop the duplicate bare record (keep the resolvable DOI).
    for key in list(refs):
        m = re.match(r"10\.5281/zenodo\.([0-9]+)$", key)
        if m:
            refs.pop("Zenodo:" + m.group(1), None)
        m = re.match(r"10\.48324/dandi\.([0-9]{6})", key)
        if m:
            refs.pop("DANDI:" + m.group(1), None)

    # stable ordering: datasets first (cheap, reliable), then DOIs
    for r in refs.values():
        r["citing_files"] = sorted(find_citing_files(r["id"], r["type"]))
    return refs


def find_citing_files(ref_id, typ):
    """Find up to a few OBRI files that mention this reference (provenance)."""
    if typ == "doi":
        token = ref_id
    else:
        token = ref_id.split(":", 1)[1]
    try:
        out = subprocess.run(
            ["grep", "-rilE", re.escape(token), "--include=*.md",
             "--include=*.json", "--include=*.py", "--include=*.yaml",
             *SEARCH_DIRS],
            capture_output=True, text=True, timeout=120)
        files = [f for f in out.stdout.splitlines() if f]
        return files[:6]
    except Exception:
        return []


# --------------------------- resolvers ---------------------------
def _authors_from_crossref(msg):
    auth = msg.get("author") or []
    names = []
    for a in auth[:3]:
        fam = a.get("family", "")
        giv = a.get("given", "")
        names.append((giv + " " + fam).strip() or a.get("name", ""))
    if len(auth) > 3:
        names.append("et al.")
    return [n for n in names if n]


def resolve_doi(doi):
    # Crossref first
    try:
        r = requests.get(f"https://api.crossref.org/works/{doi}", headers=UA, timeout=25)
        if r.status_code == 200:
            m = r.json()["message"]
            year = None
            for k in ("published-print", "published-online", "issued", "created"):
                if m.get(k, {}).get("date-parts", [[None]])[0][0]:
                    year = m[k]["date-parts"][0][0]
                    break
            return {
                "title": (m.get("title") or ["?"])[0],
                "authors": _authors_from_crossref(m),
                "year": year,
                "venue": (m.get("container-title") or m.get("institution", [{}]) and
                          [m.get("publisher", "")])[0] if m.get("container-title")
                         else m.get("publisher", ""),
                "type": m.get("type", "journal-article"),
                "license": (m.get("license") or [{}])[0].get("URL", ""),
                "source_api": "crossref",
            }
    except Exception:
        pass
    # DataCite fallback (data + some preprint DOIs)
    try:
        r = requests.get(f"https://api.datacite.org/dois/{doi}", headers=UA, timeout=25)
        if r.status_code == 200:
            a = r.json()["data"]["attributes"]
            creators = []
            for c in (a.get("creators") or [])[:3]:
                creators.append(c.get("name", ""))
            if len(a.get("creators") or []) > 3:
                creators.append("et al.")
            return {
                "title": (a.get("titles") or [{}])[0].get("title", "?"),
                "authors": [c for c in creators if c],
                "year": a.get("publicationYear"),
                "venue": a.get("publisher", ""),
                "type": (a.get("types") or {}).get("resourceTypeGeneral", "dataset"),
                "license": a.get("rightsList", [{}])[0].get("rightsIdentifier", "")
                           if a.get("rightsList") else "",
                "source_api": "datacite",
            }
    except Exception:
        pass
    return None


def resolve_dandi(ref):
    ds = ref.split(":", 1)[1]
    try:
        r = requests.get(f"https://api.dandiarchive.org/api/dandisets/{ds}/",
                         headers=UA, timeout=25)
        if r.status_code == 200:
            j = r.json()
            v = j.get("most_recent_published_version") or j.get("draft_version") or {}
            meta = {}
            vid = v.get("version") or "draft"
            # the /info/ endpoint carries the full schema metadata incl. license
            rm = requests.get(
                f"https://api.dandiarchive.org/api/dandisets/{ds}/versions/{vid}/info/",
                headers=UA, timeout=25)
            if rm.status_code == 200:
                meta = rm.json().get("metadata", {}) or {}
            lic = [str(x).replace("spdx:", "") for x in (meta.get("license") or [])]
            contribs = []
            for c in (meta.get("contributor") or [])[:3]:
                if "dandi:Author" in (c.get("roleName") or []) or c.get("name"):
                    contribs.append(c.get("name", ""))
            return {
                "title": v.get("name") or meta.get("name", "?"),
                "authors": [c for c in contribs if c][:3] or ["(see DANDI)"],
                "year": (v.get("created") or "")[:4] or None,
                "venue": "DANDI Archive",
                "type": "dataset",
                "license": (lic[0] if lic else ""),
                "source_api": "dandi",
            }
    except Exception:
        pass
    return None


def resolve_zenodo(ref):
    rec = ref.split(":", 1)[1]
    try:
        r = requests.get(f"https://zenodo.org/api/records/{rec}", headers=UA, timeout=25)
        if r.status_code == 200:
            m = r.json().get("metadata", {})
            creators = [c.get("name", "") for c in m.get("creators", [])[:3]]
            if len(m.get("creators", [])) > 3:
                creators.append("et al.")
            return {
                "title": m.get("title", "?"),
                "authors": [c for c in creators if c],
                "year": (m.get("publication_date") or "")[:4] or None,
                "venue": "Zenodo",
                "type": (m.get("resource_type") or {}).get("type", "dataset"),
                "license": (m.get("license") or {}).get("id", ""),
                "source_api": "zenodo",
            }
    except Exception:
        pass
    return None


def resolve(ref):
    if ref["type"] == "doi":
        return resolve_doi(ref["id"])
    if ref["type"] == "dandiset":
        return resolve_dandi(ref["id"])
    if ref["type"] == "zenodo":
        return resolve_zenodo(ref["id"])
    return None


def make_record(ref, meta):
    base = {
        "id": ref["id"],
        "ref_type": ref["type"],
        "citing_files": ref["citing_files"],
    }
    if meta is None:
        base.update({
            "status": "unverified",
            "title": None, "authors": [], "year": None, "venue": None,
            "metadata_type": None, "license": None,
            "source_api": None, "retrieved_at": _now(),
            "content_hash": None,
            "note": "metadata lookup failed or DOI/record did not resolve; NOT fabricated",
        })
        return base
    norm = {
        "title": meta.get("title"),
        "authors": meta.get("authors", []),
        "year": meta.get("year"),
        "venue": meta.get("venue"),
        "metadata_type": meta.get("type"),
        "license": meta.get("license") or None,
    }
    base.update(norm)
    base.update({
        "status": "verified",
        "source_api": meta.get("source_api"),
        "retrieved_at": _now(),
        "content_hash": content_hash(norm),
    })
    return base


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="cap refs (0=all)")
    ap.add_argument("--refs-only", action="store_true",
                    help="just print the collected refs, no API calls")
    args = ap.parse_args()

    refs = collect_refs()
    keys = sorted(refs, key=lambda k: (refs[k]["type"] != "dandiset",
                                       refs[k]["type"] != "zenodo", k))
    if args.limit:
        keys = keys[:args.limit]
    print(f"collected {len(refs)} unique external refs; processing {len(keys)}",
          file=sys.stderr)
    if args.refs_only:
        for k in keys:
            print(refs[k]["type"], k, len(refs[k]["citing_files"]), "files")
        return

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    n_ok = n_bad = 0
    with open(OUT, "w") as f:
        for i, k in enumerate(keys, 1):
            meta = resolve(refs[k])
            rec = make_record(refs[k], meta)
            f.write(json.dumps(rec, ensure_ascii=True) + "\n")
            f.flush()  # checkpoint as we go
            if rec["status"] == "verified":
                n_ok += 1
            else:
                n_bad += 1
            print(f"[{i}/{len(keys)}] {k} -> {rec['status']}", file=sys.stderr)
            time.sleep(SLEEP)
    print(f"done: {n_ok} verified, {n_bad} unverified, written to {OUT}",
          file=sys.stderr)


if __name__ == "__main__":
    main()
