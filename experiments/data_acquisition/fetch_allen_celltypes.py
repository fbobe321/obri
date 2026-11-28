#!/usr/bin/env python3
"""
fetch_allen_celltypes.py — bounded, resumable downloader for the Allen Cell Types
30-cell all-active corpus that unblocks the B1 individual-neuron reconstruction
benchmark (EXP-MAMM-NEURON01 / EXP-RECON-01).

Design constraints (OBRI Workstream A, §A3-gated):
  * CPU + network only. No GPU, no agents, no AllenSDK (its import chain is broken
    in the venv). Pure stdlib (urllib) + direct RMA / well_known_file HTTP routes
    against api.brain-map.org — the routes the A1 scout proved.
  * Resumable: skips any cell already fully present (full triple verified).
  * Bounded: STOPS once the target dir would exceed the budget cap (default 3.5 GB).
  * Per-asset verification: HDF5 magic for NWB, non-empty SWC, valid JSON for the
    all-active fit.json. sha256 + byte size recorded in the catalog.

Per cell, three assets (naming matches held-cell / scout convention):
  1. ephys NWB   -> {specimen_id}_ephys.nwb        (~95 MB, the main asset)
       route: RMA Specimen -> ephys_result -> well_known_files[NWBDownload] -> download_link
  2. SWC morph   -> {specimen_id}_recon.swc        (~0.5 MB)
       route: /api/v2/well_known_file_download/{swc_wkf_id}
  3. all-active  -> {specimen_id}_allactive_fit.json (~6 KB; the reproduce-ceiling)
       route: RMA NeuronalModel -> well_known_files[NeuronalModelParameters] -> download_link

License: Allen Institute Terms of Use — non-commercial research w/ attribution.
Cite: Allen Cell Types Database (celltypes.brain-map.org).
"""
import argparse
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

API = "http://api.brain-map.org"
HDF5_MAGIC = b"\x89HDF\r\n\x1a\n"
DEFAULT_OUT = "data/raw/allen_celltypes"
DEFAULT_QUEUE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "acquire_queue_allen_celltypes.json")
DEFAULT_CATALOG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "allen_celltypes_catalog.json")


def rma(criteria, num_rows=50, retries=3):
    """Run an RMA JSON query, return the msg list."""
    url = (API + "/api/v2/data/query.json?criteria="
           + urllib.parse.quote(criteria, safe="[]$:,=()'")
           + "&num_rows=%d" % num_rows)
    last = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                d = json.load(r)
            if not d.get("success"):
                raise RuntimeError("RMA not success: %s" % d.get("msg"))
            return d.get("msg", [])
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("RMA failed after %d tries: %s" % (retries, last))


def resolve_ephys_nwb_link(specimen_id):
    msg = rma("model::Specimen,rma::criteria,[id$eq%d],"
              "rma::include,ephys_result(well_known_files"
              "(well_known_file_type[name$eq'NWBDownload']))" % specimen_id)
    if not msg:
        return None
    er = msg[0].get("ephys_result") or {}
    for w in er.get("well_known_files", []) or []:
        link = w.get("download_link")
        if link:
            return link
    return None


def resolve_model_fit_link(model_id):
    msg = rma("model::NeuronalModel,rma::criteria,[id$eq%d],"
              "rma::include,well_known_files(well_known_file_type)" % model_id)
    if not msg:
        return None
    for w in msg[0].get("well_known_files", []) or []:
        wt = (w.get("well_known_file_type") or {}).get("name")
        link = w.get("download_link")
        if wt == "NeuronalModelParameters" and link:
            return link
    # fallback: any .json wkf
    for w in msg[0].get("well_known_files", []) or []:
        p = w.get("path") or ""
        if p.endswith(".json") and w.get("download_link"):
            return w["download_link"]
    return None


def download(url, dest, retries=3):
    """Stream a URL to dest. Returns (bytes, sha256)."""
    if not url.startswith("http"):
        url = API + url
    tmp = dest + ".part"
    last = None
    for attempt in range(retries):
        try:
            h = hashlib.sha256()
            n = 0
            with urllib.request.urlopen(url, timeout=300) as r, open(tmp, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    h.update(chunk)
                    n += len(chunk)
            os.replace(tmp, dest)
            return n, h.hexdigest()
        except Exception as e:  # noqa: BLE001
            last = e
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("download failed %s: %s" % (url, last))


def verify(kind, path):
    """Return (ok, reason)."""
    if not os.path.exists(path):
        return False, "missing"
    sz = os.path.getsize(path)
    if sz == 0:
        return False, "empty"
    if kind == "nwb":
        with open(path, "rb") as f:
            magic = f.read(8)
        if magic != HDF5_MAGIC:
            return False, "not HDF5 (magic=%r)" % magic
        if sz < 1_000_000:
            return False, "suspiciously small NWB (%d B)" % sz
        return True, "hdf5 ok (%d B)" % sz
    if kind == "swc":
        if sz < 100:
            return False, "swc too small"
        return True, "swc ok (%d B)" % sz
    if kind == "json":
        try:
            with open(path, "rb") as f:
                json.load(f)
        except Exception as e:  # noqa: BLE001
            return False, "bad json: %s" % e
        return True, "json ok (%d B)" % sz
    return False, "unknown kind"


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dir_bytes(d):
    total = 0
    for root, _, files in os.walk(d):
        for fn in files:
            if fn.endswith(".part"):
                continue
            try:
                total += os.path.getsize(os.path.join(root, fn))
            except OSError:
                pass
    return total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", default=DEFAULT_QUEUE)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--catalog", default=DEFAULT_CATALOG)
    ap.add_argument("--budget-gb", type=float, default=3.5)
    ap.add_argument("--limit", type=int, default=0, help="max cells this run (0=all)")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    budget_bytes = int(args.budget_gb * (1 << 30))

    with open(args.queue) as f:
        queue = json.load(f)
    cells = queue["cells"]

    catalog = {
        "queue_id": queue.get("queue_id"),
        "source": queue.get("source"),
        "license": queue.get("license"),
        "generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "out_dir": args.out,
        "budget_gb": args.budget_gb,
        "cells": {},
    }
    if os.path.exists(args.catalog):
        try:
            with open(args.catalog) as f:
                prev = json.load(f)
            catalog["cells"].update(prev.get("cells", {}))
        except Exception:  # noqa: BLE001
            pass

    assets = [("nwb", "ephys", "_ephys.nwb"),
              ("swc", "morphology", "_recon.swc"),
              ("json", "all_active_model", "_allactive_fit.json")]

    done_full = 0
    partial = 0
    processed = 0
    for cell in cells:
        sid = cell["specimen_id"]
        mid = cell["neuronal_model_id_all_active"]
        swc_wkf = cell["swc_wkf_id"]

        paths = {
            "nwb": os.path.join(args.out, "%d_ephys.nwb" % sid),
            "swc": os.path.join(args.out, "%d_recon.swc" % sid),
            "json": os.path.join(args.out, "%d_allactive_fit.json" % sid),
        }

        # resume: if all three present+valid, skip
        present = {k: verify(k, p)[0] for k, p in paths.items()}
        if all(present.values()):
            # ensure catalog has it
            key = str(sid)
            if key not in catalog["cells"] or len(catalog["cells"][key].get("assets", {})) < 3:
                rec = {"specimen_id": sid, "cre_line": cell.get("cre_line"),
                       "cortical_layer": cell.get("cortical_layer"),
                       "reconstruction_type": cell.get("reconstruction_type"),
                       "neuronal_model_id_all_active": mid, "assets": {}}
                for k, _lbl, _sfx in assets:
                    p = paths[k]
                    rec["assets"][k] = {"file": os.path.basename(p),
                                        "bytes": os.path.getsize(p),
                                        "sha256": sha256_of(p)}
                rec["status"] = "full_triple"
                catalog["cells"][key] = rec
            done_full += 1
            continue

        if args.limit and processed >= args.limit:
            break

        cur = dir_bytes(args.out)
        if cur >= budget_bytes:
            print("[BUDGET] %.2f GB reached cap %.2f GB; stopping." %
                  (cur / (1 << 30), args.budget_gb))
            break

        print("[CELL %d] %s L%s %s model=%d" % (
            sid, cell.get("cre_line"), cell.get("cortical_layer"),
            cell.get("reconstruction_type"), mid))
        rec = {"specimen_id": sid, "cre_line": cell.get("cre_line"),
               "cortical_layer": cell.get("cortical_layer"),
               "reconstruction_type": cell.get("reconstruction_type"),
               "neuronal_model_id_all_active": mid, "assets": {}, "failures": {}}

        # resolve links
        try:
            nwb_link = resolve_ephys_nwb_link(sid)
        except Exception as e:  # noqa: BLE001
            nwb_link = None
            rec["failures"]["nwb_resolve"] = str(e)
        try:
            fit_link = resolve_model_fit_link(mid)
        except Exception as e:  # noqa: BLE001
            fit_link = None
            rec["failures"]["model_resolve"] = str(e)
        swc_link = "/api/v2/well_known_file_download/%d" % swc_wkf

        jobs = [("nwb", nwb_link), ("swc", swc_link), ("json", fit_link)]
        for kind, link in jobs:
            p = paths[kind]
            if present.get(kind):
                rec["assets"][kind] = {"file": os.path.basename(p),
                                       "bytes": os.path.getsize(p),
                                       "sha256": sha256_of(p)}
                continue
            if not link:
                rec["failures"][kind] = "no download link resolved"
                print("   %s: FAIL (no link)" % kind)
                continue
            # budget guard before the big NWB
            if dir_bytes(args.out) >= budget_bytes:
                rec["failures"][kind] = "budget cap reached before fetch"
                print("   %s: SKIP (budget)" % kind)
                continue
            try:
                n, sha = download(link, p)
                ok, reason = verify(kind, p)
                if not ok:
                    rec["failures"][kind] = "verify: " + reason
                    print("   %s: FAIL verify (%s)" % (kind, reason))
                    try:
                        os.remove(p)
                    except OSError:
                        pass
                    continue
                rec["assets"][kind] = {"file": os.path.basename(p),
                                       "bytes": n, "sha256": sha,
                                       "source_link": link}
                print("   %s: ok %d B  sha=%s" % (kind, n, sha[:12]))
            except Exception as e:  # noqa: BLE001
                rec["failures"][kind] = str(e)
                print("   %s: FAIL (%s)" % (kind, e))

        if not rec["failures"]:
            rec.pop("failures")
        if len(rec["assets"]) == 3:
            rec["status"] = "full_triple"
            done_full += 1
        else:
            rec["status"] = "partial"
            partial += 1
        catalog["cells"][str(sid)] = rec
        processed += 1

        # persist catalog after every cell (resumable)
        with open(args.catalog, "w") as f:
            json.dump(catalog, f, indent=2)

    # final summary
    total_b = dir_bytes(args.out)
    full = sum(1 for c in catalog["cells"].values() if c.get("status") == "full_triple")
    catalog["summary"] = {
        "cells_in_queue": len(cells),
        "cells_full_triple": full,
        "cells_partial": sum(1 for c in catalog["cells"].values()
                             if c.get("status") == "partial"),
        "total_bytes": total_b,
        "total_gb": round(total_b / (1 << 30), 3),
        "budget_gb": args.budget_gb,
        "budget_hit": total_b >= budget_bytes,
    }
    with open(args.catalog, "w") as f:
        json.dump(catalog, f, indent=2)

    print("\n=== SUMMARY ===")
    print("full-triple cells: %d / %d" % (full, len(cells)))
    print("partial cells    : %d" % catalog["summary"]["cells_partial"])
    print("total size       : %.3f GB (cap %.1f GB)" %
          (total_b / (1 << 30), args.budget_gb))
    print("catalog          : %s" % args.catalog)


if __name__ == "__main__":
    sys.exit(main())
