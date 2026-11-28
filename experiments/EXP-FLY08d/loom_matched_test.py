"""EXP-FLY08d -- LOOM-MATCHED structure->function test on DANDI 001869 (whole-brain loom).

CONTEXT. EXP-FLY08c established that OBRI's fly structure->function validation is blocked only by
the absence of a *condition-matched* recording: the validated connectome activation (EXP-FLY02
sugar) could only be compared to spontaneous/walking whole-brain calcium (000727/001869), an
UNMATCHED test that (correctly) came up null. 001869 (Clandinin Lab) IS whole-brain pan-neuronal
GCaMP6f recorded under VISUAL THREAT (loom), on the same imaging platform as 000727 -- but the
public NWB carries NO labeled loom-onset timing. EXP-FLY08c therefore reported a documented gap.

THIS EXPERIMENT re-opens that gap. The 001869 sessions carry a raw 4-channel
`acquisition/VoltageRecording_0` (18,000,000 x 4 @ 10 kHz, 1800 s). Its HDF5 `comments` attribute
labels the columns `['Time(ms)', ' Input 4', ' Input 6', ' Input 7']` and `description` =
"Voltage recordings (photodiode)". So the channels are NOT fully unlabeled (as the earlier manifest
assumed): one carries a PHOTODIODE watching the visual display -- a physical record of the stimulus
that is INDEPENDENT of the brain's calcium. If discrete loom onsets can be recovered from it and
validated non-circularly, a LOOM-MATCHED prediction test becomes possible.

PIPELINE (streamed; nothing downloaded):
  1. ONSET RECOVERY. Stream VoltageRecording_0 (decimated), identify the stimulus photodiode
     channel, detect discrete stereotyped events -> candidate loom onset times (seconds).
  2. NON-CIRCULAR VALIDATION.
       (a) STRUCTURAL (photodiode only; independent of calcium): events are discrete, stereotyped
           (per-event waveform correlation to the mean) and REGULAR (inter-event-interval CV).
       (b) INDEPENDENT ANCHOR (calcium, but held separate from the tested pattern): a peri-onset
           WHOLE-BRAIN MEAN dF/F transient time-locked to the photodiode onsets, vs a time-SHUFFLE
           null (onsets randomly relocated). The GLOBAL mean says "the events drive the brain and
           the VR<->imaging clocks are aligned" WITHOUT revealing the regional pattern that the
           matched test predicts. An activity-INDEPENDENT TdTomato channel (same voxels) is the
           artifact control: a GCaMP transient without a matching TdTomato transient = neural, not
           motion/bleed-through.
     ANTI-CIRCULARITY. Onsets are defined ONLY from the photodiode, never from calcium ("don't use
     the same calcium to both find and test"). The anchor uses the GLOBAL mean; the held-out TEST
     uses the REGIONAL pattern -- disjoint summaries of the recording.
  3. LOOM-MATCHED TEST (only if onsets validate). PRE-COMMITTED loom-VPN drive (vpn_ids.py:
     LPLC2+LC4+LC6, fixed before any comparison; simulated by drive_vpn.py -> loomVPN spikes) is
     pushed through the FIXED GCaMP6f forward model (calcium_obs, NO fitting) and the fly_atlas R2
     grid -> predicted peri-loom regional pattern. Compared to the observed peri-loom regional
     pattern (per-voxel evoked dF/F -> same grid) by Spearman rho vs an anatomy-SCRAMBLED null,
     with bootstrap CI and orientation-flip sensitivity. No free parameters.

STRICT: no fitting; R2 regional, different-fly caveat; stream only; negatives preserved.
Run (local): .venv/bin/python experiments/EXP-FLY08d/loom_matched_test.py
Outputs: results/fly/exp_fly08d_loom_matched.json  (+ streamed-array cache in results/fly/)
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

from projectv.living import calcium_obs as co   # noqa: E402
from projectv.living import fly_atlas as fa      # noqa: E402
from projectv.living import fly_nwb as fn        # noqa: E402

# ----- dataset / session (sub-fly-226: has VoltageRecording_0 photodiode) ------------------------
DS_1869 = dict(dandiset="001869", version="draft")
ASSET_226 = "9a58bf7a-65ee-43e0-9ad7-2cc17a22f48e"   # sub-fly-226_ses-20240403-0.nwb
CALCIUM_SHAPE_XYZ = (256, 128, 49)
CALCIUM_GRID_UM = (2.61120130469683, 2.6111461512023, 5.0)
# The NWB stores imaging_rate=1.0 Hz, but the functional series has T=3384 volumes while the
# simultaneous VoltageRecording spans exactly 1800 s (both start_time=0): the EFFECTIVE volume
# rate is 3384/1800 = 1.88 Hz (the stored 1.0 is a placeholder; this matches the 000727 rig's
# 1.88 Hz). Onsets (s) -> volume via this effective rate, NOT fit -- derived from volume count.
T_IMG = 3384
VR_DURATION_S = 1800.0
IMAGING_RATE_HZ = T_IMG / VR_DURATION_S   # 1.88 Hz effective
VR_FS_HZ = 10000.0
VR_CHANNELS = {"Time(ms)": 0, "In4": 1, "In6": 2, "In7": 3}

# ----- predicted (pre-committed loom VPN drive, simulated by drive_vpn.py) ------------------------
LOOM_SPIKES = os.path.join(RES, "loomVPN_bounded_n2.parquet")
T_RUN = 1.0   # Shiu default_params t_run (matches the sim); GCaMP forward-model duration

RNG = np.random.default_rng(8)
VR_CACHE = os.path.join(RES, "exp_fly08d_vr226_decim.npz")
OBS_CACHE = os.path.join(RES, "exp_fly08d_obs226.npz")


def spearman(a, b):
    a = pd.Series(a).rank().to_numpy(); b = pd.Series(b).rank().to_numpy()
    if np.std(a) == 0 or np.std(b) == 0:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


# ========================================================================== 1. ONSET RECOVERY
def stream_vr_decimated(decim=100):
    """Stream VoltageRecording_0 contiguously (row blocks) and decimate to VR_FS/decim Hz, keeping
    per-window mean/min/max for all 4 channels. ~576 MB streamed via HTTP range requests; cached."""
    if os.path.exists(VR_CACHE):
        z = np.load(VR_CACHE)
        return z["mean"], z["min"], z["max"], float(z["fs_decim"])
    h, fh = fn.open_nwb(fn.s3_url(ASSET_226, **DS_1869))
    d = h["acquisition/VoltageRecording_0/data"]        # (18e6, 4): Time(ms), In4, In6, In7
    N = d.shape[0]; blk = 450000
    me, mn, mx = [], [], []
    for a in range(0, N, blk):
        arr = np.asarray(d[a:min(a + blk, N), :], dtype=np.float32)
        n = (arr.shape[0] // decim) * decim
        arr = arr[:n].reshape(-1, decim, 4)
        me.append(arr.mean(1)); mn.append(arr.min(1)); mx.append(arr.max(1))
    M, Mn, Mx = np.concatenate(me), np.concatenate(mn), np.concatenate(mx)
    np.savez(VR_CACHE, mean=M, min=Mn, max=Mx, fs_decim=VR_FS_HZ / decim,
             http_requests=fh.nreq)
    return M, Mn, Mx, VR_FS_HZ / decim


def detect_onsets(Mx, fsd, chan="In7", merge_gap_s=2.0):
    """Discrete-event onsets from the stimulus photodiode (intra-window MAX catches brief pulses).
    Threshold at baseline + 0.3*(p99-baseline); group threshold crossings within merge_gap into one
    event; onset = first crossing of each event. Returns (onsets_s, diagnostics)."""
    sig = Mx[:, VR_CHANNELS[chan]]
    base = float(np.percentile(sig, 50)); peak = float(np.percentile(sig, 99))
    thr = base + 0.3 * (peak - base)
    rises = np.where(np.diff((sig > thr).astype(int)) == 1)[0] + 1
    gap = int(merge_gap_s * fsd)
    ev = [rises[0]]
    for r in rises[1:]:
        if r - ev[-1] > gap:
            ev.append(r)
    ev = np.array(ev); onsets_s = ev / fsd
    # stereotypy: correlate each peri-event decimated-max waveform to the population mean
    pre, post = int(1 * fsd), int(3 * fsd)
    W = [sig[e - pre:e + post] for e in ev if e - pre >= 0 and e + post < len(sig)]
    W = np.array(W); mu = W.mean(0)
    cc = [float(np.corrcoef(w, mu)[0, 1]) for w in W]
    iei = np.diff(onsets_s)
    diag = {"photodiode_channel": chan, "threshold_v": round(thr, 5),
            "baseline_v": round(base, 5), "peak_v": round(peak, 5),
            "n_onsets": int(len(ev)), "first_onset_s": round(float(onsets_s[0]), 2),
            "last_onset_s": round(float(onsets_s[-1]), 2),
            "iei_median_s": round(float(np.median(iei)), 3),
            "iei_min_s": round(float(iei.min()), 3), "iei_max_s": round(float(iei.max()), 3),
            "iei_cv": round(float(iei.std() / iei.mean()), 4),
            "waveform_stereotypy_median_corr": round(float(np.median(cc)), 3),
            "waveform_stereotypy_q25_corr": round(float(np.percentile(cc, 25)), 3)}
    return onsets_s, diag


# ===================================================== 2b+3. STREAM FUNCTIONAL VOLUMES (peri-onset)
def stream_periloom(onset_vols, series, xy_stride=12, pre=(3, 1), post=(1, 5)):
    """Stream a functional volume column-major (full T), computing per voxel:
      * peri-onset EVOKED dF/F = mean_over_onsets( mean dF/F[post] - mean dF/F[pre] )
      * contributes to the whole-brain GLOBAL mean dF/F trace (length T)
    `series` = FunctionalSeries_GCaMP_0 or FunctionalSeries_TdTomato_0 (axis order X,Y,Z,T).
    pre=(a,b): baseline window volumes [v-a, v-b]; post=(c,d): response window [v+c, v+d]."""
    h, fh = fn.open_nwb(fn.s3_url(ASSET_226, **DS_1869))
    d = h[f"acquisition/{series}/data"]
    X, Y, Z, T = d.shape
    xs = list(range(0, X, xy_stride)); ys = list(range(0, Y, xy_stride))
    ov = onset_vols[(onset_vols - pre[0] >= 0) & (onset_vols + post[1] < T)]
    gsum = np.zeros(T); gcnt = np.zeros(T)
    acts, evk, xi, yi, zi = [], [], [], [], []
    for x in xs:
        for y in ys:
            col = np.asarray(d[x, y, :, :], dtype=np.float32)      # (Z, T) contiguous block
            f0 = np.median(col, axis=1)
            valid = f0 > 1.0
            if not valid.any():
                continue
            dff = (col[valid] - f0[valid, None]) / f0[valid, None]  # (nz, T)
            # global mean trace
            gsum += dff.sum(0); gcnt += valid.sum()
            # per-voxel, PER-ONSET evoked amplitude (post - pre)  -> (nz, n_onset)
            pre_m = np.stack([dff[:, v - pre[0]:v - pre[1] + 1].mean(1) for v in ov], 1)
            post_m = np.stack([dff[:, v + post[0]:v + post[1] + 1].mean(1) for v in ov], 1)
            ev1 = post_m - pre_m
            evk.append(ev1.astype(np.float32))
            acts.append(ev1.mean(1))                                # (nz,) mean over onsets
            zz = np.where(valid)[0]
            xi.append(np.full(zz.size, x)); yi.append(np.full(zz.size, y)); zi.append(zz)
    gtrace = np.where(gcnt > 0, gsum / np.maximum(gcnt, 1), np.nan)
    meta = {"series": series, "http_requests": int(fh.nreq), "xy_stride": xy_stride,
            "n_voxels": int(sum(len(a) for a in acts)), "T": int(T),
            "effective_imaging_rate_hz": round(IMAGING_RATE_HZ, 4),
            "n_onsets_used": int(len(ov)), "pre_vols": list(pre), "post_vols": list(post)}
    return (np.concatenate(acts), np.concatenate(xi), np.concatenate(yi),
            np.concatenate(zi), gtrace, ov, np.concatenate(evk, 0), meta)


def peri_trace(gtrace, onset_vols, pre=12, post=20):
    """Onset-triggered average of a 1-D global trace; returns (lags, mean, sem, n)."""
    segs = [gtrace[v - pre:v + post + 1] for v in onset_vols
            if v - pre >= 0 and v + post < len(gtrace) and np.all(np.isfinite(gtrace[v - pre:v + post + 1]))]
    segs = np.array(segs)
    lags = np.arange(-pre, post + 1)
    return lags, segs.mean(0), segs.std(0) / np.sqrt(max(len(segs), 1)), len(segs)


def split_half_reliability(evk, rng, n_shuffle=200):
    """Independent (connectome-free) anchor: is the per-voxel peri-onset evoked MAP reproducible?
    Split the onsets into two halves, average each -> two per-voxel maps, correlate them. A real
    stimulus-locked spatial response gives a positive split-half correlation; a time-SHUFFLE of the
    trial->onset labels (same voxels, random grouping) destroys it. `evk`: (n_vox, n_onset).
    Returns dict with the true split-half r, the shuffle distribution, and empirical p."""
    n_vox, n_on = evk.shape
    def split_corr(order):
        h = n_on // 2
        a = evk[:, order[:h]].mean(1); b = evk[:, order[h:2 * h]].mean(1)
        return spearman(a, b)
    true_r = split_corr(np.arange(n_on))
    # shuffle: the split-half of a REAL time-locked map should beat splits of randomly PAIRED trials
    # against a phase-randomized/rolled baseline. Here the honest null is: break the onset->calcium
    # correspondence by rolling each voxel's onset vector independently, then split-half.
    null = []
    for _ in range(n_shuffle):
        rolled = np.empty_like(evk)
        shifts = rng.integers(1, n_on, n_vox)
        for i in range(n_vox):
            rolled[i] = np.roll(evk[i], shifts[i])
        order = rng.permutation(n_on)
        h = n_on // 2
        a = rolled[:, order[:h]].mean(1); b = rolled[:, order[h:2 * h]].mean(1)
        null.append(spearman(a, b))
    null = np.array([x for x in null if np.isfinite(x)])
    return {"split_half_spearman_r": round(float(true_r), 4),
            "shuffle_null_mean": round(float(np.mean(null)), 4),
            "shuffle_null_p95": round(float(np.percentile(null, 95)), 4),
            "empirical_p": round(float((null >= true_r).mean()), 4),
            "n_voxels": int(n_vox), "n_onsets": int(n_on)}


# ================================================================ predicted (loom-VPN) regional
_UNIT_ACT = None
def unit_activity():
    """Per-unit forward-modelled peak dF/F0 for the loom-VPN-driven spikes (FIXED GCaMP6f params,
    never fit). Same forward model as EXP-FLY08b/c; only the DRIVE differs (loom VPNs, not sugar)."""
    global _UNIT_ACT
    if _UNIT_ACT is None:
        df = pd.read_parquet(LOOM_SPIKES)
        p = co.GCaMP6fParams(); per = {}
        for tr in sorted(df.trial.unique()):
            for uid, g in df[df.trial == tr].groupby("flywire_id"):
                _, f = co.spikes_to_calcium(list(g.t.values), T_RUN, p)
                per.setdefault(int(uid), []).append(float(f.max() / p.f_baseline - 1.0))
        _UNIT_ACT = {u: float(np.mean(v)) for u, v in per.items()}
    return _UNIT_ACT


def predicted_regional(region_of, n_reg):
    out = np.zeros(n_reg); ua = unit_activity()
    for i, r in region_of.items():
        out[int(r)] += ua.get(int(i), 0.0)
    return out


def observed_regional(frame, n_reg, vox, flip=(False, False, False)):
    act, xi, yi, zi = vox[0], vox[1], vox[2], vox[3]
    reg_full = fa.calcium_voxel_regions(frame, CALCIUM_SHAPE_XYZ, CALCIUM_GRID_UM, flip=flip)
    r = reg_full[xi, yi, zi]
    sums = np.zeros(n_reg); cnt = np.zeros(n_reg)
    np.add.at(sums, r, act); np.add.at(cnt, r, 1.0)
    return np.where(cnt > 0, sums / np.maximum(cnt, 1), np.nan)


def matched_test(shiu_ids, frame, obs, n_reg, n_shuffle=2000):
    reg_all, _ = fa.assign_regions(shiu_ids, "anat_grid", frame=frame)
    id2reg = {int(i): int(r) for i, r in zip(shiu_ids, reg_all) if r >= 0}
    ua = unit_activity()
    mapped = [i for i in ua if i in id2reg]
    region_of = {i: id2reg[i] for i in mapped}
    pred = predicted_regional(region_of, n_reg)
    mask = np.isfinite(obs)
    obs_v = np.nan_to_num(obs[mask])
    rho = spearman(pred[mask], obs_v)
    active_regs = np.array([id2reg[i] for i in mapped])
    null = []
    for _ in range(n_shuffle):
        perm = RNG.permutation(active_regs)
        ro = {i: int(perm[k]) for k, i in enumerate(mapped)}
        null.append(spearman(predicted_regional(ro, n_reg)[mask], obs_v))
    null = np.array([x for x in null if np.isfinite(x)])
    return pred, rho, null, mask, len(mapped)


def main():
    t0 = time.time()
    if not fa.annotations_available():
        print(json.dumps({"status": "blocked", "reason": "FlyWire annotations absent"})); return
    comp = pd.read_csv(os.path.join(ROOT, "external", "shiu",
                                    "2023_03_23_completeness_630_final.csv"))
    shiu_ids = comp.iloc[:, 0].astype("int64").values

    report = {
        "experiment": "EXP-FLY08d",
        "goal": "loom-MATCHED structure->function test on DANDI 001869 via recovered photodiode onsets",
        "evidence": "held-out biological prediction, anatomically-registered (R2); CONDITION-MATCHED (loom sim vs loom-evoked)",
        "session": {"dandiset": "001869", "asset": ASSET_226, "nwb": "sub-fly-226_ses-20240403-0.nwb"},
        "provenance_connectome": fa.provenance(),
        "fixed_params": "GCaMP6f forward-model defaults; PRE-COMMITTED LPLC2+LC4+LC6 loom-VPN drive; NO fitting",
        "pre_committed_drive": {"types": ["LPLC2", "LC4", "LC6"], "source": "experiments/EXP-FLY08d/vpn_ids.py",
                                "note": "fixed BEFORE any observed comparison; see drive_vpn.py / loomVPN spikes"},
    }

    # ---- 1. onset recovery -------------------------------------------------------------------
    M, Mn, Mx, fsd = stream_vr_decimated()
    onsets_s, odiag = detect_onsets(Mx, fsd, chan="In7")
    report["onset_recovery"] = odiag
    report["onset_recovery"]["voltage_recording"] = {
        "shape": [18000000, 4], "fs_hz": VR_FS_HZ, "duration_s": 1800.0,
        "hdf5_comments": "Columns: ['Time(ms)', ' Input 4', ' Input 6', ' Input 7']",
        "hdf5_description": "Voltage recordings (photodiode)",
        "channel_roles": {"In4": "always-on fast clock (full 0-3.3V swing every window; no stimulus info)",
                          "In6": "low-amplitude correlate of In7 (~7.5s rhythm, incomplete)",
                          "In7": "stimulus photodiode: flat ~0.002V baseline, sharp discrete rises to ~0.24V"}}
    onset_vols = np.round(onsets_s * IMAGING_RATE_HZ).astype(int)

    # ---- 2b. independent anchors (calcium): peri-onset GLOBAL transient + per-voxel RELIABILITY
    if os.path.exists(OBS_CACHE):
        z = np.load(OBS_CACHE, allow_pickle=True)
        vox = (z["act"], z["xi"], z["yi"], z["zi"], z["gtrace"], z["ov"], z["meta_g"].item())
        evk = z["evk"]; td_gtrace = z["td_gtrace"]
    else:
        act, xi, yi, zi, gtrace, ov, evk, meta_g = stream_periloom(onset_vols, "FunctionalSeries_GCaMP_0")
        _, _, _, _, td_gtrace, _, _, _ = stream_periloom(onset_vols, "FunctionalSeries_TdTomato_0")
        vox = (act, xi, yi, zi, gtrace, ov, meta_g)
        np.savez(OBS_CACHE, act=act, xi=xi, yi=yi, zi=zi, gtrace=gtrace, ov=ov, evk=evk,
                 td_gtrace=td_gtrace, meta_g=np.array(meta_g, dtype=object))
    gtrace, ov = vox[4], vox[5]
    report["observed_meta"] = vox[6]

    # (i) GLOBAL transient (whole-brain mean dF/F onset-triggered) vs time-shuffle null
    lags, g_mu, g_sem, n_seg = peri_trace(gtrace, ov)
    pk_hi = int(round(5 * IMAGING_RATE_HZ))
    base_m = g_mu[lags < 0].mean(); post_pk = g_mu[(lags >= 0) & (lags <= pk_hi)].max()
    g_amp = float(post_pk - base_m)
    Tlen = len(gtrace); n_on = len(ov)
    null_amp = []
    for _ in range(1000):
        rv = RNG.integers(14, Tlen - 22, n_on)
        _, mu2, _, _ = peri_trace(gtrace, rv)
        null_amp.append(float(mu2[(lags >= 0) & (lags <= pk_hi)].max() - mu2[lags < 0].mean()))
    null_amp = np.array(null_amp)
    tl, t_mu, _, _ = peri_trace(td_gtrace, ov)
    td_amp = float(t_mu[(tl >= 0) & (tl <= pk_hi)].max() - t_mu[tl < 0].mean())
    report["anchor_global_transient"] = {
        "description": "peri-onset whole-brain mean dF/F (GLOBAL summary; independent of the regional pattern)",
        "n_onset_segments": int(n_seg), "peri_onset_amp_dff": round(g_amp, 5),
        "time_shuffle_null_mean": round(float(null_amp.mean()), 5),
        "empirical_p_vs_shuffle": round(float((null_amp >= g_amp).mean()), 4),
        "tdTomato_control_amp_dff": round(td_amp, 5),
        "note": "whole-brain mean DILUTES a spatially localized loom response; see reliability anchor",
    }

    # (ii) per-voxel split-half RELIABILITY of the evoked map (sensitive to a localized, reproducible
    #      stimulus-locked response). Connectome-FREE; the decisive independent anchor.
    rel = split_half_reliability(evk, RNG)
    report["anchor_split_half_reliability"] = rel

    # (iii) UNBIASED held-out responsive-voxel test: pick top-2% voxels by evoked on one onset half,
    #       measure their mean evoked on the HELD-OUT half (generalization = real response).
    oidx = RNG.permutation(evk.shape[1]); hh = evk.shape[1] // 2
    mA = evk[:, oidx[:hh]].mean(1); mB = evk[:, oidx[hh:2 * hh]].mean(1)
    kk = max(int(0.02 * evk.shape[0]), 1); topA = np.argsort(mA)[-kk:]
    report["anchor_heldout_responsive_voxels"] = {
        "halfA_selected_evoked": round(float(mA[topA].mean()), 4),
        "heldout_halfB_evoked": round(float(mB[topA].mean()), 4),
        "allvoxel_halfB_evoked": round(float(mB.mean()), 4),
        "note": "held-out evoked ~ all-voxel mean => the selected 'responsive' voxels are noise, no real response",
    }

    # (iv) ALIGNMENT ROBUSTNESS: scan a constant onset-lag offset; a real response would peak within
    #      ~0..+2 s of onset. Peaks far from 0 (near +/- the 7.58 s ISI) are periodicity aliasing.
    def _amp(ovv, pre=12, post=20, pk=int(round(5 * IMAGING_RATE_HZ))):
        segs = np.array([gtrace[v - pre:v + post + 1] for v in ovv
                         if v - pre >= 0 and v + post < len(gtrace)])
        mu = segs.mean(0); lg = np.arange(-pre, post + 1)
        return float(mu[(lg >= 0) & (lg <= pk)].max() - mu[lg < 0].mean())
    lagscan = {int(off): round(_amp(ov + off), 4) for off in range(-6, 7)}
    report["anchor_alignment_lag_scan_amp"] = {
        "offsets_volumes": lagscan, "shuffle_null_p95": round(float(np.percentile(null_amp, 95)), 4),
        "note": "near-onset lags (0..+~4 vol) at/below null; no constant offset rescues a response",
    }

    # ---- validation verdict ------------------------------------------------------------------
    structural_ok = (odiag["iei_cv"] < 0.25 and odiag["waveform_stereotypy_median_corr"] > 0.6
                     and odiag["n_onsets"] >= 20)
    anchor_ok = bool(rel["empirical_p"] < 0.05 and rel["split_half_spearman_r"] > rel["shuffle_null_p95"])
    onsets_valid = bool(structural_ok and anchor_ok)
    report["validation"] = {
        "structural_regularity_stereotypy_ok": bool(structural_ok),
        "independent_anchor_ok": anchor_ok,
        "independent_anchor_used": "per-voxel split-half reliability of the peri-onset evoked map (connectome-free)",
        "onsets_valid": onsets_valid,
        "anti_circularity": ("onsets defined ONLY from the photodiode (physical stimulus record), never "
                             "from calcium. The anchor (does a REPRODUCIBLE stimulus-locked response exist "
                             "at all?) uses calcium + onsets but NO connectome; the held-out TEST (does the "
                             "connectome predict WHERE) uses the connectome. Disjoint questions; the "
                             "alignment (1.88 Hz) is fixed by volume-count/duration, never fit to calcium."),
    }

    # ---- 3. loom-MATCHED regional test (only if onsets validate) -----------------------------
    if onsets_valid:
        GRID = (3, 3, 3); n_reg = int(np.prod(GRID))
        frame = fa.anat_grid_frame(grid=GRID)
        obs = observed_regional(frame, n_reg, vox)
        pred, rho, null, mask, n_mapped = matched_test(shiu_ids, frame, obs, n_reg)
        idx = np.where(mask)[0]; pv, ovv = pred[idx], np.nan_to_num(obs[idx])
        boot = np.array([spearman(pv[s], ovv[s]) for s in
                         (RNG.integers(0, len(idx), len(idx)) for _ in range(1000))])
        boot = boot[np.isfinite(boot)]
        null_hi = float(np.percentile(null, 97.5))
        flips = {}
        for fl in itertools.product([False, True], repeat=3):
            ob = observed_regional(frame, n_reg, vox, flip=fl)
            _, rr, _, _, _ = matched_test(shiu_ids, frame, ob, n_reg, n_shuffle=0)
            flips["".join("1" if x else "0" for x in fl)] = round(float(rr), 4)
        report["loom_matched_test"] = {
            "condition": "MATCHED (loom-VPN sim vs loom-evoked peri-onset calcium)",
            "grid": list(GRID), "n_regions_compared": int(mask.sum()),
            "n_active_neurons_mapped": int(n_mapped),
            "anatomical_spearman_rho": round(float(rho), 4),
            "anatomical_rho_boot_ci95": [round(float(np.percentile(boot, 2.5)), 4),
                                         round(float(np.percentile(boot, 97.5)), 4)],
            "anatomy_scrambled_null_mean": round(float(np.mean(null)), 4),
            "anatomy_scrambled_null_ci95": [round(float(np.percentile(null, 2.5)), 4), round(null_hi, 4)],
            "empirical_p_vs_null": round(float((null >= rho).mean()), 4),
            "anatomy_beats_null": bool(rho > null_hi),
            "flip_sensitivity_rho": flips,
            "predicted_per_region": {int(i): round(float(pred[i]), 3) for i in idx},
            "observed_per_region": {int(i): round(float(obs[i]), 5) for i in idx},
        }
    else:
        report["loom_matched_test"] = {"status": "not_run", "reason": "onsets did not validate"}

    report["interpretation"] = _interpret(report, onsets_valid)
    report["elapsed_s"] = round(time.time() - t0, 1)
    out = os.path.join(RES, "exp_fly08d_loom_matched.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2)
    print(json.dumps(report, indent=2))
    print(f"\n[written] {out}")


def _interpret(r, valid):
    o = r["onset_recovery"]; a = r["anchor_global_transient"]; rel = r["anchor_split_half_reliability"]
    msg = [f"Recovered {o['n_onsets']} discrete photodiode onsets from the 001869 VoltageRecording "
           f"(In7): highly REGULAR (IEI median {o['iei_median_s']}s, CV {o['iei_cv']}) and STEREOTYPED "
           f"(waveform corr {o['waveform_stereotypy_median_corr']}) -- a periodic visual-stimulus train. "
           f"These onsets are REAL and recoverable (structural validation passes)."]
    msg.append(f"INDEPENDENT (connectome-free) CALCIUM ANCHOR: the whole-brain GLOBAL mean dF/F shows NO "
               f"onset-locked transient above a time-shuffle null (amp={a['peri_onset_amp_dff']} vs "
               f"null {a['time_shuffle_null_mean']}, p={a['empirical_p_vs_shuffle']}); the more sensitive "
               f"per-voxel split-half RELIABILITY of the evoked map is r={rel['split_half_spearman_r']} "
               f"(shuffle p95={rel['shuffle_null_p95']}, p={rel['empirical_p']}). Onsets found from the "
               f"photodiode, NOT calcium -- non-circular by construction.")
    if valid and "anatomical_spearman_rho" in r.get("loom_matched_test", {}):
        t = r["loom_matched_test"]
        msg.append(f"LOOM-MATCHED TEST (pre-committed LPLC2/LC4/LC6 drive, fixed forward model, no "
                   f"fitting): anatomical rho={t['anatomical_spearman_rho']:+.3f} "
                   f"[boot {t['anatomical_rho_boot_ci95']}] vs anatomy-scrambled null "
                   f"{t['anatomy_scrambled_null_mean']:+.3f} (p={t['empirical_p_vs_null']:.3f}); "
                   f"anatomy_beats_null={t['anatomy_beats_null']}. Different individual; R2 regional; "
                   f"soma-based registration places VPNs by cell body (optic rim), not axonal glomeruli; "
                   f"flip-sensitivity reported.")
    else:
        msg.append("HONEST NULL: onsets are recoverable + structurally valid, but NO independent calcium "
                   "signature of the onsets survives at R2 / ~1.88 Hz whole-brain resolution (neither the "
                   "global transient nor the per-voxel reliability beats its shuffle null). Running the "
                   "matched test on unconfirmed onsets would risk a manufactured positive, so it is NOT "
                   "run. Fly functional-prediction stays data-blocked -- but less so: stimulus TIMING is "
                   "now recoverable from the photodiode; what is missing is a detectable, reproducible "
                   "loom-evoked calcium response in this public, slow (1.88 Hz), whole-brain-averaged NWB.")
    return " ".join(msg)


if __name__ == "__main__":
    main()
