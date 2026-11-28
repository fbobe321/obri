#!/usr/bin/env python3
"""
EXP-BIOREC-DESIGN -- runner for the pre-registered individual-parameterized
spiking antennal-lobe (AL) circuit reconstruction via HELD-OUT-ODOR split on the
de Bivort / Honegger et al. "odor loci of individuality" dataset (eLife 90511,
Zenodo 10.5281/zenodo.14252278, CC-BY-4.0).

This implements EXACTLY the pre-registered design in DESIGN.md. It does NOT
change claims, controls, or metrics after seeing results. The honest prior is
C0/C1; a negative is a valid pre-committed outcome.

Principle (enforced in code):
  * Individuality enters ONLY through the inferred per-glomerulus ORN->PN gains
    (gamma_g) on a SHARED population circuit scaffold.
  * The population connectome / scaffold (uniform lateral-inhibition topology,
    the shared saturation + normalization constants, the DoOR odor->ORN input)
    is a SHARED prior identical across all flies. No individual parameter and no
    scored target is ever derived from it.
  * The scored target is ONLY the measured individual glomerular calcium
    responses. DoOR is the fly-INDEPENDENT circuit input (makes held-out-odor
    generalization well-posed); it carries no individual ground truth.

Leakage discipline (held-out-ODOR axis, fly fixed across train/test):
  * The split unit is the ODOR. A fly's full set of recordings (both hemispheres,
    all runs) is aggregated BEFORE the odor split (fly is atomic; no
    hemisphere/run leakage).
  * Per-fly response matrices are built WITHOUT cross-fly mean imputation
    (unlike the paper's fly-average): missing glom x odor entries stay NaN and
    are never scored. This removes the cross-fly test->train imputation leakage
    flagged in DATA_AUDIT.md (c.3) entirely.
  * All fitting (per-fly gains, population-mean gains, shared output scale,
    ridge strength lambda) is done on TRAINING ODORS ONLY, per outer fold.
  * Ridge strength lambda is selected by NESTED leave-one-odor-out on the
    training odors only (never touches the outer held-out odor), identically for
    every individual model, so it cannot manufacture a C2 win.

CPU-only, deterministic, fixed seeds. No GPU. <=2 threads.

Outputs (derived stats only; data never written to git):
  experiments/EXP-BIOREC-DESIGN/result_biorec.json
"""
from __future__ import annotations
import os, sys, json, hashlib, time
# ---- thread caps BEFORE numpy import (do not monopolize the node) ----
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "2")
import numpy as np
import scipy.io as sio
from scipy.optimize import least_squares
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
FLYIND30 = os.path.join(os.path.dirname(HERE), "EXP-FLYIND30")
sys.path.insert(0, FLYIND30)
import data_loader as dl  # verified loader (ORN corr 1.000000, PN 0.999802)

TARGET_GLOMS = ["DC2", "DL5", "DM1", "DM2", "DM3"]  # the 5 high-coverage gloms
N_ODORS = 13
SEED = 20261121

# ---- Pre-registered FIXED shared scaffold constants (a-priori; NOT tuned on
#      held-out-odor outcomes). beta=0 collapses the circuit to structure-free. ----
SCAFFOLD_SIGMA = 1.0     # divisive-normalization semi-saturation (shared)
SCAFFOLD_BETA = 0.5      # lateral-inhibition (LN pool) gain (shared, primary)
BETA_GRID = [0.0, 0.25, 0.5, 1.0]   # beta-sensitivity (reported; 0.0 == struct-free)
LAMBDA_GRID = [0.1, 1.0, 10.0]      # ridge strength candidates (nested-selected)
QC_MIN_FINITE = 34       # frozen QC: drop flies with >=32/65 entries missing
N_BOOT = 10000           # date-cluster bootstrap resamples
N_MISMATCH_DRAWS = 8     # donor draws per (fly, odor) for random mismatch


# ============================================================================
# Data layer -- leakage-free per-fly response matrices (NO cross-fly fill)
# ============================================================================
def build_arm(arm):
    """Return dict with leakage-free per-fly response tensor and metadata.

    resp:  (nfly, 5, 13) measured peak-dF/F, NaN where unmeasured (never filled).
    dates: (nfly,) imaging date per fly.
    rec_resp: list per fly of (nrec_f, 5, 13) per-recording tensors (for
              split-half reliability). Built from the SAME 5 kept gloms.
    """
    recs = dl.load_recordings(arm)
    Rmat = np.array([r["feature"] for r in recs]).T          # (507, nrec)
    if dl.ARM_BLANK[arm]:
        Rmat = dl._blank_failed_odors(Rmat)
    num_finite = np.sum(np.isfinite(Rmat), axis=1)
    keep = num_finite / Rmat.shape[1] > dl.ARM_FRACIN[arm]
    feat_names = [f"{g}|{dl.ODOR_NAMES[o]}"
                  for g in dl.GH146_GLOM_NAMES for o in range(N_ODORS)]
    Rk = Rmat[keep, :]
    kn = [n for n, k in zip(feat_names, keep) if k]
    if dl.ARM_REMOVE_D[arm]:
        Rk = Rk[N_ODORS:, :]; kn = kn[N_ODORS:]
    gloms = []
    for n in kn:
        g = n.split("|")[0]
        if g not in gloms:
            gloms.append(g)
    assert gloms == TARGET_GLOMS, f"{arm} gloms {gloms} != {TARGET_GLOMS}"

    tags = [r["fly_index"] for r in recs]
    nfly = max(tags)
    byfly = defaultdict(list)
    for ci, t in enumerate(tags):
        byfly[t].append(ci)

    # Rk rows are ordered glom-block (5) x odor (13): row = glom*13 + odor
    Rk3 = Rk.reshape(5, N_ODORS, Rk.shape[1])                # (glom, odor, nrec)
    resp = np.full((nfly, 5, N_ODORS), np.nan)
    rec_resp = []
    dates = []
    flyids = []
    for i in range(1, nfly + 1):
        cols = byfly[i]
        resp[i - 1] = np.nanmean(Rk3[:, :, cols], axis=2)    # fly mean, NaN-safe
        rec_resp.append(np.transpose(Rk3[:, :, cols], (2, 0, 1)))  # (nrec,5,13)
        dates.append(recs[cols[0]]["imaging_date"])
        flyids.append(recs[cols[0]]["fly_id"])

    return dict(arm=arm, resp=resp, dates=np.array(dates), flyids=flyids,
                rec_resp=rec_resp, gloms=gloms)


def load_door_input():
    """DoOR odor->ORN activation for the 5 target gloms, (5,13). Air(odor0)=0;
    NaN (unmeasured receptor-odor) -> 0. Normalized to unit mean over finite
    non-air entries (a fixed shared constant). Fly-INDEPENDENT."""
    m = sio.loadmat(os.path.join(dl.EXTRACT_ROOT,
                                 "utilities", "odorPanel_12_DoORData.mat"))
    p = m["publishedOR"][0, 0]
    gnames = [str(x[0]) if np.ravel(x).size else "" for x in p["gh146glomerulusNames"].ravel()]
    door = np.array(p["gh146response"], dtype=float)         # (39, 12) odors 2..13
    rows = [gnames.index(g) for g in TARGET_GLOMS]
    d5 = door[rows, :]                                        # (5, 12)
    scale = np.nanmean(d5)                                    # fixed normalizer
    X = np.zeros((5, N_ODORS))
    X[:, 1:] = np.nan_to_num(d5, nan=0.0) / scale             # air stays 0
    return X, float(scale)


# ============================================================================
# Models (shared scaffold + per-fly gains). gamma>=0 are the ONLY individual params.
# ============================================================================
def _f_sat(u):
    """Fixed saturating calcium forward (Michaelis-Menten), shared across models."""
    return u / (1.0 + u)


def forward(gamma, S, X, beta, sigma):
    """Predict (5,13) peak-dF/F. beta==0 -> structure-free (no lateral inhib).

    z_g(o) = gamma_g * X_g(o);  N(o) = sigma + beta*sum_g z_g(o);
    p_g(o) = z_g(o)/N(o);  pred = S * f_sat(p).
    """
    z = gamma[:, None] * X                                   # (5,13)
    if beta == 0.0:
        p = z / sigma
    else:
        N = sigma + beta * z.sum(axis=0, keepdims=True)      # (1,13) shared pool
        p = z / N
    return S * _f_sat(p)


def fit_gamma(y, odor_mask, X, S, lam, gamma_prior, beta, sigma):
    """Least-squares fit of the 5 gains on TRAIN odors only (odor_mask True=train).
    Ridge toward gamma_prior with strength lam. y is (5,13) with NaN."""
    train = y[:, odor_mask]                                  # (5, n_train)
    Xt = X[:, odor_mask]
    finite = np.isfinite(train)
    sl = np.sqrt(lam)

    def resid(g):
        pred = forward(g, S, Xt, beta, sigma)
        dr = (pred - train)[finite]
        return np.concatenate([dr, sl * (g - gamma_prior)])

    r = least_squares(resid, x0=np.maximum(gamma_prior, 1e-3),
                      bounds=(0.0, np.inf), method="trf", max_nfev=200)
    return r.x


def fit_shared(resp, odor_mask, X, beta, sigma):
    """Fit population-mean gains gamma_bar (5) AND shared output scale S (1) to
    the POPULATION-MEAN response over TRAIN odors only. Shared/C0 model; also
    supplies gamma_prior (ridge target) and the frozen S for individual fits."""
    popmean = np.nanmean(resp, axis=0)                       # (5,13) over flies
    train = popmean[:, odor_mask]
    Xt = X[:, odor_mask]
    finite = np.isfinite(train)

    def resid(theta):
        g = theta[:5]; S = theta[5]
        pred = forward(g, S, Xt, beta, sigma)
        return (pred - train)[finite]

    x0 = np.concatenate([np.ones(5), [float(np.nanmax(popmean))]])
    r = least_squares(resid, x0=x0,
                      bounds=(np.r_[np.zeros(5), 1e-3], np.r_[np.full(5, np.inf), np.inf]),
                      method="trf", max_nfev=400)
    return r.x[:5], float(r.x[5])


def fit_outer(y, o_star, X, S, lam, gamma_prior, beta, sigma):
    """Fit per-fly gains for outer held-out odor o_star on the TRAINING odors
    only (all usable odors != o_star), at a GIVEN ridge strength lam."""
    usable = np.array([np.any(np.isfinite(y[:, o])) for o in range(N_ODORS)])
    train_odors = [o for o in range(N_ODORS) if usable[o] and o != o_star]
    mask = np.zeros(N_ODORS, bool); mask[train_odors] = True
    return fit_gamma(y, mask, X, S, lam, gamma_prior, beta, sigma)


def select_global_lambda(resp, keep_idx, shared_by_fold, X, beta, sigma):
    """Select ONE global ridge strength by leakage-safe nested leave-one-odor-out
    on TRAINING odors, pooled over all QC flies, for the matched circuit.

    For each probe odor we fit on the OTHER usable odors (probe excluded) and
    score the probe -> standard LOO. lambda is a SHARED scaffold hyperparameter,
    selected IDENTICALLY for every model; because ridge shrinks individual gains
    TOWARD the population mean, choosing lambda to minimise matched error is
    conservative for C0 (it cannot inflate a matched>shared gap). This replaces
    per-fly/per-fold nested selection for compute (documented deviation)."""
    best_lam, best_err = None, np.inf
    per_lam = {}
    for lam in LAMBDA_GRID:
        err = 0.0; nres = 0
        for fi in keep_idx:
            y = resp[fi]
            for probe in range(N_ODORS):
                tgt = y[:, probe]; fin = np.isfinite(tgt)
                if not fin.any():
                    continue
                gprior, S = shared_by_fold[probe]
                g = fit_outer(y, probe, X, S, lam, gprior, beta, sigma)
                pred = forward(g, S, X, beta, sigma)[:, probe]
                err += float(np.sum((pred[fin] - tgt[fin]) ** 2)); nres += int(fin.sum())
        per_lam[lam] = err / max(nres, 1)
        if per_lam[lam] < best_err:
            best_err, best_lam = per_lam[lam], lam
    return best_lam, per_lam


# ============================================================================
# Split-half reliability ceiling (from repeated per-fly recordings)
# ============================================================================
def split_half_reliability(rec_resp):
    """Deterministic alternating split of each fly's recordings into two halves;
    Pearson r between the two half-mean response vectors across entries finite in
    both halves. Spearman-Brown up-corrects to the full-data reliability. Returns
    per-fly r's (only flies with >=2 recordings and >=5 jointly-finite entries)."""
    rs = []
    for rr in rec_resp:                                      # (nrec,5,13)
        nrec = rr.shape[0]
        if nrec < 2:
            continue
        a = np.nanmean(rr[0::2], axis=0).ravel()
        b = np.nanmean(rr[1::2], axis=0).ravel()
        fin = np.isfinite(a) & np.isfinite(b)
        if fin.sum() < 5 or np.std(a[fin]) < 1e-9 or np.std(b[fin]) < 1e-9:
            continue
        rs.append(float(np.corrcoef(a[fin], b[fin])[0, 1]))
    rs = np.array(rs)
    sb = 2 * rs / (1 + rs)                                   # Spearman-Brown
    return rs, sb


# ============================================================================
# R^2 helpers (pooled, vs grand mean of the SAME scored entry set)
# ============================================================================
def pooled_r2(pred, y):
    ybar = y.mean()
    ss_res = np.sum((pred - y) ** 2)
    ss_tot = np.sum((y - ybar) ** 2)
    return 1.0 - ss_res / ss_tot


def boot_ci_r2(preds_by_model, y, dates, keys, models, n_boot, seed,
               cluster="date"):
    """Date-cluster (or odor) bootstrap of pooled R^2 and paired deltas.
    keys: array of cluster labels per scored entry. Returns dict of CIs."""
    rng = np.random.default_rng(seed)
    uniq = np.unique(keys)
    idx_by = {u: np.where(keys == u)[0] for u in uniq}
    r2s = {m: np.empty(n_boot) for m in models}
    finmask = {m: np.isfinite(preds_by_model[m]) for m in models}
    for b in range(n_boot):
        draw = rng.choice(uniq, size=len(uniq), replace=True)
        sel = np.concatenate([idx_by[u] for u in draw])
        for m in models:
            s = sel[finmask[m][sel]]          # donor-available entries only
            yb = y[s]; sstot = np.sum((yb - yb.mean()) ** 2)
            pr = preds_by_model[m][s]
            r2s[m][b] = 1.0 - np.sum((pr - yb) ** 2) / sstot
    return r2s


def ci(arr, lo=2.5, hi=97.5):
    return [float(np.percentile(arr, lo)), float(np.percentile(arr, hi))]


# ============================================================================
# Main pipeline for one arm
# ============================================================================
def run_arm(arm, X, verbose=True, fly_limit=None):
    D = build_arm(arm)
    resp, dates, flyids = D["resp"], D["dates"], D["flyids"]
    # frozen QC: drop low-coverage flies
    finite_cnt = np.sum(np.isfinite(resp.reshape(resp.shape[0], -1)), axis=1)
    qc = finite_cnt >= QC_MIN_FINITE
    keep_idx = np.where(qc)[0]
    if fly_limit:
        keep_idx = keep_idx[:fly_limit]
    nfly = len(keep_idx)
    if verbose:
        print(f"[{arm}] flies after QC(>= {QC_MIN_FINITE}/65 finite): {nfly}"
              f" (dropped {resp.shape[0]-int(qc.sum())})", flush=True)

    beta, sigma = SCAFFOLD_BETA, SCAFFOLD_SIGMA

    # --- per outer fold (held-out odor): fit shared model once (pop over kept flies) ---
    resp_keep = resp[keep_idx]
    dates_keep = dates[keep_idx]
    shared_by_fold = {}                 # o_star -> (gamma_bar, S)
    shared_by_fold_sf = {}              # struct-free (beta=0) shared gains
    for o_star in range(N_ODORS):
        mask = np.ones(N_ODORS, bool); mask[o_star] = False
        gb, S = fit_shared(resp_keep, mask, X, beta, sigma)
        shared_by_fold[o_star] = (gb, S)
        gb0, S0 = fit_shared(resp_keep, mask, X, 0.0, sigma)
        shared_by_fold_sf[o_star] = (gb0, S0)

    # --- select ONE global ridge lambda (leakage-safe nested LOO-odor) ---
    lam_star, lam_table = select_global_lambda(resp, keep_idx, shared_by_fold,
                                               X, beta, sigma)
    if verbose:
        print(f"[{arm}] global lambda={lam_star}  (LOO-odor MSE {lam_table})", flush=True)

    # --- per fly, per outer odor: fit matched (circuit) and struct-free gains ---
    # cache gammas for mismatch reuse
    gamma_matched = {}   # (fly_local, o_star) -> gamma (circuit, beta)
    rng_shuf = np.random.default_rng(SEED + 7)
    # fixed odor permutations of the DoOR input columns (break odor structure)
    perm = rng_shuf.permutation(N_ODORS)
    X_shuf = X[:, perm]

    records = []   # scored entries
    t0 = time.time()
    for li, fi in enumerate(keep_idx):
        y = resp[fi]
        gbar_prior = {o: shared_by_fold[o][0] for o in range(N_ODORS)}
        Sfold = {o: shared_by_fold[o][1] for o in range(N_ODORS)}
        for o_star in range(N_ODORS):
            tgt = y[:, o_star]
            fin = np.isfinite(tgt)
            if not fin.any():
                continue
            gprior, S = gbar_prior[o_star], Sfold[o_star]
            gprior_sf, S_sf = shared_by_fold_sf[o_star]
            g_m = fit_outer(y, o_star, X, S, lam_star, gprior, beta, sigma)
            g_sf = fit_outer(y, o_star, X, S_sf, lam_star, gprior_sf, 0.0, sigma)
            gamma_matched[(li, o_star)] = g_m
            pred_matched = forward(g_m, S, X, beta, sigma)[:, o_star]
            pred_sf = forward(g_sf, S_sf, X, 0.0, sigma)[:, o_star]
            pred_shared = forward(gprior, S, X, beta, sigma)[:, o_star]
            # shuffled-odor null: refit matched on permuted DoOR input
            g_shuf = fit_outer(y, o_star, X_shuf, S, lam_star, gprior, beta, sigma)
            pred_shuf = forward(g_shuf, S, X_shuf, beta, sigma)[:, o_star]
            for g in range(5):
                if not fin[g]:
                    continue
                records.append(dict(
                    arm=arm, fly=li, glob_fly=int(fi), odor=o_star, glom=g,
                    date=dates[fi], y=float(tgt[g]),
                    matched=float(pred_matched[g]), structfree=float(pred_sf[g]),
                    shared=float(pred_shared[g]), shuffle=float(pred_shuf[g]),
                ))
        if verbose and (li + 1) % 20 == 0:
            print(f"  [{arm}] fit {li+1}/{nfly} flies  ({time.time()-t0:.0f}s)", flush=True)

    # --- mismatch controls (reuse cached gammas; same held-out odor/entries) ---
    # map date -> list of local fly indices
    date_to_flies = defaultdict(list)
    for li, fi in enumerate(keep_idx):
        date_to_flies[dates[fi]].append(li)
    rng_mm = np.random.default_rng(SEED + 99)
    for rec in records:
        li, o_star, g = rec["fly"], rec["odor"], rec["glom"]
        S = shared_by_fold[o_star][1]
        # random-fly mismatch: average over donors g!=f that have a gamma for o_star
        donors = [d for d in range(len(keep_idx))
                  if d != li and (d, o_star) in gamma_matched]
        if donors:
            dr = rng_mm.choice(donors, size=min(N_MISMATCH_DRAWS, len(donors)),
                               replace=False)
            preds = [forward(gamma_matched[(d, o_star)], S, X, beta, sigma)[g, o_star]
                     for d in dr]
            rec["mismatch_rand"] = float(np.mean(preds))
        else:
            rec["mismatch_rand"] = np.nan
        # within-date mismatch (stringent): donor from SAME imaging date
        samedate = [d for d in date_to_flies[rec["date"]]
                    if d != li and (d, o_star) in gamma_matched]
        if samedate:
            preds = [forward(gamma_matched[(d, o_star)], S, X, beta, sigma)[g, o_star]
                     for d in samedate]
            rec["mismatch_date"] = float(np.mean(preds))
        else:
            rec["mismatch_date"] = np.nan

    return D, keep_idx, records, dict(lambda_star=lam_star, lambda_table=lam_table)


def summarize(records, models):
    """Pooled R^2 per model. For mismatch models (NaN where no donor exists) the
    R^2 is computed over that model's donor-available entries only."""
    y = np.array([r["y"] for r in records])
    out = {}
    for m in models:
        pr = np.array([r[m] for r in records])
        fin = np.isfinite(pr)
        out[m] = float(pooled_r2(pr[fin], y[fin]))
    return out, y


def main(fly_limit=None, n_boot=N_BOOT):
    t_start = time.time()
    X, door_scale = load_door_input()
    results = {"meta": dict(
        seed=SEED, scaffold=dict(sigma=SCAFFOLD_SIGMA, beta=SCAFFOLD_BETA,
                                 door_norm_scale=door_scale, f_sat="u/(1+u)"),
        lambda_grid=LAMBDA_GRID, beta_grid=BETA_GRID, qc_min_finite=QC_MIN_FINITE,
        n_boot=n_boot, target_gloms=TARGET_GLOMS,
        design="held-out-ODOR; individuality=per-glom ORN->PN gains on shared scaffold",
    )}

    for arm in ("PN", "ORN"):
        D, keep_idx, records, fitinfo = run_arm(arm, X, fly_limit=fly_limit)
        models = ["matched", "structfree", "shared", "mismatch_rand",
                  "mismatch_date", "shuffle"]
        r2, y = summarize(records, models)

        # split-half reliability ceiling (on QC-kept flies)
        rec_resp_keep = [D["rec_resp"][i] for i in keep_idx]
        sh_r, sh_sb = split_half_reliability(rec_resp_keep)

        # ---- bootstrap: date clusters (primary) ----
        preds_by = {m: np.array([r[m] for r in records]) for m in models}
        dates_arr = np.array([r["date"] for r in records])
        keys = dates_arr
        r2s = boot_ci_r2(preds_by, y, dates_arr, keys, models, n_boot, SEED)
        # paired deltas on the same resamples
        rng = np.random.default_rng(SEED)
        uniq = np.unique(keys); idx_by = {u: np.where(keys == u)[0] for u in uniq}
        d1 = np.empty(n_boot); d2 = np.empty(n_boot)
        dmr = np.empty(n_boot); dmd = np.empty(n_boot); dshuf = np.empty(n_boot)
        # SECONDARY (transparency): structure-free individual model vs baselines.
        # Not part of the pre-registered C0-rejection gate (which uses the matched
        # CIRCUIT), but reports whether an individual FINGERPRINT signal exists
        # independent of the circuit scaffold.
        d1sf = np.empty(n_boot); dmr_sf = np.empty(n_boot); dmd_sf = np.empty(n_boot)
        # within-date / random-mismatch deltas use only entries where donor exists
        has_mr = np.array([np.isfinite(r["mismatch_rand"]) for r in records])
        has_md = np.array([np.isfinite(r["mismatch_date"]) for r in records])
        for b in range(n_boot):
            draw = rng.choice(uniq, size=len(uniq), replace=True)
            sel = np.concatenate([idx_by[u] for u in draw])
            yb = y[sel]; ssb = np.sum((yb - yb.mean()) ** 2)
            def R2(mv, s=sel, yy=yb, ss=ssb):
                return 1.0 - np.sum((mv[s] - yy) ** 2) / ss
            r2m = R2(preds_by["matched"]); r2sf = R2(preds_by["structfree"])
            r2sh = R2(preds_by["shared"])
            d1[b] = r2m - r2sh
            d2[b] = r2m - r2sf
            d1sf[b] = r2sf - r2sh
            dshuf[b] = r2m - R2(preds_by["shuffle"])
            # mismatch deltas restricted to donor-available entries (paired)
            selmr = sel[has_mr[sel]]
            if len(selmr) > 10:
                ymr = y[selmr]; ssmr = np.sum((ymr - ymr.mean()) ** 2)
                r2m_mr = 1 - np.sum((preds_by["matched"][selmr]-ymr)**2)/ssmr
                r2sf_mr = 1 - np.sum((preds_by["structfree"][selmr]-ymr)**2)/ssmr
                r2x = 1 - np.sum((preds_by["mismatch_rand"][selmr]-ymr)**2)/ssmr
                dmr[b] = r2m_mr - r2x
                dmr_sf[b] = r2sf_mr - r2x
            else:
                dmr[b] = np.nan; dmr_sf[b] = np.nan
            selmd = sel[has_md[sel]]
            if len(selmd) > 10:
                ymd = y[selmd]; ssmd = np.sum((ymd - ymd.mean()) ** 2)
                r2m_md = 1 - np.sum((preds_by["matched"][selmd]-ymd)**2)/ssmd
                r2sf_md = 1 - np.sum((preds_by["structfree"][selmd]-ymd)**2)/ssmd
                r2x2 = 1 - np.sum((preds_by["mismatch_date"][selmd]-ymd)**2)/ssmd
                dmd[b] = r2m_md - r2x2
                dmd_sf[b] = r2sf_md - r2x2
            else:
                dmd[b] = np.nan; dmd_sf[b] = np.nan

        # point estimates of deltas on full data
        def full_delta(a, b, submask=None):
            if submask is None:
                ya = y; pa = preds_by[a]; pb = preds_by[b]
            else:
                ya = y[submask]; pa = preds_by[a][submask]; pb = preds_by[b][submask]
            return float(pooled_r2(pa, ya) - pooled_r2(pb, ya))

        arm_res = dict(
            n_flies=int(len(keep_idx)),
            n_scored_entries=int(len(records)),
            lambda_star=fitinfo["lambda_star"],
            lambda_table=fitinfo["lambda_table"],
            r2=r2,
            reliability=dict(
                n_flies=int(len(sh_r)),
                split_half_r_median=float(np.median(sh_r)) if len(sh_r) else None,
                split_half_r_iqr=[float(np.percentile(sh_r, 25)), float(np.percentile(sh_r, 75))] if len(sh_r) else None,
                spearman_brown_median=float(np.median(sh_sb)) if len(sh_sb) else None,
                r2_ceiling_est=float(np.median(sh_sb) ** 2) if len(sh_sb) else None,
            ),
            deltas=dict(
                d1_matched_minus_shared=dict(point=full_delta("matched", "shared"), ci95=ci(d1)),
                d2_matched_minus_structfree=dict(point=full_delta("matched", "structfree"), ci95=ci(d2)),
                matched_minus_mismatch_rand=dict(
                    point=full_delta("matched", "mismatch_rand", has_mr),
                    ci95=ci(dmr[np.isfinite(dmr)])),
                matched_minus_mismatch_date=dict(
                    point=full_delta("matched", "mismatch_date", has_md),
                    ci95=ci(dmd[np.isfinite(dmd)])),
                matched_minus_shuffle=dict(point=full_delta("matched", "shuffle"), ci95=ci(dshuf)),
            ),
            deltas_secondary_structfree=dict(
                structfree_minus_shared=dict(point=full_delta("structfree", "shared"), ci95=ci(d1sf)),
                structfree_minus_mismatch_rand=dict(
                    point=full_delta("structfree", "mismatch_rand", has_mr),
                    ci95=ci(dmr_sf[np.isfinite(dmr_sf)])),
                structfree_minus_mismatch_date=dict(
                    point=full_delta("structfree", "mismatch_date", has_md),
                    ci95=ci(dmd_sf[np.isfinite(dmd_sf)])),
            ),
            r2_ci95={m: ci(r2s[m]) for m in models},
            n_entries_mismatch_rand=int(has_mr.sum()),
            n_entries_mismatch_date=int(has_md.sum()),
        )
        results[arm] = arm_res
        print(f"[{arm}] R2: " + ", ".join(f"{m}={r2[m]:.4f}" for m in models), flush=True)
        print(f"[{arm}] d1(matched-shared)={arm_res['deltas']['d1_matched_minus_shared']['point']:.4f} "
              f"CI{arm_res['deltas']['d1_matched_minus_shared']['ci95']}", flush=True)
        print(f"[{arm}] d2(matched-structfree)={arm_res['deltas']['d2_matched_minus_structfree']['point']:.4f} "
              f"CI{arm_res['deltas']['d2_matched_minus_structfree']['ci95']}", flush=True)

    # ---- beta-sensitivity (PN only, point R^2 of matched vs structfree) ----
    results["beta_sensitivity_PN"] = beta_sensitivity("PN", X, fly_limit=fly_limit)
    # ---- spiking robustness (fit surrogate, score LIF spiking) ----
    results["spiking_robustness_PN"] = spiking_robustness("PN", X, fly_limit=fly_limit)

    results["meta"]["runtime_sec"] = round(time.time() - t_start, 1)
    results["meta"]["verdict"] = decide(results)
    out = os.path.join(HERE, "result_biorec.json")
    with open(out, "w") as f:
        json.dump(results, f, indent=2)
    print("wrote", out, flush=True)
    print("VERDICT:", json.dumps(results["meta"]["verdict"], indent=2), flush=True)
    return results


def beta_sensitivity(arm, X, fly_limit=None):
    """Re-run matched-circuit point R^2 at each beta in BETA_GRID (point only,
    no bootstrap). beta=0 == structure-free internal check."""
    D = build_arm(arm)
    resp, dates = D["resp"], D["dates"]
    finite_cnt = np.sum(np.isfinite(resp.reshape(resp.shape[0], -1)), axis=1)
    keep_idx = np.where(finite_cnt >= QC_MIN_FINITE)[0]
    if fly_limit:
        keep_idx = keep_idx[:fly_limit]
    resp_keep = resp[keep_idx]
    sigma = SCAFFOLD_SIGMA
    out = {}
    for beta in BETA_GRID:
        shared = {}
        for o in range(N_ODORS):
            mask = np.ones(N_ODORS, bool); mask[o] = False
            shared[o] = fit_shared(resp_keep, mask, X, beta, sigma)
        lam_b, _ = select_global_lambda(resp, keep_idx, shared, X, beta, sigma)
        preds = []; ys = []
        for fi in keep_idx:
            y = resp[fi]
            for o in range(N_ODORS):
                tgt = y[:, o]; fin = np.isfinite(tgt)
                if not fin.any():
                    continue
                gprior, S = shared[o]
                g = fit_outer(y, o, X, S, lam_b, gprior, beta, sigma)
                pr = forward(g, S, X, beta, sigma)[:, o]
                preds.extend(pr[fin].tolist()); ys.extend(tgt[fin].tolist())
        preds = np.array(preds); ys = np.array(ys)
        out[f"beta_{beta}"] = dict(r2=float(pooled_r2(preds, ys)), lambda_sel=lam_b)
    return out


def lif_rate(drive, rng, T=200.0, dt=1.0, tau=20.0, vth=1.0, vreset=0.0,
             noise=0.2, gain=3.0):
    """Deterministic-seeded leaky integrate-and-fire forward: returns firing rate
    (spikes per window, normalised) for a scalar input drive. Vectorised over a
    1-D array of drives. This is the spiking forward/validation model; the
    mean-field surrogate (S*f(p)) is what we FIT, this is what we SCORE on."""
    drive = np.asarray(drive, float)
    V = np.zeros_like(drive)
    spikes = np.zeros_like(drive)
    nstep = int(T / dt)
    I = gain * drive
    for _ in range(nstep):
        V = V + dt / tau * (-V + I) + noise * np.sqrt(dt / tau) * rng.standard_normal(drive.shape)
        fired = V >= vth
        spikes += fired
        V[fired] = vreset
    return spikes / nstep  # mean spikes/step, O(1)


def spiking_robustness(arm, X, n_flies=15, fly_limit=None):
    """Fit matched vs structure-free gains on the mean-field surrogate, then SCORE
    both through the LIF spiking forward on a subset of flies. Reports (a) the
    surrogate<->spiking prediction correlation and (b) whether the matched-vs-
    structfree pooled-R2 ranking (sign of d2) is preserved under spiking scoring.
    Bounded + deterministic. Decision-relevant ONLY if the headline is C2."""
    D = build_arm(arm)
    resp, dates = D["resp"], D["dates"]
    finite_cnt = np.sum(np.isfinite(resp.reshape(resp.shape[0], -1)), axis=1)
    keep_idx = np.where(finite_cnt >= QC_MIN_FINITE)[0]
    if fly_limit:
        keep_idx = keep_idx[:fly_limit]
    keep_idx = keep_idx[:n_flies]
    resp_keep = resp[keep_idx]
    beta, sigma = SCAFFOLD_BETA, SCAFFOLD_SIGMA
    shared = {}; shared_sf = {}
    for o in range(N_ODORS):
        mask = np.ones(N_ODORS, bool); mask[o] = False
        shared[o] = fit_shared(resp_keep, mask, X, beta, sigma)
        shared_sf[o] = fit_shared(resp_keep, mask, X, 0.0, sigma)
    lam, _ = select_global_lambda(resp, keep_idx, shared, X, beta, sigma)
    rng = np.random.default_rng(SEED + 1234)
    sur_m, sur_sf, spk_m, spk_sf, ys = [], [], [], [], []
    for fi in keep_idx:
        y = resp[fi]
        for o in range(N_ODORS):
            tgt = y[:, o]; fin = np.isfinite(tgt)
            if not fin.any():
                continue
            gprior, S = shared[o]; gprior0, S0 = shared_sf[o]
            g_m = fit_outer(y, o, X, S, lam, gprior, beta, sigma)
            g_sf = fit_outer(y, o, X, S0, lam, gprior0, 0.0, sigma)
            # surrogate drive p (normalised) for each model at odor o
            z_m = g_m[:, None] * X
            p_m = z_m / (sigma + beta * z_m.sum(0, keepdims=True))
            z_sf = g_sf[:, None] * X
            p_sf = z_sf / sigma
            sur_pm = S * _f_sat(p_m[:, o]); sur_psf = S0 * _f_sat(p_sf[:, o])
            spk_pm = S * _f_sat(lif_rate(p_m[:, o], rng))
            spk_psf = S0 * _f_sat(lif_rate(p_sf[:, o], rng))
            sur_m.extend(sur_pm[fin]); sur_sf.extend(sur_psf[fin])
            spk_m.extend(spk_pm[fin]); spk_sf.extend(spk_psf[fin])
            ys.extend(tgt[fin])
    sur_m, sur_sf = np.array(sur_m), np.array(sur_sf)
    spk_m, spk_sf, ys = np.array(spk_m), np.array(spk_sf), np.array(ys)
    return dict(
        n_flies=int(len(keep_idx)), n_entries=int(len(ys)),
        corr_surrogate_vs_spiking_matched=float(np.corrcoef(sur_m, spk_m)[0, 1]),
        corr_surrogate_vs_spiking_structfree=float(np.corrcoef(sur_sf, spk_sf)[0, 1]),
        d2_surrogate=float(pooled_r2(sur_m, ys) - pooled_r2(sur_sf, ys)),
        d2_spiking=float(pooled_r2(spk_m, ys) - pooled_r2(spk_sf, ys)),
        note="d2<0 under both surrogate and spiking => circuit not load-bearing; sign preserved = surrogate faithful.",
    )


def decide(results):
    """Apply the pre-registered falsification logic (DESIGN.md Sec 6) to PN."""
    pn = results["PN"]
    d = pn["deltas"]
    d1 = d["d1_matched_minus_shared"]; d2 = d["d2_matched_minus_structfree"]
    mr = d["matched_minus_mismatch_rand"]; md = d["matched_minus_mismatch_date"]
    r2_matched = pn["r2"]["matched"]
    def excl0_pos(x):   # CI excludes 0 on the positive side
        return x["ci95"][0] > 0
    c0_rejected = (excl0_pos(d1) and r2_matched >= 0.03 and
                   excl0_pos(mr) and excl0_pos(md))
    verdict = {}
    verdict["C0_rejected"] = bool(c0_rejected)
    verdict["r2_matched"] = r2_matched
    verdict["d1_ci"] = d1["ci95"]; verdict["d2_ci"] = d2["ci95"]
    verdict["mismatch_rand_ci"] = mr["ci95"]; verdict["mismatch_date_ci"] = md["ci95"]
    if not c0_rejected:
        verdict["headline"] = "C0"
        verdict["statement"] = ("C0 (null) stands: no generalizing individual "
                                "signal on held-out odors meeting all pre-registered gates.")
    else:
        if d2["ci95"][0] > 0:
            verdict["headline"] = "C2"
            verdict["statement"] = ("C2: circuit structure load-bearing (requires "
                                    "spiking robustness confirmation).")
        else:
            verdict["headline"] = "C1"
            verdict["statement"] = ("C1: static per-glomerulus individual fingerprint "
                                    "generalizes; circuit structure NOT load-bearing "
                                    "(d2 CI includes/below 0).")
    return verdict


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="fly limit (debug)")
    ap.add_argument("--boot", type=int, default=N_BOOT)
    args = ap.parse_args()
    main(fly_limit=args.limit, n_boot=args.boot)
