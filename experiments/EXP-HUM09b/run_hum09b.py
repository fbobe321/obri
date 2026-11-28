#!/usr/bin/env python3
"""EXP-HUM09b — CORRECTED re-run of EXP-HUM09 (H01 cell-class-conditioned neuron priors).

WHY THIS EXISTS. EXP-HUM09 reported `class_effect = 0.0`, shuffled-null `p = 1.0` and read it as
an "honest negative." Independent verification (docs/research/HUMAN_MORPH_PRIORS.md §3) showed that
was a DEFINITIONAL IDENTITY, not a measurement: the per-cell fit ran scipy `least_squares` on an
INTEGER spike-count residual `len(sim(x)) - nbio`. A piecewise-constant objective has an all-zero
finite-difference Jacobian, so `least_squares` terminates at nfev=2 returning x0 UNCHANGED. Every
cell got the identical x0 -> class-prior == pooled-prior by construction -> effect == 0.0, p == 1.0.
Uninformative.

THE FIX (this file). Replace the broken gradient fit with a DERIVATIVE-FREE optimizer
(Nelder-Mead) on a CONTINUOUS loss: spike-count error + subthreshold-Vm RMSE + spike-timing
(1 - gamma coincidence). The continuous terms give the simplex a non-flat landscape, so per-cell
parameters actually MOVE and VARY across cells. This mirrors the N01/N02 voltage+spike-timing fit.
ACCEPTANCE GATE: cross-cell parameter spread must be > 0 before any class comparison is trusted;
if fits do not vary the test still cannot run and we say so.

The honesty scaffolding is REUSED UNCHANGED from EXP-HUM09 (it was sound):
  * leave-one-cell-out CV (a cell's own fit never predicts it; only its measured passive + a prior
    from OTHER cells);
  * shuffled-class null (rules out "class just = more/smaller flexible pools");
  * bootstrap CIs over cells + effect sizes;
  * H01(structure) vs DANDI 000023(function) = DIFFERENT specimens -> POPULATION-level class
    constraint only (K, proportions); per-cell label is a FUNCTIONAL E/I proxy (AP half-width),
    NOT an H01 structural label; human params only, no fly transfer.

Speed: downsample to 5 kHz + crop to the stimulus window + cap training sweeps so the
derivative-free fit stays light. Reads BOTH data/raw/dandi_000023/ and (if present)
data/raw/dandi_000023_extra/ to raise n. Raw NWBs are gitignored and NOT committed.

Run: .venv/bin/python experiments/EXP-HUM09b/run_hum09b.py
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
from scipy.optimize import minimize                             # noqa: E402

DATA_DIRS = [os.path.join(ROOT, "data", "raw", "dandi_000023"),
             os.path.join(ROOT, "data", "raw", "dandi_000023_extra")]
TARGET_RATE = 5000.0       # Hz — 5 kHz keeps the derivative-free fit light; dt=0.2 ms is fine
MAX_FIT_SWEEPS = 6         # cap training sweeps per cell for the fit (speed)
MAX_PRED_SWEEPS = 4        # cap suprathreshold sweeps used for held-out prediction (bounds null cost)
MAX_CELLS = 20             # cap usable cells (deterministic by id) to keep the permutation null light
RNG = np.random.default_rng(20261113)
N_PERM = 200               # shuffled-class permutations
N_BOOT = 2000              # bootstrap resamples over cells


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
        i_ds, v_ds = i_ds[:n], v_ds[:n]
        # crop to the stimulus window (+/- margins) so the sim loop is short
        head = int(0.05 * rate_ds)
        base = np.median(i_ds[:head]) if n > head else np.median(i_ds)
        act = np.where(np.abs(i_ds - base) > 5.0)[0]
        if len(act) > 0:
            a = max(0, act[0] - head)
            b = min(n, act[-1] + int(0.15 * rate_ds))
            i_ds, v_ds = i_ds[a:b], v_ds[a:b]
        bio_idx = traces.spike_indices_from_v(v_ds, rate_ds)
        out.append({"amp": round(s.amp_pA), "dt_s": 1.0 / rate_ds, "rate": rate_ds,
                    "i": i_ds, "v": v_ds, "nbio": int(len(bio_idx)), "bio_idx": bio_idx})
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


def _subset_for_fit(supra):
    """Up to MAX_FIT_SWEEPS suprathreshold sweeps spanning the amplitude range (sorted by amp)."""
    if len(supra) <= MAX_FIT_SWEEPS:
        return supra
    idx = np.linspace(0, len(supra) - 1, MAX_FIT_SWEEPS).round().astype(int)
    return [supra[i] for i in idx]


def _combined_loss(x, sim, train, lb, ub):
    """Continuous fit loss: spike-count error + subthreshold RMSE + spike-timing (1-gamma).

    The count term sets rheobase/gain; the smooth sub-RMSE and timing terms make the landscape
    non-flat so a derivative-free simplex actually moves (unlike the broken integer-only fit)."""
    xc = np.clip(x, lb, ub)
    pen = float(np.sum((x - xc) ** 2))          # soft bound penalty
    tot = pen
    for s in train:
        V, idx = sim(xc, s)
        tot += (len(idx) - s["nbio"]) ** 2
        sr = traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"])
        if sr == sr:
            tot += 0.3 * sr
        tot += 2.0 * (1.0 - traces.gamma_coincidence(s["bio_idx"], idx, s["rate"]))
    return tot


def _fit(sim, x0, lb, ub, maxfev):
    x0 = np.asarray(x0, float); lb = np.asarray(lb, float); ub = np.asarray(ub, float)
    r = minimize(lambda x: _combined_loss(x, sim, _fit.train, lb, ub), x0,
                 method="Nelder-Mead",
                 options={"maxfev": maxfev, "xatol": 1e-2, "fatol": 1e-2})
    return np.clip(r.x, lb, ub)


def fit_cell(sweeps, passive):
    """Fit AdEx(6) + LIF(3) spiking params to a cell's suprathreshold sweeps with a derivative-free
    optimizer on a continuous loss. Store threshold/reset as OFFSETS from EL so priors transfer
    across cells with different EL."""
    EL = passive.vrest_mV
    supra = [s for s in sweeps if s["nbio"] > 0]
    if len(supra) < 2:
        return None
    _fit.train = _subset_for_fit(supra)

    lif_sim = lambda x, s: traces.simulate_lif_trace(s["i"], s["dt_s"], passive, x[0], x[1], x[2])
    lif = _fit(lif_sim, [EL + 20, EL, 3.0], [EL + 2, EL - 10, 0.5], [EL + 45, EL + 5, 20.0],
               maxfev=70)
    adex_sim = lambda x, s: traces.simulate_adex_trace(s["i"], s["dt_s"], passive,
                                                       x[0], x[1], x[2], x[3], x[4], x[5])
    adex = _fit(adex_sim, [EL + 20, EL, 2.0, 1.0, 40.0, 100.0],
                [EL + 2, EL - 10, 0.5, 0.0, 0.0, 10.0],
                [EL + 45, EL + 5, 8.0, 10.0, 400.0, 600.0], maxfev=100)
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
    paths = []
    for d in DATA_DIRS:
        paths += sorted(glob.glob(os.path.join(d, "*.nwb")))
    cells = []
    seen = set()
    for p in paths:
        try:
            cell = nwb_loader.load_cell(p)
        except Exception:
            continue
        if str(cell.species).lower().replace(" ", "") not in ("homosapiens", "human"):
            continue
        if cell.specimen in seen:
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
        if pheno is None or pheno["ap_halfwidth_ms"] is None or pheno["n_supra"] < 2:
            continue
        fits = fit_cell(sws, passive)
        if fits is None:
            continue
        seen.add(cell.specimen)
        supra = [s for s in sws if s["nbio"] > 0]
        # cap sweeps used for PREDICTION (spanning the amplitude range) to bound null cost
        if len(supra) > MAX_PRED_SWEEPS:
            pick = np.linspace(0, len(supra) - 1, MAX_PRED_SWEEPS).round().astype(int)
            supra = [supra[i] for i in pick]
        cells.append({"id": cell.specimen, "species": cell.species, "passive": passive,
                      "pheno": pheno, "fits": fits, "supra": supra})

    # deterministic cap on n (by id) so the O(N_PERM*n) null stays light
    if len(cells) > MAX_CELLS:
        cells = sorted(cells, key=lambda c: c["id"])[:MAX_CELLS]
    n = len(cells)
    print(f"usable human cells: {n}  (from {len(paths)} NWBs across {len(DATA_DIRS)} dirs)")
    for c in cells:
        print(f"  {c['id']:>12}  hw={c['pheno']['ap_halfwidth_ms']:.2f}ms "
              f"max_rate={c['pheno']['max_rate_hz']:.1f}Hz  n_supra={c['pheno']['n_supra']}")
    if n < 4:
        print("too few usable cells for leave-one-out CV with classes."); return 1

    # ===== ACCEPTANCE GATE: fits must VARY across cells (the whole point of the fix) =====
    adex_mat = np.array([c["fits"]["adex_rel"] for c in cells])
    lif_mat = np.array([c["fits"]["lif_rel"] for c in cells])
    adex_spread = (adex_mat.max(0) - adex_mat.min(0))
    lif_spread = (lif_mat.max(0) - lif_mat.min(0))
    adex_std = adex_mat.std(0)
    print("\n=== FIT-VARIATION ACCEPTANCE GATE (must be > 0; the HUM09 bug made these all 0) ===")
    print("  AdEx param names: [vth-EL, vr-EL, DeltaT, a, b, tauw]")
    print(f"  AdEx cross-cell spread (max-min): {[round(float(x),3) for x in adex_spread]}")
    print(f"  AdEx cross-cell std:              {[round(float(x),3) for x in adex_std]}")
    print(f"  LIF  cross-cell spread (max-min): {[round(float(x),3) for x in lif_spread]}")
    fits_vary = bool(adex_spread.max() > 1e-6 and lif_spread.max() > 1e-6)
    print(f"  fits_vary = {fits_vary}")
    if not fits_vary:
        print("\nABORT: fits do NOT vary across cells -> the class comparison is still a "
              "definitional identity and cannot be run. (Same failure mode as HUM09.)")
        out_path = os.path.join(HERE, "result_hum09b.json")
        with open(out_path, "w") as fh:
            json.dump({"experiment": "EXP-HUM09b", "n_cells": n, "fits_vary": False,
                       "verdict": "DEGENERATE: fits did not vary; test cannot run."}, fh, indent=2)
        return 1

    # --- class assignment (K=2 from H01): narrow AP half-width => interneuron/inhibitory-leaning.
    hw = np.array([c["pheno"]["ap_halfwidth_ms"] for c in cells])
    frac_inh = 0.33
    k_inh = max(1, min(n - 1, int(round(frac_inh * n))))
    order = np.argsort(hw)
    inh_idx = set(order[:k_inh].tolist())
    classes = np.array([0 if i in inh_idx else 1 for i in range(n)])
    for i, c in enumerate(cells):
        c["cls"] = int(classes[i])
    n0, n1 = int((classes == 0).sum()), int((classes == 1).sum())
    print(f"\nclass split (K=2): {n0} inhib-like (narrow AP) / {n1} excit-like (wide AP)")
    sys.stdout.flush()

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
    result = {"experiment": "EXP-HUM09b", "n_cells": n,
              "corrects": "EXP-HUM09 (quarantined; fitting bug -> identity-by-construction)",
              "fit_method": ("Nelder-Mead (derivative-free) on continuous loss = spike-count err "
                             "+ 0.3*subthreshold_RMSE + 2*(1-gamma); 5 kHz; stimulus-window crop"),
              "fits_vary": True,
              "fit_variation": {
                  "adex_param_names": ["vth-EL", "vr-EL", "DeltaT", "a", "b", "tauw"],
                  "adex_cross_cell_spread": [round(float(x), 4) for x in adex_spread],
                  "adex_cross_cell_std": [round(float(x), 4) for x in adex_std],
                  "lif_cross_cell_spread": [round(float(x), 4) for x in lif_spread]},
              "cells": [{"id": c["id"], "cls": c["cls"],
                         "ap_halfwidth_ms": round(c["pheno"]["ap_halfwidth_ms"], 3),
                         "max_rate_hz": round(c["pheno"]["max_rate_hz"], 2),
                         "adex_rel": [round(x, 3) for x in c["fits"]["adex_rel"]],
                         "lif_rel": [round(x, 3) for x in c["fits"]["lif_rel"]]} for c in cells],
              "class_scheme": {"K": 2, "frac_inhib_like": frac_inh, "n_inhib_like": n0,
                               "n_excit_like": n1,
                               "basis": "AP half-width (functional E/I proxy); K & proportions from H01"},
              "models": {}}

    for model in models:
        rels_key = "adex_rel" if model == "AdEx" else "lif_rel"
        per_cell = []
        for i, c in enumerate(cells):
            others = tuple(j for j in range(n) if j != i)
            same = tuple(j for j in others if cells[j]["cls"] == c["cls"])
            if not same:
                same = others
            per_cell.append({"id": c["id"], "cls": c["cls"],
                             "pooled": metric_for(model, rels_key, i, others),
                             "class": metric_for(model, rels_key, i, same)})

        def effect(metric, invert=False):
            d = np.array([pc["pooled"][metric] - pc["class"][metric] for pc in per_cell])
            return -d if invert else d

        boot_ci, true_eff, eff_sd = {}, {}, {}
        for metric, invert in [("sub_rmse_mV", False), ("spike_count_mae", False), ("corr", True)]:
            d = effect(metric, invert)
            true_eff[metric] = float(np.mean(d))
            eff_sd[metric] = float(np.std(d, ddof=1)) if n > 1 else float("nan")
            bs = [np.mean(RNG.choice(d, size=n, replace=True)) for _ in range(N_BOOT)]
            boot_ci[metric] = [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]

        # --- shuffled-class null on sub_rmse improvement ---
        obs_eff = true_eff["sub_rmse_mV"]
        null_effs = []
        for _ in range(N_PERM):
            perm = RNG.permutation(classes)
            diffs = []
            for i in range(n):
                others = tuple(j for j in range(n) if j != i)
                same = tuple(j for j in others if perm[j] == perm[i])
                if not same:
                    same = others
                mp = metric_for(model, rels_key, i, others)["sub_rmse_mV"]
                mc = metric_for(model, rels_key, i, same)["sub_rmse_mV"]
                diffs.append(mp - mc)
            null_effs.append(float(np.mean(diffs)))
        null_effs = np.array(null_effs)
        p_perm = float((np.sum(null_effs >= obs_eff) + 1) / (N_PERM + 1))

        def med_over(metric, which):
            return float(np.median([pc[which][metric] for pc in per_cell]))

        # --- honest power: minimum detectable paired effect at 80% power (two-sided a=0.05) ---
        sd = eff_sd["sub_rmse_mV"]
        mde = float(2.8 * sd / np.sqrt(n)) if (sd == sd and n > 1) else float("nan")

        result["models"][model] = {
            "pooled_median": {m: round(med_over(m, "pooled"), 4)
                              for m in ("sub_rmse_mV", "corr", "spike_count_mae")},
            "class_median": {m: round(med_over(m, "class"), 4)
                             for m in ("sub_rmse_mV", "corr", "spike_count_mae")},
            "class_effect_mean": {m: round(v, 4) for m, v in true_eff.items()},
            "class_effect_sd": {m: round(v, 4) for m, v in eff_sd.items()},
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
                "n_perm": N_PERM},
            "power": {
                "metric": "sub_rmse_mV class effect",
                "per_cell_effect_sd_mV": round(sd, 4),
                "min_detectable_effect_80pct_mV": round(mde, 4),
                "observed_effect_mV": round(obs_eff, 4),
                "note": ("MDE = minimum per-cell mean effect resolvable at 80% power, two-sided "
                         "a=0.05, paired (~2.8*SD/sqrt(n)). If |observed| < MDE the study cannot "
                         "resolve an effect of the observed size -> UNDERPOWERED.")},
            "per_cell": per_cell,
        }
        print(f"\n[{model}] held-out (leave-one-cell-out) sub_rmse_mV: "
              f"pooled={med_over('sub_rmse_mV','pooled'):.2f}  class={med_over('sub_rmse_mV','class'):.2f}")
        print(f"  class effect (pooled-class, +=better) mean={true_eff['sub_rmse_mV']:+.3f} mV  "
              f"95%CI={[round(x,3) for x in boot_ci['sub_rmse_mV']]}  sd={sd:.3f}")
        print(f"  spike_count_mae effect mean={true_eff['spike_count_mae']:+.3f}  "
              f"95%CI={[round(x,3) for x in boot_ci['spike_count_mae']]}")
        print(f"  SHUFFLED-class null: obs={obs_eff:+.3f}  null_mean={null_effs.mean():+.3f}  "
              f"null_95pct={np.percentile(null_effs,95):+.3f}  p_perm={p_perm:.3f}")
        print(f"  POWER: per-cell effect SD={sd:.3f} mV -> min detectable effect @80%={mde:.3f} mV")

    # --- verdict ---
    adex = result["models"]["AdEx"]
    eff = adex["class_effect_mean"]["sub_rmse_mV"]
    ci = adex["class_effect_boot95ci"]["sub_rmse_mV"]
    p = adex["shuffled_null"]["p_perm_true_ge_null"]
    mde = adex["power"]["min_detectable_effect_80pct_mV"]
    beats_pooled = ci[0] > 0
    beats_null = p < 0.05
    underpowered = (mde == mde) and (abs(eff) < mde) and not (beats_pooled and beats_null)
    if beats_pooled and beats_null:
        verdict = ("POSITIVE: H01-informed cell-class conditioning improves held-out AdEx "
                   "generalization beyond BOTH the pooled prior (bootstrap CI excludes 0) AND the "
                   "shuffled-class null (p<0.05). Effect is real structure, not extra flexibility.")
    elif underpowered:
        verdict = (f"UNDERPOWERED: with n={n} cells the study cannot resolve a class effect of the "
                   f"observed size (|{eff:.3f}| mV < min detectable {mde:.3f} mV @80%). This is NOT "
                   "a 'no effect' claim; the data are too few to tell. Fits DO vary (bug fixed), so "
                   "the test is now valid in form but power-limited.")
    else:
        verdict = ("NEGATIVE/NULL: class-conditioning gain is not distinguishable from the "
                   "shuffled-class null -> extra flexibility, not structural information "
                   "(directionally consistent with HUM06's morphology negative).")
    result["verdict"] = verdict
    result["caveats"] = [
        "FIT FIXED: per-cell params now VARY (acceptance gate passed) -> class vs pooled is a real "
        "comparison, not the HUM09 identity-by-construction.",
        "H01 (structure) and DANDI 000023 (function) are DIFFERENT specimens -> population-level "
        "class structure (K, proportions) only; NO same-cell structure<->function.",
        "Per-cell class label is a FUNCTIONAL E/I proxy (AP half-width), NOT an H01 structural "
        "label; H01 contributes K and the ~2/3:1/3 excitatory:interneuron proportions.",
        "Leave-one-cell-out CV: a cell's own fit never predicts it; only its measured passive + a "
        "prior from other cells. Shuffled-class null + bootstrap CIs reported.",
        f"n={n} cells ({n0}/{n1} class split). Power reported explicitly (min detectable effect). "
        "Human params only (no fly transfer).",
    ]

    out_path = os.path.join(HERE, "result_hum09b.json")
    with open(out_path, "w") as fh:
        json.dump(result, fh, indent=2, default=float)
    print(f"\nVERDICT: {verdict}")
    print(f"wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
