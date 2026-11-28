"""
CONFIRM — frozen manifest builder for the pre-registered cre-line confirmation.

Builds confirm_manifest.json over the NEW all-active cells (disjoint from the held
30), using the SAME per-cell recipe as build_manifest_full.py (splitA rheobase-aware
long-square fit/predict; splitC held-out Noise-2; passive hyperpolarizing LS steps)
and the SAME model-free reliability gate as run_benchmark.py (Noise-2 pairwise gamma
ceiling bootstrap CI). EVERYTHING here is DATA-ONLY: no model is fit, no held-out
model score is read. Run BEFORE freezing CONFIRM_PREREG.md.

Pre-registered CONFIRM inclusion (identical in spirit to B1 primary, minus the
within-type-donor requirement which the PRIMARY Option-A test does not use):
  confirm_eligible iff
    (i)   n_noise2 >= 3                         (>=3 held-out Noise-2 seeds => >=3
                                                 reliability pairs => bootstrap CI)
    (ii)  splitA present                        (>=4 supra-rheobase LS steps, so the
                                                 Option-A long-square AdEx fit is well
                                                 defined EXACTLY as B1b)
    (iii) reliability-valid: Noise-2 ceiling bootstrap 95% CI lower bound > 0
                                                 (model-free, cell's frozen-noise
                                                 response reproducible above chance)
Htr3a vs non-Htr3a split is assigned here from the Allen cre line (frozen in advance).
"""
import sys, json, os
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell
from run_benchmark import load_noise, pairwise_reliability, DELTA_MS

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
CONFIRM_CATALOG = "experiments/data_acquisition/allactive_confirm_catalog.json"
HELD_CATALOG = "experiments/data_acquisition/allen_celltypes_catalog.json"
OUT = f"{AA}/confirm_manifest.json"

NOISE_EPOCH = (10.0, 21.0)
N1_FIT_MAX = 2
SPLITA_MIN_PRED = 2


def spikes_in_step(cell, sw):
    s = cell.load_sweep(sw, decimate=5)
    st, en = Cell.step_window(s["i_pA"], s["dt_s"])
    return int(((s["spk_t_s"] > st) & (s["spk_t_s"] < en)).sum())


def is_htr3a(cre):
    return bool(cre) and cre.startswith("Htr3a")


def build():
    cat = json.load(open(CONFIRM_CATALOG))["cells"]
    held = json.load(open(HELD_CATALOG))["cells"]
    held_ids = set(int(k) for k in held.keys())

    # donor pool (Option B secondary): held cells per cre line with a fitted noise AdEx
    # (ckpt_full present). Computed here for reference only; not a gating criterion.
    import glob
    fitted_held = set(os.path.basename(p).split("_")[0]
                      for p in glob.glob(f"{HERE}/ckpt_full/*_noisefit.json"))
    held_by_cre = {}
    for k, v in held.items():
        held_by_cre.setdefault(v.get("cre_line"), []).append(k)

    manifest = {
        "generated": "2026-11-27",
        "purpose": "pre-registered cre-line CONFIRMATION of RECON-B1b (non-Htr3a "
                   "all-active model-class advantage), NEW cells disjoint from held 30",
        "disjoint_check": {"held_n": len(held_ids)},
        "frozen_constants": {
            "primary_endpoint": "held-out Noise-2 gamma coincidence factor; PRIMARY "
                "comparison = all-active (shipped, not re-fit) vs refit-matched AdEx "
                "fit on LONG-SQUARE (Option A, exactly RECON-B1b refit_control.py).",
            "gamma_delta_ms": DELTA_MS, "noise_epoch_s": list(NOISE_EPOCH),
            "fit_target_dt_ms": 0.2, "score_target_dt_ms": 0.1,
            "sim_dt_ms_allactive": 0.025, "preroll_s": 1.0,
            "spike_detection_threshold_mV": -20.0, "spike_refractory_ms": 2.0,
            "de_popsize": 6, "de_maxiter": 8, "seed": 20261127,
            "inclusion": "n_noise2>=3 AND splitA present AND Noise-2 reliability-ceiling "
                "bootstrap 95% CI lower bound > 0 (model-free). Cre line (Htr3a vs non) "
                "assigned from Allen metadata, frozen before scoring.",
            "all_active_morphology": "non-superseded reconstruction SWC + shipped "
                "all-active fit.json, AllActiveUtils axon_type=truncated, NEURON 9.0.2.",
        },
        "cells": {},
    }

    eligible = []
    for cid, meta in cat.items():
        if int(cid) in held_ids:
            print("SKIP (already held):", cid); continue
        c = Cell(cid)
        idx = c.index()
        by = {}
        for r in idx:
            by.setdefault(r["protocol"], []).append(r)
        n1 = sorted(r["sweep"] for r in by.get("Noise 1", []))
        n2 = sorted(r["sweep"] for r in by.get("Noise 2", []))
        ls = [r for r in by.get("Long Square", []) if r["amp_pa"] is not None]
        ls = sorted(ls, key=lambda r: r["amp_pa"])
        neg = [r["sweep"] for r in ls if r["amp_pa"] <= -5][:6]
        cre = meta.get("cre_line")

        # splitC (held-out Noise-2)
        splitC = None
        if len(n1) >= 1:
            splitC = {"fit_Noise1": n1[:N1_FIT_MAX], "predict_Noise2": n2,
                      "mde_repeats_Noise2": n2}
        elif len(n2) >= 3:
            # Option A needs no noise-1; still define predict/mde from Noise-2
            splitC = {"fit_Noise1": [], "predict_Noise2": n2, "mde_repeats_Noise2": n2}

        # splitA (rheobase-aware long-square) — identical logic to build_manifest_full
        splitA = None
        sups = [r for r in ls if r["amp_pa"] > 5]
        rheobase = None
        if sups:
            for r in sups:
                if spikes_in_step(c, r["sweep"]) >= 1:
                    rheobase = r["amp_pa"]; break
            if rheobase is not None:
                supra = [r for r in sups if r["amp_pa"] >= rheobase]
                if len(supra) >= 4:
                    half = len(supra) // 2
                    fit_steps = supra[:half]; gap = supra[half]; pred = supra[half + 1:]
                    if len(fit_steps) >= 2 and len(pred) >= SPLITA_MIN_PRED:
                        splitA = {"rheobase_pa": round(rheobase, 1),
                                  "fit_LS": [r["sweep"] for r in fit_steps],
                                  "fit_amps": [round(r["amp_pa"], 0) for r in fit_steps],
                                  "gap_excluded": [gap["sweep"]],
                                  "predict_LS": [r["sweep"] for r in pred],
                                  "predict_amps": [round(r["amp_pa"], 0) for r in pred]}

        # reliability (model-free) on Noise-2 repeats
        rel = {"ceiling": None, "ci": None, "n_pairs": 0, "mde": None}
        if len(n2) >= 2:
            reps = [load_noise(c, sw, NOISE_EPOCH, 0.1) for sw in n2]
            rel = pairwise_reliability(reps)
        rel_valid = bool(rel.get("ci") and rel["ci"][0] > 0)

        donors = [d for d in held_by_cre.get(cre, []) if d in fitted_held]

        confirm_eligible = (len(n2) >= 3) and (splitA is not None) and rel_valid

        reason = []
        if len(n2) < 3:
            reason.append(f"n_noise2={len(n2)}<3")
        if splitA is None:
            reason.append("no_splitA(<4 supra-rheobase LS)")
        if not rel_valid:
            reason.append("reliability_CI_lo<=0" if rel.get("ci") else "no_reliability_CI")

        manifest["cells"][cid] = {
            "cre": cre, "layer": meta.get("layer") or meta.get("cortical_layer"),
            "htr3a": is_htr3a(cre), "n_noise1": len(n1), "n_noise2": len(n2),
            "passive_fit_LS_neg": neg, "splitA": splitA, "splitC": splitC,
            "reliability": {k: rel.get(k) for k in ("ceiling", "ci", "sd", "n_pairs", "mde")},
            "reliability_valid": rel_valid,
            "within_type_donors_held": donors,
            "confirm_eligible": confirm_eligible,
            "exclusion_reason": None if confirm_eligible else "; ".join(reason),
        }
        tag = "ELIGIBLE" if confirm_eligible else f"excl({'; '.join(reason)})"
        print(f"  {cid} {str(cre):18} N1={len(n1)} N2={len(n2)} "
              f"splitA={'Y' if splitA else '-'} relCI={rel.get('ci')} {tag}", flush=True)
        if confirm_eligible:
            eligible.append(cid)

    eligible.sort()
    manifest["confirm_eligible_cells"] = eligible
    manifest["n_confirm_eligible"] = len(eligible)
    nh = [c for c in eligible if manifest["cells"][c]["htr3a"]]
    nn = [c for c in eligible if not manifest["cells"][c]["htr3a"]]
    manifest["eligible_htr3a"] = nh
    manifest["eligible_non_htr3a"] = nn
    json.dump(manifest, open(OUT, "w"), indent=2, default=float)
    print(f"\nWROTE {OUT}")
    print(f"CONFIRM-ELIGIBLE: {len(eligible)}  non-Htr3a={len(nn)} {nn}  Htr3a={len(nh)} {nh}")


if __name__ == "__main__":
    build()
