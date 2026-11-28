#!/usr/bin/env python3
"""
FLAVELL harness — leakage-safe pipeline for the EXP-INDIV-FUNC / FLAVELL_DESIGN
L1 question: does an individual worm's identified neural FUNCTION predict THAT
worm's own held-out BEHAVIOR, beyond the population code and a mismatched worm?

Dataset: DANDI 000776 v0.241009.1509 (Flavell/Atanas 2023, strain SWF702).
Streaming only (remfile + h5py byte-range of the PROCESSED arrays, ~3-4 MB/worm).
NEVER touches CalciumImageSeries / BF_NIR / NeuroPAL raw stacks.

This module is the BUILD. It implements, exactly per FLAVELL_DESIGN:
  * streaming loader + cross-worm shared NeuroPAL-identified neuron basis (?-dropped)
  * per-neuron-per-worm rank/z normalization computed on TRAIN stats only (3a)
  * held-out-TIME split with a pre-registered temporal GAP (3b)
  * reduced-rank ridge decoder, train-only alpha selection, fixed causal boxcar (3d)
  * three mappings I_w / P_{-w} / I_{w'}  (3b)
  * single-swap, difference-INSIDE  Delta_mismatch estimator, worm-cluster bootstrap
    with the swap as a NESTED level (3b / 4 — the R2 F2 fix)
  * GO baselines: LOWO population decoder, phase-shuffle null, behavior-occupancy (5)
  * leakage-safety invariants (6)

HARD RULE honored here: the module provides the machinery; the DECISIVE real
held-out Delta_mismatch run is NOT invoked by this file nor by the power sim.
run_real_decision() raises unless an explicit post-freeze token is passed.
"""
from __future__ import annotations
import os, json, time, hashlib, urllib.request
from collections import OrderedDict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.abspath(os.path.join(HERE, "..", "..", ".research_data", "flavell776"))
os.makedirs(DATA_DIR, exist_ok=True)

DANDISET = "000776"
VER = "0.241009.1509"

# HDF5 paths (verified live on worm0 = e98c6a55..., 2026-11-22)
P_SIGNAL = "/processing/CalciumActivity/SignalCalciumImResponseSeries/data"      # (T, N) f64
P_LABELS = "/processing/CalciumActivity/NeuronIDs/labels"                        # (N,) object
P_BEH = "/processing/Behavior/{name}/{name}/data"                               # (T,) f64

# ---------------------------------------------------------------------------
# FROZEN KNOBS (FLAVELL_DESIGN sec 3d). Pin verbatim at freeze.
# ---------------------------------------------------------------------------
def default_config():
    return dict(
        # (1) early/late split fraction + gap
        train_frac=0.45, gap_frac=0.10, test_frac=0.45,
        # (2) normalization: primary = per-neuron-per-worm rank (train ECDF); z robustness
        norm="rank",
        # (3) decoder = reduced-rank ridge; alpha grid chosen on TRAIN only (nested k-fold).
        # rank/alpha are REGULARIZED to minimize the worm-geometry own-advantage floor
        # exposed by the NULL fixture (see FLAVELL_POWER.md geometry-floor finding).
        decoder="rrr", rank=6, alpha_grid=(3.0, 10.0, 30.0, 100.0, 300.0, 1000.0), cv_folds=5,
        # (4) temporal lag/basis = fixed causal boxcar on neural (window L)
        lag_boxcar=3,
        # (5) shared-neuron inclusion fraction + confidence filter
        inclusion_fraction=0.5, drop_lowconf=True,
        # (6) behavioral target standardization = per-worm z-score, TRAIN moments only (sec 6 invariant)
        target="velocity",
        # eligibility: min forward<->reverse transitions per window
        min_transitions=4,
        # (7) bootstrap
        n_boot=10000, seed=20261122,
    )

BEHAVIOR_SERIES = ["velocity", "angular_velocity", "body_curvature",
                   "head_curvature", "pumping", "reversal_events"]

# ===========================================================================
# STREAMING LOADER (processed arrays only; cached, gitignored)
# ===========================================================================
def _api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=120))

def list_assets():
    url = f"https://api.dandiarchive.org/api/dandisets/{DANDISET}/versions/{VER}/assets/?page_size=1000"
    out = []
    while url:
        d = _api(url); out += d["results"]; url = d.get("next")
    out = [a for a in out if a["path"].endswith(".nwb")]
    out.sort(key=lambda a: a["path"])
    return out

def _s3url(asset_id):
    u = f"https://api.dandiarchive.org/api/dandisets/{DANDISET}/versions/{VER}/assets/{asset_id}/download/"
    return urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=60).url

def stream_worm(asset_id, path=None, force=False):
    """Stream one worm's PROCESSED payload (signal + labels + behavior). Cache npz.
    Returns dict(signal (T,N) f64, labels (N,) str, beh {name:(T,)}, asset_id, path)."""
    cache = os.path.join(DATA_DIR, f"worm_{asset_id}.npz")
    if os.path.exists(cache) and not force:
        z = np.load(cache, allow_pickle=True)
        return dict(signal=z["signal"], labels=list(z["labels"]),
                    beh={k: z[f"beh_{k}"] for k in BEHAVIOR_SERIES if f"beh_{k}" in z},
                    asset_id=str(z["asset_id"]), path=str(z["path"]))
    import remfile, h5py
    url = _s3url(asset_id)
    rf = remfile.File(url)
    with h5py.File(rf, "r") as h:
        signal = np.asarray(h[P_SIGNAL][:], dtype=np.float64)     # (T,N)
        labels = h[P_LABELS][:]
        labels = [x.decode() if isinstance(x, (bytes, bytearray)) else str(x) for x in labels]
        beh = {}
        for name in BEHAVIOR_SERIES:
            p = P_BEH.format(name=name)
            if p in h:
                beh[name] = np.asarray(h[p][:], dtype=np.float64)
    save = dict(signal=signal, labels=np.array(labels, dtype=object),
                asset_id=asset_id, path=path or "")
    for k, v in beh.items():
        save[f"beh_{k}"] = v
    np.savez_compressed(cache, **save)
    return dict(signal=signal, labels=labels, beh=beh, asset_id=asset_id, path=path or "")

# ===========================================================================
# SHARED NEURON BASIS (sec 2 / 3c). ?-confidence dropped from PRIMARY set.
# ===========================================================================
def clean_label(lbl, drop_lowconf=True):
    """Canonicalize a NeuroPAL label. Returns (name_or_None, is_lowconf)."""
    if lbl is None:
        return None, False
    s = str(lbl).strip()
    if s == "" or s.lower() in ("nan", "none"):
        return None, False
    lowconf = "?" in s
    name = s.replace("?", "").strip()
    if name == "":
        return None, lowconf
    if drop_lowconf and lowconf:
        return None, True
    return name, lowconf

def worm_identity_map(labels, drop_lowconf=True):
    """name -> column index for confidently-identified neurons in one worm.
    If a name repeats, keep the first (deterministic)."""
    m = OrderedDict()
    for j, lbl in enumerate(labels):
        name, _ = clean_label(lbl, drop_lowconf=drop_lowconf)
        if name is not None and name not in m:
            m[name] = j
    return m

def shared_basis(worms, inclusion_fraction=0.5, drop_lowconf=True):
    """Shared identified-neuron names present in >= inclusion_fraction of worms.
    worms: list of dicts with 'labels'. Returns sorted list of names (the frozen basis)."""
    maps = [worm_identity_map(w["labels"], drop_lowconf) for w in worms]
    counts = {}
    for m in maps:
        for name in m:
            counts[name] = counts.get(name, 0) + 1
    n = len(worms)
    thresh = inclusion_fraction * n
    basis = sorted([name for name, c in counts.items() if c >= thresh])
    return basis, maps

def worm_feature_matrix(worm, basis, drop_lowconf=True):
    """Return (T, P) signal restricted to shared basis (NaN column where the worm
    lacks that neuron), plus a (P,) present-mask."""
    m = worm_identity_map(worm["labels"], drop_lowconf)
    T = worm["signal"].shape[0]
    P = len(basis)
    X = np.full((T, P), np.nan)
    present = np.zeros(P, dtype=bool)
    for k, name in enumerate(basis):
        if name in m:
            X[:, k] = worm["signal"][:, m[name]]
            present[k] = True
    return X, present

# ===========================================================================
# HELD-OUT-TIME SPLIT + eligibility (sec 3b)
# ===========================================================================
def time_split(T, cfg):
    ntr = int(round(cfg["train_frac"] * T))
    ngap = int(round(cfg["gap_frac"] * T))
    train_idx = np.arange(0, ntr)
    test_idx = np.arange(ntr + ngap, T)
    return train_idx, test_idx

def count_transitions(vel_window):
    """forward<->reverse transitions (sign changes of signed velocity)."""
    s = np.sign(vel_window)
    s = s[s != 0]
    if s.size < 2:
        return 0
    return int(np.sum(s[1:] != s[:-1]))

def window_eligible(vel, train_idx, test_idx, min_transitions):
    return (count_transitions(vel[train_idx]) >= min_transitions and
            count_transitions(vel[test_idx]) >= min_transitions)

# ===========================================================================
# NORMALIZATION — TRAIN stats only (sec 3a, invariant sec 6)
# ===========================================================================
def fit_rank_normalizer(Xtrain):
    """Per-column sorted TRAIN values -> ECDF. Returns the frozen sorted arrays."""
    sorts = []
    for k in range(Xtrain.shape[1]):
        col = Xtrain[:, k]
        col = col[np.isfinite(col)]
        sorts.append(np.sort(col) if col.size else np.array([0.0]))
    return sorts

def apply_rank_normalizer(X, sorts):
    """Map each value to its position in the TRAIN ECDF -> [0,1] (frozen)."""
    out = np.full_like(X, 0.5, dtype=float)
    for k in range(X.shape[1]):
        s = sorts[k]
        col = X[:, k]
        pos = np.searchsorted(s, col, side="right")
        q = (pos - 0.5) / max(len(s), 1)
        q = np.clip(q, 0.0, 1.0)
        out[:, k] = np.where(np.isfinite(col), q, 0.5)
    return out

def fit_z_normalizer(Xtrain):
    mu = np.nanmean(Xtrain, axis=0)
    sd = np.nanstd(Xtrain, axis=0)
    mu = np.where(np.isfinite(mu), mu, 0.0)
    sd = np.where(np.isfinite(sd) & (sd > 1e-9), sd, 1.0)
    return mu, sd

def apply_z_normalizer(X, stats):
    mu, sd = stats
    Z = (X - mu) / sd
    return np.where(np.isfinite(Z), Z, 0.0)

def fit_normalizer(Xtrain, cfg):
    return ("rank", fit_rank_normalizer(Xtrain)) if cfg["norm"] == "rank" \
        else ("z", fit_z_normalizer(Xtrain))

def apply_normalizer(X, norm):
    kind, stats = norm
    return apply_rank_normalizer(X, stats) if kind == "rank" else apply_z_normalizer(X, stats)

def causal_boxcar(X, L):
    """Fixed causal boxcar (sec 3d.4): each row = mean of the last L rows (incl self)."""
    if L <= 1:
        return X
    T = X.shape[0]
    out = np.empty_like(X)
    for t in range(T):
        lo = max(0, t - L + 1)
        out[t] = X[lo:t + 1].mean(axis=0)
    return out

# ===========================================================================
# DECODER — reduced-rank ridge, train-only alpha selection (sec 3d.3 / 5)
# ===========================================================================
def _ridge_fit(Xc, yc, alpha):
    # Xc, yc already centered (train means). Solve (X'X + aI) w = X'y.
    P = Xc.shape[1]
    A = Xc.T @ Xc + alpha * np.eye(P)
    w = np.linalg.solve(A, Xc.T @ yc)
    return w

def fit_shared_projection(Xtr_list, cfg):
    """Reduced-rank POPULATION feature basis: pooled TRAIN features (each already
    per-worm normalized) -> top-r PCA. Shared across worms so a foreign worm's
    decoder lands in the SAME coordinate frame as w (design sec 2 — a weight on
    'AVAL' means the same cell across worms, and I_{w'} is applicable to w).
    Uses TRAIN rows only; never touches any TEST window."""
    pooled = np.vstack(Xtr_list)
    rank = min(cfg["rank"], pooled.shape[1], max(1, pooled.shape[0] - 1))
    xmu = pooled.mean(axis=0)
    U, S, Vt = np.linalg.svd(pooled - xmu, full_matrices=False)
    return dict(xmu=xmu, V=Vt[:rank].T, rank=rank)


def fit_decoder(Xtr, ytr, cfg, proj=None):
    """Reduced-rank ridge. If `proj` (shared projection) is given, use it as the
    feature frame (required for coherent cross-worm I_{w'} application); otherwise
    fit a per-worm PCA basis on this worm's TRAIN only (single-worm use). alpha is
    chosen by TRAIN-only k-fold CV. Everything fit on train."""
    if proj is not None:
        xmu, V, rank = proj["xmu"], proj["V"], proj["rank"]
        Xc = Xtr - xmu
    else:
        rank = min(cfg["rank"], Xtr.shape[1], max(1, Xtr.shape[0] - 1))
        xmu = Xtr.mean(axis=0)
        Xc = Xtr - xmu
        U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
        V = Vt[:rank].T                   # (P, r)
    Ztr = Xc @ V                          # (T, r) train scores
    # standardize scores by TRAIN SD so the score->behavior map is on a COMMON scale
    # across worms -> foreign I_{w'} transfers at matched scale under a shared law,
    # closing the per-worm score-calibration false-individuality channel. TRAIN only.
    zsd = Ztr.std(axis=0); zsd = np.where(zsd > 1e-9, zsd, 1.0)
    Zs = Ztr / zsd
    ymu = ytr.mean()
    yc = ytr - ymu
    # train-only CV alpha selection
    best_alpha, best_err = cfg["alpha_grid"][0], np.inf
    n = Zs.shape[0]
    folds = np.array_split(np.arange(n), cfg["cv_folds"])
    for alpha in cfg["alpha_grid"]:
        errs = []
        for i in range(len(folds)):
            va = folds[i]; trn = np.concatenate([folds[j] for j in range(len(folds)) if j != i])
            if trn.size < 2 or va.size < 1:
                continue
            w = _ridge_fit(Zs[trn] - Zs[trn].mean(0), yc[trn] - yc[trn].mean(), alpha)
            pred = (Zs[va] - Zs[trn].mean(0)) @ w + yc[trn].mean()
            errs.append(np.mean((yc[va] - pred) ** 2))
        e = np.mean(errs) if errs else np.inf
        if e < best_err:
            best_err, best_alpha = e, alpha
    w = _ridge_fit(Zs, yc, best_alpha)
    return dict(xmu=xmu, V=V, zsd=zsd, w=w, ymu=ymu, alpha=best_alpha, rank=rank)

def predict(model, X):
    Z = ((X - model["xmu"]) @ model["V"]) / model["zsd"]
    return Z @ model["w"] + model["ymu"]

# ===========================================================================
# METRICS
# ===========================================================================
def pooled_r2(y, yhat, ybar):
    """Held-out R2 vs a baseline mean ybar (train mean)."""
    ss_res = np.sum((y - yhat) ** 2)
    ss_tot = np.sum((y - ybar) ** 2)
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else np.nan

def pearson(y, yhat):
    if np.std(y) < 1e-12 or np.std(yhat) < 1e-12:
        return np.nan
    return float(np.corrcoef(y, yhat)[0, 1])

def spearman(y, yhat):
    from scipy.stats import rankdata
    return pearson(rankdata(y), rankdata(yhat))

# ===========================================================================
# BEHAVIOR TARGET — per-worm z-score, TRAIN moments only (sec 6 invariant)
# ===========================================================================
def fit_behavior_norm(y_train):
    mu = float(np.mean(y_train)); sd = float(np.std(y_train))
    return mu, (sd if sd > 1e-9 else 1.0)

def apply_behavior_norm(y, bn):
    mu, sd = bn
    return (y - mu) / sd

# ===========================================================================
# PER-WORM PREPARATION (leakage-safe): build frozen TRAIN artifacts + held TEST
# ===========================================================================
def prepare_features(worm, basis, cfg, train_idx=None, test_idx=None):
    """Phase-1: build per-worm normalized TRAIN/TEST features + behavior target.
    ALL stats (impute mean, normalizer, behavior moments) fit on TRAIN only.
    No decoder yet (the shared projection needs pooled TRAIN first)."""
    X, present = worm_feature_matrix(worm, basis, cfg["drop_lowconf"])
    vel = worm["beh"][cfg["target"]]
    T = X.shape[0]
    if train_idx is None:
        train_idx, test_idx = time_split(T, cfg)
    col_mu = np.nanmean(X[train_idx], axis=0)
    col_mu = np.where(np.isfinite(col_mu), col_mu, 0.0)
    Xfill = np.where(np.isfinite(X), X, col_mu)
    Xb = causal_boxcar(Xfill, cfg["lag_boxcar"])
    norm = fit_normalizer(Xb[train_idx], cfg)       # TRAIN rows only
    Xn = apply_normalizer(Xb, norm)
    bn = fit_behavior_norm(vel[train_idx])          # TRAIN moments only
    yz = apply_behavior_norm(vel, bn)
    return dict(train_idx=train_idx, test_idx=test_idx, present=present,
                Xtr=Xn[train_idx], ytr=yz[train_idx], Xte=Xn[test_idx], yte=yz[test_idx],
                ybar_train=0.0, norm=norm, bn=bn, vel=vel, basis=basis)


def prepare_worm(worm, basis, cfg, train_idx=None, test_idx=None, proj=None):
    """Single-worm bundle (per-worm PCA basis). For cross-worm transfer use
    prepare_cohort, which shares the projection across worms."""
    b = prepare_features(worm, basis, cfg, train_idx, test_idx)
    b["model"] = fit_decoder(b["Xtr"], b["ytr"], cfg, proj=proj)
    return b


def prepare_cohort(worms, basis, cfg, splits=None):
    """Two-pass cohort builder: (1) per-worm normalized TRAIN/TEST features;
    (2) SHARED reduced-rank projection from pooled TRAIN; (3) per-worm ridge decoder
    in that shared frame -> foreign models are coherently applicable (I_{w'})."""
    feats = []
    for i, w in enumerate(worms):
        tr, te = (splits[i] if splits is not None else (None, None))
        feats.append(prepare_features(w, basis, cfg, tr, te))
    proj = fit_shared_projection([f["Xtr"] for f in feats], cfg)
    for f in feats:
        f["model"] = fit_decoder(f["Xtr"], f["ytr"], cfg, proj=proj)
        f["proj"] = proj
    return feats, proj

# ===========================================================================
# THREE MAPPINGS + single-swap Delta (sec 3b / 4)
# ===========================================================================
def r2_own(bundle):
    yhat = predict(bundle["model"], bundle["Xte"])
    return pooled_r2(bundle["yte"], yhat, bundle["ybar_train"])

def r2_apply(foreign_model, bundle):
    """Apply a foreign worm's model to this worm's held-out TEST (its own clock)."""
    yhat = predict(foreign_model, bundle["Xte"])
    return pooled_r2(bundle["yte"], yhat, bundle["ybar_train"])

def phase_shuffle_null(bundle, n_shuf=200, seed=0):
    """Circular-shift behavior vs neural within TEST (preserves marginals/autocorr,
    destroys coupling). Returns the null R2 band for R2_own (GO rule 1)."""
    rng = np.random.default_rng(seed)
    yhat = predict(bundle["model"], bundle["Xte"])
    y = bundle["yte"]; n = len(y)
    vals = []
    for _ in range(n_shuf):
        sh = rng.integers(1, n - 1)
        vals.append(pooled_r2(np.roll(y, sh), yhat, bundle["ybar_train"]))
    return float(np.percentile(vals, 95)), float(np.mean(vals))

def behavior_occupancy_baseline(bundle, cfg):
    """Per-worm behavior-only predictor (GO rule 4): predict late behavior from the
    train-window behavioral marginal + a short AR(1) using train stats only."""
    vel = bundle["vel"]; bn = bundle["bn"]
    yz = apply_behavior_norm(vel, bn)
    ytr = yz[bundle["train_idx"]]; yte = yz[bundle["test_idx"]]
    # AR(1) coefficient from train
    if len(ytr) > 2 and np.std(ytr[:-1]) > 1e-9:
        rho = float(np.corrcoef(ytr[:-1], ytr[1:])[0, 1])
    else:
        rho = 0.0
    # persistence prediction on test from its own previous value scaled by train rho,
    # anchored at the train mean (0 after z). Uses only train-derived rho.
    pred = np.empty_like(yte); prev = 0.0
    for t in range(len(yte)):
        pred[t] = rho * prev
        prev = yte[t]
    return pooled_r2(yte, pred, bundle["ybar_train"])

# ===========================================================================
# WORM-CLUSTER BOOTSTRAP, swap nested (sec 4) — difference INSIDE each swap
# ===========================================================================
def cluster_bootstrap_delta(per_worm, n_boot, seed):
    """per_worm: list of dicts with keys:
         'r2_own' (float), 'r2_mismatch' (list of floats over swaps w'),
         'r2_pop' (float).
    Resample WORMS with replacement; Delta_mismatch(w) = mean_{w'}(r2_own - r2_mismatch(w'))
    is formed INSIDE (difference-inside); Delta_pop(w) = r2_own - r2_pop.
    Returns point + 95% CI for cohort-mean Delta_mismatch and Delta_pop."""
    rng = np.random.default_rng(seed)
    nw = len(per_worm)
    dmis_w = np.array([np.mean([pw["r2_own"] - m for m in pw["r2_mismatch"]])
                       if pw["r2_mismatch"] else np.nan for pw in per_worm])
    dpop_w = np.array([pw["r2_own"] - pw["r2_pop"] for pw in per_worm])
    point_mis = float(np.nanmean(dmis_w)); point_pop = float(np.nanmean(dpop_w))
    bm = np.empty(n_boot); bp = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, nw, size=nw)
        bm[b] = np.nanmean(dmis_w[pick]); bp[b] = np.nanmean(dpop_w[pick])
    def ci(a):
        a = a[np.isfinite(a)]
        return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5)))
    return dict(delta_mismatch=dict(point=point_mis, ci=ci(bm)),
                delta_pop=dict(point=point_pop, ci=ci(bp)),
                sigma_delta=float(np.nanstd(dmis_w, ddof=1)) if np.sum(np.isfinite(dmis_w)) > 1 else np.nan,
                n_worm=nw, n_boot=n_boot, seed=seed)

# ===========================================================================
# GEOMETRY-FLOOR SURROGATE NULL (design amendment, surfaced by the NULL fixture).
# A worm's OWN decoder is better calibrated to that worm's stable neural feature
# GEOMETRY than a foreign decoder, so Delta_mismatch > 0 arises even under a SHARED
# behavior map (individuality in neural geometry, not in the behavior FUNCTION --
# the BIOREC lesson). The real GO test for individual-specific FUNCTION must clear
# this geometry floor, NOT 0. This surrogate builds a SHARED-map target from the
# pooled population decoder (same geometry per worm, map shared by construction);
# the Delta_mismatch computed on it is the geometry-floor band.
# ===========================================================================
def surrogate_shared_map_targets(bundles, cfg):
    """Return a geometry-matched, SHARED-map surrogate: fit a pooled population
    decoder on ALL worms' TRAIN (shared frame) and replace each worm's TRAIN+TEST
    target by that shared decoder's prediction (so the only individuality left is
    neural geometry). Used to calibrate the Delta_mismatch geometry floor.

    NOTE (V1): this variant keeps each worm's ORIGINAL (real-fit) model and only
    swaps the target to the noiseless pooled prediction. It therefore under-states
    the geometry floor (no refit, no matched noise) -- on real-structured data it
    collapses toward ~0. The V2 estimand uses `surrogate_shared_map_refit` below,
    which runs the IDENTICAL estimator (refit own+foreign) on a shared-FUNCTION
    target with matched TRAIN-residual noise, so it reproduces the geometry floor
    at the right scale and cancels it in the corrected estimand."""
    proj = bundles[0].get("proj")
    Xpool = np.vstack([b["Xtr"] for b in bundles])
    ypool = np.concatenate([b["ytr"] for b in bundles])
    pop = fit_decoder(Xpool, ypool, cfg, proj=proj)
    out = []
    for b in bundles:
        s = dict(b)
        s["ytr"] = predict(pop, b["Xtr"])
        s["yte"] = predict(pop, b["Xte"])
        out.append(s)
    return out


# ---------------------------------------------------------------------------
# V2 REDESIGN (Track-D#4b) — the GEOMETRY-MATCHED SHARED-MAP surrogate null band
# and the CORRECTED estimand delta_corr = Delta_mismatch(real) - Delta_mismatch(sur).
#
# Estimand fix (replaces GO-rule-3 "Delta_mismatch CI excludes 0"): test whether the
# own-vs-mismatch advantage is LARGER than what a genuinely SHARED behavior map
# produces GIVEN THE SAME NEURAL GEOMETRY. This separates individual FUNCTION from
# individual GEOMETRY (the BIOREC-class nuisance surfaced by the NULL fixture).
# ---------------------------------------------------------------------------
def _block_resample(x, n_out, block, seed):
    """Moving-block bootstrap of a 1-D series (preserves local autocorrelation).
    Used ONLY on TRAIN-window residuals (leakage-safe)."""
    x = np.asarray(x, float)
    n = len(x)
    if n == 0:
        return np.zeros(n_out)
    block = max(1, min(block, n))
    rng = np.random.default_rng(seed)
    k = int(np.ceil(n_out / block))
    starts = rng.integers(0, max(1, n - block + 1), size=k)
    out = np.concatenate([x[s:s + block] for s in starts])
    return out[:n_out]


def surrogate_shared_map_refit(bundles, cfg, add_noise=True, block=50, seed=20261122):
    """Geometry-matched SHARED-FUNCTION surrogate that REFITS the full estimator.

    Construction (per worm w, all TRAIN-only so it is leakage-safe):
      1. fit the pooled population decoder `pop` on ALL worms' TRAIN in the shared
         projected frame  ->  one map, IDENTICAL across worms (zero individual
         FUNCTION by construction);
      2. surrogate target  y_sur = pop(features) + eps, where eps is a moving-block
         bootstrap of w's OWN pooled-decoder TRAIN residual (matched per-worm noise
         SD + autocorrelation, so the surrogate's R2 ceiling and thus the geometry
         floor are reproduced at realistic scale). Residual uses TRAIN only; the
         block-bootstrap draw is fresh, so no held-out TEST structure is recreated;
      3. REFIT each worm's own decoder on (features_TRAIN, y_sur_TRAIN) in the same
         shared frame -- so the surrogate pipeline is byte-for-byte the real one,
         differing ONLY in that the generative map is shared.

    The only individuality the own-vs-mismatch estimator can still see on this
    surrogate is each worm's neural GEOMETRY (its per-worm rank-normalization and
    per-worm score standardization `zsd`, which make the own decoder better
    calibrated to its own held-out window than a foreign decoder). That is exactly
    the geometry floor. LEAKAGE-SAFE: pooled decoder + residual noise are TRAIN-only;
    the held-out TEST behavior never enters the surrogate.
    """
    proj = bundles[0].get("proj")
    Xpool = np.vstack([b["Xtr"] for b in bundles])
    ypool = np.concatenate([b["ytr"] for b in bundles])
    pop = fit_decoder(Xpool, ypool, cfg, proj=proj)
    out = []
    for bi, b in enumerate(bundles):
        s = dict(b)
        ytr = predict(pop, b["Xtr"])
        yte = predict(pop, b["Xte"])
        if add_noise:
            resid = b["ytr"] - predict(pop, b["Xtr"])            # TRAIN residual ONLY
            ytr = ytr + _block_resample(resid, len(ytr), block, seed + bi)
            yte = yte + _block_resample(resid, len(yte), block, seed + 1000 + bi)
        s["ytr"] = ytr
        s["yte"] = yte
        s["ybar_train"] = float(np.mean(ytr))                   # R2 baseline = surrogate TRAIN mean
        s["model"] = fit_decoder(b["Xtr"], ytr, cfg, proj=proj)  # REFIT, shared frame
        s["proj"] = proj
        out.append(s)
    return out


def cohort_delta_real_surrogate(bundles, cfg, surrogate="refit", block=50, seed=20261122):
    """Per-worm real Delta_mismatch, geometry-floor (surrogate) Delta_mismatch, and the
    geometry-corrected estimand  delta_corr = Delta_real - Delta_sur.
    All single-swap, difference-INSIDE (the R2 F2 fix). Returns per-worm lists."""
    n = len(bundles)
    d_real = []
    for i, bi in enumerate(bundles):
        r2o = r2_own(bi)
        sw = [r2_apply(bundles[j]["model"], bi) for j in range(n) if j != i]
        d_real.append(float(np.mean([r2o - s for s in sw])) if sw else np.nan)
    sur = (surrogate_shared_map_refit(bundles, cfg, block=block, seed=seed)
           if surrogate == "refit" else surrogate_shared_map_targets(bundles, cfg))
    d_sur = []
    for i, si in enumerate(sur):
        r2o = r2_own(si)
        sw = [r2_apply(sur[j]["model"], si) for j in range(n) if j != i]
        d_sur.append(float(np.mean([r2o - s for s in sw])) if sw else np.nan)
    d_corr = [d_real[i] - d_sur[i] for i in range(n)]
    return dict(delta_real=d_real, delta_sur=d_sur, delta_corr=d_corr, surrogate_bundles=sur)


def cluster_bootstrap_corrected(d_corr, n_boot, seed):
    """Worm-cluster bootstrap of the cohort-mean corrected estimand delta_corr.
    This is the V2 GO comparator: delta_corr CI vs 0 <=> real Delta_mismatch vs the
    geometry-matched shared-map surrogate null band."""
    rng = np.random.default_rng(seed)
    d = np.array(d_corr, float)
    nw = int(np.sum(np.isfinite(d)))
    point = float(np.nanmean(d))
    bs = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, len(d), size=len(d))
        bs[b] = np.nanmean(d[pick])
    bs = bs[np.isfinite(bs)]
    return dict(point=point, ci=(float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
                sigma=float(np.nanstd(d, ddof=1)) if nw > 1 else np.nan, n_worm=nw, n_boot=n_boot)


# ===========================================================================
# GUARD: the decisive real run is NOT allowed pre-freeze+review.
# ===========================================================================
_FREEZE_TOKEN = "POST-FREEZE-ADVERSARIAL-REVIEW-PASSED"
def run_real_decision(*a, token=None, **k):
    if token != _FREEZE_TOKEN:
        raise RuntimeError(
            "BLOCKED: the real held-out Delta_mismatch decision may run ONLY after "
            "director freeze + independent adversarial review. This is build+power only.")
    raise NotImplementedError("Real decision run is gated; not implemented in build phase.")
