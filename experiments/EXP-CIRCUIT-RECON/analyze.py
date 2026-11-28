#!/usr/bin/env python
"""Aggregate EXP-CIRCUIT-RECON per-connection scores into the reportable numbers:
experiment-cluster-bootstrap paired deltas (own-TM vs own-nearest, within-type, static),
below-detection counts, per-endpoint summary. Prints a compact report."""
import pickle, json, os, importlib.util, numpy as np
OUT = "${OBRI_DATA_DIR}/synphys/cache_circuit_recon/results_v1.pkl"
MANIFEST = "experiments/EXP-CIRCUIT-RECON/frozen_manifest.json"
RUNNER = "experiments/EXP-CIRCUIT-RECON/runner.py"
SEED = 20261127
M1_MIN = 1e-9  # guard: drop connections whose first-pulse mean magnitude is near-zero/neg

def cluster_boot_delta(rows, col_own, col_other, higher_better, nboot=5000, rng=None):
    rng = rng or np.random.default_rng(SEED)
    vals = [r for r in rows if np.isfinite(r[col_own]) and np.isfinite(r[col_other])]
    if not vals: return None
    sign = 1.0 if higher_better else -1.0
    base = np.array([sign*(r[col_own]-r[col_other]) for r in vals])
    by_exp = {}
    for r in vals: by_exp.setdefault(r["exp"], []).append(r)
    exps = list(by_exp.keys())
    means = []
    for _ in range(nboot):
        samp = []
        for e in rng.choice(exps, len(exps), replace=True):
            samp.extend(by_exp[e])
        d = np.array([sign*(r[col_own]-r[col_other]) for r in samp])
        means.append(d.mean())
    means = np.array(means)
    return dict(mean=float(base.mean()), median=float(np.median(base)),
                lo=float(np.percentile(means,2.5)), hi=float(np.percentile(means,97.5)),
                n=len(base), n_pos=int((base>0).sum()), frac_pos=float((base>0).mean()))

def mde_bin(rows):
    """below-detection: |rmse_own - rmse_near| < mde."""
    det=0; below=0; nan=0
    for r in rows:
        if not (np.isfinite(r["rmse_own"]) and np.isfinite(r["rmse_near"]) and np.isfinite(r["mde"])):
            nan+=1; continue
        if abs(r["rmse_own"]-r["rmse_near"]) < r["mde"]: below+=1
        else: det+=1
    return det, below, nan

def summ(x):
    x=np.array([v for v in x if np.isfinite(v)])
    return f"median={np.median(x):.3f} mean={np.mean(x):.3f} n={len(x)}" if len(x) else "n=0"

def _load_runner():
    spec = importlib.util.spec_from_file_location("runner", RUNNER)
    R = importlib.util.module_from_spec(spec); spec.loader.exec_module(R)
    return R

def _nearest_recovery_delay(R, cond, f=50.0):
    for cand in (2.0, 1.0, 0.5):
        if (f, cand) in cond and len(cond[(f, cand)].get(8, [])) >= R.MR:
            return cand
    return None

def recovery_controls(nboot=5000, write_manifest=True):
    """HEADLINE-DEFENDING CONTROLS for the RECOVERY (tau_rec) positive, reproducible
    from committed code + the committed extract cache. Both defeat the denoising confound:

      (A) recovery-pulses-8-11-ONLY split -- the clean tau_rec extrapolation test:
          score ONLY the 4 recovery pulses (induction pulses 0-7 are identical across
          recovery delays and dominate the full-profile correlation, so scoring them
          flatters both own-TM and own-nearest equally).
      (B) Control B -- ZERO data-quantity asymmetry: fit the TM to EXACTLY the own-nearest
          SINGLE condition (same one condition the own-nearest-raw baseline uses) and
          extrapolate to 4 s. This removes the "own-TM pooled multiple conditions ->
          smoother induction" denoising advantage entirely; any residual win is pure
          per-pulse-shape regularization / extrapolation, not data quantity.
    BOTH controls are scored on the recovery pulses 8-11 ONLY (the pure tau_rec
    extrapolation target; induction pulses 0-7 are identical across recovery delays).
    """
    R = _load_runner()
    conns = pickle.load(open(R.CACHE, "rb"))
    coh = R.cohorts(conns)["recov"]
    REC = [8, 9, 10, 11]
    rows_rec811 = []      # recovery-only, pooled-fit own-TM vs own-nearest-raw
    rows_ctrlB = []       # full-profile, single-condition-fit own-TM vs own-nearest-raw
    n_m1_guarded = 0
    for pid in coh:
        info = conns[pid]; cond = info["cond"]
        M1 = R.first_pulse_mean_global(cond)
        if not np.isfinite(M1) or M1 < M1_MIN:
            n_m1_guarded += 1; continue
        fit = R.build_fit(cond, "recov"); ts = R.test_spec(cond, "recov")
        if fit is None or ts is None: continue
        spk, meas, reps, near = ts
        res = R.fit_tm(fit[0], fit[1])
        if res is None: continue
        p, A, _ = res
        m = meas / M1
        op = A * R.tm_shape(p, spk) / M1          # pooled-fit own-TM @ 4 s
        npred = near / M1                          # own-nearest-raw (single cond, no fit)
        rows_rec811.append(dict(exp=info["experiment_id"],
            r_own=R.pearson(op[REC], m[REC]), r_near=R.pearson(npred[REC], m[REC]),
            rmse_own=R.rmse(op[REC], m[REC]), rmse_near=R.rmse(npred[REC], m[REC])))
        # Control B: fit TM to the nearest SINGLE condition only, extrapolate to 4 s
        near_d = _nearest_recovery_delay(R, cond)
        if near_d is None: continue
        spk_near = R.spk_full(50.0, near_d)
        resB = R.fit_tm([spk_near], [near])
        if resB is None: continue
        pB, AB, _ = resB
        opB = AB * R.tm_shape(pB, spk) / M1        # single-cond-fit own-TM @ 4 s
        rows_ctrlB.append(dict(exp=info["experiment_id"],   # scored on recovery pulses 8-11 only
            r_own=R.pearson(opB[REC], m[REC]), r_near=R.pearson(npred[REC], m[REC]),
            rmse_own=R.rmse(opB[REC], m[REC]), rmse_near=R.rmse(npred[REC], m[REC])))

    out = {}
    print("="*78)
    print("HEADLINE-DEFENDING RECOVERY CONTROLS (reproduced from committed extract cache)")
    print(f" M1-guard dropped {n_m1_guarded} near-zero/neg-M1 connections")
    for name, rows in [("recovery_pulses_8_11_only", rows_rec811), ("control_B_single_condition_fit", rows_ctrlB)]:
        dr = cluster_boot_delta(rows, "r_own", "r_near", True, nboot=nboot)
        dq = cluster_boot_delta(rows, "rmse_own", "rmse_near", False, nboot=nboot)
        out[name] = dict(n=dr["n"], experiments=len(set(r["exp"] for r in rows)),
            delta_r=dict(mean=dr["mean"], median=dr["median"], lo=dr["lo"], hi=dr["hi"],
                         n_pos=dr["n_pos"], frac_pos=dr["frac_pos"]),
            delta_rmse=dict(mean=dq["mean"], median=dq["median"], lo=dq["lo"], hi=dq["hi"],
                            n_pos=dq["n_pos"], frac_pos=dq["frac_pos"]))
        print(f" [{name}] n={dr['n']} exp={out[name]['experiments']}")
        print(f"   Δr   (own-near): mean={dr['mean']:+.4f} median={dr['median']:+.4f} CI[{dr['lo']:+.4f},{dr['hi']:+.4f}] pos={dr['n_pos']}({dr['frac_pos']*100:.0f}%)")
        print(f"   ΔRMSE(near-own): mean={dq['mean']:+.4f} median={dq['median']:+.4f} CI[{dq['lo']:+.4f},{dq['hi']:+.4f}] pos={dq['n_pos']}({dq['frac_pos']*100:.0f}%)")
    if write_manifest and os.path.exists(MANIFEST):
        man = json.load(open(MANIFEST))
        man["recovery_controls"] = out
        man["recovery_controls_note"] = ("both controls defeat the fit-pooling denoising confound; "
            "control_B has ZERO data-quantity asymmetry vs own-nearest-raw")
        json.dump(man, open(MANIFEST, "w"), indent=1)
        print(" -> wrote recovery_controls into frozen_manifest.json")
    return out

def main():
    res = pickle.load(open(OUT,"rb"))
    labels={"freq":"FREQUENCY EXTRAPOLATION (fit 10/20/50 -> predict 100 Hz) [CO-PRIMARY]",
            "recov":"RECOVERY EXTRAPOLATION (fit 50Hz rec<=1s -> predict 4 s) [CO-PRIMARY]",
            "interp":"50 Hz INTERPOLATION (fit 20/100 -> predict 50 Hz) [SANITY, not headline]"}
    for ep in ("freq","recov","interp"):
        rows=res.get(ep,[])
        if not rows: continue
        print("="*78)
        print(labels[ep], f"\n n_scored={len(rows)} experiments={len(set(r['exp'] for r in rows))}")
        wt_src={}
        for r in rows: wt_src[r.get('wt_src','?')]=wt_src.get(r.get('wt_src','?'),0)+1
        print(" within-type template source:", wt_src)
        print(" --- raw metric distributions (normalized-profile) ---")
        for nm,c in [("own-TM","own"),("own-nearest-meas","near"),("within-type","wt"),
                     ("population","pop"),("static","static")]:
            print(f"   r_{nm:17s} {summ([r['r_'+c] for r in rows])}")
            print(f"   rmse_{nm:14s} {summ([r['rmse_'+c] for r in rows])}")
        print(" --- DECISIVE: own-TM vs own-nearest-raw-measurement (exp-cluster bootstrap) ---")
        dr=cluster_boot_delta(rows,"r_own","r_near",True)
        dq=cluster_boot_delta(rows,"rmse_own","rmse_near",False)
        if dr: print(f"   Δr   (own-near): mean={dr['mean']:+.4f} 95%CI[{dr['lo']:+.4f},{dr['hi']:+.4f}] n={dr['n']} pos={dr['n_pos']}({dr['frac_pos']*100:.0f}%)")
        if dq: print(f"   ΔRMSE(near-own): mean={dq['mean']:+.4f} 95%CI[{dq['lo']:+.4f},{dq['hi']:+.4f}] n={dq['n']} pos={dq['n_pos']}({dq['frac_pos']*100:.0f}%)")
        det,below,nan=mde_bin(rows)
        print(f"   MDE bins: detectable={det} below-detection={below} nan={nan}")
        print(" --- CONTEXT: own-TM vs within-type template ---")
        d2=cluster_boot_delta(rows,"r_own","r_wt",True)
        q2=cluster_boot_delta(rows,"rmse_own","rmse_wt",False)
        if d2: print(f"   Δr   (own-wt): mean={d2['mean']:+.4f} 95%CI[{d2['lo']:+.4f},{d2['hi']:+.4f}] pos={d2['n_pos']}/{d2['n']}")
        if q2: print(f"   ΔRMSE(wt-own): mean={q2['mean']:+.4f} 95%CI[{q2['lo']:+.4f},{q2['hi']:+.4f}]")
        print(" --- CONTEXT: own-TM vs static floor ---")
        d3=cluster_boot_delta(rows,"r_own","r_static",True)
        q3=cluster_boot_delta(rows,"rmse_own","rmse_static",False)
        if q3: print(f"   ΔRMSE(static-own): mean={q3['mean']:+.4f} 95%CI[{q3['lo']:+.4f},{q3['hi']:+.4f}] pos={q3['n_pos']}/{q3['n']}")
    recovery_controls()

if __name__=="__main__":
    main()
