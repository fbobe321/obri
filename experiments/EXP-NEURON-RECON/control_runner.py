"""
EXP-NEURON-RECON (B1) — OPERATING-POINT-MATCHED TEMPLATE CONTROL.

Decisive control demanded by the independent adversarial review (NO-GO).

CONFOUND being tested
---------------------
The primary "own-fit AdEx beats the within-type donor template on held-out
frozen-noise Gamma" positive (mean Delta=+0.066, CI[0.014,0.133]) may be an
EXCITABILITY / OPERATING-POINT artifact rather than reconstructed individual
TIMING. The Allen frozen-noise stimulus is rheobase-SCALED (cell-specific
amplitude, ~4x spread), so a within-type DONOR AdEx fit at the donor's own
operating point fires a grossly wrong spike COUNT (often ZERO) when driven by
the RECIPIENT's differently-scaled stimulus. Gamma conflates spike rate/count
with timing, so "own > template" can be near-tautological (cells differ in
excitability; stimulus is cell-scaled), NOT reconstructed timing beyond type.

CONTROL
-------
For each recipient cell and each within-type donor model, RESCALE the donor's
input gain so the donor model produces the RECIPIENT's spike COUNT on the
recipient's held-out Noise-2 stimulus (match Nm -> Nd by transparent bisection
on a multiplicative input-gain scalar). THEN re-score Gamma. This removes the
excitability / operating-point advantage and isolates any RESIDUAL individual
TIMING advantage. Own-fit scoring is UNCHANGED (own model, raw stimulus).

Giving each donor a free per-cell/per-sweep gain DOF fit to the recipient's
exact count is a GENEROUS (conservative) operating-point correction: it can only
HELP the template. So if own STILL beats the matched template with a CI
separated from 0 -> genuine residual timing advantage. If the gap collapses ->
the single-neuron advantage is excitability/operating-point-driven (scoped
negative on the strong claim).

NO re-fit of AdEx parameters: own + donor params are reused verbatim from
ckpt_full/*_noisefit.json (the committed full-run checkpoints). CPU only, pinned
venv. Seed 20261127. Two endpoints reported:
  E1 (primary) : Gamma after input-gain count-match (metric unchanged).
  E2 (x-check) : count-conditioned, chance-corrected coincidence index on the
                 same count-matched trains (rate-robust cross-check):
                 CI = (nc/Nd - p0)/(1 - p0),  p0 = 2*delta*Nm/T_ms.
"""
import sys, json, os, time
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
import adex
from run_benchmark import load_noise
from loader import Cell

HERE = "experiments/EXP-NEURON-RECON"
MANIFEST = f"{HERE}/frozen_manifest_full.json"
CKPT_DIR = f"{HERE}/ckpt_full"
OUT = f"{HERE}/control_results.json"

DELTA_MS = 3.0
SEED = 20261127
DOMINANT_PVALB = "396608557"

# ---- gain-match search configuration (pre-stated) ----
GAIN_LO, GAIN_HI = 0.2, 8.0     # bracket on the multiplicative input-gain scalar
MAX_EVALS = 25                  # cap on bisection integrations per donor-sweep
GAIN_RESOLVE = 1e-3             # stop when bracket width < this
MATCH_TOL = lambda Nd: max(2, 0.10 * Nd)   # |Nm-Nd| within this => "matched"


def coincidences(data_t, model_t, delta):
    """Count coincident spikes (each data spike matched once), same rule as
    adex.gamma_factor. data_t/model_t in ms, sorted internally."""
    d = np.sort(np.asarray(data_t)); m = np.sort(np.asarray(model_t))
    if len(d) == 0 or len(m) == 0:
        return 0
    used = np.zeros(len(m), bool)
    nc = 0
    for ds in d:
        lo = np.searchsorted(m, ds - delta)
        hi = np.searchsorted(m, ds + delta)
        for q in range(lo, hi):
            if not used[q]:
                used[q] = True; nc += 1; break
    return nc


def coincidence_index(data_t, model_t, T_s, delta=DELTA_MS):
    """E2 cross-check: count-conditioned, chance-corrected coincidence index.
    CI = (nc/Nd - p0)/(1-p0), p0 = 2*delta*Nm/T_ms (chance that a random model
    spike window covers a given data spike). Rate-robust; differs from Gamma in
    normalization (per-data-spike, not 0.5(Nd+Nm)). nan if undefined."""
    Nd = len(data_t); Nm = len(model_t)
    if Nd == 0:
        return np.nan
    if Nm == 0:
        return 0.0
    nc = coincidences(data_t, model_t, delta)
    T_ms = T_s * 1e3
    p0 = 2.0 * delta * Nm / T_ms
    if p0 >= 1.0:
        return np.nan
    return float((nc / Nd - p0) / (1.0 - p0))


def match_gain(I_pA, dt_ms, params, Nd):
    """Find a multiplicative input-gain scalar g in [GAIN_LO,GAIN_HI] s.t. the
    AdEx `params` fires ~Nd spikes on g*I_pA. Spike count is (weakly) monotone
    nondecreasing in g, so bisect. Returns (g, Nm, model_spk_ms, flag, nevals).
    flag in {matched, undershoot_at_max, overshoot_at_min}."""
    def count(g):
        # integrate_adex returns spike times ALREADY IN MS (t = k*dt_ms).
        mt, _ = adex.integrate_adex(I_pA * g, dt_ms, params)
        return mt

    nev = 0
    glo, ghi = GAIN_LO, GAIN_HI
    mlo = count(glo); clo = len(mlo); nev += 1
    mhi = count(ghi); chi = len(mhi); nev += 1

    if chi <= Nd:                     # cannot reach target even at max gain
        flag = "matched" if abs(chi - Nd) <= MATCH_TOL(Nd) else "undershoot_at_max"
        return ghi, chi, mhi, flag, nev
    if clo >= Nd:                     # overshoots already at min gain
        flag = "matched" if abs(clo - Nd) <= MATCH_TOL(Nd) else "overshoot_at_min"
        return glo, clo, mlo, flag, nev

    best_g, best_m, best_c = None, None, None
    while nev < MAX_EVALS and (ghi - glo) > GAIN_RESOLVE:
        gm = 0.5 * (glo + ghi)
        mm = count(gm); cm = len(mm); nev += 1
        if best_c is None or abs(cm - Nd) < abs(best_c - Nd) or \
           (abs(cm - Nd) == abs(best_c - Nd) and abs(gm - 1.0) < abs(best_g - 1.0)):
            best_g, best_m, best_c = gm, mm, cm
        if cm == Nd:
            break
        if cm < Nd:
            glo = gm
        else:
            ghi = gm
    # also consider the two bracket ends as candidates
    for g, m, c in [(glo, mlo, clo), (ghi, mhi, chi)]:
        if best_c is None or abs(c - Nd) < abs(best_c - Nd):
            best_g, best_m, best_c = g, m, c
    flag = "matched" if abs(best_c - Nd) <= MATCH_TOL(Nd) else "residual_mismatch"
    return best_g, best_c, best_m, flag, nev


def main():
    t0 = time.time()
    man = json.load(open(MANIFEST))
    cells_m = man["cells"]
    epoch = tuple(man["frozen_constants"]["noise_epoch_s"])
    prior = json.load(open(f"{HERE}/results_full.json"))

    fitted = {}
    for cid in man["noise_fit_set"]:
        fitted[cid] = json.load(open(f"{CKPT_DIR}/{cid}_noisefit.json"))["params"]

    out = {"meta": {"delta_ms": DELTA_MS, "seed": SEED,
                    "matching_rule": "input-gain bisection to recipient spike count Nd",
                    "gain_bracket": [GAIN_LO, GAIN_HI], "max_evals": MAX_EVALS},
           "cells": {}}

    print("Operating-point-matched template control (reuse fitted params)...")
    for cid in man["primary_eligible_cells"]:
        m = cells_m[cid]
        cell = Cell(cid)
        own_p = fitted[cid]
        donors = [d for d in m["within_type_donors"] if d in fitted]
        pred_sw = m["splitC"]["predict_Noise2"]

        per = []
        for sw in pred_sw:
            d = load_noise(cell, sw, epoch, 0.1)
            T = d["t_total_s"]
            data_ms = d["spk_t_s"] * 1e3
            Nd = len(data_ms)
            # own (unchanged)
            own_mt, _ = adex.integrate_adex(d["i_pA"], d["dt_s"] * 1e3, own_p)
            g_own = adex.gamma_factor(data_ms, own_mt, T, DELTA_MS)
            ci_own = coincidence_index(data_ms, own_mt, T)
            # donors: operating-point (count) matched
            donor_rows = {}
            for dn in donors:
                g, Nm, mt_ms, flag, nev = match_gain(
                    d["i_pA"], d["dt_s"] * 1e3, fitted[dn], Nd)
                gg = adex.gamma_factor(data_ms, mt_ms, T, DELTA_MS)
                cc = coincidence_index(data_ms, mt_ms, T)
                donor_rows[dn] = {"gain": round(float(g), 4), "Nm": int(Nm),
                                  "flag": flag, "nevals": nev,
                                  "gamma_matched": round(float(gg), 4),
                                  "ci_matched": round(float(cc), 4)}
            g_tmpl = float(np.mean([r["gamma_matched"] for r in donor_rows.values()]))
            ci_tmpl = float(np.mean([r["ci_matched"] for r in donor_rows.values()]))
            per.append({"sweep": sw, "Nd": Nd, "Nm_own": int(len(own_mt)),
                        "gamma_own": round(float(g_own), 4),
                        "gamma_template_matched": round(g_tmpl, 4),
                        "ci_own": round(float(ci_own), 4),
                        "ci_template_matched": round(ci_tmpl, 4),
                        "donors": donor_rows})
        own_mean = float(np.mean([p["gamma_own"] for p in per]))
        tmpl_mean = float(np.mean([p["gamma_template_matched"] for p in per]))
        ci_own_mean = float(np.mean([p["ci_own"] for p in per]))
        ci_tmpl_mean = float(np.mean([p["ci_template_matched"] for p in per]))
        rel = prior["cells"][cid]["primary"]
        out["cells"][cid] = {
            "cre": m["cre"], "layer": m["layer"], "donors": donors,
            "per_sweep": per,
            "gamma_own_mean": round(own_mean, 4),
            "gamma_template_matched_mean": round(tmpl_mean, 4),
            "delta_matched": round(own_mean - tmpl_mean, 4),
            "ci_own_mean": round(ci_own_mean, 4),
            "ci_template_matched_mean": round(ci_tmpl_mean, 4),
            "delta_ci_matched": round(ci_own_mean - ci_tmpl_mean, 4),
            "mde": rel.get("mde"), "ceiling": rel.get("ceiling"),
            "delta_template_RAW": rel.get("delta_own_minus_template"),
            "template_RAW_mean": rel.get("gamma_template_mean"),
        }
        print(f"  {cid} {m['cre']:>16} ownG={own_mean:.3f} "
              f"tmplG_match={tmpl_mean:.3f} dG={own_mean-tmpl_mean:+.3f} "
              f"(RAW d={rel.get('delta_own_minus_template'):+.3f}) | "
              f"dCI={ci_own_mean-ci_tmpl_mean:+.3f}")

    # ---- aggregate (cell-bootstrap, seed 20261127) ----
    def agg(deltas, cells):
        deltas = np.array(deltas, dtype=float)
        rng = np.random.default_rng(SEED)
        boot = [rng.choice(deltas, len(deltas), replace=True).mean()
                for _ in range(10000)]
        lo, hi = np.percentile(boot, [2.5, 97.5])
        n_pos = int((deltas > 0).sum())
        # exact one-sided sign test p (binomial, p=0.5, >= n_pos successes)
        from math import comb
        n = len(deltas)
        p_sign = sum(comb(n, k) for k in range(n_pos, n + 1)) / (2 ** n)
        return {"cells": cells, "n": n, "mean_delta": round(float(deltas.mean()), 4),
                "ci95": [round(float(lo), 4), round(float(hi), 4)],
                "ci_separated_from_zero": bool(lo > 0 or hi < 0),
                "n_positive": n_pos, "sign_test_p_one_sided": round(p_sign, 4)}

    incl = man["primary_eligible_cells"]
    dE1 = [out["cells"][c]["delta_matched"] for c in incl]
    dE2 = [out["cells"][c]["delta_ci_matched"] for c in incl]
    drop = [c for c in incl if c != DOMINANT_PVALB]
    dE1_drop = [out["cells"][c]["delta_matched"] for c in drop]
    dE2_drop = [out["cells"][c]["delta_ci_matched"] for c in drop]

    out["aggregate"] = {
        "E1_gamma_matched": agg(dE1, incl),
        "E2_ci_matched": agg(dE2, incl),
        "E1_gamma_matched_drop_pvalb": agg(dE1_drop, drop),
        "E2_ci_matched_drop_pvalb": agg(dE2_drop, drop),
        "RAW_reference": {"mean_delta": prior["aggregate"]["mean_delta_own_minus_template"],
                          "ci95": prior["aggregate"]["delta_ci95"],
                          "n_positive": prior["aggregate"]["n_own_gt_template"]},
    }
    out["meta"]["wall_s"] = round(time.time() - t0, 1)
    json.dump(out, open(OUT, "w"), indent=2, default=float)
    print(f"\nWROTE {OUT} ({out['meta']['wall_s']}s)")
    print("E1 (gamma, op-matched):", json.dumps(out["aggregate"]["E1_gamma_matched"]))
    print("E2 (CI,    op-matched):", json.dumps(out["aggregate"]["E2_ci_matched"]))
    print("E1 drop-Pvalb        :", json.dumps(out["aggregate"]["E1_gamma_matched_drop_pvalb"]))


if __name__ == "__main__":
    main()
