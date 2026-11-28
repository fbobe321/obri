#!/usr/bin/env python3
"""
FLAVELL freeze-time POWER SIM — V2 (Track-D#4b): the GEOMETRY-MATCHED estimand.

V1 (flavell_power_sim.py) returned UNDERPOWERED NO-GO for two reasons:
  (1) realized MDE on Delta_mismatch = 0.058 > 0.05, and
  (2) a neural-GEOMETRY floor: the own-vs-mismatch estimator reports Delta_mismatch>0
      even under a SHARED behavior map, because a worm's own decoder is better
      calibrated to its own neural geometry than a foreign decoder (BIOREC-class
      nuisance; individuality in GEOMETRY, not FUNCTION).

V2 fixes the ESTIMAND (replaces GO-rule-3 "Delta_mismatch CI excludes 0"):
  test Delta_mismatch against a GEOMETRY-MATCHED, SHARED-MAP SURROGATE NULL BAND
  (flavell_harness.surrogate_shared_map_refit) rather than against 0. The corrected
  per-worm estimand is
        delta_corr(w) = Delta_real(w) - Delta_surrogate(w),
  i.e. is the own-vs-mismatch advantage LARGER than what a genuinely shared behavior
  map produces given the SAME neural geometry?  (individual FUNCTION net of GEOMETRY).

Pre-committed decision (unchanged bar):
  POWERED-GO-to-freeze  iff  realized MDE(delta_corr) <= 0.05  AND the estimand is no
                             longer geometry-confounded (surrogate reproduces the floor
                             so delta_corr isolates function);
  UNDERPOWERED/CONFOUNDED NO-GO  iff  MDE > 0.05  OR the surrogate-null shows the signal
                             is indistinguishable from geometry (surrogate fails to
                             reproduce the floor -> delta_corr stays geometry-dominated).

HONESTY / HARD RULE: this calibrates the NOISE SCALE + the confound diagnostics on the
6 streamed calibration worms (same boundary as V1, which reported per-worm R2_own
levels). It does NOT run the gated 38-worm cohort H1 decision (run_real_decision stays
blocked). Streaming only; no bulk download; no commit.
Run:  python3 flavell_power_sim_v2.py
"""
from __future__ import annotations
import os, json, time
import numpy as np
import flavell_harness as H

SEED = 20261122
N_COHORT = 38
BAR = 0.05
N_SPLITS = 24
BLOCK = 50


def _r2_idx(y, yhat, idx, ybar):
    yy, yh = y[idx], yhat[idx]
    ss_res = np.sum((yy - yh) ** 2); ss_tot = np.sum((yy - ybar) ** 2)
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan


def _moving_block_idx(n, block, rng):
    k = int(np.ceil(n / block))
    starts = rng.integers(0, max(1, n - block + 1), size=k)
    return np.concatenate([np.arange(s, s + block) for s in starts])[:n]


def load_worms():
    worms = []
    for f in sorted(os.listdir(H.DATA_DIR)):
        if f.startswith("worm_") and f.endswith(".npz"):
            worms.append(H.stream_worm(f[len("worm_"):-4]))
    return worms


def components(bundles, proj, cfg):
    """Per-worm R2_own, mean R2_mismatch (single-swap), R2_pop (pooled LOWO) on the REAL
    target, and the matching surrogate (shared-map) components. Also returns the cached
    held-out predictions for the block-bootstrap estimation-noise pass."""
    n = len(bundles)
    sur = H.surrogate_shared_map_refit(bundles, cfg, block=BLOCK, seed=SEED)
    rows = []
    cache = []
    for i, bi in enumerate(bundles):
        yhat_own = H.predict(bi["model"], bi["Xte"])
        yhat_mis = [H.predict(bundles[j]["model"], bi["Xte"]) for j in range(n) if j != i]
        Xpool = np.vstack([bundles[j]["Xtr"] for j in range(n) if j != i])
        ypool = np.concatenate([bundles[j]["ytr"] for j in range(n) if j != i])
        pop = H.fit_decoder(Xpool, ypool, cfg, proj=proj)
        yhat_pop = H.predict(pop, bi["Xte"])
        yb = bi["ybar_train"]
        r2o = H.pooled_r2(bi["yte"], yhat_own, yb)
        r2m = [H.pooled_r2(bi["yte"], ym, yb) for ym in yhat_mis]
        r2p = H.pooled_r2(bi["yte"], yhat_pop, yb)
        # surrogate (shared-map) components
        si = sur[i]
        sy_own = H.predict(si["model"], si["Xte"])
        sy_mis = [H.predict(sur[j]["model"], si["Xte"]) for j in range(n) if j != i]
        syb = si["ybar_train"]
        s_r2o = H.pooled_r2(si["yte"], sy_own, syb)
        s_r2m = [H.pooled_r2(si["yte"], ym, syb) for ym in sy_mis]
        d_real = float(r2o - np.mean(r2m))
        d_sur = float(s_r2o - np.mean(s_r2m))
        rows.append(dict(r2_own=float(r2o), r2_mis_mean=float(np.mean(r2m)),
                         r2_mis_min=float(np.min(r2m)), r2_pop=float(r2p),
                         delta_real=d_real, delta_pop=float(r2o - r2p),
                         sur_r2_own=float(s_r2o), sur_r2_mis_mean=float(np.mean(s_r2m)),
                         delta_sur=d_sur, delta_corr=d_real - d_sur))
        cache.append(dict(yte=bi["yte"], yb=yb, yhat_own=yhat_own, yhat_mis=yhat_mis,
                          s_yte=si["yte"], s_yb=syb, s_yhat_own=sy_own, s_yhat_mis=sy_mis))
    return rows, cache


def estimation_noise(cache, cfg):
    """Block-bootstrap of the held-out TEST window -> finite-test-window SD of
    delta_corr per worm (estimation-noise LOWER BOUND on sigma_Delta_corr)."""
    rng = np.random.default_rng(SEED)
    sig = []
    for c in cache:
        nte = len(c["yte"])
        vals = []
        for _ in range(N_SPLITS * 10):
            idx = _moving_block_idx(nte, BLOCK, rng)
            r2o = _r2_idx(c["yte"], c["yhat_own"], idx, c["yb"])
            r2m = np.mean([_r2_idx(c["yte"], ym, idx, c["yb"]) for ym in c["yhat_mis"]])
            d_real = r2o - r2m
            s_r2o = _r2_idx(c["s_yte"], c["s_yhat_own"], idx, c["s_yb"])
            s_r2m = np.mean([_r2_idx(c["s_yte"], ym, idx, c["s_yb"]) for ym in c["s_yhat_mis"]])
            d_sur = s_r2o - s_r2m
            vals.append(d_real - d_sur)
        sig.append(float(np.std(vals, ddof=1)))
    return sig


def main():
    t0 = time.time()
    cfg = H.default_config()
    worms = load_worms()
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])
    bundles, proj = H.prepare_cohort(worms, basis, cfg)

    rows, cache = components(bundles, proj, cfg)
    d_corr = np.array([r["delta_corr"] for r in rows])
    d_real = np.array([r["delta_real"] for r in rows])
    d_sur = np.array([r["delta_sur"] for r in rows])
    d_pop = np.array([r["delta_pop"] for r in rows])

    boot = H.cluster_bootstrap_corrected(list(d_corr), cfg["n_boot"], cfg["seed"])

    sig_est_per = estimation_noise(cache, cfg)
    sigma_est_lb = float(np.sqrt(np.mean(np.square(sig_est_per))))
    sigma_corr_direct = float(np.std(d_corr, ddof=1))          # PRIMARY sigma_Delta_corr
    sigma_corr_combined = float(np.sqrt(sigma_est_lb ** 2 + sigma_corr_direct ** 2))
    mde_direct = 0.318 * sigma_corr_direct
    mde_lb = 0.318 * sigma_est_lb

    # Confound diagnostics -------------------------------------------------
    # The real geometry floor ~= Delta_real (because Delta_pop ~ 0 => no individual
    # FUNCTION advantage over the pooled population code; so own-vs-single-foreign is
    # geometry). The surrogate reproduces only Delta_sur of it.
    floor_real = float(np.mean(d_real))
    floor_sur = float(np.mean(d_sur))
    floor_reproduced_frac = floor_sur / floor_real if floor_real != 0 else float("nan")
    delta_corr_mean = float(np.mean(d_corr))
    # geometry-confounded iff the surrogate fails to reproduce the floor (so delta_corr
    # is still dominated by geometry) -- operationalized: the surrogate reproduces < half
    # the floor AND delta_corr is not separable from Delta_real (correction barely moves
    # it), AND there is no orthogonal individual-function signal (Delta_pop <= 0).
    surrogate_reproduces_floor = floor_reproduced_frac >= 0.5
    function_signal_exists = float(np.mean(d_pop)) > 0.0      # own must beat pooled pop
    geometry_confounded = (not surrogate_reproduces_floor) or (not function_signal_exists)

    reasons = []
    if mde_direct > BAR:
        reasons.append(f"realized MDE on delta_corr = {mde_direct:.3f} > {BAR} (UNDERPOWERED)")
    if not surrogate_reproduces_floor:
        reasons.append(f"geometry-matched surrogate reproduces only {floor_reproduced_frac*100:.0f}% of "
                       f"the real floor (Delta_sur {floor_sur:.3f} vs Delta_real {floor_real:.3f}); "
                       f"delta_corr {delta_corr_mean:.3f} stays geometry-dominated (CONFOUNDED)")
    if not function_signal_exists:
        reasons.append(f"Delta_pop = {np.mean(d_pop):.3f} <= 0: own individual decoders do NOT beat "
                       f"the pooled population code -> no individual-FUNCTION signal to detect "
                       f"(the own-vs-mismatch advantage is geometry/transfer-failure)")

    powered = (mde_direct <= BAR)
    confound_resolved = surrogate_reproduces_floor and function_signal_exists
    go = powered and confound_resolved
    verdict = ("POWERED -> GO-TO-FREEZE" if go
               else "UNDERPOWERED/CONFOUNDED -> NO-GO (do not freeze, do not run)")

    result = dict(
        seed=SEED, n_cohort=N_COHORT, mde_bar=BAR, block=BLOCK,
        n_streamed_worms=len(worms), shared_basis_size=len(basis),
        frozen_config=dict(norm=cfg["norm"], rank=cfg["rank"], alpha_grid=list(cfg["alpha_grid"]),
                           train_frac=cfg["train_frac"], gap_frac=cfg["gap_frac"],
                           lag_boxcar=cfg["lag_boxcar"], inclusion_fraction=cfg["inclusion_fraction"]),
        per_worm=rows,
        estimand="delta_corr = Delta_mismatch(real) - Delta_mismatch(geometry-matched shared-map surrogate)",
        corrected_bootstrap=boot,
        sigma_est_lowerbound=sigma_est_lb,
        sigma_delta_corr_direct=sigma_corr_direct,
        sigma_delta_corr_combined=sigma_corr_combined,
        MDE_delta_corr=mde_direct, MDE_delta_corr_lowerbound=mde_lb,
        raw_delta_real_sd=float(np.std(d_real, ddof=1)),
        raw_delta_real_mde=float(0.318 * np.std(d_real, ddof=1)),
        confound=dict(floor_real=floor_real, floor_surrogate=floor_sur,
                      floor_reproduced_fraction=floor_reproduced_frac,
                      delta_corr_mean=delta_corr_mean,
                      delta_pop_mean=float(np.mean(d_pop)),
                      surrogate_reproduces_floor=bool(surrogate_reproduces_floor),
                      function_signal_exists=bool(function_signal_exists),
                      geometry_confounded=bool(geometry_confounded)),
        powered=bool(powered), confound_resolved=bool(confound_resolved),
        verdict=verdict, reasons=reasons,
        decision="NO-GO: do not freeze, do not run the real eval" if not go else "GO-TO-FREEZE",
        elapsed_s=round(time.time() - t0, 1),
    )
    out = os.path.join(H.HERE, "flavell_power_v2_result.json")
    with open(out, "w") as f:
        json.dump(result, f, indent=2, default=float)

    print(f"streamed worms: {len(worms)}  shared basis: {len(basis)}")
    print(f"{'worm':>4} {'R2_own':>7} {'R2_mis':>7} {'R2_pop':>7} {'d_real':>7} {'d_pop':>7} {'d_sur':>7} {'d_corr':>7}")
    for i, r in enumerate(rows):
        print(f"{i:>4} {r['r2_own']:7.3f} {r['r2_mis_mean']:7.3f} {r['r2_pop']:7.3f} "
              f"{r['delta_real']:7.3f} {r['delta_pop']:7.3f} {r['delta_sur']:7.3f} {r['delta_corr']:7.3f}")
    print(f"\nmean Delta_real (real floor)      = {floor_real:.3f}")
    print(f"mean Delta_sur  (surrogate floor)  = {floor_sur:.3f}  -> reproduces {floor_reproduced_frac*100:.0f}% of floor")
    print(f"mean delta_corr (corrected)        = {delta_corr_mean:.3f}")
    print(f"mean Delta_pop  (own vs pooled pop)= {np.mean(d_pop):.3f}   (<=0 => no individual FUNCTION signal)")
    print(f"sigma_est (lower bound)            = {sigma_est_lb:.3f}")
    print(f"sigma_delta_corr (direct, N=6)     = {sigma_corr_direct:.3f}  -> MDE = {mde_direct:.3f}")
    print(f"raw Delta_real SD / MDE            = {np.std(d_real, ddof=1):.3f} / {0.318*np.std(d_real, ddof=1):.3f}")
    print(f"\nMDE bar = {BAR}")
    for r in reasons:
        print("  NO-GO because:", r)
    print(f"VERDICT: {verdict}")
    print("wrote", out)


if __name__ == "__main__":
    main()
