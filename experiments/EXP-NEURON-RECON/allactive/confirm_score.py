"""
CONFIRM scoring — the pre-registered cre-line confirmation on the NEW cells.

PRIMARY (Option A, exactly RECON-B1b refit_control.py): per NEW confirm-eligible
cell, refit the reduced AdEx on the cell's LONG-SQUARE sweeps (splitA fit_LS, gamma
objective, same DE seed/popsize/maxiter), score held-out Noise-2 gamma, and compare
to the shipped all-active model gamma on the SAME held-out Noise-2 sweeps.
  Delta_A = gamma(all-active) - gamma(AdEx long-square fit)

SECONDARY (Option B, context): within-cre-line population template over HELD-corpus
donor AdEx models (each fit on its own Noise-1; the new cell's data never used) —
reuses the committed ckpt_full noise-fit AdEx params. Not a gating channel.

Decision rule is FROZEN in CONFIRM_PREREG.md (committed before this runs):
  Primary subgroup = NON-Htr3a confirm-eligible cells. CONFIRMED iff
    n_nonHtr3a >= 5 AND mean Delta_A > 0 AND cell-grouped bootstrap 95% CI lower
    bound > 0 AND >= ceil(0.7*n) cells individually positive AND robust to dropping
    the single most dominant cell (CI stays > 0).
  NOT CONFIRMED iff n_nonHtr3a >= 5 but CI includes 0 / mean <= 0.
  UNDERPOWERED iff n_nonHtr3a < 5 (report exact n + point estimate + CI, no claim).
Htr3a subgroup reported separately (pre-registered expectation: NO clear advantage).

Reuses verbatim: refit_control.fit_ls_adex, run_benchmark.score_noise/load_noise,
adex. All-active gamma from ./ckpt/{cid}.json (confirm_run_allactive.py). CPU only.
"""
import sys, os, json, math
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell
from run_benchmark import score_noise, SEED
from refit_control import fit_ls_adex  # Option-A LS fit (writes ckpt_ls_control)
import adex

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
CKPT_AA = f"{AA}/ckpt"
OUT = f"{AA}/results_confirm.json"
rng = np.random.default_rng(SEED)


def boot_ci(deltas, n=10000):
    deltas = np.asarray(deltas, float)
    if len(deltas) < 2:
        return [None, None], None
    b = [rng.choice(deltas, len(deltas), replace=True).mean() for _ in range(n)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)], bool(lo > 0 or hi < 0)


def agg(subset, cells, key):
    ds = [cells[c][key] for c in subset if cells[c].get(key) is not None]
    if not ds:
        return None
    ci, sep = boot_ci(ds)
    return {"n": len(ds), "mean_delta": round(float(np.mean(ds)), 4),
            "n_positive": int(np.sum(np.array(ds) > 0)), "ci95": ci,
            "ci_separated_from_zero": sep}


def main():
    man = json.load(open(f"{AA}/confirm_manifest.json"))
    held_b1 = json.load(open(f"{HERE}/results_full.json"))
    epoch = tuple(man["frozen_constants"]["noise_epoch_s"])
    eligible = man["confirm_eligible_cells"]

    # held donor AdEx params (Option B) from committed ckpt_full
    def held_noisefit_params(cid):
        p = f"{HERE}/ckpt_full/{cid}_noisefit.json"
        return tuple(json.load(open(p))["params"]) if os.path.exists(p) else None

    cells = {}
    for cid in eligible:
        m = man["cells"][cid]
        cre = m["cre"]
        cell = Cell(cid)
        rel = m["reliability"]
        ceiling, mde = rel.get("ceiling"), rel.get("mde")

        # --- all-active gamma (NEURON ckpt) on held-out Noise-2 ---
        ck = f"{CKPT_AA}/{cid}.json"
        if not os.path.exists(ck):
            print(f"  !! missing all-active ckpt for {cid}; skip"); continue
        aa = json.load(open(ck))
        aa_vals = [p["gamma_allactive"] for p in aa["per_sweep"]
                   if p["gamma_allactive"] is not None]
        gamma_AA = round(float(np.mean(aa_vals)), 3) if aa_vals else None

        # --- Option A: AdEx fit on LONG-SQUARE, score held-out Noise-2 ---
        lf = fit_ls_adex(cid, m, epoch)
        params = tuple(lf["params"])
        gs, per = [], []
        for sw in m["splitC"]["predict_Noise2"]:
            g, n_model, n_data = score_noise(cell, sw, params, epoch)
            per.append({"sweep": sw, "n_data_spk": n_data, "n_model_spk": n_model,
                        "gamma_adexLS": None if g is None else round(g, 3)})
            if g is not None:
                gs.append(g)
        gamma_AdEx_LS = round(float(np.mean(gs)), 3) if gs else None

        # --- Option B: held-corpus same-cre-line donor AdEx template ---
        donors = m["within_type_donors_held"]
        donor_g = []
        for dn in donors:
            dp = held_noisefit_params(dn)
            if dp is None:
                continue
            dgs = []
            for sw in m["splitC"]["predict_Noise2"]:
                g, _, _ = score_noise(cell, sw, dp, epoch)
                if g is not None:
                    dgs.append(g)
            if dgs:
                donor_g.append(float(np.mean(dgs)))
        gamma_template = round(float(np.mean(donor_g)), 3) if donor_g else None

        d_A = None if (gamma_AA is None or gamma_AdEx_LS is None) else round(gamma_AA - gamma_AdEx_LS, 3)
        d_B = None if (gamma_AA is None or gamma_template is None) else round(gamma_AA - gamma_template, 3)

        cells[cid] = {
            "cre": cre, "layer": m["layer"], "htr3a": m["htr3a"], "nseg": aa.get("nseg"),
            "gamma_AA": gamma_AA, "gamma_AdEx_LS_optA": gamma_AdEx_LS,
            "gamma_template_optB": gamma_template, "n_donors_optB": len(donor_g),
            "delta_optA": d_A, "delta_optB": d_B,
            "ceiling": ceiling, "mde": mde,
            "AA_frac_ceiling": round(gamma_AA / ceiling, 2) if (gamma_AA and ceiling) else None,
            "optA_below_MDE": bool(mde is not None and d_A is not None and abs(d_A) < mde),
            "per_sweep_optA": per, "lsfit_gamma": lf["fit_info"].get("fit_gamma"),
        }
        print(f"  {cid} {str(cre)[:12]:12} htr3a={m['htr3a']} AA={gamma_AA} "
              f"AdEx_LS={gamma_AdEx_LS} tmpl={gamma_template} | dA={d_A} dB={d_B}", flush=True)

    scored = list(cells.keys())
    nonh = [c for c in scored if not cells[c]["htr3a"]]
    htr = [c for c in scored if cells[c]["htr3a"]]

    # robustness: drop the single most dominant non-Htr3a cell (largest |delta_A|)
    drop_dom = None
    if len(nonh) >= 2:
        dom = max(nonh, key=lambda c: abs(cells[c]["delta_optA"] or 0))
        rest = [c for c in nonh if c != dom]
        drop_dom = {"dropped_cell": dom, "dropped_delta": cells[dom]["delta_optA"],
                    "optA": agg(rest, cells, "delta_optA")}

    aggregates = {
        "non_htr3a": {"cells": nonh,
                      "optA": agg(nonh, cells, "delta_optA"),
                      "optB": agg(nonh, cells, "delta_optB")},
        "htr3a": {"cells": htr,
                  "optA": agg(htr, cells, "delta_optA"),
                  "optB": agg(htr, cells, "delta_optB")},
        "all": {"cells": scored,
                "optA": agg(scored, cells, "delta_optA"),
                "optB": agg(scored, cells, "delta_optB")},
        "non_htr3a_drop_dominant": drop_dom,
    }

    # ---- apply the FROZEN decision rule (primary = Option A, non-Htr3a) ----
    nn = len(nonh)
    pa = aggregates["non_htr3a"]["optA"]
    verdict, rationale = "UNDERPOWERED", ""
    if pa is None:
        verdict, rationale = "UNDERPOWERED", "no scored non-Htr3a cells"
    elif nn < 5:
        verdict = "UNDERPOWERED"
        rationale = (f"non-Htr3a valid n={nn} < 5 (pre-registered power floor). "
                     f"point estimate mean_dA={pa['mean_delta']} CI={pa['ci95']}.")
    else:
        need_pos = math.ceil(0.7 * pa["n"])
        robust = bool(drop_dom and drop_dom["optA"] and
                      drop_dom["optA"]["ci_separated_from_zero"] and
                      drop_dom["optA"]["mean_delta"] > 0)
        if (pa["mean_delta"] > 0 and pa["ci_separated_from_zero"] and pa["ci95"][0] > 0
                and pa["n_positive"] >= need_pos and robust):
            verdict = "CONFIRMED"
            rationale = (f"non-Htr3a n={pa['n']} mean_dA={pa['mean_delta']} "
                         f"CI={pa['ci95']} (sep>0), {pa['n_positive']}/{pa['n']} positive "
                         f"(need {need_pos}), robust-to-drop-dominant={robust}.")
        elif pa["ci95"][1] is not None and pa["ci95"][1] <= 0:
            verdict = "NOT CONFIRMED"
            rationale = f"non-Htr3a CI {pa['ci95']} entirely <= 0 (reversed)."
        elif not pa["ci_separated_from_zero"] or pa["mean_delta"] <= 0:
            verdict = "NOT CONFIRMED"
            rationale = (f"non-Htr3a n={pa['n']} mean_dA={pa['mean_delta']} CI={pa['ci95']} "
                         f"does NOT separate from 0 (fails to replicate).")
        else:
            verdict = "NOT CONFIRMED"
            rationale = (f"non-Htr3a n={pa['n']} mean_dA={pa['mean_delta']} CI={pa['ci95']} "
                         f"pos={pa['n_positive']}/{pa['n']} (need {need_pos}) robust={robust}: "
                         f"CI-separation holds but a secondary pre-reg condition failed.")

    result = {
        "meta": {"epoch_s": list(epoch), "gamma_delta_ms": man["frozen_constants"]["gamma_delta_ms"],
                 "seed": SEED, "primary": "Option A (all-active vs LONG-SQUARE-refit AdEx), "
                 "non-Htr3a subgroup, cell-bootstrap 95% CI",
                 "reused": "refit_control.fit_ls_adex, run_benchmark.score_noise, "
                 "all-active ckpts (confirm_run_allactive), held donor AdEx (ckpt_full)"},
        "n_scored": len(scored), "cells": cells, "aggregates": aggregates,
        "verdict": verdict, "verdict_rationale": rationale,
    }
    json.dump(result, open(OUT, "w"), indent=2, default=float)

    print("\n=== CONFIRM AGGREGATES (Delta_A = all-active - LS-refit AdEx) ===")
    for g in ("non_htr3a", "htr3a", "all"):
        a = aggregates[g]["optA"]
        if a:
            print(f"  {g:10} n={a['n']} mean_dA={a['mean_delta']:+.4f} CI={a['ci95']} "
                  f"sep={a['ci_separated_from_zero']} pos={a['n_positive']}/{a['n']}")
    if drop_dom and drop_dom["optA"]:
        a = drop_dom["optA"]
        print(f"  non_htr3a drop {drop_dom['dropped_cell']}: n={a['n']} "
              f"mean_dA={a['mean_delta']:+.4f} CI={a['ci95']} sep={a['ci_separated_from_zero']}")
    print(f"\nVERDICT: {verdict}\n  {rationale}")
    print(f"WROTE {OUT}")


if __name__ == "__main__":
    main()
