#!/usr/bin/env python3
"""EXP-LEARN02 - A BETTER biological learning target than LEARN01's coarse day-success-rate.

PRD v2.3 Program E (memory & learning preservation) / Continuation Workstream C.
Follow-up to EXP-LEARN01, which was a NEGATIVE: it predicted a COARSE day-level
success-rate that was near-unpredictable (all held-out R2<=0) and whose resting-state
latent was drift-dominated.  LEARN02 asks whether the dataset permits a MORE
BIOLOGICALLY MEANINGFUL target WITH REAL SIGNAL: the single-trial TASK-EVOKED cortical
response map (peri-lever-pull dF/F) and movement KINEMATICS.

STEP 1 = THE GATE (cheap feasibility, HARD gate). Demonstrate ALL of:
 (a) the target has measurable SIGNAL above trivial baselines (evoked-map reliability +
     held-out single-trial kinematic decoding R2>0 vs shuffle);
 (b) meaningful train/test separation (held-out TRIALS, held-out SESSIONS, leave-subject-out);
 (c) a genuine learning/ADAPTATION distinction (evoked-map amplitude / decodability CHANGES
     across the learning trajectory, differing by learner status / tracking the behavioural
     curve, above the UV-isosbestic drift surrogate);
 (d) materially differs from LEARN01 (single-trial evoked maps/kinematics WITH signal, not
     coarse day-success-rate);
 (e) relevance to PERSISTENT neural state (cross-session evoked-map reproducibility +
     cross-session subject identifiability => a persistent, subject-specific representation).
If ANY condition FAILS -> STOP, record the gap, clean "gate failed -> skip". Do NOT manufacture.

STEP 2 (only if gate passes): checkpoint WITH vs WITHOUT a persistent per-subject learned-state
latent, predicting genuinely WITHHELD LATER single-trial kinematics (held-out later-in-time +
leave-subject-out), carrying the LEARN01 confound discipline (curve-SHAPE not session-index;
session-index DECOY; subject-specific permutation; UV-isosbestic DRIFT control).

METHOD: bounded streaming of analysis-ready 44-region dF/F (blue + UV) + downsampled lever/motion
+ trials, over HTTP byte-range (remfile+h5py). NEVER materializes the raw ~18 GB widefield stacks.
Deterministic (seed 1425). numpy/scipy only.  Behavioural learner status reused from the VERIFIED
EXP-LEARN01 gate (result_learn01.json) to stay bounded (no re-streaming of all 364 trials tables).

Evidence ceiling: held_out_biological_prediction + cross_session_biological_generalization.
NOT causal, NOT single-neuron/synaptic, NOT memory-engram/mind-upload. Mesoscale region-level.
Motor-skill learning != declarative memory. Decoding != memory.

Outputs: result_learn02.json
"""
import sys, os, json, time, math, urllib.request, re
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
WORKERS = 10
WALL_BUDGET_S = 780            # ~13 min hard guard on streaming; proceed with what loaded
# modeling subset: learners + non-learners (behavioural status from LEARN01 verified gate)
LEARNER_SUBS    = ["VG1-GC#52", "VG1-GC#124", "VG1-GC#51", "VG1-GC#127", "VG1-GC#73"]
NONLEARNER_SUBS = ["VG1-GC#130", "VG1-GC#117", "VG1-GC#105"]
MODEL_SUBS = LEARNER_SUBS + NONLEARNER_SUBS
TARGET_DAYS = [1, 5, 9, 13, 15]   # early..late trajectory; nearest-available per subject used
# peri-pull windows (seconds relative to pull_onset); 30 Hz imaging
BASE_WIN = (-1.0, -0.3)
EVO_WIN  = (0.0, 1.0)
HERE = os.path.dirname(os.path.abspath(__file__))
L01_RESULT = os.path.join(os.path.dirname(HERE), "EXP-LEARN01", "result_learn01.json")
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
        sm = re.search(r"sub-([^/]+)/", p)
        mm = re.search(r"ses-(\d{4}-\d{2}-\d{2})-(task|resting-state|sensory-stimulation)-day(\d+)", p)
        if not sm or not mm:
            continue
        rows.append(dict(sub=sm.group(1), date=mm.group(1), kind=mm.group(2), day=int(mm.group(3)),
                         asset_id=a["asset_id"], size=a["size"], path=p))
    return rows

# ----------------------------- streaming read: per-trial evoked maps + kinematics -----------------------------
def read_task_session(asset_id):
    """Stream one task session. Build per-trial peri-pull evoked maps (blue & UV, 44-dim) +
    kinematics (reaction_time, peak lever displacement, mean motion) + outcome. Discards the
    raw timeseries immediately -- returns only compact per-trial arrays."""
    url = s3url(asset_id)
    rf = remfile.File(url)
    with h5py.File(rf, "r") as h:
        blue = np.asarray(h["processing/ophys/DfOverF/dFF/data"][:], float)    # T x 44
        uv = np.asarray(h["processing/ophys/DfOverF/dFF_V/data"][:], float)     # T x 44
        ts = np.asarray(h["processing/ophys/DfOverF/dFF/timestamps"][:], float)
        tr = h["intervals/trials"]
        po = np.asarray(tr["pull_onset"][:], float)
        rt = np.asarray(tr["reaction_time"][:], float)
        oc = np.array([x.decode() if isinstance(x, (bytes, bytearray)) else str(x)
                       for x in tr["trial_outcome"][:]])
        lev = np.asarray(h["processing/downsampled/lever/data"][:], float) \
            if "processing/downsampled/lever/data" in h else np.zeros(blue.shape[0])
        motion = np.asarray(h["processing/downsampled/motion/data"][:], float) \
            if "processing/downsampled/motion/data" in h else np.zeros(blue.shape[0])
        try:
            roin = [x.decode() if isinstance(x, (bytes, bytearray)) else str(x)
                    for x in h["processing/ophys/ImageSegmentation/ROIs/roi_name"][:]]
        except Exception:
            roin = None
    _streamed_bytes[0] += blue.nbytes + uv.nbytes
    R = blue.shape[1]
    maps_b = []; maps_u = []; kin_rt = []; kin_lev = []; kin_mot = []; outs = []
    for i, p in enumerate(po):
        if not np.isfinite(p):
            continue
        bi = np.searchsorted(ts, p + BASE_WIN[0]); bj = np.searchsorted(ts, p + BASE_WIN[1])
        ei = np.searchsorted(ts, p + EVO_WIN[0]);  ej = np.searchsorted(ts, p + EVO_WIN[1])
        if bi < 0 or ej >= len(ts) or bj <= bi or ej <= ei:
            continue
        base_b = blue[bi:bj].mean(0); evo_b = blue[ei:ej].mean(0)
        base_u = uv[bi:bj].mean(0);   evo_u = uv[ei:ej].mean(0)
        mb = evo_b - base_b; mu = evo_u - base_u
        if not (np.all(np.isfinite(mb)) and np.all(np.isfinite(mu))):
            continue
        lv = lev[ei:ej]; peak = float(np.max(lv) - np.min(lv)) if lv.size else np.nan
        mot = float(np.nanmean(np.abs(motion[ei:ej]))) if (ej > ei) else np.nan
        maps_b.append(mb); maps_u.append(mu)
        kin_rt.append(float(rt[i]) if np.isfinite(rt[i]) else np.nan)
        kin_lev.append(peak); kin_mot.append(mot); outs.append(str(oc[i]))
    return dict(maps_b=np.array(maps_b), maps_u=np.array(maps_u),
                rt=np.array(kin_rt, float), lev=np.array(kin_lev, float),
                mot=np.array(kin_mot, float), out=np.array(outs),
                n_trials=int(len(maps_b)), R=int(R), roin=roin)

def parallel(tasks, fn):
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
def ridge_fit(X, y, lam=5.0):
    X = np.asarray(X, float); y = np.asarray(y, float)
    n, d = X.shape
    mu = X.mean(0); sd = X.std(0) + 1e-9
    Xs = np.column_stack([np.ones(n), (X - mu) / sd])
    A = Xs.T @ Xs + lam * np.eye(d + 1); A[0, 0] -= lam
    w = np.linalg.solve(A, Xs.T @ y)
    return dict(w=w, mu=mu, sd=sd, ymean=float(y.mean()))

def ridge_pred(m, X):
    X = np.asarray(X, float)
    Xs = np.column_stack([np.ones(len(X)), (X - m["mu"]) / m["sd"]])
    return Xs @ m["w"]

def r2_oos(y_true, y_pred, y_train_mean):
    y_true = np.asarray(y_true, float); y_pred = np.asarray(y_pred, float)
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - y_train_mean) ** 2)
    return float(1 - ss_res / (ss_tot + 1e-12))

def pearson(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 3 or a[ok].std() < 1e-12 or b[ok].std() < 1e-12:
        return float("nan")
    return float(np.corrcoef(a[ok], b[ok])[0, 1])

def zscore_cols(X):
    X = np.asarray(X, float)
    return (X - X.mean(0)) / (X.std(0) + 1e-9)

# ----------------------------- main -----------------------------
def main():
    result = {
        "experiment": "EXP-LEARN02",
        "title": "A better biological learning target: single-trial task-EVOKED cortical maps & movement "
                 "kinematics (DANDI 001425 BraiDyn-BC) -- GATE + (if passed) learned-state checkpoint",
        "date": "2026-11-17",
        "prd": "v2.3 Program E / Continuation Workstream C",
        "follows": "EXP-LEARN01 (negative: coarse day-success-rate near-unpredictable, drift-dominated latent)",
        "evidence_class_ceiling": "held_out_biological_prediction + cross_session_biological_generalization",
        "not_claimed": ["causal_biological_validation", "individual_specific_memory_state_preservation",
                        "single_neuron_or_synaptic", "memory_engram", "mind_upload"],
        "scope": "mesoscale 44-region wide-field dF/F; motor-skill learning; observational (no perturbation).",
        "seed": SEED, "dandiset": f"DANDI:{DANDISET}", "version": VER, "license": "CC-BY-4.0",
    }

    # behavioural learner status from the VERIFIED LEARN01 gate
    beh_by_sub = {}
    try:
        l01 = json.load(open(L01_RESULT))
        for r in l01["gate"]["per_subject"]:
            beh_by_sub[r["subject"]] = dict(
                sr_gain=r.get("sr_gain"), rt_gain=r.get("rt_gain"),
                learner=bool(r.get("learns_sr") or r.get("learns_rt") or r.get("learns_slope")))
        result["behaviour_source"] = "reused from EXP-LEARN01 verified gate (result_learn01.json)"
    except Exception as e:
        result["behaviour_source"] = f"LEARN01 gate unavailable ({e!r}); learner labels use provided subset"
        for s in LEARNER_SUBS:    beh_by_sub[s] = dict(sr_gain=None, rt_gain=None, learner=True)
        for s in NONLEARNER_SUBS: beh_by_sub[s] = dict(sr_gain=None, rt_gain=None, learner=False)

    idx = build_index()
    def sess(sub, kind):
        return sorted([r for r in idx if r["sub"] == sub and r["kind"] == kind], key=lambda r: r["day"])

    # pick nearest-available target days per subject
    load_tasks = []
    chosen = {}
    for s in MODEL_SUBS:
        ts = sess(s, "task")
        avail = {r["day"]: r for r in ts}
        days = []
        for td in TARGET_DAYS:
            if not avail:
                break
            nd = min(avail, key=lambda x: abs(x - td))
            if nd not in days:
                days.append(nd)
        days = sorted(days)
        chosen[s] = days
        for d in days:
            load_tasks.append(((s, d), avail[d]["asset_id"]))
    result["model_subjects"] = MODEL_SUBS
    result["chosen_days_per_subject"] = chosen
    result["n_sessions_requested"] = len(load_tasks)

    # feature cache: compact DERIVED per-trial evoked maps/kinematics only (~few MB, NOT raw data,
    # NEVER committed) so the analysis can be iterated offline without re-streaming. Set
    # LEARN02_USE_CACHE=1 to reuse; default re-streams.
    import pickle
    CACHE = "/tmp/learn02_sessions_cache.pkl"
    if os.environ.get("LEARN02_USE_CACHE") == "1" and os.path.exists(CACHE):
        blob = pickle.load(open(CACHE, "rb"))
        sessions = blob["sessions"]; roin = blob["roin"]; _streamed_bytes[0] = blob["streamed"]
        result["cache_used"] = True
    else:
        S = parallel(load_tasks, read_task_session)
        sessions = {k: v for k, v in S.items()
                    if isinstance(v, dict) and "__error__" not in v and v["n_trials"] >= 8}
        roin = next((v["roin"] for v in sessions.values() if v.get("roin")), None)
        try:
            pickle.dump(dict(sessions=sessions, roin=roin, streamed=_streamed_bytes[0]),
                        open(CACHE, "wb"))
        except Exception:
            pass
        result["cache_used"] = False
    # deterministic iteration order (network completion order must NOT affect rng-based CV splits)
    sessions = {k: sessions[k] for k in sorted(sessions)}
    result["n_sessions_loaded"] = len(sessions)
    result["roi_names"] = roin

    if len(sessions) < 6:
        result["verdict"] = "GATE INCONCLUSIVE: insufficient sessions streamed within budget."
        result["gate_pass"] = False
        _finalize(result); return result

    # forelimb / motor region indices (where the lever-pull evoked response lives)
    FL_KEYS = ("MOp", "MOs", "SSp_ul", "SSp_ll", "SSp_tr", "SSp_un")
    if roin:
        fl_idx = [i for i, n in enumerate(roin) if any(n.startswith(k) for k in FL_KEYS)]
    else:
        fl_idx = list(range(44))
    fl_idx = np.array(fl_idx if fl_idx else list(range(len(next(iter(sessions.values()))["maps_b"][0]))))

    # =================================================================
    # GATE (a) SIGNAL above trivial baselines
    # =================================================================
    # (a1) evoked-map split-half reliability per session vs trial-shuffle null
    rel_true = []; rel_null = []; amp_fl = {}; amp_fl_uv = {}
    for (s, d), v in sessions.items():
        M = v["maps_b"]; n = len(M)
        perm = rng.permutation(n); half = n // 2
        m1 = M[perm[:half]].mean(0); m2 = M[perm[half:]].mean(0)
        rel_true.append(pearson(m1, m2))
        # null: shuffle the SIGN/structure by permuting regions independently per half (destroys spatial corr)
        m1n = m1.copy(); m2n = m2[rng.permutation(len(m2))]
        rel_null.append(pearson(m1n, m2n))
        amp_fl[(s, d)] = float(np.linalg.norm(M.mean(0)[fl_idx]))
        amp_fl_uv[(s, d)] = float(np.linalg.norm(v["maps_u"].mean(0)[fl_idx]))
    a1 = dict(mean_split_half_map_r=float(np.nanmean(rel_true)),
              mean_region_shuffled_null_r=float(np.nanmean(rel_null)),
              n_sessions=len(rel_true))

    # (a2) single-trial kinematic decoding from the 44-region blue evoked map, held-out TRIALS
    #      (interleaved 2-fold within each session), pooled; vs label-shuffle null.
    def within_session_decode(kin_name):
        yt_all = []; yp_all = []; ym_all = []; yp_shuf = []
        for (s, d), v in sessions.items():
            M = v["maps_b"]; y = v[kin_name].astype(float)
            ok = np.isfinite(y)
            if ok.sum() < 16 or np.nanstd(y[ok]) < 1e-9:
                continue
            M = M[ok]; y = y[ok]; n = len(y)
            order = rng.permutation(n)
            fold = np.zeros(n, bool); fold[order[::2]] = True  # interleaved
            for tr_mask in (fold, ~fold):
                te_mask = ~tr_mask
                if tr_mask.sum() < 8 or te_mask.sum() < 4:
                    continue
                m = ridge_fit(M[tr_mask], y[tr_mask])
                pred = ridge_pred(m, M[te_mask])
                yt_all.append(y[te_mask]); yp_all.append(pred); ym_all.append(np.full(te_mask.sum(), m["ymean"]))
                # shuffle null: permute training labels
                ms = ridge_fit(M[tr_mask], y[tr_mask][rng.permutation(tr_mask.sum())])
                yp_shuf.append(ridge_pred(ms, M[te_mask]))
        if not yt_all:
            return None
        yt = np.concatenate(yt_all); yp = np.concatenate(yp_all); ym = np.concatenate(ym_all)
        ys = np.concatenate(yp_shuf)
        return dict(r2=r2_oos(yt, yp, float(np.mean(ym))), r=pearson(yt, yp),
                    shuffle_r2=r2_oos(yt, ys, float(np.mean(ym))), n=int(len(yt)))
    dec_lev = within_session_decode("lev")
    dec_rt = within_session_decode("rt")
    a2 = dict(peak_lever=dec_lev, reaction_time=dec_rt)

    gate_a = dict(
        evoked_map_reliability=a1,
        single_trial_kinematic_decode_heldout_trials=a2,
        interpretation="evoked map must be reliable (split-half r >> region-shuffle null) AND at least one "
                       "single-trial kinematic must decode held-out with R2>0 above a label-shuffle null.",
    )
    a_signal = (a1["mean_split_half_map_r"] > 0.5 and a1["mean_split_half_map_r"] > a1["mean_region_shuffled_null_r"] + 0.2)
    best_kin = None; best_r2 = -1e9
    for nm, dd in a2.items():
        if dd and dd["r2"] > best_r2:
            best_r2 = dd["r2"]; best_kin = nm
    a_decode = (best_kin is not None and a2[best_kin]["r2"] > 0 and
                a2[best_kin]["r2"] > a2[best_kin]["shuffle_r2"] + 0.02)
    gate_a["PASS"] = bool(a_signal and a_decode)
    gate_a["best_kinematic"] = best_kin
    result["GATE_a_signal"] = gate_a

    # =================================================================
    # GATE (b) train/test separation: held-out SESSIONS + leave-subject-out
    # =================================================================
    # cross-session: for each subject with >=2 sessions, train decoder on earliest day, predict
    # single-trial kinematics on the LATEST day (genuinely held-out session). Pooled R2.
    KINMAP = {"peak_lever": "lev", "reaction_time": "rt"}
    kin = KINMAP.get(best_kin, "lev")

    def cross_session(kin_key):
        """Train on a subject's EARLIER days (pooled), predict single-trial kinematics on the
        subject's LATEST (held-out) day. Pooled across subjects."""
        yt = []; yp = []; ym = []
        for s in MODEL_SUBS:
            ds = sorted([d for (ss, d) in sessions if ss == s])
            if len(ds) < 2:
                continue
            trd = ds[:-1]; ted = ds[-1]
            Mtr = []; ytr = []
            for d in trd:
                v = sessions[(s, d)]; y = v[kin_key].astype(float); ok = np.isfinite(y)
                if ok.sum():
                    Mtr.append(v["maps_b"][ok]); ytr.append(y[ok])
            if not Mtr:
                continue
            Mtr = np.vstack(Mtr); ytr = np.concatenate(ytr)
            te = sessions[(s, ted)]; yte = te[kin_key].astype(float); okte = np.isfinite(yte)
            if len(ytr) < 20 or okte.sum() < 6 or np.std(ytr) < 1e-9:
                continue
            m = ridge_fit(Mtr, ytr); pred = ridge_pred(m, te["maps_b"][okte])
            yt.append(yte[okte]); yp.append(pred); ym.append(np.full(okte.sum(), m["ymean"]))
        if not yt:
            return None
        yt = np.concatenate(yt); yp = np.concatenate(yp); ym = np.concatenate(ym)
        return dict(r2=r2_oos(yt, yp, float(np.mean(ym))), r=pearson(yt, yp), n=int(len(yt)))

    cs = {"reaction_time": cross_session("rt"), "peak_lever": cross_session("lev")}

    # leave-subject-out generic decoder (pool all trials, predict a held-out subject's trials)
    def loso_decode(kin_key):
        allM = []; ally = []; allsub = []
        for (s, d), v in sessions.items():
            y = v[kin_key].astype(float); ok = np.isfinite(y)
            for i in np.where(ok)[0]:
                allM.append(v["maps_b"][i]); ally.append(y[i]); allsub.append(s)
        allM = np.array(allM); ally = np.array(ally, float); allsub = np.array(allsub)
        yt = []; yp = []; ym = []
        for s in np.unique(allsub):
            tr = allsub != s; te = allsub == s
            if tr.sum() < 20 or te.sum() < 6:
                continue
            m = ridge_fit(allM[tr], ally[tr]); pred = ridge_pred(m, allM[te])
            yt.append(ally[te]); yp.append(pred); ym.append(np.full(te.sum(), m["ymean"]))
        if not yt:
            return None
        yt = np.concatenate(yt); yp = np.concatenate(yp); ym = np.concatenate(ym)
        return dict(r2=r2_oos(yt, yp, float(np.mean(ym))), r=pearson(yt, yp), n=int(len(yt)))

    loso = {"reaction_time": loso_decode("rt"), "peak_lever": loso_decode("lev")}
    # best cross-session kinematic
    best_cs_r2 = max([v["r2"] for v in cs.values() if v] or [-1e9])
    # held-out-TRIALS signal already established in (a)
    held_out_trials_ok = bool(result["GATE_a_signal"]["PASS"])
    gate_b = dict(
        held_out_trials_signal=held_out_trials_ok,
        cross_session_held_out=cs, leave_subject_out=loso,
        best_cross_session_r2=best_cs_r2,
        interpretation="two real splits: (i) held-out TRIALS (established in (a)) and (ii) held-out SESSIONS "
                       "(train earlier days -> predict the LATEST day) + leave-SUBJECT-out. For a persistent-state "
                       "experiment the target must generalize to a held-out SESSION (R2>0), not just held-out trials.",
    )
    # PASS requires BOTH a real held-out-trial split with signal AND cross-session generalization (R2>0 for >=1 kinematic)
    gate_b["PASS"] = bool(held_out_trials_ok and best_cs_r2 > 0)
    result["GATE_b_separation"] = gate_b

    # =================================================================
    # GATE (c) genuine learning / ADAPTATION distinction across the trajectory
    # =================================================================
    # per subject: slope of forelimb evoked-map amplitude vs day (blue) and the UV drift surrogate.
    slopes_b = {}; slopes_uv = {}; per_sub_c = []
    for s in MODEL_SUBS:
        ds = sorted([d for (ss, d) in sessions if ss == s])
        if len(ds) < 3:
            continue
        x = np.array(ds, float)
        yb = np.array([amp_fl[(s, d)] for d in ds]); yu = np.array([amp_fl_uv[(s, d)] for d in ds])
        # normalize amplitude by the subject's day-0ish level to compare slopes across subjects (fractional)
        sb = float(np.polyfit(x, yb / (yb.mean() + 1e-9), 1)[0])
        su = float(np.polyfit(x, yu / (yu.mean() + 1e-9), 1)[0])
        slopes_b[s] = sb; slopes_uv[s] = su
        per_sub_c.append(dict(subject=s, learner=beh_by_sub.get(s, {}).get("learner"),
                              sr_gain=beh_by_sub.get(s, {}).get("sr_gain"),
                              blue_amp_slope=sb, uv_amp_slope=su, days=ds))
    learn_slopes = [slopes_b[s] for s in slopes_b if beh_by_sub.get(s, {}).get("learner")]
    nonl_slopes  = [slopes_b[s] for s in slopes_b if beh_by_sub.get(s, {}).get("learner") is False]
    # tracking: does the neural blue slope correlate with behavioural sr_gain across subjects?
    sg = []; nb = []
    for s in slopes_b:
        g = beh_by_sub.get(s, {}).get("sr_gain")
        if g is not None and np.isfinite(g):
            sg.append(g); nb.append(slopes_b[s])
    track_r = pearson(nb, sg) if len(sg) >= 4 else None
    # drift control (AMPLITUDE metric): blue across-day change should EXCEED UV isosbestic across-day change
    blue_abs = float(np.nanmean([abs(slopes_b[s]) for s in slopes_b]))
    uv_abs = float(np.nanmean([abs(slopes_uv[s]) for s in slopes_uv]))

    # ---- drift-ROBUST learning metrics (amplitude/bleaching-invariant) ----
    # (c2) PATTERN-shape change: unit-normalize each day's map (removes global bleaching scaling);
    #      slope across days of the map's correlation to the subject's first-day pattern. A learning
    #      reorganization shows in blue; pure drift (UV) scales amplitude but not normalized pattern.
    def unit(v):
        n = np.linalg.norm(v); return v / (n + 1e-12)
    pat_slope_b = {}; pat_slope_u = {}
    # (c3) per-day DECODABILITY (scale-invariant): within-session held-out-trial R2 decoding RT.
    def day_decodability(v):
        M = v["maps_b"]; y = v["rt"].astype(float); ok = np.isfinite(y)
        if ok.sum() < 16 or np.nanstd(y[ok]) < 1e-9:
            return np.nan
        M = M[ok]; y = y[ok]; n = len(y)
        order = rng.permutation(n); fold = np.zeros(n, bool); fold[order[::2]] = True
        yt = []; yp = []; ym = []
        for trm in (fold, ~fold):
            tem = ~trm
            if trm.sum() < 8 or tem.sum() < 4:
                continue
            m = ridge_fit(M[trm], y[trm]); yt.append(y[tem]); yp.append(ridge_pred(m, M[tem]))
            ym.append(np.full(tem.sum(), m["ymean"]))
        if not yt:
            return np.nan
        return r2_oos(np.concatenate(yt), np.concatenate(yp), float(np.mean(np.concatenate(ym))))
    dec_slope = {}
    for s in MODEL_SUBS:
        ds = sorted([d for (ss, d) in sessions if ss == s])
        if len(ds) < 3:
            continue
        x = np.array(ds, float)
        t_b = unit(sessions[(s, ds[0])]["maps_b"].mean(0)); t_u = unit(sessions[(s, ds[0])]["maps_u"].mean(0))
        cb = np.array([pearson(unit(sessions[(s, d)]["maps_b"].mean(0)), t_b) for d in ds])
        cu = np.array([pearson(unit(sessions[(s, d)]["maps_u"].mean(0)), t_u) for d in ds])
        pat_slope_b[s] = float(np.polyfit(x, cb, 1)[0]); pat_slope_u[s] = float(np.polyfit(x, cu, 1)[0])
        dv = np.array([day_decodability(sessions[(s, d)]) for d in ds])
        if np.isfinite(dv).sum() >= 3:
            xok = x[np.isfinite(dv)]; dvok = dv[np.isfinite(dv)]
            dec_slope[s] = float(np.polyfit(xok, dvok, 1)[0])
    # drift-robust magnitudes: blue PATTERN change vs UV PATTERN change
    pat_blue_abs = float(np.nanmean([abs(pat_slope_b[s]) for s in pat_slope_b])) if pat_slope_b else None
    pat_uv_abs = float(np.nanmean([abs(pat_slope_u[s]) for s in pat_slope_u])) if pat_slope_u else None
    # does a drift-robust metric TRACK behaviour across subjects?
    def track_vs_srgain(dct):
        xs = []; ys = []
        for s in dct:
            g = beh_by_sub.get(s, {}).get("sr_gain")
            if g is not None and np.isfinite(g):
                xs.append(g); ys.append(dct[s])
        return pearson(ys, xs) if len(xs) >= 4 else None
    pat_track_r = track_vs_srgain(pat_slope_b)
    dec_track_r = track_vs_srgain(dec_slope)

    gate_c = dict(
        amplitude_metric=dict(
            per_subject=per_sub_c,
            mean_blue_amp_slope_learners=float(np.nanmean(learn_slopes)) if learn_slopes else None,
            mean_blue_amp_slope_nonlearners=float(np.nanmean(nonl_slopes)) if nonl_slopes else None,
            n_learners=len(learn_slopes), n_nonlearners=len(nonl_slopes),
            neural_amp_slope_vs_srgain_r=track_r,
            blue_mean_abs_slope=blue_abs, uv_mean_abs_slope=uv_abs,
            blue_exceeds_uv_drift=bool(blue_abs > uv_abs),
            note="AMPLITUDE change is bleaching-prone; reported but NOT load-bearing for the verdict.",
        ),
        pattern_metric_drift_robust=dict(
            blue_pattern_change_abs=pat_blue_abs, uv_pattern_change_abs=pat_uv_abs,
            blue_exceeds_uv=bool(pat_blue_abs is not None and pat_uv_abs is not None and pat_blue_abs > pat_uv_abs),
            pattern_slope_vs_srgain_r=pat_track_r,
        ),
        decodability_metric_scale_invariant=dict(
            decodability_slope_vs_srgain_r=dec_track_r, n_subjects=len(dec_slope),
        ),
        interpretation="a GENUINE learning distinction must (i) track the behavioural curve / differ by learner "
                       "status on a DRIFT-ROBUST metric (amplitude-normalized pattern change or scale-invariant "
                       "decodability change) AND (ii) exceed the UV-isosbestic surrogate -- else it is the LEARN01 "
                       "amplitude/bleaching drift confound riding the across-day axis.",
    )
    # verdict: require a drift-ROBUST learning signal (not the bleaching-prone amplitude) that tracks behaviour
    # AND beats UV. The amplitude metric alone (track r=0.68) FAILS the UV drift control and is not credited.
    robust_tracks = ((pat_track_r is not None and abs(pat_track_r) > 0.3) or
                     (dec_track_r is not None and abs(dec_track_r) > 0.3))
    robust_beats_uv = bool(pat_blue_abs is not None and pat_uv_abs is not None and pat_blue_abs > pat_uv_abs)
    gate_c["PASS"] = bool(robust_tracks and robust_beats_uv)
    result["GATE_c_learning_distinction"] = gate_c

    # =================================================================
    # GATE (d) materially differs from LEARN01
    # =================================================================
    result["GATE_d_differs_from_learn01"] = dict(
        learn01_target="coarse per-day success-RATE (1 scalar/session); all held-out absolute R2<=0 (near-unpredictable)",
        learn02_target="single-trial task-EVOKED 44-region dF/F map + movement kinematics (trial-resolved, reliable)",
        structural_difference=True,
        evidence="LEARN02 target shows evoked-map split-half r=%.3f and held-out single-trial decode R2=%.3f (>0); "
                 "LEARN01 target had no held-out model beating the mean." % (
                     a1["mean_split_half_map_r"], best_r2),
        PASS=bool(best_r2 > 0 and a1["mean_split_half_map_r"] > 0.5),
    )

    # =================================================================
    # GATE (e) relevance to PERSISTENT neural state
    # =================================================================
    # cross-session reproducibility of the subject evoked map + cross-session subject identifiability.
    sub_day_maps = {}
    for (s, d), v in sessions.items():
        sub_day_maps[(s, d)] = v["maps_b"].mean(0)
    # within-subject across-day map correlation (reproducibility of the subject's representation)
    within_r = []
    for s in MODEL_SUBS:
        ds = sorted([d for (ss, d) in sessions if ss == s])
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                within_r.append(pearson(sub_day_maps[(s, ds[i])], sub_day_maps[(s, ds[j])]))
    # cross-subject map correlation (baseline: how similar are maps across different subjects)
    keys = list(sub_day_maps)
    cross_r = []
    for i in range(len(keys)):
        for j in range(i + 1, len(keys)):
            if keys[i][0] != keys[j][0]:
                cross_r.append(pearson(sub_day_maps[keys[i]], sub_day_maps[keys[j]]))
    # cross-session subject identifiability: leave-one-session-out nearest-subject-template (by map corr)
    correct = 0; total = 0
    for (s, d) in keys:
        others = {k: m for k, m in sub_day_maps.items() if k != (s, d)}
        templ = {}
        for (ss, dd), m in others.items():
            templ.setdefault(ss, []).append(m)
        templ = {ss: np.mean(ms, 0) for ss, ms in templ.items()}
        q = sub_day_maps[(s, d)]
        pred = max(templ, key=lambda ss: pearson(q, templ[ss]))
        correct += int(pred == s); total += 1
    ident_acc = correct / total if total else None
    chance = 1.0 / len(set(k[0] for k in keys)) if keys else None
    gate_e = dict(
        within_subject_across_day_map_r=float(np.nanmean(within_r)) if within_r else None,
        cross_subject_map_r=float(np.nanmean(cross_r)) if cross_r else None,
        cross_session_subject_identifiability_acc=ident_acc, chance=chance, n_queries=total,
        interpretation="the evoked map is a SESSION-level property measured on separate days; if it is reproducible "
                       "within subject across days AND identifies the subject across sessions above chance, it reflects "
                       "a PERSISTENT subject-specific cortical representation (not a within-session transient).",
    )
    gate_e["PASS"] = bool(within_r and ident_acc is not None and chance is not None and
                          np.nanmean(within_r) > 0.5 and ident_acc > 1.5 * chance)
    result["GATE_e_persistence"] = gate_e

    # ----------------------------- GATE VERDICT -----------------------------
    gates = {k: result[k]["PASS"] for k in
             ["GATE_a_signal", "GATE_b_separation", "GATE_c_learning_distinction",
              "GATE_d_differs_from_learn01", "GATE_e_persistence"]}
    gate_pass = all(gates.values())
    result["gate_summary"] = gates
    result["gate_pass"] = bool(gate_pass)

    if not gate_pass:
        failed = [k for k, v in gates.items() if not v]
        result["verdict"] = ("GATE FAILED (" + ", ".join(failed) + ") -> STOP: STEP 2 experiment NOT run. "
                             "Evidence gap recorded; no learning claim manufactured.")
        _finalize(result); return result

    # =================================================================
    # STEP 2 - checkpoint WITH vs WITHOUT a persistent per-subject learned-state latent
    # predict genuinely WITHHELD LATER single-trial kinematics
    # =================================================================
    result["step2"] = run_step2(sessions, MODEL_SUBS, kin, beh_by_sub, fl_idx, amp_fl, amp_fl_uv)

    s2 = result["step2"]
    result["verdict"] = s2["verdict"]
    _finalize(result)
    return result


def run_step2(sessions, MODEL_SUBS, kin, beh_by_sub, fl_idx, amp_fl, amp_fl_uv):
    """Does a persistent per-subject learned-state calibration (from EARLIER days) improve prediction
    of genuinely WITHHELD LATER-day single-trial kinematics, beyond a subject-GENERIC decoder --
    and does it survive the UV-drift / session-index-decoy / subject-permutation / curve-shape controls?

    WITHOUT: subject-generic ridge decoder (trained on OTHER subjects, all days) -> predict target
             subject's LATER-day trials.  No knowledge of the subject's own learned state.
    WITH:    WITHOUT + a per-subject learned-state correction fit on the subject's EARLIER days only
             (a calibration of the generic decoder to the subject's persistent evoked-map/kinematic
             offset). Applied to the withheld LATER days.
    Controls: UV-surrogate correction (drift), session-index decoy, subject-permuted correction,
             curve-shape (does the correction magnitude track behaviour vs day-index)."""
    # assemble per (subject, day) trial blocks
    blocks = {}
    for (s, d), v in sessions.items():
        y = v[kin].astype(float); ok = np.isfinite(y)
        if ok.sum() >= 8:
            blocks[(s, d)] = dict(M=v["maps_b"][ok], Mu=v["maps_u"][ok], y=y[ok], day=d, sub=s)
    subs = [s for s in MODEL_SUBS if len([1 for (ss, d) in blocks if ss == s]) >= 2]

    def subject_split(s):
        ds = sorted([d for (ss, d) in blocks if ss == s])
        k = len(ds)
        early = ds[:max(1, k // 2)]; later = ds[max(1, k // 2):]
        return early, later

    # generic decoder trained on ALL OTHER subjects (all their days)
    def generic_decoder(exclude_sub, use_uv=False):
        Ms = []; ys = []
        for (s, d), b in blocks.items():
            if s == exclude_sub:
                continue
            Ms.append(b["Mu"] if use_uv else b["M"]); ys.append(b["y"])
        if not Ms:
            return None
        return ridge_fit(np.vstack(Ms), np.concatenate(ys))

    def learned_state_correction(s, early_days, use_uv=False, decoy=False, perm_sub=None):
        """Scalar+linear calibration fit on EARLIER days only. Returns a fn mapping a later-day
        map-row -> additive correction. decoy: use day index only. perm_sub: borrow another
        subject's early-day correction (subject-permutation control)."""
        src = perm_sub if perm_sub is not None else s
        rows = [b for (ss, d), b in blocks.items() if ss == src and d in
                (early_days if perm_sub is None else sorted([dd for (xx, dd) in blocks if xx == src])[:1 + 0])]
        if perm_sub is not None:
            rows = [b for (ss, d), b in blocks.items() if ss == src]
            edays = sorted(set(b["day"] for b in rows))
            edays = edays[:max(1, len(edays) // 2)]
            rows = [b for b in rows if b["day"] in edays]
        if not rows:
            return lambda M, day: 0.0
        gen = generic_decoder(src if perm_sub is None else s, use_uv=use_uv)
        if gen is None:
            return lambda M, day: 0.0
        # residual of generic decoder on the source subject's EARLY days
        Me = np.vstack([r["Mu"] if use_uv else r["M"] for r in rows])
        ye = np.concatenate([r["y"] for r in rows])
        resid = ye - ridge_pred(gen, Me)
        if decoy:
            # correction is a pure function of day-index (session ramp), not neural state
            de = np.concatenate([np.full(len(r["y"]), r["day"], float) for r in rows])
            A = np.column_stack([np.ones(len(de)), de])
            coef, *_ = np.linalg.lstsq(A, resid, rcond=None)
            return lambda M, day: float(coef[0] + coef[1] * day)
        # per-subject bias + low-dim forelimb map correction (persistent learned-state)
        bias = float(np.mean(resid))
        Xfl = zscore_cols(Me[:, fl_idx])
        try:
            w, *_ = np.linalg.lstsq(np.column_stack([np.ones(len(resid)), Xfl]), resid, rcond=None)
            mu = Me[:, fl_idx].mean(0); sd = Me[:, fl_idx].std(0) + 1e-9
            def corr(M, day):
                xr = (np.atleast_2d(M)[:, fl_idx] - mu) / sd
                return float((np.column_stack([np.ones(len(xr)), xr]) @ w)[0])
            return corr
        except Exception:
            return lambda M, day: bias

    def eval_scheme(use_uv=False, decoy=False, permute=False, with_state=True):
        yt = []; yp = []; ym = []
        uniq = subs
        permmap = {s: t for s, t in zip(uniq, rng.permutation(uniq))} if permute else None
        for s in uniq:
            early, later = subject_split(s)
            gen = generic_decoder(s, use_uv=use_uv)
            if gen is None:
                continue
            corr = (learned_state_correction(
                        s, early, use_uv=use_uv, decoy=decoy,
                        perm_sub=(permmap[s] if permute else None))
                    if with_state else (lambda M, day: 0.0))
            for d in later:
                b = blocks.get((s, d))
                if b is None:
                    continue
                Mt = b["Mu"] if use_uv else b["M"]
                base = ridge_pred(gen, Mt)
                adj = np.array([corr(Mt[i:i + 1], d) for i in range(len(Mt))]) if with_state else 0.0
                pred = base + adj
                yt.append(b["y"]); yp.append(pred); ym.append(np.full(len(b["y"]), gen["ymean"]))
        if not yt:
            return None
        yt = np.concatenate(yt); yp = np.concatenate(yp); ym = np.concatenate(ym)
        return dict(r2=r2_oos(yt, yp, float(np.mean(ym))), r=pearson(yt, yp), n=int(len(yt)))

    without = eval_scheme(with_state=False)
    with_blue = eval_scheme(with_state=True)
    with_uv = eval_scheme(with_state=True, use_uv=True)
    with_decoy = eval_scheme(with_state=True, decoy=True)
    # subject-permutation control averaged over a few permutations
    perm_r2 = []
    for _ in range(20):
        r = eval_scheme(with_state=True, permute=True)
        if r:
            perm_r2.append(r["r2"])
    perm_mean = float(np.mean(perm_r2)) if perm_r2 else None

    wb = (with_blue["r2"] - without["r2"]) if (with_blue and without) else None
    wu = (with_blue["r2"] - with_uv["r2"]) if (with_blue and with_uv) else None
    wd = (with_blue["r2"] - with_decoy["r2"]) if (with_blue and with_decoy) else None
    wp = (with_blue["r2"] - perm_mean) if (with_blue and perm_mean is not None) else None

    # curve-shape: does the learned-state correction magnitude per subject track behaviour vs day?
    corr_mag = {}
    for s in subs:
        early, later = subject_split(s)
        c = learned_state_correction(s, early)
        b0 = blocks[(s, later[0])]["M"]
        corr_mag[s] = float(np.mean([abs(c(b0[i:i + 1], later[0])) for i in range(min(len(b0), 20))]))
    sg = []; cm = []
    for s in subs:
        g = beh_by_sub.get(s, {}).get("sr_gain")
        if g is not None and np.isfinite(g):
            sg.append(abs(g)); cm.append(corr_mag[s])
    curve_r = pearson(cm, sg) if len(sg) >= 4 else None

    step2 = dict(
        target=f"single-trial {kin} (movement kinematic) on genuinely WITHHELD LATER days",
        scheme="per subject: generic decoder trained on OTHER subjects; learned-state correction fit on the "
               "subject's EARLIER days only; evaluate on the subject's LATER (withheld) days.",
        WITHOUT_learned_state=without, WITH_learned_state_blue=with_blue,
        WITH_uv_drift_surrogate=with_uv, WITH_session_index_decoy=with_decoy,
        WITH_subject_permuted_mean_r2=perm_mean,
        with_minus_without_r2=wb, with_minus_uv_r2=wu, with_minus_decoy_r2=wd, with_minus_permuted_r2=wp,
        curve_shape_correction_vs_srgain_r=curve_r,
        n_model_subjects=len(subs),
    )
    # verdict
    helps = (wb is not None and wb > 0)
    beats_uv = (wu is not None and wu > 0)
    beats_decoy = (wd is not None and wd > 0)
    subject_specific = (wp is not None and wp > 0)
    tracks_curve = (curve_r is not None and curve_r > 0.3)
    npass = sum([beats_uv, beats_decoy, subject_specific, tracks_curve])
    if helps and beats_uv and beats_decoy and subject_specific and npass >= 3:
        verdict = ("STEP2 POSITIVE (within evidence ceiling): a persistent per-subject learned-state calibration "
                   "improves prediction of WITHHELD LATER single-trial kinematics beyond a subject-generic decoder "
                   "AND survives the UV-drift, session-index-decoy and subject-permutation controls. NOT causal, NOT "
                   "synaptic/engram, NOT memory preservation. INDEPENDENT REVIEW REQUIRED before acceptance.")
    elif helps and not (beats_uv and beats_decoy):
        verdict = ("STEP2 NEGATIVE / CONFOUNDED: the learned-state calibration helps numerically but is NOT separable "
                   "from the UV-isosbestic drift and/or session-index decoy. Reported as a MEANINGFUL negative "
                   "(target has real signal, unlike LEARN01), not a learning claim.")
    else:
        verdict = ("STEP2 NEGATIVE: a persistent per-subject learned-state calibration does NOT improve prediction of "
                   "withheld later single-trial kinematics beyond a subject-generic decoder. The single-trial "
                   "task-evoked map is strongly subject-/movement-driven but no ADDED persistent learned-state "
                   "component is recoverable at this mesoscale resolution/design. Honest negative (gate passed; "
                   "target has real signal).")
    step2["verdict"] = verdict
    return step2


def _finalize(result):
    result["runtime_s"] = round(elapsed(), 1)
    result["streamed_MB"] = round(_streamed_bytes[0] / 1e6, 1)
    result["streaming_note"] = ("Only analysis-ready DfOverF dF/F (blue+UV, ~38 MB/session) + tiny downsampled "
                                "lever/motion + trials streamed via remfile byte-range. Raw ~18 GB widefield stacks "
                                "NEVER materialized. No large data committed. No PII (subject = mouse).")
    json.dump(result, open(os.path.join(HERE, "result_learn02.json"), "w"), indent=1)
    print("verdict:", result.get("verdict", "")[:110])
    print("gate:", result.get("gate_summary"), "pass=", result.get("gate_pass"))
    print("streamed MB=%.1f runtime_s=%.1f sessions=%s" % (
        _streamed_bytes[0] / 1e6, elapsed(), result.get("n_sessions_loaded")))


if __name__ == "__main__":
    main()
