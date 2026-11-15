#!/usr/bin/env python3
"""EXP-HUM04 — H01 human cortex morphology subset (bounded).

Acquire ONE/TWO small skeleton zips from the public GCS bucket `h01-release`
(prefix .../20200916c3_skeletons_6class_plus_myelin/), parse the per-skeleton
SWC files, and extract cell-class + morphology statistics to inform OBRI's
synthetic human-neuron structural priors.

HONESTY: H01 is a DIFFERENT specimen from OBRI's functional recordings ->
population-level priors only. This gives MORPHOLOGY + per-node CELL-CLASS
labels, NOT connectivity (synapse graph needs BigQuery, out of scope).

Format discovered by inspection:
  - Each zip = a spatial BATCH of segment skeletons; one SWC file per segment,
    named "<segment_id>.0.swc".
  - SWC columns: n  type  x  y  z  radius  parent
  - The `type` column encodes the H01 node cell-class label:
        class  = type % 1000      (the "6 classes": 0..5)
        myelin = (type >= 1000)   ("+ myelin" flag mirrors 0..5 as 1000..1005)
        type == -1 -> unlabeled node
  - Coordinates are in H01 segmentation voxel units (physical nm scale requires
    H01 volume metadata not fetched here) -> metrics reported in RAW units;
    proportional / topological priors are scale-invariant.

Network: urllib only. Compute: light (~40 MB download + parse).
"""
from __future__ import annotations
import hashlib
import io
import json
import os
import sys
import time
import urllib.request
import zipfile
from collections import Counter, defaultdict

import numpy as np

BUCKET = "h01-release"
PREFIX = ("h01-scripts-supplementary-files/prune_a_batch_of_skeletons_ig_parallel/"
          "20200916c3_skeletons_6class_plus_myelin/")
BASE = f"https://storage.googleapis.com/{BUCKET}/{PREFIX}"
JSON_API = f"https://storage.googleapis.com/storage/v1/b/{BUCKET}/o"

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW_DIR = os.path.join(REPO, "data", "raw", "h01_skeletons")
MANIFEST = os.path.join(REPO, "data-manifests", "h01_skeletons_subset.json")
STATS_OUT = os.path.join(HERE, "h01_morphology_stats.json")

# Bounded subset: one tiny sample zip + two small (~20 MB) real batches.
SUBSET = ["1038.zip", "1037.zip", "1051.zip"]

UA = {"User-Agent": "obri-exp-hum04/1.0 (bounded research fetch)"}


def _get(url: str, timeout: int = 180) -> bytes:
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout).read()


def list_objects(max_results: int = 200) -> list[dict]:
    url = f"{JSON_API}?prefix={urllib.request.quote(PREFIX)}&maxResults={max_results}"
    data = json.loads(_get(url))
    return data.get("items", [])


def download_subset() -> list[dict]:
    os.makedirs(RAW_DIR, exist_ok=True)
    recs = []
    for fn in SUBSET:
        dest = os.path.join(RAW_DIR, fn)
        if os.path.exists(dest):
            blob = open(dest, "rb").read()
        else:
            blob = _get(BASE + fn)
            with open(dest, "wb") as f:
                f.write(blob)
        recs.append({
            "object": PREFIX + fn,
            "gcs_uri": f"gs://{BUCKET}/{PREFIX}{fn}",
            "local_path": os.path.relpath(dest, REPO),
            "size_bytes": len(blob),
            "sha256": hashlib.sha256(blob).hexdigest(),
            "sha256_head64k": hashlib.sha256(blob[:65536]).hexdigest(),
        })
        print(f"  acquired {fn}: {len(blob)/1e6:.1f} MB")
    return recs


# ---------------- SWC parsing & morphology ----------------

def parse_swc(text: str):
    """Return (ids, types, xyz[N,3], parents[N]). Robust to blank/comment lines."""
    ids, types, xs, ys, zs, pars = [], [], [], [], [], []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        p = line.split()
        if len(p) < 7:
            continue
        try:
            ids.append(int(float(p[0]))); types.append(int(float(p[1])))
            xs.append(float(p[2])); ys.append(float(p[3])); zs.append(float(p[4]))
            pars.append(int(float(p[6])))
        except ValueError:
            continue
    if not ids:
        return None
    return (np.array(ids), np.array(types),
            np.column_stack([xs, ys, zs]).astype(float), np.array(pars))


def skeleton_metrics(parsed):
    ids, types, xyz, parents = parsed
    n = len(ids)
    idx = {int(i): k for k, i in enumerate(ids)}
    # edges (child -> parent)
    child_count = Counter()
    cable = 0.0
    seg_lengths = []
    for k in range(n):
        par = int(parents[k])
        if par == -1 or par not in idx:
            continue
        pk = idx[par]
        child_count[par] += 1
        d = float(np.linalg.norm(xyz[k] - xyz[pk]))
        cable += d
        seg_lengths.append(d)
    # topology: branch points = nodes with >=2 children; endpoints = nodes that
    # are never a parent (leaves); roots = parent -1.
    parent_ids = set(int(p) for p in parents if p != -1)
    present = set(int(i) for i in ids)
    branch = sum(1 for node, c in child_count.items() if c >= 2)
    endpoints = sum(1 for i in present if i not in parent_ids)
    roots = int(np.sum(parents == -1))
    bbox = (xyz.max(0) - xyz.min(0)) if n else np.zeros(3)
    # class labels
    cls = (types % 1000)          # 0..5 cell class; -1 stays -1 (unlabeled)
    myel = (types >= 1000)
    unlabeled = int(np.sum(types == -1))
    cls_counts = Counter(int(c) for c, t in zip(cls, types) if t != -1)
    return {
        "n_nodes": int(n),
        "n_roots": roots,
        "n_branch_points": int(branch),
        "n_endpoints": int(endpoints),
        "cable_length_raw": round(cable, 2),
        "mean_seg_len_raw": round(float(np.mean(seg_lengths)), 3) if seg_lengths else 0.0,
        "bbox_extent_raw": [round(float(b), 1) for b in bbox],
        "bbox_diag_raw": round(float(np.linalg.norm(bbox)), 1),
        "n_myelinated_nodes": int(np.sum(myel)),
        "n_unlabeled_nodes": unlabeled,
        "class_node_counts": {str(k): v for k, v in sorted(cls_counts.items())},
        "has_soma_type1": bool(np.any(types % 1000 == 1)),
    }


def analyze(zip_recs) -> dict:
    per_class_nodes = Counter()
    per_class_skel_present = Counter()   # skeletons containing >=1 node of class
    per_class_dominant = Counter()       # skeletons whose plurality labeled class is c
    myel_nodes = 0
    labeled_nodes = 0
    unlabeled_nodes = 0
    total_nodes = 0
    skel_metrics = []
    n_skel = 0
    n_empty = 0
    for rec in zip_recs:
        dest = os.path.join(REPO, rec["local_path"])
        z = zipfile.ZipFile(dest)
        for name in z.namelist():
            if not name.endswith(".swc"):
                continue
            parsed = parse_swc(z.read(name).decode("utf-8", "replace"))
            if parsed is None:
                n_empty += 1
                continue
            m = skeleton_metrics(parsed)
            n_skel += 1
            total_nodes += m["n_nodes"]
            myel_nodes += m["n_myelinated_nodes"]
            unlabeled_nodes += m["n_unlabeled_nodes"]
            for c, v in m["class_node_counts"].items():
                per_class_nodes[c] += v
                per_class_skel_present[c] += 1
                labeled_nodes += v
            if m["class_node_counts"]:
                dom = max(m["class_node_counts"].items(), key=lambda kv: kv[1])[0]
                per_class_dominant[dom] += 1
            # keep light per-skeleton record (drop huge lists)
            skel_metrics.append({
                "segment_id": name.replace(".0.swc", "").replace(".swc", ""),
                "n_nodes": m["n_nodes"], "cable_length_raw": m["cable_length_raw"],
                "n_branch_points": m["n_branch_points"], "n_endpoints": m["n_endpoints"],
                "bbox_diag_raw": m["bbox_diag_raw"],
                "n_myelinated_nodes": m["n_myelinated_nodes"],
                "dominant_class": (max(m["class_node_counts"].items(),
                                   key=lambda kv: kv[1])[0] if m["class_node_counts"] else None),
            })

    def arr(key):
        return np.array([s[key] for s in skel_metrics], dtype=float)

    def dist(a):
        if len(a) == 0:
            return {}
        qs = np.percentile(a, [5, 25, 50, 75, 95])
        return {"min": round(float(a.min()), 2), "p5": round(float(qs[0]), 2),
                "p25": round(float(qs[1]), 2), "median": round(float(qs[2]), 2),
                "p75": round(float(qs[3]), 2), "p95": round(float(qs[4]), 2),
                "max": round(float(a.max()), 2), "mean": round(float(a.mean()), 2)}

    nodes = arr("n_nodes")
    # a loose "neuron-scale" cut: skeletons with a soma-type node OR >= 50 nodes
    big = [s for s in skel_metrics if s["n_nodes"] >= 50]

    return {
        "n_skeletons": n_skel,
        "n_empty_or_unparsed": n_empty,
        "total_nodes": total_nodes,
        "node_label_mix": {
            "labeled_nodes": labeled_nodes,
            "unlabeled_nodes": unlabeled_nodes,
            "myelinated_nodes": myel_nodes,
            "pct_labeled": round(100 * labeled_nodes / max(total_nodes, 1), 2),
            "pct_myelinated": round(100 * myel_nodes / max(total_nodes, 1), 2),
        },
        "cell_class_6": {
            "note": "class = swc_type % 1000 (0..5); '+myelin' = type>=1000 mirror. "
                    "Node-level labels from H01 6-class classifier.",
            "nodes_per_class": dict(sorted(per_class_nodes.items())),
            "nodes_per_class_pct": {k: round(100 * v / max(labeled_nodes, 1), 2)
                                     for k, v in sorted(per_class_nodes.items())},
            "skeletons_with_class": dict(sorted(per_class_skel_present.items())),
            "skeletons_by_dominant_class": dict(sorted(per_class_dominant.items())),
        },
        "morphology_raw_units": {
            "note": "coordinates in H01 segmentation voxel units; physical nm scale "
                    "NOT applied (needs H01 volume metadata). Proportional/topological "
                    "metrics are scale-invariant.",
            "n_nodes_dist": dist(nodes),
            "cable_length_dist": dist(arr("cable_length_raw")),
            "n_branch_points_dist": dist(arr("n_branch_points")),
            "n_endpoints_dist": dist(arr("n_endpoints")),
            "bbox_diag_dist": dist(arr("bbox_diag_raw")),
        },
        "neuron_scale_subset": {
            "definition": "skeletons with >= 50 nodes (excludes tiny fragments)",
            "n": len(big),
            "cable_length_dist": dist(np.array([s["cable_length_raw"] for s in big]) if big else np.array([])),
            "n_branch_points_dist": dist(np.array([s["n_branch_points"] for s in big]) if big else np.array([])),
            "bbox_diag_dist": dist(np.array([s["bbox_diag_raw"] for s in big]) if big else np.array([])),
        },
        # cap stored per-skeleton rows to keep JSON bounded
        "sample_skeletons": sorted(skel_metrics, key=lambda s: -s["n_nodes"])[:40],
    }


def main():
    t0 = time.time()
    print("[1] GCS listing (inspect before download)...")
    items = list_objects()
    sizes = sorted((int(o.get("size", 0)), o["name"].split("/")[-1]) for o in items)
    print(f"    {len(items)} objects on first page; smallest non-trivial:")
    for sz, nm in sizes:
        if sz > 1e6:
            print(f"      {sz/1e6:.1f} MB  {nm}")
            break
    print("[2] Bounded acquire (subset):", SUBSET)
    zip_recs = download_subset()
    manifest = {
        "experiment": "EXP-HUM04",
        "dataset": "H01 human temporal cortex (Harvard/Google), bounded skeleton subset",
        "source_bucket": f"gs://{BUCKET}/{PREFIX}",
        "gcs_json_api": JSON_API + "?prefix=" + PREFIX,
        "acquired_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "content": "per-segment SWC skeletons; node type col = 6-class cell label (%1000) + myelin(>=1000)",
        "license": "H01 public release (CC-BY-4.0); raw EM not downloaded (1.4 PB).",
        "honesty": "DIFFERENT specimen from OBRI functional data -> population priors only; "
                   "morphology + node cell-class ONLY, NOT connectivity (synapse graph = BigQuery).",
        "n_zips": len(zip_recs),
        "total_download_bytes": sum(r["size_bytes"] for r in zip_recs),
        "objects": zip_recs,
    }
    os.makedirs(os.path.dirname(MANIFEST), exist_ok=True)
    with open(MANIFEST, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"    wrote manifest -> {os.path.relpath(MANIFEST, REPO)}")

    print("[3] Parse + extract morphology / cell-class stats...")
    stats = analyze(zip_recs)
    stats["_meta"] = {
        "experiment": "EXP-HUM04",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "subset_zips": SUBSET,
        "elapsed_sec": round(time.time() - t0, 1),
        "source": manifest["source_bucket"],
    }
    with open(STATS_OUT, "w") as f:
        json.dump(stats, f, indent=2)
    print(f"    wrote stats -> {os.path.relpath(STATS_OUT, REPO)}")
    print(f"\n[done] {stats['n_skeletons']} skeletons, {stats['total_nodes']} nodes, "
          f"{stats['neuron_scale_subset']['n']} neuron-scale (>=50 nodes), "
          f"{time.time()-t0:.1f}s")
    print("    nodes/class %:", stats["cell_class_6"]["nodes_per_class_pct"])
    print("    pct myelinated nodes:", stats["node_label_mix"]["pct_myelinated"])


if __name__ == "__main__":
    sys.exit(main())
