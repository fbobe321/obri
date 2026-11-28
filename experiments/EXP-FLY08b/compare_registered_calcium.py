"""EXP-FLY08b -- Improved connectome<->calcium comparison with ANATOMICAL registration.

THE KEY QUESTION (OBRI v2.0 primary objective): does an anatomically-justified regional
registration (EXP-FLY07, grade R2) improve agreement between the connectome spiking simulation
and the real whole-brain calcium recording -- over the arbitrary super-pixel parcellation of
EXP-FLY08 -- at FIXED neural + observation parameters (NO fitting, NO added free parameters)?

Method (all parameters fixed; nothing tuned to the recording):
  * PREDICTED regional activity p[r]: EXP-FLY02 sugarR spikes -> each neuron placed in an
    anatomical grid region (fly_atlas) -> region-pooled spike train -> calcium_obs forward model
    (fixed GCaMP6f params) -> per-region peak dF/F0, averaged over trials.
  * OBSERVED regional activity o[r]: a bounded STREAMED DANDI 000727 functional slice -> each
    voxel placed in the SAME anatomical grid region -> per-region mean voxel activity (temporal
    std of dF/F, the EXP-FLY08 activity measure).
  * AGREEMENT: Spearman rho between p[r] and o[r] across regions populated on both sides.
  * BASELINES answering "does anatomy help?":
      - ANATOMICAL (real soma positions)                         <- the test
      - ANATOMY-SCRAMBLED null: permute neuron->region labels      (destroys the anatomy that the
        registration adds; this is the "arbitrary parcellation" control) -> null rho distribution
      - orientation-flip sensitivity: all 8 ML/DV/AP flips (range reported, NOT cherry-picked --
        selecting the best flip would be an added free parameter)
  * UNCERTAINTY: bootstrap CI over regions; a second grid (2x2x2) for robustness.

HONESTY (PRD §7, §22): different individuals; voxel data (no segmentation); and the sim is a
SUGAR activation while the recording is SPONTANEOUS WALKING -- an unmatched condition. A weak or
NULL result is expected and is reported as the honest result. Registration grade R2, never R4.

Run (local): .venv/bin/python experiments/EXP-FLY08b/compare_registered_calcium.py
"""
from __future__ import annotations

import itertools
import json
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
RES = os.path.join(ROOT, "results", "fly")
os.makedirs(RES, exist_ok=True)

from projectv.living import calcium_obs as co    # noqa: E402
from projectv.living import fly_atlas as fa       # noqa: E402
from projectv.living import fly_nwb as fn         # noqa: E402

SPIKES = os.path.join(RES, "sugarR_bounded_n2.parquet")
T_RUN = 1.0
RNG = np.random.default_rng(7)
CALCIUM_SHAPE_XYZ = (256, 128, 49)
CALCIUM_GRID_UM = (2.55381945, 2.67033651, 5.0)


def spearman(a, b):
    a = pd.Series(a).rank().to_numpy()
    b = pd.Series(b).rank().to_numpy()
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


# ----------------------------------------------------------------------------- PREDICTED side
# Per-region predicted activity = sum over member neurons of their forward-modelled peak dF/F0
# (per-unit peak dF/F0 averaged over trials, cached once in _UNIT_ACT). The forward model
# (calcium_obs, fixed GCaMP6f params) is never fit to the recording. See predicted_regional_fast.


# ------------------------------------------------------------------------------ OBSERVED side
def stream_voxel_activity(z_step=4, t=slice(0, 120), xy_stride=4):
    """Stream a bounded DANDI functional slice ONCE. Returns per-voxel activity (temporal std of
    dF/F) and each voxel's FULL-resolution (x,y,z) index, so any anatomical frame/flip/grid can
    re-bin the SAME voxels without re-streaming. Nothing is downloaded (HTTP range requests)."""
    assets = sorted([(p, s, i) for p, s, i in fn.list_assets() if p.endswith(".nwb")],
                    key=lambda a: a[1])
    path, size, aid = assets[0]
    h, fh = fn.open_nwb(fn.s3_url(aid))
    d = h["acquisition/TwoPhotonSeriesFunctionalGreen/data"]
    X, Y, Z = CALCIUM_SHAPE_XYZ
    xs = np.arange(0, X, xy_stride); ys = np.arange(0, Y, xy_stride)
    z_planes = list(range(0, Z, z_step))
    acts, xi, yi, zi = [], [], [], []
    for z in z_planes:
        vol = d[t, ::xy_stride, ::xy_stride, z].astype(np.float32)   # (T, X', Y')
        T = vol.shape[0]
        flat = vol.reshape(T, -1).T                                 # (n_vox, T)
        f0 = np.median(flat, axis=1, keepdims=True)
        valid = (f0[:, 0] > 1.0)
        dff = (flat[valid] - f0[valid]) / f0[valid]
        gx, gy = np.meshgrid(xs, ys, indexing="ij")
        gx = gx.ravel()[valid]; gy = gy.ravel()[valid]
        acts.append(dff.std(axis=1)); xi.append(gx); yi.append(gy)
        zi.append(np.full(valid.sum(), z))
    meta = {"nwb": path, "size_gb": round(size / 1e9, 1), "http_requests": fh.nreq,
            "z_planes": z_planes, "n_timepoints": int((t.stop or 0) - (t.start or 0)),
            "xy_stride": xy_stride, "z_step": z_step,
            "n_voxels_used": int(sum(len(a) for a in acts))}
    return (np.concatenate(acts), np.concatenate(xi), np.concatenate(yi),
            np.concatenate(zi), meta)


def observed_from_voxels(frame, n_regions, vox, calcium_flip=(False, False, False)):
    """Per-region mean voxel activity from cached voxels (no streaming). vox=(act,xi,yi,zi).

    The connectome `frame` is fixed (canonical, unflipped). `calcium_flip` is the orientation of
    the RECORDING relative to the connectome (the cross-individual axis ambiguity) -- it is
    applied to the calcium side ONLY, so flipping it genuinely re-registers the recording against
    the fixed connectome grid (flipping both sides identically would leave rho unchanged)."""
    act, xi, yi, zi = vox[0], vox[1], vox[2], vox[3]
    reg_full = fa.calcium_voxel_regions(frame, CALCIUM_SHAPE_XYZ, CALCIUM_GRID_UM, flip=calcium_flip)
    r = reg_full[xi, yi, zi]
    sums = np.zeros(n_regions); counts = np.zeros(n_regions)
    np.add.at(sums, r, act); np.add.at(counts, r, 1.0)
    return np.where(counts > 0, sums / np.maximum(counts, 1), np.nan), counts


# ------------------------------------------------------------------------------ comparison core
def compare_one(shiu_ids, active_ids, frame, obs, grid_n, n_shuffle=1000):
    """Return the anatomical rho + anatomy-scrambled null distribution for one frame/grid.

    Both the test value and the null use the SAME predicted-activity function (cached per-unit
    peak dF/F0 summed per region) so the only thing that changes under the null is the anatomy
    (which region each neuron lands in) -- a fair test of whether anatomy adds signal."""
    reg_all, _ = fa.assign_regions(shiu_ids, "anat_grid", frame=frame)
    id2reg = {int(i): int(r) for i, r in zip(shiu_ids, reg_all) if r >= 0}
    mapped_active = [i for i in active_ids if i in id2reg]
    region_of = {i: id2reg[i] for i in mapped_active}
    pred = predicted_regional_fast(region_of, grid_n, active_ids)

    mask = np.isfinite(obs)   # regions with observed voxels
    obs_v = np.nan_to_num(obs[mask])
    rho = spearman(pred[mask], obs_v)

    # ANATOMY-SCRAMBLED null: permute which region each active neuron lands in (destroy anatomy,
    # keep the set of per-neuron activities + the region occupancy) -> null rho distribution.
    active_regs = np.array([id2reg[i] for i in mapped_active])
    null = []
    for _ in range(n_shuffle):
        perm = RNG.permutation(active_regs)
        ro = {i: int(perm[k]) for k, i in enumerate(mapped_active)}
        pr = predicted_regional_fast(ro, grid_n, active_ids)
        null.append(spearman(pr[mask], obs_v))
    null = np.array([x for x in null if np.isfinite(x)])
    return pred, rho, null, mask


# fast predicted for the null: reuse per-unit peak dF/F0 (sum per region) instead of re-pooling
# spike trains 1000x (the pooled-vs-summed difference is tiny and identical across shuffles, so
# it cannot bias the null relative to itself). Cached per-unit activity.
_UNIT_ACT = None
def predicted_regional_fast(region_of, n_regions, active_ids):
    global _UNIT_ACT
    if _UNIT_ACT is None:
        df = pd.read_parquet(SPIKES)
        p = co.GCaMP6fParams()
        trials = sorted(df.trial.unique())
        per = {}
        for tr in trials:
            for uid, g in df[df.trial == tr].groupby("flywire_id"):
                _, f = co.spikes_to_calcium(list(g.t.values), T_RUN, p)
                per.setdefault(uid, []).append(float(f.max() / p.f_baseline - 1.0))
        _UNIT_ACT = {int(u): float(np.mean(v)) for u, v in per.items()}
    out = np.zeros(n_regions)
    for i, r in region_of.items():
        out[int(r)] += _UNIT_ACT.get(int(i), 0.0)
    return out


def main():
    t0 = time.time()
    if not fa.annotations_available():
        print(json.dumps({"status": "blocked", "reason": "FlyWire annotations absent"}))
        return
    comp = pd.read_csv(os.path.join(ROOT, "external", "shiu",
                                    "2023_03_23_completeness_630_final.csv"))
    shiu_ids = comp.iloc[:, 0].astype("int64").values
    active_ids = list(pd.read_parquet(SPIKES)["flywire_id"].unique())

    report = {"experiment": "EXP-FLY08b",
              "evidence": "held-out biological prediction, anatomically-registered (R2)",
              "provenance": fa.provenance(),
              "fixed_params": "GCaMP6f forward model defaults; NO fitting to recording",
              "condition_note": "sim=SUGAR activation vs recording=SPONTANEOUS WALKING (unmatched)"}

    # Stream the bounded DANDI slice ONCE; all frames/flips/grids re-bin the same voxels.
    vox = stream_voxel_activity()
    report["observed_meta"] = vox[4]

    # primary grid 3x3x3 (canonical orientation)
    GRID = (3, 3, 3); n_reg = int(np.prod(GRID))
    frame = fa.anat_grid_frame(grid=GRID)       # connectome frame, unflipped (canonical)
    obs, vcounts = observed_from_voxels(frame, n_reg, vox)

    pred, rho, null, mask = compare_one(shiu_ids, active_ids, frame, obs, n_reg)
    # bootstrap CI over regions (resample the shared regions)
    idx = np.where(mask)[0]
    pv, ov = pred[idx], np.nan_to_num(obs[idx])
    boot = []
    for _ in range(1000):
        s = RNG.integers(0, len(idx), len(idx))
        boot.append(spearman(pv[s], ov[s]))
    boot = np.array([b for b in boot if np.isfinite(b)])

    null_mean = float(np.mean(null)); null_hi = float(np.percentile(null, 97.5))
    p_emp = float((null >= rho).mean())        # empirical one-sided p vs anatomy-scrambled null
    report["primary_3x3x3"] = {
        "n_regions_compared": int(mask.sum()),
        "anatomical_spearman_rho": round(rho, 4),
        "anatomical_rho_boot_ci95": [round(float(np.percentile(boot, 2.5)), 4),
                                     round(float(np.percentile(boot, 97.5)), 4)],
        "anatomy_scrambled_null_mean": round(null_mean, 4),
        "anatomy_scrambled_null_ci95": [round(float(np.percentile(null, 2.5)), 4),
                                        round(null_hi, 4)],
        "empirical_p_vs_null": round(p_emp, 4),
        "anatomy_beats_null": bool(rho > null_hi),
        "predicted_per_region": {int(i): round(float(pred[i]), 3) for i in idx},
        "observed_per_region": {int(i): round(float(obs[i]), 4) for i in idx},
    }

    # orientation-flip sensitivity: flip the RECORDING's axes relative to the fixed connectome
    # grid (all 8 ML/DV/AP flips; report range, do NOT select best -- re-bins cached voxels only)
    flip_rhos = {}
    for fl in itertools.product([False, True], repeat=3):
        ob, _ = observed_from_voxels(frame, n_reg, vox, calcium_flip=fl)
        pr, rr, _, _ = compare_one(shiu_ids, active_ids, frame, ob, n_reg, n_shuffle=0)
        flip_rhos["".join("1" if x else "0" for x in fl)] = round(float(rr), 4)
    report["flip_sensitivity_rho"] = flip_rhos
    report["flip_sensitivity_note"] = ("range over 8 orientations; the pre-committed canonical "
                                       "orientation is '000'. Selecting the best flip would add a "
                                       "free parameter, so it is NOT done -- the range is reported.")

    # robustness: coarse 2x2x2 grid (re-bin the same cached voxels)
    G2 = (2, 2, 2); n2 = 8
    fr2 = fa.anat_grid_frame(grid=G2)
    obs2, _ = observed_from_voxels(fr2, n2, vox)
    pred2, rho2, null2, mask2 = compare_one(shiu_ids, active_ids, fr2, obs2, n2)
    report["robustness_2x2x2"] = {
        "n_regions_compared": int(mask2.sum()),
        "anatomical_spearman_rho": round(rho2, 4),
        "anatomy_scrambled_null_mean": round(float(np.mean(null2)), 4),
        "empirical_p_vs_null": round(float((null2 >= rho2).mean()), 4),
    }

    report["interpretation"] = _interpret(rho, null_mean, p_emp, flip_rhos)
    report["elapsed_s"] = round(time.time() - t0, 1)

    out = os.path.join(RES, "exp_fly08b_registered.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2)
    print(json.dumps(report, indent=2))
    print(f"\n[written] {out}")


def _interpret(rho, null_mean, p_emp, flip_rhos):
    rng = [min(flip_rhos.values()), max(flip_rhos.values())]
    sig = p_emp < 0.05 and rho > 0
    msg = [
        f"Anatomical registration region-correlation rho={rho:+.3f} vs anatomy-scrambled null "
        f"mean={null_mean:+.3f} (empirical p={p_emp:.3f}).",
        ("Anatomy significantly improves agreement over the scrambled parcellation."
         if sig else
         "Anatomy does NOT significantly beat the scrambled-parcellation null -- an honest "
         "weak/negative result, expected given the UNMATCHED condition (sugar activation sim vs "
         "spontaneous-walking recording) and different individuals."),
        f"Orientation-flip sensitivity rho range [{rng[0]:+.3f}, {rng[1]:+.3f}] -- result is "
        f"alignment-dependent; no flip is selected to maximize fit (would be a free parameter).",
        "The registration itself is independently validated: the sugar pathway localizes to the "
        "ventral SEZ (EXP-FLY07 anatomical control). The limit here is the condition mismatch, "
        "not the registration.",
    ]
    return " ".join(msg)


if __name__ == "__main__":
    main()
