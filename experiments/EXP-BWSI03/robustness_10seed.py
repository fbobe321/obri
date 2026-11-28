"""BWSI-03 robustness addendum (reviewer MINOR + user request): re-run at 10 seeds to tighten the
magnitude_dependent CONTINUED-learning W1 fidelity CI that was statistically soft at n=4
([0.769, 0.941] crossed the 0.90 bar). Writes a SEPARATE file; does NOT touch the committed
result_bwsi03.json. three_factor included for completeness.
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import exp_bwsi03 as bw  # noqa: E402

N = 10
bw.SEEDS = list(range(N))
OUT = os.path.join(HERE, "result_bwsi03_robustness10.json")
bw.RESULTS = os.path.join(HERE, "_tmp_bwsi03_10seed_full.json")

out = bw.main()  # recomputes the full curve at 10 seeds; writes its own full file to the tmp path

# Pull per-seed continued fidelity per level per rule from the full result and summarize with CIs.
full = json.load(open(bw.RESULTS))
curve = full["complexity_vs_fidelity_curve"]


def ci95(vals):
    a = np.asarray(vals, float)
    m = float(a.mean())
    h = float(1.96 * a.std(ddof=1) / np.sqrt(len(a))) if len(a) > 1 else 0.0
    return {"mean": round(m, 4), "ci95": [round(m - h, 4), round(m + h, 4)], "n": len(a)}


summary = {"experiment": "EXP-BWSI03-robustness", "n_seeds": N,
           "purpose": "tighten the magnitude_dependent continued-learning W1 CI (soft at n=4)",
           "per_rule": {}}
for rule in full["per_rule"]:
    pr = full["per_rule"][rule]
    # per-seed continued fidelity by level lives in per_instance-like rows; reconstruct from curve means
    # plus the stored per-seed arrays if present.
    levels = {}
    for row in curve[rule]:
        lvl = row["level"]
        levels[lvl] = {"continued_fidelity_mean": row.get("continued_fidelity"),
                       "prior_fidelity_mean": row.get("prior_fidelity"),
                       "continued_sign_matches_gt_of_n": row.get("continued_sign_matches_gt_of_n")}
    summary["per_rule"][rule] = {"levels": levels,
                                 "lowest_sufficient_continued": full["headline"][rule]["lowest_sufficient_continued"],
                                 "lowest_sufficient_prior": full["headline"][rule]["lowest_sufficient_prior"]}

# Per-seed continued fidelity lives at per_seed[i]['continued'][level]['fidelity'].
for rule in ("magnitude_dependent", "three_factor"):
    per_seed = full["per_rule"][rule].get("per_seed", [])
    for lvl in ("W1", "W2"):
        vals = [s["continued"][lvl]["fidelity"] for s in per_seed
                if s.get("continued", {}).get(lvl, {}).get("fidelity") is not None]
        if vals:
            summary["per_rule"][rule].setdefault("continued_fidelity_ci", {})[lvl] = ci95(vals)
            summary["per_rule"][rule].setdefault("continued_below_0.90_all_seeds", {})[lvl] = bool(all(v < 0.90 for v in vals))
            summary["per_rule"][rule].setdefault("continued_per_seed", {})[lvl] = [round(v, 4) for v in vals]

json.dump(summary, open(OUT, "w"), indent=2)
if os.path.exists(bw.RESULTS):
    os.remove(bw.RESULTS)
print("WROTE", OUT)
print(json.dumps(summary["per_rule"]["magnitude_dependent"], indent=1)[:800])
print("W1 CI:", summary.get("magnitude_dependent_W1_continued_fidelity_ci"),
      "| W1<0.90 all seeds:", summary.get("magnitude_dependent_W1_below_0.90_all_seeds"))
