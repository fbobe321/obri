#!/usr/bin/env python3
"""EXP-SYNPHYS-M6 — electrical / gap-junction coupling STRENGTH (WP-E), CPU, LLM-free.

QUESTION: is measured electrical-coupling STRENGTH (coupling_coeff_pulse primary;
junctional_conductance secondary) predictable from cell type + measured biology, held out
by ENTIRE biological preparation (experiment_id)? And how much coupling variability is WITHIN
vs BETWEEN cell-type pairs?

Reuses the reviewed EXP-SYNPHYS-WEIGHTS framework (leave-experiments-out K=5 SOLE primary CV,
inner-CV ridge lambda, group-bootstrap CI over experiments, nested models, rare-cre collapse).

DATA: Allen SynPhys MEDIUM DB `gap_junction` table (REAL measured coupling strength, not a
boolean). Target population = significant electrical connections (pair.has_electrical=1).
PRIMARY target = log(coupling_coeff_pulse) on the POSITIVE subset (coupling is a ~log-normal
strength; the ~6% of has_electrical=1 pairs with small negative coupling are measurement noise
in genuinely weak connections — reported as a labeled robustness arm, linear-on-all).

LEAKAGE GUARD: every predictor (cell type, cell_class, target_layer, distance, intrinsic ephys)
is observable BEFORE measuring the gap junction. NO gap_junction-derived quantity is ever a
predictor. Chemical-synapse strength is NOT used to predict electrical coupling (distinct channels);
has_synapse overlap is reported as a side fact only.

POWER CAVEAT: N is small (~292 positive / ~312 all, 151 experiments) — a LOWER-POWERED analysis
than M4 weight (n~2000) / M5 STP (n~2045). CV R² is noisy here; we report group-bootstrap CIs and
flag stability. A null (CI includes 0) is the expected and still-informative outcome.

`--check` : load + shapes only.  (default): full CV -> results.json
"""
import sqlite3, json, os, argparse
import numpy as np
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
DB = "${OBRI_DATA_DIR}/synphys/synphys_r2.0_medium.sqlite"
K = 5; SEED = 20261126; NBOOT = 1000
LAM_GRID = [1.0, 10.0, 100.0, 300.0, 1000.0, 3000.0]
# intrinsic ephys features (both ends), chosen as robust/populated (parallels WEIGHTS + a few more)
EPHYS = ["rheobase", "input_resistance", "tau", "ap_width", "sag", "fi_slope",
         "ap_threshold_v", "adaptation_index"]


def load():
    c = sqlite3.connect(DB); cur = c.cursor()
    efeat_pre = ",".join(f"ipre.{f}" for f in EPHYS)
    efeat_post = ",".join(f"ipost.{f}" for f in EPHYS)
    q = f"""select g.coupling_coeff_pulse, g.junctional_conductance, g.p_val_pulse,
      p.experiment_id, p.distance, p.has_synapse,
      cpre.cre_type, cpost.cre_type, cpre.cell_class, cpost.cell_class,
      cpre.target_layer, cpost.target_layer,
      {efeat_pre}, {efeat_post}
      from gap_junction g join pair p on g.pair_id=p.id
      join cell cpre on p.pre_cell_id=cpre.id join cell cpost on p.post_cell_id=cpost.id
      left join intrinsic ipre on ipre.cell_id=cpre.id
      left join intrinsic ipost on ipost.cell_id=cpost.id
      where p.has_electrical=1 and g.coupling_coeff_pulse is not null"""
    rows = cur.execute(q).fetchall()
    c.close()
    base = ["cc", "jc", "pval", "exp", "dist", "has_syn",
            "pre_cre", "post_cre", "pre_cls", "post_cls", "pre_lay", "post_lay"]
    cols = base + [f"pre_{f}" for f in EPHYS] + [f"post_{f}" for f in EPHYS]
    return [dict(zip(cols, r)) for r in rows]


def onehot(vals, cats):
    M = np.zeros((len(vals), len(cats)))
    idx = {c: i for i, c in enumerate(cats)}
    for r, v in enumerate(vals):
        if v in idx:
            M[r, idx[v]] = 1.0
    return M


def feature_blocks(rows):
    """block_name -> (matrix, is_continuous). Categories built on FULL set (identity is not label
    info -> no leakage; ridge betas fit per train fold). rare-cre collapse (<5 experiments)."""
    B = {}
    # cell type: cre + cell_class, both ends
    pre_cre = [r["pre_cre"] or "unknown" for r in rows]; post_cre = [r["post_cre"] or "unknown" for r in rows]
    exps_of = defaultdict(set)
    for r, (a, b) in enumerate(zip(pre_cre, post_cre)):
        exps_of[a].add(rows[r]["exp"]); exps_of[b].add(rows[r]["exp"])
    keep = {k for k, v in exps_of.items() if len(v) >= 5}
    pre_cre = [x if x in keep else "other" for x in pre_cre]
    post_cre = [x if x in keep else "other" for x in post_cre]
    crecats = sorted(set(pre_cre) | set(post_cre))
    pre_cls = [r["pre_cls"] or "na" for r in rows]; post_cls = [r["post_cls"] or "na" for r in rows]
    clscats = sorted(set(pre_cls) | set(post_cls))
    B["celltype"] = (np.column_stack([onehot(pre_cre, crecats), onehot(post_cre, crecats),
                                      onehot(pre_cls, clscats), onehot(post_cls, clscats)]), False)
    # distance + layer
    dist = np.array([r["dist"] if r["dist"] is not None else np.nan for r in rows], float)
    dmed = np.nanmedian(dist); dist = np.where(np.isnan(dist), dmed, dist)
    pre_lay = [str(r["pre_lay"] or "na") for r in rows]; post_lay = [str(r["post_lay"] or "na") for r in rows]
    laycats = sorted(set(pre_lay) | set(post_lay))
    B["dist_layer"] = (np.column_stack([dist, np.log(dist + 1e-9),
                                        onehot(pre_lay, laycats), onehot(post_lay, laycats)]),
                       np.array([True, True] + [False] * (2 * len(laycats))))
    # intrinsic ephys (both ends) + missingness indicators
    feat = [f"pre_{f}" for f in EPHYS] + [f"post_{f}" for f in EPHYS]
    X = np.array([[np.nan if r[f] is None else float(r[f]) for f in feat] for r in rows])
    miss = np.isnan(X).astype(float)
    B["intrinsic"] = (np.column_stack([X, miss]),
                      np.array([True] * X.shape[1] + [False] * miss.shape[1]))
    return B


def _prep(Xtr, Xte, cont_mask):
    Xtr = Xtr.copy(); Xte = Xte.copy()
    for j in np.where(cont_mask)[0]:
        col = Xtr[:, j]; med = np.nanmedian(col) if np.isnan(col).any() else np.median(col)
        Xtr[np.isnan(Xtr[:, j]), j] = med; Xte[np.isnan(Xte[:, j]), j] = med
        mu, sd = Xtr[:, j].mean(), Xtr[:, j].std() + 1e-9
        Xtr[:, j] = (Xtr[:, j] - mu) / sd; Xte[:, j] = (Xte[:, j] - mu) / sd
    return Xtr, Xte


def _ridge(Xtr, ytr, Xte, lam):
    ymu = ytr.mean()
    beta = np.linalg.solve(Xtr.T @ Xtr + lam * np.eye(Xtr.shape[1]), Xtr.T @ (ytr - ymu))
    return Xte @ beta + ymu, ymu


def r2(pred, true):
    ss_res = np.sum((true - pred) ** 2); ss_tot = np.sum((true - true.mean()) ** 2)
    return 1 - ss_res / ss_tot if ss_tot > 0 else np.nan


def select_lam(Xtr, ytr, cont_mask, gtr):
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
    lam = select_lam(Xtr, ytr, cont_mask, gtr) if gtr is not None else 100.0
    Xtr2, Xte2 = _prep(Xtr, Xte, cont_mask)
    return _ridge(Xtr2, ytr, Xte2, lam)


def grouped_cv_preds(X, y, cont_mask, groups):
    uniq = np.array(sorted(set(groups)))
    rng = np.random.default_rng(SEED); rng.shuffle(uniq)
    fold_of = {g: i % K for i, g in enumerate(uniq)}
    fold = np.array([fold_of[g] for g in groups])
    pred = np.full(len(y), np.nan)
    for k in range(K):
        te = fold == k; tr = ~te
        if te.sum() == 0 or tr.sum() < 10:
            continue
        pred[te], _ = ridge_fit_predict(X[tr], y[tr], X[te], cont_mask, gtr=groups[tr])
    ok = np.isfinite(pred)
    return pred[ok], y[ok], groups[ok]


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
        masks.append(np.full(M.shape[1], cont) if np.isscalar(cont) else np.asarray(cont))
    return np.concatenate(masks)


def stability_across_seeds(buildX, y, groups, seeds=(1, 2, 3, 4, 5)):
    """refold under different seeds -> spread of held-out R2 (overfit/instability probe)."""
    global SEED
    s0 = SEED; vals = []
    for s in seeds:
        SEED = 20261126 + s * 101
        X, cm = buildX()
        pred, true, _ = grouped_cv_preds(X, y, cm, groups)
        vals.append(round(float(r2(pred, true)), 4))
    SEED = s0
    return vals


def variance_partition(rows, yfield, transform):
    """in-sample eta^2 of coupling explained by unordered cell-type pair (descriptive, NOT held-out).
    answers 'within vs between cell-type-pair variability'."""
    def pk(a, b):
        return tuple(sorted([a, b]))
    out = {}
    for lab, fa, fb in [("cell_class_pair", "pre_cls", "post_cls"), ("cre_pair", "pre_cre", "post_cre")]:
        g = defaultdict(list)
        for r in rows:
            if r[fa] and r[fb] and r[yfield] is not None and (r[yfield] > 0 or transform is None):
                g[pk(r[fa], r[fb])].append(transform(r[yfield]) if transform else r[yfield])
        big = {k: np.array(v) for k, v in g.items() if len(v) >= 5}
        if not big:
            out[lab] = None; continue
        allv = np.concatenate(list(big.values())); grand = allv.mean()
        ssb = sum(len(v) * (v.mean() - grand) ** 2 for v in big.values())
        ssw = sum(((v - v.mean()) ** 2).sum() for v in big.values())
        out[lab] = {"n_groups": len(big), "n": int(len(allv)),
                    "eta2_between": round(float(ssb / (ssb + ssw)), 4),
                    "within_fraction": round(float(ssw / (ssb + ssw)), 4),
                    "groups": {str(k): {"n": int(len(v)), "mean": round(float(v.mean()), 4),
                                        "sd": round(float(v.std()), 4)}
                               for k, v in sorted(big.items(), key=lambda x: -len(x[1]))}}
    return out


def run_target(rows, yvec, label, note):
    groups = np.array([r["exp"] for r in rows])
    blocks = feature_blocks(rows)
    ladders = [("M0_null", []),
               ("M1_celltype", ["celltype"]),
               ("M2_+dist_layer", ["celltype", "dist_layer"]),
               ("M3_+intrinsic", ["celltype", "dist_layer", "intrinsic"])]
    res = {}; last = 0.0
    for name, names in ladders:
        if not names:
            buildX = lambda: (np.ones((len(yvec), 1)), np.array([False]))
        else:
            buildX = (lambda nm=names: (np.column_stack([blocks[n][0] for n in nm]),
                                        cont_mask_for(blocks, nm)))
        X, cm = buildX()
        pred, true, gp = grouped_cv_preds(X, yvec, cm, groups)
        R = r2(pred, true)
        entry = {"heldout_R2": round(float(R), 4), "incremental": round(float(R - last), 4),
                 "ci95": boot_ci(pred, true, gp)}
        if names:
            entry["seed_stability_R2"] = stability_across_seeds(buildX, yvec, groups)
        res[name] = entry
        last = R
    best = max(res[m]["heldout_R2"] for m in res)
    return {"label": label, "n": len(rows), "n_experiments": int(len(set(groups))),
            "note": note, "models": res, "best_heldout_R2": round(best, 4),
            "residual_fraction_unexplained": round(1 - max(best, 0.0), 4)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    allrows = load()
    pos = [r for r in allrows if r["cc"] is not None and r["cc"] > 0]
    posjc = [r for r in allrows if r["jc"] is not None and r["jc"] > 0]
    if a.check:
        print(f"CHECK: has_electrical=1 joined={len(allrows)} coupling>0={len(pos)} "
              f"jc>0={len(posjc)} experiments(pos)={len(set(r['exp'] for r in pos))}")
        print("cre:", Counter([r['pre_cre'] or 'unk' for r in pos] + [r['post_cre'] or 'unk' for r in pos]))
        return

    out = {"design": {
        "population": "pair.has_electrical=1 (significant electrical connections), joined to gap_junction + cells",
        "primary_target": "log(coupling_coeff_pulse), positive subset",
        "robustness_target": "coupling_coeff_pulse linear, ALL has_electrical=1 (keeps ~6% small-negative noise)",
        "secondary_target": "log(junctional_conductance), positive subset",
        "cv": "leave-experiments-out K=5 (SOLE primary), inner-CV lambda, group-bootstrap CI over experiments",
        "models": "M0 null / M1 cell type (cre+cell_class, rare-cre collapse) / M2 +distance+layer / M3 +intrinsic ephys",
        "leakage_guard": "no gap_junction-derived quantity is a predictor; chemical strength NOT used",
        "seed": SEED, "nboot": NBOOT},
    }
    out["primary_log_coupling_coeff_pulse"] = run_target(
        pos, np.array([np.log(r["cc"]) for r in pos]), "log(coupling_coeff_pulse) | coupling>0",
        "PRIMARY. log of a ~log-normal strength; positive (significant) connections only.")
    out["robustness_linear_coupling_all"] = run_target(
        allrows, np.array([r["cc"] for r in allrows]), "coupling_coeff_pulse (linear, all has_electrical=1)",
        "ROBUSTNESS. keeps 20 small-negative-coupling noise connections; linear target.")
    out["secondary_log_junctional_conductance"] = run_target(
        posjc, np.array([np.log(r["jc"]) for r in posjc]), "log(junctional_conductance) | jc>0",
        "SECONDARY. absolute conductance (Siemens), positive subset.")

    # within vs between cell-type-pair variability (descriptive, in-sample)
    out["variance_partition_coupling_coeff_pulse_log"] = variance_partition(pos, "cc", np.log)

    # side facts (NOT predictors)
    both = sum(1 for r in allrows if r["has_syn"] == 1)
    out["side_facts"] = {
        "has_electrical_and_has_synapse": int(both),
        "fraction_electrical_pairs_also_chemical": round(both / len(allrows), 3),
        "negative_coupling_count": int(sum(1 for r in allrows if r["cc"] is not None and r["cc"] <= 0)),
        "meaning": "electrical+chemical co-occurrence reported only; chemical strength NOT used as a predictor"}
    out["power_caveat"] = (f"N_primary={len(pos)} across {len(set(r['exp'] for r in pos))} experiments — "
                           "LOWER-POWERED than M4 weight (~2000) / M5 STP (~2045). CV R2 is noisy; "
                           "read CI width + seed_stability_R2 spread before any conclusion.")
    json.dump(out, open(os.path.join(HERE, "results.json"), "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
