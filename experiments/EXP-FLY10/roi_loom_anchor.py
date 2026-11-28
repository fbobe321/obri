"""EXP-FLY10 -- ROI-level connectome-free loom anchor on DANDI 001869 (unblock attempt).

EXP-FLY08d recovered 198 real photodiode loom onsets but found NO reproducible loom-evoked
response in the raw ~1.88 Hz VOXEL stream (global p=0.47; per-voxel split-half r=-0.002), and
GATED the matched test. Its diagnosis: "the authors' ROI-segmented pipeline, not the raw voxel
stream, is likely required."

STEP 1 FINDING (explore_nwb_structure.py + scan_all_sessions.py): the public 001869 release
carries NO ROI-segmented functional product -- across all 10 sessions there is NO
RoiResponseSeries / Fluorescence / DfOverF / ImageSegmentation / PlaneSegmentation anywhere;
`processing` is empty (only sub-fly-228 has a `behavior_0` module, not ophys); the sole
functional representation is the raw voxel TwoPhotonSeries (256x128x49x3384). So the authors'
ROI product is NOT publicly available.

STEP 2 (this script) therefore gives the diagnosis its FAIREST non-circular test we CAN run:
build a higher-SNR ROI-level representation from the public voxels by ANATOMICAL SPATIAL POOLING
(fixed fly_atlas grid regions -- response-independent, so non-circular), averaging many voxels
per ROI (SNR boost ~sqrt(N_vox)). We then run the SAME connectome-free split-half anchor FLY08d
used (does a reproducible, onset-locked evoked map exist at all?) vs a time-shuffle null, at
several grid granularities. Onsets come ONLY from the photodiode (reused from FLY08d, anti-
circular). The anchor uses NO connectome. If it validates (reproducible evoked ROI map above
null), we LICENSE and run the pre-committed matched test (FLY08d harness). If not, HONEST NULL:
even spatial pooling to ROI level does not recover a loom-evoked signal in the public data ->
the blocker is the public data's SNR/segmentation, not the method.

STRICT: no fitting; onsets from photodiode only; anatomy-fixed ROIs (non-circular); time-shuffle
null; stream only; do NOT manufacture a positive -- matched test runs ONLY if the anchor validates.

Run: .venv/bin/python experiments/EXP-FLY10/roi_loom_anchor.py
Out: results/fly/exp_fly10_roi_loom_anchor.json
"""
from __future__ import annotations

import importlib.util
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

from projectv.living import calcium_obs as co   # noqa: E402
from projectv.living import fly_atlas as fa      # noqa: E402
from projectv.living import fly_nwb as fn        # noqa: E402

# ---- import the FLY08d ready harness READ-ONLY (reuse onsets, constants, stats, matched test) ----
_F08D = os.path.join(ROOT, "experiments", "EXP-FLY08d", "loom_matched_test.py")
_spec = importlib.util.spec_from_file_location("fly08d_harness", _F08D)
h8 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(h8)

DS_1869 = h8.DS_1869
ASSET_226 = h8.ASSET_226
CALCIUM_SHAPE_XYZ = h8.CALCIUM_SHAPE_XYZ         # (256,128,49)
CALCIUM_GRID_UM = h8.CALCIUM_GRID_UM
IMAGING_RATE_HZ = h8.IMAGING_RATE_HZ             # 1.88 Hz effective
spearman = h8.spearman

RNG = np.random.default_rng(10)
GRIDS = [(3, 3, 3), (4, 4, 4), (6, 6, 6)]
PRE = (3, 1)     # baseline window volumes [v-3, v-1]  (same as FLY08d)
POST = (1, 5)    # response window volumes [v+1, v+5]   (same as FLY08d)
STREAM_STRIDE = 6   # finer than FLY08d's 12 -> more voxels pooled per ROI (higher SNR)
ROI_STREAM_CACHE = os.path.join(RES, "exp_fly10_roi_traces_s%d.npz" % STREAM_STRIDE)


# ================================================================= onsets (photodiode; FLY08d)
def recovered_onsets():
    """Reuse FLY08d's photodiode onset recovery (VR cache -> instant). Anti-circular: onsets come
    ONLY from the physical photodiode, never from calcium."""
    M, Mn, Mx, fsd = h8.stream_vr_decimated()
    onsets_s, odiag = h8.detect_onsets(Mx, fsd, chan="In7")
    onset_vols = np.round(onsets_s * IMAGING_RATE_HZ).astype(int)
    return onset_vols, odiag


# ================================================================= ROI trace streaming (high SNR)
def stream_roi_traces(onset_vols, grids, stride=STREAM_STRIDE):
    """Stream FunctionalSeries_GCaMP_0 column-major; pool raw fluorescence into ANATOMICAL ROIs
    (fixed grids) -> per-ROI mean raw-F trace (T,). This is the higher-SNR 'ROI product' surrogate
    (average over many voxels/ROI). Non-circular: ROIs are anatomy-fixed, independent of response.
    Returns {grid: (roi_trace[n_reg,T], roi_nvox[n_reg])}, meta."""
    if os.path.exists(ROI_STREAM_CACHE):
        z = np.load(ROI_STREAM_CACHE, allow_pickle=True)
        out = {}
        for g in grids:
            key = "g%d" % int(np.prod(g))
            out[g] = (z[key + "_trace"], z[key + "_nvox"])
        return out, z["meta"].item()

    # precompute per-voxel region index for each grid (X,Y,Z)
    frames = {g: fa.anat_grid_frame(grid=g) for g in grids}
    regmap = {g: fa.calcium_voxel_regions(frames[g], CALCIUM_SHAPE_XYZ, CALCIUM_GRID_UM)
              for g in grids}  # (X,Y,Z) int

    h, fh = fn.open_nwb(fn.s3_url(ASSET_226, **DS_1869))
    d = h["acquisition/FunctionalSeries_GCaMP_0/data"]
    X, Y, Z, T = d.shape
    xs = list(range(0, X, stride)); ys = list(range(0, Y, stride))
    acc = {g: {"fsum": np.zeros((int(np.prod(g)), T)), "nvox": np.zeros(int(np.prod(g)))} for g in grids}
    nvalid = 0
    for x in xs:
        for y in ys:
            col = np.asarray(d[x, y, :, :], dtype=np.float32)      # (Z, T)
            f0 = np.median(col, axis=1)
            valid = f0 > 1.0
            if not valid.any():
                continue
            zz = np.where(valid)[0]
            nvalid += zz.size
            cv = col[valid]                                        # (nz, T) raw fluorescence
            for g in grids:
                r = regmap[g][x, y, zz]                            # region per valid voxel
                np.add.at(acc[g]["fsum"], r, cv)
                np.add.at(acc[g]["nvox"], r, 1.0)
    out = {}
    save = {}
    for g in grids:
        nv = acc[g]["nvox"]
        trace = np.where(nv[:, None] > 0, acc[g]["fsum"] / np.maximum(nv[:, None], 1), np.nan)
        out[g] = (trace.astype(np.float32), nv.astype(np.int32))
        key = "g%d" % int(np.prod(g))
        save[key + "_trace"] = out[g][0]; save[key + "_nvox"] = out[g][1]
    meta = {"series": "FunctionalSeries_GCaMP_0", "stride": stride, "T": int(T),
            "n_valid_voxels_pooled": int(nvalid), "http_requests": int(fh.nreq),
            "n_columns": len(xs) * len(ys)}
    save["meta"] = np.array(meta, dtype=object)
    np.savez(ROI_STREAM_CACHE, **save)
    return out, meta


# ================================================================= ROI evoked + anchor
def roi_evoked(trace, onset_vols, pre=PRE, post=POST):
    """Per-ROI, per-onset evoked dF/F from a raw-F ROI trace. dF/F via per-ROI median baseline;
    evoked = mean(dff[post window]) - mean(dff[pre window]). Returns (n_reg, n_onset_used), ov."""
    n_reg, T = trace.shape
    ov = onset_vols[(onset_vols - pre[0] >= 0) & (onset_vols + post[1] < T)]
    f0 = np.nanmedian(trace, axis=1)
    good = np.isfinite(f0) & (f0 > 1.0)
    dff = np.full_like(trace, np.nan)
    dff[good] = (trace[good] - f0[good, None]) / f0[good, None]
    pre_m = np.stack([np.nanmean(dff[:, v - pre[0]:v - pre[1] + 1], axis=1) for v in ov], 1)
    post_m = np.stack([np.nanmean(dff[:, v + post[0]:v + post[1] + 1], axis=1) for v in ov], 1)
    evk = post_m - pre_m                     # (n_reg, n_onset)
    return evk, ov, good


def split_half_anchor(evk, good, rng, n_shuffle=500):
    """Connectome-free anchor at ROI level: is the per-ROI peri-onset evoked MAP reproducible
    across independent onset halves? Split-half Spearman of the ROI evoked map vs a time-shuffle
    null (roll each ROI's onset vector independently, then split-half). ROIs with no voxels are
    dropped. Returns dict."""
    ev = evk[good]
    ev = ev[np.all(np.isfinite(ev), axis=1)]
    n_reg, n_on = ev.shape
    if n_reg < 4 or n_on < 6:
        return {"n_rois": int(n_reg), "n_onsets": int(n_on), "insufficient": True}

    def split_corr(order, mat):
        h = n_on // 2
        return spearman(mat[:, order[:h]].mean(1), mat[:, order[h:2 * h]].mean(1))

    true_r = split_corr(np.arange(n_on), ev)
    null = []
    for _ in range(n_shuffle):
        rolled = np.empty_like(ev)
        shifts = rng.integers(1, n_on, n_reg)
        for i in range(n_reg):
            rolled[i] = np.roll(ev[i], shifts[i])
        order = rng.permutation(n_on)
        null.append(split_corr(order, rolled))
    null = np.array([x for x in null if np.isfinite(x)])
    # per-ROI onset-consistency t-stat (mean/sem over onsets) -- how many ROIs beat a shuffle floor
    tstat = ev.mean(1) / (ev.std(1) / np.sqrt(n_on) + 1e-9)
    return {"n_rois": int(n_reg), "n_onsets": int(n_on),
            "split_half_spearman_r": round(float(true_r), 4),
            "shuffle_null_mean": round(float(np.mean(null)), 4),
            "shuffle_null_p95": round(float(np.percentile(null, 95)), 4),
            "empirical_p": round(float((null >= true_r).mean()), 4),
            "per_roi_abs_t_max": round(float(np.max(np.abs(tstat))), 3),
            "per_roi_abs_t_p95": round(float(np.percentile(np.abs(tstat), 95)), 3),
            "validates": bool((null >= true_r).mean() < 0.05 and true_r > np.percentile(null, 95))}


def global_roi_transient(trace, good, onset_vols, rng, pre=12, post=20, n_shuffle=500):
    """Pooled whole-brain (mean over valid ROIs) peri-onset dF/F transient vs time-shuffle null --
    the pooled analogue of FLY08d's global anchor, at higher SNR."""
    f0 = np.nanmedian(trace, axis=1)
    g = good & np.isfinite(f0) & (f0 > 1.0)
    dff = (trace[g] - f0[g, None]) / f0[g, None]
    gtrace = np.nanmean(dff, axis=0)                      # (T,)
    T = len(gtrace); pk = int(round(5 * IMAGING_RATE_HZ))

    def amp(ov):
        segs = np.array([gtrace[v - pre:v + post + 1] for v in ov
                         if v - pre >= 0 and v + post < T and np.all(np.isfinite(gtrace[v - pre:v + post + 1]))])
        if len(segs) == 0:
            return np.nan
        mu = segs.mean(0); lg = np.arange(-pre, post + 1)
        return float(mu[(lg >= 0) & (lg <= pk)].max() - mu[lg < 0].mean())

    ov = onset_vols[(onset_vols - pre >= 0) & (onset_vols + post < T)]
    true_amp = amp(ov)
    null = np.array([amp(rng.integers(pre + 1, T - post - 1, len(ov))) for _ in range(n_shuffle)])
    null = null[np.isfinite(null)]
    return {"peri_onset_amp_dff": round(float(true_amp), 5),
            "shuffle_null_mean": round(float(np.mean(null)), 5),
            "shuffle_null_p95": round(float(np.percentile(null, 95)), 5),
            "empirical_p": round(float((null >= true_amp).mean()), 4)}


# ================================================================= cache cross-check (FLY08d evk)
def cache_pooled_anchor(onset_vols, grids, rng):
    """Cross-check with ZERO new streaming: pool FLY08d's per-voxel per-onset evoked (evk) into the
    anatomical grids and run the split-half anchor. Confirms the streamed-trace result independently
    (different stride=12 voxels, per-voxel-dFF pooling)."""
    OBS = h8.OBS_CACHE
    if not os.path.exists(OBS):
        return {"status": "no_fly08d_cache"}
    z = np.load(OBS, allow_pickle=True)
    evk = z["evk"]                      # (n_vox, n_onset) per-voxel evoked dF/F
    xi, yi, zi = z["xi"], z["yi"], z["zi"]
    out = {}
    for g in grids:
        frame = fa.anat_grid_frame(grid=g)
        regmap = fa.calcium_voxel_regions(frame, CALCIUM_SHAPE_XYZ, CALCIUM_GRID_UM)
        r = regmap[xi, yi, zi]
        n_reg = int(np.prod(g)); n_on = evk.shape[1]
        sums = np.zeros((n_reg, n_on)); cnt = np.zeros(n_reg)
        np.add.at(sums, r, evk)
        np.add.at(cnt, r, 1.0)
        trace_evk = np.where(cnt[:, None] > 0, sums / np.maximum(cnt[:, None], 1), np.nan)
        good = cnt > 0
        res = split_half_anchor(trace_evk, good, rng)
        res["n_rois_with_voxels"] = int(good.sum())
        res["median_vox_per_roi"] = int(np.median(cnt[good])) if good.any() else 0
        out["grid_%d" % n_reg] = res
    return out


def main():
    t0 = time.time()
    rep = {
        "experiment": "EXP-FLY10",
        "goal": "attempt to UNBLOCK the FLY08d gated loom-matched test via an ROI-level connectome-free anchor",
        "session": {"dandiset": "001869", "asset": ASSET_226, "nwb": "sub-fly-226_ses-20240403-0.nwb"},
        "step1_roi_product_inventory": {
            "finding": "NO ROI-segmented functional product in the public 001869 release (all 10 sessions)",
            "checked_types": ["RoiResponseSeries", "Fluorescence", "DfOverF", "ImageSegmentation",
                              "PlaneSegmentation"],
            "processing_modules": "empty in 9/10 sessions; sub-fly-228 has 'behavior_0' (not ophys)",
            "only_functional_representation": "raw voxel TwoPhotonSeries 256x128x49x3384 (GCaMP + TdTomato)",
            "detail_json": "experiments/EXP-FLY10/all_sessions_scan.json",
        },
        "anti_circularity": ("onsets ONLY from the photodiode (reused from FLY08d); ROIs are anatomy-"
                             "fixed grids (response-independent); anchor uses NO connectome; time-shuffle null."),
        "roi_surrogate_note": ("No author ROI exists, so the ROI level is approximated by ANATOMICAL "
                               "SPATIAL POOLING of the public voxels (averaging many voxels/ROI -> higher "
                               "SNR). This is the fairest non-circular ROI test available; it is NOT the "
                               "authors' segmentation. If it fails, the null is robust (SNR/segmentation blocker)."),
        "fixed_params": "GCaMP6f forward-model defaults; PRE-COMMITTED LPLC2+LC4+LC6 drive; NO fitting",
    }

    if not fa.annotations_available():
        rep["status"] = "blocked"; rep["reason"] = "FlyWire annotations absent"
        print(json.dumps(rep, indent=2)); return

    onset_vols, odiag = recovered_onsets()
    rep["onset_recovery"] = {k: odiag[k] for k in ("n_onsets", "iei_median_s", "iei_cv",
                                                   "waveform_stereotypy_median_corr", "first_onset_s",
                                                   "last_onset_s")}

    # ---- (A) streamed high-SNR ROI traces (stride 6) ----------------------------------------
    roi, meta = stream_roi_traces(onset_vols, GRIDS)
    rep["roi_stream_meta"] = meta
    streamed = {}
    for g in GRIDS:
        trace, nvox = roi[g]
        good = nvox > 0
        evk, ov, g2 = roi_evoked(trace, onset_vols)
        anc = split_half_anchor(evk, g2, RNG)
        glob = global_roi_transient(trace, g2, onset_vols, RNG)
        anc["n_onsets_used"] = int(len(ov))
        anc["n_rois_with_voxels"] = int(good.sum())
        anc["median_vox_per_roi"] = int(np.median(nvox[good])) if good.any() else 0
        anc["global_pooled_transient"] = glob
        streamed["grid_%d" % int(np.prod(g))] = anc
    rep["roi_anchor_streamed_s6"] = streamed

    # ---- (B) cache cross-check (FLY08d stride-12 per-voxel evoked, pooled) -------------------
    rep["roi_anchor_cache_crosscheck_s12"] = cache_pooled_anchor(onset_vols, GRIDS, RNG)

    # ---- verdict: does ANY grid / method validate? ------------------------------------------
    validated_grids = []
    for method, block in (("streamed_s6", streamed),
                          ("cache_s12", rep["roi_anchor_cache_crosscheck_s12"])):
        if isinstance(block, dict):
            for gk, res in block.items():
                if isinstance(res, dict) and res.get("validates"):
                    validated_grids.append((method, gk, res["split_half_spearman_r"],
                                            res["empirical_p"]))
    roi_anchor_validates = len(validated_grids) > 0
    rep["roi_anchor_validation"] = {
        "validates": roi_anchor_validates,
        "validated_grids": validated_grids,
        "criterion": "split-half ROI evoked-map Spearman r > shuffle p95 AND empirical p<0.05 (connectome-free)",
    }

    # ---- matched test: ONLY if the ROI anchor validates -------------------------------------
    if roi_anchor_validates:
        rep["loom_matched_test"] = run_matched(onset_vols)
    else:
        rep["loom_matched_test"] = {
            "status": "not_run",
            "reason": ("ROI-level connectome-free anchor did NOT validate: even after anatomical spatial "
                       "pooling (higher SNR), no reproducible loom-onset-locked evoked map survives the "
                       "time-shuffle null. Running the matched test would risk a manufactured positive."),
        }

    rep["interpretation"] = _interpret(rep, roi_anchor_validates)
    rep["elapsed_s"] = round(time.time() - t0, 1)
    out = os.path.join(RES, "exp_fly10_roi_loom_anchor.json")
    with open(out, "w") as fp:
        json.dump(rep, fp, indent=2, default=str)
    print(json.dumps(rep, indent=2, default=str))
    print(f"\n[written] {out}")


def run_matched(onset_vols):
    """Run FLY08d's pre-committed matched test harness READ-ONLY at the 3x3x3 R2 grid. Only reached
    if the ROI anchor validates. Carries FLY08d's SOMA-registration caveat."""
    comp = pd.read_csv(os.path.join(ROOT, "external", "shiu", "2023_03_23_completeness_630_final.csv"))
    shiu_ids = comp.iloc[:, 0].astype("int64").values
    # reuse FLY08d observed voxel pack (act,xi,yi,zi) from its cache for the regional observed pattern
    z = np.load(h8.OBS_CACHE, allow_pickle=True)
    vox = (z["act"], z["xi"], z["yi"], z["zi"], z["gtrace"], z["ov"], z["meta_g"].item())
    GRID = (3, 3, 3); n_reg = int(np.prod(GRID))
    frame = fa.anat_grid_frame(grid=GRID)
    obs = h8.observed_regional(frame, n_reg, vox)
    pred, rho, null, mask, n_mapped = h8.matched_test(shiu_ids, frame, obs, n_reg)
    idx = np.where(mask)[0]; pv, ovv = pred[idx], np.nan_to_num(obs[idx])
    boot = np.array([spearman(pv[s], ovv[s]) for s in
                     (RNG.integers(0, len(idx), len(idx)) for _ in range(1000))])
    boot = boot[np.isfinite(boot)]
    return {
        "condition": "MATCHED (pre-committed LPLC2/LC4/LC6 loom sim vs ROI-validated loom-evoked calcium)",
        "grid": list(GRID), "n_regions_compared": int(mask.sum()), "n_active_neurons_mapped": int(n_mapped),
        "anatomical_spearman_rho": round(float(rho), 4),
        "anatomical_rho_boot_ci95": [round(float(np.percentile(boot, 2.5)), 4),
                                     round(float(np.percentile(boot, 97.5)), 4)],
        "anatomy_scrambled_null_mean": round(float(np.mean(null)), 4),
        "anatomy_scrambled_null_ci95": [round(float(np.percentile(null, 2.5)), 4),
                                        round(float(np.percentile(null, 97.5)), 4)],
        "empirical_p_vs_null": round(float((null >= rho).mean()), 4),
        "anatomy_beats_null": bool(rho > np.percentile(null, 97.5)),
        "caveat_soma_registration": ("R2 registers by SOMA: LC/LPLC VPNs localize to the optic-lobe rim, "
                                     "not their central optic-glomeruli output -- a conservative/mis-localized "
                                     "proxy, reported as a limitation, NOT a free parameter. Different individual."),
    }


def _interpret(r, valid):
    o = r["onset_recovery"]
    msg = [f"EXP-FLY10 unblock attempt. STEP 1: the public DANDI 001869 release contains NO ROI-segmented "
           f"functional product (no RoiResponseSeries/Fluorescence/DfOverF/ImageSegmentation across all 10 "
           f"sessions); the only functional representation is the raw voxel TwoPhotonSeries that FLY08d "
           f"already found null. So the authors' ROI pipeline is NOT publicly available."]
    msg.append(f"STEP 2: reusing FLY08d's {o['n_onsets']} photodiode onsets (anti-circular), we built the "
               f"fairest available ROI surrogate -- anatomical spatial POOLING of the public voxels into "
               f"fixed grids (higher SNR by averaging many voxels/ROI) -- and ran the SAME connectome-free "
               f"split-half anchor vs a time-shuffle null, at 27/64/216 regions, with a stride-12 cache "
               f"cross-check.")
    if valid:
        vg = r["roi_anchor_validation"]["validated_grids"]
        msg.append(f"ROI ANCHOR VALIDATED ({vg}); the pre-committed matched test was LICENSED and run.")
        t = r.get("loom_matched_test", {})
        if "anatomical_spearman_rho" in t:
            msg.append(f"MATCHED TEST: anatomical rho={t['anatomical_spearman_rho']:+.3f} "
                       f"[boot {t['anatomical_rho_boot_ci95']}] vs anatomy-scrambled null "
                       f"{t['anatomy_scrambled_null_mean']:+.3f} (p={t['empirical_p_vs_null']:.3f}); "
                       f"anatomy_beats_null={t['anatomy_beats_null']}. {t['caveat_soma_registration']}")
    else:
        msg.append("ROI ANCHOR DID NOT VALIDATE: even after spatial pooling to ROI level (and at higher "
                   "streaming resolution than FLY08d), NO reproducible loom-onset-locked evoked map survives "
                   "the time-shuffle null at any granularity. HONEST NULL -- the matched test stays GATED "
                   "(not run). The binding blocker is the PUBLIC DATA (no author segmentation + whole-brain "
                   "voxel SNR too low for a localized loom response), NOT the OBRI method: the ready harness "
                   "would accept a genuine ROI product or a higher-SNR evoked recording unchanged, with these "
                   "photodiode onsets.")
    return " ".join(msg)


if __name__ == "__main__":
    main()
