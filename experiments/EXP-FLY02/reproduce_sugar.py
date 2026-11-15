"""EXP-FLY02 — Bounded reproduction of the Shiu 'sugarR' activation experiment (PRD v2.0 §6).

Runs the published connectome-based LIF model (external/shiu, MIT) activating 21 right-
hemisphere sugar-sensing neurons, and checks that spikes propagate through the 127,400-neuron
/ 14.7M-edge network as reported. BOUNDED first pass (few trials, serial) with a measured
resource profile (EXP-FLY04) before any full 30-trial run.

Evidence: `reproduced reference simulation` -- software reproducibility + a common baseline,
NOT biological reconstruction (PRD §3).

Run: .venv/bin/python experiments/EXP-FLY02/reproduce_sugar.py [n_run]
"""
from __future__ import annotations

import os
import resource
import sys
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHIU = os.path.join(ROOT, "external", "shiu")
RES = os.path.join(ROOT, "results", "fly")          # gitignored
os.makedirs(RES, exist_ok=True)
sys.path.insert(0, SHIU)
os.chdir(SHIU)                                        # model uses relative data paths

NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def main():
    import pandas as pd
    from brian2 import Hz
    from model import default_params as params
    from model import run_exp
    import utils as utl

    n_run = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    params = dict(params)
    params["n_run"] = n_run                           # bounded (published default 30)
    exp = f"sugarR_bounded_n{n_run}"
    config = {
        "path_res": RES,
        "path_comp": os.path.join(SHIU, "2023_03_23_completeness_630_final.csv"),
        "path_con": os.path.join(SHIU, "2023_03_23_connectivity_630_final.parquet"),
        "n_proc": 1,                                  # serial: bound peak memory (full model/trial)
    }
    print(f"EXP-FLY02 — Shiu sugarR bounded reproduction (630 release)")
    print(f"  activating {len(NEU_SUGAR)} sugar neurons @ {params['r_poi']}, "
          f"n_run={n_run}, t_run={params['t_run']}, n_proc=1\n")

    t0 = time.time()
    run_exp(exp_name=exp, neu_exc=NEU_SUGAR, params=params, force_overwrite=True, **config)
    elapsed = time.time() - t0
    maxrss_gb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6  # KB->GB on Linux

    # load result, compute spike stats
    out = os.path.join(RES, f"{exp}.parquet")
    df = pd.read_parquet(out)
    total_spikes = len(df)
    n_neurons_fired = df["flywire_id"].nunique() if "flywire_id" in df.columns else df.iloc[:, 0].nunique()
    print(f"\n[result]")
    print(f"  wall-clock (build+{n_run} trials) : {elapsed:.1f} s  "
          f"({elapsed/n_run:.1f} s/trial)")
    print(f"  peak memory                       : {maxrss_gb:.2f} GB")
    print(f"  total spikes ({n_run} trials)     : {total_spikes:,}  "
          f"(~{total_spikes/n_run:,.0f}/trial; paper ~>400k over 30 trials)")
    print(f"  distinct neurons that fired       : {n_neurons_fired:,} / 127,400")
    print(f"  cols                              : {list(df.columns)}")
    # top-rate neurons (are sugar neurons among the most active?)
    try:
        counts = df.iloc[:, 0].value_counts().head(5)
        print(f"  top-5 firing neuron ids (counts)  : {dict(counts)}")
        print(f"  (sugar neurons in top set: "
              f"{sum(int(i) in NEU_SUGAR for i in counts.index)}/5)")
    except Exception as e:
        print("  top-neuron summary skipped:", e)
    print("status=completed")


if __name__ == "__main__":
    main()
