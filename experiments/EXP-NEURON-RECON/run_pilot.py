"""
EXP-NEURON-RECON pilot runner (harness-validation + MDE freeze on 2 HELD HUMAN cells).

Order of operations (enforces the pre-registration discipline):
  1. FREEZE the per-cell/per-split sweep manifest -> frozen_manifest.json
     (explicit sweep IDs; Split-A no-overlap gap; Split-C seed-disjoint;
      fit-only normalization constants listed).
  2. Compute per-split MDE from the MATCHING protocol's HELD-OUT repeats, with a
     bootstrap CI on the reliability ceiling.  *** BEFORE any fit ***.
  3. Fit AdEx per cell per split (passive prefit + spiking fit on TRAIN only).
  4. Predict held-out sweeps; score primary Γ + subthreshold Vm RMSE + f-I(SplitA).
  5. Baselines per split: (a) passive floor, (b) within-cell trivial null,
     (c) population-template (the OTHER cell's fitted AdEx, identical pipeline).
     (d) Allen GLIF: reported separately (shipped per-cell config not on disk,
         no-download pilot bound) -> see PILOT_RESULT.md.

CPU only. NEURON 9.0.2 pinned (biophysical leg optional, not run here).
Writes results.json; PILOT_RESULT.md is rendered by render_result.py.
"""
import json, time, sys
import numpy as np
from loader import Cell
import adex

DELTA_MS = 3.0            # Γ coincidence window (2-4 ms band; frozen at 3)
FIT_DEC = 10             # decimation for fitting (dt=0.2 ms)
SCORE_DEC = 5           # decimation for scoring (dt=0.1 ms)
NOISE_EPOCH = (9.0, 21.0)  # suprathreshold noise epoch (spikes live here; the
                           # Allen noise protocol has a ~10 s subthreshold lead-in)
SEED = 20261127
rng = np.random.default_rng(SEED)

# ----------------------------------------------------------------- MANIFEST
# Explicit, frozen sweep IDs (enumerated from the NWBs 2026-11-27).
MANIFEST = {
  "488386504": {
    "passive_fit_LS_neg": [23, 24, 25, 26, 27, 28],
    "splitA": {
      "fit_LS_le150": [29, 30, 31, 32, 33, 34, 35, 36, 44, 45, 46, 47],
      "predict_LS_ge190": [38, 39, 40, 41, 42],
      "gap_excluded": [37, 43],
      "mde_repeats_150pA": [36, 44, 45, 46, 47],
    },
    "splitB": {
      "fit_LS_all": [29,30,31,32,33,34,35,36,37,38,39,40,41,42,44,45,46,47],
      "predict_Ramp": [4, 5, 6],
      "mde_repeats_Ramp": [4, 5, 6],
    },
    "splitC": {
      "fit_Noise1": [50, 52, 54],
      "predict_Noise2": [49, 51, 53, 55],
      "mde_repeats_Noise2": [49, 51, 53, 55],
    },
  },
  "531526539": {
    "passive_fit_LS_neg": [31, 32, 33, 34, 35, 36],
    "splitA": {
      "fit_LS_le150": [37, 38, 40, 41, 42, 43, 44],
      "predict_LS_ge190": [46, 47, 48, 49, 50, 51, 52],
      "gap_excluded": [45, 53, 54, 55, 56],
      "mde_repeats_170pA": [45, 53, 54, 55, 56],
      "note": "fit set <=150 pA is entirely SUBTHRESHOLD (rheobase~170 pA); "
              "Split-A spiking is underdetermined by construction for this cell. "
              "170 pA repeats show run-down (3,1,1,1,0) -> degraded ceiling.",
    },
    "splitB": {
      "fit_LS_all": [37,38,40,41,42,43,44,45,46,47,48,49,50,51,52],
      "predict_Ramp": [4, 5, 6],
      "mde_repeats_Ramp": [4, 5, 6],
    },
    "splitC": {
      "fit_Noise1": [57, 61],
      "predict_Noise2": [58, 60, 62],
      "mde_repeats_Noise2": [58, 60, 62],
    },
  },
}

FROZEN_CONSTANTS = {
  "spike_detection_threshold_mV": -20.0,
  "spike_refractory_ms": 2.0,
  "model_reset_threshold_VPEAK_mV": adex.VPEAK,
  "gamma_delta_ms": DELTA_MS,
  "fit_decimation_dt_ms": 0.2,
  "score_decimation_dt_ms": 0.1,
  "normalization_note": "All passive constants (C,gL,EL,Rin,tau) are fit from "
     "the fit-split HYPERPOLARIZING subthreshold Long-Square steps ONLY; no "
     "held-out sweep enters fit/selection/normalization. Spike threshold and "
     "Γ window are fixed a priori (not tuned on held data).",
  "population_template": "Identical pipeline/fit-budget/observation model; only "
     "donor-cell AdEx params differ (531->488 and 488->531).",
  "suprathreshold_Vm": "NOT a pass/fail channel (M2 ceiling). Primary=spike-"
     "timing Γ; Vm RMSE only on subthreshold/between-spike segments.",
}


def load_set(cell, ids, dec):
    out = []
    for sw in ids:
        try:
            s = cell.load_sweep(sw, decimate=dec)
            # attach amp
            for r in cell.index():
                if r["sweep"] == sw:
                    s["amp_pa"] = r["amp_pa"]; break
            out.append(s)
        except Exception as e:
            print(f"  WARN load sweep {sw}: {e}")
    return out


def pairwise_reliability(recorded, step_win=None):
    """Mean pairwise Γ among recorded repeats + bootstrap CI (reliability ceiling)."""
    T = recorded[0]["t_total_s"]
    gammas = []
    for i in range(len(recorded)):
        for j in range(i + 1, len(recorded)):
            a = recorded[i]["spk_t_s"] * 1e3
            b = recorded[j]["spk_t_s"] * 1e3
            g = adex.gamma_factor(a, b, T, DELTA_MS)
            if not np.isnan(g):
                gammas.append(g)
    gammas = np.array(gammas)
    if len(gammas) == 0:
        return {"ceiling": None, "ci": None, "n_pairs": 0, "mde": None}
    # bootstrap CI over pairs
    boot = [rng.choice(gammas, len(gammas), replace=True).mean() for _ in range(2000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return {"ceiling": float(gammas.mean()),
            "ci": [float(lo), float(hi)],
            "sd": float(gammas.std(ddof=1)) if len(gammas) > 1 else 0.0,
            "mde": float(1.96 * gammas.std(ddof=1) / np.sqrt(len(gammas))) if len(gammas) > 1 else None,
            "n_pairs": int(len(gammas)),
            "per_pair": [round(float(x), 3) for x in gammas]}


def score_sweep(data, params, T):
    """Γ + subthreshold RMSE for a fitted-model prediction on one held-out sweep."""
    dt_ms = data["dt_s"] * 1e3
    mt, vm = adex.integrate_adex(data["i_pA"], dt_ms, params, return_vm=True)
    g = adex.gamma_factor(data["spk_t_s"] * 1e3, mt, T, DELTA_MS)
    rmse = adex.subthreshold_rmse(data["v_mV"], vm, data["spk_t_s"] * 1e3, dt_ms)
    return g, rmse, len(mt)


def main():
    t_start = time.time()
    results = {"meta": {"delta_ms": DELTA_MS, "seed": SEED,
                        "versions": {}}, "cells": {}}
    import neuron, allensdk, scipy, numpy
    results["meta"]["versions"] = {"NEURON": neuron.__version__,
        "allensdk": allensdk.__version__, "scipy": scipy.__version__,
        "numpy": numpy.__version__}

    # 1. freeze manifest
    frozen = {"generated": "2026-11-27", "cells": MANIFEST,
              "frozen_constants": FROZEN_CONSTANTS}
    json.dump(frozen, open("frozen_manifest.json", "w"), indent=2)
    print("WROTE frozen_manifest.json")

    fitted_models = {}  # cell -> split -> params (for population-template)

    for cid, M in MANIFEST.items():
        print("=" * 70); print("CELL", cid)
        cell = Cell(cid)
        cres = {"splits": {}}

        # passive prefit (shared; from subthreshold fit sweeps)
        sub = load_set(cell, M["passive_fit_LS_neg"], SCORE_DEC)
        C, gL, EL, pinfo = adex.fit_passive(sub, Cell.step_window)
        passive = (C, gL, EL)
        cres["passive"] = {"C_pF": round(C, 1), "gL_nS": round(gL, 2),
                           "EL_mV": round(EL, 1), **{k: round(v, 2) for k, v in pinfo.items()}}
        print(f"  passive: C={C:.0f}pF gL={gL:.2f}nS EL={EL:.1f}mV tau={pinfo['tau_ms']:.1f}ms")
        fitted_models.setdefault(cid, {})

        # ---- 2. MDE per split (BEFORE fits) ----
        mde = {}
        for sp, repkey in [("splitA", [k for k in M["splitA"] if k.startswith("mde")][0]),
                           ("splitB", "mde_repeats_Ramp"),
                           ("splitC", "mde_repeats_Noise2")]:
            reps = load_set(cell, M[sp][repkey], SCORE_DEC)
            mde[sp] = pairwise_reliability(reps)
            print(f"  MDE[{sp}] ceiling={mde[sp]['ceiling']} ci={mde[sp]['ci']} "
                  f"n_pairs={mde[sp]['n_pairs']}")
        cres["mde"] = mde

        # ---- 3+4. fit + predict per split ----
        for sp in ["splitA", "splitB", "splitC"]:
            spd = M[sp]
            if sp == "splitA":
                fit_ids = spd["fit_LS_le150"]; pred_ids = spd["predict_LS_ge190"]
            elif sp == "splitB":
                fit_ids = spd["fit_LS_all"]; pred_ids = spd["predict_Ramp"]
            else:
                fit_ids = spd["fit_Noise1"]; pred_ids = spd["predict_Noise2"]

            fit_sw = load_set(cell, fit_ids, FIT_DEC)
            # for noise fit, restrict to a leading window to bound compute
            if sp == "splitC":
                # fit on the suprathreshold noise EPOCH only (contains the spikes);
                # bounds compute and avoids the subthreshold lead-in.
                a0, b0 = NOISE_EPOCH
                for s in fit_sw:
                    k0 = int(a0 / s["dt_s"]); k1 = int(b0 / s["dt_s"])
                    s["i_pA"] = s["i_pA"][k0:k1]; s["v_mV"] = s["v_mV"][k0:k1]
                    s["t_s"] = s["t_s"][k0:k1] - a0
                    s["spk_t_s"] = (s["spk_t_s"][(s["spk_t_s"] >= a0) & (s["spk_t_s"] < b0)] - a0)
                    s["t_total_s"] = b0 - a0
                fit_use = fit_sw
            elif sp == "splitB":
                # fit on a representative spiking subset spanning the f-I range
                spk_sw = [s for s in fit_sw if len(s["spk_t_s"]) > 0]
                idx = np.linspace(0, len(spk_sw) - 1, min(3, len(spk_sw))).astype(int) if spk_sw else []
                fit_use = [spk_sw[i] for i in idx] if len(spk_sw) else fit_sw
            else:  # splitA
                spk_sw = [s for s in fit_sw if len(s["spk_t_s"]) > 0]
                fit_use = spk_sw if spk_sw else fit_sw

            t0 = time.time()
            params, finfo = adex.fit_spiking(fit_use, passive, DELTA_MS, seed=SEED,
                                             popsize=6, maxiter=10)
            fitted_models[cid][sp] = params
            print(f"  [{sp}] fit ({finfo['spiking_fit']}) gamma={finfo.get('fit_gamma')} "
                  f"nfit={len(fit_use)} ({time.time()-t0:.0f}s)")

            # predict + score (self AdEx)
            pred = load_set(cell, pred_ids, SCORE_DEC)
            per = []
            for d in pred:
                T = d["t_total_s"]
                g, rmse, nm = score_sweep(d, params, T)
                # baselines on same sweep
                # (a) passive floor: no spikes -> Γ=0 by construction; RMSE channel
                _, vm_p = adex.rc_passive_predict(d["i_pA"], d["dt_s"] * 1e3, passive)
                g_pass = 0.0 if len(d["spk_t_s"]) else np.nan
                rmse_pass = adex.subthreshold_rmse(d["v_mV"], vm_p, d["spk_t_s"] * 1e3, d["dt_s"] * 1e3)
                per.append({"sweep": d["sweep"], "amp_pa": d.get("amp_pa"),
                            "n_data_spk": int(len(d["spk_t_s"])), "n_model_spk": nm,
                            "gamma_adex": None if np.isnan(g) else round(g, 3),
                            "rmse_sub_adex": None if (rmse is None or np.isnan(rmse)) else round(rmse, 2),
                            "gamma_passive": None if np.isnan(g_pass) else round(g_pass, 3),
                            "rmse_sub_passive": None if (rmse_pass is None or np.isnan(rmse_pass)) else round(rmse_pass, 2),
                            "step_rate_data_hz": None, "step_rate_model_hz": None})
            cres["splits"][sp] = {"fit": finfo, "predict": per, "fit_ids": fit_ids,
                                   "pred_ids": pred_ids}

        results["cells"][cid] = cres

    # ---- 5. population-template + trivial null (needs both cells fitted) ----
    for cid, M in MANIFEST.items():
        cell = Cell(cid)
        other = [c for c in MANIFEST if c != cid][0]
        for sp in ["splitA", "splitB", "splitC"]:
            spd = M[sp]
            pred_ids = (spd.get("predict_LS_ge190") or spd.get("predict_Ramp")
                        or spd.get("predict_Noise2"))
            fit_ids = (spd.get("fit_LS_le150") or spd.get("fit_LS_all")
                       or spd.get("fit_Noise1"))
            donor = fitted_models[other][sp]
            pred = load_set(cell, pred_ids, SCORE_DEC)
            # trivial null: use a fit-sweep spike train as the prediction
            null_src = load_set(cell, [fit_ids[0]], SCORE_DEC)[0]
            null_spk_ms = null_src["spk_t_s"] * 1e3
            for d, rec in zip(pred, results["cells"][cid]["splits"][sp]["predict"]):
                T = d["t_total_s"]
                gt, _, nmt = score_sweep(d, donor, T)
                gn = adex.gamma_factor(d["spk_t_s"] * 1e3, null_spk_ms, T, DELTA_MS)
                rec["gamma_poptemplate"] = None if np.isnan(gt) else round(gt, 3)
                rec["n_poptemplate_spk"] = nmt
                rec["gamma_trivial_null"] = None if np.isnan(gn) else round(gn, 3)
            # f-I for Split A
            if sp == "splitA":
                fi = []
                for d in pred:
                    st, en = Cell.step_window(d["i_pA"], d["dt_s"])
                    dur = en - st
                    nd = int(((d["spk_t_s"] > st) & (d["spk_t_s"] < en)).sum())
                    mt, _ = adex.integrate_adex(d["i_pA"], d["dt_s"] * 1e3,
                                                fitted_models[cid][sp])
                    mt_s = mt / 1e3
                    nm = int(((mt_s > st) & (mt_s < en)).sum())
                    fi.append({"amp_pa": d.get("amp_pa"),
                               "rate_data_hz": round(nd / dur, 2),
                               "rate_model_hz": round(nm / dur, 2)})
                results["cells"][cid]["splits"][sp]["fI"] = fi

    results["meta"]["wall_s"] = round(time.time() - t_start, 1)
    json.dump(results, open("results.json", "w"), indent=2, default=float)
    print(f"\nWROTE results.json  ({results['meta']['wall_s']}s)")


if __name__ == "__main__":
    main()
