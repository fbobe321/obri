"""
EXP-NEURON-RECON FULL benchmark runner (30-cell Allen all-active corpus).

REUSES the validated pilot harness (loader.Cell, adex.*). Does NOT rewrite the
metric / loader / AdEx. Order of operations enforces pre-registration:

  0. Load frozen_manifest_full.json (built by build_manifest_full.py BEFORE fits).
  1. Per-cell MDE: Noise-2 reliability ceiling + bootstrap CI (model-free) -> the
     reliability-valid gate (CI_lo>0) and per-cell MDE.  *** BEFORE any fit ***.
  2. Fit own AdEx on Noise-1 (seed-disjoint) for every cell in noise_fit_set
     (own recipients + within-type donors), parallel + per-cell checkpoint.
  3. PRIMARY: score held-out Noise-2 with own model, WITHIN-TYPE template (mean
     over same-cre-line donor models), trivial-null, passive (floor).
  4. SECONDARY: Split-A rheobase-aware f-I + Γ (own fit).
  5. Aggregate primary across included cells: Δ = Γ_own - Γ_template, cell-bootstrap
     95% CI; flag below-detection cells (|Δ|<MDE). Write results_full.json.

CPU only. NEURON 9.0.2 pinned venv. all-active ceiling DEFERRED (pre-registered).
"""
import sys, json, os, time
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from concurrent.futures import ProcessPoolExecutor, as_completed
from loader import Cell
import adex

HERE = "experiments/EXP-NEURON-RECON"
MANIFEST = f"{HERE}/frozen_manifest_full.json"
CKPT_DIR = f"{HERE}/ckpt_full"
OUT = f"{HERE}/results_full.json"
os.makedirs(CKPT_DIR, exist_ok=True)

DELTA_MS = 3.0
SEED = 20261127
rng = np.random.default_rng(SEED)
MAXITER = 8
POPSIZE = 6


def _dec_for(cell, sw, target_dt_ms):
    """Pick an integer decimation so the sampled dt ~ target_dt_ms."""
    swd = cell.nwb.get_sweep(int(sw))
    hz = float(swd["sampling_rate"])
    dt_full_ms = 1e3 / hz
    return max(1, int(round(target_dt_ms / dt_full_ms)))


def load_noise(cell, sw, epoch, target_dt_ms):
    dec = _dec_for(cell, sw, target_dt_ms)
    s = cell.load_sweep(sw, decimate=dec)
    a0, b0 = epoch
    dt = s["dt_s"]
    k0, k1 = int(a0 / dt), int(b0 / dt)
    i = s["i_pA"][k0:k1]; v = s["v_mV"][k0:k1]
    t = s["t_s"][k0:k1] - a0
    spk = s["spk_t_s"][(s["spk_t_s"] >= a0) & (s["spk_t_s"] < b0)] - a0
    return {"sweep": int(sw), "dt_s": dt, "i_pA": i, "v_mV": v, "t_s": t,
            "spk_t_s": spk, "t_total_s": b0 - a0}


def load_ls(cell, sw, target_dt_ms):
    dec = _dec_for(cell, sw, target_dt_ms)
    s = cell.load_sweep(sw, decimate=dec)
    for r in cell.index():
        if r["sweep"] == sw:
            s["amp_pa"] = r["amp_pa"]; break
    return s


def pairwise_reliability(recorded):
    T = recorded[0]["t_total_s"]
    gammas = []
    for i in range(len(recorded)):
        for j in range(i + 1, len(recorded)):
            g = adex.gamma_factor(recorded[i]["spk_t_s"] * 1e3,
                                  recorded[j]["spk_t_s"] * 1e3, T, DELTA_MS)
            if not np.isnan(g):
                gammas.append(g)
    gammas = np.array(gammas)
    if len(gammas) == 0:
        return {"ceiling": None, "ci": None, "n_pairs": 0, "mde": None}
    boot = [rng.choice(gammas, len(gammas), replace=True).mean() for _ in range(2000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    sd = float(gammas.std(ddof=1)) if len(gammas) > 1 else 0.0
    return {"ceiling": float(gammas.mean()), "ci": [float(lo), float(hi)],
            "sd": sd, "n_pairs": int(len(gammas)),
            "mde": float(1.96 * sd / np.sqrt(len(gammas))) if len(gammas) > 1 else None,
            "per_pair": [round(float(x), 3) for x in gammas]}


# -------------------------------------------------- parallel worker (fit own AdEx)
def fit_worker(cid, fit_n1, passive_neg, epoch):
    ck = f"{CKPT_DIR}/{cid}_noisefit.json"
    if os.path.exists(ck):
        return cid, json.load(open(ck))
    cell = Cell(cid)
    sub = [load_ls(cell, sw, 0.1) for sw in passive_neg]
    C, gL, EL, pinfo = adex.fit_passive(sub, Cell.step_window)
    fit_sw = [load_noise(cell, sw, epoch, 0.2) for sw in fit_n1]
    params, finfo = adex.fit_spiking(fit_sw, (C, gL, EL), DELTA_MS, seed=SEED,
                                     popsize=POPSIZE, maxiter=MAXITER)
    out = {"passive": {"C_pF": round(C, 1), "gL_nS": round(gL, 2),
                        "EL_mV": round(EL, 1), "Rin_Mohm": round(pinfo["Rin_Mohm"], 1),
                        "tau_ms": round(pinfo["tau_ms"], 2)},
           "params": list(params), "fit_info": {k: finfo[k] for k in finfo},
           "fit_n1": fit_n1}
    json.dump(out, open(ck, "w"), indent=2, default=float)
    return cid, out


def score_noise(cell, sw, params, epoch):
    d = load_noise(cell, sw, epoch, 0.1)
    T = d["t_total_s"]
    mt, _ = adex.integrate_adex(d["i_pA"], d["dt_s"] * 1e3, params)
    g = adex.gamma_factor(d["spk_t_s"] * 1e3, mt, T, DELTA_MS)
    return (None if np.isnan(g) else float(g)), int(len(mt)), int(len(d["spk_t_s"]))


def main():
    t0 = time.time()
    man = json.load(open(MANIFEST))
    cells_m = man["cells"]
    epoch = tuple(man["frozen_constants"]["noise_epoch_s"])
    import neuron, allensdk, scipy, numpy as _np
    versions = {"NEURON": neuron.__version__, "allensdk": allensdk.__version__,
                "scipy": scipy.__version__, "numpy": _np.__version__}

    results = {"meta": {"delta_ms": DELTA_MS, "seed": SEED, "versions": versions,
                        "epoch_s": list(epoch), "maxiter": MAXITER, "popsize": POPSIZE},
               "cells": {}}

    # ---- 1. per-cell MDE / reliability (model-free, BEFORE fits) ----
    print("STEP 1: reliability ceilings (model-free)...")
    reliability = {}
    for cid, m in cells_m.items():
        if m["n_noise2"] >= 2:
            cell = Cell(cid)
            reps = [load_noise(cell, sw, epoch, 0.1) for sw in m["splitC"]["mde_repeats_Noise2"]] \
                if m.get("splitC") else []
            # splitC may be None if no noise1; reps still from manifest noise2
            if not reps and m["n_noise2"] >= 2:
                sw2 = [r["sweep"] for r in cell.sweeps_of("Noise 2")]
                reps = [load_noise(cell, sw, epoch, 0.1) for sw in sw2]
            reliability[cid] = pairwise_reliability(reps) if len(reps) >= 2 else \
                {"ceiling": None, "ci": None, "n_pairs": 0, "mde": None}
        else:
            reliability[cid] = {"ceiling": None, "ci": None, "n_pairs": 0, "mde": None}
    results["reliability"] = reliability

    # ---- 2. fit own AdEx (parallel, checkpointed) ----
    fitset = man["noise_fit_set"]
    print(f"STEP 2: fit {len(fitset)} noise models (parallel, ckpt)...")
    fitted = {}
    jobs = []
    with ProcessPoolExecutor(max_workers=4) as ex:
        for cid in fitset:
            m = cells_m[cid]
            jobs.append(ex.submit(fit_worker, cid, m["splitC"]["fit_Noise1"],
                                  m["passive_fit_LS_neg"], epoch))
        for fu in as_completed(jobs):
            cid, out = fu.result()
            fitted[cid] = out
            print(f"   fit done: {cid} ({out['fit_info'].get('spiking_fit')}, "
                  f"gamma={out['fit_info'].get('fit_gamma')})")

    # ---- 3. PRIMARY scoring: own vs within-type template vs null vs passive ----
    print("STEP 3: primary scoring (held-out Noise2)...")
    for cid in man["primary_eligible_cells"]:
        m = cells_m[cid]
        cell = Cell(cid)
        own_p = fitted[cid]["params"]
        passive = tuple(own_p[:3])
        donors = m["within_type_donors"]
        donor_models = {d: fitted[d]["params"] for d in donors if d in fitted}
        pred_sw = m["splitC"]["predict_Noise2"]
        fit_src = m["splitC"]["fit_Noise1"][0]
        null_src = load_noise(cell, fit_src, epoch, 0.1)
        null_spk = null_src["spk_t_s"] * 1e3

        per = []
        for sw in pred_sw:
            d = load_noise(cell, sw, epoch, 0.1)
            T = d["t_total_s"]
            g_own, n_own, n_data = score_noise(cell, sw, own_p, epoch)
            # within-type template: mean over donor models (scored once each)
            per_donor = {}
            for dn, dp in donor_models.items():
                gg, _, _ = score_noise(cell, sw, dp, epoch)
                per_donor[dn] = None if gg is None else round(gg, 3)
            g_don = [v for v in per_donor.values() if v is not None]
            g_tmpl = float(np.mean(g_don)) if g_don else None
            g_null = adex.gamma_factor(d["spk_t_s"] * 1e3, null_spk, T, DELTA_MS)
            g_pass = 0.0 if len(d["spk_t_s"]) else None
            per.append({"sweep": sw, "n_data_spk": n_data, "n_model_spk": n_own,
                        "gamma_own": None if g_own is None else round(g_own, 3),
                        "gamma_template": None if g_tmpl is None else round(g_tmpl, 3),
                        "gamma_template_per_donor": per_donor,
                        "gamma_trivial_null": None if np.isnan(g_null) else round(float(g_null), 3),
                        "gamma_passive": g_pass})
        own_mean = float(np.mean([p["gamma_own"] for p in per if p["gamma_own"] is not None]))
        tmpl_mean = float(np.mean([p["gamma_template"] for p in per if p["gamma_template"] is not None]))
        null_mean = float(np.mean([p["gamma_trivial_null"] for p in per if p["gamma_trivial_null"] is not None]))
        rel = reliability[cid]
        results["cells"][cid] = {
            "cre": m["cre"], "layer": m["layer"],
            "donors": donors, "passive": fitted[cid]["passive"],
            "own_fit_gamma": fitted[cid]["fit_info"].get("fit_gamma"),
            "reliability": rel,
            "primary": {"per_sweep": per,
                        "gamma_own_mean": round(own_mean, 3),
                        "gamma_template_mean": round(tmpl_mean, 3),
                        "gamma_null_mean": round(null_mean, 3),
                        "delta_own_minus_template": round(own_mean - tmpl_mean, 3),
                        "mde": rel.get("mde"),
                        "ceiling": rel.get("ceiling"),
                        "frac_ceiling": (round(own_mean / rel["ceiling"], 2)
                                         if rel.get("ceiling") else None),
                        "reliability_valid": bool(rel.get("ci") and rel["ci"][0] > 0),
                        "below_detection": (rel.get("mde") is not None and
                                            abs(own_mean - tmpl_mean) < rel["mde"])},
        }
        print(f"   {cid} own={own_mean:.3f} tmpl={tmpl_mean:.3f} "
              f"Δ={own_mean-tmpl_mean:+.3f} null={null_mean:.3f} "
              f"ceil={rel.get('ceiling')} mde={rel.get('mde')}")

    # ---- 4. SECONDARY Split-A f-I (own fit, rheobase-aware) ----
    print("STEP 4: Split-A f-I (secondary)...")
    for cid in man["primary_eligible_cells"]:
        m = cells_m[cid]
        if not m.get("splitA"):
            continue
        cell = Cell(cid)
        A = m["splitA"]
        # fit own AdEx on the rheobase->moderate LS steps
        fit_sw = [load_ls(cell, sw, 0.2) for sw in A["fit_LS"]]
        neg = [load_ls(cell, sw, 0.1) for sw in m["passive_fit_LS_neg"]]
        C, gL, EL, _ = adex.fit_passive(neg, Cell.step_window)
        spk_sw = [s for s in fit_sw if len(s["spk_t_s"]) > 0]
        params, finfo = adex.fit_spiking(spk_sw or fit_sw, (C, gL, EL), DELTA_MS,
                                         seed=SEED, popsize=POPSIZE, maxiter=MAXITER)
        fi = []
        for sw in A["predict_LS"]:
            d = load_ls(cell, sw, 0.1)
            st, en = Cell.step_window(d["i_pA"], d["dt_s"])
            dur = en - st
            nd = int(((d["spk_t_s"] > st) & (d["spk_t_s"] < en)).sum())
            mt, _ = adex.integrate_adex(d["i_pA"], d["dt_s"] * 1e3, params)
            mts = mt / 1e3
            nm = int(((mts > st) & (mts < en)).sum())
            g = adex.gamma_factor(d["spk_t_s"] * 1e3, mt,
                                  d["t_total_s"], DELTA_MS)
            fi.append({"sweep": sw, "amp_pa": round(d.get("amp_pa"), 0),
                       "rate_data_hz": round(nd / dur, 2), "rate_model_hz": round(nm / dur, 2),
                       "gamma": None if np.isnan(g) else round(float(g), 3)})
        results["cells"][cid]["splitA"] = {"rheobase_pa": A["rheobase_pa"],
                                           "fit_amps": A["fit_amps"], "fI": fi}
        print(f"   {cid} Split-A rheo={A['rheobase_pa']} fI pred {len(fi)} steps")

    # ---- 5. aggregate primary across included cells (cell-bootstrap CI) ----
    print("STEP 5: aggregate...")
    incl, below = [], []
    deltas, owns, tmpls = [], [], []
    for cid in man["primary_eligible_cells"]:
        p = results["cells"][cid]["primary"]
        if not p["reliability_valid"]:
            continue
        incl.append(cid)
        deltas.append(p["delta_own_minus_template"])
        owns.append(p["gamma_own_mean"]); tmpls.append(p["gamma_template_mean"])
        if p["below_detection"]:
            below.append(cid)
    deltas = np.array(deltas)
    agg = {"included_cells": incl, "n_included": len(incl),
           "excluded_unreliable": [c for c in man["primary_eligible_cells"]
                                   if not results["cells"][c]["primary"]["reliability_valid"]],
           "below_detection_cells": below,
           "mean_delta_own_minus_template": round(float(deltas.mean()), 4) if len(deltas) else None,
           "mean_gamma_own": round(float(np.mean(owns)), 4) if owns else None,
           "mean_gamma_template": round(float(np.mean(tmpls)), 4) if tmpls else None}
    if len(deltas) >= 2:
        boot = [rng.choice(deltas, len(deltas), replace=True).mean() for _ in range(10000)]
        lo, hi = np.percentile(boot, [2.5, 97.5])
        agg["delta_ci95"] = [round(float(lo), 4), round(float(hi), 4)]
        agg["ci_separated_from_zero"] = bool(lo > 0 or hi < 0)
        # paired sign
        agg["n_own_gt_template"] = int((deltas > 0).sum())
    results["aggregate"] = agg
    results["meta"]["wall_s"] = round(time.time() - t0, 1)
    json.dump(results, open(OUT, "w"), indent=2, default=float)
    print(f"\nWROTE {OUT} ({results['meta']['wall_s']}s)")
    print("AGG:", json.dumps(agg, indent=2))


if __name__ == "__main__":
    main()
