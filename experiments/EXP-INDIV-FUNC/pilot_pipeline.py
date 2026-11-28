#!/usr/bin/env python3
"""
EXP-INDIV-FUNC -- PIPELINE-VALIDATION PILOT (Track D, JOB 1).

Implements the scale-invariant individual-FUNCTION signature method from
experiments/EXP-INDIV-FUNC/DESIGN.md and VALIDATES the machinery on the only
within-individual repeat structure already on disk: the de Bivort odor set's
L/R-hemisphere x run1/run2 repeated recordings per fly (EXP-FLYIND30).

THIS IS A METHOD CHECK, NOT THE MISSION RESULT. The fly data has NO across-day
and NO held-out-stimulus acquisition structure, so this validates MECHANICS
only: (a) a positive control (a fly's repeat recordings match better than other
flies), (b) the expression-proxy covariate + amplitude-removal behave as
designed, (c) the re-identification + cluster-bootstrap statistics run
end-to-end deterministically. It does NOT test the mission claim (individual
functional identity that persists across days, beating a same-day null and the
expression proxy).

Mapping DESIGN.md -> fly pilot:
  DESIGN "animal/individual"  -> fly               (the thing re-identified)
  DESIGN "session"            -> one (hemisphere, run) recording
  DESIGN "unit/channel"       -> glomerulus (5 canonical: DC2,DL5,DM1,DM2,DM3)
  DESIGN "stimulus"           -> odor (13)
  DESIGN "held-out day"       -> held-out RECORDING (other hemi/run, same fly)
                                 *** NOTE: shares animal & imaging day, so this
                                 is an EASY test-retest, not the across-day test
                                 the mission needs. Mechanics only. ***
  DESIGN "same-day panel"     -> other flies imaged the SAME calendar date
  DESIGN expression proxy     -> per-glom ROI-area (clusterInfoU.Area) + baseline-F
                                 (EXP-BIOREC-DESIGN/EXPRESSION_CONTROL.md variables)

CPU only, <=2 threads, deterministic. Data stays gitignored in .research_data/.
"""
from __future__ import annotations
import os, sys, json, hashlib
from collections import defaultdict
import numpy as np

# ---- deterministic / single-ish threaded -----------------------------------
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "2")

import scipy.io as sio  # noqa: E402

SEED = 20261122
FLYIND = "experiments/EXP-FLYIND30"
sys.path.insert(0, FLYIND)
import data_loader as DL  # noqa: E402  (verified md5 loader; raw .mat layer)

DERIVED = ".research_data/odor_individuality/derived"
NPZ = os.path.join(DERIVED, "recording_features.npz")
PROXY_NPZ = os.path.join(DERIVED, "pilot_proxy.npz")

N_ODORS = DL.N_ODORS                       # 13
CANON = list(DL.CANONICAL_GLOMS)           # 5 gloms, fixed by DESIGN/pre-reg
N_GLOM = len(CANON)

# Pre-registered held-out-odor split (fixed, deterministic). TRAIN = even odor
# indices (incl. air control at 0), HELD-OUT = odd. Signatures are FIT (z-scored)
# on TRAIN odors and SCORED on the disjoint HELD-OUT odors.
TRAIN_ODORS = tuple(range(0, N_ODORS, 2))  # 0,2,4,6,8,10,12  (7)
HELDOUT_ODORS = tuple(range(1, N_ODORS, 2))  # 1,3,5,7,9,11    (6)


# ---------------------------------------------------------------------------
# 1. Load neural peak features (from the md5-verified npz) + reshape to glom x odor
# ---------------------------------------------------------------------------
def load_arm(arm: str):
    d = np.load(NPZ, allow_pickle=True)
    feats = d[f"{arm}_features"].astype(float)           # (n_rec, 65) = glom*13+odor
    n_rec = feats.shape[0]
    M = feats.reshape(n_rec, N_GLOM, N_ODORS)            # [rec, glom, odor]
    return dict(
        arm=arm, M=M,
        fly_index=d[f"{arm}_fly_index"].astype(int),
        fly_id=d[f"{arm}_fly_id"],
        date=d[f"{arm}_imaging_date"].astype(str),
        hemisphere=d[f"{arm}_hemisphere"].astype(str),
        run=d[f"{arm}_run"].astype(str),
        feat_names=d[f"{arm}_feat_names"],
    )


# ---------------------------------------------------------------------------
# 2. Expression proxy per (recording, glomerulus): ROI-area + baseline-F.
#    Read straight from raw .mat (EXPRESSION_CONTROL.md method); align to the
#    loader's recording order so rows match load_arm(). Cache gitignored.
# ---------------------------------------------------------------------------
def _extract_proxy_arm(arm: str):
    home = DL.PN_HOME if arm == "PN" else DL.ORN_HOME
    folders = sorted(
        f for f in os.listdir(home)
        if os.path.isdir(os.path.join(home, f)) and not f.startswith("."))
    roi = np.full((len(folders), N_GLOM), np.nan)
    basef = np.full((len(folders), N_GLOM), np.nan)
    canon_idx = {g: k for k, g in enumerate(CANON)}
    for i, name in enumerate(folders):
        folder = os.path.join(home, name)
        gr = labels = info = None
        for fn in sorted(os.listdir(folder)):
            if fn.startswith("."):
                continue
            m = sio.loadmat(os.path.join(folder, fn))
            if "grnResponse" in m:
                gr = np.asarray(m["grnResponse"], float)       # (odor, clus, frame)
                info = m.get("clusterInfoU")
            if "clusterLabels" in m:
                cl = m["clusterLabels"]
                labels = [str(x[0]) if len(np.ravel(x)) else "" for x in cl.ravel()]
        if gr is None or labels is None:
            continue
        # baseline-F per cluster = mean over odors of median(pre-stim frames 0:5)
        base_clus = np.nanmean(
            np.nanmedian(gr[:, :, DL.BASELINE_FRAMES], axis=2), axis=0)  # (nclus,)
        area_clus = np.full(gr.shape[1], np.nan)
        if info is not None:
            for j in range(gr.shape[1]):
                try:
                    area_clus[j] = float(np.ravel(info[0, j]["Area"])[0])
                except Exception:
                    pass
        for j, lab in enumerate(labels):
            if lab in canon_idx:
                k = canon_idx[lab]
                roi[i, k] = area_clus[j]
                basef[i, k] = base_clus[j]
    return roi, basef


def build_proxy_cache(force: bool = False):
    if os.path.exists(PROXY_NPZ) and not force:
        return PROXY_NPZ
    os.makedirs(DERIVED, exist_ok=True)
    out = {}
    for arm in ("PN", "ORN"):
        roi, basef = _extract_proxy_arm(arm)
        out[f"{arm}_roi_area"] = roi
        out[f"{arm}_baseline_f"] = basef
    np.savez(PROXY_NPZ, **out)
    return PROXY_NPZ


def load_proxy(arm: str):
    build_proxy_cache()
    d = np.load(PROXY_NPZ, allow_pickle=True)
    return d[f"{arm}_roi_area"], d[f"{arm}_baseline_f"]


# ---------------------------------------------------------------------------
# 3. Signature construction
# ---------------------------------------------------------------------------
def neural_signature(M, train_odors, score_odors, zscore=True):
    """Per-recording signature vector over (glom x score_odors).

    If zscore: FIT per-glom mean/SD on TRAIN odors only, apply to SCORE odors
    (kills per-(glom,recording) multiplicative+additive amplitude scale; a pure
    amplitude scale cannot transfer to held-out-odor relational structure).
    If not zscore: raw peak dF/F on score_odors (amplitude retained -> the
    confounded signature, used to show amplitude-removal behaves as designed).
    """
    n_rec = M.shape[0]
    tr = list(train_odors); sc = list(score_odors)
    sig = np.full((n_rec, N_GLOM, len(sc)), np.nan)
    for i in range(n_rec):
        for g in range(N_GLOM):
            vals_sc = M[i, g, sc]
            if zscore:
                tvals = M[i, g, tr]
                mu = np.nanmean(tvals)
                sd = np.nanstd(tvals)
                if not np.isfinite(mu) or not np.isfinite(sd) or sd < 1e-9:
                    continue
                sig[i, g, :] = (vals_sc - mu) / sd
            else:
                sig[i, g, :] = vals_sc
    return sig.reshape(n_rec, N_GLOM * len(sc))


def proxy_signature(arm):
    """Per-recording expression-proxy signature = [ROI-area(5), baseline-F(5)],
    each column z-scored across recordings (so similarity is scale-free)."""
    roi, basef = load_proxy(arm)
    raw = np.concatenate([roi, basef], axis=1)            # (n_rec, 10)
    out = raw.copy()
    for c in range(raw.shape[1]):
        col = raw[:, c]
        mu = np.nanmean(col); sd = np.nanstd(col)
        out[:, c] = (col - mu) / sd if sd > 1e-9 else np.nan
    return out


# ---------------------------------------------------------------------------
# 4. Similarity (Pearson over pairwise-finite entries; >=4 overlap required)
# ---------------------------------------------------------------------------
def _pair_corr(a, b, min_overlap=4):
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < min_overlap:
        return np.nan
    av = a[m]; bv = b[m]
    if np.std(av) < 1e-12 or np.std(bv) < 1e-12:
        return np.nan
    return float(np.corrcoef(av, bv)[0, 1])


def sim_matrix(sig):
    n = sig.shape[0]
    S = np.full((n, n), np.nan)
    for i in range(n):
        for j in range(i, n):
            c = _pair_corr(sig[i], sig[j])
            S[i, j] = S[j, i] = c
    return S


# ---------------------------------------------------------------------------
# 5. Re-identification
# ---------------------------------------------------------------------------
def _enroll_signatures(sig, fly_index):
    """For each fly, enroll = nanmean signature over that fly's recordings.
    Leave-one-recording-out is applied at scoring time (we subtract the probe)."""
    by_fly = defaultdict(list)
    for i, f in enumerate(fly_index):
        by_fly[int(f)].append(i)
    return by_fly


def _loo_enroll(sig, idxs, probe_i):
    rows = [k for k in idxs if k != probe_i]
    if not rows:
        return None
    return np.nanmean(sig[rows], axis=0)


def positive_control(sig, fly_index):
    """Goal (a): within-fly recording-pair similarity vs between-fly. Returns
    mean within, mean between, and AUC(within > between) over all pairs."""
    n = sig.shape[0]
    wi, bw = [], []
    for i in range(n):
        for j in range(i + 1, n):
            c = _pair_corr(sig[i], sig[j])
            if not np.isfinite(c):
                continue
            (wi if fly_index[i] == fly_index[j] else bw).append(c)
    wi = np.array(wi); bw = np.array(bw)
    auc = _auc(wi, bw)
    return dict(n_within=int(wi.size), n_between=int(bw.size),
                mean_within=float(np.mean(wi)) if wi.size else float("nan"),
                mean_between=float(np.mean(bw)) if bw.size else float("nan"),
                auc_within_gt_between=auc)


def _auc(pos, neg):
    """P(pos > neg) with 0.5 for ties (Mann-Whitney)."""
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    gt = 0.0
    for p in pos:
        gt += np.sum(p > neg) + 0.5 * np.sum(p == neg)
    return float(gt / (len(pos) * len(neg)))


def reident(sig, meta, same_day=False):
    """Leave-one-recording-out re-identification.

    global panel  : rank true fly's LOO-enroll among ALL flies' enrolls.
    same_day panel: balanced rank-accuracy of true fly vs same-DATE competitor
                    flies only (the pre-registered within-batch single-swap null;
                    chance = 0.5).
    Returns per-probe records so the cluster bootstrap can resample by fly.
    """
    by_fly = _enroll_signatures(sig, meta["fly_index"])
    fly_index = meta["fly_index"]; date = meta["date"]
    # precompute LOO enroll per (probe fly) lazily inside loop
    recs = []
    for i in range(sig.shape[0]):
        fx = int(fly_index[i])
        if len(by_fly[fx]) < 2:
            continue                                   # no held-out recording
        true_enroll = _loo_enroll(sig, by_fly[fx], i)
        # candidate flies
        if same_day:
            cand = [f for f in by_fly
                    if f != fx and any(date[k] == date[i] for k in by_fly[f])]
        else:
            cand = [f for f in by_fly if f != fx]
        s_true = _pair_corr(sig[i], true_enroll)
        if not np.isfinite(s_true):
            continue
        comp = []
        for f in cand:
            # competitor enroll = full mean over that fly's recordings
            ce = np.nanmean(sig[by_fly[f]], axis=0)
            sc = _pair_corr(sig[i], ce)
            if np.isfinite(sc):
                comp.append(sc)
        if not comp:
            continue
        comp = np.array(comp)
        # balanced rank-accuracy: fraction of competitors beaten (+0.5 ties)
        bal = float((np.sum(s_true > comp) + 0.5 * np.sum(s_true == comp)) / comp.size)
        rank1 = int(s_true > comp.max()) if same_day else int(np.all(s_true > comp))
        recs.append(dict(fly=fx, date=str(date[i]), s_true=s_true,
                         n_comp=int(comp.size), bal=bal, top1=rank1))
    return recs


def _bal_mean(recs):
    return float(np.mean([r["bal"] for r in recs])) if recs else float("nan")


def _top1_mean(recs):
    return float(np.mean([r["top1"] for r in recs])) if recs else float("nan")


# ---------------------------------------------------------------------------
# 6. Cluster bootstrap (resampling unit = FLY; DESIGN animal-cluster bootstrap)
# ---------------------------------------------------------------------------
def cluster_bootstrap(recs_by_fly, flies, n_boot=10000, seed=SEED):
    """recs_by_fly: dict fly-> list of per-probe bal values. Resample flies with
    replacement, average their probe bal, return (point, lo, hi) 95% CI."""
    rng = np.random.default_rng(seed)
    flies = list(flies)
    point = np.mean([np.mean(recs_by_fly[f]) for f in flies])
    boots = np.empty(n_boot)
    for b in range(n_boot):
        samp = rng.choice(flies, size=len(flies), replace=True)
        boots[b] = np.mean([np.mean(recs_by_fly[f]) for f in samp])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(point), float(lo), float(hi)


def _delta_bootstrap(neural_by_fly, proxy_by_fly, n_boot=10000, seed=SEED):
    """Paired cluster bootstrap on Delta = neural_bal - proxy_bal, by fly."""
    rng = np.random.default_rng(seed + 1)
    flies = sorted(set(neural_by_fly) & set(proxy_by_fly))
    def fly_delta(f):
        return np.mean(neural_by_fly[f]) - np.mean(proxy_by_fly[f])
    point = np.mean([fly_delta(f) for f in flies])
    boots = np.empty(n_boot)
    for b in range(n_boot):
        samp = rng.choice(flies, size=len(flies), replace=True)
        boots[b] = np.mean([fly_delta(f) for f in samp])
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return float(point), float(lo), float(hi), flies


def _by_fly(recs):
    d = defaultdict(list)
    for r in recs:
        d[r["fly"]].append(r["bal"])
    return d


# ---------------------------------------------------------------------------
# 7. Full pilot for one arm
# ---------------------------------------------------------------------------
def run_arm(arm, n_boot=10000):
    meta = load_arm(arm)
    M = meta["M"]

    # signatures
    sig_neural = neural_signature(M, TRAIN_ODORS, HELDOUT_ODORS, zscore=True)
    sig_raw = neural_signature(M, TRAIN_ODORS, HELDOUT_ODORS, zscore=False)
    sig_proxy = proxy_signature(arm)

    out = {"arm": arm, "n_rec": int(M.shape[0]),
           "n_fly": int(len(set(meta["fly_index"].tolist()))),
           "train_odors": list(TRAIN_ODORS), "heldout_odors": list(HELDOUT_ODORS)}

    # (a) positive control: same-fly vs different-fly similarity
    out["positive_control_zscored_heldout"] = positive_control(sig_neural, meta["fly_index"])
    out["positive_control_raw_heldout"] = positive_control(sig_raw, meta["fly_index"])

    # re-identification (global + same-day) for neural, raw, proxy
    rec_n_glob = reident(sig_neural, meta, same_day=False)
    rec_n_day = reident(sig_neural, meta, same_day=True)
    rec_raw_day = reident(sig_raw, meta, same_day=True)
    rec_px_day = reident(sig_proxy, meta, same_day=True)

    out["reident_global"] = dict(
        n_probe=len(rec_n_glob),
        balanced_acc=_bal_mean(rec_n_glob), top1_acc=_top1_mean(rec_n_glob))
    out["reident_sameday_null"] = dict(
        n_probe=len(rec_n_day),
        neural_balanced_acc=_bal_mean(rec_n_day),
        neural_top1_acc=_top1_mean(rec_n_day),
        raw_amplitude_balanced_acc=_bal_mean(rec_raw_day),
        proxy_balanced_acc=_bal_mean(rec_px_day))

    # (c) cluster bootstrap CIs (fly as unit)
    nby = _by_fly(rec_n_day)
    pby = _by_fly(rec_px_day)
    rby = _by_fly(rec_raw_day)
    gby = _by_fly(rec_n_glob)
    out["bootstrap"] = {}
    if nby:
        p, lo, hi = cluster_bootstrap(nby, nby.keys(), n_boot)
        out["bootstrap"]["neural_sameday"] = dict(point=p, ci=[lo, hi])
    if pby:
        p, lo, hi = cluster_bootstrap(pby, pby.keys(), n_boot)
        out["bootstrap"]["proxy_sameday"] = dict(point=p, ci=[lo, hi])
    if rby:
        p, lo, hi = cluster_bootstrap(rby, rby.keys(), n_boot)
        out["bootstrap"]["raw_amplitude_sameday"] = dict(point=p, ci=[lo, hi])
    if gby:
        p, lo, hi = cluster_bootstrap(gby, gby.keys(), n_boot)
        out["bootstrap"]["neural_global"] = dict(point=p, ci=[lo, hi])

    # (b) Delta = neural - proxy (paired, fly-cluster bootstrap) -- the mission
    #     margin object. On the fly this is EXPECTED small (no across-day/held-out
    #     structure); reported only to show the margin machinery runs.
    if nby and pby:
        dp, dlo, dhi, flies = _delta_bootstrap(nby, pby, n_boot)
        out["delta_neural_minus_proxy_sameday"] = dict(
            point=dp, ci=[dlo, dhi], n_fly=len(flies),
            ci_excludes_0=bool(dlo > 0 or dhi < 0))

    # amplitude-removal diagnostic: corr(raw-signature sim, proxy sim) should be
    # high (amplitude IS expression); z-scored-signature sim should decouple.
    out["amplitude_removal_check"] = _amp_removal(sig_raw, sig_neural, sig_proxy)
    return out


def _amp_removal(sig_raw, sig_neural, sig_proxy):
    """Across all recording pairs, correlate pairwise similarities:
       raw-vs-proxy  (should be HIGH: raw amplitude ~ expression proxy)
       zscored-vs-proxy (should be LOWER: z-scoring removes the amplitude the
                         proxy captures)."""
    Sr = sim_matrix(sig_raw)
    Sn = sim_matrix(sig_neural)
    Sp = sim_matrix(sig_proxy)
    iu = np.triu_indices(Sr.shape[0], k=1)
    r = Sr[iu]; n = Sn[iu]; p = Sp[iu]
    def c(x, y):
        m = np.isfinite(x) & np.isfinite(y)
        return float(np.corrcoef(x[m], y[m])[0, 1]) if m.sum() > 10 else float("nan")
    return dict(corr_rawSig_vs_proxy=c(r, p),
                corr_zscoredSig_vs_proxy=c(n, p),
                interpretation="raw>|zscored| corr with proxy == z-scoring removed "
                               "the expression-amplitude the proxy captures")


def run_all(n_boot=10000):
    build_proxy_cache()
    res = {"seed": SEED, "note": "PIPELINE-VALIDATION PILOT (mechanics only; "
           "fly data has no across-day/held-out-stimulus structure -- NOT the "
           "mission result)", "arms": {}}
    for arm in ("PN", "ORN"):
        res["arms"][arm] = run_arm(arm, n_boot)
    return res


def result_hash(res):
    """Stable hash of the numeric results (for the determinism gate)."""
    s = json.dumps(res, sort_keys=True, default=float)
    return hashlib.sha256(s.encode()).hexdigest()


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--nboot", type=int, default=10000)
    ap.add_argument("--out", default=os.path.join(
        os.path.dirname(__file__), "pilot_result.json"))
    a = ap.parse_args()
    res = run_all(a.nboot)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=2, default=float)
    print("hash:", result_hash(res))
    print("wrote:", a.out)
