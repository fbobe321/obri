"""
RECON-B1b REFIT-MATCHED CONTROL (required by the independent result review).

PROBLEM (review): B1b compared Allen's shipped all-active model (feature-optimized
on LONG-SQUARE, NOT refit to the noise data) vs a reduced AdEx REFIT per-cell on
this cell's Noise-1 sweeps. So the AdEx had a noise-protocol HOME-FIELD advantage
(fit on the same noise family as the held-out Noise-2 test) yet all-active still
won on the 7 non-Htr3a cells. That asymmetry blocks a clean MODEL-CLASS claim.

This control removes the asymmetry. Two options (we run BOTH; A is primary):

  Option A (protocol-matched, PRIMARY): refit the reduced AdEx on the SAME data
    family the all-active was fit to -- the cell's LONG-SQUARE sweeps (Gamma
    timing objective on LS spike times, identical DE budget/seed) -- then score
    held-out Noise-2 Gamma. Now BOTH models are cell-specific and fit on long
    square; neither sees any noise data -> clean model-class comparison on
    held-out noise.

  Option B (generic/population AdEx, SECONDARY): the B1 WITHIN-TYPE template
    (mean held-out Gamma over same-cre-line DONOR AdEx models, each fit on its
    OWN Noise-1, the held cell's noise never used). This is a leave-one-cell
    population AdEx -- it removes the held cell's per-cell-noise-refit advantage.
    Reused verbatim from ../results_full.json (gamma_template_mean); no re-run.

REUSE (verbatim, NOT rewritten): frozen splits (frozen_manifest_full.json),
the Gamma metric + epoch [10,21]s + data spikes + per-cell MDE + reliability
ceiling (results_full.json), the loader, and the adex fit/score helpers
(load_ls/load_noise/score_noise/fit_spiking) imported from run_benchmark. The
all-active Gamma is reused verbatim from results_allactive.json (NO NEURON re-run).
ONLY the AdEx fit-data family changes: Noise-1 (B1) -> Long-Square (this control).

CPU only, pure-python AdEx (no NEURON). Per-cell checkpoint -> resumable.
"""
import sys, os, json, time
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell
import adex
# verbatim B1 helpers (identical dt targets 0.2 fit / 0.1 score, epoch handling,
# DE budget constants) -- importing run_benchmark does NOT call its main().
from run_benchmark import load_ls, load_noise, score_noise, DELTA_MS, SEED, MAXITER, POPSIZE

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
CKPT = f"{AA}/ckpt_ls_control"
OUT = f"{AA}/results_refit_control.json"
os.makedirs(CKPT, exist_ok=True)

rng = np.random.default_rng(SEED)


def is_htr3a(cre):
    return cre.startswith("Htr3a")


def is_excit_or_pvalb(cre):
    return cre.startswith(("Nr5a1", "Rorb", "Pvalb"))


def boot_ci(deltas, n=10000):
    """Cell-bootstrap 95% CI on the mean Delta -- same recipe as score_allactive."""
    deltas = np.asarray(deltas, dtype=float)
    if len(deltas) < 2:
        return [None, None], None
    b = [rng.choice(deltas, len(deltas), replace=True).mean() for _ in range(n)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)], bool(lo > 0 or hi < 0)


def fit_ls_adex(cid, m, epoch):
    """Option-A control: fit reduced AdEx on the cell's LONG-SQUARE sweeps.

    EXACTLY the B1 Split-A long-square fit recipe (run_benchmark.py STEP 4):
      passive (C,gL,EL) from hyperpolarizing LS steps (passive_fit_LS_neg, 0.1ms),
      spiking {VT,DeltaT,a,b,tau_w,Vreset} by maximizing Gamma over the rheobase->
      moderate LS steps (splitA fit_LS, 0.2ms), same DE seed/popsize/maxiter.
    This is the SAME long-square data family the all-active was feature-fit on.
    """
    ck = f"{CKPT}/{cid}_lsfit.json"
    if os.path.exists(ck):
        return json.load(open(ck))
    cell = Cell(cid)
    A = m["splitA"]
    neg = [load_ls(cell, sw, 0.1) for sw in m["passive_fit_LS_neg"]]
    C, gL, EL, pinfo = adex.fit_passive(neg, Cell.step_window)
    fit_sw = [load_ls(cell, sw, 0.2) for sw in A["fit_LS"]]
    spk_sw = [s for s in fit_sw if len(s["spk_t_s"]) > 0]
    params, finfo = adex.fit_spiking(spk_sw or fit_sw, (C, gL, EL), DELTA_MS,
                                     seed=SEED, popsize=POPSIZE, maxiter=MAXITER)
    out = {"params": list(params),
           "passive": {"C_pF": round(C, 1), "gL_nS": round(gL, 2), "EL_mV": round(EL, 1)},
           "fit_info": {k: finfo[k] for k in finfo},
           "fit_LS": A["fit_LS"], "fit_amps": A["fit_amps"]}
    json.dump(out, open(ck, "w"), indent=2, default=float)
    return out


def main():
    t0 = time.time()
    man = json.load(open(f"{HERE}/frozen_manifest_full.json"))
    b1 = json.load(open(f"{HERE}/results_full.json"))
    aa = json.load(open(f"{AA}/results_allactive.json"))
    epoch = tuple(man["frozen_constants"]["noise_epoch_s"])
    primary = man["primary_eligible_cells"]

    cells = {}
    for cid in primary:
        m = man["cells"][cid]
        cre = m["cre"]
        cell = Cell(cid)

        # ---- reused verbatim (NO re-run): all-active Gamma + B1 noise-fit AdEx ----
        aac = aa["cells"][cid]
        gamma_AA = aac["gamma_AA_mean"]
        gamma_AdEx_noise = aac["gamma_AdEx_mean"]          # B1 Noise-1-refit AdEx
        rel = b1["cells"][cid]["reliability"]
        ceiling, mde = rel["ceiling"], rel["mde"]
        gamma_tmpl = b1["cells"][cid]["primary"]["gamma_template_mean"]  # Option B

        # ---- Option A: fit AdEx on LONG-SQUARE, score held-out Noise-2 ----
        lf = fit_ls_adex(cid, m, epoch)
        params = tuple(lf["params"])
        per = []
        gs = []
        for sw in m["splitC"]["predict_Noise2"]:
            g, n_model, n_data = score_noise(cell, sw, params, epoch)
            per.append({"sweep": sw, "n_data_spk": n_data, "n_model_spk": n_model,
                        "gamma_adexLS": None if g is None else round(g, 3)})
            if g is not None:
                gs.append(g)
        gamma_AdEx_LS = round(float(np.mean(gs)), 3) if gs else None

        d_A = None if gamma_AdEx_LS is None else round(gamma_AA - gamma_AdEx_LS, 3)
        d_B = None if gamma_tmpl is None else round(gamma_AA - gamma_tmpl, 3)
        d_noise = round(gamma_AA - gamma_AdEx_noise, 3)   # original B1b comparison

        cells[cid] = {
            "cre": cre, "layer": m["layer"], "htr3a": is_htr3a(cre),
            "excit_or_pvalb": is_excit_or_pvalb(cre),
            "gamma_AA": gamma_AA,
            "gamma_AdEx_noise_B1": gamma_AdEx_noise,
            "gamma_AdEx_LS_optA": gamma_AdEx_LS,
            "gamma_template_optB": gamma_tmpl,
            "per_sweep_optA": per,
            "delta_noise_B1b": d_noise,
            "delta_optA_AA_minus_lsAdEx": d_A,
            "delta_optB_AA_minus_template": d_B,
            "ceiling": ceiling, "mde": mde,
            "AA_frac_ceiling": round(gamma_AA / ceiling, 2) if ceiling else None,
            "lsAdEx_frac_ceiling": (round(gamma_AdEx_LS / ceiling, 2)
                                    if (gamma_AdEx_LS is not None and ceiling) else None),
            "optA_below_MDE": (mde is not None and d_A is not None and abs(d_A) < mde),
            "lsfit_gamma": lf["fit_info"].get("fit_gamma"),
        }
        print(f"  {cid} {cre[:12]:12} AA={gamma_AA:.3f} "
              f"AdEx_noise={gamma_AdEx_noise:.3f} AdEx_LS={gamma_AdEx_LS} "
              f"tmpl={gamma_tmpl:.3f} | dA={d_A} dB={d_B} dNoise={d_noise}", flush=True)

    # ---- aggregates: all 9, non-Htr3a (7), excit+Pvalb (6), Htr3a (2) ----
    def agg(subset, key):
        ds = [cells[c][key] for c in subset if cells[c][key] is not None]
        if not ds:
            return None
        ci, sep = boot_ci(ds)
        return {"n": len(ds), "cells": subset,
                "mean_delta": round(float(np.mean(ds)), 4),
                "n_positive": int(np.sum(np.array(ds) > 0)),
                "ci95": ci, "ci_separated_from_zero": sep}

    groups = {
        "all9": primary,
        "non_htr3a7": [c for c in primary if not cells[c]["htr3a"]],
        "excit_pvalb6": [c for c in primary if cells[c]["excit_or_pvalb"]],
        "htr3a2": [c for c in primary if cells[c]["htr3a"]],
    }
    aggregates = {}
    for gname, subset in groups.items():
        aggregates[gname] = {
            "subset": subset,
            "optA_AA_minus_lsAdEx": agg(subset, "delta_optA_AA_minus_lsAdEx"),
            "optB_AA_minus_template": agg(subset, "delta_optB_AA_minus_template"),
            "noise_B1b_reference": agg(subset, "delta_noise_B1b"),
        }

    result = {
        "meta": {
            "epoch_s": list(epoch), "gamma_delta_ms": DELTA_MS, "seed": SEED,
            "de_popsize": POPSIZE, "de_maxiter": MAXITER,
            "control": "refit-matched model-class control for RECON-B1b",
            "optionA": "AdEx refit on LONG-SQUARE (splitA fit_LS, Gamma obj) -> "
                       "score held-out Noise-2. Both models fit on long-square; "
                       "neither sees noise. Clean model-class test. PRIMARY.",
            "optionB": "B1 within-cre-line population template (donors fit on their "
                       "own Noise-1, held cell's noise unused). Reused verbatim from "
                       "results_full.json. SECONDARY.",
            "reused_verbatim": "all-active Gamma (results_allactive.json), B1 noise "
                               "AdEx + template + ceiling + MDE (results_full.json), "
                               "frozen splits, metric, epoch, data spikes.",
            "scipy_note": "LS AdEx is a fresh deterministic DE fit (seed-fixed); "
                          "all reused Gamma values are from committed B1/B1b JSON.",
        },
        "cells": cells,
        "aggregates": aggregates,
        "wall_s": round(time.time() - t0, 1),
    }
    json.dump(result, open(OUT, "w"), indent=2, default=float)

    print("\n=== AGGREGATES (Delta = all-active - control) ===")
    for gname, a in aggregates.items():
        print(f"\n[{gname}] n_subset={len(a['subset'])}")
        for comp in ["noise_B1b_reference", "optA_AA_minus_lsAdEx", "optB_AA_minus_template"]:
            x = a[comp]
            if x:
                print(f"   {comp:28} mean_d={x['mean_delta']:+.4f} "
                      f"CI={x['ci95']} sep={x['ci_separated_from_zero']} "
                      f"pos={x['n_positive']}/{x['n']}")
    print(f"\nWROTE {OUT} ({result['wall_s']}s)")


if __name__ == "__main__":
    main()
