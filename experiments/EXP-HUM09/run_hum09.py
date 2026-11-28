#!/usr/bin/env python3
"""EXP-HUM09 — does H01 cell-CLASS conditioning improve HELD-OUT human-neuron generalization?

FRAMING (reads against a known negative). EXP-HUM06 showed MEASURED per-cell morphology does
NOT beat an AdEx point model for held-out SAME-cell voltage. HUM09 does NOT retest that. The new
POPULATION-level question: does conditioning the neuron-ladder PARAMETER PRIOR on CELL CLASS
(the structural organizing principle H01 establishes: human cortex = a few classes with a
dominant excitatory-axon-leaning fraction + an interneuron-leaning minority) improve prediction
of a NEW, never-fit cell vs a class-AGNOSTIC pooled prior — and is any gain REAL structure
(beats a SHUFFLED-class null) rather than just smaller/more-flexible prior pools?

STRICT honesty (baked in):
  * H01 (structure) and DANDI 000023 (function) are DIFFERENT specimens. Cells CANNOT get an
    H01 same-cell structural label. H01 supplies only K (how many classes) and the proportions.
    The per-cell class label is a FUNCTIONAL E/I proxy (AP half-width + max rate, from each
    cell's own sweeps). So this tests cell-class as a STRUCTURAL ORGANIZING PRINCIPLE via the
    best available (functional) proxy — NOT same-cell structure<->function (no data supports it).
  * LEAVE-ONE-CELL-OUT CV: a held-out cell's own fitted spiking params are NEVER used to predict
    it. Only its MEASURED passive (gL,C,EL) + a prior from OTHER cells. Genuine cross-cell transfer.
  * SHUFFLED-class null: random same-size class partitions. If true-class gain <= shuffled gain,
    the "improvement" is just extra flexibility, not structural information.
  * Bootstrap CIs over cells + effect sizes, not just direction. Human params only (no fly).

Run: .venv/bin/python experiments/EXP-HUM09/run_hum09.py
"""
from __future__ import annotations

import glob
import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nwb_loader, reconstruction as rec   # noqa: E402
from projectv.cellular import traces                            # noqa: E402
from scipy.optimize import least_squares                        # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0
RNG = np.random.default_rng(20261113)
N_PERM = 400          # shuffled-class permutations
N_BOOT = 2000         # bootstrap resamples over cells


# ----------------------------------------------------------------- load + fit per cell
def load_sweeps(cell, max_dur_s=2.5):
    pos = [s for s in cell.long_square_sweeps(min_dur_s=0.5) if 0.5 <= s.dur_s <= max_dur_s]
    if not pos:
        return None, []
    bins: dict = {}
    for s in pos:
        bins.setdefault(round(s.dur_s, 1), []).append(s)
    dur = max(bins, key=lambda d: sum(len(s.spike_times_s()) > 0 for s in bins[d]))
    sws = sorted(bins[dur], key=lambda s: s.amp_pA)
    out = []
    for s in sws:
        factor = max(1, int(round(s.rate_hz / TARGET_RATE)))
        rate_ds = s.rate_hz / factor
        i_ds = np.asarray(s.i_pA[::factor], float)
        v_ds = np.asarray(s.v_mV[::factor], float)
        n = min(len(i_ds), len(v_ds))
        bio_idx = traces.spike_indices_from_v(v_ds[:n], rate_ds)
        out.append({"amp": round(s.amp_pA), "dt_s": 1.0 / rate_ds, "rate": rate_ds,
                    "i": i_ds[:n], "v": v_ds[:n], "nbio": int(len(bio_idx)),
                    "bio_idx": bio_idx})
    return dur, out


def ap_halfwidth_ms(v, rate, bio_idx):
    """Median AP half-width (ms) across spikes in a sweep. Narrow => interneuron-like."""
    if len(bio_idx) == 0:
        return None
    widths = []
    for k in bio_idx:
        k = int(k)
        w0 = max(0, k - int(0.004 * rate)); w1 = min(len(v), k + int(0.004 * rate))
        seg = v[w0:w1]
        if len(seg) < 3:
            continue
        peak = seg.max(); base = np.percentile(seg, 20)
        half = base + 0.5 * (peak - base)
        above = np.where(seg >= half)[0]
        if len(above) >= 2:
            widths.append((above[-1] - above[0]) / rate * 1e3)
    return float(np.median(widths)) if widths else None


def phenotype(sweeps, passive):
    """Functional E/I-proxy features from a cell's OWN sweeps (disclosed; shuffled-null guards)."""
    supra = [s for s in sweeps if s["nbio"] > 0]
    if not supra:
        return None
    top = max(supra, key=lambda s: s["nbio"])
    hw = ap_halfwidth_ms(top["v"], top["rate"], top["bio_idx"])
    max_rate = max(s["nbio"] / (len(s["i"]) * s["dt_s"]) for s in supra)
    return {"ap_halfwidth_ms": hw, "max_rate_hz": max_rate, "n_supra": len(supra)}


def fit_cell(sweeps, passive):
    """Fit AdEx (6) + LIF (3) spiking params to a cell's suprathreshold spike counts.
    Store threshold/reset as OFFSETS from EL so priors transfer across cells with different EL."""
    EL = passive.vrest_mV
    train = [s for s in sweeps if s["nbio"] > 0]
    if len(train) < 2:
        return None

    def fit(sim, x0, lb, ub, nfev=60):
        def resid(x):
            return [len(sim(x, s)) - s["nbio"] for s in train]
        return least_squares(resid, x0, bounds=(lb, ub), max_nfev=nfev).x

    lif_sim = lambda x, s: traces.simulate_lif_trace(s["i"], s["dt_s"], passive, x[0], x[1], x[2])[1]
    lif = fit(lif_sim, [EL + 20, EL, 3.0], [EL + 2, EL - 10, 0.5], [EL + 45, EL + 5, 20.0])
    adex_sim = lambda x, s: traces.simulate_adex_trace(s["i"], s["dt_s"], passive,
                                                       x[0], x[1], x[2], x[3], x[4], x[5])[1]
    adex = fit(adex_sim, [EL + 20, EL, 2.0, 1.0, 40.0, 100.0],
               [EL + 2, EL - 10, 0.5, 0.0, 0.0, 10.0],
               [EL + 45, EL + 5, 8.0, 10.0, 400.0, 600.0])
    # offsets from EL for transferable params
    return {
        "adex_rel": [adex[0] - EL, adex[1] - EL, adex[2], adex[3], adex[4], adex[5]],
        "lif_rel": [lif[0] - EL, lif[1] - EL, lif[2]],
    }


# ----------------------------------------------------------------- prediction from a prior
def predict_with_prior(model, prior_rel, passive, supra):
    """Predict a held-out cell's suprathreshold sweeps using prior spiking params (offsets from
    EL) + the cell's OWN measured passive. Returns median sub-RMSE, corr, spike-count MAE."""
    EL = passive.vrest_mV
    subr, corr, scerr = [], [], []
    for s in supra:
        if model == "AdEx":
            vth, vr = EL + prior_rel[0], EL + prior_rel[1]
            V, idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive, vth, vr,
                                                prior_rel[2], prior_rel[3], prior_rel[4], prior_rel[5])
        else:
            vth, vr = EL + prior_rel[0], EL + prior_rel[1]
            V, idx = traces.simulate_lif_trace(s["i"], s["dt_s"], passive, vth, vr, prior_rel[2])
        subr.append(traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"]))
        c = np.corrcoef(V, s["v"])[0, 1] if np.std(V) > 1e-9 else 0.0
        corr.append(0.0 if np.isnan(c) else c)
        scerr.append(abs(int(len(idx)) - s["nbio"]))
    med = lambda a: float(np.median([x for x in a if x == x])) if a else float("nan")
    return {"sub_rmse_mV": med(subr), "corr": med(corr), "spike_count_mae": float(np.mean(scerr))}


def prior_mean(rels):
    return list(np.mean(np.array(rels), axis=0))


# ----------------------------------------------------------------- main
def main() -> int:
    paths = sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb")))
    cells = []
    for p in paths:
        try:
            cell = nwb_loader.load_cell(p)
        except Exception:
            continue
        dur, sws = load_sweeps(cell)
        if not sws:
            continue
        try:
            passive = rec.measure_passive(cell)
        except Exception:
            continue
        if not (10.0 <= passive.rin_Mohm <= 2000.0 and 3.0 <= passive.tau_ms <= 150.0):
            continue
        pheno = phenotype(sws, passive)
        fits = fit_cell(sws, passive)
        if pheno is None or fits is None or pheno["ap_halfwidth_ms"] is None:
            continue
        if pheno["n_supra"] < 2:
            continue
        supra = [s for s in sws if s["nbio"] > 0]
        cells.append({"id": cell.specimen, "species": cell.species, "passive": passive,
                      "pheno": pheno, "fits": fits, "supra": supra})

    n = len(cells)
    print(f"usable cells: {n}")
    for c in cells:
        print(f"  {c['id']:>12}  hw={c['pheno']['ap_halfwidth_ms']:.2f}ms "
              f"max_rate={c['pheno']['max_rate_hz']:.1f}Hz  n_supra={c['pheno']['n_supra']}")
    if n < 4:
        print("too few usable cells for leave-one-out CV with classes."); return 1

    # --- class assignment (K=2 from H01): narrow AP half-width => interneuron/inhibitory-leaning.
    # H01 proportions (axon/excitatory-leaning ~64-79% vs interneuron-leaning ~21-36%) set the
    # split fraction: label the narrowest ~1/3 as inhibitory-like, rest excitatory-like.
    hw = np.array([c["pheno"]["ap_halfwidth_ms"] for c in cells])
    frac_inh = 0.33                      # H01 interneuron-leaning minority fraction
    k_inh = max(1, min(n - 1, int(round(frac_inh * n))))
    order = np.argsort(hw)               # ascending half-width
    inh_idx = set(order[:k_inh].tolist())
    classes = np.array([0 if i in inh_idx else 1 for i in range(n)])  # 0=inhib-like,1=excit-like
    for i, c in enumerate(cells):
        c["cls"] = int(classes[i])
    print(f"class split (K=2): {int((classes==0).sum())} inhib-like (narrow AP) / "
          f"{int((classes==1).sum())} excit-like (wide AP)")

    sys.stdout.flush()
    # ---- memoized cross-cell predictor: metric for held-out cell i given a DONOR set.
    # Many permutations yield identical donor subsets -> cache on (model, i, frozenset(donors)).
    _cache: dict = {}

    def metric_for(model, rels_key, i, donors):
        key = (model, i, donors)
        hit = _cache.get(key)
        if hit is not None:
            return hit
        prior = prior_mean([cells[j]["fits"][rels_key] for j in donors])
        m = predict_with_prior(model, prior, cells[i]["passive"], cells[i]["supra"])
        _cache[key] = m
        return m

    models = ["AdEx", "LIF"]
    result = {"experiment": "EXP-HUM09", "n_cells": n,
              "cells": [{"id": c["id"], "cls": c["cls"],
                         "ap_halfwidth_ms": round(c["pheno"]["ap_halfwidth_ms"], 3),
                         "max_rate_hz": round(c["pheno"]["max_rate_hz"], 2)} for c in cells],
              "class_scheme": {"K": 2, "frac_inhib_like": frac_inh,
                               "basis": "AP half-width (functional E/I proxy); K & proportions from H01"},
              "models": {}}

    for model in models:
        rels_key = "adex_rel" if model == "AdEx" else "lif_rel"
        # leave-one-cell-out: pooled vs true-class priors
        per_cell = []
        for i, c in enumerate(cells):
            others = tuple(j for j in range(n) if j != i)
            same = tuple(j for j in others if cells[j]["cls"] == c["cls"])
            if not same:                 # degenerate: no same-class donor -> fall back to pooled
                same = others
            m_pool = metric_for(model, rels_key, i, others)
            m_cls = metric_for(model, rels_key, i, same)
            per_cell.append({"id": c["id"], "cls": c["cls"],
                             "pooled": m_pool, "class": m_cls})

        def effect(metric, invert=False):
            # improvement = pooled - class  (positive => class-conditioning helps; lower rmse/mae)
            d = np.array([pc["pooled"][metric] - pc["class"][metric] for pc in per_cell])
            if invert:   # for corr, higher is better => improvement = class - pooled
                d = -d
            return d

        boot_ci = {}
        true_eff = {}
        for metric, invert in [("sub_rmse_mV", False), ("spike_count_mae", False), ("corr", True)]:
            d = effect(metric, invert)
            true_eff[metric] = float(np.mean(d))
            # bootstrap over cells
            bs = [np.mean(RNG.choice(d, size=n, replace=True)) for _ in range(N_BOOT)]
            boot_ci[metric] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

        # --- shuffled-class null: random same-size partitions; class effect on sub_rmse ---
        obs_eff = true_eff["sub_rmse_mV"]
        null_effs = []
        for _ in range(N_PERM):
            perm = RNG.permutation(classes)
            diffs = []
            for i, c in enumerate(cells):
                others = tuple(j for j in range(n) if j != i)
                same = tuple(j for j in others if perm[j] == perm[i])
                if not same:
                    same = others
                mp = metric_for(model, rels_key, i, others)["sub_rmse_mV"]
                mc = metric_for(model, rels_key, i, same)["sub_rmse_mV"]
                diffs.append(mp - mc)
            null_effs.append(float(np.mean(diffs)))
        null_effs = np.array(null_effs)
        # p = P(null class-effect >= observed true class-effect)
        p_perm = float((np.sum(null_effs >= obs_eff) + 1) / (N_PERM + 1))

        # absolute held-out performance (median over cells) for context
        def med_over(metric, which):
            return float(np.median([pc[which][metric] for pc in per_cell]))
        result["models"][model] = {
            "pooled_median": {m: round(med_over(m, "pooled"), 4)
                              for m in ("sub_rmse_mV", "corr", "spike_count_mae")},
            "class_median": {m: round(med_over(m, "class"), 4)
                             for m in ("sub_rmse_mV", "corr", "spike_count_mae")},
            "class_effect_mean": {m: round(v, 4) for m, v in true_eff.items()},
            "class_effect_boot95ci": {m: [round(x, 4) for x in ci] for m, ci in boot_ci.items()},
            "effect_sign_note": ("positive sub_rmse_mV/spike_count_mae effect = class BETTER "
                                 "(lower error); positive corr effect = class BETTER (higher corr)"),
            "shuffled_null": {
                "metric": "sub_rmse_mV improvement (pooled - class)",
                "observed_class_effect": round(obs_eff, 4),
                "null_mean": round(float(null_effs.mean()), 4),
                "null_sd": round(float(null_effs.std()), 4),
                "null_95pct": round(float(np.percentile(null_effs, 95)), 4),
                "p_perm_true_ge_null": round(p_perm, 4),
                "n_perm": N_PERM,
            },
            "per_cell": per_cell,
        }
        print(f"\n[{model}] held-out (leave-one-cell-out) sub_rmse_mV: "
              f"pooled={med_over('sub_rmse_mV','pooled'):.2f}  class={med_over('sub_rmse_mV','class'):.2f}")
        print(f"  class effect (pooled-class, +=better) mean={true_eff['sub_rmse_mV']:+.3f} mV  "
              f"95%CI={[round(x,3) for x in boot_ci['sub_rmse_mV']]}")
        print(f"  spike_count_mae effect mean={true_eff['spike_count_mae']:+.3f}  "
              f"95%CI={[round(x,3) for x in boot_ci['spike_count_mae']]}")
        print(f"  SHUFFLED-class null: obs={obs_eff:+.3f}  null_mean={null_effs.mean():+.3f}  "
              f"null_95pct={np.percentile(null_effs,95):+.3f}  p_perm={p_perm:.3f}")

    # --- verdict ---
    adex = result["models"]["AdEx"]
    eff = adex["class_effect_mean"]["sub_rmse_mV"]
    ci = adex["class_effect_boot95ci"]["sub_rmse_mV"]
    p = adex["shuffled_null"]["p_perm_true_ge_null"]
    beats_pooled = ci[0] > 0                 # CI excludes 0 in the "class better" direction
    beats_null = p < 0.05
    if beats_pooled and beats_null:
        verdict = ("POSITIVE: H01-informed cell-class conditioning improves held-out AdEx "
                   "generalization beyond the pooled prior AND the shuffled-class null.")
    elif eff > 0 and not beats_null:
        verdict = ("NEGATIVE/NULL: any class-conditioning gain is NOT distinguishable from the "
                   "shuffled-class null -> extra flexibility, not structural information "
                   "(consistent with HUM06's morphology negative).")
    else:
        verdict = ("NEGATIVE: H01 cell-class conditioning does NOT improve held-out single-neuron "
                   "electrical generalization (consistent with HUM06's morphology negative).")
    result["verdict"] = verdict
    result["caveats"] = [
        "H01 (structure) and DANDI 000023 (function) are DIFFERENT specimens -> population-level "
        "class structure (K, proportions) only; NO same-cell structure<->function (mirrors the "
        "fly R-grade problem).",
        "Per-cell class label is a FUNCTIONAL E/I proxy (AP half-width), NOT an H01 structural "
        "label; H01 contributes K and the ~2/3:1/3 excitatory:interneuron proportions.",
        "Leave-one-cell-out CV: a cell's own fit never predicts it; only its measured passive + "
        "a prior from other cells.",
        f"Small n ({n} cells) -> low power; CIs/effect sizes/permutation null reported, not just "
        "direction. Human params only (no fly transfer).",
    ]

    out_path = os.path.join(HERE, "result_hum09.json")
    with open(out_path, "w") as fh:
        json.dump(result, fh, indent=2, default=float)
    print(f"\nVERDICT: {verdict}")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
