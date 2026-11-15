"""EXP-FLY03 / EXP-FLY04 -- cross-backend reproduction + performance benchmark of the
Shiu connectome LIF model (external/shiu, MIT, 630 release) under the documented sugarR
activation.

Runs the SAME graph / equations / stimulus (21 right-hemisphere sugar neurons @ 150 Hz,
1 s trials) under a selectable Brian2 execution backend, serially (n_proc=1), and records:
  - spike statistics (total spikes, spikes/trial, neurons fired, activated-neuron rate,
    whether the top neurons are the sugar neurons)  -> for statistical equivalence
  - wall-clock split into build vs run, real-time factor, peak RSS (self + children)
    -> for the EXP-FLY04 performance table.

Stochastic model: trials are independent Poisson draws, so backends are compared on
spike-rate statistics + total spikes, NOT bit-identical output (PRD; reproduce_sugar.py).

Backends (--device):
  runtime_cython     Brian2 runtime, cython codegen (needs g++)   [default, == EXP-FLY02]
  runtime_numpy      Brian2 runtime, pure-numpy codegen (no compiler needed)
  cpp_standalone     Brian2 C++ standalone (needs g++)

Usage:
  python run_backend.py --device cpp_standalone --n-run 3 --host local \
      --out results/backend_local_cpp.json
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import resource
import sys
import time

# ---- locate the Shiu model + 630 data (overridable for off-host runs) --------------
DEF_SHIU = os.environ.get("SHIU_DIR") or os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "external", "shiu"))

NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def maxrss_gb(which):
    return resource.getrusage(which).ru_maxrss / 1e6  # KB->GB on Linux


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="runtime_cython",
                    choices=["runtime_cython", "runtime_numpy", "cpp_standalone"])
    ap.add_argument("--n-run", type=int, default=3)
    ap.add_argument("--host", default="local", help="label for the host in the output")
    ap.add_argument("--shiu", default=DEF_SHIU)
    ap.add_argument("--standalone-dir", default=None,
                    help="scratch dir for cpp_standalone build (default: tmp under cwd)")
    ap.add_argument("--seed-base", type=int, default=1000)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    shiu = os.path.abspath(args.shiu)
    sys.path.insert(0, shiu)
    os.chdir(shiu)

    import pandas as pd
    import brian2
    from brian2 import Hz, ms, set_device, device, seed, prefs, Network
    from model import default_params, create_model
    from model import poi  # PoissonInput helper

    path_comp = os.path.join(shiu, "2023_03_23_completeness_630_final.csv")
    path_con = os.path.join(shiu, "2023_03_23_connectivity_630_final.parquet")

    # flywire id -> brian index
    df_comp = pd.read_csv(path_comp, index_col=0)
    flyid2i = {j: i for i, j in enumerate(df_comp.index)}
    i2flyid = {i: j for j, i in flyid2i.items()}
    exc = [flyid2i[n] for n in NEU_SUGAR]
    n_neurons = len(df_comp)

    params = dict(default_params)
    params["n_run"] = args.n_run

    standalone = args.device == "cpp_standalone"
    if args.device == "runtime_numpy":
        prefs.codegen.target = "numpy"
    elif args.device == "runtime_cython":
        prefs.codegen.target = "cython"

    sa_dir = args.standalone_dir or os.path.join(shiu, "_sa_build")

    t_run_s = float(params["t_run"] / brian2.second)

    print(f"[EXP-FLY03] backend={args.device} host={args.host} brian2={brian2.__version__}")
    print(f"  neurons={n_neurons:,} activating {len(exc)} sugar neurons @ {params['r_poi']} "
          f"n_run={args.n_run} t_run={t_run_s}s serial")

    per_trial = []
    build_s_tot = 0.0
    run_s_tot = 0.0
    t0 = time.time()
    n_edges = None
    for trial in range(args.n_run):
        if standalone:
            set_device("cpp_standalone", directory=f"{sa_dir}_{trial}", build_on_run=False)
        seed(args.seed_base + trial)

        tb = time.time()
        neu, syn, spk_mon = create_model(path_comp, path_con, params)
        poi_inp, neu = poi(neu, exc, [], params)
        net = Network(neu, syn, spk_mon, *poi_inp)
        if not standalone:
            # runtime: building synapses happens here (connect already called); time the run
            build_s = time.time() - tb
            tr = time.time()
            net.run(params["t_run"])
            run_s = time.time() - tr
        else:
            # standalone: net.run just records; device.build compiles+runs
            net.run(params["t_run"])
            build_s = time.time() - tb  # python-side graph construction + codegen prep
            tr = time.time()
            device.build(directory=f"{sa_dir}_{trial}", compile=True, run=True, clean=True)
            run_s = time.time() - tr

        # spike stats
        trains = {k: v for k, v in spk_mon.spike_trains().items() if len(v)}
        tot = sum(len(v) for v in trains.values())
        if n_edges is None:
            n_edges = len(syn)
        # firing rate per fired neuron (Hz) this trial
        rates = {i2flyid[i]: len(v) / t_run_s for i, v in trains.items()}
        sugar_rates = [rates[f] for f in NEU_SUGAR if f in rates]
        top = sorted(rates.items(), key=lambda kv: -kv[1])[:10]
        top_sugar = sum(1 for fid, _ in top if fid in NEU_SUGAR)
        per_trial.append({
            "trial": trial,
            "total_spikes": tot,
            "n_fired": len(trains),
            "mean_sugar_rate_hz": (sum(sugar_rates) / len(sugar_rates)) if sugar_rates else 0.0,
            "n_sugar_fired": len(sugar_rates),
            "top10_sugar_count": top_sugar,
            "build_s": round(build_s, 2),
            "run_s": round(run_s, 2),
        })
        build_s_tot += build_s
        run_s_tot += run_s
        print(f"  trial {trial}: spikes={tot:,} fired={len(trains):,} "
              f"sugar_rate~{per_trial[-1]['mean_sugar_rate_hz']:.1f}Hz "
              f"build={build_s:.1f}s run={run_s:.1f}s")

        if standalone:
            device.reinit()
            device.activate()

    wall = time.time() - t0
    tot_spikes = sum(p["total_spikes"] for p in per_trial)
    sim_s = t_run_s * args.n_run
    peak_self = maxrss_gb(resource.RUSAGE_SELF)
    peak_child = maxrss_gb(resource.RUSAGE_CHILDREN)
    peak = max(peak_self, peak_child)

    summary = {
        "exp": "EXP-FLY03/FLY04",
        "device": args.device,
        "host": args.host,
        "hostname": platform.node(),
        "brian2": brian2.__version__,
        "python": platform.python_version(),
        "release": "630",
        "n_neurons": n_neurons,
        "n_weighted_edges": n_edges,
        "n_run": args.n_run,
        "t_run_s": t_run_s,
        "sim_seconds_total": sim_s,
        "activation": {"sugar_neurons": len(exc), "r_poi_hz": float(params["r_poi"] / Hz)},
        "total_spikes": tot_spikes,
        "mean_spikes_per_trial": tot_spikes / args.n_run,
        "wall_s_total": round(wall, 2),
        "build_s_total": round(build_s_tot, 2),
        "run_s_total": round(run_s_tot, 2),
        "wall_s_per_trial": round(wall / args.n_run, 2),
        "run_s_per_trial": round(run_s_tot / args.n_run, 2),
        # real-time factor: simulated biological seconds / run wall seconds (>1 = faster than RT)
        "realtime_factor_run": round(sim_s / run_s_tot, 4) if run_s_tot else None,
        "realtime_factor_wall": round(sim_s / wall, 4),
        "peak_rss_gb_self": round(peak_self, 2),
        "peak_rss_gb_children": round(peak_child, 2),
        "peak_rss_gb": round(peak, 2),
        "per_trial": per_trial,
    }
    print("\n[summary]", json.dumps({k: v for k, v in summary.items() if k != "per_trial"}, indent=2))

    if args.out:
        outp = os.path.abspath(os.path.join(os.environ.get("ORIG_CWD", shiu), args.out)) \
            if not os.path.isabs(args.out) else args.out
        os.makedirs(os.path.dirname(outp), exist_ok=True)
        with open(outp, "w") as f:
            json.dump(summary, f, indent=2)
        print("wrote", outp)


if __name__ == "__main__":
    os.environ.setdefault("ORIG_CWD", os.getcwd())
    main()
