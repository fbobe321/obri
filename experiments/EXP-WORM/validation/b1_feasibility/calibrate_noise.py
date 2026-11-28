"""EXP-WORM / B1-FEAS — REALISTIC NOISE CALIBRATION from REAL DANDI:001075 (Randi/Leifer).

!!! READ-ONLY on the real atlas. No data written, no outreach, no biological experiment. !!!

WHY THIS EXISTS
---------------
ON-6's B1 sizing used a TOY readout-noise grid (0.15-0.5) applied to one-hop LINEAR circuits.
The ON-6 review BLOCKER + the owner's binding instruction are the same point: "we shouldn't
commit money based on synthetic experiments that UNDERESTIMATE biological measurement noise."
So before any realistic-scale power study we must anchor the noise model to MEASURED values.

This script reads the on-disk DANDI:001075 cache (EXP-CELEGANS01/cache/trials.npz, the same
97k-trial atlas EXP-SNSR/EXP-CAUSAL2HOP already use) READ-ONLY and estimates the quantities
that actually govern B1 feasibility:

  (1) sigma_w     -- within-(stim,resp,animal) trial-to-trial readout SD (the readout noise).
  (2) rho_intra   -- INTRA-animal test-retest reliability (split trials): the ceiling on how
                     well ANY model can predict the SAME animal's repeat. Spearman-Brown-
                     corrected to single-trial and projected to k-trial averaging.
  (3) rho_across  -- ACROSS-animal reliability (split animals): the ceiling on predicting a
                     HELD-OUT animal from a connectome/model fit on OTHER animals pooled by
                     identity -- the regime EXP-SNSR / receptor-sign actually live in.
  (4) ICC         -- between-animal / total variance (animal-to-animal variation).
  (5) response magnitude distribution + "responsive" fraction (how sparse the signal is).

It then MAPS these onto ON-6's readout-noise axis (noise = readout_sd / signal_sd, so that
reliability rho = 1/(1+noise^2)) so the realistic regime can be read against the ON-6 grid.

Reproducible: fixed RNG seeds; prints a provenance block. Run:
  external/venv-eworm/bin/python validation/b1_feasibility/calibrate_noise.py
"""
from __future__ import annotations

import json
import math
import os
import sys
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORM = os.path.dirname(os.path.dirname(HERE))
EXPROOT = os.path.dirname(WORM)
TRIALS = os.path.join(EXPROOT, "EXP-CELEGANS01", "cache", "trials.npz")

RESP_THRESH = 0.04     # |mean dff| a pair must reach to count as "responsive" (PROPOSAL.md anchor)
N_SPLITS = 25          # random split-half repeats for reliability CIs
MIN_ANIM_ACROSS = 6    # pairs need >= this many animals to estimate across-animal reliability


def _load():
    """READ-ONLY load of the on-disk atlas. Returns cleaned (stim,resp,animals,dff)."""
    d = np.load(TRIALS, allow_pickle=True)
    stim, resp, animals, dff = d["stim"], d["resp"], d["animals"], d["dff"]
    keep = np.array([s.strip() != "" and r.strip() != "" for s, r in zip(stim, resp)])
    return stim[keep], resp[keep], animals[keep], dff[keep].astype(float)


def noise_from_rho(rho):
    """ON-6 readout-noise axis: noise = readout_sd/signal_sd, reliability rho = 1/(1+noise^2)."""
    rho = min(max(rho, 1e-6), 1 - 1e-9)
    return math.sqrt((1.0 - rho) / rho)


def _corr(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.std() < 1e-12 or b.std() < 1e-12:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def spearman_brown(rho_half, parts=0.5):
    """Spearman-Brown: reliability of a measurement `1/parts` times as long as the half.
    parts=0.5 -> double length (two halves combined). Used to turn a split-half r into the
    reliability of the FULL (both-halves) measurement; and inverted to get single-trial r."""
    if rho_half <= 0:
        return rho_half
    k = 1.0 / parts
    return k * rho_half / (1 + (k - 1) * rho_half)


def main():
    stim, resp, animals, dff = _load()
    rng = np.random.default_rng(12345)

    n_an = len(set(animals)); n_st = len(set(stim)); n_rs = len(set(resp))
    out = dict(provenance=dict(source="DANDI:001075 (Randi/Leifer) on-disk cache",
                               path=os.path.relpath(TRIALS, EXPROOT), read_only=True,
                               n_trials=int(len(dff)), n_animals=n_an, n_stim=n_st, n_resp=n_rs))

    # ---- group by (stim,resp,animal) ------------------------------------------------------
    g = defaultdict(list)
    for s, r, a, v in zip(stim, resp, animals, dff):
        g[(s, r, a)].append(float(v))

    # (1) sigma_w : within-group trial SD -------------------------------------------------
    sw, ntr = [], []
    for v in g.values():
        ntr.append(len(v))
        if len(v) >= 2:
            sw.append(np.std(v, ddof=1))
    sw = np.array(sw); ntr = np.array(ntr)
    out["sigma_w"] = dict(median=float(np.median(sw)), mean=float(np.mean(sw)),
                          p25=float(np.percentile(sw, 25)), p75=float(np.percentile(sw, 75)),
                          n_groups_ge2=int(sw.size),
                          trials_per_group_median=int(np.median(ntr)),
                          trials_per_group_p90=int(np.percentile(ntr, 90)))

    # (2) INTRA-animal test-retest reliability (split trials within (stim,resp,animal)) ----
    #     Only groups with >= 2 trials contribute; split-half then correlate across groups.
    intra = []
    groups2 = [(k, np.array(v)) for k, v in g.items() if len(v) >= 2]
    for _ in range(N_SPLITS):
        A, B = [], []
        for _k, v in groups2:
            idx = rng.permutation(len(v)); h = len(v) // 2
            A.append(v[idx[:h]].mean()); B.append(v[idx[h:]].mean())
        intra.append(_corr(A, B))
    intra = np.array([x for x in intra if np.isfinite(x)])
    rho_half_intra = float(intra.mean())
    # most groups have exactly 2 trials -> split-half is 1-trial vs 1-trial => single-trial r.
    rho1 = rho_half_intra
    out["rho_intra"] = dict(
        split_half_mean=rho_half_intra, split_half_sd=float(intra.std()),
        n_groups=len(groups2), note="most groups have 2 trials => split-half ~= single-trial r",
        single_trial_r=rho1,
        k_trial_reliability={str(k): round(1.0 / (1.0 + ((1 - rho1) / max(rho1, 1e-6)) / k), 4)
                             for k in (1, 2, 4, 8, 16)},
        noise_equiv_single_trial=round(noise_from_rho(rho1), 3),
        noise_equiv_by_k={str(k): round(noise_from_rho(rho1) / math.sqrt(k), 3)
                          for k in (1, 2, 4, 8, 16)})

    # per-pair pooled mean (over animals) + per-animal means -------------------------------
    pair_pa = defaultdict(dict)        # (s,r) -> animal -> mean dff
    for (s, r, a), v in g.items():
        pair_pa[(s, r)].setdefault(a, []).append(np.mean(v))
    pair_pa = {k: {a: float(np.mean(vl)) for a, vl in dd.items()} for k, dd in pair_pa.items()}
    pair_mean = {k: float(np.mean(list(dd.values()))) for k, dd in pair_pa.items()}
    sig = np.array(list(pair_mean.values()))
    out["response_magnitude"] = dict(
        n_pairs=len(sig), signal_sd_across_pairs=float(sig.std()),
        abs_median=float(np.median(np.abs(sig))), abs_p90=float(np.percentile(np.abs(sig), 90)),
        abs_p99=float(np.percentile(np.abs(sig), 99)),
        responsive_frac=float(np.mean(np.abs(sig) >= RESP_THRESH)),
        responsive_thresh=RESP_THRESH)

    # (3) ACROSS-animal reliability (split animals) ---------------------------------------
    #     For pairs with >= MIN_ANIM_ACROSS animals, split animals 2 ways, correlate across
    #     pairs. All pairs vs RESPONSIVE-only pairs (the ones a real experiment would select).
    def across_reliability(pair_subset):
        rs = []
        subset = [(k, list(pair_pa[k].values())) for k in pair_subset
                  if len(pair_pa[k]) >= MIN_ANIM_ACROSS]
        for _ in range(N_SPLITS):
            A, B = [], []
            for _k, vals in subset:
                arr = np.array(vals); idx = rng.permutation(len(arr)); h = len(arr) // 2
                A.append(arr[idx[:h]].mean()); B.append(arr[idx[h:]].mean())
            rs.append(_corr(A, B))
        rs = np.array([x for x in rs if np.isfinite(x)])
        return rs, len(subset)

    all_pairs = list(pair_mean.keys())
    resp_pairs = [k for k, m in pair_mean.items() if abs(m) >= RESP_THRESH]
    rs_all, n_all = across_reliability(all_pairs)
    rs_resp, n_resp = across_reliability(resp_pairs)
    # split-half across ~half the animals each; Spearman-Brown up to full-cohort pooled mean
    out["rho_across"] = dict(
        all_pairs=dict(split_half_mean=float(rs_all.mean()), split_half_sd=float(rs_all.std()),
                       n_pairs=n_all,
                       noise_equiv=round(noise_from_rho(max(rs_all.mean(), 1e-6)), 3)),
        responsive_pairs=dict(split_half_mean=float(rs_resp.mean()),
                              split_half_sd=float(rs_resp.std()), n_pairs=n_resp,
                              noise_equiv=round(noise_from_rho(max(rs_resp.mean(), 1e-6)), 3)),
        note=("rho_across is the CEILING on predicting a held-out animal from a model pooled "
              "on OTHER animals by identity (the EXP-SNSR / receptor-sign regime). It is "
              "irreducible by trial-averaging -- only more ANIMALS tighten a pooled mean, not "
              "the single-held-animal prediction."))

    # (4) ICC: between-animal / total, one-way random effects on well-sampled pairs --------
    #     ICC = sigma_b^2 / (sigma_b^2 + sigma_w^2). Use pairs with >= 3 animals & >= 2 trials.
    sb2, sw2, ncomp = [], [], 0
    for (s, r), dd in list(pair_pa.items()):
        amts = pair_pa[(s, r)]
        if len(amts) >= 3:
            vals = np.array(list(amts.values()))
            sb2.append(vals.var(ddof=1)); ncomp += 1
    icc_est = None
    if sb2:
        sb2 = float(np.median(sb2))
        sw2m = float(np.median(sw) ** 2)
        icc_est = sb2 / (sb2 + sw2m) if (sb2 + sw2m) > 0 else None
    out["ICC"] = dict(between_animal_var_median=sb2 if isinstance(sb2, float) else None,
                      icc_estimate=round(icc_est, 3) if icc_est else None,
                      prior_power_md="POWER.md used ICC median 0.066 / mean 0.216 (0.15 mid)")

    # ---- console report -----------------------------------------------------------------
    print("=" * 78)
    print("B1-FEAS REALISTIC NOISE CALIBRATION -- DANDI:001075 (READ-ONLY)")
    print("=" * 78)
    print(f"trials={out['provenance']['n_trials']}  animals={n_an}  stim={n_st}  resp={n_rs}")
    print(f"\n(1) sigma_w (readout noise, within stim-resp-animal trial SD):")
    print(f"    median {out['sigma_w']['median']:.4f}  mean {out['sigma_w']['mean']:.4f} dF/F "
          f"(trials/group median {out['sigma_w']['trials_per_group_median']})")
    print(f"\n(2) INTRA-animal test-retest reliability (readout ceiling):")
    print(f"    single-trial r = {rho1:.3f}  -> noise_equiv = {out['rho_intra']['noise_equiv_single_trial']}")
    print(f"    k-trial reliability: {out['rho_intra']['k_trial_reliability']}")
    print(f"    k-trial noise_equiv: {out['rho_intra']['noise_equiv_by_k']}")
    print(f"\n(3) ACROSS-animal reliability (pooled-prediction ceiling):")
    print(f"    all pairs       r = {rs_all.mean():.3f}  -> noise_equiv = {out['rho_across']['all_pairs']['noise_equiv']}")
    print(f"    responsive only r = {rs_resp.mean():.3f}  -> noise_equiv = {out['rho_across']['responsive_pairs']['noise_equiv']}")
    print(f"\n(4) response magnitude: signal_sd={sig.std():.4f}  responsive_frac="
          f"{out['response_magnitude']['responsive_frac']:.2f} (|mean|>={RESP_THRESH})")
    print(f"    ICC estimate ~ {out['ICC']['icc_estimate']}")

    outdir = os.path.join(HERE, "outputs"); os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "noise_calibration.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, sort_keys=True)
    print(f"\nwrote {path}  (gitignored; md carries the numbers)")
    return out


if __name__ == "__main__":
    main()
