#!/usr/bin/env python3
"""
EXP-CIRCUIT-RECON-MULTI (B3) — defined multi-neuron circuit reconstruction runner.

Frozen pre-registration: experiments/EXP-CIRCUIT-RECON-MULTI/DESIGN.md (REV2) +
frozen_manifest.json. Obey exactly. CPU only, no downloads, no agents.

Question: does the textbook-FIXED crab pyloric connectome + the observed state of the
remaining measured neurons reconstruct a WITHHELD neuron's held-out phase, beyond the
canonical rhythm (grand-/condition-mean) and a shuffled-connectome null, within the
reliability ceiling? Collective-consistency / missing-node completion — NOT ab-initio
rhythm generation.

Model: connectome-constrained phase-consistency linear model.
  FIXED: adjacency + synapse signs (textbook pyloric diagram, population-canonical);
         phase reference phaseOn_PD==0; predictor-derivation rule (see manifest).
  FIT  : a few SHARED scalar coupling weights + intercept per target, fit ONCE across
         training preps/conditions (NOT per-prep/per-condition), signs constrained >=0.
"""
import json, hashlib, itertools
import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear

HERE = "experiments/EXP-CIRCUIT-RECON-MULTI"
DATA = "data/raw/stg_pyloric/_unz/data/analyzed/NetworkVariability_subset_fixedFrqs_20230221.xlsx"
SEED = 20231127
N_SHUFFLES = 200
B_BOOT = 5000
INCONCLUSIVE = 0.02

# ---- fixed textbook wiring among measured {PD,LP,PY} (all inhibitory) ----
REAL_EDGES = [("PD", "LP"), ("PD", "PY"), ("LP", "PD"), ("PY", "LP")]
ALL_DIRECTED = [(a, b) for a in ("PD", "LP", "PY") for b in ("PD", "LP", "PY") if a != b]  # 6
NEURONS = ("PD", "LP", "PY")

TARGETS = [  # (neuron, feature, label)
    ("PY", "phaseOn", "PRIMARY"),
    ("LP", "phaseOn", "secondary"),
    ("LP", "phaseOff", "secondary"),
    ("PY", "phaseOff", "UNDERPOWERED"),
]


def col(feat, neuron):
    return f"{feat}_{neuron}_extra"


def connectome_predictors(target_neuron, edges):
    """Predictors from a (possibly shuffled) directed inhibitory adjacency.
    incoming j->i  => phaseOff_j (release at presynaptic offset)
    outgoing i->k  => phaseOff_k (collective-consistency via postsynaptic offset)
    drop phaseOn_PD (==0) and the withheld neuron's own features.
    """
    preds = []
    for (pre, post) in edges:
        if post == target_neuron and pre != target_neuron:
            preds.append(col("phaseOff", pre))
        if pre == target_neuron and post != target_neuron:
            preds.append(col("phaseOff", post))
    # dedup, drop constant phaseOn_PD and own-neuron cols
    out = []
    for p in preds:
        if p in out:
            continue
        if p == "phaseOn_PD_extra":
            continue
        if f"_{target_neuron}_" in p:
            continue
        out.append(p)
    return out


def wrap_resid(pred, true):
    d = pred - true
    return (d + 0.5) % 1.0 - 0.5


def rmse(pred, true):
    r = wrap_resid(np.asarray(pred), np.asarray(true))
    return float(np.sqrt(np.mean(r ** 2)))


def fit_sign_constrained(Xtr, ytr, signs):
    """Bounded least squares: intercept free, coeff k bounded by sign (>=0 if +1, <=0 if -1)."""
    n = Xtr.shape[1]
    A = np.column_stack([np.ones(len(Xtr)), Xtr])
    lo = np.full(n + 1, -np.inf)
    hi = np.full(n + 1, np.inf)
    for k, s in enumerate(signs):
        if s > 0:
            lo[k + 1] = 0.0
        else:
            hi[k + 1] = 0.0
    res = lsq_linear(A, ytr, bounds=(lo, hi), max_iter=200)
    return res.x


def predict_model(d, target_col, preds, signs, train_idx, test_idx):
    tr, te = d.loc[train_idx], d.loc[test_idx]
    if len(preds) == 0:  # degenerate shuffle: intercept only == grand mean
        return np.full(len(te), tr[target_col].mean())
    Xtr = tr[preds].values
    beta = fit_sign_constrained(Xtr, tr[target_col].values, signs)
    Xte = te[preds].values
    return np.column_stack([np.ones(len(te)), Xte]) @ beta


def predict_unconstrained(d, target_col, preds, train_idx, test_idx):
    tr, te = d.loc[train_idx], d.loc[test_idx]
    Xtr = np.column_stack([np.ones(len(tr))] + [tr[p].values for p in preds])
    beta, *_ = np.linalg.lstsq(Xtr, tr[target_col].values, rcond=None)
    Xte = np.column_stack([np.ones(len(te))] + [te[p].values for p in preds])
    return Xte @ beta


def leave_out_predictions(d, target_col, group_col, real_preds, ceiling_preds, shuffles, rng):
    """One held-out prediction per row, for every model. Returns dict model-> array aligned to d.index."""
    idx = list(d.index)
    groups = d[group_col].unique()
    out = {k: np.full(len(idx), np.nan) for k in
           ["connectome", "grand", "cond", "ceiling"]}
    shuf_preds = np.full((len(shuffles), len(idx)), np.nan)
    pos = {ix: i for i, ix in enumerate(idx)}
    signs_real = [1.0] * len(real_preds)
    for g in groups:
        test_idx = d.index[d[group_col] == g]
        train_idx = d.index[d[group_col] != g]
        tr = d.loc[train_idx]
        tpos = [pos[ix] for ix in test_idx]
        # connectome
        out["connectome"][tpos] = predict_model(d, target_col, real_preds, signs_real, train_idx, test_idx)
        # grand mean
        out["grand"][tpos] = tr[target_col].mean()
        # condition mean (train condition mean; fallback grand)
        cmeans = tr.groupby("condi")[target_col].mean()
        out["cond"][tpos] = [cmeans.get(c, tr[target_col].mean()) for c in d.loc[test_idx, "condi"]]
        # ceiling
        out["ceiling"][tpos] = predict_unconstrained(d, target_col, ceiling_preds, train_idx, test_idx)
        # shuffles
        for si, (edges, signs) in enumerate(shuffles):
            tn = target_col.split("_")[1]
            sp = connectome_predictors(tn, edges)
            ssigns = signs[:len(sp)] if len(signs) >= len(sp) else [1.0] * len(sp)
            shuf_preds[si, tpos] = predict_model(d, target_col, sp, ssigns, train_idx, test_idx)
    return out, shuf_preds


def make_shuffles(rng, n):
    """n random (topology, signs) shuffles of the subgraph: pick 4 of 6 directed edges, random signs."""
    shuffles = []
    for _ in range(n):
        k = len(REAL_EDGES)
        sel = rng.choice(len(ALL_DIRECTED), size=k, replace=False)
        edges = [ALL_DIRECTED[i] for i in sel]
        signs = list(rng.choice([1.0, -1.0], size=4))  # per-predictor sign budget
        shuffles.append((edges, signs))
    return shuffles


def cluster_bootstrap_delta(d, model_pred, base_pred, target_col, group_col, B, rng):
    """prep-grouped cluster bootstrap of Delta = RMSE_model - RMSE_base (paired, pooled-residual)."""
    y = d[target_col].values
    groups = d[group_col].values
    uniq = np.unique(groups)
    # per-group row index lists
    gidx = {g: np.where(groups == g)[0] for g in uniq}
    deltas = np.empty(B)
    base_rmse = np.empty(B)
    model_rmse = np.empty(B)
    for b in range(B):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        rows = np.concatenate([gidx[g] for g in pick])
        rm = rmse(model_pred[rows], y[rows])
        rb = rmse(base_pred[rows], y[rows])
        model_rmse[b] = rm
        base_rmse[b] = rb
        deltas[b] = rm - rb
    def ci(a):
        return float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))
    return {
        "delta_mean": float(np.mean(deltas)), "delta_ci": ci(deltas),
        "model_rmse_ci": ci(model_rmse), "base_rmse_ci": ci(base_rmse),
    }


def column_shuffle_null(d, target_neuron, feat, connectome_preds):
    """Stronger discriminating null (prep-out): compare the connectome-implied predictor
    set against EVERY 2-column subset of the non-target measured neurons' phase features
    (best sign per subset). If a non-connectome column set matches/beats the connectome
    set, the specific wiring carries no identifiable payoff over generic coupling.
    Addresses the REV2 3-node shuffle-degeneracy concern at column granularity.
    """
    target_col = col(feat, target_neuron)
    others = [n for n in NEURONS if n != target_neuron]
    pool = []
    for n in others:
        for ph in ("phaseOn", "phaseOff"):
            pool.append(col(ph, n))
    dd = d.dropna(subset=[target_col] + pool).reset_index(drop=True)
    pool = [p for p in pool if dd[p].std() > 1e-9]  # drop phaseOn_PD (==0)

    def lopo_rmse(preds, signs):
        pred = np.full(len(dd), np.nan)
        for g in dd["pathName"].unique():
            trm = (dd["pathName"] != g).values
            tem = (dd["pathName"] == g).values
            beta = fit_sign_constrained(dd.loc[trm, preds].values, dd.loc[trm, target_col].values, signs)
            pred[tem] = np.column_stack([np.ones(tem.sum()), dd.loc[tem, preds].values]) @ beta
        return rmse(pred, dd[target_col].values)

    rows = []
    for sub in itertools.combinations(pool, 2):
        best = min(lopo_rmse(list(sub), list(sg)) for sg in itertools.product([1.0, -1.0], repeat=2))
        rows.append({"cols": [s.replace("_extra", "") for s in sub],
                     "best_rmse": best,
                     "is_connectome_set": set(sub) == set(connectome_preds)})
    rows.sort(key=lambda r: r["best_rmse"])
    conn_rmse = next(r["best_rmse"] for r in rows if r["is_connectome_set"])
    rank = [r["is_connectome_set"] for r in rows].index(True) + 1
    return {"subsets": rows, "connectome_set_rmse": conn_rmse,
            "connectome_rank_of": len(rows), "connectome_rank": rank}


def run_split(d, group_col, split_name, rng):
    shuffles = make_shuffles(rng, N_SHUFFLES)
    rows = []
    for neuron, feat, label in TARGETS:
        target_col = col(feat, neuron)
        others = [n for n in NEURONS if n != neuron]
        ceiling_preds = []
        for n in others:
            for ph in ("phaseOn", "phaseOff"):
                c = col(ph, n)
                ceiling_preds.append(c)
        dd = d.dropna(subset=[target_col] + ceiling_preds).copy()
        ceiling_preds = [p for p in ceiling_preds if dd[p].std() > 1e-9]  # drop phaseOn_PD
        real_preds = connectome_predictors(neuron, REAL_EDGES)
        real_preds = [p for p in real_preds if p in dd.columns]
        preds_out, shuf_preds = leave_out_predictions(
            dd, target_col, group_col, real_preds, ceiling_preds, shuffles, rng)
        y = dd[target_col].values
        res = {
            "target": f"{feat}_{neuron}", "label": label, "N": int(len(dd)),
            "split": split_name,
            "connectome_predictors": real_preds,
            "rmse": {k: rmse(v, y) for k, v in preds_out.items()},
        }
        # shuffled null distribution
        shuf_rmse = np.array([rmse(shuf_preds[i], y) for i in range(len(shuffles))])
        res["shuffle_null"] = {
            "mean": float(np.mean(shuf_rmse)),
            "pct2.5": float(np.percentile(shuf_rmse, 2.5)),
            "pct50": float(np.percentile(shuf_rmse, 50)),
            "best(min)": float(np.min(shuf_rmse)),
            "frac_shuffles_beating_connectome": float(np.mean(shuf_rmse <= res["rmse"]["connectome"])),
        }
        # Pearson r for connectome
        pc = preds_out["connectome"]
        res["pearson_r_connectome"] = float(np.corrcoef(pc, y)[0, 1])
        # cluster bootstrap deltas vs condition-mean (prep-out) / grand (both) / shuffle-median
        res["boot"] = {}
        bases = {"grand": preds_out["grand"]}
        if group_col != "condi":   # condition-mean only meaningful on prep-out
            bases["cond"] = preds_out["cond"]
        # representative shuffle = the shuffle at the median RMSE
        med_i = int(np.argsort(shuf_rmse)[len(shuf_rmse) // 2])
        bases["shuffle_median"] = shuf_preds[med_i]
        for bname, bpred in bases.items():
            res["boot"][bname] = cluster_bootstrap_delta(
                dd, pc, bpred, target_col, group_col, B_BOOT, rng)
        # stronger discriminating null (prep-out only; column-granularity)
        if group_col == "pathName":
            res["column_shuffle_null"] = column_shuffle_null(d, neuron, feat, real_preds)
        rows.append(res)
    return rows


def main():
    rng = np.random.default_rng(SEED)
    sha = hashlib.sha256(open(DATA, "rb").read()).hexdigest()
    df = pd.read_excel(DATA)
    s3 = df[df["set"] == "set3"].copy().reset_index(drop=True)
    results = {
        "data_sha256": sha, "cohort": "set3", "n_rows": int(len(s3)),
        "n_preps": int(s3["pathName"].nunique()),
        "n_conditions": int(s3["condi"].nunique()),
        "seed": SEED, "n_shuffles": N_SHUFFLES, "B_bootstrap": B_BOOT,
        "inconclusive_band": INCONCLUSIVE,
    }
    results["prep_out"] = run_split(s3, "pathName", "leave-one-PREP-out", np.random.default_rng(SEED))
    results["condition_out"] = run_split(s3, "condi", "leave-one-CONDITION-out", np.random.default_rng(SEED + 1))
    json.dump(results, open(f"{HERE}/results.json", "w"), indent=2)
    # console summary
    print("=== PRIMARY: leave-one-PREP-out ===")
    for r in results["prep_out"]:
        rm = r["rmse"]
        print(f"\n[{r['label']}] {r['target']} N={r['N']} preds={r['connectome_predictors']}")
        print(f"  RMSE connectome={rm['connectome']:.4f}  cond-mean={rm['cond']:.4f}  "
              f"grand={rm['grand']:.4f}  ceiling={rm['ceiling']:.4f}")
        print(f"  shuffle-null mean={r['shuffle_null']['mean']:.4f} "
              f"best={r['shuffle_null']['best(min)']:.4f} "
              f"frac_beating={r['shuffle_null']['frac_shuffles_beating_connectome']:.3f}")
        for bn, bv in r["boot"].items():
            lo, hi = bv["delta_ci"]
            print(f"  Delta vs {bn}: {bv['delta_mean']:+.4f} CI[{lo:+.4f},{hi:+.4f}]")
    print("\n=== SECONDARY: leave-one-CONDITION-out (vs grand+shuffle only) ===")
    for r in results["condition_out"]:
        rm = r["rmse"]
        print(f"[{r['label']}] {r['target']}: connectome={rm['connectome']:.4f} "
              f"grand={rm['grand']:.4f} shuffle_mean={r['shuffle_null']['mean']:.4f} "
              f"frac_beating={r['shuffle_null']['frac_shuffles_beating_connectome']:.3f}")
    print("\nWrote", f"{HERE}/results.json")


if __name__ == "__main__":
    main()
