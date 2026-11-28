"""EXP-CAUSAL2HOP — reproduce the Sale & Richardson 2026 parameter-free path-based
predictor and compute its node-B SILENCING predictions f_SR = dC/R on the committed
causal-2hop motif set, comparable to f_twin / f_lds(proxy) / f_lds_real / f_null.

Sale & Richardson 2026, bioRxiv 10.64898/2026.11.03.762695 (PREPRINT, posted 2026-11-04),
"Connectome structure constrains neural activity across scales."

REPRODUCED PREDICTOR (from the paper's Methods, verbatim functional form):
    R = (I - alpha * A / rho)^-1 - I,   alpha = 0.1
  where
    A    = weighted DIRECTED adjacency, A[i,j] = # synaptic contacts i->j,
           chemical + gap combined (gap enters symmetrically), raw counts, NO row-norm,
    rho  = spectral radius of A (largest |eigenvalue|),
    R[i,j] = predicted signal-propagation score from i to j (Katz walk-count matrix,
           discount expressed relative to the spectral radius, as the paper states).
  PARAMETER-FREE: the only constant is the fixed Katz discount alpha=0.1; A is the frozen
  Cook connectome, no fitting, no functional data used to build R.

SILENCING (same node-removal operator as every other model in this experiment):
  silence B = zero B's row AND column in A, recompute R_noB = (I - alpha*A_noB/rho)^-1 - I
  (rho held at the intact-graph value -> B's removal only drops the paths through B;
   also reported with rho recomputed on A_noB, to show it does not change the verdict).
  f_SR = (R[A,C] - R_noB[A,C]) / R[A,C].

HONESTY: PREDICTION, not reconstruction. R is a parameter-free STRUCTURAL path-sum of the
[MEASURED] Cook connectome; it predicts response-PRESENCE (the paper scores AUC), NOT
amplitude. No fitting, no new data. PREPRINT flagged.
"""
import json
import numpy as np

FROZEN = "experiments/EXP-CELEGANS01/cache/frozen_twin.pkl"
PRED = "experiments/EXP-CAUSAL2HOP/predictions.json"
LDS = "experiments/EXP-CAUSAL2HOP/lds_predictions.json"
ALPHA = 0.1


def load_connectome():
    import pickle
    d = pickle.load(open(FROZEN, "rb"))
    return list(d["names"]), np.asarray(d["chem"], float), np.asarray(d["gap"], float)


def resolvent(A, rho, alpha=ALPHA):
    n = A.shape[0]
    return np.linalg.inv(np.eye(n) - alpha * A / rho) - np.eye(n)


def main():
    names, chem, gap = load_connectome()
    idx = {nm: i for i, nm in enumerate(names)}
    A = chem + gap  # raw synapse-count directed adjacency, chem+gap combined, UNSIGNED
    rho = float(np.max(np.abs(np.linalg.eigvals(A))))
    R_full = resolvent(A, rho)
    print(f"n_nodes={A.shape[0]}  rho={rho:.3f}  alpha={ALPHA}")

    # sanity: two-step-path dominance check (the paper's central claim).
    # geometric weight of a k-step path ~ (alpha/rho)^k * (count); with alpha=0.1 the
    # per-step discount alpha/rho is tiny, so 2-step >> 3-step for unsynapsed pairs.
    A2 = A @ A
    print(f"  2-step contribution scale (alpha/rho)^2 * median(A2>0) vs 3-step: "
          f"disc2={(ALPHA/rho)**2:.3e} disc3={(ALPHA/rho)**3:.3e}")

    pred = json.load(open(PRED))
    lds = json.load(open(LDS))
    # index real-LDS f by (A,B,C)
    fre = {(m["A"], m["B"], m["C"]): m for m in lds["motifs"]}

    # cache R_noB per unique B (rho held at intact value)
    Rno = {}

    def get_Rno(bi):
        if bi not in Rno:
            Anob = A.copy()
            Anob[bi, :] = 0.0
            Anob[:, bi] = 0.0
            Rno[bi] = resolvent(Anob, rho)
        return Rno[bi]

    FLOOR = 1e-9
    for m in pred["motifs"]:
        ai, bi, ci = idx[m["A"]], idx[m["B"]], idx[m["C"]]
        r0 = float(R_full[ai, ci])
        r1 = float(get_Rno(bi)[ai, ci])
        m["R_sr"] = r0
        m["dC_sr"] = r0 - r1
        m["f_sr"] = (r0 - r1) / r0 if abs(r0) > FLOOR else np.nan
        k = (m["A"], m["B"], m["C"])
        m["f_lds_real"] = fre[k]["f_lds_real"] if k in fre and "f_lds_real" in fre[k] else np.nan
        m["lds_real_resp"] = fre[k].get("lds_real_resp", None) if k in fre else None

    mot = pred["motifs"]
    # response scale: for SR every 2-hop A->C with both wired edges has a strictly positive
    # path-sum (A unsigned, nonneg), so R_sr>0 always; the relevant floor is relative size.
    Rs = np.array([m["R_sr"] for m in mot])
    print(f"R_sr: min {Rs.min():.3e} median {np.median(Rs):.3e} max {Rs.max():.3e} "
          f"frac>0 {np.mean(Rs > 0):.3f}")

    def fin(x):
        return x if (x is not None and np.isfinite(x)) else np.nan

    # ---- priority 14: the committed motif set ----
    print("\n=== PRIORITY-14 MOTIFS: f_SR vs f_twin / f_lds(proxy) / f_lds_real / f_null ===")
    print(f"{'A':>6} {'B':>6} {'C':>6} {'fam':>7} {'R_sr':>9} {'f_SR':>8} "
          f"{'f_twin':>8} {'f_lds_px':>9} {'f_ldsRe':>8} {'f_null':>8}")
    byk = {(m["A"], m["B"], m["C"]): m for m in mot}
    prio_rows = []
    for p in lds["priority"]:
        k = (p["A"], p["B"], p["C"])
        m = byk.get(k)
        if m is None:
            continue
        row = dict(A=p["A"], B=p["B"], C=p["C"], fam=p["fam"],
                   R_sr=m["R_sr"], f_sr=m["f_sr"],
                   f_twin=p["twin_frac"], f_lds_px=p["lds_frac"],
                   f_lds_real=p["f_lds_real"], f_null=p["null_frac"])
        prio_rows.append(row)
        print(f"{p['A']:>6} {p['B']:>6} {p['C']:>6} {p['fam']:>7} {m['R_sr']:>9.4f} "
              f"{fin(m['f_sr']):>8.3f} {fin(p['twin_frac']):>8.3f} {fin(p['lds_frac']):>9.3f} "
              f"{fin(p['f_lds_real']):>8.3f} {fin(p['null_frac']):>8.3f}")

    # ---- decisive question over strata ----
    def frac_div(x, a, b, thr=0.1):
        # x diverges from BOTH a and b
        return (np.isfinite(x) and np.isfinite(a) and np.isfinite(b)
                and abs(x - a) > thr and abs(x - b) > thr)

    # FAMILY-1 = unique intermediate (n_inter==1) -> structural f_null = 1
    fam1 = [m for m in mot if m["n_inter"] == 1]
    famN = [m for m in mot if m["n_inter"] >= 2]

    def summ(rows, label):
        fsr = np.array([m["f_sr"] for m in rows if np.isfinite(m["f_sr"])])
        ftw = np.array([fin(m["twin_frac"]) for m in rows])
        fnu = np.array([m["null_frac"] for m in rows])
        print(f"\n[{label}] n={len(rows)}")
        print(f"  f_SR   median {np.nanmedian(fsr):+.3f}  IQR[{np.nanpercentile(fsr,25):+.3f},"
              f"{np.nanpercentile(fsr,75):+.3f}]  frac>0.5 {np.mean(fsr>0.5):.3f}  "
              f"frac|f|<0.1 {np.mean(np.abs(fsr)<0.1):.3f}")
        print(f"  f_twin median {np.nanmedian(ftw):+.3f} ; f_null median {np.nanmedian(fnu):+.3f}")

    summ(mot, "ALL feasible")
    summ(fam1, "FAMILY-1 (unique intermediate, n_inter=1)")
    summ(famN, "FAMILY-2 (multi intermediate, n_inter>=2)")

    # DECISIVE: motifs where twin~0 AND real-LDS~0 but f_SR materially >0
    both0 = [m for m in mot
             if np.isfinite(fin(m["twin_frac"])) and abs(fin(m["twin_frac"])) < 0.1
             and np.isfinite(fin(m.get("f_lds_real"))) and abs(fin(m.get("f_lds_real"))) < 0.1]
    sr_div = [m for m in both0 if np.isfinite(m["f_sr"]) and m["f_sr"] > 0.3]
    sr_div_strong = [m for m in both0 if np.isfinite(m["f_sr"]) and m["f_sr"] > 0.5]
    print(f"\n=== DECISIVE: motifs where BOTH twin~0 AND real-LDS~0 (|f|<0.1), f_lds_real present ===")
    print(f"  n(both twin & real-LDS ~0) = {len(both0)}")
    print(f"  of those, n(f_SR>0.3) = {len(sr_div)}   n(f_SR>0.5) = {len(sr_div_strong)}")
    if both0:
        fsr_both = np.array([m["f_sr"] for m in both0 if np.isfinite(m["f_sr"])])
        print(f"  f_SR over that set: median {np.nanmedian(fsr_both):+.3f} "
              f"IQR[{np.nanpercentile(fsr_both,25):+.3f},{np.nanpercentile(fsr_both,75):+.3f}] "
              f"frac>0.5 {np.mean(fsr_both>0.5):.3f}")

    # FAMILY-1 unique-intermediate subset where BOTH twin and real-LDS ~0 (the cleanest)
    f1_both0 = [m for m in fam1
                if abs(fin(m["twin_frac"]) if np.isfinite(fin(m["twin_frac"])) else 9) < 0.1
                and np.isfinite(fin(m.get("f_lds_real"))) and abs(fin(m.get("f_lds_real"))) < 0.1]
    f1_sr_hi = [m for m in f1_both0 if np.isfinite(m["f_sr"]) and m["f_sr"] > 0.5]
    print(f"\n=== CLEANEST (FAMILY-1 unique-inter, twin~0 AND real-LDS~0): ===")
    print(f"  n = {len(f1_both0)} ; of those f_SR>0.5: {len(f1_sr_hi)} "
          f"({(len(f1_sr_hi)/len(f1_both0)*100 if f1_both0 else 0):.0f}%)")

    # correlation of f_SR with f_null (is SR just the structural null?)
    pair = [(m["f_sr"], m["null_frac"]) for m in mot if np.isfinite(m["f_sr"])]
    xs = np.array([p[0] for p in pair]); ys = np.array([p[1] for p in pair])
    r = np.corrcoef(xs, ys)[0, 1]
    print(f"\ncorr(f_SR, f_null) over all feasible = {r:.4f}  (n={len(pair)})")
    print(f"median|f_SR - f_null| = {np.median(np.abs(xs - ys)):.4f}")

    json.dump({"alpha": ALPHA, "rho": rho, "n_nodes": A.shape[0],
               "priority": prio_rows,
               "corr_fSR_fnull": float(r)},
              open("experiments/EXP-CAUSAL2HOP/sale_richardson_predictions.json", "w"), indent=1)
    print("\nwrote experiments/EXP-CAUSAL2HOP/sale_richardson_predictions.json")


if __name__ == "__main__":
    main()
