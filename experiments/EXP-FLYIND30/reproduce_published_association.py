"""EXP-FLYIND30 — reproduce the de Bivort (eLife 90511) published individual-preference
associations on DEVELOPMENT data, as harness/data validation.

This is NOT the held-out blind test (that is a separate leave-one-fly-out protocol frozen in R2
and run once). Here we recompute the paper's own descriptive full-sample correlations from the
released reduced tables, to confirm we parse and understand the data correctly, and to measure the
behavioral-reliability CEILING (test-retest) that bounds any predictor. No pre-registration is
locked by this script.

Scope: in-silico analysis of CC-BY-4.0 public data (Zenodo 10.5281/zenodo.14252278). Data never
committed (.research_data gitignored); only derived statistics are written to the result JSON.
"""
import csv, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..", "..", ".research_data", "odor_individuality", "dev_tables")
RESULT = os.path.join(HERE, "results", "result_reproduce_association.json")
RNG = np.random.default_rng(0)


def _read_cols(path):
    with open(path) as f:
        rows = list(csv.reader(f))
    header = rows[0]
    cols = {h: [] for h in header}
    for r in rows[1:]:
        if not any(c.strip() for c in r):
            continue
        for h, v in zip(header, r):
            try:
                cols[h].append(float(v))
            except ValueError:
                cols[h].append(np.nan)
    return {h: np.asarray(v, float) for h, v in cols.items()}


def pearson_boot(x, y, nboot=10000):
    """Pearson r + r^2 + 95% bootstrap CI (paired resample over flies). numpy-only."""
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    n = len(x)
    r = float(np.corrcoef(x, y)[0, 1])
    idx = np.arange(n)
    rs = []
    for _ in range(nboot):
        b = RNG.choice(idx, size=n, replace=True)
        xb, yb = x[b], y[b]
        if np.std(xb) == 0 or np.std(yb) == 0:
            continue
        rs.append(np.corrcoef(xb, yb)[0, 1])
    lo, hi = np.percentile(rs, [2.5, 97.5])
    return {"n": int(n), "r": r, "r2": float(r * r),
            "r_ci95": [float(lo), float(hi)],
            "r2_ci95": [float(lo * abs(lo)) if lo < 0 else float(lo * lo),
                        float(hi * hi)]}


def main():
    out = {"experiment": "EXP-FLYIND30 reproduce published association (dev data)",
           "scope": "Full-sample descriptive reproduction of eLife 90511 figure data; NOT the "
                    "held-out blind test. Validates data parsing + measures reliability ceiling.",
           "data_doi": "10.5281/zenodo.14252278", "license": "CC-BY-4.0", "analyses": {}}

    # --- PN arm: measured vs predicted preference (paper Fig 1M + Fig 2C) ---
    pn = _read_cols(os.path.join(D, "PN_PC2_interp_scores.csv"))
    beh = pn["OCT-MCH behavior scores"]
    fig1m = pn["PN PC2 scores (Fig 1M)"]       # predicted (trained-model, test flies)
    fig2c = pn["PN PC2 interpreted (Fig 2C)"]  # interpreted PC2 axis
    out["analyses"]["PN_PC2_Fig1M_vs_behavior"] = pearson_boot(fig1m, beh)
    out["analyses"]["PN_PC2_Fig2C_vs_behavior"] = pearson_boot(fig2c, beh)

    # --- ORN arm: Brp-Short PC2 vs preference (paper Fig 3F) ---
    orn = _read_cols(os.path.join(D, "ORN_Brp_scores.csv"))
    out["analyses"]["ORN_Brp_PC2_vs_behavior"] = pearson_boot(
        orn["ORN Brp-Short PC2"], orn["OCT-MCH preference"])

    # --- behavioral reliability CEILING: preference persistence hour 0 vs hour 3 ---
    per = _read_cols(os.path.join(D, "OCT-MCH_behavior_persistence.csv"))
    rel = pearson_boot(per["OCT-MCH hour 0"], per["OCT-MCH hour 3"])
    out["analyses"]["behavior_persistence_0h_vs_3h"] = rel

    # --- honest contextualization: predicted-variance vs reliable-variance ---
    r2_pred = out["analyses"]["PN_PC2_Fig1M_vs_behavior"]["r2"]
    r2_ceiling = rel["r2"]
    out["interpretation"] = {
        "reliability_ceiling_r2": r2_ceiling,
        "PN_predictive_r2": r2_pred,
        "fraction_of_reliable_variance_captured": (r2_pred / r2_ceiling) if r2_ceiling > 0 else None,
        "note": "Behavior is a noisy individual trait; persistence r2 is the max any predictor can "
                "reach. Report predictive r2 BOTH absolutely and as a fraction of this ceiling. "
                "This is a correlate (L1), not a reconstructed mechanism.",
    }
    os.makedirs(os.path.dirname(RESULT), exist_ok=True)
    with open(RESULT, "w") as f:
        json.dump(out, f, indent=2)

    print("=== EXP-FLYIND30 reproduction (dev data, full-sample) ===")
    for k, v in out["analyses"].items():
        print(f"{k}: n={v['n']} r={v['r']:+.3f} r2={v['r2']:.3f} "
              f"r_CI[{v['r_ci95'][0]:+.3f},{v['r_ci95'][1]:+.3f}]")
    fr = out["interpretation"]["fraction_of_reliable_variance_captured"]
    print(f"reliability ceiling r2={r2_ceiling:.3f} | PN predictive r2={r2_pred:.3f} | "
          f"fraction of reliable variance = {fr:.2f}" if fr else "")
    print(f"[wrote] {RESULT}")


if __name__ == "__main__":
    main()
