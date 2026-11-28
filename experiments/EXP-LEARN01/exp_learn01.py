#!/usr/bin/env python3
"""EXP-LEARN01 - Biological learned-state checkpoint recovery (DANDI 001425 BraiDyn-BC).

PRD v2.3 Program E (memory & learning preservation) / Continuation Workstream C.
Builds directly on EXP-LEARN00 (access + suitability audit, data_characterization).

QUESTION (strategic): Can a persistent per-subject LEARNED-STATE component, inferred
ONLY from TASK-OFF RESTING-STATE cortical dF/F (the "silent state"), predict genuinely
WITHHELD LATER behavior better than a checkpoint WITHOUT it -- and, crucially, better
than drift / session-index / UV-isosbestic surrogates?  This operationalizes "recover
what persists after the learning activity stops" (the biological analogue of stored
weights), at the MESOSCALE region level.  It is NOT single-neuron, NOT synaptic, NOT
causal, NOT memory-engram / mind-upload.

METHOD: bounded streaming of the analysis-ready 44-region dF/F (~6-19 MB/session) over
HTTP byte-range (remfile+h5py). NEVER materializes the raw ~18 GB widefield stacks.
Deterministic (fixed seed, fixed subject subset). numpy/scipy only (no sklearn).

Evidence ceiling: held_out_biological_prediction + cross_session_biological_generalization.

GATE (done FIRST): verify the behavioral learning curve actually RISES. If learning does
not occur in most subjects, STOP (report, do not run the learned-state experiment).

Outputs: result_learn01.json
"""
import sys, os, json, time, math, urllib.request, io
import numpy as np
from concurrent.futures import ThreadPoolExecutor, as_completed

try:
    import remfile, h5py
except Exception as e:  # pragma: no cover
    print("MISSING deps remfile/h5py:", e); sys.exit(2)

# ----------------------------- config -----------------------------
VER = "0.250705.0947"
DANDISET = "001425"
SEED = 1425
N_MODEL_SUBJECTS = 12          # bounded subset for the (expensive) resting-state modeling
GATE_ALL_SUBJECTS = True       # the GATE (trials tables, tiny) runs on every subject
WORKERS = 10
WALL_BUDGET_S = 780            # ~13 min hard guard on streaming; proceed with what we have
RESTING_DAYS = [0, 1, 7, 8, 15]
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(SEED)
_T0 = time.time()
_streamed_bytes = [0]

def elapsed():
    return time.time() - _T0

def _api(url):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=120))

def s3url(asset_id):
    u = f"https://api.dandiarchive.org/api/dandisets/{DANDISET}/versions/{VER}/assets/{asset_id}/download/"
    return urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=60).url

# ----------------------------- asset index -----------------------------
import re
def build_index():
    assets = []
    url = f"https://api.dandiarchive.org/api/dandisets/{DANDISET}/versions/{VER}/assets/?page_size=1000"
    while url:
        d = _api(url); assets += d["results"]; url = d.get("next")
    rows = []
    for a in assets:
        p = a["path"]
        if not p.endswith(".nwb"):
            continue
        sub = re.search(r"sub-([^/]+)/", p).group(1)
        m = re.search(r"ses-(\d{4}-\d{2}-\d{2})-(task|resting-state|sensory-stimulation)-day(\d+)", p)
        if not m:
            continue
        rows.append(dict(sub=sub, date=m.group(1), kind=m.group(2), day=int(m.group(3)),
                         asset_id=a["asset_id"], size=a["size"], path=p))
    return rows

# ----------------------------- streaming reads -----------------------------
def read_trials(asset_id):
    """Return (success_rate, n_trials, median_rt_success, mean_rt_all_success). Tiny read."""
    url = s3url(asset_id)
    rf = remfile.File(url)
    with h5py.File(rf, "r") as h:
        tr = h["intervals/trials"]
        oc = tr["trial_outcome"][:]
        rt = np.asarray(tr["reaction_time"][:], float)
        oc = np.array([x.decode() if isinstance(x, (bytes, bytearray)) else str(x) for x in oc])
    n = len(oc)
    succ = (oc == "success")
    sr = float(succ.mean()) if n else float("nan")
    rts = rt[succ]
    rts = rts[np.isfinite(rts)]
    med_rt = float(np.median(rts)) if rts.size else float("nan")
    _streamed_bytes[0] += n * 16  # trivial
    return dict(success_rate=sr, n_trials=int(n), n_success=int(succ.sum()),
                median_rt=med_rt, mean_rt=float(np.mean(rts)) if rts.size else float("nan"))

COV_PATHS = [
    "processing/downsampled/motion/data",
    "processing/downsampled/pupil_tracking/diameter/data",
    "processing/downsampled/eye_position/center_x/data",
    "processing/downsampled/eye_position/center_y/data",
    "processing/downsampled/room_temp/data",
    "processing/downsampled/CO2_level/data",
]

def _zc(x):
    x = np.asarray(x, float)
    m = np.nanmean(x); s = np.nanstd(x)
    x = np.where(np.isfinite(x), x, m)
    return (x - m) / (s + 1e-9)

def _regress_out(Y, C):
    """Regress covariate matrix C (T x k, incl intercept) out of each column of Y (T x R)."""
    beta, *_ = np.linalg.lstsq(C, Y, rcond=None)
    return Y - C @ beta

def read_resting_features(asset_id):
    """Stream resting dF/F (blue corrected) + dFF_V (UV) + covariates. Covariate-regress,
    return per-region power (log-variance) features for blue & UV, plus split-half power
    (for within-session stability), and mean arousal/motion. Discards raw timeseries."""
    url = s3url(asset_id)
    rf = remfile.File(url)
    with h5py.File(rf, "r") as h:
        blue = np.asarray(h["processing/ophys/DfOverF/dFF/data"][:], float)   # T x 44
        uv = np.asarray(h["processing/ophys/DfOverF/dFF_V/data"][:], float)    # T x 44
        T = blue.shape[0]
        covs = []
        for p in COV_PATHS:
            if p in h:
                covs.append(_zc(h[p][:]))
            else:
                covs.append(np.zeros(T))
        motion = covs[0].copy(); pupil = covs[1].copy()
    _streamed_bytes[0] += blue.nbytes + uv.nbytes
    tt = np.linspace(-1, 1, T)                       # linear within-session time (drift)
    C = np.column_stack([np.ones(T), tt, tt**2] + covs)  # intercept + drift + covariates
    Rb = _regress_out(blue, C)
    Ru = _regress_out(uv, C)

    def power(R):
        return np.log(np.var(R, axis=0) + 1e-9)      # 44-dim log-power
    half = T // 2
    feat = dict(
        blue_power=power(Rb), uv_power=power(Ru),
        blue_power_h1=power(Rb[:half]), blue_power_h2=power(Rb[half:]),
        mean_motion=float(np.nanmean(np.abs(motion))),
        mean_pupil=float(np.nanmean(pupil)),
        T=int(T),
    )
    return feat

# ----------------------------- parallel fetch helper -----------------------------
def parallel(tasks, fn, label):
    """tasks: list of (key, asset_id). Returns {key: result}. Honors wall budget."""
    out = {}
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        futs = {}
        for key, aid in tasks:
            if elapsed() > WALL_BUDGET_S:
                break
            futs[ex.submit(fn, aid)] = key
        for f in as_completed(futs):
            key = futs[f]
            try:
                out[key] = f.result()
            except Exception as e:
                out[key] = {"__error__": repr(e)}
    return out

# ----------------------------- modeling utilities -----------------------------
def ridge_fit(X, y, lam=1.0):
    X = np.asarray(X, float); y = np.asarray(y, float)
    n, d = X.shape
    mu = X.mean(0); sd = X.std(0) + 1e-9
    Xs = (X - mu) / sd
    Xs = np.column_stack([np.ones(n), Xs])
    A = Xs.T @ Xs + lam * np.eye(d + 1)
    A[0, 0] -= lam  # don't penalize intercept
    w = np.linalg.solve(A, Xs.T @ y)
    return dict(w=w, mu=mu, sd=sd, ymean=float(y.mean()))

def ridge_pred(m, X):
    X = np.asarray(X, float)
    Xs = (X - m["mu"]) / m["sd"]
    Xs = np.column_stack([np.ones(len(X)), Xs])
    return Xs @ m["w"]

def r2_oos(y_true, y_pred, y_train_mean):
    y_true = np.asarray(y_true, float); y_pred = np.asarray(y_pred, float)
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_train_mean) ** 2)
    return float(1 - ss_res / (ss_tot + 1e-12))

def pearson(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.std() < 1e-12 or b.std() < 1e-12:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])

# ----------------------------- main -----------------------------
def main():
    result = {
        "experiment": "EXP-LEARN01",
        "title": "Biological learned-state checkpoint recovery from task-OFF resting-state cortical dF/F (DANDI 001425 BraiDyn-BC)",
        "date": "2026-11-17",
        "prd": "v2.3 Program E / Continuation Workstream C",
        "evidence_class_ceiling": "held_out_biological_prediction + cross_session_biological_generalization",
        "not_claimed": ["causal_biological_validation", "individual_specific_memory_state_preservation",
                        "single_neuron_or_synaptic", "memory_engram", "mind_upload"],
        "scope": "mesoscale 44-region wide-field dF/F; motor-skill learning; observational (no perturbation).",
        "seed": SEED,
        "dandiset": f"DANDI:{DANDISET}", "version": VER, "license": "CC-BY-4.0",
    }

    idx = build_index()
    subs = sorted(set(r["sub"] for r in idx))
    result["n_subjects_total"] = len(subs)

    # index helpers
    def sess(sub, kind, day=None):
        return [r for r in idx if r["sub"] == sub and r["kind"] == kind and (day is None or r["day"] == day)]

    # ---------- choose modeling subset (deterministic): require resting 1,7,15 + >=12 task days ----------
    model_subs = []
    for s in subs:
        rdays = set(r["day"] for r in sess(s, "resting-state"))
        ntask = len(sess(s, "task"))
        if {1, 7, 15}.issubset(rdays) and ntask >= 12:
            model_subs.append(s)
    model_subs = sorted(model_subs)[:N_MODEL_SUBJECTS]
    result["model_subjects"] = model_subs
    result["n_model_subjects"] = len(model_subs)

    gate_subs = subs if GATE_ALL_SUBJECTS else model_subs

    # ======================= GATE: learning curves =======================
    # fetch task trials for all gate subjects, all task days
    task_tasks = []
    for s in gate_subs:
        for r in sess(s, "task"):
            task_tasks.append(((s, r["day"]), r["asset_id"]))
    trials = parallel(task_tasks, read_trials, "task-trials")

    # per-subject curves
    curves = {}
    for s in gate_subs:
        days = sorted(r["day"] for r in sess(s, "task"))
        sr = {}; rt = {}
        for d in days:
            v = trials.get((s, d))
            if v and "__error__" not in v:
                sr[d] = v["success_rate"]; rt[d] = v["median_rt"]
        curves[s] = dict(days=days, success_rate=sr, median_rt=rt)

    def block_mean(dct, lo, hi):
        vals = [dct[d] for d in dct if lo <= d <= hi and np.isfinite(dct[d])]
        return float(np.mean(vals)) if vals else float("nan")

    gate_rows = []
    learners_sr = 0; learners_rt = 0; learners_any = 0; learners_slope = 0
    for s in gate_subs:
        sr = curves[s]["success_rate"]; rt = curves[s]["median_rt"]
        early = block_mean(sr, 1, 4); late = block_mean(sr, 11, 15)
        rt_early = block_mean(rt, 1, 4); rt_late = block_mean(rt, 11, 15)
        gain = late - early if np.isfinite(early) and np.isfinite(late) else float("nan")
        rt_gain = rt_early - rt_late if np.isfinite(rt_early) and np.isfinite(rt_late) else float("nan")  # >0 = faster
        # spearman-ish slope of success rate vs day
        ds = sorted(d for d in sr if np.isfinite(sr[d]))
        slope = float("nan"); sp = float("nan")
        if len(ds) >= 5:
            x = np.array(ds, float); yv = np.array([sr[d] for d in ds])
            slope = float(np.polyfit(x, yv, 1)[0])
            rx = np.argsort(np.argsort(x)); ry = np.argsort(np.argsort(yv))
            sp = pearson(rx, ry)
        is_sr = np.isfinite(gain) and gain > 0.05
        is_rt = np.isfinite(rt_gain) and rt_gain > 0.0 and np.isfinite(rt_early) and (rt_gain / (rt_early + 1e-9)) > 0.10
        is_slope = np.isfinite(slope) and slope > 0.0 and np.isfinite(sp) and sp > 0.3
        learners_sr += int(is_sr); learners_rt += int(is_rt); learners_slope += int(is_slope)
        learners_any += int(is_sr or is_rt or is_slope)
        gate_rows.append(dict(subject=s, n_days=len(ds), early_sr=early, late_sr=late, sr_gain=gain,
                              rt_early=rt_early, rt_late=rt_late, rt_gain=rt_gain,
                              sr_slope=slope, sr_day_spearman=sp,
                              learns_sr=bool(is_sr), learns_rt=bool(is_rt), learns_slope=bool(is_slope)))

    ng = len(gate_subs)
    gate_pass = learners_any >= math.ceil(0.5 * ng)   # majority show genuine learning by >=1 criterion
    result["gate"] = dict(
        n_gate_subjects=ng,
        learners_success_rate=learners_sr, learners_reaction_time=learners_rt,
        learners_slope=learners_slope, learners_any_criterion=learners_any,
        fraction_learning=round(learners_any / ng, 3) if ng else None,
        mean_sr_gain=float(np.nanmean([r["sr_gain"] for r in gate_rows])),
        mean_rt_gain=float(np.nanmean([r["rt_gain"] for r in gate_rows])),
        criterion="learner = SR gain(>0.05, late d11-15 vs early d1-4) OR RT improvement(>10%) OR positive SR-vs-day rank slope",
        gate_pass=bool(gate_pass),
        per_subject=gate_rows,
    )

    if not gate_pass:
        result["verdict"] = "GATE FAILED: behavioral learning curve does not rise in a majority of subjects. STOP: learned-state experiment NOT run (per stopping condition 1)."
        result["runtime_s"] = round(elapsed(), 1)
        result["streamed_MB"] = round(_streamed_bytes[0] / 1e6, 1)
        json.dump(result, open(os.path.join(HERE, "result_learn01.json"), "w"), indent=1)
        print("GATE FAILED -> stopped. learners_any=%d/%d" % (learners_any, ng))
        return result

    # ======================= EXPERIMENT (gate passed) =======================
    # fetch resting features for model subjects at RESTING_DAYS
    rest_tasks = []
    for s in model_subs:
        for r in sess(s, "resting-state"):
            if r["day"] in RESTING_DAYS:
                rest_tasks.append(((s, r["day"]), r["asset_id"]))
    restfeat = parallel(rest_tasks, read_resting_features, "resting")

    # keep only (subject, day) with valid features
    def good(s, d):
        v = restfeat.get((s, d))
        return v is not None and "__error__" not in v

    # within-session split-half stability (blue power), averaged
    shalf = []
    for (s, d), v in restfeat.items():
        if "__error__" in v:
            continue
        shalf.append(pearson(v["blue_power_h1"], v["blue_power_h2"]))
    split_half_stability = float(np.nanmean(shalf)) if shalf else float("nan")

    # ---------- build per-subject behavior summaries (model subjects) ----------
    beh = {}
    for s in model_subs:
        sr = curves[s]["success_rate"]; rt = curves[s]["median_rt"]
        beh[s] = dict(sr=sr, rt=rt,
                      early=block_mean(sr, 1, 4),
                      mid=block_mean(sr, 7, 8),
                      late=block_mean(sr, 11, 15))

    # ---------- pooled across-day samples with step-function resting latent ----------
    # latent for a given task-day d uses nearest preceding resting probe (<= d; else day0)
    def nearest_rest_day(s, d):
        avail = sorted(x for x in RESTING_DAYS if good(s, x) and x <= d)
        if not avail:
            avail = sorted(x for x in RESTING_DAYS if good(s, x))
            return avail[0] if avail else None
        return avail[-1]

    # assemble raw feature matrix of blue_power across (subject, restingday) for PCA basis
    # (PCA fit happens INSIDE cv folds to avoid leakage; here we just gather)
    samples = []  # each: dict(subject, day, y_sr, rb_power(44), ru_power(44), early, motion, pupil, restday)
    for s in model_subs:
        for d in sorted(curves[s]["success_rate"]):
            y = curves[s]["success_rate"][d]
            if not np.isfinite(y):
                continue
            rd = nearest_rest_day(s, d)
            if rd is None:
                continue
            v = restfeat[(s, rd)]
            samples.append(dict(subject=s, day=int(d), restday=int(rd), y_sr=float(y),
                                rb=np.asarray(v["blue_power"]), ru=np.asarray(v["uv_power"]),
                                early=beh[s]["early"], motion=v["mean_motion"], pupil=v["mean_pupil"]))
    result["n_pooled_samples"] = len(samples)

    subj_arr = np.array([x["subject"] for x in samples])
    day_arr = np.array([x["day"] for x in samples], float)
    y_arr = np.array([x["y_sr"] for x in samples], float)
    RB = np.array([x["rb"] for x in samples])     # n x 44
    RU = np.array([x["ru"] for x in samples])     # n x 44
    early_arr = np.array([x["early"] if np.isfinite(x["early"]) else np.nan for x in samples], float)
    early_arr = np.where(np.isfinite(early_arr), early_arr, np.nanmean(early_arr))
    motion_arr = np.array([x["motion"] for x in samples], float)
    pupil_arr = np.array([x["pupil"] for x in samples], float)

    def pca1(train_idx, M):
        """Fit PC1 on training rows of M, return projection fn."""
        Xt = M[train_idx]
        mu = Xt.mean(0)
        U, S, Vt = np.linalg.svd(Xt - mu, full_matrices=False)
        pc = Vt[0]
        # sign-fix: positively correlate with training y for interpretability (does not affect |r|)
        proj_t = (Xt - mu) @ pc
        if pearson(proj_t, y_arr[train_idx]) < 0:
            pc = -pc
        return lambda M2: (M2 - mu) @ pc

    # ---------- held-out LATER-IN-TIME: train d<=7, test d>=8 ----------
    tr = np.where(day_arr <= 7)[0]
    te = np.where(day_arr >= 8)[0]
    proj_blue = pca1(tr, RB)
    proj_uv = pca1(tr, RU)
    zb = proj_blue(RB); zu = proj_uv(RU)

    def build(cols, idx):
        return np.column_stack([c[idx] for c in cols])

    cov_cols = [early_arr, motion_arr, pupil_arr]
    feat_sets = {
        "BASE_without_state": cov_cols + [day_arr],          # behavior-history + covariates + session index
        "WITH_learned_state": cov_cols + [day_arr, zb],      # + resting blue latent
        "DECOY_session_index": [early_arr, day_arr],         # pure session index (+history)
        "UV_drift_surrogate": cov_cols + [day_arr, zu],      # + UV isosbestic latent (drift surrogate)
        "STATE_only": [zb],                                   # latent alone
    }
    later = {}
    for name, cols in feat_sets.items():
        m = ridge_fit(build(cols, tr), y_arr[tr])
        pred = ridge_pred(m, build(cols, te))
        later[name] = dict(r2=r2_oos(y_arr[te], pred, m["ymean"]),
                           r=pearson(y_arr[te], pred), n_train=int(len(tr)), n_test=int(len(te)))
    result["held_out_later_in_time"] = dict(
        scheme="train task-days<=7, predict success-rate on genuinely later task-days>=8 (pooled across model subjects)",
        results=later,
        with_minus_base_r2=later["WITH_learned_state"]["r2"] - later["BASE_without_state"]["r2"],
        with_minus_uv_r2=later["WITH_learned_state"]["r2"] - later["UV_drift_surrogate"]["r2"],
        with_minus_decoy_r2=later["WITH_learned_state"]["r2"] - later["DECOY_session_index"]["r2"],
    )

    # ---------- LEAVE-SUBJECT-OUT CV (pooled, all days) ----------
    uniq = list(dict.fromkeys(subj_arr.tolist()))
    def loso(cols_builder):
        preds = np.full(len(samples), np.nan); trmean = np.full(len(samples), np.nan)
        for s in uniq:
            trI = np.where(subj_arr != s)[0]; teI = np.where(subj_arr == s)[0]
            pj_b = pca1(trI, RB); pj_u = pca1(trI, RU)
            cols_tr = cols_builder(pj_b, pj_u)
            m = ridge_fit(build(cols_tr, trI), y_arr[trI])
            preds[teI] = ridge_pred(m, build(cols_tr, teI))
            trmean[teI] = m["ymean"]
        return preds, trmean

    builders = {
        "BASE_without_state": lambda pb, pu: [early_arr, motion_arr, pupil_arr, day_arr],
        "WITH_learned_state": lambda pb, pu: [early_arr, motion_arr, pupil_arr, day_arr, pb(RB)],
        "DECOY_session_index": lambda pb, pu: [early_arr, day_arr],
        "UV_drift_surrogate": lambda pb, pu: [early_arr, motion_arr, pupil_arr, day_arr, pu(RU)],
        "STATE_only": lambda pb, pu: [pb(RB)],
    }
    loso_res = {}; loso_pred = {}
    for name, bld in builders.items():
        preds, trmean = loso(bld)
        ok = np.isfinite(preds)
        loso_res[name] = dict(r2=r2_oos(y_arr[ok], preds[ok], np.nanmean(trmean[ok])),
                              r=pearson(y_arr[ok], preds[ok]))
        loso_pred[name] = preds

    # bootstrap CI over subjects for (WITH - BASE) r2 in LOSO
    def r2_for(pred, idx, tm):
        return r2_oos(y_arr[idx], pred[idx], np.nanmean(tm[idx]))
    # recompute train means per model for bootstrap by storing; approximate with global mean
    def boot_ci(predA, predB, nboot=2000):
        diffs = []
        gm = float(np.nanmean(y_arr))
        for _ in range(nboot):
            bs = rng.choice(uniq, size=len(uniq), replace=True)
            idx = np.concatenate([np.where(subj_arr == s)[0] for s in bs])
            idx = idx[np.isfinite(predA[idx]) & np.isfinite(predB[idx])]
            if idx.size < 5:
                continue
            ra = r2_oos(y_arr[idx], predA[idx], gm)
            rb_ = r2_oos(y_arr[idx], predB[idx], gm)
            diffs.append(ra - rb_)
        diffs = np.array(diffs)
        return [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))], float(np.mean(diffs))
    ci_wb, mean_wb = boot_ci(loso_pred["WITH_learned_state"], loso_pred["BASE_without_state"])
    ci_wu, mean_wu = boot_ci(loso_pred["WITH_learned_state"], loso_pred["UV_drift_surrogate"])
    result["leave_subject_out"] = dict(
        results=loso_res,
        with_minus_base_r2_mean=mean_wb, with_minus_base_r2_CI95=ci_wb,
        with_minus_uv_r2_mean=mean_wu, with_minus_uv_r2_CI95=ci_wu,
    )

    # ======================= CONFOUND DISCRIMINATORS =======================
    disc = {}

    # (a) curve-SHAPE not session-index: does the per-subject latent trajectory track the
    #     behavioral-curve shape across resting probes beyond a linear day ramp?
    #     For each subject, z at resting days vs behavioral success-rate near those days;
    #     compare to z vs linear day index.
    shape_r = []; index_r = []
    for s in model_subs:
        rds = [d for d in RESTING_DAYS if good(s, d)]
        if len(rds) < 3:
            continue
        zvals = []; bvals = []
        for d in rds:
            zvals.append(float(proj_blue(restfeat[(s, d)]["blue_power"][None, :])[0]))
            # behavioral value near this day: nearest task-day success rate
            srd = curves[s]["success_rate"]
            cand = [dd for dd in srd if np.isfinite(srd[dd])]
            if not cand:
                bvals.append(np.nan); continue
            nd = min(cand, key=lambda x: abs(x - d))
            bvals.append(srd[nd])
        zvals = np.array(zvals); bvals = np.array(bvals); dd = np.array(rds, float)
        if np.isfinite(bvals).sum() >= 3:
            shape_r.append(pearson(zvals, bvals))
            index_r.append(pearson(zvals, dd))
    disc["a_curve_shape"] = dict(
        # symmetric reduction (review MAJOR#2 fix): compare |r| for BOTH arms per-subject,
        # so a sign-cancelling behavior-r is not unfairly pitted against an absolute day-index-r.
        mean_latent_vs_behavior_r=float(np.nanmean(np.abs(shape_r))) if shape_r else None,
        mean_latent_vs_dayindex_r=float(np.nanmean(np.abs(index_r))) if index_r else None,
        n_subjects=len(shape_r),
        interpretation="latent should correlate with behavioral-curve values MORE than with a linear day index; "
                       "if it tracks day-index as strongly/more, it is a session-ramp (drift), not learning.",
        verdict=None,  # filled below
    )

    # (b) session-index DECOY: does pure day-index match WITH-state?
    disc["b_session_index_decoy"] = dict(
        later_in_time=dict(with_r2=later["WITH_learned_state"]["r2"], decoy_r2=later["DECOY_session_index"]["r2"]),
        leave_subject_out=dict(with_r2=loso_res["WITH_learned_state"]["r2"], decoy_r2=loso_res["DECOY_session_index"]["r2"]),
        interpretation="if a pure session/day-index regressor explains the same variance as the learned state, "
                       "the 'learned state' is indistinguishable from drift (NEGATIVE).",
    )

    # (c) subject-specific: permute latent across subjects (break subject-latent<->subject-behavior link)
    #     in LOSO; WITH-permuted r2 should collapse toward BASE.
    def loso_perm(nperm=200):
        gm = float(np.nanmean(y_arr))
        base_r2 = loso_res["BASE_without_state"]["r2"]
        true_r2 = loso_res["WITH_learned_state"]["r2"]
        perm_r2 = []
        # permute each subject's entire latent block by reassigning another subject's resting features
        for _ in range(nperm):
            perm = {s: t for s, t in zip(uniq, rng.permutation(uniq))}
            RBp = np.array([restfeat[(perm[samples[i]["subject"]], samples[i]["restday"])]["blue_power"]
                            if good(perm[samples[i]["subject"]], samples[i]["restday"])
                            else samples[i]["rb"] for i in range(len(samples))])
            preds = np.full(len(samples), np.nan)
            for s in uniq:
                trI = np.where(subj_arr != s)[0]; teI = np.where(subj_arr == s)[0]
                # fit PC1 on true train blue, project permuted features
                Xt = RB[trI]; mu = Xt.mean(0)
                U, S, Vt = np.linalg.svd(Xt - mu, full_matrices=False); pc = Vt[0]
                if pearson((Xt - mu) @ pc, y_arr[trI]) < 0:
                    pc = -pc
                zb_tr = (RB[trI] - mu) @ pc
                zb_te = (RBp[teI] - mu) @ pc
                cols_tr = [early_arr[trI], motion_arr[trI], pupil_arr[trI], day_arr[trI], zb_tr]
                cols_te = [early_arr[teI], motion_arr[teI], pupil_arr[teI], day_arr[teI], zb_te]
                m = ridge_fit(np.column_stack(cols_tr), y_arr[trI])
                preds[teI] = ridge_pred(m, np.column_stack(cols_te))
            ok = np.isfinite(preds)
            perm_r2.append(r2_oos(y_arr[ok], preds[ok], gm))
        perm_r2 = np.array(perm_r2)
        p = float((np.sum(perm_r2 >= true_r2) + 1) / (len(perm_r2) + 1))
        return dict(true_with_r2=true_r2, base_r2=base_r2,
                    permuted_mean_r2=float(perm_r2.mean()), permuted_p95=float(np.percentile(perm_r2, 95)),
                    p_value=p, nperm=int(nperm))
    disc["c_subject_specific"] = loso_perm(nperm=200)
    disc["c_subject_specific"]["interpretation"] = (
        "a subject's own resting latent must predict its OWN later behavior better than a permuted/other-subject "
        "latent. p<=0.05 => subject-specific; else the latent carries no individual information.")

    # (d) UV isosbestic drift control
    disc["d_uv_drift_control"] = dict(
        later_in_time=dict(blue_with_r2=later["WITH_learned_state"]["r2"], uv_with_r2=later["UV_drift_surrogate"]["r2"]),
        leave_subject_out=dict(blue_with_r2=loso_res["WITH_learned_state"]["r2"], uv_with_r2=loso_res["UV_drift_surrogate"]["r2"]),
        with_minus_uv_r2_CI95=ci_wu, with_minus_uv_r2_mean=mean_wu,
        interpretation="a pure drift/bleaching signal appears equally in UV(isosbestic)+blue and does NOT carry "
                       "learning. The blue(corrected) learned-state effect must EXCEED the UV surrogate; if UV "
                       "predicts as well, the effect is drift (NEGATIVE).")

    # fill verdicts
    a = disc["a_curve_shape"]
    if a["mean_latent_vs_behavior_r"] is not None and a["mean_latent_vs_dayindex_r"] is not None:
        a["verdict"] = "PASS" if abs(a["mean_latent_vs_behavior_r"]) > abs(a["mean_latent_vs_dayindex_r"]) + 0.05 else "FAIL (tracks day-index >= behavior)"
    b = disc["b_session_index_decoy"]
    b["verdict"] = "PASS" if (later["WITH_learned_state"]["r2"] > later["DECOY_session_index"]["r2"] + 0.01
                              and loso_res["WITH_learned_state"]["r2"] > loso_res["DECOY_session_index"]["r2"] + 0.01) else "FAIL (session-index substitutes for learned state)"
    c = disc["c_subject_specific"]
    c["verdict"] = "PASS" if c["p_value"] <= 0.05 and c["true_with_r2"] > c["base_r2"] else "FAIL (not subject-specific)"
    d = disc["d_uv_drift_control"]
    d["verdict"] = "PASS" if (ci_wu[0] > 0) else "FAIL (UV drift surrogate matches/exceeds blue learned state)"

    result["confound_discriminators"] = disc

    # ---------- latent stability (point 3) ----------
    # across-probe: correlation of per-subject latent at day7 vs day8 (adjacent probes)
    z7 = []; z8 = []
    for s in model_subs:
        if good(s, 7) and good(s, 8):
            z7.append(float(proj_blue(restfeat[(s, 7)]["blue_power"][None, :])[0]))
            z8.append(float(proj_blue(restfeat[(s, 8)]["blue_power"][None, :])[0]))
    result["latent_stability"] = dict(
        within_session_split_half_power_r=split_half_stability,
        across_probe_day7_vs_day8_r=pearson(z7, z8) if len(z7) >= 3 else None,
        n_adjacent_pairs=len(z7),
        interpretation="split-half (within session) tests reliability of the resting power feature; day7-vs-day8 tests "
                       "across-probe reproducibility of the latent. Low values => latent is noise, not a stable checkpoint.",
    )

    # ======================= VERDICT =======================
    with_base = loso_res["WITH_learned_state"]["r2"] - loso_res["BASE_without_state"]["r2"]
    passes = {k: disc[k].get("verdict", "").startswith("PASS") for k in disc}
    n_pass = sum(passes.values())
    beats_base = (with_base > 0) and (ci_wb[0] > 0)
    beats_uv = ci_wu[0] > 0
    reproducible = (split_half_stability is not None and split_half_stability > 0.5)

    if beats_base and beats_uv and n_pass >= 3 and reproducible:
        verdict = ("POSITIVE (within evidence ceiling): a persistent resting-state learned-state component predicts "
                   "withheld-later behavior beyond baseline AND survives the session-index + UV-drift discriminators. "
                   "NOT causal, NOT synaptic/engram, NOT memory preservation. Independent review REQUIRED.")
    elif beats_base and not (beats_uv and passes.get("b_session_index_decoy")):
        verdict = ("DRIFT-CONFOUNDED / NEGATIVE: resting-state structure predicts across-day behavior, but the effect "
                   "is NOT separable from session-index/UV-drift surrogates. Per stopping condition 4, this is reported "
                   "as a NEGATIVE (indistinguishable from drift/bleaching), not a learning claim.")
    else:
        verdict = ("NEGATIVE / DATA-LIMITED: the resting-state learned-state latent does not reliably beat the "
                   "movement+arousal+drift+session-index baseline on held-out-later prediction. No persistent "
                   "learned-state checkpoint is recoverable at this (mesoscale, N-limited) resolution.")
    result["verdict"] = verdict
    result["verdict_detail"] = dict(
        loso_with_minus_base_r2=with_base, with_minus_base_CI95=ci_wb,
        beats_base=bool(beats_base), beats_uv_drift=bool(beats_uv),
        discriminators_passed=passes, n_discriminators_passed=n_pass,
        latent_reproducible=bool(reproducible),
    )

    result["runtime_s"] = round(elapsed(), 1)
    result["streamed_MB"] = round(_streamed_bytes[0] / 1e6, 1)
    result["streaming_note"] = ("Only analysis-ready DfOverF dF/F (blue+UV, ~6-19 MB/session) and tiny downsampled "
                                "covariates/trials streamed via remfile byte-range. Raw ~18 GB widefield stacks NEVER materialized.")
    json.dump(result, open(os.path.join(HERE, "result_learn01.json"), "w"), indent=1)
    print("DONE. verdict:", verdict[:80])
    print("gate learners_any=%d/%d pass=%s" % (learners_any, ng, gate_pass))
    print("LOSO WITH-BASE r2=%.4f CI=%s ; WITH-UV r2 mean=%.4f CI=%s" % (with_base, ci_wb, mean_wu, ci_wu))
    print("streamed MB=%.1f runtime_s=%.1f" % (_streamed_bytes[0]/1e6, elapsed()))
    return result

if __name__ == "__main__":
    main()
