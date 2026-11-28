#!/usr/bin/env python3
"""
EXP-BIOREC-DESIGN -- EXPRESSION / MEASUREMENT vs NEURAL individuality CONTROL.

Decisive follow-up required by the independent adversarial review (REVIEW.md,
BLOCKER-1 + MAJOR-2). The committed headline signal is a per-(fly,glomerulus)
response-AMPLITUDE fingerprint that the review showed is observationally identical
to a stable per-(fly,glom) odor-invariant MULTIPLICATIVE scale c_{g,f} (GCaMP
expression level / ROI segmentation area / baseline). This script runs the control
that was queued but not run: extract per-(fly,glom) EXPRESSION PROXIES from the raw
data and test whether the amplitude fingerprint is explained by them, whether any
individual-specific amplitude residual survives after regressing them out, and the
genuinely-neural odor-PATTERN R^2 (amplitude-removed).

KEY QUESTION answered here (plainly, either way):
  After controlling for baseline-F / ROI-size expression proxies, is there ANY
  demonstrated individual NEURAL signal (amplitude residual OR odor-pattern), or is
  the fingerprint consistent with pure measurement/expression idiosyncrasy?

It imports the committed runner (run_biorec.py) READ-ONLY and re-aggregates its own
per-entry predictions; it does NOT modify any committed file. It also independently
extracts proxies straight from the raw .mat recordings via the committed data layer.

Expression proxies extracted from the RAW committed data (per recording, per glom):
  * ROI SIZE  = clusterInfoU[j].Area  (voxel count of the segmented glomerulus
                cluster; identical to np.count_nonzero(clusterVolU[j]), verified).
                This is the direct segmentation-size measurement idiosyncrasy.
  * baseline-F = median over pre-stimulus frames (python 0:5, the loader's baseline
                window) of grnResponse[odor, j, 0:5], averaged over odors. NOTE:
                grnResponse is already dF/F-normalized (mean 0, range ~[-0.7,1.2]),
                so the TRUE raw GCaMP brightness F0 was divided out upstream and is
                NOT recoverable; this baseline-F is the residual per-glom pre-stim
                offset of the dF/F trace (a weak proxy). clusterVolU is a binary
                0/1 mask (no stored intensity) -> no brightness proxy is available.
                Documented honestly: ROI-size is the strong recoverable proxy.

Deterministic, fixed seed. CPU, <=2 threads. Writes derived stats only:
  experiments/EXP-BIOREC-DESIGN/expression_control.json
"""
from __future__ import annotations
import os, sys, json, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "2")
import numpy as np
import scipy.io as sio
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_biorec as rb                      # committed runner (read-only import)
import data_loader as dl                     # committed data layer (read-only)

SEED = 20261121
N_BOOT = 4000
TARGET_GLOMS = rb.TARGET_GLOMS               # ["DC2","DL5","DM1","DM2","DM3"]
N_ODORS = rb.N_ODORS
BASE = slice(0, 5)                           # loader's pre-stimulus baseline window


# ---------------------------------------------------------------------------
# 1. Extract per-(fly,glom) expression proxies from the RAW recordings
# ---------------------------------------------------------------------------
def extract_proxies(arm):
    """Return proxy[(fly_index, glom_name)] = dict(area, baseF, n_rec).

    fly_index aligns EXACTLY with run_biorec.build_arm (same dl.load_recordings
    fly tagging), so proxies join the runner's scored entries by (glob_fly+1, glom).
    """
    home = dl.PN_HOME if arm == "PN" else dl.ORN_HOME
    recs = dl.load_recordings(arm)           # gives folder + fly_index (atomic)
    acc = defaultdict(lambda: dict(area=[], baseF=[]))
    for r in recs:
        folder = os.path.join(home, r["folder"])
        vol = [f for f in os.listdir(folder)
               if "Volumes" in f and "manualLabel" not in f and not f.startswith(".")]
        if not vol:
            continue
        m = sio.loadmat(os.path.join(folder, vol[0]))
        gr = np.asarray(m["grnResponse"], dtype=float)        # (13, nclus, 20)
        info = m["clusterInfoU"]                              # (1, nclus) struct
        # cluster labels from the manualLabels sibling file (same as loader)
        mls = [f for f in os.listdir(folder) if "manualLabels" in f and not f.startswith(".")]
        ml = sio.loadmat(os.path.join(folder, mls[0]))
        labels = [str(x[0]) if len(np.ravel(x)) else "" for x in ml["clusterLabels"].ravel()]
        base_pc = np.nanmedian(gr[:, :, BASE], axis=2)        # (13, nclus) per odor
        base_pc = np.nanmean(base_pc, axis=0)                 # (nclus,) mean over odors
        for j, lab in enumerate(labels):
            if lab in TARGET_GLOMS:
                area = float(np.ravel(info[0, j]["Area"][0, 0])[0])
                acc[(r["fly_index"], lab)]["area"].append(area)
                acc[(r["fly_index"], lab)]["baseF"].append(float(base_pc[j]))
    proxy = {}
    for k, v in acc.items():
        proxy[k] = dict(area=float(np.mean(v["area"])),
                        baseF=float(np.mean(v["baseF"])),
                        n_rec=len(v["area"]))
    return proxy


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def pooled_r2(pred, y):
    ybar = y.mean()
    return 1.0 - np.sum((pred - y) ** 2) / np.sum((y - ybar) ** 2)


def date_boot_margin(y, pa, pb, dates, n_boot=N_BOOT, seed=SEED):
    """Date-cluster bootstrap CI of pooled_R2(pa) - pooled_R2(pb) on a fixed entry
    set (both predictors finite on all entries)."""
    rng = np.random.default_rng(seed)
    uniq = np.unique(dates)
    idx_by = {u: np.where(dates == u)[0] for u in uniq}
    d = np.empty(n_boot)
    for b in range(n_boot):
        draw = rng.choice(uniq, size=len(uniq), replace=True)
        sel = np.concatenate([idx_by[u] for u in draw])
        yb = y[sel]; ss = np.sum((yb - yb.mean()) ** 2)
        ra = 1 - np.sum((pa[sel] - yb) ** 2) / ss
        rbt = 1 - np.sum((pb[sel] - yb) ** 2) / ss
        d[b] = ra - rbt
    return [float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))]


# ---------------------------------------------------------------------------
# main per-arm analysis
# ---------------------------------------------------------------------------
def analyze_arm(arm, X):
    out = {}
    # --- run the committed pipeline (read-only) to get per-entry predictions ---
    D, keep_idx, records, fitinfo = rb.run_arm(arm, X, verbose=False)
    proxy = extract_proxies(arm)

    # per-entry arrays
    fly = np.array([r["glob_fly"] + 1 for r in records])   # fly_index (1-based)
    glom = np.array([r["glom"] for r in records])          # 0..4 index
    odor = np.array([r["odor"] for r in records])
    date = np.array([r["date"] for r in records])
    y = np.array([r["y"] for r in records])
    P_matched = np.array([r["matched"] for r in records])
    P_sf = np.array([r["structfree"] for r in records])
    P_shared = np.array([r["shared"] for r in records])
    P_md = np.array([r["mismatch_date"] for r in records])  # within-date mismatch
    gname = np.array([TARGET_GLOMS[g] for g in glom])

    # join proxies per entry
    area = np.array([proxy.get((f, gn), {}).get("area", np.nan) for f, gn in zip(fly, gname)])
    baseF = np.array([proxy.get((f, gn), {}).get("baseF", np.nan) for f, gn in zip(fly, gname)])
    have_proxy = np.isfinite(area) & np.isfinite(baseF)
    out["n_entries_total"] = int(len(records))
    out["n_entries_with_proxy"] = int(have_proxy.sum())
    out["n_fly_glom_pairs_with_proxy"] = int(len({(f, gn) for f, gn in
                                                   zip(fly[have_proxy], gname[have_proxy])}))

    # ==================================================================
    # (A) per-(fly,glom) amplitude fingerprint and leave-one-odor-out scale
    # ==================================================================
    resp = D["resp"]                                        # (nfly,5,13) NaN-safe
    # empirical per-(fly,glom) mean amplitude over ALL finite odors
    A_fg = {}                                               # (fly_index, glom_idx) -> mean dF/F
    for f in np.unique(fly):
        for g in range(5):
            vals = resp[f - 1, g, :]
            fin = np.isfinite(vals)
            if fin.any():
                A_fg[(f, g)] = float(np.mean(vals[fin]))
    # leave-one-odor-out train-mean amplitude per entry (the scale used to predict o*)
    def loo_amp(f, g, o_star):
        vals = resp[f - 1, g, :].copy()
        vals[o_star] = np.nan
        fin = np.isfinite(vals)
        return float(np.mean(vals[fin])) if fin.any() else np.nan
    A_train = np.array([loo_amp(f, g, o) for f, g, o in zip(fly, glom, odor)])

    # shared leave-fly-out odor profile P_{g,o}: pop-mean response of OTHER flies,
    # per glom, per odor (used by expression-scale-null family)
    uniq_fly = np.unique(fly)
    # precompute glom x odor stacks
    prof = np.full((len(uniq_fly), 5, N_ODORS), np.nan)
    fidx = {f: i for i, f in enumerate(uniq_fly)}
    for f in uniq_fly:
        prof[fidx[f]] = resp[f - 1]
    def leave_fly_profile(f, g):
        others = [fidx[x] for x in uniq_fly if x != f]
        col = prof[others, g, :]
        return np.nanmean(col, axis=0)                     # (13,) shared profile

    # ==================================================================
    # (B) Regress amplitude on expression proxies (R^2 / partial corr)
    #     Individual component = within-glom (per-glom de-meaned).
    # ==================================================================
    pairs = [(f, g) for (f, g) in A_fg.keys()
             if (f, TARGET_GLOMS[g]) in proxy]
    Avec = np.array([A_fg[(f, g)] for (f, g) in pairs])
    Pa = np.array([proxy[(f, TARGET_GLOMS[g])]["area"] for (f, g) in pairs])
    Pb = np.array([proxy[(f, TARGET_GLOMS[g])]["baseF"] for (f, g) in pairs])
    gl = np.array([g for (f, g) in pairs])

    def zscore(v):
        s = v.std()
        return (v - v.mean()) / s if s > 1e-12 else v * 0.0

    # within-glom de-mean (isolate the individual deviation that is the fingerprint)
    def within_glom_demean(v):
        out = v.copy().astype(float)
        for g in range(5):
            mg = gl == g
            out[mg] = v[mg] - v[mg].mean()
        return out
    Aw = within_glom_demean(Avec)
    Paw = within_glom_demean(Pa)
    Pbw = within_glom_demean(Pb)

    def ols_r2(ycol, Xcols):
        Xm = np.column_stack([np.ones_like(ycol)] + Xcols)
        beta, *_ = np.linalg.lstsq(Xm, ycol, rcond=None)
        pred = Xm @ beta
        return float(pooled_r2(pred, ycol)), beta, pred

    # (i) overall amplitude ~ glom-FE + proxies
    glom_dummies = [ (gl == g).astype(float) for g in range(1, 5) ]  # ref=glom0
    r2_fe_only, _, _ = ols_r2(Avec, glom_dummies)
    r2_fe_prox, _, _ = ols_r2(Avec, glom_dummies + [zscore(Pa), zscore(Pb)])
    # (ii) within-glom individual deviation ~ proxies (the decisive partial)
    r2_wg_area, _, pred_wa = ols_r2(Aw, [Paw])
    r2_wg_base, _, _ = ols_r2(Aw, [Pbw])
    r2_wg_both, beta_wg, pred_wg = ols_r2(Aw, [Paw, Pbw])
    def pcorr(a, b):
        if a.std() < 1e-12 or b.std() < 1e-12:
            return 0.0
        return float(np.corrcoef(a, b)[0, 1])
    out["amplitude_vs_proxies"] = dict(
        n_pairs=len(pairs),
        r2_amp_glomFE_only=r2_fe_only,
        r2_amp_glomFE_plus_proxies=r2_fe_prox,
        delta_r2_from_proxies_over_glomFE=r2_fe_prox - r2_fe_only,
        within_glom_individual_amp=dict(
            r2_on_area=r2_wg_area, r2_on_baseF=r2_wg_base, r2_on_both=r2_wg_both,
            partial_corr_area=pcorr(Aw, Paw), partial_corr_baseF=pcorr(Aw, Pbw),
            note=("within-glom individual amplitude deviation explained by "
                  "ROI-size + baseline-F proxies"),
        ),
    )

    # within-glom residual amplitude after removing proxies (per (f,g))
    resid_amp = {}
    for i, (f, g) in enumerate(pairs):
        resid_amp[(f, g)] = float(Aw[i] - pred_wg[i])
    exp_amp = {}   # proxy+glom-FE-explained individual amplitude part
    for i, (f, g) in enumerate(pairs):
        exp_amp[(f, g)] = float(pred_wg[i])
    glom_mean_amp = {g: Avec[gl == g].mean() for g in range(5)}

    # ==================================================================
    # (C) Expression-scale-null FAMILY (reviewer's construct): scale x shared
    #     leave-fly-out odor profile. Score held-out entries, pooled R^2.
    #     scale variants: own amplitude / proxy-predicted / within-date mismatch.
    # ==================================================================
    # per-entry shared profile value P_{g,o*} and train-fit scale per (f,g)
    prof_cache = {}
    def Pgo(f, g, o):
        key = (f, g)
        if key not in prof_cache:
            prof_cache[key] = leave_fly_profile(f, g)
        return prof_cache[key][o]
    # train-fit multiplicative scale c = <y_train, P_train>/<P_train,P_train>
    def fit_scale(f, g, o_star):
        pr = prof_cache.get((f, g))
        if pr is None:
            pr = leave_fly_profile(f, g); prof_cache[(f, g)] = pr
        yv = resp[f - 1, g, :].copy(); yv[o_star] = np.nan
        fin = np.isfinite(yv) & np.isfinite(pr)
        denom = np.sum(pr[fin] ** 2)
        if denom < 1e-12 or not fin.any():
            return np.nan
        return float(np.sum(yv[fin] * pr[fin]) / denom)

    # same-date donor map (local fly indices by date), fly_index based
    date_to_fly = defaultdict(set)
    for f, dt in zip(fly, date):
        date_to_fly[dt].add(int(f))
    rng = np.random.default_rng(SEED + 5)

    # precompute per-(f,g,o*) own scale
    scale_own = {}
    for f, g, o in zip(fly, glom, odor):
        if (f, g, o) not in scale_own:
            scale_own[(f, g, o)] = fit_scale(f, g, o)

    # build expression-scale-null predictions per entry
    pred_amp_own = np.full(len(records), np.nan)
    pred_amp_wd = np.full(len(records), np.nan)      # within-date mismatch scale
    pred_amp_proxy = np.full(len(records), np.nan)   # proxy-predicted scale
    pred_amp_resid = np.full(len(records), np.nan)   # residual-only (proxy removed)
    for i, (f, g, o, dt) in enumerate(zip(fly, glom, odor, date)):
        p = Pgo(f, g, o)
        s_own = scale_own[(f, g, o)]
        pred_amp_own[i] = s_own * p if np.isfinite(s_own) else np.nan
        # within-date mismatch: average same-date other-fly own-scales
        donors = [d for d in date_to_fly[dt] if d != f and (d, g, o) in scale_own
                  and np.isfinite(scale_own[(d, g, o)])]
        if donors:
            pred_amp_wd[i] = np.mean([scale_own[(d, g, o)] for d in donors]) * p
        # proxy-predicted scale: reconstruct amplitude from glom-mean + proxy part,
        # then convert to a scale on the shared profile via the population mean ratio
        if (f, g) in exp_amp:
            amp_exp = glom_mean_amp[g] + exp_amp[(f, g)]
            amp_res = resid_amp[(f, g)]
            # express as multiplicative scale proportional to amplitude (profile is
            # unit-free leave-fly-out mean -> scale ~ amplitude / mean(profile))
            pr = prof_cache[(f, g)]
            mp = np.nanmean(pr)
            if np.isfinite(mp) and abs(mp) > 1e-9:
                pred_amp_proxy[i] = (amp_exp / mp) * p
                # residual-only prediction adds back ONLY the proxy-removed residual
                pred_amp_resid[i] = ((glom_mean_amp[g] + amp_res) / mp) * p

    def r2_on(mask, pred):
        m = mask & np.isfinite(pred) & np.isfinite(y)
        return float(pooled_r2(pred[m], y[m])), int(m.sum())

    base_mask = have_proxy
    r2_own, n_own = r2_on(base_mask, pred_amp_own)
    r2_wd, n_wd = r2_on(base_mask & np.isfinite(pred_amp_wd), pred_amp_wd)
    r2_proxy, n_px = r2_on(base_mask, pred_amp_proxy)
    r2_resid, n_rs = r2_on(base_mask, pred_amp_resid)

    # paired margins on the common entry set (own, proxy, wd, resid all finite)
    common = (base_mask & np.isfinite(pred_amp_own) & np.isfinite(pred_amp_wd)
              & np.isfinite(pred_amp_proxy) & np.isfinite(pred_amp_resid))
    yc, dc = y[common], date[common]
    def R2c(p):
        return pooled_r2(p[common], yc)
    out["expression_scale_null_family"] = dict(
        note=("scale x shared leave-fly-out odor profile; pooled held-out-odor R^2. "
              "'own'=fly's own amplitude scale (reviewer's expression-scale null); "
              "'within_date'=same-date other fly; 'proxy'=glom-mean+ROI/baseF-predicted "
              "amplitude; 'residual'=glom-mean+proxy-REMOVED residual amplitude."),
        r2_own_scale=r2_own, r2_within_date_scale=r2_wd,
        r2_proxy_scale=r2_proxy, r2_residual_only_scale=r2_resid,
        n_entries_own=n_own, n_entries_within_date=n_wd,
        n_entries_common=int(common.sum()),
        margins_on_common=dict(
            own_minus_within_date=dict(
                point=float(R2c(pred_amp_own) - R2c(pred_amp_wd)),
                ci95=date_boot_margin(yc, pred_amp_own[common], pred_amp_wd[common], dc)),
            proxy_minus_within_date=dict(
                point=float(R2c(pred_amp_proxy) - R2c(pred_amp_wd)),
                ci95=date_boot_margin(yc, pred_amp_proxy[common], pred_amp_wd[common], dc)),
            own_minus_proxy=dict(
                point=float(R2c(pred_amp_own) - R2c(pred_amp_proxy)),
                ci95=date_boot_margin(yc, pred_amp_own[common], pred_amp_proxy[common], dc)),
            residual_minus_within_date=dict(
                point=float(R2c(pred_amp_resid) - R2c(pred_amp_wd)),
                ci95=date_boot_margin(yc, pred_amp_resid[common], pred_amp_wd[common], dc)),
        ),
    )

    # ==================================================================
    # (D) Residual-amplitude SURVIVAL test (MAJOR, the decisive one):
    #     target residual ry = y - expression-predicted response;
    #     own residual predictor vs within-date residual predictor.
    # ==================================================================
    ry = np.full(len(records), np.nan)
    rp_own = np.full(len(records), np.nan)
    rp_wd = np.full(len(records), np.nan)
    for i, (f, g, o, dt) in enumerate(zip(fly, glom, odor, date)):
        if (f, g) not in exp_amp:
            continue
        pr = prof_cache.get((f, g))
        if pr is None:
            continue
        mp = np.nanmean(pr)
        if not np.isfinite(mp) or abs(mp) < 1e-9:
            continue
        p = pr[o]
        amp_exp = glom_mean_amp[g] + exp_amp[(f, g)]
        ry[i] = y[i] - (amp_exp / mp) * p                 # remove expression part
        rp_own[i] = (resid_amp[(f, g)] / mp) * p          # own residual amplitude
        donors = [d for d in date_to_fly[dt] if d != f and (d, g) in resid_amp]
        if donors:
            rp_wd[i] = np.mean([resid_amp[(d, g)] for d in donors]) / mp * p
    mS = (np.isfinite(ry) & np.isfinite(rp_own) & np.isfinite(rp_wd) & have_proxy)
    ryc = ry[mS]
    r2_rp_own = float(pooled_r2(rp_own[mS], ryc))
    r2_rp_wd = float(pooled_r2(rp_wd[mS], ryc))
    out["residual_amplitude_survival"] = dict(
        note=("does individual amplitude residual (proxy-removed) predict the "
              "expression-removed target better than a within-date other fly? "
              "margin>0 w/ CI excluding 0 => surviving individual (non-expression) "
              "amplitude; margin~0 => fingerprint consistent with expression."),
        n_entries=int(mS.sum()),
        r2_own_residual=r2_rp_own, r2_within_date_residual=r2_rp_wd,
        margin_own_minus_within_date=dict(
            point=r2_rp_own - r2_rp_wd,
            ci95=date_boot_margin(ryc, rp_own[mS], rp_wd[mS], date[mS])),
    )

    # ==================================================================
    # (E) Genuinely-NEURAL odor-PATTERN R^2 (MAJOR-2): strip per-(fly,glom)
    #     mean amplitude from BOTH y and prediction; score odor shape only.
    # ==================================================================
    def amp_remove(pred_arr, submask):
        """Return (y_tilde, pred_tilde) with per-(fly,glom) mean over the scored
        odor set removed from both, restricted to submask entries."""
        yt = np.full(len(records), np.nan)
        pt = np.full(len(records), np.nan)
        groups = defaultdict(list)
        for i in range(len(records)):
            if submask[i] and np.isfinite(pred_arr[i]) and np.isfinite(y[i]):
                groups[(fly[i], glom[i])].append(i)
        for key, idxs in groups.items():
            if len(idxs) < 2:
                continue                                   # need >=2 odors for shape
            ym = np.mean([y[i] for i in idxs])
            pm = np.mean([pred_arr[i] for i in idxs])
            for i in idxs:
                yt[i] = y[i] - ym
                pt[i] = pred_arr[i] - pm
        return yt, pt

    def odor_pattern_r2(pred_arr, submask):
        yt, pt = amp_remove(pred_arr, submask)
        m = np.isfinite(yt) & np.isfinite(pt)
        if m.sum() < 10:
            return None, 0
        return float(pooled_r2(pt[m], yt[m])), int(m.sum())

    full = np.ones(len(records), bool)
    md_mask = np.isfinite(P_md)
    r2p_matched, n_mp = odor_pattern_r2(P_matched, full)
    r2p_sf, n_sp = odor_pattern_r2(P_sf, full)
    r2p_shared, _ = odor_pattern_r2(P_shared, full)
    r2p_md, n_mdp = odor_pattern_r2(P_md, md_mask)
    # expression-scale null odor-pattern R^2 (should be ~0 by construction:
    # scale x shared profile has NO individual odor-pattern once amplitude removed)
    r2p_expnull, _ = odor_pattern_r2(pred_amp_own, have_proxy)

    # individual odor-pattern margin: matched/structfree minus within-date, on the
    # SAME entries (recompute within-date on matched/sf entry set is not paired;
    # report both point values + the matched-minus-within-date on md entries)
    r2p_matched_md, _ = odor_pattern_r2(P_matched, md_mask)
    r2p_sf_md, _ = odor_pattern_r2(P_sf, md_mask)
    out["odor_pattern_r2"] = dict(
        note=("amplitude-removed within-(fly,glom) odor-pattern R^2 = the honest "
              "response-manifold / neural-individuality readout (MAJOR-2)."),
        matched_circuit=r2p_matched, n_matched=n_mp,
        structure_free=r2p_sf, n_structfree=n_sp,
        shared=r2p_shared,
        within_date_mismatch=r2p_md, n_within_date=n_mdp,
        expression_scale_null=r2p_expnull,
        individual_margin_on_within_date_entries=dict(
            matched_minus_within_date=(None if r2p_matched_md is None or r2p_md is None
                                       else r2p_matched_md - r2p_md),
            structfree_minus_within_date=(None if r2p_sf_md is None or r2p_md is None
                                          else r2p_sf_md - r2p_md),
            matched_on_md_entries=r2p_matched_md, structfree_on_md_entries=r2p_sf_md,
        ),
    )

    # headline pooled R^2 (reproduce committed) + amplitude fraction of variance
    out["pooled_r2_reproduced"] = dict(
        matched=float(pooled_r2(P_matched, y)),
        structfree=float(pooled_r2(P_sf, y)),
        shared=float(pooled_r2(P_shared, y)),
        within_date_mismatch=float(pooled_r2(P_md[md_mask], y[md_mask])),
    )
    # between-(fly,glom) amplitude fraction of total scored variance
    ybar = y.mean()
    ss_tot = np.sum((y - ybar) ** 2)
    fg_mean = np.full(len(records), np.nan)
    groups = defaultdict(list)
    for i in range(len(records)):
        groups[(fly[i], glom[i])].append(i)
    for key, idxs in groups.items():
        mv = np.mean([y[i] for i in idxs])
        for i in idxs:
            fg_mean[i] = mv
    ss_between = np.sum((fg_mean - ybar) ** 2)
    out["between_fly_glom_amplitude_fraction"] = float(ss_between / ss_tot)
    return out


def main():
    t0 = time.time()
    X, door_scale = rb.load_door_input()
    res = dict(meta=dict(seed=SEED, n_boot=N_BOOT, target_gloms=TARGET_GLOMS,
                         proxies=["ROI_Area_voxel_count", "baselineF_dFF_prestim"],
                         note=("grnResponse is dF/F (raw brightness F0 divided out; "
                               "clusterVolU binary) -> ROI-size is the strong "
                               "recoverable expression proxy, baseline-F weak.")))
    for arm in ("PN", "ORN"):
        print(f"[{arm}] analyzing ...", flush=True)
        res[arm] = analyze_arm(arm, X)
        print(f"[{arm}] done", flush=True)
    res["meta"]["runtime_sec"] = round(time.time() - t0, 1)
    out = os.path.join(HERE, "expression_control.json")
    with open(out, "w") as f:
        json.dump(res, f, indent=2)
    print("wrote", out, flush=True)
    # brief console verdict
    for arm in ("PN", "ORN"):
        a = res[arm]
        print(f"\n=== {arm} VERDICT NUMBERS ===")
        print("  amplitude ~ proxies (within-glom individual): R2_both =",
              round(a["amplitude_vs_proxies"]["within_glom_individual_amp"]["r2_on_both"], 3))
        print("  odor-pattern R2 matched =",
              a["odor_pattern_r2"]["matched_circuit"], " structfree =",
              a["odor_pattern_r2"]["structure_free"], " within-date =",
              a["odor_pattern_r2"]["within_date_mismatch"])
        rs = a["residual_amplitude_survival"]
        print("  residual-amplitude survival margin =",
              round(rs["margin_own_minus_within_date"]["point"], 4),
              rs["margin_own_minus_within_date"]["ci95"])
    return res


if __name__ == "__main__":
    main()
