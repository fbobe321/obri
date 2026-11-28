"""EXP-FLY08 -- First regional connectome<->recording calcium comparison (OBRI PRD v2.0 §22).

Pipeline:
  1. Load spikes from the Shiu LIF 'sugarR' activation (external/shiu; via EXP-FLY02 output
     results/fly/sugarR_bounded_n2.parquet -- 21 right sugar neurons @150 Hz, 630 release).
  2. Forward-model spikes -> predicted GCaMP6f calcium at the REAL 1.88 Hz functional rate
     (projectv.living.calcium_obs). NO fitting to the recording.
  3. Stream a BOUNDED slice of DANDI 000727 functional calcium (projectv.living.fly_nwb;
     range requests only, nothing downloaded) and compute observed per-voxel calcium.
  4. Compare predicted vs observed on registration-FREE quantities, against mean & shuffled
     baselines, with bootstrap uncertainty.

HONESTY (PRD §7): connectome and recording are DIFFERENT flies; recording is voxel data with
no neuron segmentation. Comparisons are REGIONAL / distributional (R1-R2) ONLY. No same-
individual (R4) or per-neuron correspondence is claimed. A weak/negative result is expected and
reported as such.

Run (local): .venv/bin/python experiments/EXP-FLY08/compare_regional_calcium.py
"""
from __future__ import annotations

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
from projectv.living import fly_nwb as fn        # noqa: E402

SPIKES = os.path.join(RES, "sugarR_bounded_n2.parquet")
T_RUN = 1.0            # s, Shiu trial duration (params t_run=1000 ms)
N_POP = 127_400       # total neurons in the 630 release (completeness rows)
RNG = np.random.default_rng(7)


def gini(x: np.ndarray) -> float:
    """Gini concentration of a non-negative activity vector (0=uniform, 1=all in one unit)."""
    x = np.sort(np.asarray(x, dtype=float))
    x = x - min(x.min(), 0.0)
    n = len(x)
    if n == 0 or x.sum() == 0:
        return float("nan")
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def lag1(x):
    """Lag-1 temporal autocorrelation (Pearson) of a trace."""
    x = np.asarray(x, float)
    x = x - x.mean()
    d = (x * x).sum()
    return float((x[:-1] * x[1:]).sum() / d) if d > 0 else float("nan")


def boot_ci(vals, stat, n=1000):
    vals = np.asarray(vals)
    out = [stat(vals[RNG.integers(0, len(vals), len(vals))]) for _ in range(n)]
    out = np.array([o for o in out if np.isfinite(o)])
    return float(np.nanmean(out)), float(np.nanpercentile(out, 2.5)), float(np.nanpercentile(out, 97.5))


# ----------------------------------------------------------------------------- PREDICTED side
def predicted_activity():
    """Per-neuron predicted peak dF/F0 over the sugar activation (mean across trials), padded
    with zeros to the full population. Returns (per_unit_activity, meta)."""
    df = pd.read_parquet(SPIKES)
    trials = sorted(df.trial.unique())
    p = co.GCaMP6fParams()
    per_trial = {}
    for tr in trials:
        sub = df[df.trial == tr]
        acts = {}
        for uid, g in sub.groupby("flywire_id"):
            _, f = co.spikes_to_calcium(list(g.t.values), duration=T_RUN, params=p)
            acts[uid] = float(f.max() / p.f_baseline - 1.0)   # peak dF/F0
        per_trial[tr] = acts
    units = sorted(set().union(*[set(a) for a in per_trial.values()]))
    act = np.array([np.mean([per_trial[tr].get(u, 0.0) for tr in trials]) for u in units])
    return act, {"n_active_units": len(units), "n_trials": len(trials),
                 "mean_peak_dff_active": float(act.mean()), "max_peak_dff": float(act.max())}


def predicted_acf_timescale():
    """Stationary calcium ACF timescale predicted by the forward model at 1.88 Hz, from a long
    Poisson-driven unit (synthetic; characterizes the indicator+acquisition temporal filter)."""
    p = co.GCaMP6fParams()
    dur = 600.0
    rate = 3.0                                  # Hz modest drive
    sts = np.sort(RNG.uniform(0, dur, int(rate * dur)))
    _, f = co.spikes_to_calcium(list(sts), duration=dur, params=p)
    return co.autocorr_timescale(f, p.frame_rate), lag1(f)


# ----------------------------------------------------------------------------- OBSERVED side
def _grid_regions(vol, grid=8):
    """Pool a (T, X, Y) volume into (T, grid*grid) regional mean traces (anatomical super-pixels).
    A region integrates many voxels -> real-SNR regional calcium (how a neuropil would be read)."""
    T, X, Y = vol.shape
    xi = np.array_split(np.arange(X), grid)
    yi = np.array_split(np.arange(Y), grid)
    cols = []
    for ax in xi:
        for ay in yi:
            if len(ax) and len(ay):
                cols.append(vol[:, ax][:, :, ay].reshape(T, -1).mean(axis=1))
    return np.array(cols)   # (n_regions, T)


def observed_calcium(z_planes=(12, 24, 36), t=slice(0, 152), xy_stride=2, grid=8):
    """Stream a bounded DANDI 000727 functional slice -> per-voxel AND regional dF/F traces.
    Returns (voxel_dff[n_vox,T], voxel_activity[n_vox], region_dff[n_reg,T], meta)."""
    assets = [(p, s, i) for p, s, i in fn.list_assets() if p.endswith(".nwb")]
    assets.sort(key=lambda a: a[1])
    path, size, aid = assets[0]
    h, fh = fn.open_nwb(fn.s3_url(aid))
    d = h["acquisition/TwoPhotonSeriesFunctionalGreen/data"]
    vox_traces, reg_raw = [], []
    for z in z_planes:
        vol = d[t, ::xy_stride, ::xy_stride, z].astype(np.float32)   # (T, X', Y')
        T = vol.shape[0]
        vox_traces.append(vol.reshape(T, -1).T)                     # (n_vox, T)
        reg_raw.append(_grid_regions(vol, grid))                    # (grid^2, T)
    vox = np.vstack(vox_traces)
    # voxel dF/F
    f0 = np.median(vox, axis=1, keepdims=True)
    valid = (f0[:, 0] > 1.0)
    vox, f0 = vox[valid], f0[valid]
    vox_dff = (vox - f0) / f0
    vox_act = vox_dff.std(axis=1)
    # regional dF/F (pooled -> real SNR)
    reg = np.vstack(reg_raw)
    rf0 = np.median(reg, axis=1, keepdims=True)
    rvalid = (rf0[:, 0] > 1.0)
    reg, rf0 = reg[rvalid], rf0[rvalid]
    reg_dff = (reg - rf0) / rf0
    meta = {"nwb": path, "size_gb": round(size / 1e9, 1), "http_requests": fh.nreq,
            "z_planes": list(z_planes), "n_timepoints": int(vox_dff.shape[1]),
            "xy_stride": xy_stride, "grid_per_plane": grid, "n_voxels": int(vox_dff.shape[0]),
            "n_regions": int(reg_dff.shape[0]), "imaging_rate_hz": co.DANDI_000727_RATE_HZ}
    return vox_dff, vox_act, reg_dff, meta


# ----------------------------------------------------------------------------- main
def main():
    t0 = time.time()
    report = {"experiment": "EXP-FLY08", "evidence": "held-out biological prediction (regional, R1-R2)"}

    # PREDICTED
    pred_act, pred_meta = predicted_activity()
    pred_full = np.concatenate([pred_act, np.zeros(N_POP - len(pred_act))])
    pred_acf, pred_lag1 = predicted_acf_timescale()
    report["predicted"] = pred_meta | {
        "sparseness_gini_active": gini(pred_act),
        "sparseness_gini_fullpop": gini(pred_full),
        "frac_active_of_pop": len(pred_act) / N_POP,
        "acf_timescale_s": pred_acf,
        "acf_lag1": pred_lag1,
    }

    # OBSERVED (streamed)
    vox_dff, obs_act, reg_dff, obs_meta = observed_calcium()
    rate = co.DANDI_000727_RATE_HZ

    def acf_set(traces):
        v = np.array([co.autocorr_timescale(tr, rate) for tr in traces])
        return v[np.isfinite(v)]

    # REGIONAL (pooled, real-SNR) ACF timescale -- the honest regional calcium signal
    reg_acf = acf_set(reg_dff)
    # per-voxel ACF (noise-floor reference)
    vidx = RNG.choice(len(vox_dff), min(400, len(vox_dff)), replace=False)
    vox_acf = acf_set(vox_dff[vidx])
    # shuffled baselines: destroy temporal structure -> ACF timescale collapses to sub-frame floor
    reg_sh = reg_dff.copy()
    for i in range(len(reg_sh)):
        RNG.shuffle(reg_sh[i])
    sh_acf = acf_set(reg_sh)

    # lag-1 autocorrelation (the sensitive statistic at this slow sampling rate)
    reg_l1 = np.array([lag1(tr) for tr in reg_dff]); reg_l1 = reg_l1[np.isfinite(reg_l1)]
    vox_l1 = np.array([lag1(vox_dff[i]) for i in vidx]); vox_l1 = vox_l1[np.isfinite(vox_l1)]
    sh_l1 = np.array([lag1(tr) for tr in reg_sh]); sh_l1 = sh_l1[np.isfinite(sh_l1)]

    m, lo, hi = boot_ci(obs_act, gini)
    am, alo, ahi = boot_ci(reg_acf, np.mean)
    lm, llo, lhi = boot_ci(reg_l1, np.mean)
    frame_dt = 1.0 / rate
    report["observed"] = obs_meta | {
        "sparseness_gini": m, "sparseness_gini_ci95": [lo, hi],
        "mean_dff_std": float(obs_act.mean()),
        "frame_dt_s": round(frame_dt, 3),
        "regional_acf_timescale_s_mean": am, "regional_acf_timescale_s_ci95": [alo, ahi],
        "regional_lag1_mean": lm, "regional_lag1_ci95": [llo, lhi],
        "voxel_lag1_mean": float(np.mean(vox_l1)),
        "shuffled_lag1_mean": float(np.mean(sh_l1)),
    }

    # COMPARISONS
    report["comparison_A_temporal_kinetics"] = {
        "question": "Does real GCaMP6f REGIONAL calcium show frame-to-frame (lag-1) autocorr in "
                    "the regime predicted by the forward model (vs shuffled & voxel noise floor)?",
        "frame_dt_s": round(frame_dt, 3),
        "note": "at 1.88 Hz the frame period (0.53 s) exceeds GCaMP6f decay, so lag-1 autocorr "
                "(not the 1/e timescale) is the discriminating statistic; acquisition is the "
                "dominant temporal filter.",
        "predicted_lag1": round(pred_lag1, 3),
        "observed_regional_lag1": [round(llo, 3), round(lm, 3), round(lhi, 3)],
        "observed_voxel_lag1": round(float(np.mean(vox_l1)), 3),
        "shuffled_baseline_lag1": round(float(np.mean(sh_l1)), 3),
        "regional_exceeds_shuffle": bool(llo > np.mean(sh_l1) + 0.03),
        "regional_in_forward_model_regime": bool(0.3 * pred_lag1 <= lm <= 1.5 * pred_lag1),
    }
    report["comparison_B_spatial_sparseness"] = {
        "question": "How does predicted (sugar, stimulus-driven) activity concentration compare "
                    "to observed whole-brain walking activity?",
        "predicted_gini_active": round(gini(pred_act), 3),
        "predicted_gini_fullpop": round(gini(pred_full), 3),
        "observed_gini": [round(lo, 3), round(m, 3), round(hi, 3)],
        "interpretation": "predicted activity far sparser / pathway-concentrated vs observed "
                          "broad walking activity -- expected (different condition + different fly)",
    }
    report["elapsed_s"] = round(time.time() - t0, 1)

    out = os.path.join(RES, "exp_fly08_regional.json")
    with open(out, "w") as fp:
        json.dump(report, fp, indent=2)
    print(json.dumps(report, indent=2))
    print(f"\n[written] {out}")


if __name__ == "__main__":
    main()
