"""
EXP-PARAM-IDENT — extract the shipped Allen all-active biophysical parameter
vectors (the "genome") for every available fit into a single design matrix.

NO NEURON, NO held-out recordings touched. Reads ONLY the shipped
`*_allactive_fit.json` corpus. This is the parameter space whose identifiability
/ degeneracy structure the pilot analyses on GPU.

Output: genome_matrix.json  (cells x params, plus transform metadata).
Each genome entry is {section, name, value, mechanism}; the (section,name) pair
is the parameter identity. Positive conductance-like params spanning orders of
magnitude are log10-transformed; reversal potentials / capacitance / Ra are kept
linear. Zero-variance columns are flagged (not dropped here; the analyser drops).
"""
import json, glob, os
import numpy as np

RAW = "data/raw/allen_celltypes"
HERE = os.path.dirname(os.path.abspath(__file__))

# the 9 held-out, B1b-scored cells (all-active > AdEx on held-out Noise-2 gamma)
B1B_CELLS = ["313862167", "314642645", "318808427", "321906005", "382982932",
             "396608557", "473020156", "473943881", "478110866"]

# params kept LINEAR (reversal potentials, capacitance, axial resistance).
LINEAR_NAMES = {"e_pas", "cm", "Ra"}


def collect():
    files = sorted(glob.glob(f"{RAW}/*_allactive_fit.json"))
    # stable param ordering from the union, require presence in ALL cells
    from collections import Counter
    cnt = Counter()
    raw = {}
    for f in files:
        cid = os.path.basename(f).split("_")[0]
        d = json.load(open(f))
        g = {(e["section"], e["name"]): float(e["value"]) for e in d.get("genome", [])}
        raw[cid] = g
        for k in g:
            cnt[k] += 1
    n = len(files)
    params = sorted([k for k, v in cnt.items() if v == n])  # present in all
    cids = sorted(raw.keys())
    X = np.array([[raw[c][p] for p in params] for c in cids], dtype=np.float64)
    return cids, params, X


def transform(params, X):
    """Per-column transform. Returns Xt, list of transform tags, keep-mask."""
    Xt = np.zeros_like(X)
    tags = []
    for j, (sec, name) in enumerate(params):
        col = X[:, j]
        if name in LINEAR_NAMES:
            Xt[:, j] = col
            tags.append("linear")
        else:
            # conductance-like / time constants: positive, log10
            pos = col[col > 0]
            if pos.size == col.size and pos.size > 0:
                Xt[:, j] = np.log10(col)
                tags.append("log10")
            else:
                # has zeros/negatives: signed log1p fallback
                Xt[:, j] = np.sign(col) * np.log10(1.0 + np.abs(col))
                tags.append("signed_log10")
    var = Xt.var(axis=0)
    keep = var > 1e-12
    return Xt, tags, keep.tolist(), var.tolist()


def main():
    cids, params, X = collect()
    Xt, tags, keep, var = transform(params, X)
    out = {
        "meta": {
            "source": "shipped Allen all-active *_allactive_fit.json (no NEURON, no recordings)",
            "n_cells": len(cids),
            "n_params": len(params),
            "note": "distinct cells of varied Cre-type; NOT repeated fits of one cell. "
                    "Covariation = population structure (across-cell + across-type), "
                    "an upper bound on per-cell degeneracy, which needs the surrogate.",
        },
        "cells": cids,
        "b1b_cells": B1B_CELLS,
        "params": [f"{s}.{n}" for (s, n) in params],
        "transforms": tags,
        "keep_mask": keep,
        "col_variance_transformed": var,
        "X_raw": X.tolist(),
        "X_transformed": Xt.tolist(),
    }
    p = f"{HERE}/genome_matrix.json"
    json.dump(out, open(p, "w"))
    print(f"wrote {p}: {len(cids)} cells x {len(params)} params; "
          f"{sum(keep)} non-constant params")
    # quick report of constant params
    const = [out["params"][j] for j in range(len(params)) if not keep[j]]
    if const:
        print("constant (zero-variance) params:", const)


if __name__ == "__main__":
    main()
