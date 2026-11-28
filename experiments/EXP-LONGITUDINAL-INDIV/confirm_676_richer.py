#!/usr/bin/env python
"""R2 RICHER-FINGERPRINT test (frozen prereg PREREG_RICHER.md). ONE disclosed test, route (i):
does a graded-amplitude + multi-HD-feature per-cell fingerprint lift the shape-beyond-PD individual-
identity effect over the SAME pre-committed floor that the shape-only confirmation (confirm_676.py,
freeze a071dc1) failed?

ONLY TWO THINGS DIFFER from confirm_676.py:
  (1) the fingerprint = PD-aligned GRADED tuning curve (amplitude RETAINED, mean-centered, NOT
      variance-normalized) concatenated with 6 HD-derived session-local scalar features, then every
      dimension z-scored across the cohort's present cell-sessions (label-free);
  (2) the similarity metric = negative standardized Euclidean distance (amplitude-sensitive), vs the
      confirmation's Pearson-on-shape (amplitude-blind).
EVERYTHING ELSE IS BYTE-IDENTICAL to confirm_676.py: 120 bins, sigma=1.5, vonMises-mu alignment,
+/-45deg PD-matched distractor band, reliability floor MVL>=0.2, cells in >=5 sessions, all ordered
earlier->later pairs, tie-fair top-1, within-band shuffled-identity null, bootstrap unit = global cell,
gate A (obs > null_mean + 5*null_SD), gate B (boot-CI-lower >= 1.5 * within-band chance). SAME floor,
not re-opened. HD-shuffle artifact control identical. Light CPU single-threaded. NO NEURON. Raw data
gitignored. CellReg = scoring label only (NEVER a feature; cross-session reliability excluded as leakage).
"""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1"); os.environ.setdefault("NUMEXPR_NUM_THREADS", "1")
import h5py, numpy as np, glob, json, sys
from collections import defaultdict

DATA = "${OBRI_DATA_DIR}/dandi/001676"
OUT = os.path.join(os.path.dirname(__file__), "artifacts676")
NB = 120
SMOOTH_SIGMA = 1.5
BAND = np.deg2rad(45)
ang = np.linspace(0, 2 * np.pi, NB, endpoint=False)
rng = np.random.default_rng(42)
NFEAT = 6  # MVL, peak-to-baseline, FWHM, circ-skew, secondary-peak-ratio, within-session split-half rel


# ---- identical tuning machinery (120 bins, sigma=1.5, vonMises mu) ----
def circ_smooth(tc):
    x = np.arange(NB)
    k = np.exp(-0.5 * (np.minimum(np.abs(x - NB // 2), NB - np.abs(x - NB // 2)) / SMOOTH_SIGMA) ** 2)
    k /= k.sum()
    return np.real(np.fft.ifft(np.fft.fft(tc) * np.fft.fft(np.roll(k, -NB // 2))))


def vonmises_mu(tc):
    w = tc - tc.min()
    if w.sum() <= 0:
        return 0.0
    return np.arctan2((w * np.sin(ang)).sum(), (w * np.cos(ang)).sum())


def mvl(tc):
    w = tc - tc.min()
    if w.sum() <= 0:
        return 0.0
    w = w / w.sum()
    return np.hypot((w * np.cos(ang)).sum(), (w * np.sin(ang)).sum())


def _bin_tuning(D_rows, bins, good):
    """mean dFF per HD bin for a set of cells; D_rows shape (T, ncell)."""
    ncell = D_rows.shape[1]
    TC = np.zeros((ncell, NB))
    for b in range(NB):
        m = good & (bins == b)
        if m.sum() > 0:
            TC[:, b] = D_rows[m].mean(0)
    return np.array([circ_smooth(TC[i]) for i in range(ncell)])


def session_tuning(fp, hd_shift=False):
    """Returns full-session smoothed tuning TC (ncell,NB), local_id, and per-cell within-session
    odd/even split-half tuning reliability SH (ncell,)."""
    f = h5py.File(fp, "r")
    dff = f["processing"]["ophys"]["DfOverF"]["ROI_dFF"]
    D = dff["data"][:]; Dt = dff["timestamps"][:]; roi_ids = dff["rois"][:]
    pseg_id = f["processing"]["ophys"]["ImageSegmentation"]["PlaneSegmentation"]["id"][:]
    hd = f["acquisition"]["head-direction"]; H = hd["data"][:]; Ht = hd["timestamps"][:]
    f.close()
    idx = np.clip(np.searchsorted(Ht, Dt), 0, len(Ht) - 1)
    hd_at = H[idx]
    if hd_shift:  # break dFF<->HD binding, preserve each signal's own temporal structure (identical to confirm_676)
        s = rng.integers(len(hd_at) // 4, 3 * len(hd_at) // 4)
        hd_at = np.roll(hd_at, s)
    good = ~np.isnan(hd_at)
    bins = np.clip(np.floor(hd_at / (2 * np.pi) * NB).astype(int), 0, NB - 1)
    TC = _bin_tuning(D, bins, good)
    # within-session split-half (odd/even timepoints) reliability per cell
    par = np.zeros(len(hd_at), bool); par[::2] = True
    TCo = _bin_tuning(D, bins, good & par)
    TCe = _bin_tuning(D, bins, good & ~par)
    SH = np.zeros(D.shape[1])
    for i in range(D.shape[1]):
        a, b = TCo[i], TCe[i]
        if a.std() > 0 and b.std() > 0:
            SH[i] = np.corrcoef(a, b)[0, 1]
    local_id = pseg_id[roi_ids]
    return TC, local_id, SH


# ---- RICHER fingerprint: graded aligned curve (amplitude retained) + 6 HD-derived scalar features ----
def curve_features(tc):
    """5 curve-derived HD features (the 6th, split-half reliability, is passed from session_tuning)."""
    m = vonmises_mu(tc)
    base = tc.min(); peak = tc.max()
    depth = peak - base
    f_mvl = mvl(tc)
    f_p2b = depth
    # FWHM: count of bins at/above half-max level (circular width proxy, in bins)
    half = base + 0.5 * depth
    f_fwhm = float((tc >= half).sum())
    # circular skewness proxy: weighted 2nd-harmonic sine moment about mu
    w = tc - base
    sw = w.sum()
    f_skew = float((w * np.sin(2 * (ang - m))).sum() / sw) if sw > 0 else 0.0
    # secondary-peak ratio: (2nd-highest local max - base) / (peak - base)
    left = np.roll(tc, 1); right = np.roll(tc, -1)
    locmax = np.where((tc >= left) & (tc >= right))[0]
    if len(locmax) >= 2 and depth > 0:
        vals = np.sort(tc[locmax])[::-1]
        f_sec = float((vals[1] - base) / depth)
    else:
        f_sec = 0.0
    return f_mvl, f_p2b, f_fwhm, f_skew, f_sec


def extract_cohort(files, creg, hd_shift=False):
    """Build richer fingerprint tensor FP (NG,NS,NB+NFEAT), PD (NG,NS), REL (NG,NS=MVL).
    Block A (first NB dims) = PD-aligned, mean-centered, NON-normalized graded curve (amplitude retained).
    Block B (last NFEAT dims) = the 6 HD-derived scalar features. Standardization is applied AFTER, over
    all present cell-sessions, in run_subject_cohort (one label-free transform)."""
    NGc, NSc = creg.shape
    FP = np.full((NGc, NSc, NB + NFEAT), np.nan)
    PD = np.full((NGc, NSc), np.nan)
    REL = np.full((NGc, NSc), np.nan)
    for j, fp in enumerate(files):
        TC, local_id, SH = session_tuning(fp, hd_shift=hd_shift)
        lid2row = {int(l): i for i, l in enumerate(local_id)}
        for g in range(NGc):
            L = creg[g, j]
            if L < 0 or int(L) not in lid2row:
                continue
            row = lid2row[int(L)]
            tc = TC[row]
            mu = vonmises_mu(tc)
            PD[g, j] = mu % (2 * np.pi)
            REL[g, j] = mvl(tc)
            shift = -int(round(mu / (2 * np.pi) * NB))
            a = np.roll(tc, shift)
            FP[g, j, :NB] = a - a.mean()              # graded, amplitude retained (NOT /std)
            fm, fp2, ffw, fsk, fse = curve_features(tc)
            FP[g, j, NB:] = [fm, fp2, ffw, fsk, fse, float(SH[row])]
    return FP, PD, REL


def standardize(FP):
    """Z-score each of the NB+NFEAT dimensions across all present (not-NaN) cell-sessions. Label-free."""
    flat = FP.reshape(-1, FP.shape[-1])
    present = ~np.isnan(flat[:, 0])
    mu = np.nanmean(flat[present], 0)
    sd = np.nanstd(flat[present], 0); sd[sd == 0] = 1.0
    return (FP - mu) / sd


def circdist(a, b):
    d = np.abs(a - b)
    return np.minimum(d, 2 * np.pi - d)


# ============================================================================================
#  score(): COPIED VERBATIM from confirm_676.py (freeze a071dc1). THE ONLY CHANGE is the single
#  similarity line marked [[RICHER METRIC]] (negative standardized Euclidean distance instead of
#  Pearson-on-shape dot/NB). Gates A/B, null, bootstrap, PD band, tie-fair top-1 are UNCHANGED.
# ============================================================================================
def score(FP, PD, REL, Kmin=5, rel_floor=0.2, nperm=2000):
    NGc, NSc, _ = FP.shape
    present = ~np.isnan(FP[:, :, 0])
    reliable = present & (REL >= rel_floor)
    cells = np.where(present.sum(1) >= Kmin)[0]
    pairs = [(e, l) for e in range(NSc) for l in range(NSc) if l > e]
    P = []
    for e, l in pairs:
        qc = np.array([g for g in cells if reliable[g, e] and reliable[g, l]])
        if len(qc) < 10:
            continue
        # [[RICHER METRIC]] negative standardized Euclidean distance; rows=query(later), cols=ref(earlier)
        diff = FP[qc, l][:, None, :] - FP[qc, e][None, :, :]
        S = -np.sqrt((diff * diff).sum(-1))
        pql = PD[qc, l]; pre = PD[qc, e]
        Bmask = circdist(pql[:, None], pre[None, :]) <= BAND
        np.fill_diagonal(Bmask, True)
        P.append((S, Bmask, qc))
    if not P:
        return None

    def tiefair_top1(S, Bmask, t):
        nq, nr = S.shape; eps = 1e-9
        tot = 0.0
        for i in range(nq):
            cand = Bmask[i].copy(); cand[t[i]] = True
            sims = np.where(cand, S[i], -np.inf)
            true = S[i, t[i]]; mx = sims.max()
            if true >= mx - eps:
                tot += 1.0 / int((sims >= mx - eps).sum())
        return tot / nq

    obs = np.mean([tiefair_top1(S, B, np.arange(S.shape[0])) for S, B, _q in P])
    chances = []
    for S, B, _q in P:
        cc = B.sum(1).astype(float)
        chances.append(np.mean(1.0 / cc))
    chance = float(np.mean(chances))
    null = np.empty(nperm)
    for p in range(nperm):
        null[p] = np.mean([tiefair_top1(S, B, rng.permutation(S.shape[0])) for S, B, _q in P])
    cellcredit = {}
    for (S, B, qc) in P:
        nq = S.shape[0]
        for i in range(nq):
            cand = B[i]; sims = np.where(cand, S[i], -np.inf)
            true = S[i, i]; mx = sims.max(); eps = 1e-9
            cr = (1.0 / int((sims >= mx - eps).sum())) if true >= mx - eps else 0.0
            cellcredit.setdefault(int(qc[i]), []).append(cr)
    cm = np.array([np.mean(v) for v in cellcredit.values()])
    boot = np.array([cm[rng.integers(0, len(cm), len(cm))].mean() for _ in range(2000)])
    ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    nmean, nsd = float(null.mean()), float(null.std())
    gateA = obs > nmean + 5 * nsd
    gateB = ci[0] >= 1.5 * chance
    return {"n_pairs": len(P), "mean_cand_per_query": round(float(np.mean([B.sum(1).mean() for _, B, _q in P])), 1),
            "obs_top1": round(float(obs), 4), "within_band_chance": round(chance, 4),
            "fold_vs_chance": round(float(obs / chance), 2),
            "null_mean": round(nmean, 4), "null_sd": round(nsd, 4),
            "z_vs_null": round(float((obs - nmean) / nsd), 2) if nsd > 0 else None,
            "boot_ci95": [round(ci[0], 4), round(ci[1], 4)],
            "floorA_z5": bool(gateA), "floorB_15x_chance": bool(gateB),
            "floor_1.5x_chance_value": round(1.5 * chance, 4), "passes_floor": bool(gateA and gateB)}


def get_cohorts():
    files = sorted(glob.glob(os.path.join(DATA, "*.nwb")))
    by_sub = defaultdict(list)
    for fp in files:
        by_sub[os.path.basename(fp).split("_")[0]].append(fp)
    return by_sub


def run_subject_cohort(label, files):
    groups = defaultdict(list)
    for fp in files:
        f = h5py.File(fp, "r"); s = tuple(f["scratch"]["Cell registration"].shape); f.close()
        groups[s].append(fp)
    results = {}
    for shape, gfiles in sorted(groups.items(), key=lambda x: -x[0][1]):
        if shape[1] < 8:
            continue
        gfiles = sorted(gfiles)
        f = h5py.File(gfiles[0], "r"); creg = f["scratch"]["Cell registration"][:]; f.close()
        if creg.shape != shape:
            creg = creg[:, :shape[1]]
        tag = f"{label}_creg{shape[0]}x{shape[1]}"
        FP, PD, REL = extract_cohort(gfiles, creg, hd_shift=False)
        FP = standardize(FP)
        norm = score(FP, PD, REL)                          # primary: rel_floor 0.2, nperm 2000
        FPh, PDh, RELh = extract_cohort(gfiles, creg, hd_shift=True)
        FPh = standardize(FPh)
        shuf = score(FPh, PDh, RELh)                        # shuffle at rel_floor 0.2 (usually None)
        base0 = score(FP, PD, REL, rel_floor=0.0, nperm=500)
        shuf0 = score(FPh, PDh, RELh, rel_floor=0.0, nperm=500)
        n_rel_norm = int(((REL >= 0.2) & ~np.isnan(REL)).sum())
        n_rel_shuf = int(((RELh >= 0.2) & ~np.isnan(RELh)).sum())
        artifact = {"n_reliable_cellsessions_normal": n_rel_norm, "n_reliable_cellsessions_hdshuffle": n_rel_shuf,
                    "relfloor0_normal_top1": base0["obs_top1"] if base0 else None,
                    "relfloor0_normal_chance": base0["within_band_chance"] if base0 else None,
                    "relfloor0_normal_fold": base0["fold_vs_chance"] if base0 else None,
                    "relfloor0_hdshuffle_top1": shuf0["obs_top1"] if shuf0 else None,
                    "relfloor0_hdshuffle_chance": shuf0["within_band_chance"] if shuf0 else None,
                    "relfloor0_hdshuffle_fold": shuf0["fold_vs_chance"] if shuf0 else None}
        results[tag] = {"n_sessions": shape[1], "n_global": shape[0], "normal": norm,
                        "hd_shuffle_relfloor02": shuf, "artifact_control": artifact}
        print(tag, "normal top1:", norm["obs_top1"] if norm else None,
              "fold:", norm["fold_vs_chance"] if norm else None,
              "z:", norm["z_vs_null"] if norm else None,
              "CI:", norm["boot_ci95"] if norm else None,
              "floor1.5x:", norm["floor_1.5x_chance_value"] if norm else None,
              "PASS:", norm["passes_floor"] if norm else None,
              "| relfloor0 normal fold=%s shuffle fold=%s" % (
                  artifact["relfloor0_normal_fold"], artifact["relfloor0_hdshuffle_fold"]), flush=True)
    return results


if __name__ == "__main__":
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["sub-A0642", "sub-A0670"]
    by_sub = get_cohorts()
    allres = {"test": "RICHER fingerprint (graded amplitude + 6 HD features), route (i)",
              "prereg": "PREREG_RICHER.md", "floor_reused_from": "a071dc1 (PREREG_CONFIRM.md, UNCHANGED)",
              "metric": "negative standardized Euclidean distance (amplitude-sensitive)",
              "band_deg": 45, "align": "circular-mean (vonMises mu)", "nperm_primary": 2000, "subjects": {}}
    for sub in targets:
        if sub not in by_sub:
            print("MISSING", sub, flush=True); continue
        allres["subjects"][sub] = run_subject_cohort(sub, by_sub[sub])
        json.dump(allres, open(os.path.join(OUT, "r2_richer_result.json"), "w"), indent=2)
    print("WROTE r2_richer_result.json", flush=True)
