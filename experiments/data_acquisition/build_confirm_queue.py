#!/usr/bin/env python3
"""
build_confirm_queue.py — select NEW all-active cells (disjoint from the held 30)
for the pre-registered cre-line CONFIRMATION, resolve their SWC wkf ids, and write
a fetch queue compatible with fetch_allen_celltypes.py.

Priority (per directive): (a) ALL new Htr3a (the n=2 weak point), (b) a balanced
non-Htr3a set (Pvalb + excitatory Nr5a1/Rorb/Scnn1a) to confirm the non-Htr3a
advantage out-of-sample. Excludes every specimen already in the held corpus.
"""
import json, os, time, urllib.parse, urllib.request
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
UNIVERSE = os.path.join(HERE, "allactive_universe_107.json")
HELD_CATALOG = os.path.join(HERE, "allen_celltypes_catalog.json")
OUT_QUEUE = os.path.join(HERE, "acquire_queue_allactive_confirm.json")
API = "http://api.brain-map.org"

# how many to FETCH per cre-group (before the noise filter). Htr3a: take all new.
TARGET = {"Htr3a": 99, "Pvalb": 6, "Nr5a1": 6, "Rorb": 4, "Scnn1a": 2}


def rma(criteria, num_rows=50, retries=4):
    url = (API + "/api/v2/data/query.json?criteria="
           + urllib.parse.quote(criteria, safe="[]$:,=()'") + "&num_rows=%d" % num_rows)
    last = None
    for a in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                d = json.load(r)
            if not d.get("success"):
                raise RuntimeError(d.get("msg"))
            return d.get("msg", [])
        except Exception as e:
            last = e; time.sleep(2 * (a + 1))
    raise RuntimeError("RMA failed: %s" % last)


def resolve_swc_wkf(specimen_id):
    recs = rma("model::NeuronReconstruction,rma::criteria,[specimen_id$eq%d],"
               "rma::include,well_known_files(well_known_file_type)" % specimen_id, num_rows=50)
    cand = [r for r in recs if not r.get("superseded")] or recs
    for r in cand:
        for w in r.get("well_known_files", []) or []:
            if (w.get("well_known_file_type") or {}).get("name") == "3DNeuronReconstruction":
                return w.get("id"), r.get("id")
    return None, None


def group_of(cre):
    if cre is None:
        return None
    for g in ("Htr3a", "Pvalb", "Nr5a1", "Rorb", "Scnn1a"):
        if cre.startswith(g):
            return g
    return None


def main():
    uni = json.load(open(UNIVERSE))["cells"]
    held = set(int(k) for k in json.load(open(HELD_CATALOG))["cells"].keys())
    print("held specimens:", len(held), " universe:", len(uni))

    by_group = defaultdict(list)
    for c in uni:
        if c["specimen_id"] in held:
            continue
        g = group_of(c["cre_line"])
        if g:
            by_group[g].append(c)
    for g in by_group:
        by_group[g].sort(key=lambda c: c["specimen_id"])

    selected = []
    for g, cap in TARGET.items():
        picks = by_group.get(g, [])[:cap]
        selected.extend(picks)
        print(f"  {g}: available_new={len(by_group.get(g, []))} selected={len(picks)}")

    # resolve swc wkf for the selected cells
    queue_cells = []
    for c in selected:
        swc_wkf, nr_used = resolve_swc_wkf(c["specimen_id"])
        if swc_wkf is None:
            print("  WARN no swc wkf for", c["specimen_id"]); continue
        queue_cells.append({
            "specimen_id": c["specimen_id"],
            "cre_line": c["cre_line"],
            "cortical_layer": c["cortical_layer"],
            "reconstruction_type": None,
            "neuronal_model_id_all_active": c["neuronal_model_id_all_active"],
            "swc_wkf_id": swc_wkf,
            "neuron_reconstruction_id_used": nr_used,
        })
        print(f"   {c['specimen_id']} {c['cre_line']:20} swc_wkf={swc_wkf}")

    queue = {
        "queue_id": "allactive_confirm_creline_2026-11-27",
        "created": "2026-11-27",
        "created_by": "OBRI CONFIRM subagent (pre-registered cre-line confirmation)",
        "purpose": "NEW all-active cells (disjoint from held 30) for the pre-registered "
                   "non-Htr3a vs Htr3a model-class reconstruction confirmation (B1b).",
        "source": "Allen Brain Map RMA API (api.brain-map.org); all-active template 491455321.",
        "license": "Allen Institute Terms of Use — research w/ attribution; NON-COMMERCIAL. "
                   "Cite: Allen Cell Types Database, celltypes.brain-map.org.",
        "disjoint_from_held": True,
        "n_cells": len(queue_cells),
        "cells": queue_cells,
    }
    json.dump(queue, open(OUT_QUEUE, "w"), indent=2)
    print("\nWROTE", OUT_QUEUE, "n=", len(queue_cells))


if __name__ == "__main__":
    main()
