#!/usr/bin/env python
"""EXP-NSE02 -- Simulate SCALED fly connectome networks with the validated torch LIF.

Combines EXP-NSE01 (deterministic connectome graph expansion, projectv/scaling/
graph_expand.py) with EXP-FLY04b (the vectorized torch-CUDA LIF validated against
Brian2, experiments/EXP-FLY04b/torch_lif.py) to actually SIMULATE the scaled
networks and MEASURE what happens with size.

FRAMING HONESTY (PRD v2.0 Workstream G, EXP-NSE02). Scaling is EXPLORATORY. A graph
with k times as many nodes is NOT a reconstruction of a larger animal, and more
neurons does NOT imply intelligence / consciousness / emergence. This script measures
three SEPARATE, concrete things only:
  (1) computational feasibility  -- does it run, finite & bounded, at what compute cost?
  (2) dynamical stability        -- balanced / silent / runaway firing regime?
  (3) functional preservation    -- is the real network's low-rate regime preserved?
Capability / emergence is NOT measured here (deferred to NSE03/04). We measure.

This script does NOT edit graph_expand.py or torch_lif.py; it imports both and reuses
the validated LIF `simulate()` verbatim (including its Brian2-faithful
`block_refrac_input=True` refractory-input-discard default).

Drive (matched across scales/strategies):
  - replication kx : the real sugar-neuron Poisson drive in EACH copy (21*k driven
    neurons), i.e. the natural scaled version of the FLY04b drive. Driven neurons
    get rfc=0 exactly like real sugar neurons.
  - proportional : there are NO biological sugar neurons in a Chung-Lu graph, so we
    apply a CONTROLLED matched drive of round(21*scale) randomly-chosen nodes at the
    same 150 Hz Poisson rate (same driven FRACTION as 1x). This isolates "random
    degree/E-I-preserving structure" from "scale".

Usage (run on a CUDA GPU host, with graph_expand.py + torch_lif.py importable):
    python scaled_sim.py --device cuda --parquet <staging-dir>/shiu/<conn>.parquet \
        --configs real_1x proportional_1x replicate_2x proportional_2x \
                  replicate_5x proportional_5x --n-run 2 --out results/nse02_cuda.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import numpy as np
import torch


# ---------------------------------------------------------------------------
# Imports of the two validated modules (NOT edited here)
# ---------------------------------------------------------------------------
def _import_deps(fly_bench: str, graph_expand_dir: str):
    for p in (fly_bench, graph_expand_dir):
        if p and p not in sys.path:
            sys.path.insert(0, p)
    import torch_lif as TL            # validated LIF (EXP-FLY04b)
    import graph_expand as gx         # deterministic expansion (EXP-NSE01)
    return TL, gx


# ---------------------------------------------------------------------------
# Build the torch sparse propagation matrix A[post, pre] = sign*contacts*W_SYN
# (identical convention to torch_lif.load_network; scipy not required)
# ---------------------------------------------------------------------------
def build_A(graph, w_syn: float, device, dtype=torch.float32):
    post = torch.from_numpy(graph.post.astype(np.int64))
    pre = torch.from_numpy(graph.pre.astype(np.int64))
    w = (torch.from_numpy(graph.sign.astype(np.float64))
         * torch.from_numpy(graph.contacts.astype(np.float64))).to(dtype) * w_syn
    A = (torch.sparse_coo_tensor(torch.stack([post, pre]), w,
                                 size=(graph.n_nodes, graph.n_nodes))
         .coalesce().to_sparse_csr().to(device))
    finite = bool(torch.isfinite(A.values()).all().item())
    wmin = float(A.values().min().item())
    wmax = float(A.values().max().item())
    return A, {"A_finite": finite, "A_w_min": wmin, "A_w_max": wmax,
               "A_nnz": int(A.values().numel())}


def sugar_local_indices(parquet_path, sugar_flyids):
    """Map the 21 sugar FlyIDs into graph_expand's contiguous node index space.

    graph_expand.load_real_connectome relabels nodes by np.unique(concat(pre_id,
    post_id)); we reproduce that uniq array and searchsorted the sugar FlyIDs so the
    1x drive matches the biological sugar neurons exactly (FLY04b cross-check)."""
    import pandas as pd
    df = pd.read_parquet(parquet_path, columns=["Presynaptic_ID", "Postsynaptic_ID"])
    uniq = np.unique(np.concatenate([df["Presynaptic_ID"].to_numpy(),
                                     df["Postsynaptic_ID"].to_numpy()]))
    idx = np.searchsorted(uniq, np.asarray(sugar_flyids, dtype=uniq.dtype))
    if not np.all(uniq[idx] == np.asarray(sugar_flyids, dtype=uniq.dtype)):
        raise RuntimeError("sugar FlyID not found in connectome node set")
    return idx.astype(np.int64)


def driven_set(strategy, scale, base_n, sugar_local, n_nodes, seed):
    """Driven-neuron indices for a config (see module docstring)."""
    if strategy == "replicate":
        k = int(round(scale))
        offs = (np.arange(k, dtype=np.int64) * base_n).reshape(-1, 1)
        return (offs + sugar_local.reshape(1, -1)).reshape(-1).astype(np.int64)
    # proportional / random: matched COUNT of random nodes, deterministic
    rng = np.random.default_rng(int(seed) + 777)
    n_drv = int(round(len(sugar_local) * scale))
    return np.sort(rng.choice(n_nodes, size=n_drv, replace=False)).astype(np.int64)


# ---------------------------------------------------------------------------
# Measured regime / stability / distribution metrics from per-neuron spike counts
# ---------------------------------------------------------------------------
def regime_metrics(counts_np, n_nodes, t_sec, driven_idx, n_rfc, dt_ms):
    counts_np = counts_np.astype(np.int64)
    finite = bool(np.isfinite(counts_np).all())
    total = int(counts_np.sum())
    rates = counts_np / t_sec                       # Hz per neuron
    mean_rate = total / n_nodes / t_sec
    n_fired = int((counts_np > 0).sum())
    driven_mask = np.zeros(n_nodes, dtype=bool)
    driven_mask[driven_idx] = True
    nd = ~driven_mask
    nd_rates = rates[nd]
    nd_total = int(counts_np[nd].sum())
    # refractory-limited ceiling (non-sugar neurons): 1 spike per (refractory+1 step)
    sat_hz = 1000.0 / (max(n_rfc, 1) * dt_ms)
    pct = {f"p{p}": float(np.percentile(rates, p)) for p in (50, 90, 99, 99.9)}
    nd_pct = {f"ndp{p}": float(np.percentile(nd_rates, p)) for p in (50, 90, 99, 99.9)} \
        if nd.any() else {}
    # coarse rate histogram (Hz bins) for the distribution shape
    bins = [0, 1e-9, 0.5, 2, 10, 50, 100, 200, 1e9]
    hist, _ = np.histogram(rates, bins=bins)
    return {
        "counts_finite": finite,
        "total_spikes": total,
        "mean_rate_hz": float(mean_rate),
        "n_fired": n_fired,
        "frac_fired": float(n_fired / n_nodes),
        "max_count": int(counts_np.max()),
        "max_rate_hz": float(rates.max()),
        "sat_ceiling_hz": float(sat_hz),
        "driven_mean_rate_hz": float(rates[driven_idx].mean()),
        "driven_n": int(len(driven_idx)),
        "nondriven_total_spikes": nd_total,
        "nondriven_mean_rate_hz": float(nd_rates.mean()) if nd.any() else 0.0,
        "nondriven_frac_fired": float((counts_np[nd] > 0).mean()) if nd.any() else 0.0,
        "nondriven_frac_above_50hz": float((nd_rates > 50).mean()) if nd.any() else 0.0,
        "rate_percentiles": pct,
        "nondriven_rate_percentiles": nd_pct,
        "rate_hist_bins_hz": bins,
        "rate_hist_counts": [int(x) for x in hist],
    }


def classify_regime(m, baseline_mean_rate=None):
    """Honest, threshold-based regime label from measured numbers.

    silent          : essentially only the driven neurons fire (network does not
                      propagate / recurrently sustain activity)
    balanced-sparse : low mean rate, small firing fraction (the real regime)
    elevated        : clearly above the real regime but not saturating
    runaway         : a large fraction of non-driven neurons fire near the
                      refractory ceiling (self-amplifying excitation)
    """
    if not m["counts_finite"]:
        return "non-finite"
    nd_mean = m["nondriven_mean_rate_hz"]
    nd_frac = m["nondriven_frac_fired"]
    nd_hi = m["nondriven_frac_above_50hz"]
    if nd_hi > 0.10 or nd_mean > 50.0:
        return "runaway"
    if nd_total_is_small(m):
        return "silent"
    if baseline_mean_rate is not None and m["mean_rate_hz"] > 8.0 * baseline_mean_rate:
        return "elevated"
    if nd_mean < 5.0 and nd_frac < 0.25:
        return "balanced-sparse"
    return "elevated"


def nd_total_is_small(m):
    # non-driven network barely participates: <1% fired and mean nd rate tiny
    return m["nondriven_frac_fired"] < 0.01 and m["nondriven_mean_rate_hz"] < 0.05


# ---------------------------------------------------------------------------
# Per-config build + simulate
# ---------------------------------------------------------------------------
def run_config(cfg, base, TL, gx, device, args, sugar_local):
    strategy, scale = cfg["strategy"], cfg["scale"]
    t_build0 = time.time()
    if strategy == "real":
        g = base
    elif strategy == "replicate":
        g = gx.replicate(base, int(round(scale)), seed=args.seed,
                         inter_copy_frac=args.inter_copy_frac)
    elif strategy == "proportional":
        g = gx.proportional(base, float(scale), seed=args.seed)
    else:
        raise ValueError(strategy)
    build_graph_s = time.time() - t_build0

    dtype = torch.float32
    if device.type == "cuda":
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats()
    t_mat0 = time.time()
    A, A_info = build_A(g, TL.W_SYN, device, dtype=dtype)
    build_A_s = time.time() - t_mat0

    n = g.n_nodes
    drv_strategy = "replicate" if strategy in ("real", "replicate") else "proportional"
    drv_scale = scale if strategy != "real" else 1
    drv = driven_set(drv_strategy, drv_scale, base.n_nodes, sugar_local, n, args.seed)
    sugar_t = torch.tensor(drv, dtype=torch.long, device=device)

    n_rfc = round(TL.T_RFC / args.dt)
    t_sec = args.t_run / 1000.0

    trials = []
    for k in range(args.n_run):
        t0 = time.time()
        counts = TL.simulate(A, n, sugar_t, device, dt=args.dt, t_run_ms=args.t_run,
                             seed=args.seed_base + k, dtype=dtype,
                             drive="poisson", block_refrac_input=True)
        wall = time.time() - t0
        m = regime_metrics(counts.numpy(), n, t_sec, drv, n_rfc, args.dt)
        m["trial"] = k
        m["wall_s"] = wall
        m["rt_factor"] = t_sec / wall
        trials.append(m)
        print(f"    [trial {k}] spikes={m['total_spikes']:,} mean={m['mean_rate_hz']:.3f}Hz "
              f"nd_mean={m['nondriven_mean_rate_hz']:.3f}Hz nd_fired={m['nondriven_frac_fired']*100:.2f}% "
              f"nd>50Hz={m['nondriven_frac_above_50hz']*100:.3f}% max={m['max_rate_hz']:.0f}Hz "
              f"wall={wall:.1f}s rt={m['rt_factor']:.3f}")

    gpu_peak_mb = (torch.cuda.max_memory_allocated() / 1e6) if device.type == "cuda" else None
    # average the per-trial measured metrics that we report in the table
    agg = {
        "config": cfg["label"],
        "strategy": strategy,
        "scale": scale,
        "n_nodes": n,
        "n_edges": g.n_edges,
        "mean_degree": g.n_edges / n,
        "frac_excitatory": float((g.sign > 0).mean()),
        "driven_n": int(len(drv)),
        "A_info": A_info,
        "build_graph_s": build_graph_s,
        "build_A_s": build_A_s,
        "gpu_peak_mb": gpu_peak_mb,
        "mean_total_spikes": float(np.mean([t["total_spikes"] for t in trials])),
        "mean_rate_hz": float(np.mean([t["mean_rate_hz"] for t in trials])),
        "nondriven_mean_rate_hz": float(np.mean([t["nondriven_mean_rate_hz"] for t in trials])),
        "nondriven_frac_fired": float(np.mean([t["nondriven_frac_fired"] for t in trials])),
        "nondriven_frac_above_50hz": float(np.mean([t["nondriven_frac_above_50hz"] for t in trials])),
        "driven_mean_rate_hz": float(np.mean([t["driven_mean_rate_hz"] for t in trials])),
        "max_rate_hz": float(np.max([t["max_rate_hz"] for t in trials])),
        "frac_fired": float(np.mean([t["frac_fired"] for t in trials])),
        "mean_wall_s": float(np.mean([t["wall_s"] for t in trials])),
        "mean_rt_factor": float(np.mean([t["rt_factor"] for t in trials])),
        "counts_finite": bool(all(t["counts_finite"] for t in trials)),
        "sat_ceiling_hz": trials[0]["sat_ceiling_hz"],
        "provenance": getattr(g, "provenance", {}),
        "trials": trials,
    }
    # free
    del A
    if g is not base:
        del g
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return agg


CONFIG_SPECS = {
    "real_1x":          {"label": "real_1x", "strategy": "real", "scale": 1},
    "proportional_1x":  {"label": "proportional_1x", "strategy": "proportional", "scale": 1.0},
    "replicate_2x":     {"label": "replicate_2x", "strategy": "replicate", "scale": 2},
    "proportional_2x":  {"label": "proportional_2x", "strategy": "proportional", "scale": 2.0},
    "replicate_5x":     {"label": "replicate_5x", "strategy": "replicate", "scale": 5},
    "proportional_5x":  {"label": "proportional_5x", "strategy": "proportional", "scale": 5.0},
    "replicate_10x":    {"label": "replicate_10x", "strategy": "replicate", "scale": 10},
    "proportional_10x": {"label": "proportional_10x", "strategy": "proportional", "scale": 10.0},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda", choices=["cpu", "cuda"])
    ap.add_argument("--parquet", required=True,
                    help="path to 2023_03_23_connectivity_630_final.parquet")
    ap.add_argument("--fly-bench", default=os.path.expanduser("./fly_bench"),
                    help="dir containing torch_lif.py")
    ap.add_argument("--graph-expand-dir", default=os.path.dirname(os.path.abspath(__file__)),
                    help="dir containing graph_expand.py")
    ap.add_argument("--configs", nargs="+",
                    default=["real_1x", "proportional_1x", "replicate_2x", "proportional_2x",
                             "replicate_5x", "proportional_5x"])
    ap.add_argument("--dt", type=float, default=0.1)
    ap.add_argument("--t-run", type=float, default=1000.0)
    ap.add_argument("--n-run", type=int, default=2)
    ap.add_argument("--seed", type=int, default=20260101, help="graph-expansion seed")
    ap.add_argument("--seed-base", type=int, default=1000, help="Poisson drive seed base")
    ap.add_argument("--inter-copy-frac", type=float, default=0.001)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    TL, gx = _import_deps(args.fly_bench, args.graph_expand_dir)

    device = torch.device(args.device)
    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("ERROR: --device cuda but torch.cuda.is_available() is False")
    gpu_name = torch.cuda.get_device_name(0) if args.device == "cuda" else None

    print("=" * 80)
    print("EXP-NSE02 -- simulate scaled fly connectome networks (torch LIF, FLY04b params)")
    print("Scaling is EXPLORATORY: feasibility + stability + compute are measured;")
    print("a bigger graph is NOT a bigger brain; emergence/capability NOT claimed.")
    print("=" * 80)
    print(f"device={args.device} gpu={gpu_name} dt={args.dt}ms t_run={args.t_run}ms "
          f"n_run={args.n_run} drive=poisson(150Hz) refrac_input_blocked=True")

    base = gx.load_real_connectome(args.parquet, release="630", with_source_hash=False)
    sugar_local = sugar_local_indices(args.parquet, TL.NEU_SUGAR_FLYID)
    print(f"base real connectome: {base.n_nodes:,} nodes, {base.n_edges:,} edges, "
          f"frac_exc={float((base.sign>0).mean()):.4f}, {len(sugar_local)} sugar drive neurons")

    results = []
    baseline_mean = None
    for name in args.configs:
        cfg = CONFIG_SPECS[name]
        print(f"\n[{name}] strategy={cfg['strategy']} scale={cfg['scale']}")
        agg = run_config(cfg, base, TL, gx, device, args, sugar_local)
        if name == "real_1x":
            baseline_mean = agg["mean_rate_hz"]
        agg["regime"] = classify_regime(
            {k: agg[k] for k in agg if k in (
                "counts_finite", "nondriven_mean_rate_hz", "nondriven_frac_fired",
                "nondriven_frac_above_50hz", "mean_rate_hz")},
            baseline_mean)
        print(f"  -> regime={agg['regime']} n_edges={agg['n_edges']:,} "
              f"mean_rate={agg['mean_rate_hz']:.3f}Hz wall={agg['mean_wall_s']:.1f}s "
              f"rt={agg['mean_rt_factor']:.3f} gpu_peak={agg['gpu_peak_mb']}")
        results.append(agg)

    out = {
        "experiment": "EXP-NSE02",
        "framing": ("simulate scaled connectome graphs; MEASURE feasibility + dynamical "
                    "stability + compute cost vs size; replication vs proportional. A scaled "
                    "graph is NOT a larger animal; emergence/capability NOT claimed."),
        "device": args.device,
        "gpu_name": gpu_name,
        "torch_version": torch.__version__,
        "cuda_version": torch.version.cuda,
        "params": {"v_0": TL.V_0, "v_rst": TL.V_RST, "v_th": TL.V_TH, "t_mbr": TL.T_MBR,
                   "tau": TL.TAU, "t_rfc": TL.T_RFC, "t_dly": TL.T_DLY, "w_syn": TL.W_SYN,
                   "r_poi_hz": TL.R_POI_HZ, "f_poi": TL.F_POI, "dt_ms": args.dt,
                   "t_run_ms": args.t_run, "drive": "poisson", "refrac_input_blocked": True},
        "graph_seed": args.seed, "drive_seed_base": args.seed_base,
        "inter_copy_frac": args.inter_copy_frac,
        "release": "630",
        "results": results,
    }
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(out, f, indent=2)
        print(f"\nwrote {args.out}")

    # compact measured scaling table
    print("\n" + "=" * 110)
    cols = [("config", 16), ("n_nodes", 10), ("n_edges", 12), ("regime", 16),
            ("mean_Hz", 9), ("nd_mean_Hz", 11), ("nd_fired%", 10), ("wall_s", 8),
            ("rt", 7), ("gpu_MB", 8)]
    print(" ".join(h.ljust(w) for h, w in cols))
    for r in results:
        row = {
            "config": r["config"], "n_nodes": f"{r['n_nodes']:,}", "n_edges": f"{r['n_edges']:,}",
            "regime": r["regime"], "mean_Hz": f"{r['mean_rate_hz']:.3f}",
            "nd_mean_Hz": f"{r['nondriven_mean_rate_hz']:.3f}",
            "nd_fired%": f"{r['nondriven_frac_fired']*100:.2f}", "wall_s": f"{r['mean_wall_s']:.1f}",
            "rt": f"{r['mean_rt_factor']:.3f}",
            "gpu_MB": (f"{r['gpu_peak_mb']:.0f}" if r['gpu_peak_mb'] else "-"),
        }
        print(" ".join(str(row[h]).ljust(w) for h, w in cols))


if __name__ == "__main__":
    main()
