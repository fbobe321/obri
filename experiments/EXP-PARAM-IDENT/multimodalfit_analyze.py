#!/usr/bin/env python3
"""
EXP-PARAM-IDENT: characterize MEASURED degeneracy across the fitted parameter
sets of the multimodalfitting rat HD-MEA cells (Buccino et al., alejoe91/multimodalfitting).

Light-CPU only. No NEURON, no simulation. Pure JSON param-vector analysis.

Honest framing (encoded here, enforced in output):
  * The '_release*' files are FITTED (released) values; non-release files are
    optimization BOUNDS (search space) and are used ONLY to normalize spreads.
  * The variants (base / abd / abd_ra / cm_ra) are DIFFERENT MODEL
    CONFIGURATIONS (different free-param counts: 62/78/79), each independently
    fit to the SAME cell's SAME intra+extracellular data. They are NOT
    Monte-Carlo samples of one model's degenerate manifold. So this
    characterizes CROSS-CONFIGURATION robustness of shared parameters, a
    weaker but real form of measured degeneracy.
  * n=3 fits for cell 3148, n=4 for cell 3436. Finite, tiny ensembles.
"""
import json, os, math
import numpy as np

ROOT = "${OBRI_DATA_DIR}/multimodalfitting/cell_models"
OUT  = "experiments/EXP-PARAM-IDENT"

CELLS = {
    "cell1_211006_3148": {
        "fits":   ["parameters_release.json","parameters_release_abd.json","parameters_release_abd_ra.json"],
        "bounds": ["parameters.json","parameters_abd.json","parameters_abd_ra.json"],
        "configs":["base","abd","abd_ra"],
    },
    "cell1_211011_3436": {
        "fits":   ["parameters_release.json","parameters_release_abd.json","parameters_release_abd_ra.json","parameters_release_cm_ra.json"],
        "bounds": ["parameters.json","parameters_abd.json","parameters_abd_ra.json","parameters_cm_ra.json"],
        "configs":["base","abd","abd_ra","cm_ra"],
    },
}

def norm_sl(sl):
    if isinstance(sl, list): return "+".join(sl)
    return str(sl)

def pkey(e):
    # unique identity of a param slot
    return (e["param_name"], norm_sl(e.get("sectionlist","-")), str(e.get("mech","-")))

def load_fit(cell, fname):
    d = json.load(open(os.path.join(ROOT, cell, fname)))
    out = {}
    for e in d:
        # only numeric free-ish params; skip pure constants we can't vary meaningfully?
        v = e.get("value", None)
        if isinstance(v, (int,float)):
            out[pkey(e)] = float(v)
    return out

def load_bounds(cell, fname):
    d = json.load(open(os.path.join(ROOT, cell, fname)))
    out = {}
    for e in d:
        b = e.get("bounds", None)
        if b and isinstance(b, list) and len(b)==2:
            out[pkey(e)] = (float(b[0]), float(b[1]))
    return out

# which param_names are conductances (log-scale natural)
def is_conductance(pk):
    name = pk[0].lower()
    return ("gbar" in name) or name.startswith("g") and ("bar" in name or "_g" in name) or "gnatgbar" in name

report = {"meta":{
    "experiment":"EXP-PARAM-IDENT / multimodalfitting measured within-cell degeneracy",
    "date":"2026-11-28",
    "source":"alejoe91/multimodalfitting @ 24e8e616 (Apache-2.0), rat HD-MEA in-vitro cultured neurons",
    "n_cells":2,
    "honesty":[
        "release_* = FITTED values; non-release = optimization BOUNDS (used only to normalize spread).",
        "variants base/abd/abd_ra/cm_ra are DIFFERENT MODEL CONFIGURATIONS (62/78/79 free params), each fit to the SAME cell's SAME data.",
        "This is CROSS-CONFIGURATION robustness of shared params, NOT a Monte-Carlo sample of one model's degenerate manifold.",
        "n=3 fits (3148) / n=4 fits (3436). Tiny finite ensembles; no manifold sampling.",
        "Rat in-vitro HD-MEA substrate != Allen mouse all-active (pilot). Methods/identifiability demo only; NOT an Allen-cell claim.",
    ],
}, "cells":{}}

for cell, spec in CELLS.items():
    fits = [load_fit(cell, f) for f in spec["fits"]]
    # bounds: union across configs (prefer base, fall back)
    bnds = {}
    for bf in spec["bounds"]:
        for k,v in load_bounds(cell, bf).items():
            bnds.setdefault(k, v)

    # shared param slots across ALL fits
    shared = set(fits[0].keys())
    for f in fits[1:]:
        shared &= set(f.keys())
    shared = sorted(shared)

    # also record per-config free-param counts & which slots are config-specific
    allkeys = set()
    for f in fits: allkeys |= set(f.keys())
    config_specific = {}
    for i,cfg in enumerate(spec["configs"]):
        only = set(fits[i].keys()) - set().union(*[set(fits[j].keys()) for j in range(len(fits)) if j!=i]) if len(fits)>1 else set()
        config_specific[cfg] = sorted(only)

    rows = []
    for k in shared:
        vals = np.array([f[k] for f in fits], dtype=float)
        pname, sl, mech = k
        # agreement metric: coefficient of variation on raw scale, and
        # for positive-definite (conductance/positive) params use log10 spread.
        allpos = np.all(vals > 0)
        rng = float(vals.max()-vals.min())
        mean = float(vals.mean())
        # normalize spread by the optimization bound width (identifiability-relevant):
        # fraction of the searched range that the equally-good fits span.
        bw = None; frac_of_range = None
        if k in bnds:
            lo,hi = bnds[k]
            # for log-searched conductances bounds often span orders of mag; use log if allpos & hi/lo large
            if allpos and lo>0 and hi/lo > 50:
                width = math.log10(hi)-math.log10(lo)
                span = math.log10(vals.max())-math.log10(vals.min())
                frac_of_range = span/width if width>0 else None
                bw=("log10", lo, hi)
            else:
                width = hi-lo
                frac_of_range = (rng/width) if width>0 else None
                bw=("lin", lo, hi)
        log10_span = float(math.log10(vals.max())-math.log10(vals.min())) if allpos else None
        cv = float(vals.std()/abs(mean)) if mean!=0 else None
        rows.append({
            "param": pname, "sectionlist": sl, "mech": mech,
            "values": [round(float(v),6) for v in vals],
            "min":float(vals.min()),"max":float(vals.max()),"mean":mean,
            "cv": None if cv is None else round(cv,4),
            "log10_span": None if log10_span is None else round(log10_span,4),
            "frac_of_search_range": None if frac_of_range is None else round(frac_of_range,4),
            "is_conductance": is_conductance(k),
            "has_bounds": k in bnds,
        })

    # rank pinned vs degenerate by frac_of_search_range (identifiability: how much of
    # the searched space the equally-good fits occupy). Only where bounds known.
    withrange = [r for r in rows if r["frac_of_search_range"] is not None]
    withrange_sorted = sorted(withrange, key=lambda r: r["frac_of_search_range"])
    # conductance-only ranking by log10 span (comparable to pilot's log-conductance class)
    cond = [r for r in rows if r["is_conductance"] and r["log10_span"] is not None]
    cond_sorted = sorted(cond, key=lambda r: r["log10_span"])

    # pairwise covariation across the (few) fits — HONESTLY labelled: with n=3/4 this
    # is descriptive only; correlations from 3-4 points are not inferential.
    # Build matrix of z-scored shared params that are positive (log) for a fair cov.
    pair_report = None
    if len(fits) >= 3:
        keys_pos = [k for k in shared if np.all(np.array([f[k] for f in fits])>0)]
        M = np.array([[math.log10(f[k]) for k in keys_pos] for f in fits])  # (nfit, nparam)
        # keep only params with nonzero variance
        var = M.var(axis=0)
        keep = var > 1e-12
        M = M[:, keep]; kp = [keys_pos[i] for i in range(len(keys_pos)) if keep[i]]
        Mz = (M - M.mean(0)) / (M.std(0)+1e-12)
        C = (Mz.T @ Mz) / M.shape[0]
        pairs=[]
        for i in range(len(kp)):
            for j in range(i+1,len(kp)):
                pairs.append((abs(C[i,j]), C[i,j], kp[i], kp[j]))
        pairs.sort(reverse=True)
        pair_report = [{"abs_r":round(a,4),"r":round(r,4),
                        "a":f"{ka[1]}.{ka[0]}","b":f"{kb[1]}.{kb[0]}"} for a,r,ka,kb in pairs[:15]]

    report["cells"][cell] = {
        "n_fits": len(fits),
        "configs": spec["configs"],
        "free_param_counts": {cfg: len(fits[i]) for i,cfg in enumerate(spec["configs"])},
        "n_shared_numeric_params": len(shared),
        "config_specific_param_slots": {c:len(v) for c,v in config_specific.items()},
        "config_specific_detail": config_specific,
        "most_pinned_by_search_fraction": [
            {"param":f"{r['sectionlist']}.{r['param']}","frac_range":r["frac_of_search_range"],
             "values":r["values"],"log10_span":r["log10_span"]} for r in withrange_sorted[:12]],
        "most_degenerate_by_search_fraction": [
            {"param":f"{r['sectionlist']}.{r['param']}","frac_range":r["frac_of_search_range"],
             "values":r["values"],"log10_span":r["log10_span"]} for r in withrange_sorted[-12:]],
        "conductances_tightest_first_log10span": [
            {"param":f"{r['sectionlist']}.{r['param']}","log10_span":r["log10_span"],
             "values":r["values"],"frac_range":r["frac_of_search_range"]} for r in cond_sorted[:15]],
        "descriptive_pairs_across_fits": pair_report,
        "all_rows": rows,
    }

json.dump(report, open(os.path.join(OUT,"multimodalfit_results.json"),"w"), indent=2)

# console summary
for cell, c in report["cells"].items():
    print("="*70)
    print(cell, "| n_fits=", c["n_fits"], "| configs=", c["configs"])
    print("  free-param counts:", c["free_param_counts"])
    print("  shared numeric params:", c["n_shared_numeric_params"])
    print("  --- MOST PINNED (smallest fraction of searched range) ---")
    for r in c["most_pinned_by_search_fraction"][:8]:
        print(f"    {r['param']:34s} frac_range={r['frac_range']:.3f}  log10span={r['log10_span']}  vals={r['values']}")
    print("  --- MOST DEGENERATE (largest fraction of searched range) ---")
    for r in c["most_degenerate_by_search_fraction"][-8:]:
        print(f"    {r['param']:34s} frac_range={r['frac_range']:.3f}  log10span={r['log10_span']}  vals={r['values']}")
    print("  --- conductances tightest-first (log10 span across fits) ---")
    for r in c["conductances_tightest_first_log10span"][:10]:
        print(f"    {r['param']:34s} log10span={r['log10_span']}  frac_range={r['frac_range']}  vals={r['values']}")
print("\nWROTE", os.path.join(OUT,"multimodalfit_results.json"))
