#!/usr/bin/env python
"""EXP-CIRCUIT-RECON runner (rev2): deterministic Tsodyks-Markram STP
TM-generalization / reconstruction-fidelity benchmark on HELD Allen SynPhys.

Primary (co-decisive) claim: per-connection own-fit TM beats the connection's
OWN-NEAREST-RAW-MEASUREMENT at reconstructing a WITHHELD stimulation regime
(normalized per-pulse profile), within the per-connection reliability ceiling.

Two co-primary EXTRAPOLATION endpoints:
  * FREQUENCY: fit {10,20,50} Hz induction -> predict 100 Hz induction (outside fit envelope).
      own-nearest = 50 Hz measured induction profile.
  * RECOVERY:  fit 50 Hz trains with recovery delay <=1 s -> predict 50 Hz, 4 s recovery.
      own-nearest = nearest measured recovery delay (2 s if present else 1 s).
Sanity check (labeled, NOT headline): 50 Hz interpolation (fit {20,100}->50).

Baselines, all normalized identically by the connection's own multi-repeat FIRST-PULSE
MEAN M1: own-TM, own-nearest-raw-measurement (co-decisive bar), population template
(leave-experiment-out TM params), within-type template (cre->cre, fallback cell_class),
static-weight floor (flat=1).

Metric: normalized-profile Pearson r (primary) + per-pulse RMSE (secondary).
Per-connection MDE from test-condition bootstrap reliability, computed BEFORE scoring;
below-detection (|RMSE_own - RMSE_nearest| < MDE) counted as a distinct bin.
Aggregate: experiment-grouped cluster bootstrap 95% CI on paired deltas.

CPU-only, checkpointed per connection (resumable). Writes results JSON (NOT committed).
"""
import pickle, json, os, time, sys
import numpy as np
from scipy.optimize import least_squares

CACHE = "${OBRI_DATA_DIR}/synphys/cache_circuit_recon/extract_v1.pkl"
OUT   = "${OBRI_DATA_DIR}/synphys/cache_circuit_recon/results_v1.pkl"
MANIFEST = "experiments/EXP-CIRCUIT-RECON/frozen_manifest.json"

MR = 5                 # min QC repeats per pulse (realistic Allen sampling)
NMSTART = 8            # TM multi-starts
BOOT_MDE = 300         # per-connection MDE bootstrap
SEED = 20261127
rng_global = np.random.default_rng(SEED)

# ----------------------- TM model -----------------------
def tm_shape(params, spk):
    """Normalized TM per-pulse shape u_n*R_n for spike times spk (seconds).
    params=(U, tau_rec, tau_fac). Returns vector u*R (len=len(spk))."""
    U, trec, tfac = params
    n = len(spk)
    uR = np.empty(n)
    u_prev = U; R_prev = 1.0
    uR[0] = u_prev * R_prev
    for i in range(1, n):
        dt = spk[i] - spk[i-1]
        u = U + u_prev*(1.0-U)*np.exp(-dt/tfac)
        R = 1.0 - (1.0 - R_prev*(1.0-u_prev))*np.exp(-dt/trec)
        uR[i] = u*R
        u_prev, R_prev = u, R
    return uR

def fit_tm(spk_list, meas_list):
    """Fit {U,tau_rec,tau_fac} (+ linear A solved analytically) across conditions.
    spk_list/meas_list: lists of (spike_times, measured_mean_amp) per condition.
    Returns best params (U,trec,tfac), A, final cost."""
    allmeas = np.concatenate(meas_list)
    def resid(p):
        shapes = [tm_shape(p, s) for s in spk_list]
        shp = np.concatenate(shapes)
        denom = np.dot(shp, shp)
        A = np.dot(shp, allmeas)/denom if denom > 0 else 0.0
        return A*shp - allmeas, A
    lb = np.array([0.01, 0.001, 0.001]); ub = np.array([0.99, 10.0, 10.0])
    best = None
    starts = [np.array([0.3,0.5,0.1]), np.array([0.5,0.2,0.05]), np.array([0.2,1.0,0.5]),
              np.array([0.7,0.1,0.02]), np.array([0.4,2.0,1.0]), np.array([0.15,0.3,0.3]),
              np.array([0.6,0.05,0.2]), np.array([0.3,0.8,0.01])][:NMSTART]
    for x0 in starts:
        try:
            r = least_squares(lambda p: resid(p)[0], x0, bounds=(lb,ub),
                              max_nfev=400, method="trf")
        except Exception:
            continue
        _, A = resid(r.x)
        c = np.sum(resid(r.x)[0]**2)
        if best is None or c < best[2]:
            best = (r.x, A, c)
    return best

# ----------------------- spike-time builders -----------------------
def spk_induction(f, n=8):
    return np.arange(n)/f

def spk_full(f, d, n_ind=8, n_rec=4):
    t = list(np.arange(n_ind)/f)
    t.append(t[-1] + d)
    for k in range(1, n_rec):
        t.append(t[-1] + 1.0/f)
    return np.array(t)

# ----------------------- per-connection data helpers -----------------------
def pooled_induction_mean(cond, f, pulses=range(8)):
    """Pool repeats across recovery delays at freq f; return per-pulse mean (NaN if <MR)."""
    acc = {p: [] for p in pulses}
    for (ff, rr), pd in cond.items():
        if ff != f: continue
        for p in pulses:
            if p in pd: acc[p].append(pd[p])
    out = []
    for p in pulses:
        v = np.concatenate(acc[p]) if acc[p] else np.array([])
        out.append(np.mean(v) if len(v) >= MR else np.nan)
    return np.array(out)

def pooled_induction_repeats(cond, f, pulses=range(8)):
    acc = {p: [] for p in pulses}
    for (ff, rr), pd in cond.items():
        if ff != f: continue
        for p in pulses:
            if p in pd: acc[p].append(pd[p])
    return {p: (np.concatenate(acc[p]) if acc[p] else np.array([])) for p in pulses}

def first_pulse_mean_global(cond):
    """M1 = connection's multi-repeat first-pulse mean across ALL conditions."""
    v = [pd[0] for (ff, rr), pd in cond.items() if 0 in pd]
    return np.mean(np.concatenate(v)) if v else np.nan

# ----------------------- metrics -----------------------
def pearson(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 3: return np.nan
    a, b = a[m], b[m]
    if np.std(a) < 1e-12 or np.std(b) < 1e-12: return np.nan
    return float(np.corrcoef(a, b)[0,1])

def rmse(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() < 1: return np.nan
    return float(np.sqrt(np.mean((a[m]-b[m])**2)))

# ----------------------- template pool -----------------------
def build_own_params(conns, cohort, endpoint):
    """Fit own-TM params for every cohort connection (donor pool for templates)."""
    params = {}
    for pid in cohort:
        info = conns[pid]; cond = info["cond"]
        fit = build_fit(cond, endpoint)
        if fit is None: continue
        res = fit_tm(fit[0], fit[1])
        if res is None: continue
        params[pid] = dict(p=res[0], exp=info["experiment_id"],
                           pre_cre=info["pre_cre"], post_cre=info["post_cre"],
                           pre_cls=info["pre_cls"], post_cls=info["post_cls"])
    return params

def build_fit(cond, endpoint):
    """Return (spk_list, meas_list) for the FIT conditions, or None."""
    if endpoint == "freq":
        spk_list, meas_list = [], []
        for f in (10.0, 20.0, 50.0):
            m = pooled_induction_mean(cond, f)
            if np.isnan(m).any(): return None
            spk_list.append(spk_induction(f)); meas_list.append(m)
        return spk_list, meas_list
    elif endpoint == "recov":
        f = 50.0
        shorts = sorted({r for (ff, r) in cond if ff == f and r <= 1.0
                         and len(cond[(f, r)].get(8, [])) >= MR})
        if len(shorts) < 2: return None
        spk_list, meas_list = [], []
        for d in shorts:
            pd = cond[(f, d)]
            prof = [np.mean(pd[p]) if (p in pd and len(pd[p]) >= MR) else np.nan
                    for p in range(12)]
            prof = np.array(prof)
            if np.isnan(prof).any(): return None
            spk_list.append(spk_full(f, d)); meas_list.append(prof)
        return spk_list, meas_list
    elif endpoint == "interp":  # sanity: fit 20,100 -> predict 50 (induction)
        spk_list, meas_list = [], []
        for f in (20.0, 100.0):
            m = pooled_induction_mean(cond, f)
            if np.isnan(m).any(): return None
            spk_list.append(spk_induction(f)); meas_list.append(m)
        return spk_list, meas_list

def test_spec(cond, endpoint):
    """Return (spk_test, measured_mean_profile, test_repeats_dict, nearest_profile_raw)."""
    if endpoint == "freq":
        m = pooled_induction_mean(cond, 100.0)
        if np.isnan(m).any(): return None
        reps = pooled_induction_repeats(cond, 100.0)
        near = pooled_induction_mean(cond, 50.0)  # nearest measured freq
        if np.isnan(near).any(): return None
        return spk_induction(100.0), m, reps, near
    elif endpoint == "recov":
        f = 50.0
        if (f, 4.0) not in cond: return None
        pd = cond[(f, 4.0)]
        prof = [np.mean(pd[p]) if (p in pd and len(pd[p]) >= MR) else np.nan for p in range(12)]
        prof = np.array(prof)
        if np.isnan(prof[8:12]).any(): return None
        reps = {p: np.asarray(pd.get(p, []), float) for p in range(12)}
        # nearest measured recovery: 2s if present else 1s
        near_d = None
        for cand in (2.0, 1.0, 0.5):
            if (f, cand) in cond and len(cond[(f, cand)].get(8, [])) >= MR:
                near_d = cand; break
        if near_d is None: return None
        pdn = cond[(f, near_d)]
        near = np.array([np.mean(pdn[p]) if (p in pdn and len(pdn[p]) >= MR) else np.nan
                         for p in range(12)])
        return spk_full(f, 4.0), prof, reps, near
    elif endpoint == "interp":
        m = pooled_induction_mean(cond, 50.0)
        if np.isnan(m).any(): return None
        reps = pooled_induction_repeats(cond, 50.0)
        near = pooled_induction_mean(cond, 20.0)
        if np.isnan(near).any(): return None
        return spk_induction(50.0), m, reps, near

def scored_pulses(endpoint):
    return list(range(8)) if endpoint in ("freq", "interp") else list(range(12))

# ----------------------- per-connection MDE -----------------------
def connection_mde(reps, M1, pulses, rng):
    """Bootstrap test-condition repeats -> noise floor RMSE on normalized profile."""
    full = []
    for p in pulses:
        v = reps.get(p, np.array([]))
        full.append(np.mean(v)/M1 if len(v) >= 1 else np.nan)
    full = np.array(full)
    boots = []
    for _ in range(BOOT_MDE):
        prof = []
        for p in pulses:
            v = reps.get(p, np.array([]))
            if len(v) < 1: prof.append(np.nan); continue
            bs = v[rng.integers(0, len(v), len(v))]
            prof.append(np.mean(bs)/M1)
        boots.append(np.array(prof))
    boots = np.array(boots)
    var = np.nanvar(boots, axis=0)
    mde = float(np.sqrt(np.nanmean(var))) if np.isfinite(var).any() else np.nan
    return mde, full

# ----------------------- main per-connection scoring -----------------------
def score_connection(pid, conns, own_params, endpoint, rng):
    info = conns[pid]; cond = info["cond"]
    M1 = first_pulse_mean_global(cond)
    if not np.isfinite(M1) or M1 == 0: return None
    fit = build_fit(cond, endpoint)
    ts = test_spec(cond, endpoint)
    if fit is None or ts is None: return None
    spk_test, meas, reps, near = ts
    pulses = scored_pulses(endpoint)

    # own TM fit
    res = fit_tm(fit[0], fit[1])
    if res is None: return None
    p_own, A_own, _ = res

    # normalized measured
    m_norm = (meas / M1)[pulses]

    # MDE (before reading model scores)
    mde, _full = connection_mde(reps, M1, pulses, rng)

    # predictions (normalized by M1, anchored at first-pulse=M1 scale)
    uR = tm_shape(p_own, spk_test)
    own_pred = (A_own * uR / M1)[pulses]
    near_pred = (near / M1)[pulses]
    static_pred = np.ones(len(pulses))

    # population template (leave-experiment-out): median params over other experiments
    exp = info["experiment_id"]
    donor = [d["p"] for q, d in own_params.items() if d["exp"] != exp]
    out = dict(pid=pid, endpoint=endpoint, exp=exp, stype=info["synapse_type"],
               M1=M1, mde=mde, n_pulses=len(pulses))
    if donor:
        pop_p = np.median(np.array(donor), axis=0)
        uRp = tm_shape(pop_p, spk_test)
        pop_pred = (uRp/uRp[0])[pulses]  # anchored first-pulse=1
    else:
        pop_pred = None
    # within-type template
    key = (info["pre_cre"], info["post_cre"])
    wt_donor = [d["p"] for q, d in own_params.items()
                if d["exp"] != exp and (d["pre_cre"], d["post_cre"]) == key
                and key[0] is not None and key[1] is not None]
    wt_src = "cre"
    if len(wt_donor) < 3:
        keyc = (info["pre_cls"], info["post_cls"])
        wt_donor = [d["p"] for q, d in own_params.items()
                    if d["exp"] != exp and (d["pre_cls"], d["post_cls"]) == keyc
                    and keyc[0] is not None and keyc[1] is not None]
        wt_src = "cell_class"
    if len(wt_donor) >= 3:
        wt_p = np.median(np.array(wt_donor), axis=0)
        uRw = tm_shape(wt_p, spk_test)
        wt_pred = (uRw/uRw[0])[pulses]
    else:
        wt_pred = None; wt_src = "none"

    def record(name, pred):
        if pred is None:
            out[f"r_{name}"] = np.nan; out[f"rmse_{name}"] = np.nan; return
        out[f"r_{name}"] = pearson(pred, m_norm)
        out[f"rmse_{name}"] = rmse(pred, m_norm)
    record("own", own_pred)
    record("near", near_pred)
    record("static", static_pred)
    record("pop", pop_pred)
    record("wt", wt_pred)
    out["wt_src"] = wt_src
    out["p_own"] = list(map(float, p_own))
    return out

# ----------------------- cohort selection -----------------------
def cohorts(conns):
    def f_ok(cond, f): return sum(len(pd.get(0, [])) for (ff,rr),pd in cond.items() if ff==f) >= MR
    def prof_ok(cond, f, pulses):
        reps = {}
        for (ff,rr),pd in cond.items():
            if ff!=f: continue
            for p in pulses: reps[p]=reps.get(p,0)+len(pd.get(p,[]))
        return all(reps.get(p,0) >= MR for p in pulses)
    freq=[]; recov=[]; interp=[]
    for pid, i in conns.items():
        cond = i["cond"]
        if all(f_ok(cond,f) for f in (10,20,50)) and prof_ok(cond,100,range(8)):
            freq.append(pid)
        # recovery
        shorts=[r for (ff,r) in cond if ff==50 and r<=1.0 and len(cond[(50,r)].get(8,[]))>=MR]
        if len(set(shorts))>=2 and (50,4.0) in cond and \
           all(len(cond[(50,4.0)].get(p,[]))>=MR for p in (8,9,10,11)):
            recov.append(pid)
        if all(f_ok(cond,f) for f in (20,100)) and prof_ok(cond,50,range(8)):
            interp.append(pid)
    return dict(freq=freq, recov=recov, interp=interp)

# ----------------------- aggregate (experiment cluster bootstrap) -----------------------
def cluster_boot(rows, a, b, nboot=2000, rng=None):
    """Paired delta = (metric_b - metric_a) ... we pass column names; returns mean,CI.
    For r: delta = r_own - r_other (own better = positive).
    For rmse: delta = rmse_other - rmse_own (own better = positive)."""
    rng = rng or np.random.default_rng(1)
    by_exp = {}
    for r in rows: by_exp.setdefault(r["exp"], []).append(r)
    exps = list(by_exp.keys())
    vals = [r for r in rows if np.isfinite(r[a]) and np.isfinite(r[b])]
    if not vals: return None
    def delta_vec(sample_rows):
        d = []
        for r in sample_rows:
            if np.isfinite(r[a]) and np.isfinite(r[b]):
                d.append(r[a]-r[b])
        return np.array(d)
    base = delta_vec(vals)
    means=[]
    for _ in range(nboot):
        samp=[]
        for e in rng.choice(exps, len(exps), replace=True):
            samp.extend(by_exp[e])
        dv = delta_vec(samp)
        if len(dv): means.append(np.mean(dv))
    means=np.array(means)
    return dict(mean=float(np.mean(base)), lo=float(np.percentile(means,2.5)),
                hi=float(np.percentile(means,97.5)), n=len(base),
                n_pos=int(np.sum(base>0)))

def main():
    conns = pickle.load(open(CACHE, "rb"))
    coh = cohorts(conns)
    manifest = dict(seed=SEED, MR=MR, NMSTART=NMSTART, BOOT_MDE=BOOT_MDE,
                    cohort_sizes={k: len(v) for k,v in coh.items()},
                    cohort_experiments={k: len(set(conns[p]["experiment_id"] for p in v))
                                        for k,v in coh.items()},
                    cohort_ids={k: sorted(v) for k,v in coh.items()},
                    db="synphys_r2.0_medium.sqlite", generated=time.strftime("%Y-%m-%d %H:%M"))
    json.dump(manifest, open(MANIFEST,"w"), indent=1)
    print("cohorts:", manifest["cohort_sizes"], flush=True)

    results = {}
    for endpoint in ("freq", "recov", "interp"):
        cohort = coh[endpoint]
        t0 = time.time()
        own_params = build_own_params(conns, cohort, endpoint)
        rows = []
        for j, pid in enumerate(cohort):
            rng = np.random.default_rng(SEED + pid)
            r = score_connection(pid, conns, own_params, endpoint, rng)
            if r is not None: rows.append(r)
            if (j+1) % 100 == 0:
                print(f"  [{endpoint}] {j+1}/{len(cohort)} {time.time()-t0:.0f}s", flush=True)
        results[endpoint] = rows
        pickle.dump(results, open(OUT, "wb"))  # checkpoint per endpoint
        print(f"[{endpoint}] scored {len(rows)} connections, {time.time()-t0:.0f}s", flush=True)
    print("done; wrote", OUT, flush=True)

if __name__ == "__main__":
    main()
