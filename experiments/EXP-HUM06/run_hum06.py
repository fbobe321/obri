"""EXP-HUM06 — does MEASURED MORPHOLOGY beat a morphology-FREE point model on
held-out human ephys of the SAME cell?

For one Allen human neuron that has BOTH a reconstructed morphology (SWC) and
patch-clamp ephys of the SAME cell, we:

  1. build a MORPHOLOGY-CONSTRAINED model — the cell's own SWC loaded into NEURON
     (geometry/area MEASURED, not fit); fit only g_pas (to subthreshold sweeps)
     and soma+axon HH Na/K densities (to training spike counts);
  2. build the morphology-FREE AdEx point model (the EXP-HUM02 / N01-N02 baseline):
     measured whole-cell passive + 6 fitted spiking params, NO spatial structure;
  3. inject the SAME recorded current into both and predict the SAME held-out
     sweeps' voltage (interpolation split, as in EXP-HUM02).

Metrics per held-out sweep (median-aggregated): subthreshold-Vm correlation &
RMSE (spikes masked — the fair apples-to-apples fidelity, since HH spikes
overshoot to +40 mV while AdEx marks a 20 mV peak), Γ spike-coincidence, and
spike-count error. THE QUESTION: does measured structure improve held-out
prediction, or does the point model match it? Honest result either way.

SCOPE: held-out biological PREDICTION with a MEASURED structural constraint
(morphology) on the SAME cell — a real (if partial) structure+function pairing,
single-cell. E3 (true channel identities) stays not_evaluable — but MORPHOLOGY
is validated measured structure here, NOT a free parameter.

Run one cell:   .venv/bin/python experiments/EXP-HUM06/run_hum06.py 531526539
Run all (fan-out subprocess/cell):  .venv/bin/python experiments/EXP-HUM06/run_hum06.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

RAW = os.path.join(ROOT, "data", "raw", "allen_celltypes")
TARGET_RATE = 10000.0
DEFAULT_SPECIMENS = ["531526539", "488386504"]


def _load(specimen):
    import importlib.util
    spec = importlib.util.spec_from_file_location("al", os.path.join(HERE, "allen_loader.py"))
    al = importlib.util.module_from_spec(spec); spec.loader.exec_module(al)
    cell = al.load_allen_cell(os.path.join(RAW, f"{specimen}_ephys.nwb"), specimen=specimen)
    return cell


# -- metrics ---------------------------------------------------------------
def _sub_mask(v_bio, rate, bio_idx, mask_ms=3.0):
    mask = np.ones(len(v_bio), dtype=bool)
    half = int(mask_ms / 1e3 * rate)
    for s in bio_idx:
        mask[max(0, s - half):min(len(mask), s + half)] = False
    return mask


def eval_metrics(V_model, v_bio, rate, bio_idx, model_idx):
    from projectv.cellular import traces
    n = min(len(V_model), len(v_bio))
    vm, vb = V_model[:n], v_bio[:n]
    mask = _sub_mask(vb, rate, bio_idx)[:n]
    sub_rmse = traces.subthreshold_rmse(vm, vb, rate, bio_idx)
    if mask.sum() > 5 and np.std(vm[mask]) > 1e-6 and np.std(vb[mask]) > 1e-6:
        sub_corr = float(np.corrcoef(vm[mask], vb[mask])[0, 1])
    else:
        sub_corr = float("nan")
    full_rmse = float(np.sqrt(np.mean((vm - vb) ** 2)))
    nrmse = full_rmse / (np.std(vb) + 1e-9)
    gamma = traces.gamma_coincidence(bio_idx, model_idx, rate)
    return {"sub_corr": sub_corr, "sub_rmse_mV": float(sub_rmse),
            "nrmse": float(nrmse), "gamma": float(gamma),
            "n_bio": int(len(bio_idx)), "n_model": int(len(model_idx)),
            "count_err": int(abs(len(model_idx) - len(bio_idx)))}


def _agg(rows, key):
    vals = [r[key] for r in rows if r[key] == r[key]]
    return float(np.median(vals)) if vals else float("nan")


def run_one(specimen):
    from projectv.cellular import traces
    from projectv.living import reconstruction as rec
    from scipy.optimize import least_squares
    sys.path.insert(0, HERE)
    from morph_model import MorphologyConstrainedModel

    cell = _load(specimen)
    ls = cell.long_square_sweeps(min_dur_s=0.5)
    passive = rec.measure_passive(cell)

    # per-sweep identical crop/downsample fed to BOTH models
    def prep(s):
        i_ds, v_bio, r = MorphologyConstrainedModel.crop_downsample(s, TARGET_RATE)
        bio_idx = traces.spike_indices_from_v(v_bio, r)
        return {"amp": round(s.amp_pA), "i": i_ds, "v": v_bio, "r": r,
                "dt_s": 1.0 / r, "bio_idx": bio_idx, "nbio": len(bio_idx), "sweep": s}

    prepped = [prep(s) for s in ls]
    supra = [p for p in prepped if p["nbio"] > 0]
    sub = [p for p in prepped if p["nbio"] == 0 and p["sweep"].amp_pA < 0]
    if len(supra) < 4 or len(sub) < 2:
        return {"specimen": specimen, "error": f"insufficient sweeps supra={len(supra)} sub={len(sub)}"}

    # interpolation split (as EXP-HUM02): odd-indexed suprathreshold held out
    test = [p for i, p in enumerate(supra) if i % 2 == 1]
    train_supra = [p for i, p in enumerate(supra) if i % 2 == 0]
    train_sub = sub

    EL = passive.vrest_mV

    # --- morphology-constrained model ---
    swc = os.path.join(RAW, f"{specimen}_recon.swc")
    t0 = time.perf_counter()
    morph = MorphologyConstrainedModel(swc, vrest_mV=EL, target_rate_hz=TARGET_RATE)
    g_pas = morph.fit_g_pas([p["sweep"] for p in train_sub])
    spk = morph.fit_spiking(g_pas, [p["sweep"] for p in train_supra],
                            gna_grid=[0.08, 0.12, 0.18, 0.25, 0.35, 0.5, 0.7, 1.0],
                            gk_grid=[0.01, 0.02, 0.04, 0.07, 0.1, 0.15])
    morph_fit_s = time.perf_counter() - t0

    # --- morphology-free AdEx point model (EXP-HUM02 / N01-N02 baseline) ---
    vr = EL

    def fit_counts(sim, x0, lb, ub, nfev=60):
        def resid(x):
            return [len(sim(x, p)) - p["nbio"] for p in (train_sub + train_supra)]
        return least_squares(resid, x0, bounds=(lb, ub), max_nfev=nfev).x

    adex_sim = lambda x, p: traces.simulate_adex_trace(
        p["i"], p["dt_s"], passive, x[0], x[1], x[2], x[3], x[4], x[5])[1]
    t1 = time.perf_counter()
    adex = fit_counts(adex_sim, [EL + 20, vr, 2.0, 1.0, 40.0, 100.0],
                      [EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                      [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0])
    adex_fit_s = time.perf_counter() - t1

    # --- evaluate both on the SAME held-out sweeps ---
    morph_rows, adex_rows = [], []
    for p in test:
        Vm, idx_m, _, _ = morph.simulate(p["sweep"], spk["g_pas_S_cm2"], spk["gnabar"], spk["gkbar"])
        m = eval_metrics(Vm, p["v"], p["r"], p["bio_idx"], idx_m)
        m["amp"] = p["amp"]; morph_rows.append(m)

        Va, idx_a = traces.simulate_adex_trace(p["i"], p["dt_s"], passive, *adex)
        a = eval_metrics(Va, p["v"], p["r"], p["bio_idx"], idx_a)
        a["amp"] = p["amp"]; adex_rows.append(a)

    def summarize(rows):
        return {k: round(_agg(rows, k), 3) for k in
                ("sub_corr", "sub_rmse_mV", "nrmse", "gamma", "count_err")}

    result = {
        "experiment": "EXP-HUM06",
        "specimen": specimen, "species": cell.species, "age": cell.age,
        "dataset": "Allen Cell Types Database (same-cell SWC morphology + ephys)",
        "morphology": {
            "swc": os.path.basename(swc), "n_sections": morph.n_sections,
            "n_active_sections": morph.n_active,
            "total_area_um2": round(morph.total_area_um2, 1),
            "implied_C_at_cm1_pF": round(morph.total_area_um2 * 1e-8 * 1.0 * 1e6, 1),
            "measured": True, "role": "MEASURED structural constraint (not fit)"},
        "measured_passive": {k: round(float(v), 3) for k, v in passive.__dict__.items()},
        "measured_C_pF": round(passive.C_pF, 1),
        "split": {"n_train_sub": len(train_sub), "n_train_supra": len(train_supra),
                  "n_heldout": len(test),
                  "train_amps": sorted(p["amp"] for p in train_sub + train_supra),
                  "heldout_amps": sorted(p["amp"] for p in test)},
        "morph_model": {
            "fit_params": ["g_pas", "gnabar", "gkbar"], "n_fit_params": 3,
            "g_pas_S_cm2": spk["g_pas_S_cm2"], "gnabar_S_cm2": spk["gnabar"],
            "gkbar_S_cm2": spk["gkbar"], "train_count_err": spk["train_count_err"],
            "fit_seconds": round(morph_fit_s, 1),
            "heldout": summarize(morph_rows), "per_sweep": morph_rows},
        "adex_point_model": {
            "fit_params": ["vth", "vreset", "DeltaT", "a", "b", "tauw"], "n_fit_params": 6,
            "params": {k: round(float(v), 3) for k, v in zip(
                ["vth_mV", "vreset_mV", "DeltaT_mV", "a_nS", "b_pA", "tauw_ms"], adex)},
            "morphology": "NONE (point model)", "fit_seconds": round(adex_fit_s, 2),
            "heldout": summarize(adex_rows), "per_sweep": adex_rows},
        "scope": ("Held-out biological PREDICTION (electrical) on ONE real human neuron with a "
                  "MEASURED morphological constraint (its own SWC). Morphology is validated "
                  "measured structure, NOT a free parameter. E3 (true channel identities) remains "
                  "not_evaluable: the cell's real channels/kinetics are unknown (squid-HH used). "
                  "Single-cell, not circuit."),
    }
    # verdict
    mm, am = result["morph_model"]["heldout"], result["adex_point_model"]["heldout"]
    result["verdict"] = {
        "morph_sub_rmse_mV": mm["sub_rmse_mV"], "adex_sub_rmse_mV": am["sub_rmse_mV"],
        "morph_better_sub_rmse": mm["sub_rmse_mV"] < am["sub_rmse_mV"],
        "morph_sub_corr": mm["sub_corr"], "adex_sub_corr": am["sub_corr"],
        "morph_count_err": mm["count_err"], "adex_count_err": am["count_err"],
    }
    return result


def main(argv):
    specimens = argv or DEFAULT_SPECIMENS
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    if len(specimens) == 1:
        res = run_one(specimens[0])
        out = os.path.join(HERE, "results", f"result_{specimens[0]}.json")
        with open(out, "w") as fh:
            json.dump(res, fh, indent=2, default=float)
        _print(res)
        print(f"wrote {os.path.relpath(out, ROOT)}")
        return 0
    # fan out one subprocess per specimen (clean NEURON namespace each)
    all_res = []
    for sid in specimens:
        print(f"\n=== specimen {sid} (subprocess) ===")
        r = subprocess.run([sys.executable, os.path.abspath(__file__), sid],
                           cwd=ROOT, capture_output=True, text=True)
        sys.stdout.write(r.stdout)
        if r.returncode != 0:
            sys.stderr.write(r.stderr[-2000:])
        p = os.path.join(HERE, "results", f"result_{sid}.json")
        if os.path.exists(p):
            all_res.append(json.load(open(p)))
    summ = os.path.join(HERE, "results", "summary.json")
    with open(summ, "w") as fh:
        json.dump({"experiment": "EXP-HUM06", "cells": [
            {"specimen": r.get("specimen"), "verdict": r.get("verdict"),
             "morph_heldout": r.get("morph_model", {}).get("heldout"),
             "adex_heldout": r.get("adex_point_model", {}).get("heldout")}
            for r in all_res]}, fh, indent=2, default=float)
    print(f"\nwrote {os.path.relpath(summ, ROOT)}  ({len(all_res)} cells)")
    return 0


def _print(res):
    if "error" in res:
        print(f"specimen {res['specimen']}: ERROR {res['error']}"); return
    print(f"\nspecimen {res['specimen']} ({res['species']}, {res['age']})")
    m = res["morphology"]
    print(f"  morphology: {m['n_sections']} sections ({m['n_active_sections']} active), "
          f"area {m['total_area_um2']:.0f}um^2 -> {m['implied_C_at_cm1_pF']:.0f}pF @cm=1 "
          f"(measured C={res['measured_C_pF']:.0f}pF)")
    sp = res["split"]
    print(f"  split: train sub={sp['n_train_sub']} supra={sp['n_train_supra']}, "
          f"held-out={sp['n_heldout']} (amps {sp['heldout_amps']})")
    mm, am = res["morph_model"], res["adex_point_model"]
    print(f"  {'model':<22}{'sub_corr':>9}{'sub_rmse':>9}{'nrmse':>7}{'gamma':>7}{'cnt_err':>8}{'params':>7}")
    for name, d in [("morphology-constrained", mm), ("AdEx (morphology-FREE)", am)]:
        h = d["heldout"]
        print(f"  {name:<22}{h['sub_corr']:>9.3f}{h['sub_rmse_mV']:>9.2f}{h['nrmse']:>7.2f}"
              f"{h['gamma']:>7.3f}{h['count_err']:>8.1f}{d['n_fit_params']:>7}")
    v = res["verdict"]
    print(f"  VERDICT: morphology {'BEATS' if v['morph_better_sub_rmse'] else 'does NOT beat'} "
          f"AdEx on held-out sub-RMSE ({v['morph_sub_rmse_mV']:.2f} vs {v['adex_sub_rmse_mV']:.2f} mV)")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
