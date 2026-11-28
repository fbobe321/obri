#!/usr/bin/env python3
"""EXP-WORM-CHEMO data harmonization + QC (CPU, LLM-free). The reusable clean-data layer.

Fixes the precheck caveats (not time-base — all animals are uniform 1 Hz / T=4979 — but
missing-value NaNs + neuron-count QC outliers). Produces a QC manifest and a nan-safe
full-corpus reliability recompute. No model, no prediction, no promotion — data QC only.

QC rules (per animal):
  - dedup neuron NAMES (keep first; the two 382-ROI animals carry duplicate/second-channel ROIs)
  - DROP if n_unique_neurons < MIN_NEURONS (low-quality tracking: N=42/70 recordings)
  - DROP if nan_frac > MAX_NAN
  - nan-safe per-neuron z-score; reliability over pairwise-finite neurons
"""
import h5py, glob, json, os
import numpy as np
from itertools import combinations

D = "${OBRI_DATA_DIR}/dandi/000981"
OUT_MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harmonized_manifest.json")
OUT_RELIAB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "reliability_fullcorpus.json")
MIN_NEURONS = 120
MAX_NAN = 0.05
PRE = (-10, -2); POST = (2, 12)
BUF = {"CTX", "Control"}


def load(sub):
    f = glob.glob(os.path.join(D, sub, "*.nwb"))[0]
    h = h5py.File(f, "r"); ca = h["processing"]["CalciumActivity"]
    act = ca["ActivityTraces"]["activity"][()]
    neur = [x.decode() if isinstance(x, bytes) else str(x) for x in ca["ActivityTraces"]["neuron"][()]]
    si = ca["StimulusInfo"]
    labels = [x.decode() if isinstance(x, bytes) else str(x) for x in si["data"][()]]
    times = si["timestamps"][()]
    h.close()
    return act, neur, labels, times


def dedup(act, neur):
    seen = {}; keep = []
    for i, n in enumerate(neur):
        if n not in seen:
            seen[n] = i; keep.append(i)
    return act[keep], [neur[i] for i in keep]


def zscore_nan(act):
    mu = np.nanmean(act, 1, keepdims=True); sd = np.nanstd(act, 1, keepdims=True)
    return (act - mu) / (sd + 1e-9)


def resp_vectors(z, times):
    T = z.shape[1]; out = []
    for t in times:
        a, b = int(t + PRE[0]), int(t + PRE[1]); c, d = int(t + POST[0]), int(t + POST[1])
        if a < 0 or d >= T:
            out.append(None); continue
        out.append(np.nanmean(z[:, c:d], 1) - np.nanmean(z[:, a:b], 1))
    return out


def finite_corr(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 10:
        return np.nan
    xa, ya = x[m], y[m]
    if xa.std() < 1e-9 or ya.std() < 1e-9:
        return np.nan
    return float(np.corrcoef(xa, ya)[0, 1])


def mean_pairwise(vecs):
    vs = [v for v in vecs if v is not None]
    rs = [finite_corr(a, b) for a, b in combinations(vs, 2)]
    rs = [r for r in rs if not np.isnan(r)]
    return float(np.mean(rs)) if rs else np.nan


def main():
    manifest = []; within_all, cross_all, ctx_all = [], [], []
    for sub in sorted(os.listdir(D)):
        if not glob.glob(os.path.join(D, sub, "*.nwb")):
            continue
        sex = "male" if "-m" in sub else ("hermaphrodite" if "-h" in sub else "unknown")
        act, neur, labels, times = load(sub)
        n_raw = act.shape[0]
        act, neur = dedup(act, neur)
        nan_frac = float(np.isnan(act).mean())
        reason = []
        if len(neur) < MIN_NEURONS: reason.append(f"n_unique {len(neur)}<{MIN_NEURONS}")
        if nan_frac > MAX_NAN: reason.append(f"nan_frac {nan_frac:.3f}>{MAX_NAN}")
        qc_pass = not reason
        entry = {"sub": sub, "sex": sex, "n_raw": n_raw, "n_unique": len(neur),
                 "nan_frac": round(nan_frac, 4), "qc_pass": qc_pass, "reason": "; ".join(reason) or "ok"}
        if qc_pass:
            z = zscore_nan(act)
            by = {}
            for lab, t in zip(labels, times):
                by.setdefault(lab, []).append(t)
            within = [mean_pairwise(resp_vectors(z, ts)) for lab, ts in by.items() if lab not in BUF]
            within = [w for w in within if not np.isnan(w)]
            stim_resp = {}
            for lab, ts in by.items():
                if lab in BUF: continue
                good = [v for v in resp_vectors(z, ts) if v is not None]
                if good: stim_resp[lab] = np.nanmean(good, 0)
            labs = list(stim_resp)
            cross = [finite_corr(stim_resp[a], stim_resp[b]) for a, b in combinations(labs, 2)]
            cross = [c for c in cross if not np.isnan(c)]
            ctx = mean_pairwise(resp_vectors(z, by.get("CTX", [])[:12]))
            w = float(np.mean(within)) if within else np.nan
            c = float(np.mean(cross)) if cross else np.nan
            entry["within_reliab"] = round(w, 3) if not np.isnan(w) else None
            entry["crossdiff_null"] = round(c, 3) if not np.isnan(c) else None
            entry["ctx_sham_null"] = round(ctx, 3) if not np.isnan(ctx) else None
            if not np.isnan(w): within_all.append(w)
            if not np.isnan(c): cross_all.append(c)
            if not np.isnan(ctx): ctx_all.append(ctx)
        manifest.append(entry)
    npass = sum(1 for m in manifest if m["qc_pass"])
    nh = sum(1 for m in manifest if m["qc_pass"] and m["sex"] == "hermaphrodite")
    nm = sum(1 for m in manifest if m["qc_pass"] and m["sex"] == "male")
    summary = {
        "n_total": len(manifest), "n_qc_pass": npass, "qc_pass_herm": nh, "qc_pass_male": nm,
        "dropped": [{"sub": m["sub"], "reason": m["reason"]} for m in manifest if not m["qc_pass"]],
        "fullcorpus_within_reliability_median": round(float(np.median(within_all)), 3) if within_all else None,
        "fullcorpus_crossdiff_null_median": round(float(np.median(cross_all)), 3) if cross_all else None,
        "fullcorpus_ctx_sham_null_median": round(float(np.median(ctx_all)), 3) if ctx_all else None,
        "n_reliability_animals": len(within_all),
    }
    json.dump(manifest, open(OUT_MANIFEST, "w"), indent=2)
    json.dump(summary, open(OUT_RELIAB, "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
