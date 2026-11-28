#!/usr/bin/env python3
"""EXP-SYNPHYS-WEIGHTS fit/eval (CPU, LLM-free). Runs after independent script review.

How much of measured synaptic efficacy log(|psp_amplitude|) is predictable from measured biology,
held out by ENTIRE biological preparation (experiment_id)? Nested models + ordered variance
partition + group-bootstrap CIs. Design rev2: leave-experiments-out is the SOLE primary CV;
NO individual-pair component (non-identifiable); measurement uncertainty reported as a labeled
FLOOR, not a ceiling; primary metric = absolute held-out R² / vs-null. Detectable connections
only (a lower bound on the gap). numpy-only ridge; E and I fit separately.

`--check` : load + shapes only.  (default): full CV -> results.json
"""
import sqlite3, json, os, sys, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DB = "${OBRI_DATA_DIR}/synphys/synphys_r2.0_small.sqlite"
AMP_FLOOR = 1e-6   # drop zeros + numerical denormals (<1 uV is non-physiological)
K = 5; SEED = 20261126; LAM = 1.0; NBOOT = 1000


def load():
    c = sqlite3.connect(DB); cur = c.cursor()
    q = """select s.synapse_type, s.psp_amplitude, p.distance, p.experiment_id,
      cpre.cre_type, cpost.cre_type, cpre.cell_class, cpost.cell_class,
      ipre.rheobase, ipre.input_resistance, ipre.tau, ipre.ap_width,
      ipost.rheobase, ipost.input_resistance, ipost.tau, ipost.ap_width
      from synapse s join pair p on s.pair_id=p.id
      join cell cpre on p.pre_cell_id=cpre.id join cell cpost on p.post_cell_id=cpost.id
      left join intrinsic ipre on ipre.cell_id=cpre.id
      left join intrinsic ipost on ipost.cell_id=cpost.id
      where s.psp_amplitude is not null and p.distance is not null"""
    rows = cur.execute(q).fetchall()
    c.close()
    cols = ["type", "amp", "dist", "exp", "pre_cre", "post_cre", "pre_cls", "post_cls",
            "pre_rheo", "pre_rin", "pre_tau", "pre_apw", "post_rheo", "post_rin", "post_tau", "post_apw"]
    return [dict(zip(cols, r)) for r in rows]


def onehot(vals, cats):
    M = np.zeros((len(vals), len(cats)))
    idx = {c: i for i, c in enumerate(cats)}
    for r, v in enumerate(vals):
        if v in idx:
            M[r, idx[v]] = 1.0
    return M


def feature_blocks(rows):
    """returns dict block_name -> (matrix, is_continuous) built on the FULL category set
    (category identity is not label info -> no leakage; ridge betas are fit per train fold)."""
    dist = np.array([r["dist"] for r in rows], float)
    B = {}
    B["distance"] = (np.column_stack([dist, np.log(dist + 1e-9)]), True)
    pre_cls = [r["pre_cls"] or "na" for r in rows]; post_cls = [r["post_cls"] or "na" for r in rows]
    clscats = sorted(set(pre_cls) | set(post_cls))
    B["cellclass"] = (np.column_stack([onehot(pre_cls, clscats), onehot(post_cls, clscats)]), False)
    pre_cre = [r["pre_cre"] or "unknown" for r in rows]; post_cre = [r["post_cre"] or "unknown" for r in rows]
    # robustness (script review): collapse cre categories spanning <5 experiments to "other"
    # so rare near-unique labels cannot carry preparation-level coupling.
    from collections import defaultdict
    exps_of = defaultdict(set)
    for r, (a, b) in enumerate(zip(pre_cre, post_cre)):
        exps_of[a].add(rows[r]["exp"]); exps_of[b].add(rows[r]["exp"])
    keep = {k for k, v in exps_of.items() if len(v) >= 5}
    pre_cre = [x if x in keep else "other" for x in pre_cre]
    post_cre = [x if x in keep else "other" for x in post_cre]
    crecats = sorted(set(pre_cre) | set(post_cre))
    B["cre"] = (np.column_stack([onehot(pre_cre, crecats), onehot(post_cre, crecats)]), False)
    feat = ["pre_rheo", "pre_rin", "pre_tau", "pre_apw", "post_rheo", "post_rin", "post_tau", "post_apw"]
    X = np.array([[np.nan if r[f] is None else float(r[f]) for f in feat] for r in rows])
    miss = np.isnan(X).astype(float)
    B["intrinsic"] = (np.column_stack([X, miss]), True)   # NaN imputed per-fold
    return B


LAM_GRID = [1.0, 10.0, 100.0, 300.0, 1000.0, 3000.0]


def _prep(Xtr, Xte, cont_mask):
    Xtr = Xtr.copy(); Xte = Xte.copy()
    for j in np.where(cont_mask)[0]:
        col = Xtr[:, j]; med = np.nanmedian(col) if np.isnan(col).any() else np.median(col)
        Xtr[np.isnan(Xtr[:, j]), j] = med; Xte[np.isnan(Xte[:, j]), j] = med
        mu, sd = Xtr[:, j].mean(), Xtr[:, j].std() + 1e-9
        Xtr[:, j] = (Xtr[:, j] - mu) / sd; Xte[:, j] = (Xte[:, j] - mu) / sd
    return Xtr, Xte


def _ridge(Xtr, ytr, Xte, lam):
    ymu = ytr.mean(); beta = np.linalg.solve(Xtr.T @ Xtr + lam * np.eye(Xtr.shape[1]), Xtr.T @ (ytr - ymu))
    return Xte @ beta + ymu, ymu


def select_lam(Xtr, ytr, cont_mask, gtr):
    """inner experiment-grouped holdout to pick lambda (prevents held-out degradation)."""
    uniq = np.array(sorted(set(gtr))); rng = np.random.default_rng(SEED + 3); rng.shuffle(uniq)
    val = set(uniq[: max(1, len(uniq) // 4)]); vmask = np.array([g in val for g in gtr])
    if vmask.sum() < 5 or (~vmask).sum() < 10:
        return 100.0
    Xi, Xv = _prep(Xtr[~vmask], Xtr[vmask], cont_mask)
    best, bl = -1e9, 100.0
    for lam in LAM_GRID:
        pv, _ = _ridge(Xi, ytr[~vmask], Xv, lam)
        s = r2(pv, ytr[vmask])
        if s > best:
            best, bl = s, lam
    return bl


def ridge_fit_predict(Xtr, ytr, Xte, cont_mask, gtr=None):
    """standardize+impute on TRAIN, inner-CV lambda, ridge."""
    lam = select_lam(Xtr, ytr, cont_mask, gtr) if gtr is not None else 100.0
    Xtr2, Xte2 = _prep(Xtr, Xte, cont_mask)
    return _ridge(Xtr2, ytr, Xte2, lam)


def grouped_cv_preds(X, y, cont_mask, groups):
    """leave-experiments-out K-fold; return pooled held-out (pred, true, null_pred)."""
    uniq = np.array(sorted(set(groups)))
    rng = np.random.default_rng(SEED); rng.shuffle(uniq)
    fold_of = {g: i % K for i, g in enumerate(uniq)}
    fold = np.array([fold_of[g] for g in groups])
    pred = np.full(len(y), np.nan); nullp = np.full(len(y), np.nan)
    for k in range(K):
        te = fold == k; tr = ~te
        if te.sum() == 0 or tr.sum() < 10:
            continue
        pred[te], ymu = ridge_fit_predict(X[tr], y[tr], X[te], cont_mask, gtr=groups[tr])
        nullp[te] = ymu
    ok = np.isfinite(pred)
    return pred[ok], y[ok], groups[ok]


def r2(pred, true):
    ss_res = np.sum((true - pred) ** 2); ss_tot = np.sum((true - true.mean()) ** 2)
    return 1 - ss_res / ss_tot if ss_tot > 0 else np.nan


def boot_ci(pred, true, groups_of_pred):
    uniq = np.array(sorted(set(groups_of_pred))); rng = np.random.default_rng(SEED + 7)
    by = {g: np.where(groups_of_pred == g)[0] for g in uniq}
    out = []
    for _ in range(NBOOT):
        samp = rng.choice(uniq, len(uniq), replace=True)
        idx = np.concatenate([by[g] for g in samp])
        out.append(r2(pred[idx], true[idx]))
    return [round(float(np.percentile(out, 2.5)), 4), round(float(np.percentile(out, 97.5)), 4)]


def cont_mask_for(blocks, names):
    masks = []
    for n in names:
        M, cont = blocks[n]
        masks.append(np.full(M.shape[1], cont))
    return np.concatenate(masks)


def run_split(rows, label):
    y = np.array([np.log(abs(r["amp"])) for r in rows])
    groups = np.array([r["exp"] for r in rows])
    blocks = feature_blocks(rows)
    # nested models (cell_class primary; cre as refinement)
    ladders = [("M0_null", []), ("M1_distance", ["distance"]),
               ("M2_+cellclass", ["distance", "cellclass"]),
               ("M3_+intrinsic", ["distance", "cellclass", "intrinsic"]),
               ("M4_+cre", ["distance", "cellclass", "intrinsic", "cre"])]
    res = {}; last = 0.0
    for name, names in ladders:
        if not names:   # null: constant feature -> held-out R2 of predicting train-mean (~0, maybe slightly neg)
            X = np.ones((len(y), 1)); cm = np.array([False])
        else:
            cm = cont_mask_for(blocks, names)
            X = np.column_stack([blocks[n][0] for n in names])
        pred, true, gp = grouped_cv_preds(X, y, cm, groups)
        R = r2(pred, true)
        res[name] = {"heldout_R2": round(float(R), 4), "incremental": round(float(R - last), 4),
                     "ci95": boot_ci(pred, true, gp)}
        last = R
    return {"n": len(rows), "models": res}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    rows = load()
    rows = [r for r in rows if r["amp"] is not None and abs(r["amp"]) >= AMP_FLOOR]
    ex = [r for r in rows if r["type"] == "ex"]; inh = [r for r in rows if r["type"] == "in"]
    if a.check:
        print(f"CHECK: total={len(rows)} ex={len(ex)} in={len(inh)} experiments={len(set(r['exp'] for r in rows))}")
        return
    out = {"excitatory": run_split(ex, "ex"), "inhibitory": run_split(inh, "in"),
           "notes": ["leave-experiments-out K=5 primary CV", "log(|psp_amplitude|); detectable connections only (lower bound)",
                     "NO pair-effect (non-identifiable, 1 synapse/pair)", "measurement 'ceiling' NOT computed (small DB) - residual = biology+measurement, inseparable"]}
    # measurement-floor (labeled, side metric, NOT used in any conclusion)
    c = sqlite3.connect(DB)
    cv = c.execute("select ml_mini_amplitude_cv from synapse_model where ml_mini_amplitude_cv is not null").fetchall()
    c.close()
    out["measurement_floor_note"] = {"median_ml_mini_amplitude_cv": round(float(np.median([x[0] for x in cv])), 3) if cv else None,
                                     "meaning": "quantal model param-fit CV; a LOOSE lower-bound on per-synapse noise, NOT a reliability ceiling"}
    # reconstruction-budget framing: residual variance unexplained by best model
    for tag in ("excitatory", "inhibitory"):
        best = max(out[tag]["models"][m]["heldout_R2"] for m in out[tag]["models"])
        out[tag]["best_heldout_R2"] = round(best, 4)
        out[tag]["residual_fraction_unexplained"] = round(1 - max(best, 0.0), 4)
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
