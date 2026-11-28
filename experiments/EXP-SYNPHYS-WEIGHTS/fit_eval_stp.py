#!/usr/bin/env python3
"""EXP-SYNPHYS-STP — extension of EXP-SYNPHYS-WEIGHTS to SHORT-TERM PLASTICITY (M5).

Same independently-reviewed framework (leave-experiments-out K=5, inner-CV lambda, group-bootstrap,
nested predictors) — ONLY the target changes: stp_initial_50hz (signed STP index, no log). Question:
is short-term plasticity predictable from cell type + measured biology, held out by preparation?
Literature (Campagnola 2022) says STP regime is postsynaptic-type-dependent → contrast with the
WEIGHT result (amplitude ~unpredictable from type). Reuses reviewed functions from fit_eval.py.
"""
import sqlite3, json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fit_eval import feature_blocks, grouped_cv_preds, cont_mask_for, boot_ci, r2, DB  # reviewed funcs


def load_stp():
    c = sqlite3.connect(DB)
    q = """select d.stp_initial_50hz, p.distance, p.experiment_id,
      cpre.cre_type, cpost.cre_type, cpre.cell_class, cpost.cell_class,
      ipre.rheobase, ipre.input_resistance, ipre.tau, ipre.ap_width,
      ipost.rheobase, ipost.input_resistance, ipost.tau, ipost.ap_width
      from dynamics d join pair p on d.pair_id=p.id
      join cell cpre on p.pre_cell_id=cpre.id join cell cpost on p.post_cell_id=cpost.id
      left join intrinsic ipre on ipre.cell_id=cpre.id
      left join intrinsic ipost on ipost.cell_id=cpost.id
      where d.qc_pass=1 and d.stp_initial_50hz is not null and p.distance is not null"""
    rows = c.execute(q).fetchall(); c.close()
    cols = ["stp", "dist", "exp", "pre_cre", "post_cre", "pre_cls", "post_cls",
            "pre_rheo", "pre_rin", "pre_tau", "pre_apw", "post_rheo", "post_rin", "post_tau", "post_apw"]
    return [dict(zip(cols, r)) for r in rows]


def run(rows):
    y = np.array([r["stp"] for r in rows], float)
    groups = np.array([r["exp"] for r in rows])
    blocks = feature_blocks(rows)
    ladders = [("M0_null", []), ("M1_distance", ["distance"]),
               ("M2_+cellclass", ["distance", "cellclass"]),
               ("M3_+intrinsic", ["distance", "cellclass", "intrinsic"]),
               ("M4_+cre", ["distance", "cellclass", "intrinsic", "cre"])]
    res = {}; last = 0.0
    for name, names in ladders:
        if not names:
            X = np.ones((len(y), 1)); cm = np.array([False])
        else:
            cm = cont_mask_for(blocks, names); X = np.column_stack([blocks[n][0] for n in names])
        pred, true, gp = grouped_cv_preds(X, y, cm, groups)
        R = r2(pred, true)
        res[name] = {"heldout_R2": round(float(R), 4), "incremental": round(float(R - last), 4),
                     "ci95": boot_ci(pred, true, gp)}
        last = R
    best = max(res[m]["heldout_R2"] for m in res)
    return {"n": len(rows), "models": res, "best_heldout_R2": round(best, 4),
            "residual_fraction_unexplained": round(1 - max(best, 0.0), 4)}


def main():
    rows = load_stp()
    out = {"target": "stp_initial_50hz (short-term plasticity index; neg=depression, pos=facilitation)",
           "pooled_all_synapses": run(rows),
           "notes": ["same reviewed framework as EXP-SYNPHYS-WEIGHTS; leave-experiments-out K=5",
                     "STP is a normalized index (no log); detectable synapses with qc_pass dynamics only",
                     "contrast target: tests whether STP is MORE type-predictable than amplitude"]}
    json.dump(out, open(os.path.join(HERE, "results_stp.json"), "w"), indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
