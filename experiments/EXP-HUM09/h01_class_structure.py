#!/usr/bin/env python3
"""EXP-HUM09 — H01 cell-CLASS structure extractor (population-level structural prior).

Reuses the BOUNDED H01 skeleton subset already on disk (3 zips, ~40 MB; provenance in
data-manifests/h01_skeletons_subset.json). Raw stays gitignored and is NOT committed.

Purpose here is NARROW and honest: extract the *population class structure* that H01 gives —
how many cell classes, their proportions, and a coarse axon-like vs dendrite/soma-like
(excitatory-leaning vs inhibitory/interneuron-leaning) split distinguished by myelination.
This is the ONLY thing HUM09 borrows from H01: the NUMBER/EXISTENCE of classes and their
proportions (a structural organizing principle), NOT any same-cell structure->function label
(H01 and DANDI 000023 are DIFFERENT specimens -> population-level constraint only).

Node `type` column encodes the H01 6-class label: class = type % 1000 (0..5),
myelin flag = (type >= 1000). type == -1 is an unlabeled tracing node.

Output: experiments/EXP-HUM09/h01_class_structure.json  (compact, committable).

Run: .venv/bin/python experiments/EXP-HUM09/h01_class_structure.py
"""
from __future__ import annotations

import glob
import json
import os
import zipfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(ROOT, "data", "raw", "h01_skeletons")
MAX_SWC_PER_ZIP = 60000     # bounded parse (plenty; subset has ~70k/zip)


def parse_swc(text: str):
    """Return (class_node_counts: Counter, myelin_node_count, total_nodes, dominant_class)."""
    cc = Counter()
    myelin = 0
    total = 0
    for line in text.splitlines():
        line = line.strip()
        if not line or line[0] == "#":
            continue
        parts = line.split()
        if len(parts) < 7:
            continue
        total += 1
        t = int(float(parts[1]))
        if t == -1:
            continue
        cls = t % 1000
        if t >= 1000:
            myelin += 1
        cc[cls] += 1
    dom = cc.most_common(1)[0][0] if cc else None
    return cc, myelin, total, dom


def main() -> int:
    zips = sorted(glob.glob(os.path.join(RAW, "*.zip")))
    if not zips:
        print(f"No H01 zips on disk under {RAW}; see data-manifests/h01_skeletons_subset.json")
        return 1

    nodes_per_class = Counter()
    dominant_class_skel = Counter()
    myelin_nodes = 0
    labeled_nodes = 0
    total_nodes = 0
    n_skel = 0
    # per-class myelin tally (node-level, approximate: myelin flagged on a labeled node
    # keeps its class) — recompute with class-resolved myelin for the E/I signature.
    class_myelin = Counter()

    for zp in zips:
        with zipfile.ZipFile(zp) as z:
            names = [n for n in z.namelist() if n.endswith(".swc")][:MAX_SWC_PER_ZIP]
            for nm in names:
                try:
                    text = z.read(nm).decode("utf-8", "ignore")
                except Exception:
                    continue
                cc, myelin, total, dom = parse_swc_with_myelin(text, class_myelin)
                if total == 0:
                    continue
                n_skel += 1
                total_nodes += total
                for cls, c in cc.items():
                    nodes_per_class[cls] += c
                    labeled_nodes += c
                myelin_nodes += myelin
                if dom is not None:
                    dominant_class_skel[dom] += 1

    classes = sorted(nodes_per_class)
    tot_lab = sum(nodes_per_class.values()) or 1
    per_class_pct = {str(c): round(100 * nodes_per_class[c] / tot_lab, 3) for c in classes}
    within_class_myelin = {str(c): round(100 * class_myelin[c] / nodes_per_class[c], 2)
                           if nodes_per_class[c] else 0.0 for c in classes}

    # --- coarse E/I-leaning (axon-like vs dendrite/soma-like) split, myelination-based ---
    # Myelin attaches to axons: classes carrying essentially all the myelin are axon-like
    # (excitatory-projection-leaning); near-unmyelinated classes are dendrite/soma-like
    # (interneuron/inhibitory-leaning). This is a data-driven, legend-INDEPENDENT signature
    # (see EXP-HUM04/H01_MORPHOLOGY.md), NOT the published H01 class legend.
    myel_thresh = 10.0   # % within-class myelination separating axon-like from dendrite-like
    axon_like = [c for c in classes if within_class_myelin[str(c)] >= myel_thresh]
    dend_like = [c for c in classes if within_class_myelin[str(c)] < myel_thresh]
    frac_axon = round(sum(nodes_per_class[c] for c in axon_like) / tot_lab, 4)
    frac_dend = round(sum(nodes_per_class[c] for c in dend_like) / tot_lab, 4)

    out = {
        "experiment": "EXP-HUM09",
        "source": "H01 bounded skeleton subset (data-manifests/h01_skeletons_subset.json)",
        "honesty": ("Population-level class STRUCTURE only (K, proportions, E/I-leaning split). "
                    "DIFFERENT specimen from DANDI 000023 -> NO same-cell structure<->function. "
                    "Class legend is a myelination/branchiness-derived hypothesis, not H01's "
                    "published legend."),
        "n_skeletons_parsed": n_skel,
        "total_nodes": total_nodes,
        "labeled_nodes": labeled_nodes,
        "myelinated_nodes": myelin_nodes,
        "n_classes_6": len(classes),
        "nodes_per_class": {str(c): nodes_per_class[c] for c in classes},
        "nodes_per_class_pct": per_class_pct,
        "within_class_myelin_pct": within_class_myelin,
        "dominant_class_skeletons": {str(c): dominant_class_skel[c] for c in classes},
        "coarse_EI_split": {
            "note": ("K=2 structural grouping used by HUM09: axon-like (myelinated, "
                     "excitatory-projection-leaning) vs dendrite/soma-like (unmyelinated, "
                     "interneuron/inhibitory-leaning)."),
            "myelin_threshold_pct": myel_thresh,
            "axon_like_classes": axon_like,
            "dendrite_soma_like_classes": dend_like,
            "frac_axon_like": frac_axon,
            "frac_dendrite_soma_like": frac_dend,
        },
    }
    path = os.path.join(HERE, "h01_class_structure.json")
    with open(path, "w") as fh:
        json.dump(out, fh, indent=2)
    print(f"parsed {n_skel} skeletons, {labeled_nodes} labeled nodes")
    print(f"classes (6): {per_class_pct}")
    print(f"within-class myelin %: {within_class_myelin}")
    print(f"coarse E/I split: axon-like {axon_like} ({frac_axon:.0%}) | "
          f"dendrite/soma-like {dend_like} ({frac_dend:.0%})")
    print(f"wrote {path}")
    return 0


def parse_swc_with_myelin(text: str, class_myelin: Counter):
    """Like parse_swc but also accumulates per-class myelin counts into class_myelin."""
    cc = Counter()
    myelin = 0
    total = 0
    for line in text.splitlines():
        line = line.strip()
        if not line or line[0] == "#":
            continue
        parts = line.split()
        if len(parts) < 7:
            continue
        total += 1
        t = int(float(parts[1]))
        if t == -1:
            continue
        cls = t % 1000
        cc[cls] += 1
        if t >= 1000:
            myelin += 1
            class_myelin[cls] += 1
    dom = cc.most_common(1)[0][0] if cc else None
    return cc, myelin, total, dom


if __name__ == "__main__":
    raise SystemExit(main())
