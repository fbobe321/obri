"""EXP-FLY04b -- Brian2 ground-truth reference for the torch equivalence check.

Runs ONE sugarR trial of the published Shiu model (external/shiu model.py, unmodified)
in the SAME environment used to benchmark the torch re-implementation, and prints the
spike statistics the torch run must match: total spikes, #neurons fired, sugar mean
rate, and whether the top-firing neurons are the sugar neurons. Also dumps per-neuron
counts to a .npy for a distribution comparison.

This imports the reference model.py read-only; it does not modify any shiu file.

Run (on a host with Brian2 + the shiu data):
    .venv/bin/python brian2_ref.py --shiu shiu --seed 1000 --out results/brian2_ref_seed1000.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np

NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shiu", default="shiu")
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--drive", default="poisson", choices=["poisson", "regular"],
                    help="sugar drive: Poisson (default) or deterministic 150Hz regular (RNG-free)")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    shiu = os.path.abspath(args.shiu)
    sys.path.insert(0, shiu)
    import numpy as np
    import pandas as pd
    import brian2
    from brian2 import seed as b2seed, ms, mV, SpikeGeneratorGroup, Synapses
    from model import default_params, create_model, poi

    path_comp = os.path.join(shiu, "2023_03_23_completeness_630_final.csv")
    path_con = os.path.join(shiu, "2023_03_23_connectivity_630_final.parquet")
    comp = pd.read_csv(path_comp, index_col=0)
    flyid2i = {j: i for i, j in enumerate(comp.index)}
    sugar_idx = [flyid2i[s] for s in NEU_SUGAR]
    n = len(comp)

    params = dict(default_params)
    b2seed(args.seed)

    t0 = time.time()
    neu, syn, spk_mon = create_model(path_comp, path_con, params)
    extra = []
    if args.drive == "regular":
        # deterministic 150 Hz drive identical to torch_lif.regular_drive_steps():
        # sugar neuron i gets an event every `period` steps, staggered by off=(i*3)%period.
        dt_ms = float(brian2.defaultclock.dt / ms)
        period = round(1000.0 / float(params["r_poi"] / brian2.Hz) / dt_ms)
        n_steps = round(float(params["t_run"] / ms) / dt_ms)
        gi, gt = [], []
        for i in range(len(sugar_idx)):
            off = (i * 3) % period
            for step in range(off, n_steps, period):
                gi.append(i)
                gt.append(step * dt_ms)
        gen = SpikeGeneratorGroup(len(sugar_idx), np.array(gi), np.array(gt) * ms)
        drv = Synapses(gen, neu, on_pre="v_post += w_drive")
        drv.namespace["w_drive"] = params["w_syn"] * params["f_poi"]
        drv.connect(i=list(range(len(sugar_idx))), j=sugar_idx)
        neu.rfc[sugar_idx] = 0 * ms          # Poisson targets have no refractory (as in poi())
        extra = [gen, drv]
        net = brian2.Network(neu, syn, spk_mon, *extra)
    else:
        poi_inp, neu = poi(neu, sugar_idx, [], params)
        net = brian2.Network(neu, syn, spk_mon, *poi_inp)
    build_s = time.time() - t0

    t1 = time.time()
    net.run(params["t_run"])
    run_s = time.time() - t1

    idx = np.asarray(spk_mon.i)
    counts = np.bincount(idx, minlength=n)
    total = int(counts.sum())
    n_fired = int((counts > 0).sum())
    sugar_counts = counts[sugar_idx]
    t_run_s = float(params["t_run"] / brian2.second)
    sugar_rate = float(sugar_counts.mean() / t_run_s)
    order = np.argsort(counts)[::-1][:10]
    sugar_set = set(sugar_idx)
    top10 = [(int(i), int(counts[i]), int(i in sugar_set)) for i in order]
    top10_sugar = sum(c[2] for c in top10)

    res = {
        "backend": "brian2",
        "brian2_version": brian2.__version__,
        "seed": args.seed,
        "n_neurons": n,
        "t_run_s": t_run_s,
        "build_s": build_s,
        "run_s": run_s,
        "total_spikes": total,
        "n_neurons_fired": n_fired,
        "sugar_mean_rate_hz": sugar_rate,
        "sugar_n_fired": int((sugar_counts > 0).sum()),
        "top10_are_sugar": top10_sugar,
        "top10": top10,
    }
    print(json.dumps(res, indent=2))
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(res, f, indent=2)
        np.save(args.out.replace(".json", "_counts.npy"), counts)
        print("wrote", args.out)


if __name__ == "__main__":
    main()
