#!/usr/bin/env python
"""EXPLORATORY pilot (run AFTER prereg freeze commit 664b928).

Implements the pre-registered primary test on the clean 4-session block to assess
POWER: tie-fair top-1/top-5 cell identification (later-from-earlier) via Jaccard
similarity on binary ICMS fingerprints, vs a shuffled-identity (mismatched-cell)
null, with a cell-cluster bootstrap CI. Plus confound probe: identification
accuracy vs inter-session learning gap.

This is EXPLORATORY power assessment, not the final scaled result. Light numpy.
"""
import numpy as np, json, os

OUT = os.path.join(os.path.dirname(__file__), "artifacts")
B = np.load(os.path.join(OUT, "fp_clean_block.npy"))  # (4,250,28) binary
nses, ncell, ncond = B.shape
rng = np.random.default_rng(0)


def jaccard_matrix(A, Bm):
    # A,Bm: (n,ncond) binary -> (n,n) jaccard, rows=A query, cols=Bm ref
    A = A.astype(float); Bm = Bm.astype(float)
    inter = A @ Bm.T
    a = A.sum(1)[:, None]; b = Bm.sum(1)[None, :]
    union = a + b - inter
    with np.errstate(divide="ignore", invalid="ignore"):
        J = np.where(union > 0, inter / union, 0.0)
    return J


def tie_fair_topk(J, k=1):
    # J[i,j] similarity of query i (later) to ref j (earlier); true match is i==j.
    # exclude queries with all-zero similarity row (no signal / all-zero fp)
    n = J.shape[0]
    scores = []
    valid = 0
    for i in range(n):
        row = J[i]
        if row.max() <= 0:
            continue  # query cell has no overlap with anyone -> excluded (pre-reg)
        valid += 1
        true = row[i]
        # top-1 tie-fair
        mx = row.max()
        if true >= mx - 1e-12:
            ntied = int((row >= mx - 1e-12).sum())
            s1 = 1.0 / ntied
        else:
            s1 = 0.0
        # top-5 (rank-based, tie-fair: count strictly-greater +1)
        greater = int((row > true + 1e-12).sum())
        s5 = 1.0 if greater < k else 0.0
        scores.append((i, s1, s5))
    return scores, valid


def eval_pair(earlier, later):
    J = jaccard_matrix(B[later], B[earlier])  # query=later, ref=earlier
    scores, valid = tie_fair_topk(J, k=5)
    return J, scores, valid


def main():
    res = {"freeze_commit": "664b928", "exploratory": True,
           "window": "clean block sessions 1-4, 28 conds, 250 cells", "pairs": {}}
    # all ordered earlier->later pairs
    pairs = [(e, l) for e in range(nses) for l in range(nses) if l > e]
    per_cell = {i: [] for i in range(ncell)}  # tie-fair top1 per cell across pairs
    pair_acc = []
    gap_acc = {}
    for e, l in pairs:
        J, scores, valid = eval_pair(e, l)
        top1 = np.mean([s[1] for s in scores]) if scores else 0.0
        top5 = np.mean([s[2] for s in scores]) if scores else 0.0
        gap = l - e
        res["pairs"][f"{e}->{l}"] = {"n_valid_queries": valid,
                                     "tiefair_top1": round(top1, 4),
                                     "top5": round(top5, 4), "gap": gap}
        pair_acc.append(top1)
        gap_acc.setdefault(gap, []).append(top1)
        for i, s1, s5 in scores:
            per_cell[i].append(s1)

    obs = float(np.mean(pair_acc))
    res["observed_mean_tiefair_top1"] = round(obs, 4)
    res["top5_chance"] = round(5 / ncell, 4)
    res["acc_by_learning_gap"] = {str(g): round(float(np.mean(v)), 4) for g, v in sorted(gap_acc.items())}

    # ---- shuffled-identity null (mismatched cell) ----
    NPERM = 5000
    null = np.empty(NPERM)
    # precompute J matrices
    Js = {(e, l): jaccard_matrix(B[l], B[e]) for e, l in pairs}
    for p in range(NPERM):
        accs = []
        for (e, l), J in Js.items():
            perm = rng.permutation(ncell)  # shuffle true-match identity
            Jp = J[:, perm]  # ref columns permuted -> true match no longer at i,i
            # recompute tie-fair top1 against permuted identity (true match for query i is where perm==i)
            inv = np.argsort(perm)
            n = J.shape[0]; s = 0.0; v = 0
            for i in range(n):
                row = Jp[i]
                if row.max() <= 0:
                    continue
                v += 1
                true = row[inv[i]]
                mx = row.max()
                if true >= mx - 1e-12:
                    s += 1.0 / int((row >= mx - 1e-12).sum())
            accs.append(s / v if v else 0.0)
        null[p] = np.mean(accs)
    res["null_mean"] = round(float(null.mean()), 4)
    res["null_p99"] = round(float(np.percentile(null, 99)), 4)
    res["null_p95"] = round(float(np.percentile(null, 95)), 4)
    res["perm_p_value"] = round(float((null >= obs).mean()), 5)

    # ---- cell-cluster bootstrap CI ----
    NBOOT = 2000
    cell_mean = np.array([np.mean(per_cell[i]) if per_cell[i] else 0.0 for i in range(ncell)])
    boot = np.empty(NBOOT)
    for b in range(NBOOT):
        idx = rng.integers(0, ncell, ncell)
        boot[b] = cell_mean[idx].mean()
    res["bootstrap_ci95"] = [round(float(np.percentile(boot, 2.5)), 4),
                             round(float(np.percentile(boot, 97.5)), 4)]

    # ---- decision rule evaluation (per frozen PREREG) ----
    gate_perm = obs > res["null_p99"]
    gate_boot = res["bootstrap_ci95"][0] > res["null_mean"]
    gate_eff = obs >= 0.06
    res["decision"] = {
        "exceeds_null_p99": bool(gate_perm),
        "boot_ci_lower_gt_null_median": bool(gate_boot),
        "effect_floor_0.06": bool(gate_eff),
        "verdict": "GO/positive" if (gate_perm and gate_boot and gate_eff)
                   else ("NULL/negative" if not gate_perm else "AMBIGUOUS/underpowered"),
    }
    json.dump(res, open(os.path.join(OUT, "pilot_result.json"), "w"), indent=2)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
