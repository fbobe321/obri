"""EXP-WORM / B1-FEAS — REALISTIC-SCALE power/sizing for the three B1 experiment types.

!!! SYNTHETIC design-validation at REALISTIC scale+noise. NOT biological evidence. !!!
Launches no biological experiment, draws no biological conclusion. CPU-only. The frozen
receptor-sign run (.22/.21, gpu/outputs/addprop/) is NOT touched. No data committed.

WHAT IS REALISTIC HERE (vs ON-6's one-hop LINEAR 30-neuron toy, per its review's BLOCKER)
-----------------------------------------------------------------------------------------
  * SCALE + ANATOMY: the REAL Cook hermaphrodite connectome (302 neurons, cook_herm.npz),
    real sparsity + sign, not a random 30-node density-0.25 graph.
  * NONLINEARITY: the project's REAL graded recurrent forward model (gpu/worm_infer.Forward:
    sigmoid graded release, chem exc/inh + gap, RK2-settled tail-mean) -- recurrent + saturating,
    not one-hop-linear. So "measured functional weights" are NOT near-tautologically sufficient.
  * NOISE: a TWO-LEVEL noise model CALIBRATED to DANDI:001075 (calibrate_noise.py):
      - readout noise  (nu  = 3.55 x signal variance, single trial; /k with k trials)
      - animal idiosyncrasy (alpha = 4.55 x signal variance; irreducible by trial-averaging)
    pinned by BOTH measured reliabilities (intra single-trial r=0.61, across-animal r=0.11).
  * POOLING: the two regimes the design can live in --
      SAME-ANIMAL  (B1-B co-registered: measure weights in a prep, predict the SAME prep):
                   readout-limited, ceiling rho_intra ~ 0.93 at k=8.
      ACROSS-ANIMAL(pool by identity, predict a held-out animal -- EXP-SNSR / receptor-sign):
                   idiosyncrasy-limited, ceiling rho_across ~ 0.18 (k->inf), 0.11 (k=1).

THE THREE EXPERIMENT TYPES (owner-named):
  1. PROPERTY-ADDITION: does adding the measured functional-weight field beat the count-only
     connectome AND a matched edge-shuffle, on held-out identities, under realistic noise?
  2. NOISE-CEILING: the measured intra/across reliability (from calibrate_noise.py) IS the
     ceiling; here we size how many animals x trials pin it to a target CI.
  3. MODEL-EXPANSION: is a richer model (full nonlinear recurrent) distinguishable from a
     reduced one (first-hop linear), and is there HEADROOM below the measured ceiling to detect
     it? (If the achievable correlation already sits at the across-animal ceiling, no.)

Heavy forward runs are BOUNDED (O(10), cached in-process); all power Monte-Carlo varies only the
cheap calibrated-noise/pooling layer. Run:
  external/venv-eworm/bin/python validation/b1_feasibility/realistic_sizing.py [--quick]
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORM = os.path.dirname(os.path.dirname(HERE))
GPU = os.path.join(WORM, "gpu")
sys.path.insert(0, GPU)
os.environ.setdefault("OMP_NUM_THREADS", "4")

# ---- calibrated two-level noise (from calibrate_noise.py; both measured anchors) -----------
ALPHA = 4.55       # animal-idiosyncrasy variance / signal variance (irreducible by trials)
NU = 3.55          # single-trial readout variance / signal variance (scales as /k)
RHO_INTRA = {1: 0.61, 2: 0.76, 4: 0.86, 8: 0.93, 16: 0.96}
RHO_ACROSS = {1: 0.11, 2: 0.14, 4: 0.16, 8: 0.17, 16: 0.17, 10**9: 0.18}


def _amp_spearman_pooled(pred, obs, ridx_by_s):
    """Mean over stim-identities of Spearman(|pred|, |obs|) across each identity's responders.
    pred/obs: (S,N). ridx_by_s: list per stim of responder neuron indices."""
    from scipy.stats import spearmanr
    vals = []
    for si, ridx in enumerate(ridx_by_s):
        if len(ridx) < 3:
            continue
        a = np.abs(pred[si, ridx]); b = np.abs(obs[si, ridx])
        if a.std() < 1e-12 or b.std() < 1e-12:
            continue
        rho = spearmanr(a, b).correlation
        if np.isfinite(rho):
            vals.append(rho)
    return float(np.mean(vals)) if vals else float("nan")


def _rankcorr(a, b):
    from scipy.stats import spearmanr
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.std() < 1e-12 or b.std() < 1e-12:
        return float("nan")
    r = spearmanr(a, b).correlation
    return float(r) if np.isfinite(r) else float("nan")


def build_fields(n_stim, seed=0, steps=300, wsigma_grid=(0.6, 1.2, 2.5), n_shuf=4):
    """Run the REAL nonlinear forward a BOUNDED number of times on the real connectome to get
    response fields. The MEASURED property is a per-edge functional-weight field (lognormal
    sigma = effect-size knob) on the count connectome; `wsigma_grid` sweeps its EFFECT SIZE
    (how much measured functional weights depart, in held-out consequence, from the counts).
    For each wsigma: a TRUTH field (count*Wedge) + n_shuf matched edge-shuffles. Shared across
    sigmas: count-only baseline + first-hop LINEAR reduced model. Returns fields + responder idx.
    """
    import worm_infer as WI
    rng = np.random.default_rng(seed)
    npz = np.load(os.path.join(GPU, "outputs", "cook_herm.npz"), allow_pickle=True)
    names = list(map(str, npz["names"])); chem = npz["chem"].astype(np.float32)
    gap = npz["gap"].astype(np.float32); sign = npz["sign"].astype(np.float32)
    N = len(names)
    WI.STEPS = steps
    stim_idx = list(rng.choice(N, size=n_stim, replace=False))
    theta = np.array([[0.2, 0.8, 0.8, 0.3, 0.0, 0.2]], np.float32)   # mid-prior true params
    emask = chem > 0

    def fwd(chem_field):
        f = WI.Forward(names, chem_field.astype(np.float32), gap, sign, device="cpu")
        R, bad = f.responses_batched(theta, stim_idx)
        return R[0]                       # (S,N)

    count = fwd(chem)                     # count-only connectome (shared baseline)
    # first-hop LINEAR reduced model (shared): signed count adjacency @ stim one-hot
    A = (chem * sign[:, None])
    Rlin = np.zeros((n_stim, N), np.float32)
    for k, s in enumerate(stim_idx):
        x = np.zeros(N); x[s] = 1.0
        Rlin[k] = A @ x

    byw = {}
    for ws in wsigma_grid:
        Wedge = np.ones_like(chem)
        Wedge[emask] = np.exp(ws * rng.standard_normal(int(emask.sum()))).astype(np.float32)
        truth = fwd(chem * Wedge)
        shuffles = []
        for i in range(n_shuf):
            tmp = np.ones_like(chem); tmp[emask] = rng.permutation(Wedge[emask].copy())
            shuffles.append(fwd(chem * tmp))
        # responder set per stim defined on THIS truth (SNSR-style top-k eligibility)
        ridx = [np.argsort(-np.abs(truth[si]))[:30] for si in range(n_stim)]
        # noise-free effect size (per-id amp-Spearman: truth beats count / shuffle)
        sf = _per_id_scores(truth, truth, ridx)
        scn = _per_id_scores(count, truth, ridx)
        ssh = np.mean([_per_id_scores(shuffles[i], truth, ridx) for i in range(n_shuf)], axis=0)
        byw[ws] = dict(truth=truth, shuffles=shuffles, ridx=ridx,
                       eff_vs_count=float(np.nanmean(sf - scn)),
                       eff_vs_shuf=float(np.nanmean(sf - ssh)),
                       signal_sd=float(np.std(truth)))
    return dict(byw=byw, count=count, linear=Rlin, N=N, n_stim=n_stim,
                signal_sd=float(np.std(byw[wsigma_grid[0]]["truth"])))


def add_noise(truth, regime, k_trials, rng, signal_var):
    """Observation = truth + animal-idiosyncrasy (if across) + readout/sqrt(k).
    Variances are in units of signal_var (calibrated ALPHA, NU)."""
    S, N = truth.shape
    obs = truth.copy()
    sd_read = math.sqrt(NU * signal_var / k_trials)
    obs = obs + sd_read * rng.standard_normal((S, N))
    if regime == "across":
        sd_anim = math.sqrt(ALPHA * signal_var)
        obs = obs + sd_anim * rng.standard_normal((S, N))   # one held animal's idiosyncrasy
    return obs


def property_addition_power(w, count, n_stim, regime, k_trials, n_cond_grid,
                            n_held_frac=0.34, seeds=40):
    """Type 1: power that measured functional weights beat a MATCHED edge-shuffle (the decisive
    null) on held identities, under realistic noise -- for ONE effect size `w`. GO = paired
    (func - mean-shuffle) held-identity bootstrap 95% CI-lower > 0. Also tracks beats-count.
    Returns {N: power} and {N: beats_count_frac}."""
    truth = w["truth"]; shuffles = w["shuffles"]; ridx_all = w["ridx"]; sv = w["signal_sd"] ** 2
    res = {}; resc = {}
    for ncond in n_cond_grid:
        gos = 0; bc = 0
        for s in range(seeds):
            rng = np.random.default_rng(1000 + s + 101 * ncond)
            # resample conditions WITH replacement if ncond > n_stim (emulate more conditions)
            cond = rng.choice(n_stim, size=ncond, replace=(ncond > n_stim))
            n_held = max(5, round(ncond * n_held_frac))
            held = cond[:n_held]
            rid = [ridx_all[c] for c in held]
            obs = add_noise(truth[held], regime, k_trials, rng, sv)
            sc_func = _per_id_scores(truth[held], obs, rid)
            sc_cnt = _per_id_scores(count[held], obs, rid)
            sc_shuf = np.mean([_per_id_scores(sh[held], obs, rid) for sh in shuffles], axis=0)
            d = sc_func - sc_shuf; d = d[np.isfinite(d)]
            if len(d) < 3:
                continue
            if _boot_ci_low(d, rng) > 0:
                gos += 1
            dcnt = (sc_func - sc_cnt); dcnt = dcnt[np.isfinite(dcnt)]
            if np.nanmean(dcnt) > 0:
                bc += 1
        res[ncond] = round(gos / seeds, 3); resc[ncond] = round(bc / seeds, 3)
    return res, resc


def _per_id_scores(pred, obs, ridx):
    from scipy.stats import spearmanr
    out = []
    for i, rid in enumerate(ridx):
        a = np.abs(pred[i, rid]); b = np.abs(obs[i, rid])
        if a.std() < 1e-12 or b.std() < 1e-12:
            out.append(np.nan); continue
        r = spearmanr(a, b).correlation
        out.append(r if np.isfinite(r) else np.nan)
    return np.array(out)


def _boot_ci_low(d, rng, nb=2000, z=0.025):
    idx = rng.integers(0, len(d), size=(nb, len(d)))
    means = d[idx].mean(axis=1)
    return float(np.quantile(means, z))


def noise_ceiling_sizing():
    """Type 2: the ceiling is MEASURED (calibrate_noise.py). Here: how many animals pin the
    across-animal reliability estimate to a target half-width, and the trial-averaging curve.
    Reliability SE ~ (1-r^2)/sqrt(n_pairs_eff); animals enter via per-pair animal counts."""
    out = {"intra_ceiling_by_k": RHO_INTRA, "across_ceiling_by_k": RHO_ACROSS}
    # CI half-width of a correlation estimate over M responsive pairs (Fisher z): ~1.96/sqrt(M-3)
    out["pairs_for_corr_CI"] = {f"half_width_{hw}": int(round((1.96 / hw) ** 2 + 3))
                                for hw in (0.1, 0.05, 0.03)}
    return out


def model_expansion_headroom(w, linear, regime, k_trials, seeds=40):
    """Type 3: absolute achievable amp-Spearman of the richer (nonlinear recurrent) vs reduced
    (first-hop linear) model, vs the measured ceiling. If both already sit at the ceiling, or
    the gap is below its sampling sd, model-expansion is undetectable in that regime."""
    truth = w["truth"]; nl = w["truth"]; lin = linear; ridx = w["ridx"]; sv = w["signal_sd"] ** 2
    dnl, dlin = [], []
    for s in range(seeds):
        rng = np.random.default_rng(7000 + s)
        obs = add_noise(truth, regime, k_trials, rng, sv)
        dnl.append(np.nanmean(_per_id_scores(nl, obs, ridx)))
        dlin.append(np.nanmean(_per_id_scores(lin, obs, ridx)))
    dnl = np.array(dnl); dlin = np.array(dlin)
    ceil = RHO_INTRA.get(k_trials, 0.93) if regime == "same" else RHO_ACROSS.get(k_trials, 0.17)
    return dict(regime=regime, k=k_trials, ceiling=ceil,
                nonlinear_absolute=round(float(np.nanmean(dnl)), 4),
                linear_absolute=round(float(np.nanmean(dlin)), 4),
                gap_nl_minus_lin=round(float(np.nanmean(dnl - dlin)), 4),
                gap_sd=round(float(np.nanstd(dnl - dlin)), 4))


def main(quick=False):
    t0 = time.time()
    n_stim = 40 if quick else 64
    seeds = 12 if quick else 40
    steps = 150 if quick else 220
    wgrid = (0.6, 2.5) if quick else (0.6, 1.2, 2.5)
    nshuf = 3 if quick else 4
    print(f"[B1-FEAS realistic sizing] building forward fields: {n_stim} stim, steps={steps}, "
          f"wsigma={wgrid} (SYNTHETIC; real Cook connectome + real nonlinear forward) ...",
          flush=True)
    data = build_fields(n_stim=n_stim, seed=0, steps=steps, wsigma_grid=wgrid, n_shuf=nshuf)
    print(f"  fields built in {time.time()-t0:.0f}s  signal_sd={data['signal_sd']:.4f}", flush=True)
    for ws, w in data["byw"].items():
        print(f"  wsigma={ws}: NOISE-FREE effect  func-vs-count={w['eff_vs_count']:.3f}  "
              f"func-vs-shuffle={w['eff_vs_shuf']:.3f}", flush=True)

    ncg = [20, 40, 80] if quick else [20, 40, 80, 160, 320]
    out = {"synthetic": True, "note": "REALISTIC-scale B1 feasibility. NOT biological evidence.",
           "calibration": {"ALPHA": ALPHA, "NU": NU, "rho_intra": RHO_INTRA,
                           "rho_across": RHO_ACROSS},
           "n_stim_simulated": n_stim, "signal_sd": data["signal_sd"],
           "effect_sizes": {str(ws): dict(func_vs_count=round(w["eff_vs_count"], 4),
                                          func_vs_shuffle=round(w["eff_vs_shuf"], 4))
                            for ws, w in data["byw"].items()}}

    print("\n== TYPE 1: PROPERTY-ADDITION power (func weights beat matched edge-shuffle) ==")
    out["property_addition"] = {}
    for ws, w in data["byw"].items():
        for regime, ks in [("same", [8, 16]), ("across", [8])]:
            for k in ks:
                pw, bc = property_addition_power(w, data["count"], n_stim, regime, k, ncg,
                                                 seeds=seeds)
                key = f"w{ws}_{regime}_k{k}"
                out["property_addition"][key] = dict(power=pw, beats_count_frac=bc)
                print(f"  {key:20s} eff(vs-shuf)={w['eff_vs_shuf']:.3f}: power {pw}")

    print("\n== TYPE 2: NOISE-CEILING (measured) + sizing to estimate it ==")
    out["noise_ceiling"] = noise_ceiling_sizing()
    print(f"  intra ceiling by k:  {RHO_INTRA}")
    print(f"  across ceiling by k: {RHO_ACROSS}")
    print(f"  pairs for corr CI half-width: {out['noise_ceiling']['pairs_for_corr_CI']}")

    print("\n== TYPE 3: MODEL-EXPANSION headroom (nonlinear vs first-hop linear) ==")
    out["model_expansion"] = {}
    w0 = data["byw"][list(data["byw"])[0]]
    for regime, k in [("same", 8), ("same", 16), ("across", 8)]:
        me = model_expansion_headroom(w0, data["linear"], regime, k, seeds=seeds)
        out["model_expansion"][f"{regime}_k{k}"] = me
        print(f"  regime={regime:6s} k={k:2d}: nl={me['nonlinear_absolute']} "
              f"lin={me['linear_absolute']} gap={me['gap_nl_minus_lin']}+-{me['gap_sd']} "
              f"ceiling={me['ceiling']}")

    outdir = os.path.join(HERE, "outputs"); os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "realistic_sizing.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, sort_keys=True)
    print(f"\nwall={time.time()-t0:.0f}s  wrote {path} (gitignored)")
    return out


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
