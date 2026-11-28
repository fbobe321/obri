#!/usr/bin/env python3
"""
FLAVELL freeze-time POWER SIM (FLAVELL_DESIGN sec 4) — the decision point.

Calibrates sigma_Delta (SD of the within-worm paired Delta_mismatch) and computes
the realized MDE on Delta_mismatch (design: MDE ~= 0.318 * sigma_Delta at N=38).
Pre-committed decision: MDE on Delta_mismatch > 0.05 -> UNDERPOWERED -> NO-GO (do
not freeze, do not run). MDE <= 0.05 -> POWERED -> ready to freeze.

HONESTY / HARD RULE: this does NOT run the decisive real cohort Delta_mismatch
(no N=38 mean, no CI, no H1 verdict). It calibrates the NOISE SCALE only, from the
design's two sanctioned inputs:
  (i)  on-disk fly pilot test-retest (pilot_result.json paired Delta bootstrap);
  (ii) WITHIN-WORM split variance of the paired Delta on 2-3+ streamed real worms
       (a lower bound on sigma_Delta: estimation noise alone, before adding true
        between-worm heterogeneity).
Plus the geometry-floor bias surfaced by the NULL fixture (a systematic >0 offset
that the 0.05 MDE bar must also clear).
Run:  python flavell_power_sim.py
"""
from __future__ import annotations
import os, json, math, time
import numpy as np
import flavell_harness as H

SEED = 20261122
N_COHORT = 38            # full usable cohort
BAR = 0.05               # pre-registered MDE bar on Delta_mismatch
N_SPLITS = 24            # within-worm resamples for the split-variance calibration


def _r2_on_idx(y, yhat, idx):
    yy, yh = y[idx], yhat[idx]
    ss_res = np.sum((yy - yh) ** 2); ss_tot = np.sum((yy - 0.0) ** 2)
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan


def _moving_block_idx(n, block, rng):
    k = int(np.ceil(n / block))
    starts = rng.integers(0, max(1, n - block + 1), size=k)
    idx = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
    return idx


def within_worm_split_sigma(worms, basis, cfg, block=50):
    """(ii) WITHIN-WORM variance of the held-out paired Delta_mismatch.
    Frozen TRAIN (invariant); MOVING-BLOCK BOOTSTRAP of the TEST window (contiguous
    blocks, length `block`, to respect behavioral autocorrelation) gives the
    finite-test-window estimation SD of Delta_s = R2_own - mean_{w'} R2_mismatch(w')
    and of Delta_pop = R2_own - R2_pop, per worm. This is the estimation-noise LOWER
    BOUND on sigma_Delta; never forms a cross-worm cohort effect estimate."""
    rng = np.random.default_rng(SEED)
    canon, proj = H.prepare_cohort(worms, basis, cfg)
    foreign_models = [b["model"] for b in canon]
    sig_mis, sig_pop, lvl_own = [], [], []
    for i, w in enumerate(worms):
        bi = canon[i]
        yte = bi["yte"]; nte = len(yte)
        yhat_own = H.predict(bi["model"], bi["Xte"])
        yhat_mis = [H.predict(foreign_models[j], bi["Xte"]) for j in range(len(worms)) if j != i]
        Xpool = np.vstack([canon[j]["Xtr"] for j in range(len(worms)) if j != i])
        ypool = np.concatenate([canon[j]["ytr"] for j in range(len(worms)) if j != i])
        pop_model = H.fit_decoder(Xpool, ypool, cfg, proj=proj)
        yhat_pop = H.predict(pop_model, bi["Xte"])
        d_mis, d_pop = [], []
        for _ in range(N_SPLITS * 10):
            idx = _moving_block_idx(nte, block, rng)
            r2o = _r2_on_idx(yte, yhat_own, idx)
            r2m = np.mean([_r2_on_idx(yte, ym, idx) for ym in yhat_mis])
            r2p = _r2_on_idx(yte, yhat_pop, idx)
            d_mis.append(r2o - r2m); d_pop.append(r2o - r2p)
        sig_mis.append(float(np.std(d_mis, ddof=1)))
        sig_pop.append(float(np.std(d_pop, ddof=1)))
        lvl_own.append(float(H.r2_own(bi)))
    return dict(sigma_mis_per_worm=sig_mis, sigma_pop_per_worm=sig_pop,
                r2_own_level=lvl_own, block=block,
                sigma_mis=float(np.sqrt(np.mean(np.square(sig_mis)))),
                sigma_pop=float(np.sqrt(np.mean(np.square(sig_pop)))))


def fly_pilot_sigma():
    """(i) on-disk fly pilot test-retest: back out an independent sigma_Delta from the
    paired Delta (neural-proxy) cluster-bootstrap CI: sigma ~= halfwidth*sqrt(n)/1.96.
    Different readout (re-id balanced accuracy), so a cross-check on ORDER, not scale."""
    path = os.path.join(H.HERE, "pilot_result.json")
    if not os.path.exists(path):
        return None
    pil = json.load(open(path))
    out = {}
    for arm, d in pil.get("arms", {}).items():
        dd = d.get("delta_neural_minus_proxy_sameday")
        if not dd:
            continue
        lo, hi = dd["ci"]; n = dd["n_fly"]
        half = (hi - lo) / 2.0
        sigma = half * math.sqrt(n) / 1.96
        out[arm] = dict(sigma_delta=float(sigma), n=n, mde38=float(0.318 * sigma))
    return out


def geometry_floor():
    """Geometry-floor bias from the NULL fixture (shared-map, real geometry): the
    Delta_mismatch value the estimator returns with NO individual function. Read from
    the fixtures result if present."""
    p = os.path.join(H.HERE, "flavell_fixtures_result.json")
    if os.path.exists(p):
        r = json.load(open(p))
        nd = r["results"]["null"]["delta_mismatch"]
        return dict(point=nd["point"], ci=nd["ci"])
    return None


def main():
    t0 = time.time()
    cfg = H.default_config()
    # streamed worms (cached). Use all available (>=3); stay well under 1 GB.
    assets = H.list_assets()
    worms = []
    for a in assets:
        cache = os.path.join(H.DATA_DIR, f"worm_{a['asset_id']}.npz")
        if os.path.exists(cache):
            worms.append(H.stream_worm(a["asset_id"], path=a["path"]))
        if len(worms) >= 6:
            break
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])

    ww = within_worm_split_sigma(worms, basis, cfg)
    fly = fly_pilot_sigma()
    floor = geometry_floor()

    # sigma_Delta has two parts:
    #  - estimation noise (within-worm, finite test window) = sigma_mis  [LOWER BOUND]
    #  - between-worm heterogeneity: proxied by SD across worms of per-worm R2_own
    #    (drives between-worm spread of Delta_mismatch, since R2_mismatch is ~uniform).
    sigma_est_lb = ww["sigma_mis"]
    between_worm_het = float(np.std(ww["r2_own_level"], ddof=1))
    sigma_delta = float(np.sqrt(sigma_est_lb ** 2 + between_worm_het ** 2))   # combined estimate
    sigma_pop_lb = ww["sigma_pop"]
    mde_mis = 0.318 * sigma_delta
    mde_mis_lb = 0.318 * sigma_est_lb
    mde_pop_lb = 0.318 * sigma_pop_lb
    floor_pt = floor["point"] if floor else float("nan")

    # Pre-committed decision. UNDERPOWERED if the realized combined MDE on Delta_mismatch
    # exceeds the 0.05 bar, OR if the geometry floor (systematic Delta>0 with NO
    # individual function -- an identifiability failure) exceeds the bar. Either makes a
    # clean GO at MDE<=0.05 unreachable.
    reasons = []
    if mde_mis > BAR:
        reasons.append(f"combined MDE on Delta_mismatch = {mde_mis:.3f} > {BAR}")
    if floor and floor_pt > BAR:
        reasons.append(f"geometry-floor bias = {floor_pt:.3f} > {BAR} (estimator reports "
                       f"individuality with NO individual function; 0.05 bar sits below the floor)")
    underpowered = len(reasons) > 0
    verdict = "UNDERPOWERED -> NO-GO (do not freeze)" if underpowered else "POWERED -> ready to freeze"

    result = dict(
        seed=SEED, n_cohort=N_COHORT, mde_bar=BAR,
        n_streamed_worms=len(worms), shared_basis_size=len(basis),
        frozen_config=dict(norm=cfg["norm"], rank=cfg["rank"], alpha_grid=cfg["alpha_grid"],
                           train_frac=cfg["train_frac"], gap_frac=cfg["gap_frac"],
                           lag_boxcar=cfg["lag_boxcar"], inclusion_fraction=cfg["inclusion_fraction"]),
        within_worm=ww,
        sigma_est_lowerbound=sigma_est_lb,
        between_worm_heterogeneity=between_worm_het,
        sigma_delta_mismatch=sigma_delta,
        sigma_delta_pop_lowerbound=sigma_pop_lb,
        MDE_mismatch=mde_mis, MDE_mismatch_lowerbound=mde_mis_lb,
        MDE_pop_lowerbound=mde_pop_lb,
        geometry_floor=floor,
        fly_pilot_sigma=fly,
        verdict=verdict, underpowered=bool(underpowered), reasons=reasons,
        decision="NO-GO: do not freeze, do not run the real eval" if underpowered
                 else "GO-TO-FREEZE",
        elapsed_s=round(time.time() - t0, 1),
    )
    out = os.path.join(H.HERE, "flavell_power_result.json")
    with open(out, "w") as f:
        json.dump(result, f, indent=2, default=float)

    print(f"streamed worms: {len(worms)}  shared basis: {len(basis)}")
    print(f"per-worm sigma(Delta_mismatch split): {[round(s,3) for s in ww['sigma_mis_per_worm']]}")
    print(f"per-worm R2_own level:                {[round(s,3) for s in ww['r2_own_level']]}")
    print(f"sigma_est (within-worm, lower bound) = {sigma_est_lb:.3f}")
    print(f"between-worm heterogeneity (SD R2_own)= {between_worm_het:.3f}")
    print(f"sigma_Delta_mismatch (combined)       = {sigma_delta:.3f}  -> MDE = {mde_mis:.3f}")
    print(f"sigma_Delta_pop      (lower bound)    = {sigma_pop_lb:.3f}  -> MDE_lb = {mde_pop_lb:.3f}")
    print(f"geometry floor (NULL-fixture Delta)   = {floor_pt:.3f}  (CI {floor['ci'] if floor else None})")
    print(f"fly pilot sigma cross-check: {fly}")
    print(f"\nMDE bar = {BAR}")
    for r in reasons:
        print("  UNDERPOWERED because:", r)
    print(f"VERDICT: {verdict}")
    print("wrote", out)


if __name__ == "__main__":
    main()
