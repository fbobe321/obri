"""
EXP-NEURON-RECON full benchmark — PRE-REGISTRATION / manifest builder.

Builds frozen_manifest_full.json from the 30-cell Allen all-active corpus BEFORE
any fit. Everything here is DATA-ONLY (sweep enumeration, spike counting for
rheobase, repeat counting) — no model is fit, no held-out model score is read.

Pre-registered inclusion rule for the PRIMARY endpoint (held-out noise->noise Γ,
own AdEx vs WITHIN-TYPE population template):
  A cell is PRIMARY-ELIGIBLE iff
    (i)   n_noise1 >= 1                         (fit material for its own model)
    (ii)  n_noise2 >= 3                         (>=3 held-out seeds => >=3 reliability
                                                 pairs => bootstrap CI on the ceiling)
    (iii) a WITHIN-TYPE donor exists            (>=1 OTHER same-cre-line cell with
                                                 n_noise1 >= 1, to transplant)
  A PRIMARY-eligible cell is additionally RELIABILITY-VALID iff its Noise-2
  reliability-ceiling bootstrap 95% CI lower bound > 0 (its own frozen-noise
  response is reproducible above chance). This gate is computed from recorded
  repeats ONLY (model-free) in run_benchmark.py, and is pre-registered here.

Split-C (primary): fit on the first min(2, n_noise1) Noise-1 seeds (seed-DISJOINT
from the held-out Noise-2 seeds); predict ALL Noise-2 seeds. Reliability + per-cell
MDE from the Noise-2 repeats.

Split-A (secondary, rheobase-aware): rheobase computed per cell from Long-Square
spike onset; fit = suprathreshold steps from rheobase up to a mid-drive cut;
predict = higher steps with a 1-step gap (no amplitude overlap).
"""
import sys, json
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell

CATALOG = "experiments/data_acquisition/allen_celltypes_catalog.json"
OUT = "experiments/EXP-NEURON-RECON/frozen_manifest_full.json"

NOISE_EPOCH = (10.0, 21.0)   # frozen suprathreshold noise window (s); spikes live here
N1_FIT_MAX = 2               # fit on at most the first 2 Noise-1 seeds (bounds compute)
SPLITA_MIN_PRED = 2          # need >=2 held-out high-amp steps to run Split A


def spikes_in_step(cell, sw):
    """# spikes inside the main step window of a Long-Square sweep (data-only)."""
    s = cell.load_sweep(sw, decimate=5)
    st, en = Cell.step_window(s["i_pA"], s["dt_s"])
    return int(((s["spk_t_s"] > st) & (s["spk_t_s"] < en)).sum())


def build():
    cat = json.load(open(CATALOG))["cells"]
    # cre-line -> list of cells with n_noise1>=1 (potential donors)
    prof = {}
    for cid, meta in cat.items():
        c = Cell(cid)
        idx = c.index()
        by = {}
        for r in idx:
            by.setdefault(r["protocol"], []).append(r)
        n1 = sorted(r["sweep"] for r in by.get("Noise 1", []))
        n2 = sorted(r["sweep"] for r in by.get("Noise 2", []))
        ls = [r for r in by.get("Long Square", []) if r["amp_pa"] is not None]
        ls = sorted(ls, key=lambda r: r["amp_pa"])
        neg = [r["sweep"] for r in ls if r["amp_pa"] <= -5]
        prof[cid] = {
            "cre": meta["cre_line"], "layer": meta["cortical_layer"],
            "n_noise1": len(n1), "n_noise2": len(n2),
            "noise1_sweeps": n1, "noise2_sweeps": n2,
            "passive_fit_LS_neg": neg[:6],
            "_ls": ls,
        }
    # donors per cre-line
    donors = {}
    for cid, p in prof.items():
        donors.setdefault(p["cre"], [])
        if p["n_noise1"] >= 1:
            donors[p["cre"]].append(cid)

    manifest = {
        "generated": "2026-11-27",
        "corpus": "data/raw/allen_celltypes (30 mouse all-active cells)",
        "frozen_constants": {
            "primary_endpoint": "held-out Noise1->Noise2 (seed-disjoint) gamma "
                "coincidence factor; AdEx own-fit vs WITHIN-TYPE population template "
                "(mean over same-cre-line donor AdEx models, identical pipeline).",
            "gamma_delta_ms": 3.0,
            "noise_epoch_s": list(NOISE_EPOCH),
            "fit_target_dt_ms": 0.2, "score_target_dt_ms": 0.1,
            "spike_detection_threshold_mV": -20.0, "spike_refractory_ms": 2.0,
            "model_reset_threshold_VPEAK_mV": 0.0,
            "n1_fit_max_seeds": N1_FIT_MAX,
            "de_popsize": 6, "de_maxiter": 8, "seed": 20261127,
            "inclusion_primary": "n_noise1>=1 AND n_noise2>=3 AND within-type donor "
                "(same cre-line, other cell, n_noise1>=1) exists.",
            "reliability_valid_gate": "Noise-2 reliability-ceiling bootstrap 95% CI "
                "lower bound > 0 (computed model-free, before reading any fit score).",
            "within_type_template": "mean held-out gamma over ALL same-cre-line donor "
                "AdEx models (each fit on its own Noise-1, identical pipeline/budget).",
            "below_detection_rule": "|gamma_own - gamma_template| < per-cell MDE "
                "(1.96*sd/sqrt(n_pairs) of the Noise-2 reliability gamma).",
            "all_active_ceiling": "DEFERRED (pre-registered): a robust 30-morphology "
                "all-active NEURON runner exceeds the bounded CPU budget (4 cores, "
                "~45 min). Decisive bars = passive floor + within-type template, as in "
                "the pilot. All-active ceiling flagged as the key follow-up baseline.",
            "normalization_note": "All passive constants (C,gL,EL) fit from fit-split "
                "HYPERPOLARIZING Long-Square steps ONLY; held-out sweeps touch nothing "
                "in fit/selection/normalization. Gamma window + spike threshold fixed a "
                "priori. suprathreshold Vm is NOT a pass/fail channel (M2 ceiling).",
        },
        "cells": {},
    }

    primary = []
    for cid, p in prof.items():
        ls = p.pop("_ls")
        same = [d for d in donors[p["cre"]] if d != cid]
        has_donor = len(same) >= 1
        n1_ok = p["n_noise1"] >= 1
        n2_ok = p["n_noise2"] >= 3
        prim = n1_ok and n2_ok and has_donor

        # Split C
        splitC = None
        if n1_ok:
            fit_n1 = p["noise1_sweeps"][:N1_FIT_MAX]
            splitC = {
                "fit_Noise1": fit_n1,
                "predict_Noise2": p["noise2_sweeps"],
                "mde_repeats_Noise2": p["noise2_sweeps"],
            }

        # Split A (rheobase-aware) — compute rheobase from spike onset
        splitA = None
        sups = [r for r in ls if r["amp_pa"] > 5]
        rheobase = None
        if sups:
            c = Cell(cid)
            rheo_sw = None
            for r in sups:
                if spikes_in_step(c, r["sweep"]) >= 1:
                    rheobase = r["amp_pa"]; rheo_sw = r["sweep"]; break
            if rheobase is not None:
                # rheobase-aware: fit = lower (supra-rheobase) half spanning
                # rheobase->moderate; drop 1 gap step; predict = upper (higher drive).
                supra = [r for r in sups if r["amp_pa"] >= rheobase]
                if len(supra) >= 4:
                    half = len(supra) // 2
                    fit_steps = supra[:half]
                    gap = supra[half]
                    pred = supra[half + 1:]
                    if len(fit_steps) >= 2 and len(pred) >= SPLITA_MIN_PRED:
                        splitA = {
                            "rheobase_pa": round(rheobase, 1),
                            "fit_LS": [r["sweep"] for r in fit_steps],
                            "fit_amps": [round(r["amp_pa"], 0) for r in fit_steps],
                            "gap_excluded": [gap["sweep"]],
                            "predict_LS": [r["sweep"] for r in pred],
                            "predict_amps": [round(r["amp_pa"], 0) for r in pred],
                        }

        manifest["cells"][cid] = {
            "cre": p["cre"], "layer": p["layer"],
            "n_noise1": p["n_noise1"], "n_noise2": p["n_noise2"],
            "within_type_donors": same if has_donor else [],
            "passive_fit_LS_neg": p["passive_fit_LS_neg"],
            "primary_eligible": bool(prim),
            "exclusion_reason": (
                None if prim else
                ("; ".join(
                    ([] if n1_ok else ["no_noise1"]) +
                    ([] if n2_ok else [f"n_noise2={p['n_noise2']}<3"]) +
                    ([] if has_donor else ["no_within_type_donor"])
                ))),
            "is_donor_for_cre": p["n_noise1"] >= 1,
            "splitC": splitC,
            "splitA": splitA,
        }
        if prim:
            primary.append(cid)

    manifest["primary_eligible_cells"] = sorted(primary)
    manifest["n_primary_eligible"] = len(primary)
    # fit set = union of primary recipients + their within-type donors
    fitset = set(primary)
    for cid in primary:
        fitset.update(manifest["cells"][cid]["within_type_donors"])
    manifest["noise_fit_set"] = sorted(fitset)

    json.dump(manifest, open(OUT, "w"), indent=2, default=float)
    print("WROTE", OUT)
    print("primary-eligible:", len(primary), sorted(primary))
    print("noise fit set (own+donors):", len(fitset))
    for cid in sorted(manifest["cells"]):
        m = manifest["cells"][cid]
        tag = "PRIMARY" if m["primary_eligible"] else f"excl({m['exclusion_reason']})"
        print(f"  {cid} {m['cre']:16s} N1={m['n_noise1']} N2={m['n_noise2']} "
              f"splitA={'Y' if m['splitA'] else '-'} {tag}")


if __name__ == "__main__":
    build()
