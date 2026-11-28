#!/usr/bin/env python
"""R2 individual-specificity scoring pilot on DANDI:001676 (run AFTER freeze 6cc8ab3).

Implements the frozen PREREG_001676 primary test: tie-fair top-1/top-5 cross-session
cell identification (predict later-from-earlier) under THREE conditions:
  FULL  = raw 120-bin graded HD tuning vector (Pearson sim)
  PDONLY= preferred-direction scalar only (circular closeness)  [known-feature baseline]
  SHAPE = peak-aligned curve, preferred direction REMOVED (Pearson sim)  [the meaningful test]
vs a mismatched-cell shuffled-identity null + cell-cluster bootstrap CI.
Secondary: Mantel relative-ranking persistence vs week gap (FULL and SHAPE).

Light CPU / numpy only. NO NEURON. CellReg = ground-truth identity.
"""
import numpy as np, json, os, glob, datetime as dt

A = os.path.join(os.path.dirname(__file__), "artifacts676")
T   = np.load(os.path.join(A, "tuning_tensor.npy"))   # (465,20,120) nan=absent
REL = np.load(os.path.join(A, "reliability.npy"))     # (465,20)
PD  = np.load(os.path.join(A, "pref_dir.npy"))        # (465,20) angle
meta = json.load(open(os.path.join(A, "extract_meta.json")))
NG, NS, NB = T.shape
REL_FLOOR = 0.2
Kmin = 5
rng = np.random.default_rng(0)
ang = np.linspace(0, 2 * np.pi, NB, endpoint=False)

# session datetimes (week gaps) from cohort filenames
def sess_dt(fn):
    s = fn.split("ses-")[1].split("_")[0]
    return dt.datetime.strptime(s, "%Y%m%dT%H%M%S")
sdt = [sess_dt(f) for f in meta["cohort_files"]]
week_gap = lambda e, l: (sdt[l] - sdt[e]).days / 7.0

present = ~np.isnan(T[:, :, 0])               # (465,20)
reliable = present & (REL >= REL_FLOOR)
keep_cell = present.sum(1) >= Kmin            # inclusion: >=5 sessions
cells = np.where(keep_cell)[0]

def zscore(curve):  # row-wise z over bins
    m = curve.mean(-1, keepdims=True); s = curve.std(-1, keepdims=True)
    return (curve - m) / np.where(s > 0, s, 1)

# Representations
Z_full = np.full((NG, NS, NB), np.nan)
Z_shape = np.full((NG, NS, NB), np.nan)
for g in range(NG):
    for j in range(NS):
        if reliable[g, j]:
            c = T[g, j]
            Z_full[g, j] = zscore(c)
            Z_shape[g, j] = zscore(np.roll(c, -int(np.argmax(c))))  # align peak->bin0

def circ_sim(a, b):  # -|circular difference| in angle
    d = np.abs(a[:, None] - b[None, :])
    return -np.minimum(d, 2 * np.pi - d)

def sim_matrix(cond, qcells, earlier, later):
    # query=later, reference=earlier; rows=query cells, cols=ref cells (same cell order)
    if cond == "PDONLY":
        return circ_sim(PD[qcells, later], PD[qcells, earlier])
    Z = Z_full if cond == "FULL" else Z_shape
    q = Z[qcells, later]; r = Z[qcells, earlier]
    return (q @ r.T) / NB  # Pearson (z-scored)

def tiefair(S, t):
    nq = S.shape[0]; eps = 1e-9
    mx = S.max(1); tied = (S >= mx[:, None] - eps).sum(1)
    true = S[np.arange(nq), t]
    top1 = np.where(true >= mx - eps, 1.0 / tied, 0.0)
    greater = (S > true[:, None] + eps).sum(1)
    top5 = (greater < 5).astype(float)
    return top1, top5

pairs = [(e, l) for e in range(NS) for l in range(NS) if l > e]

def run_condition(cond):
    pair_top1, pair_top5, Smats, qcell_lists = [], [], [], []
    percell = {int(g): [] for g in cells}
    for e, l in pairs:
        qc = np.array([g for g in cells if reliable[g, e] and reliable[g, l]])
        if len(qc) < 10:
            continue
        S = sim_matrix(cond, qc, e, l)
        t = np.arange(len(qc))
        top1, top5 = tiefair(S, t)
        pair_top1.append(top1.mean()); pair_top5.append(top5.mean())
        Smats.append((S, qc, e, l)); qcell_lists.append(qc)
        for ci, g in enumerate(qc):
            percell[int(g)].append(top1[ci])
    obs1 = float(np.mean(pair_top1)); obs5 = float(np.mean(pair_top5))
    # valid-cell floor for effect size
    meanN = float(np.mean([len(qc) for *_, qc in [(s,) + (qc,) for (s, qc, e, l) in Smats]])) if Smats else 0
    meanN = float(np.mean([S[1].shape[0] for S in [(m[0], m[1]) for m in Smats]])) if Smats else 0
    # mismatched-cell null (top-1), per-pair independent identity shuffle, precomputed mx/tied
    NPERM = 2000
    pre = []
    for S, qc, e, l in Smats:
        eps = 1e-9; mx = S.max(1); tied = (S >= mx[:, None] - eps).sum(1)
        pre.append((S, mx, tied))
    null = np.empty(NPERM)
    for p in range(NPERM):
        accs = []
        for S, mx, tied in pre:
            nq = S.shape[0]; eps = 1e-9
            t = rng.permutation(nq)
            true = S[np.arange(nq), t]
            accs.append(np.where(true >= mx - eps, 1.0 / tied, 0.0).mean())
        null[p] = np.mean(accs)
    # cell bootstrap
    cmean = np.array([np.mean(percell[int(g)]) if percell[int(g)] else np.nan for g in cells])
    valid = ~np.isnan(cmean); cm = cmean[valid]
    NB_ = 2000; boot = np.empty(NB_)
    for b in range(NB_):
        boot[b] = cm[rng.integers(0, len(cm), len(cm))].mean()
    return {
        "obs_tiefair_top1": round(obs1, 4), "obs_top5": round(obs5, 4),
        "null_mean": round(float(null.mean()), 4), "null_p99": round(float(np.percentile(null, 99)), 4),
        "perm_p": round(float((null >= obs1).mean()), 5),
        "boot_ci95": [round(float(np.percentile(boot, 2.5)), 4), round(float(np.percentile(boot, 97.5)), 4)],
        "mean_valid_cells_per_pair": round(float(np.mean([S[0].shape[0] for S in pre])), 1),
        "top5_chance": round(5.0 / float(np.mean([S[0].shape[0] for S in pre])), 4),
    }

def mantel_vs_gap(cond):
    Z = Z_full if cond == "FULL" else Z_shape
    out = {}
    for e, l in pairs:
        qc = np.array([g for g in cells if reliable[g, e] and reliable[g, l]])
        if len(qc) < 15:
            continue
        A1 = (Z[qc, e] @ Z[qc, e].T) / NB
        A2 = (Z[qc, l] @ Z[qc, l].T) / NB
        iu = np.triu_indices(len(qc), 1)
        a, b = A1[iu], A2[iu]
        if a.std() == 0 or b.std() == 0:
            continue
        r = float(np.corrcoef(a, b)[0, 1])
        gap = round(week_gap(e, l), 1)
        out.setdefault(gap, []).append(r)
    return {str(g): round(float(np.mean(v)), 4) for g, v in sorted(out.items())}

def main():
    res = {"freeze_commit": "35fbab4", "substrate": "DANDI:001676 sub-A0642 cohort-1 (465x20)",
           "Kmin": Kmin, "rel_floor": REL_FLOOR, "n_cells_included": int(len(cells)),
           "conditions": {}}
    for cond in ["FULL", "PDONLY", "SHAPE"]:
        res["conditions"][cond] = run_condition(cond)
    res["mantel_full_vs_weekgap"] = mantel_vs_gap("FULL")
    res["mantel_shape_vs_weekgap"] = mantel_vs_gap("SHAPE")
    # decision rule on SHAPE
    sh = res["conditions"]["SHAPE"]
    floor = 3 * sh["top5_chance"]
    g1 = sh["obs_tiefair_top1"] > sh["null_p99"]
    g2 = sh["boot_ci95"][0] > sh["null_mean"]
    g3 = sh["obs_tiefair_top1"] >= floor
    full = res["conditions"]["FULL"]
    full_pos = full["obs_tiefair_top1"] > full["null_p99"]
    if g1 and g2 and g3:
        verdict = "POSITIVE (individual tuning-SHAPE specificity; survives PD control)"
    elif full_pos:
        verdict = "TRIVIAL (preferred-direction re-identification; SHAPE collapses)"
    else:
        verdict = "NEGATIVE (no re-identification above null)"
    res["decision"] = {"shape_gate_null_p99": bool(g1), "shape_gate_boot": bool(g2),
                       "shape_gate_effect_floor": bool(g3), "effect_floor": round(floor, 4),
                       "full_positive": bool(full_pos), "verdict": verdict}
    json.dump(res, open(os.path.join(A, "r2_result.json"), "w"), indent=2)
    print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
