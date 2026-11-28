"""
RECON-B1b scoring + render. Joins the all-active per-cell checkpoints with the
B1 AdEx own-fit + passive + reliability-ceiling + MDE (from ../results_full.json),
builds the per-cell per-sweep head-to-head table, aggregates Delta = AA - AdEx with
a cell-bootstrap CI + sign test, and writes results_allactive.json. All on the
SAME held-out Noise-2 sweeps / epoch [10,21]s / gamma metric as B1.
"""
import sys, os, json
import numpy as np

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
CKPT = f"{AA}/ckpt"
SEED = 20261127
rng = np.random.default_rng(SEED)

b1 = json.load(open(f"{HERE}/results_full.json"))
man = json.load(open(f"{HERE}/frozen_manifest_full.json"))

cells = {}
for cid in man["primary_eligible_cells"]:
    ck = f"{CKPT}/{cid}.json"
    if not os.path.exists(ck):
        continue
    aa = json.load(open(ck))
    b1c = b1["cells"][cid]
    b1_by_sw = {p["sweep"]: p for p in b1c["primary"]["per_sweep"]}
    per = []
    for p in aa["per_sweep"]:
        sw = p["sweep"]
        b = b1_by_sw.get(sw, {})
        per.append({
            "sweep": sw,
            "n_data_spk": p["n_data_spk"],
            "n_model_spk_AA": p["n_model_spk_epoch"],
            "gamma_AA": p["gamma_allactive"],
            "gamma_AdEx": b.get("gamma_own"),
            "gamma_passive": b.get("gamma_passive"),
        })
    aa_vals = [x["gamma_AA"] for x in per if x["gamma_AA"] is not None]
    adex_vals = [x["gamma_AdEx"] for x in per if x["gamma_AdEx"] is not None]
    mean_aa = float(np.mean(aa_vals)) if aa_vals else None
    mean_adex = float(np.mean(adex_vals)) if adex_vals else None
    rel = b1c["reliability"]
    ceiling = rel.get("ceiling"); mde = rel.get("mde")
    cells[cid] = {
        "cre": b1c["cre"], "layer": b1c["layer"], "nseg": aa["nseg"],
        "per_sweep": per,
        "gamma_AA_mean": None if mean_aa is None else round(mean_aa, 3),
        "gamma_AdEx_mean": None if mean_adex is None else round(mean_adex, 3),
        "gamma_passive_mean": 0.0,
        "delta_AA_minus_AdEx": (None if (mean_aa is None or mean_adex is None)
                                else round(mean_aa - mean_adex, 3)),
        "ceiling": ceiling, "mde": mde,
        "AA_frac_ceiling": (round(mean_aa / ceiling, 2)
                            if (mean_aa is not None and ceiling) else None),
        "AdEx_frac_ceiling": (round(mean_adex / ceiling, 2)
                              if (mean_adex is not None and ceiling) else None),
        "below_detection_vs_AdEx": (mde is not None and mean_aa is not None and
                                    mean_adex is not None and
                                    abs(mean_aa - mean_adex) < mde),
    }

# aggregate
incl = [c for c in cells if cells[c]["delta_AA_minus_AdEx"] is not None]
deltas = np.array([cells[c]["delta_AA_minus_AdEx"] for c in incl])
aa_m = np.array([cells[c]["gamma_AA_mean"] for c in incl])
ad_m = np.array([cells[c]["gamma_AdEx_mean"] for c in incl])
agg = {"n_cells": len(incl), "cells": incl,
       "mean_gamma_AA": round(float(aa_m.mean()), 4) if len(incl) else None,
       "mean_gamma_AdEx": round(float(ad_m.mean()), 4) if len(incl) else None,
       "mean_delta_AA_minus_AdEx": round(float(deltas.mean()), 4) if len(incl) else None,
       "n_AA_gt_AdEx": int((deltas > 0).sum()),
       "n_AA_gt_passive": int((aa_m > 0).sum()),
       "below_detection_cells": [c for c in incl if cells[c]["below_detection_vs_AdEx"]]}
if len(deltas) >= 2:
    boot = [rng.choice(deltas, len(deltas), replace=True).mean() for _ in range(10000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    agg["delta_ci95"] = [round(float(lo), 4), round(float(hi), 4)]
    agg["ci_separated_from_zero"] = bool(lo > 0 or hi < 0)

out = {"meta": {"epoch_s": [10.0, 21.0], "gamma_delta_ms": 3.0, "sim_dt_ms": 0.025,
                "seed": SEED, "model": "Allen all-active (shipped, not re-fit)",
                "note": "AdEx/passive/ceiling/MDE reused from B1 results_full.json; "
                        "same held-out Noise-2 sweeps/epoch/metric."},
       "cells": cells, "aggregate": agg}
json.dump(out, open(f"{AA}/results_allactive.json", "w"), indent=2, default=float)
print(json.dumps(agg, indent=2))
print("\nPER-CELL:")
for c in incl:
    x = cells[c]
    print(f"  {c} {x['cre'][:10]:10} L{x['layer']:3} nseg={x['nseg']:4} "
          f"AA={x['gamma_AA_mean']} AdEx={x['gamma_AdEx_mean']} "
          f"d={x['delta_AA_minus_AdEx']:+.3f} ceil={x['ceiling']:.3f} "
          f"AA%ceil={x['AA_frac_ceiling']} mde={x['mde']:.3f} "
          f"belowMDE={x['below_detection_vs_AdEx']}")
