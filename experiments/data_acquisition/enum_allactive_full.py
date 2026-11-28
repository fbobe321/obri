#!/usr/bin/env python3
"""
enum_allactive_full.py — enumerate ALL 107 Allen all-active mouse cells (the full
triple universe) with the metadata the fetcher needs, so the CONFIRM cre-line
expansion can pick NEW cells disjoint from the held 30.

Pure stdlib (urllib) direct-RMA against api.brain-map.org (AllenSDK bypassed per the
A1 acquisition note). All-active NeuronalModel template id = 491455321 (verified).

Per cell emits: specimen_id, cre_line (specimen.name prefix before ';'), cortical_layer
(parsed from structure name '... layer X'), neuronal_model_id_all_active (model id),
swc_wkf_id (the NON-superseded NeuronReconstruction's 3DNeuronReconstruction wkf —
the exact rule the original 30-cell queue used, reverse-engineered + verified).

Writes experiments/data_acquisition/allactive_universe_107.json.
"""
import json, os, sys, time, urllib.parse, urllib.request

API = "http://api.brain-map.org"
AA_TEMPLATE = 491455321
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "allactive_universe_107.json")


def rma(criteria, num_rows=500, retries=4):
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


def parse_layer(structure_name):
    if not structure_name:
        return None
    s = structure_name.lower()
    if "layer" in s:
        return structure_name.split("layer")[-1].strip()
    return None


def resolve_swc_wkf(specimen_id):
    """Non-superseded NeuronReconstruction -> 3DNeuronReconstruction wkf id."""
    recs = rma("model::NeuronReconstruction,rma::criteria,[specimen_id$eq%d],"
               "rma::include,well_known_files(well_known_file_type)" % specimen_id, num_rows=50)
    # prefer non-superseded
    cand = [r for r in recs if not r.get("superseded")] or recs
    for r in cand:
        for w in r.get("well_known_files", []) or []:
            if (w.get("well_known_file_type") or {}).get("name") == "3DNeuronReconstruction":
                return w.get("id"), r.get("id")
    return None, None


def main():
    resolve_swc = "--swc" in sys.argv
    models = rma("model::NeuronalModel,rma::criteria,[neuronal_model_template_id$eq%d],"
                 "rma::include,specimen(structure)" % AA_TEMPLATE, num_rows=500)
    print("all-active models:", len(models))
    cells = []
    for m in models:
        sp = m.get("specimen") or {}
        name = sp.get("name") or ""
        cre = name.split(";")[0].strip() if name else None
        st = sp.get("structure") or {}
        layer = parse_layer(st.get("name"))
        rec = {
            "specimen_id": m.get("specimen_id"),
            "cre_line": cre,
            "cortical_layer": layer,
            "structure_acronym": st.get("acronym"),
            "neuronal_model_id_all_active": m.get("id"),
            "neuron_reconstruction_id_model": m.get("neuron_reconstruction_id"),
        }
        if resolve_swc:
            swc_wkf, nr_used = resolve_swc_wkf(m.get("specimen_id"))
            rec["swc_wkf_id"] = swc_wkf
            rec["neuron_reconstruction_id_used"] = nr_used
        cells.append(rec)
    cells.sort(key=lambda c: c["specimen_id"])
    from collections import Counter
    cre_counts = Counter(c["cre_line"] for c in cells)
    out = {"template_id": AA_TEMPLATE, "n_cells": len(cells),
           "cre_breakdown": dict(cre_counts.most_common()), "cells": cells}
    json.dump(out, open(OUT, "w"), indent=2)
    print("WROTE", OUT)
    for k, v in cre_counts.most_common():
        print(f"  {v:3d}  {k}")


if __name__ == "__main__":
    main()
