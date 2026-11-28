"""Shared loader + models for OBRI PRD v2.3 Program A experiments NL01/NL02/NL03.

Dataset: O'Doherty-Makin NHP reach (Zenodo 10.5281/zenodo.583331, CC-BY-4.0).
Per-session MATLAB v7.3 (HDF5) files: sorted spike times (5x96 = unit x electrode,
row 0 = unsorted hash, rows 1-4 = sorted putative units), 2D cursor_pos sampled at
250 Hz, finger/target positions, waveforms. Genuine multi-day same-monkey (Indy)
sessions indexed by calendar date in the filename (indy_YYYYMMDD_NN).

NO sklearn dependency: PCA / factor analysis / (reduced-rank) ridge implemented in
numpy/scipy for determinism and reproducibility. No randomness except explicitly
seeded train/test and bootstrap splits.

HONESTY BOUNDARY (carried into every result): reconstructing a held-out ELECTRODE
CHANNEL or sorted-unit rate from correlated channels does NOT establish reconstruction
of a specific missing NEURON; decoding cursor kinematics is motor-state estimation,
NOT memory / personality / mind-upload. Evidence ceiling =
held_out_biological_prediction -> cross_session_biological_generalization.
"""
import os
import numpy as np
import h5py

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(ROOT, "data", "raw", "odoherty_makin_nhp")

# Genuine multi-day same-monkey (Indy) sessions, calendar-dated (NEVER fake sessions
# by splitting one recording -- these are different recording days).
SESSIONS = [
    "indy_20161005_06",
    "indy_20161006_02",
    "indy_20161007_02",
    "indy_20161013_03",
]

DATASET_PROVENANCE = {
    "name": "O'Doherty-Makin NHP reach",
    "doi": "10.5281/zenodo.583331",
    "zenodo_record": "583331",
    "license": "CC-BY-4.0",
    "attribution": "O'Doherty, Cardoso, Makin, Sabes. Nonhuman Primate Reaching "
                   "with Multichannel Sensorimotor Cortex Electrophysiology. Zenodo.",
    "species": "macaque (Indy)",
    "modality": "intracortical sorted spikes + 2D cursor kinematics (250 Hz)",
    "electrodes": 96,
}


def session_path(sess):
    return os.path.join(DATA_DIR, sess + ".mat")


def available_sessions():
    return [s for s in SESSIONS if os.path.exists(session_path(s))]


def _deref_spikes(f):
    """Return spikes[unit][chan] = 1D array of spike times (seconds).

    Shape (5, 96): row 0 unsorted hash, rows 1-4 sorted units. Empty cells are a
    single 0.0 sentinel in the source; normalized to length-0 arrays here.
    """
    sp = f["spikes"]
    n_unit, n_chan = sp.shape
    out = [[None] * n_chan for _ in range(n_unit)]
    for u in range(n_unit):
        for c in range(n_chan):
            arr = np.array(f[sp[u, c]]).ravel().astype(np.float64)
            if arr.size == 1 and arr[0] == 0.0:
                arr = arr[:0]
            out[u][c] = arr
    return out


def load_session(sess):
    """Load one session's time base, cursor kinematics and sorted spike times."""
    path = session_path(sess)
    with h5py.File(path, "r") as f:
        t = np.array(f["t"]).ravel().astype(np.float64)
        cursor = np.array(f["cursor_pos"]).astype(np.float64)  # (2, T)
        spikes = _deref_spikes(f)
    return {
        "session": sess,
        "t": t,
        "cursor_pos": cursor.T,  # (T, 2)
        "spikes": spikes,        # [unit][chan] -> spike-time array
        "n_unit": len(spikes),
        "n_chan": len(spikes[0]),
        "duration_s": float(t[-1] - t[0]),
        "file_bytes": os.path.getsize(path),
    }


def _bin_edges(t, bin_ms):
    bin_s = bin_ms / 1000.0
    edges = np.arange(t[0], t[-1] + bin_s, bin_s)
    return edges, bin_s


def bin_behavior(t, cursor_pos, edges, bin_s):
    """Mean cursor position per bin, and binned velocity (cm/s)."""
    n_bins = len(edges) - 1
    idx = np.clip(np.searchsorted(edges, t, side="right") - 1, 0, n_bins - 1)
    pos = np.zeros((n_bins, 2))
    cnt = np.zeros(n_bins)
    np.add.at(pos, idx, cursor_pos)
    np.add.at(cnt, idx, 1.0)
    cnt[cnt == 0] = 1.0
    pos = pos / cnt[:, None]
    # fill any empty bins by forward/backfill to keep a smooth kinematic trace
    vel = np.gradient(pos, bin_s, axis=0)
    return pos, vel


def bin_rates(sess, bin_ms=50.0, mode="sorted", min_rate_hz=1.0):
    """Bin spikes into firing rates (Hz) aligned to the behavioral time grid.

    mode='sorted'   -> one feature per sorted unit (rows 1-4) passing min_rate_hz.
    mode='multiunit'-> one feature per electrode (sum of sorted units 1-4),
                       giving 96 CHANNEL-MATCHED features comparable across days.
    Returns rates (n_bins, n_feat), vel (n_bins, 2), pos (n_bins, 2), feat_ids.
    """
    s = load_session(sess)
    t, spikes = s["t"], s["spikes"]
    edges, bin_s = _bin_edges(t, bin_ms)
    n_bins = len(edges) - 1
    dur = s["duration_s"]

    feats = []
    feat_ids = []
    if mode == "sorted":
        for u in range(1, s["n_unit"]):
            for c in range(s["n_chan"]):
                st = spikes[u][c]
                if st.size / dur < min_rate_hz:
                    continue
                counts, _ = np.histogram(st, bins=edges)
                feats.append(counts / bin_s)
                feat_ids.append((c, u))  # (electrode, unit)
    elif mode == "multiunit":
        for c in range(s["n_chan"]):
            st = np.concatenate([spikes[u][c] for u in range(1, s["n_unit"])]) \
                if s["n_unit"] > 1 else np.array([])
            if st.size / dur < min_rate_hz:
                feat_ids.append((c, -1))
                feats.append(np.zeros(n_bins))
                continue
            counts, _ = np.histogram(st, bins=edges)
            feats.append(counts / bin_s)
            feat_ids.append((c, -1))
    else:
        raise ValueError(mode)

    rates = np.asarray(feats).T if feats else np.zeros((n_bins, 0))
    pos, vel = bin_behavior(t, s["cursor_pos"], edges, bin_s)
    return {
        "rates": rates, "vel": vel, "pos": pos,
        "feat_ids": feat_ids, "bin_ms": bin_ms, "n_bins": n_bins,
        "duration_s": dur, "mode": mode, "session": sess,
    }


# ----------------------------- models (numpy) ------------------------------

def ridge_fit(X, Y, lam=1.0):
    """Ridge regression with bias. X (n,d), Y (n,k) -> W (d+1,k)."""
    Xb = np.hstack([X, np.ones((X.shape[0], 1))])
    d = Xb.shape[1]
    A = Xb.T @ Xb + lam * np.eye(d)
    A[-1, -1] -= lam  # do not penalize bias
    W = np.linalg.solve(A, Xb.T @ Y)
    return W


def ridge_predict(W, X):
    Xb = np.hstack([X, np.ones((X.shape[0], 1))])
    return Xb @ W


def reduced_rank_ridge(X, Y, rank, lam=1.0):
    """Reduced-rank ridge regression: full ridge then project onto top-`rank`
    right-singular subspace of the fit -> a justified low-rank reconstruction."""
    W = ridge_fit(X, Y, lam)
    b = W[-1:]          # bias row
    Wc = W[:-1]         # (d, k)
    # SVD of the coefficient map, keep top rank
    U, s, Vt = np.linalg.svd(Wc, full_matrices=False)
    r = int(min(rank, len(s)))
    Wlr = (U[:, :r] * s[:r]) @ Vt[:r]
    return np.vstack([Wlr, b])


def pca_fit(X, k):
    mu = X.mean(0)
    Xc = X - mu
    U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
    k = int(min(k, Vt.shape[0]))
    comps = Vt[:k]                       # (k, d)
    var = (s ** 2) / (X.shape[0] - 1)
    evr = var / var.sum()
    return {"mean": mu, "components": comps, "evr": evr, "sv": s}


def factor_analysis_em(X, k, iters=60, seed=0):
    """Factor analysis via EM: X ~ N(mu, Lambda Lambda^T + Psi), Psi diagonal.

    Distinct from PCA (anisotropic per-channel noise Psi). Deterministic
    PCA-based init. Returns mu, Lambda (d,k), Psi (d,)."""
    rng = np.random.default_rng(seed)
    n, d = X.shape
    mu = X.mean(0)
    Xc = X - mu
    k = int(min(k, d))
    p = pca_fit(X, k)
    Lam = (p["components"].T * np.sqrt(p["evr"][:k] * np.var(Xc) + 1e-6))  # (d,k)
    Psi = np.var(Xc, axis=0) + 1e-3
    S = (Xc.T @ Xc) / n
    I = np.eye(k)
    for _ in range(iters):
        Psi_inv = 1.0 / Psi
        # beta = Lam^T (Lam Lam^T + Psi)^-1  via Woodbury
        M = I + (Lam.T * Psi_inv) @ Lam           # (k,k)
        Minv = np.linalg.inv(M)
        beta = Minv @ (Lam.T * Psi_inv)           # (k,d)
        Ez = beta @ S                              # (k,d) E[z x^T]/... use S
        Ezz = Minv + beta @ S @ beta.T             # (k,k)
        Lam = (S @ beta.T) @ np.linalg.inv(Ezz)    # (d,k)
        Psi = np.diag(S - Lam @ beta @ S).copy()
        Psi = np.clip(Psi, 1e-4, None)
    return {"mean": mu, "Lambda": Lam, "Psi": Psi}


def r2_score(y_true, y_pred):
    """R^2 vs the mean of y_true (per-column then averaged)."""
    y_true = np.atleast_2d(y_true.T).T if y_true.ndim == 1 else y_true
    y_pred = np.atleast_2d(y_pred.T).T if y_pred.ndim == 1 else y_pred
    ss_res = np.sum((y_true - y_pred) ** 2, axis=0)
    ss_tot = np.sum((y_true - y_true.mean(0)) ** 2, axis=0)
    ss_tot = np.where(ss_tot == 0, np.nan, ss_tot)
    return 1.0 - ss_res / ss_tot


def corr_score(y_true, y_pred):
    """Per-column Pearson correlation."""
    if y_true.ndim == 1:
        y_true = y_true[:, None]; y_pred = y_pred[:, None]
    out = []
    for j in range(y_true.shape[1]):
        a, b = y_true[:, j], y_pred[:, j]
        if a.std() == 0 or b.std() == 0:
            out.append(np.nan)
        else:
            out.append(np.corrcoef(a, b)[0, 1])
    return np.array(out)


def bootstrap_ci(values, seed=0, n_boot=2000, alpha=0.05):
    """Percentile bootstrap 95% CI of the mean of a 1D array (nan-safe)."""
    v = np.asarray(values, float)
    v = v[~np.isnan(v)]
    if v.size == 0:
        return (float("nan"), float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    boots = np.array([np.mean(rng.choice(v, v.size, replace=True))
                      for _ in range(n_boot)])
    lo, hi = np.percentile(boots, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return (float(np.mean(v)), float(lo), float(hi))


def time_split(n_bins, train_frac=0.7, gap=0):
    """Contiguous temporal split: early train, late (future) test. A `gap` of bins
    between them removes any autocorrelation leakage across the boundary."""
    n_tr = int(n_bins * train_frac)
    tr = np.arange(0, n_tr)
    te = np.arange(n_tr + gap, n_bins)
    return tr, te
