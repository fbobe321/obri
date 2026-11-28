"""
RECON-B2-GENERALIZE — FROZEN SCORER + decision rule (applies b2gen_manifest.json EXACTLY).

Does NOT modify the frozen design/manifest/rule. Consumes:
  * ckpt_ramp/own_{cid}.json      (all-active ramp rheobase I*_model + sim step rheobase; NEURON)
  * ckpt_ramp/donor_{donor}.json  (donor all-active driven on targets' ramps; SECONDARY A)
  * ckpt_ls_control/{cid}_lsfit.json  (CONFIRM AdEx-LS params, reused VERBATIM; AdEx ramp+step here)
  * b2gen_manifest.json           (I*_obs=rheobase_pa_mean, SD, MDE, ls_rheobase, shift, tiers, rule)

PRIMARY: Delta_err = err(AdEx-LS) - err(all-active), err = |I*_model - I*_obs| (pA);
subgroup = non-Htr3a excitability_primary (n=9); cell-bootstrap 95% CI (10k, seed 20261127);
need_pos = ceil(0.7n). MANDATORY GATE: all-active also beats static-step-rheobase CI-separated.
LOO robustness to dropping EACH dominant-shift cell (321707905, 483020137) independently:
both the Delta_err CI and the static-step beat must stay separated>0 with either removed.

AdEx-LS ramp/step sims here mirror the all-active runner's drive construction (1 s zero
preroll + ramp-on window / 1-s step) and the IDENTICAL first-spike current extraction
(b2gen_ramp_runner._first_spike_current on the full-rate i_pA grid). AdEx spike times are the
model's intrinsic VPEAK crossings (identical to CONFIRM score_noise), reset-model definition.
"""
import sys, os, json, math
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
sys.path.insert(0, "experiments/EXP-NEURON-RECON/allactive")
sys.path.insert(0, "experiments/EXP-CIRCUIT-RECON")
import numpy as np
from loader import Cell
import adex
from b2gen_ramp_runner import (ramp_window, _first_spike_current, PREROLL_S, STEP_DUR_S,
                               STEP_HI_PA, STEP_BISECT_TOL_PA)

HERE = "experiments/EXP-CIRCUIT-RECON"
AA = "experiments/EXP-NEURON-RECON/allactive"
CKPT = f"{HERE}/ckpt_ramp"
LSCTRL = f"{AA}/ckpt_ls_control"
MANIFEST = f"{HERE}/b2gen_manifest.json"
OUT = f"{HERE}/b2gen_results.json"

SEED = 20261127
ADEX_DT_MS = 0.025          # AdEx integration dt (matches all-active sim dt for fairness)
rng = np.random.default_rng(SEED)


# ---------------------------------------------------------- AdEx-LS ramp / step sims
def _adex_drive(cid, sw, dt_ms_target):
    c = Cell(cid)
    s = c.load_sweep(int(sw), decimate=1)
    i_pA = s["i_pA"]; dt_s = s["dt_s"]
    win = ramp_window(i_pA, dt_s)
    t_on, t_off = win
    dec = max(1, int(round((dt_ms_target / 1e3) / dt_s)))
    dt_adex_s = dt_s * dec
    k_on = int(round(t_on / dt_s)); k_off = int(round(t_off / dt_s))
    n_pre = int(round(PREROLL_S / dt_adex_s))
    body = i_pA[k_on:k_off + 1][::dec]
    drive = np.concatenate([np.zeros(n_pre), body])
    return {"drive_pA": drive, "dt_adex_ms": dt_adex_s * 1e3, "t_on": t_on, "t_off": t_off,
            "dt_s": dt_s, "i_pA_full": i_pA, "ramp_max_pa": float(body.max()),
            "dt_adex_s": dt_adex_s}


def adex_ramp_istar(cid, sw, params):
    rd = _adex_drive(cid, sw, ADEX_DT_MS)
    EL = params[2]
    spk_ms, _ = adex.integrate_adex(rd["drive_pA"], rd["dt_adex_ms"], params, v_init=EL)
    istar, t_first = _first_spike_current(spk_ms, rd["t_on"], rd["dt_s"], rd["i_pA_full"], PREROLL_S)
    non_spiking = istar is None
    if non_spiking:
        istar = rd["ramp_max_pa"]
    return {"I_star_model_pa": round(float(istar), 2), "model_non_spiking": bool(non_spiking),
            "n_model_spk": int(spk_ms.size),
            "t_first_ramp_s": (round(t_first, 4) if t_first is not None else None)}


def adex_step_rheobase(cid, sw, params):
    rd = _adex_drive(cid, sw, ADEX_DT_MS)
    dt_ms = rd["dt_adex_ms"]; dt_s = rd["dt_adex_s"]; EL = params[2]
    n_pre = int(round(PREROLL_S / dt_s)); n_step = int(round(STEP_DUR_S / dt_s))

    def nspk(amp):
        drive = np.concatenate([np.zeros(n_pre), np.full(n_step, float(amp))])
        spk, _ = adex.integrate_adex(drive, dt_ms, params, v_init=EL)
        return int(np.sum(spk >= PREROLL_S * 1e3))

    lo, hi = 0.0, STEP_HI_PA
    if nspk(hi) == 0:
        return None
    while hi - lo > STEP_BISECT_TOL_PA:
        mid = 0.5 * (lo + hi)
        if nspk(mid) > 0:
            hi = mid
        else:
            lo = mid
    return round(float(hi), 2)


# ---------------------------------------------------------- bootstrap
def boot_ci(vals, n=10000):
    vals = np.asarray(vals, float)
    if len(vals) < 2:
        return [None, None], None
    b = [rng.choice(vals, len(vals), replace=True).mean() for _ in range(n)]
    lo, hi = np.percentile(b, [2.5, 97.5])
    return [round(float(lo), 4), round(float(hi), 4)], bool(lo > 0)


def agg(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return None
    ci, sep = boot_ci(vals)
    return {"n": len(vals), "mean": round(float(np.mean(vals)), 4),
            "n_positive": int(np.sum(np.array(vals) > 0)), "ci95": ci, "ci_lo_gt_0": sep}


def main():
    man = json.load(open(MANIFEST))
    cells_m = man["cells"]
    tiers = man["eligibility_tiers"]
    ramp_usable = tiers["ramp_usable"]
    primary = tiers["excitability_primary_non_htr3a"]
    strong = set(tiers["accommodation_strong_non_htr3a"])
    weak = set(tiers["accommodation_weak_non_htr3a"])
    dom_loo = tiers["dominant_shift_cells_leave_one_out"]

    # donor ckpts -> {target: I*_donor}
    donor_istar = {}  # target -> {donor_cid: I*}
    for f in os.listdir(CKPT):
        if f.startswith("donor_"):
            d = json.load(open(f"{CKPT}/{f}"))
            for t, v in d["per_target"].items():
                donor_istar.setdefault(t, {})[d["donor_cid"]] = v["I_star_donor_pa"]

    per_cell = {}
    for cid in ramp_usable:
        m = cells_m[cid]
        rel = m["ramp_excitability_reliability"]
        i_obs = rel["rheobase_pa_mean"]; sd = rel["rheobase_pa_sd"]; mde = rel["rheobase_mde_pa"]
        ls_rheo = m["fit_long_square"]["ls_rheobase_pa"]
        shift_obs = rel["ramp_vs_step_rheobase_shift_pa"]
        c = Cell(cid)
        sw0 = [r["sweep"] for r in c.sweeps_of("Ramp")][0]

        # all-active (NEURON ckpt)
        aa_ck = f"{CKPT}/own_{cid}.json"
        if not os.path.exists(aa_ck):
            print(f"  !! missing all-active ckpt {cid}; skip"); continue
        aa = json.load(open(aa_ck))
        i_aa = aa["I_star_model_pa"]; aa_step = aa["step_rheobase_model_pa"]
        aa_nonspk = aa["ramp_representative"]["model_non_spiking"]

        # AdEx-LS (params reused verbatim; ramp + step sim here)
        lp = json.load(open(f"{LSCTRL}/{cid}_lsfit.json"))
        params = tuple(lp["params"])
        ax = adex_ramp_istar(cid, sw0, params)
        i_ax = ax["I_star_model_pa"]; ax_step = adex_step_rheobase(cid, sw0, params)

        err_aa = abs(i_aa - i_obs); err_ax = abs(i_ax - i_obs)
        err_static = abs(ls_rheo - i_obs)
        d_err = err_ax - err_aa                     # >0 => all-active generalizes better
        d_static = err_static - err_aa              # >0 => all-active beats static-step baseline

        # own vs donor (SECONDARY A)
        d_own_donor = None; donor_errs = None
        if cid in donor_istar and donor_istar[cid]:
            donor_errs = {dn: abs(iv - i_obs) for dn, iv in donor_istar[cid].items()}
            mean_donor_err = float(np.mean(list(donor_errs.values())))
            d_own_donor = round(mean_donor_err - err_aa, 3)   # >0 => own better than donor

        per_cell[cid] = {
            "cre": m["cre"], "htr3a": m["htr3a"],
            "I_obs_pa": i_obs, "sd_pa": sd, "mde_pa": mde, "ls_step_rheo_pa": ls_rheo,
            "shift_obs_pa": shift_obs,
            "I_aa_pa": i_aa, "I_adexLS_pa": i_ax,
            "aa_step_rheo_pa": aa_step, "adexLS_step_rheo_pa": ax_step,
            "aa_ramp_minus_step_pa": (round(i_aa - aa_step, 2) if aa_step else None),
            "adexLS_ramp_minus_step_pa": (round(i_ax - ax_step, 2) if ax_step else None),
            "err_aa_pa": round(err_aa, 2), "err_adexLS_pa": round(err_ax, 2),
            "err_static_pa": round(err_static, 2),
            "delta_err_pa": round(d_err, 3), "delta_static_pa": round(d_static, 3),
            "delta_err_below_mde": bool(mde is not None and abs(d_err) < mde),
            "aa_model_non_spiking": aa_nonspk, "adexLS_model_non_spiking": ax["model_non_spiking"],
            "stratum": ("strong" if cid in strong else "weak" if cid in weak else "na"),
            "donor_errs_pa": donor_errs, "delta_own_vs_donor_pa": d_own_donor,
        }
        print(f"  {cid} {str(m['cre'])[:11]:11} htr3a={int(m['htr3a'])} | I_obs={i_obs} "
              f"AA={i_aa} AdEx={i_ax} static={ls_rheo} | errAA={err_aa:.1f} errAdEx={err_ax:.1f} "
              f"errStat={err_static:.1f} | dErr={d_err:+.1f} dStat={d_static:+.1f} "
              f"| AAstep={aa_step} AdExStep={ax_step}", flush=True)

    # ---------------- aggregates on PRIMARY subgroup (non-Htr3a excitability_primary n=9)
    def sub(cids, key):
        return [per_cell[c][key] for c in cids if c in per_cell]

    prim = [c for c in primary if c in per_cell]
    res = {"primary_cells": prim,
           "delta_err": agg(sub(prim, "delta_err_pa")),
           "static_beat": agg(sub(prim, "delta_static_pa")),
           "n_positive_delta_err": int(np.sum(np.array(sub(prim, "delta_err_pa")) > 0)),
           "need_pos": math.ceil(0.7 * len(prim))}

    # LOO: drop EACH dominant-shift cell independently
    loo = {}
    for dc in dom_loo:
        rest = [c for c in prim if c != dc]
        loo[dc] = {"delta_err": agg(sub(rest, "delta_err_pa")),
                   "static_beat": agg(sub(rest, "delta_static_pa"))}
    res["leave_one_out"] = loo

    # shift-stratified readout
    res["stratified"] = {
        "strong": {"cells": [c for c in prim if per_cell[c]["stratum"] == "strong"],
                   "delta_err": agg(sub([c for c in prim if per_cell[c]["stratum"] == "strong"], "delta_err_pa")),
                   "static_beat": agg(sub([c for c in prim if per_cell[c]["stratum"] == "strong"], "delta_static_pa"))},
        "weak": {"cells": [c for c in prim if per_cell[c]["stratum"] == "weak"],
                 "delta_err": agg(sub([c for c in prim if per_cell[c]["stratum"] == "weak"], "delta_err_pa")),
                 "static_beat": agg(sub([c for c in prim if per_cell[c]["stratum"] == "weak"], "delta_static_pa"))},
    }

    # SECONDARY A: own vs donor (cells with donors)
    own_donor_cells = [c for c in prim if per_cell[c]["delta_own_vs_donor_pa"] is not None]
    res["secondary_own_vs_donor"] = {
        "cells": own_donor_cells,
        "agg": agg(sub(own_donor_cells, "delta_own_vs_donor_pa"))}

    # ---------------- FROZEN DECISION RULE ----------------
    n = len(prim)
    de = res["delta_err"]; sb = res["static_beat"]
    need = res["need_pos"]
    loo_ok = all(loo[dc]["delta_err"] and loo[dc]["delta_err"]["ci_lo_gt_0"] and
                 loo[dc]["delta_err"]["mean"] > 0 and
                 loo[dc]["static_beat"] and loo[dc]["static_beat"]["ci_lo_gt_0"] and
                 loo[dc]["static_beat"]["mean"] > 0 for dc in dom_loo)
    static_beat_ok = bool(sb and sb["ci_lo_gt_0"] and sb["mean"] > 0)

    verdict, rationale = "UNDERPOWERED", ""
    if de is None or n < 5:
        verdict = "UNDERPOWERED"
        rationale = f"n={n} < 5 (power floor). point={de['mean'] if de else None} CI={de['ci95'] if de else None}."
    else:
        gen = (de["mean"] > 0 and de["ci_lo_gt_0"] and de["ci95"][0] > 0 and
               res["n_positive_delta_err"] >= need and static_beat_ok and loo_ok)
        if gen:
            verdict = "GENERALIZES"
            rationale = (f"n={n} mean_dErr={de['mean']:+.3f} CI={de['ci95']} (lo>0), "
                         f"{res['n_positive_delta_err']}/{n} positive (need {need}), "
                         f"static-step beat mean={sb['mean']:+.3f} CI={sb['ci95']} (sep), "
                         f"LOO-robust(each dominant)={loo_ok}.")
        else:
            verdict = "DOES-NOT-GENERALIZE"
            fails = []
            if not (de["mean"] > 0 and de["ci_lo_gt_0"]):
                fails.append(f"Delta_err CI={de['ci95']} not separated>0 (mean={de['mean']:+.3f})")
            if res["n_positive_delta_err"] < need:
                fails.append(f"only {res['n_positive_delta_err']}/{n} positive (<{need})")
            if not static_beat_ok:
                fails.append(f"static-step beat CI={sb['ci95'] if sb else None} not separated>0 "
                             f"(mean={sb['mean'] if sb else None})")
            if not loo_ok:
                fails.append("fails leave-one-out on a dominant-shift cell")
            rationale = "; ".join(fails)

    res["verdict"] = verdict
    res["verdict_rationale"] = rationale
    res["meta"] = {"seed": SEED, "adex_dt_ms": ADEX_DT_MS,
                   "primary_subgroup": "non-Htr3a excitability_primary",
                   "n_primary": n, "static_step_beat_mandatory": True,
                   "models": "all-active (NEURON ckpt_ramp) vs AdEx-LS (ckpt_ls_control, verbatim)"}
    out = {"per_cell": per_cell, "result": res}
    json.dump(out, open(OUT, "w"), indent=2, default=float)

    print("\n=== PRIMARY (non-Htr3a excitability_primary) ===")
    print(f"  n={n} Delta_err mean={de['mean'] if de else None} CI={de['ci95'] if de else None} "
          f"pos={res['n_positive_delta_err']}/{n} (need {need})")
    print(f"  static-step beat (err_static - err_AA): mean={sb['mean'] if sb else None} "
          f"CI={sb['ci95'] if sb else None} sep={static_beat_ok}")
    for dc in dom_loo:
        l = loo[dc]
        print(f"  LOO drop {dc}: dErr mean={l['delta_err']['mean']} CI={l['delta_err']['ci95']} | "
              f"static mean={l['static_beat']['mean']} CI={l['static_beat']['ci95']}")
    st = res["stratified"]
    for s in ("strong", "weak"):
        a = st[s]["delta_err"]
        print(f"  stratum {s}: cells={st[s]['cells']} dErr={a['mean'] if a else None} CI={a['ci95'] if a else None}")
    od = res["secondary_own_vs_donor"]["agg"]
    print(f"  SECONDARY own-vs-donor: cells={res['secondary_own_vs_donor']['cells']} "
          f"agg={od}")
    print(f"\nVERDICT: {verdict}\n  {rationale}")
    print(f"WROTE {OUT}")


if __name__ == "__main__":
    main()
