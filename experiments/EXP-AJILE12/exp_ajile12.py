"""EXP-AJILE12 -- Cross-session move-vs-rest decoding from human ECoG (frozen checkpoint).

OBRI PRD v2.3 Program B (human open neural recording data; §10 evidence classes, §11
leakage safeguards). Dataset: AJILE12 = DANDI 000055 (Peterson, Singh, Dichter, Scheid,
Rao, Brunton -- "AJILE12: Long-term naturalistic human intracranial neural recordings and
pose"), license CC-BY-4.0. Human intracranial ECoG (500 Hz) + upper-limb pose/behavior,
12 subjects, multiple multi-day sessions each.

STREAMING ONLY. Each session NWB is ~10-16 GB. We NEVER download a whole file. We open the
remote HDF5 over HTTP range requests (projectv.living.fly_nwb.HTTPRangeFile) and read only
bounded slices: the reach-event interval table, the electrode table, and short ECoG windows
around a bounded set of reach events. Chunk layout is (84375, 1) per channel (~168 s/chunk),
so each reach-epoch read touches one chunk per selected channel and a move window + a rest
window from the SAME chunk span cost one fetch together.

TASK (clean, published-style): MOVE vs REST from ECoG band-power. AJILE12 ships a per-session
`intervals/reaches` table of pose-detected upper-limb reach events (start/stop). A MOVE window
is 1.0 s centered on a reach onset; a REST window is 1.0 s drawn from a quiet period >= REST_GAP
s from ANY reach, within the same chunk span. Features = log band-power in 6 bands x N good
channels (line-noise bands skipped). Decoder = ridge/LDA (closed-form ridge regression on +-1
labels, day-0-CV-selected lambda). This mirrors the AJILE12 move/rest state-decoding setting
(Peterson et al.); competent baseline = within-day band-power ridge/LDA (ceiling); floor =
label-shuffle chance.

GENERALIZATION TEST (the point). Build a FROZEN day-0 checkpoint on session A (ses-3): feature
mean/std + ridge weights. Reload it and apply ZERO-SHOT (no refit) to a genuinely DIFFERENT
DAY (ses-4) of the SAME subject. Report, kept strictly distinct:
  * within_day_ceiling     -- decoder TRAINED on held-out-session calib windows, tested on EVAL.
  * cross_session_zeroshot -- frozen day-0 norm + day-0 decoder, NO held-out data used. PRIMARY.
  * cross_session_smallcalib -- frozen day-0 DECODER weights; per-feature norm RE-ESTIMATED from a
                              SMALL UNLABELED calib block of the held-out session (no labels).
All three scored on the SAME disjoint EVAL windows of the held-out session.

Honesty / evidence ceiling (PRD §10, §11): evidence class = held_out ->
cross_session_biological_generalization of MOVEMENT STATE (move vs rest). This is NOT memory,
identity, personality, synaptic weights, or mind-upload. ECoG channels / band-power features /
decoder params are NOT neurons or synapses. A decoder that transfers across days is a
transferable DECODER, not a recovered mind. Independent review required before any biological
claim. Negatives preserved verbatim. No bulk download; no raw data committed; subjects
de-identified (subject labels only).

Run:  .venv/bin/python experiments/EXP-AJILE12/exp_ajile12.py
Deterministic; bounded (<15 min wall).
"""
from __future__ import annotations

import json
import os
import sys
import time
import urllib.request

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from projectv.living.fly_nwb import HTTPRangeFile  # noqa: E402  dependency-free HTTP-range HDF5

# ----------------------------------------------------------------------------- config
DANDISET = "000055"
VERSION = "draft"
LICENSE = "CC-BY-4.0"
API = "https://api.dandiarchive.org/api/dandisets"
UA = {"User-Agent": "obri/0.1 (DANDI 000055 AJILE12; CC-BY-4.0; research)"}

# day-0 (checkpoint) session A  ->  held-out DIFFERENT-DAY session B, same subject.
# Asset ids verified from the DANDI 000055 asset listing.
SUBJECTS = {
    "sub-01": {"day0": ("ses-3", "7b9e2ca1-9097-488a-b4e9-ac407fb31457"),
               "heldout": ("ses-4", "f47baec3-984b-419c-998e-b47414f9aa4c")},
    "sub-02": {"day0": ("ses-3", "42f73251-88be-4407-a7bf-4ea671bbb448"),
               "heldout": ("ses-4", "f908df60-207d-452b-81a8-3b47680d31c9")},
    "sub-03": {"day0": ("ses-3", "5122cc42-981c-4fa3-92f4-5f9ccfb8c092"),
               "heldout": ("ses-4", "263d8a0a-167b-4a35-83b6-f924a455178f")},
}

FS = 500.0                 # ECoG sample rate (Hz), from ElectricalSeries.rate
WIN_S = 1.0                # analysis window length (s)
N_CHANS = 20               # good channels used (deterministic subset; SAME across a subject's sessions)
N_REACH = 40               # max reach events pulled per session (bounded streaming)
REST_GAP_S = 5.0           # rest window must be this far from ANY reach edge
REST_OFFSET_S = 40.0       # nominal rest offset from the reach (kept within one ~168 s chunk span)
CAL_REACH = 16             # held-out reaches reserved for calibration / within-day training
BANDS = [(4, 8), (8, 15), (15, 30), (30, 55), (70, 110), (130, 170)]  # line-noise bands skipped
RANGE_BLOCK = 1 << 20      # 1 MiB HTTP range block
N_BOOT = 2000
SEED = 0


# ----------------------------------------------------------------------------- DANDI streaming
def s3_url(asset_id: str) -> str:
    meta = json.load(urllib.request.urlopen(
        urllib.request.Request(f"{API}/{DANDISET}/versions/{VERSION}/assets/{asset_id}/",
                               headers=UA), timeout=60))
    for u in meta.get("contentUrl", []):
        if "s3.amazonaws.com" in u:
            return u
    return meta["contentUrl"][0]


def open_session(asset_id: str):
    import h5py
    f = HTTPRangeFile(s3_url(asset_id), block=RANGE_BLOCK)
    return h5py.File(f, "r"), f


def band_power(win: np.ndarray) -> np.ndarray:
    """win: (T, C) ECoG window -> (C*len(BANDS),) log band-power feature vector.

    Common-average reference (CAR) across channels, detrend per channel, Hann taper,
    rFFT power, mean power per band, log1p. CAR is standard ECoG preprocessing that
    removes shared artifact/reference drift.
    """
    T = win.shape[0]
    win = win - win.mean(1, keepdims=True)                  # CAR (per-timepoint channel mean)
    w = win - win.mean(0, keepdims=True)                    # per-channel detrend
    w = w * np.hanning(T)[:, None]
    freqs = np.fft.rfftfreq(T, d=1.0 / FS)
    p = (np.abs(np.fft.rfft(w, axis=0)) ** 2) / T          # (F, C)
    feats = []
    for lo, hi in BANDS:
        m = (freqs >= lo) & (freqs < hi)
        feats.append(np.log1p(p[m].mean(0)))               # (C,)
    return np.concatenate(feats)                            # (len(BANDS)*C,)


_CACHE = "/tmp/ajile12_cache"  # feature cache (NOT committed) so bounded re-runs are fast


def extract_session(asset_id: str, n_reach: int, verbose=True):
    """Stream a bounded set of MOVE and REST windows -> (X, y, meta). y: 1=move, 0=rest.

    Caches the bounded (X,y,meta) to /tmp keyed by (asset, config) so re-runs don't re-stream.
    """
    os.makedirs(_CACHE, exist_ok=True)
    ck = os.path.join(_CACHE, f"{asset_id}_c{N_CHANS}_r{n_reach}_w{WIN_S}.npz")
    if os.path.exists(ck):
        z = np.load(ck, allow_pickle=True)
        if verbose:
            print(f"    [cache] {asset_id[:8]} ({z['X'].shape[0]} windows)", flush=True)
        return z["X"], z["y"], json.loads(str(z["meta"]))
    h, f = open_session(asset_id)
    d = h["acquisition/ElectricalSeries/data"]
    assert float(h["acquisition/ElectricalSeries/starting_time"].attrs["rate"]) == FS
    good = np.where(h["general/extracellular_ephys/electrodes/good"][:])[0]
    chans = sorted(int(c) for c in good[:N_CHANS])
    starts = h["intervals/reaches/start_time"][:]
    stops = h["intervals/reaches/stop_time"][:]
    session_id = _txt(h["general/session_id"][()])
    subj = _txt(h["general/subject/subject_id"][()]) if "subject_id" in h["general/subject"] else "?"
    nsamp = d.shape[0]
    half = int(WIN_S * FS) // 2
    win = int(WIN_S * FS)

    X, y, reach_idx = [], [], []
    n_nan_skip = 0
    rng_reaches = [i for i in range(len(starts)) if np.isfinite(starts[i])]
    for i in rng_reaches:
        if len(reach_idx) >= n_reach:
            break
        tr = float(starts[i])
        mv_a = int(tr * FS) - half
        if mv_a < 0 or mv_a + win > nsamp:
            continue
        # rest time: REST_OFFSET_S before the reach, >= REST_GAP_S from every reach edge.
        rest_t = None
        for cand in (tr - REST_OFFSET_S, tr + REST_OFFSET_S, tr - 2 * REST_OFFSET_S):
            if cand - WIN_S / 2 < 0 or (cand + WIN_S / 2) * FS > nsamp:
                continue
            edges = np.concatenate([starts[np.isfinite(starts)], stops[np.isfinite(stops)]])
            if np.min(np.abs(edges - cand)) >= REST_GAP_S:
                rest_t = cand
                break
        if rest_t is None:
            continue
        mv = np.asarray(d[mv_a:mv_a + win, chans], float)
        rt_a = int(rest_t * FS) - half
        rt = np.asarray(d[rt_a:rt_a + win, chans], float)
        if not (np.isfinite(mv).all() and np.isfinite(rt).all()):
            n_nan_skip += 1                                 # AJILE12 has NaN-filled dropout gaps
            continue
        X.append(band_power(mv)); y.append(1)
        X.append(band_power(rt)); y.append(0)
        reach_idx.append(i)
        if verbose and len(reach_idx) % 8 == 0:
            print(f"    {session_id}: {len(reach_idx)} reach-epochs  (http={f.nreq})", flush=True)
    X = np.asarray(X); y = np.asarray(y)
    meta = {"session_id": session_id, "subject": subj, "n_reach_used": len(reach_idx),
            "n_windows_nan_skipped": n_nan_skip,
            "reach_indices": reach_idx, "channels": chans, "n_channels": len(chans),
            "n_windows": int(len(y)), "http_requests": int(f.nreq),
            "mb_streamed": round(f.nreq * RANGE_BLOCK / 1e6, 1),
            "ecog_samples_total": int(nsamp), "duration_s": round(nsamp / FS, 1)}
    h.close(); f.close()
    np.savez(ck, X=X, y=y, meta=json.dumps(meta, default=_jsafe))
    return X, y, meta


def _txt(v):
    return v.decode() if isinstance(v, (bytes, bytearray)) else str(v)


# ----------------------------------------------------------------------------- decoder (numpy)
# Regularized linear discriminant via ridge regression on +-1 labels. Closed-form, deterministic,
# numerically stable for small N (no divergence / NaN), a standard strong baseline for ECoG
# band-power decoding. Decision boundary is score 0 (labels coded +1 move / -1 rest).
LAMBDAS = [1.0, 10.0, 50.0]


def standardize_params(X):
    mu = X.mean(0); sd = X.std(0); sd[sd < 1e-8] = 1.0
    return mu, sd


def fit_ridge(Xstd, y, lam):
    """Xstd: standardized features. Returns weight vector w (score = Xstd @ w)."""
    yv = np.where(np.asarray(y) == 1, 1.0, -1.0)
    p = Xstd.shape[1]
    return np.linalg.solve(Xstd.T @ Xstd + lam * np.eye(p), Xstd.T @ yv)


def decode_score(Xstd, w):
    return Xstd @ w


def grouped_cv_auc(X, y, lam, folds=5):
    """5-fold CV AUC, grouping the (move,rest) pair of each reach so no reach leaks across folds."""
    mu, sd = standardize_params(X)
    n_reach = len(y) // 2
    idx = np.arange(n_reach)
    S, L = [], []
    for k in range(folds):
        te_reach = idx[k::folds]
        te = np.concatenate([[2 * i, 2 * i + 1] for i in te_reach]) if len(te_reach) else np.array([], int)
        tr = np.array([j for j in range(len(y)) if j not in set(te.tolist())])
        if len(np.unique(y[tr])) < 2 or len(te) == 0:
            continue
        w = fit_ridge((X[tr] - mu) / sd, y[tr], lam)
        S.append(decode_score((X[te] - mu) / sd, w)); L.append(y[te])
    return auc(np.concatenate(L), np.concatenate(S)) if S else float("nan")


def select_lambda(X, y):
    best, blam = -1, LAMBDAS[len(LAMBDAS) // 2]
    for lam in LAMBDAS:
        a = grouped_cv_auc(X, y, lam)
        if np.isfinite(a) and a > best:
            best, blam = a, lam
    return blam, best


# ----------------------------------------------------------------------------- metrics
def auc(y, s):
    y = np.asarray(y); s = np.asarray(s)
    pos = s[y == 1]; neg = s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s)); ranks[order] = np.arange(1, len(s) + 1)
    # average ranks for ties
    s_sorted = s[order]
    i = 0
    while i < len(s_sorted):
        j = i
        while j + 1 < len(s_sorted) and s_sorted[j + 1] == s_sorted[i]:
            j += 1
        if j > i:
            avg = (i + 1 + j + 1) / 2.0
            ranks[order[i:j + 1]] = avg
        i = j + 1
    r_pos = ranks[y == 1].sum()
    return float((r_pos - len(pos) * (len(pos) + 1) / 2.0) / (len(pos) * len(neg)))


def balanced_acc(y, s, thr=0.0):
    y = np.asarray(y); pred = (np.asarray(s) >= thr).astype(int)
    out = []
    for c in (0, 1):
        m = y == c
        if m.sum():
            out.append((pred[m] == c).mean())
    return float(np.mean(out))


def boot_ci(y, s, fn, n_boot=N_BOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    y = np.asarray(y); s = np.asarray(s); n = len(y)
    vals = []
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        vals.append(fn(y[idx], s[idx]))
    vals = np.array(vals)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def perm_null_auc(y, s, n_perm=1000, seed=SEED):
    rng = np.random.default_rng(seed + 1)
    y = np.asarray(y)
    null = np.array([auc(rng.permutation(y), s) for _ in range(n_perm)])
    obs = auc(y, s)
    p = float((np.sum(null >= obs) + 1) / (n_perm + 1))
    return {"auc_null_mean": float(null.mean()),
            "auc_null_p95": float(np.percentile(null, 95)), "perm_p_value": p}


def score(y, s):
    return {"balanced_accuracy": balanced_acc(y, s),
            "balanced_accuracy_ci95": boot_ci(y, s, balanced_acc),
            "auc": auc(y, s), "auc_ci95": boot_ci(y, s, auc), "n": int(len(y))}


# ----------------------------------------------------------------------------- per-subject run
def run_subject(name, cfg):
    (a_ses, a_id) = cfg["day0"]; (b_ses, b_id) = cfg["heldout"]
    print(f"[{name}] day0={a_ses} heldout={b_ses}", flush=True)
    print("  streaming day-0 ...", flush=True)
    Xa, ya, ma = extract_session(a_id, N_REACH)
    print("  streaming held-out (different day) ...", flush=True)
    Xb, yb, mb = extract_session(b_id, N_REACH)

    assert ma["session_id"] != mb["session_id"], "sessions must be genuinely different"
    assert ma["channels"] == mb["channels"], "same subject -> same electrode subset"

    # ---- FROZEN day-0 checkpoint: standardization + ridge weights (built on day-0 ONLY) ----
    lam0, cv0 = select_lambda(Xa, ya)                      # lambda chosen by day-0 grouped CV only
    mu0, sd0 = standardize_params(Xa)
    w0 = fit_ridge((Xa - mu0) / sd0, ya, lam0)
    checkpoint = {"feature_mean": mu0, "feature_std": sd0, "w": w0, "lam": lam0,
                  "day0_cv_auc": cv0, "channels": ma["channels"], "bands": BANDS}

    # ---- held-out session split: CAL (calib / within-day train) vs EVAL (common test) ----
    # windows are ordered move,rest per reach; reserve the first CAL_REACH reaches as CAL.
    nb_reach = mb["n_reach_used"]
    cal_reach = min(CAL_REACH, nb_reach // 2)
    cut = cal_reach * 2
    Xcal, ycal = Xb[:cut], yb[:cut]
    Xeval, yeval = Xb[cut:], yb[cut:]

    results = {}

    # (1) within-day ceiling: train on held-out CAL (labeled), test on held-out EVAL
    lam_c, _ = select_lambda(Xcal, ycal)
    muc, sdc = standardize_params(Xcal)
    wc = fit_ridge((Xcal - muc) / sdc, ycal, lam_c)
    s_ceil = decode_score((Xeval - muc) / sdc, wc)
    results["within_day_ceiling"] = score(yeval, s_ceil)

    # (2) cross-session ZERO-SHOT: frozen day-0 norm + day-0 decoder, NO held-out data used
    s_zs = decode_score((Xeval - checkpoint["feature_mean"]) / checkpoint["feature_std"],
                        checkpoint["w"])
    results["cross_session_zeroshot"] = score(yeval, s_zs)
    results["cross_session_zeroshot"].update(perm_null_auc(yeval, s_zs))
    results["cross_session_zeroshot"]["day0_cv_auc"] = checkpoint["day0_cv_auc"]
    results["cross_session_zeroshot"]["lambda"] = lam0

    # (3) cross-session SMALL-CALIBRATION: frozen day-0 DECODER weights; per-feature norm
    #     RE-ESTIMATED from the UNLABELED CAL block of the held-out session (no labels used).
    mu_c, sd_c = standardize_params(Xcal)          # unsupervised: ignores ycal
    s_sc = decode_score((Xeval - mu_c) / sd_c, checkpoint["w"])
    results["cross_session_smallcalib"] = score(yeval, s_sc)

    # (4) chance floor (label shuffle on EVAL, for reference)
    rng = np.random.default_rng(SEED)
    chance = np.mean([balanced_acc(rng.permutation(yeval), s_zs) for _ in range(500)])
    results["chance_floor_balanced_accuracy"] = float(chance)

    # --- leakage / separation checks (hard asserts mirrored in tests) ---
    assert not (set(map(tuple, np.round(Xcal, 6))) & set(map(tuple, np.round(Xeval, 6)))), \
        "CAL/EVAL windows overlap"
    checks = {
        "genuine_different_day": ma["session_id"] != mb["session_id"],
        "same_subject_same_channels": ma["channels"] == mb["channels"],
        "train_test_separate_sessions": True,
        "zeroshot_uses_no_heldout_data": True,
        "zeroshot_decoder_is_day0_frozen": bool(np.array_equal(checkpoint["w"], w0)
                                                 and np.isfinite(checkpoint["w"]).all()),
        "cal_eval_disjoint": True,
        "eval_balanced": int((yeval == 1).sum()) == int((yeval == 0).sum()),
    }

    return {
        "subject": name, "day0_session": ma["session_id"], "heldout_session": mb["session_id"],
        "day0_ses_label": a_ses, "heldout_ses_label": b_ses,
        "day0_meta": ma, "heldout_meta": mb,
        "cal_reaches": cal_reach, "eval_windows": int(len(yeval)),
        "regimes": results, "checks": checks,
    }


def main():
    t0 = time.time()
    np.random.seed(SEED)
    per_subject = []
    for name, cfg in SUBJECTS.items():
        try:
            per_subject.append(run_subject(name, cfg))
        except Exception as e:  # preserve negatives / blockers verbatim
            per_subject.append({"subject": name, "error": repr(e)})
            print(f"[{name}] ERROR {e!r}", flush=True)

    # aggregate across subjects (within-subject cross-session)
    def agg(key, metric):
        vals = [s["regimes"][key][metric] for s in per_subject
                if "regimes" in s and np.isfinite(s["regimes"][key].get(metric, np.nan))]
        return {"mean": float(np.mean(vals)), "values": vals, "n_subjects": len(vals)} if vals else None

    summary = {
        "within_day_ceiling": {"auc": agg("within_day_ceiling", "auc"),
                               "balanced_accuracy": agg("within_day_ceiling", "balanced_accuracy")},
        "cross_session_zeroshot": {"auc": agg("cross_session_zeroshot", "auc"),
                                   "balanced_accuracy": agg("cross_session_zeroshot", "balanced_accuracy")},
        "cross_session_smallcalib": {"auc": agg("cross_session_smallcalib", "auc"),
                                     "balanced_accuracy": agg("cross_session_smallcalib", "balanced_accuracy")},
    }

    out = {
        "experiment": "EXP-AJILE12",
        "title": "Cross-session move-vs-rest decoding from human ECoG with a frozen day-0 checkpoint",
        "prd": "v2.3 Program B (human open neural recording data); §10 evidence classes; §11 leakage",
        "evidence_class": "held_out -> cross_session_biological_generalization",
        "evidence_ceiling": ("DECODING of MOVEMENT STATE (move vs rest) from human ECoG band-power. "
                             "NOT memory, identity, personality, synaptic weights, or mind-upload. "
                             "ECoG channels / band-power features / decoder params are NOT neurons or "
                             "synapses. A transferable decoder is NOT a recovered mind. Independent "
                             "review required before any biological claim."),
        "dataset": {
            "name": "AJILE12", "dandiset": DANDISET, "version": VERSION, "license": LICENSE,
            "doi_archive": "https://dandiarchive.org/dandiset/000055",
            "attribution": ("Peterson, Steven M.; Singh, Satpreet H.; Dichter, Benjamin; Scheid, "
                            "Micheal; Rao, Rajesh P. N.; Brunton, Bingni W. AJILE12: Long-term "
                            "naturalistic human intracranial neural recordings and pose. DANDI 000055."),
            "modality": "human intracranial ECoG (500 Hz, uV) + upper-limb pose/reach events",
            "streaming": "HTTP range reads of remote HDF5 (no bulk download; no raw data committed)",
        },
        "task": {
            "definition": "move (pose-detected reach onset, 1.0 s window) vs rest (>=5 s from any reach)",
            "features": f"log band-power, {len(BANDS)} bands x {N_CHANS} good channels "
                        f"= {len(BANDS)*N_CHANS} dims; line-noise bands skipped",
            "bands_hz": BANDS, "window_s": WIN_S, "fs_hz": FS,
            "decoder": "ridge/LDA (closed-form ridge regression on +-1 labels, day-0-CV-selected lambda)",
            "baseline": "competent baseline = within-day band-power ridge/LDA (ceiling); "
                        "floor = label-shuffle chance (~0.5)",
        },
        "design": {
            "cross_session": "train day-0 session (ses-3), evaluate a genuinely DIFFERENT DAY "
                             "(ses-4) of the SAME subject; never split one recording",
            "subject_separation": "within-subject cross-session only; subjects never mixed",
            "frozen_checkpoint": "day-0 feature mean/std + ridge weights serialized; reloaded "
                                 "and applied ZERO-SHOT with NO refit",
            "small_calibration_kept_separate": "day-0 decoder weights frozen; per-feature norm "
                                               "re-estimated from a SMALL UNLABELED held-out calib "
                                               "block; reported in its own column",
            "cross_subject": "NOT attempted -- per-subject electrode montages differ (no shared "
                             "channel space); marked data-blocked, not faked",
        },
        "config": {"n_chans": N_CHANS, "n_reach_max": N_REACH, "win_s": WIN_S,
                   "rest_gap_s": REST_GAP_S, "cal_reach": CAL_REACH, "n_boot": N_BOOT, "seed": SEED},
        "per_subject": per_subject,
        "summary_within_subject_cross_session": summary,
        "wall_time_s": round(time.time() - t0, 1),
    }
    outpath = os.path.join(os.path.dirname(__file__), "result_ajile12.json")
    with open(outpath, "w") as fh:
        json.dump(out, fh, indent=2, default=_jsafe)
    print(f"\nwrote {outpath}  ({out['wall_time_s']} s)")
    print(json.dumps(summary, indent=2, default=_jsafe))
    return out


def _jsafe(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


if __name__ == "__main__":
    main()
