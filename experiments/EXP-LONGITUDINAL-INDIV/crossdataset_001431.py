#!/usr/bin/env python
"""Cross-dataset R2 individual-specificity generality test on DANDI:001431
(ephys, mouse V1, drifting-grating tuning, 15-day tracking).

Frozen prereg: PREREG_CROSSDATASET.md (commit 6ece5c0), committed BEFORE any scoring.
Tie-fair top-1 / shuffled-identity null / bootstrap-CI machinery mirrors confirm_676.py.

Fingerprints (per unit u, day d; from the (50 cond, 16 trial) spike-count slice):
  r        = mean spike count / 16 trials over 50 conditions           (raw tuning curve)
  SHAPE    = zscore(r) across 50 conditions  -> rate-normalized (PRIMARY, mandatory control)
  RATEINC  = raw r, compared by neg-Euclidean -> WITHOUT rate normalization
  RATEONLY = mean(r) scalar                   -> stable-mean-rate baseline
Reliability REL[u,d] = Pearson(odd-trial mean, even-trial mean) across 50 conditions (label-free).
Candidate restriction = same animal (whichAnimalPerUnit). Predict later-day-from-earlier.
De-novo floor (identical to confirmed-676 a071dc1): (A) obs>null_mean+5*null_SD AND
(B) boot-CI-lower >= 1.5*within-animal chance.

Single-thread CPU (.venv, OMP_NUM_THREADS=1). NO NEURON. Identity = scoring label only. Raw data gitignored.
"""
import h5py, numpy as np, os, json, datetime as dt

DATA = "${OBRI_DATA_DIR}/dandi/001431/sub-sub1"
TUN = os.path.join(DATA, "sub-sub1_ses-ses1_tuning.nwb")
TSDG = os.path.join(DATA, "sub-sub1_ses-ses1_tsdg.nwb")
OUT = os.path.join(os.path.dirname(__file__), "artifacts431")
os.makedirs(OUT, exist_ok=True)
NCOND = 50
rng = np.random.default_rng(42)


def load_tensors():
    """Return tuning (units,days,conds) mean-over-trials, odd/even split means, attendance, animal id."""
    t = h5py.File(TUN, "r")
    att = t["acquisition/attendance/data"][:]              # (15,1204) bool
    animal = t["acquisition/whichAnimalPerUnit/data"][:].astype(int)  # (1204,)
    t.close()
    f = h5py.File(TSDG, "r")
    sti = f["units/spike_times_index"][:].astype(np.int64)
    f.close()
    start = np.empty_like(sti); start[0] = 0; start[1:] = sti[:-1]
    spk = (sti - start).astype(np.int32)                   # (14,448,000,)
    T = spk.reshape(1204, 15, NCOND, 16)                   # verified nested order
    r = T.mean(3)                                          # (1204,15,50) mean over trials
    odd = T[:, :, :, 0::2].mean(3)                         # trials 1,3,.. (0-indexed 0,2,..)
    even = T[:, :, :, 1::2].mean(3)
    attU = att.T                                           # (1204,15) present mask
    return r, odd, even, attU, animal


def zscore_rows(M):
    mu = M.mean(-1, keepdims=True); sd = M.std(-1, keepdims=True)
    sd = np.where(sd > 0, sd, 1.0)
    return (M - mu) / sd


def reliability(odd, even):
    """Within-day odd/even Pearson across 50 conditions -> REL[u,d]."""
    a = zscore_rows(odd); b = zscore_rows(even)
    rel = (a * b).mean(-1)                                 # Pearson (both z-scored)
    # degenerate rows (zero variance) -> NaN
    bad = (odd.std(-1) == 0) | (even.std(-1) == 0)
    rel = np.where(bad, np.nan, rel)
    return rel


EPS = 1e-9


def score(sim_fun, present, rel, animal, rel_floor=0.3, nperm=2000, do_boot=True, animals=None):
    """sim_fun(q_units, qday, r_units, rday) -> (nq,nr) similarity matrix (rows=query later, cols=ref earlier).
    Candidate set per (pair, animal) = units present & reliable on BOTH days. Query=later, ref=earlier.
    Vectorized: per pair precompute rowmax + tie counts; obs credit = true(diagonal) vs rowmax; null perm
    only re-gathers S[arange, perm] (rowmax/ties identity-independent) -> fast 2000-perm null."""
    NU, ND = present.shape
    if animals is None:
        animals = np.unique(animal)
    reliable = present & (rel >= rel_floor) & ~np.isnan(rel)
    pairs = [(e, l) for e in range(ND) for l in range(ND) if l > e]
    P = []           # per (pair,animal): dict(S, rowmax, ties, arange, qc)
    for a in animals:
        amask = (animal == a)
        for e, l in pairs:
            qc = np.where(amask & reliable[:, e] & reliable[:, l])[0]
            if len(qc) < 2:
                continue
            S = sim_fun(qc, l, qc, e)                      # (nq,nr), diagonal = true match
            rowmax = S.max(1)
            ties = (S >= rowmax[:, None] - EPS).sum(1).astype(float)
            P.append({"S": S, "rowmax": rowmax, "ties": ties,
                      "ar": np.arange(S.shape[0]), "qc": qc})
    if not P or sum(p["S"].shape[0] for p in P) == 0:
        return None

    def credit_rows(p, tidx):
        val = p["S"][p["ar"], tidx]
        return np.where(val >= p["rowmax"] - EPS, 1.0 / p["ties"], 0.0)

    obs = np.mean([credit_rows(p, p["ar"]).mean() for p in P])
    chance = float(np.mean([1.0 / p["S"].shape[0] for p in P]))
    null = np.empty(nperm)
    for k in range(nperm):
        null[k] = np.mean([credit_rows(p, rng.permutation(p["S"].shape[0])).mean() for p in P])
    nmean, nsd = float(null.mean()), float(null.std())
    res = {"n_pairs": len(P), "n_query_total": int(sum(p["S"].shape[0] for p in P)),
           "mean_cand_per_query": round(float(np.mean([p["S"].shape[0] for p in P])), 1),
           "obs_top1": round(float(obs), 4), "within_animal_chance": round(chance, 4),
           "fold_vs_chance": round(float(obs / chance), 3) if chance > 0 else None,
           "null_mean": round(nmean, 4), "null_sd": round(nsd, 5),
           "z_vs_null": round(float((obs - nmean) / nsd), 2) if nsd > 0 else None,
           "floorA_z5": bool(obs > nmean + 5 * nsd),
           "floor_1.5x_chance_value": round(1.5 * chance, 4)}
    if do_boot:
        cellcredit = {}
        for p in P:
            cr_rows = credit_rows(p, p["ar"])              # obs (true=diagonal) credit per query
            for i, g in enumerate(p["qc"]):
                cellcredit.setdefault(int(g), []).append(float(cr_rows[i]))
        cm = np.array([np.mean(v) for v in cellcredit.values()])
        boot = np.array([cm[rng.integers(0, len(cm), len(cm))].mean() for _ in range(2000)])
        ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
        res["boot_ci95"] = [round(ci[0], 4), round(ci[1], 4)]
        res["floorB_15x_chance"] = bool(ci[0] >= 1.5 * chance)
        res["passes_floor"] = bool(res["floorA_z5"] and res["floorB_15x_chance"])
    return res


def make_sim_funcs(r, s, m):
    """Return similarity closures for each fingerprint. r raw, s zscored shape, m scalar mean."""
    def sim_shape(qu, qd, ru, rd):
        return s[qu, qd] @ s[ru, rd].T / NCOND            # Pearson on z-scored == dot/NCOND
    def sim_rateinc(qu, qd, ru, rd):
        Q = r[qu, qd]; R = r[ru, rd]                       # (n,50)
        d = np.sqrt(((Q[:, None, :] - R[None, :, :]) ** 2).sum(-1))
        return -d
    def sim_rateonly(qu, qd, ru, rd):
        return -np.abs(m[qu, qd][:, None] - m[ru, rd][None, :])
    return sim_shape, sim_rateinc, sim_rateonly


def run():
    r, odd, even, present, animal = load_tensors()
    rel = reliability(odd, even)
    s = zscore_rows(r)
    m = r.mean(-1)                                         # (1204,15) mean rate
    sim_shape, sim_rateinc, sim_rateonly = make_sim_funcs(r, s, m)
    animals = np.unique(animal)

    out = {"dataset": "DANDI:001431", "freeze": "6ece5c0", "date": dt.date.today().isoformat(),
           "n_units": 1204, "n_days": 15, "n_cond": NCOND, "n_animals": int(len(animals)),
           "rel_floor_primary": 0.3, "nperm": 2000}

    print("=== POOLED (all animals), rel_floor=0.3 ===", flush=True)
    out["pooled"] = {}
    for name, fn in [("SHAPE_ratenorm", sim_shape), ("RATEINC_noNorm", sim_rateinc), ("RATEONLY", sim_rateonly)]:
        res = score(fn, present, rel, animal, rel_floor=0.3)
        out["pooled"][name] = res
        print(f"[{name}] obs={res['obs_top1']} chance={res['within_animal_chance']} fold={res['fold_vs_chance']} "
              f"z={res['z_vs_null']} ci={res.get('boot_ci95')} A={res['floorA_z5']} B={res.get('floorB_15x_chance')} "
              f"PASS={res.get('passes_floor')} (nq={res['n_query_total']}, cand~{res['mean_cand_per_query']})", flush=True)

    print("\n=== PER-ANIMAL (SHAPE_ratenorm), rel_floor=0.3 ===", flush=True)
    out["per_animal_SHAPE"] = {}
    n_pass = 0; n_scorable = 0
    for a in animals:
        res = score(sim_shape, present, rel, animal, rel_floor=0.3, animals=[a])
        out["per_animal_SHAPE"][f"animal{int(a)}"] = res
        if res is None:
            print(f" animal{int(a)}: not scorable"); continue
        scorable = res["n_pairs"] > 0 and res["mean_cand_per_query"] >= 2
        if scorable:
            n_scorable += 1
            if res.get("passes_floor"): n_pass += 1
        print(f" animal{int(a)}: obs={res['obs_top1']} chance={res['within_animal_chance']} fold={res['fold_vs_chance']} "
              f"z={res['z_vs_null']} ci={res.get('boot_ci95')} PASS={res.get('passes_floor')} (nq={res['n_query_total']})", flush=True)
    out["n_animals_pass_SHAPE"] = n_pass
    out["n_animals_scorable"] = n_scorable

    print("\n=== ARTIFACT CONTROL: condition-shuffle, rel_floor=0 (pooled) ===", flush=True)
    # shuffle condition labels per (unit,day): destroy tuning shape, preserve per-unit value distribution
    r_sh = r.copy()
    for u in range(r.shape[0]):
        for d in range(r.shape[1]):
            r_sh[u, d] = r[u, d][rng.permutation(NCOND)]
    s_sh = zscore_rows(r_sh)
    odd_sh = odd.copy(); even_sh = even.copy()
    # recompute reliability on shuffled is ~0; for a fair collapse demo use rel_floor=0 on ORIGINAL reliability
    sim_shape_sh = lambda qu, qd, ru, rd: s_sh[qu, qd] @ s_sh[ru, rd].T / NCOND
    base0 = score(sim_shape, present, rel, animal, rel_floor=0.0, nperm=500)
    shuf0 = score(sim_shape_sh, present, rel, animal, rel_floor=0.0, nperm=500)
    out["artifact_control"] = {
        "relfloor0_SHAPE_normal": {k: base0[k] for k in ("obs_top1", "within_animal_chance", "fold_vs_chance", "z_vs_null", "passes_floor")} if base0 else None,
        "relfloor0_SHAPE_condshuffle": {k: shuf0[k] for k in ("obs_top1", "within_animal_chance", "fold_vs_chance", "z_vs_null", "passes_floor")} if shuf0 else None}
    print(f" normal   relfloor0: obs={base0['obs_top1']} fold={base0['fold_vs_chance']} z={base0['z_vs_null']} PASS={base0.get('passes_floor')}", flush=True)
    print(f" condshuf relfloor0: obs={shuf0['obs_top1']} fold={shuf0['fold_vs_chance']} z={shuf0['z_vs_null']} PASS={shuf0.get('passes_floor')}", flush=True)

    # verdict (frozen rule)
    shp = out["pooled"]["SHAPE_ratenorm"]
    pooled_pass = shp.get("passes_floor", False)
    maj = n_pass >= 3
    collapse = (shuf0 is not None) and (not shuf0.get("passes_floor", False))
    out["verdict_inputs"] = {"pooled_SHAPE_pass": pooled_pass, "animals_pass": n_pass,
                             "animals_scorable": n_scorable, "majority_pass_>=3": maj,
                             "artifact_collapses": collapse,
                             "RATEONLY_pass": out["pooled"]["RATEONLY"].get("passes_floor"),
                             "RATEINC_pass": out["pooled"]["RATEINC_noNorm"].get("passes_floor")}
    if pooled_pass and maj and collapse:
        verdict = "CONFIRMED-GENERAL"
    elif (not pooled_pass) and (out["pooled"]["RATEONLY"].get("passes_floor") or out["pooled"]["RATEINC_noNorm"].get("passes_floor")):
        verdict = "NEGATIVE / rate-carried"
    elif pooled_pass and not (maj and collapse):
        verdict = "PARTIAL"
    else:
        verdict = "NEGATIVE / no-signal"
    out["verdict"] = verdict
    print(f"\n### VERDICT (frozen rule): {verdict}", flush=True)

    with open(os.path.join(OUT, "r2_crossdataset_result.json"), "w") as fh:
        json.dump(out, fh, indent=2)
    print("wrote", os.path.join(OUT, "r2_crossdataset_result.json"))


if __name__ == "__main__":
    run()
