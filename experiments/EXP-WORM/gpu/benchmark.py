"""EXP-WORM / C-GPU — CPU-vs-GPU throughput benchmark for the batched graded worm sim.

Sweeps batch size B over a grid, times the forward integration (warmup excluded,
median of repeats), and reports wall-clock, sims/s, parameter-sets-evaluated/s and
peak GPU memory. Emits a single JSON. One device per invocation (so each runs on the
right machine); a separate merge step builds the crossover table from the JSONs.

Self-contained: needs only torch + numpy + worm_batch_sim.py (same dir). Runs on the
GPU nodes against the exported Cook npz; the connectome is shared across the batch.

Usage:
  python benchmark.py --connectome outputs/cook_herm.npz --device cuda \
      --grid 1,100,1000,10000,100000 --duration 200 --dt 0.5 --repeats 3 \
      --out outputs/bench_<host>_<device>.json
"""
import argparse
import json
import os
import platform
import time
from datetime import datetime, timezone

import numpy as np
import torch

import worm_batch_sim as wbs


def time_one(W, B, duration, dt, method, device, seed, repeats):
    """Median wall-clock over `repeats` timed runs after one warmup. OOM-safe."""
    def once():
        params = wbs.sample_params(B, device, seed=seed)
        if device == "cuda":
            torch.cuda.synchronize()
            torch.cuda.reset_peak_memory_stats()
        t0 = time.perf_counter()
        wbs.simulate(W, params, duration=duration, dt=dt, method=method,
                     device=device, seed=seed)
        if device == "cuda":
            torch.cuda.synchronize()
        return time.perf_counter() - t0
    try:
        once()  # warmup (CUDA context, cudnn autotune, allocator)
        ts = sorted(once() for _ in range(repeats))
        wall = ts[len(ts) // 2]
        mem = (torch.cuda.max_memory_allocated() / 2**20) if device == "cuda" else None
        return dict(wall_s=wall, sims_per_s=B / wall, paramsets_per_s=B / wall,
                    gpu_mem_mb=mem, oom=False)
    except RuntimeError as e:
        if "out of memory" in str(e).lower():
            if device == "cuda":
                torch.cuda.empty_cache()
            return dict(wall_s=None, sims_per_s=None, oom=True, error="cuda_oom")
        raise


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--connectome", default=None)
    p.add_argument("--n-synth", type=int, default=300, dest="n_synth")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--grid", default="1,100,1000,10000,100000")
    p.add_argument("--duration", type=float, default=200.0)
    p.add_argument("--dt", type=float, default=0.5)
    p.add_argument("--method", choices=["euler", "heun"], default="heun")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--threads", type=int, default=2, help="torch CPU threads cap")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--out", default=None)
    args = p.parse_args()

    torch.set_num_threads(max(1, args.threads))
    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("cuda requested but not available")

    conn = wbs.load_connectome(args.connectome, n_synth=args.n_synth, seed=args.seed)
    W = wbs.connectome_to_torch(conn, args.device)
    grid = [int(float(x)) for x in args.grid.split(",")]
    steps = int(round(args.duration / args.dt))

    rows = []
    for B in grid:
        r = time_one(W, B, args.duration, args.dt, args.method, args.device,
                     args.seed, args.repeats)
        r["B"] = B
        if r.get("wall_s"):
            r["steps_per_s"] = steps * B / r["wall_s"]
        rows.append(r)
        msg = (f"B={B:>8} oom" if r.get("oom")
               else f"B={B:>8}  wall={r['wall_s']:.4f}s  "
                    f"sims/s={r['sims_per_s']:.1f}"
                    + (f"  mem={r['gpu_mem_mb']:.0f}MB" if r.get('gpu_mem_mb') else ""))
        print(msg, flush=True)
        if r.get("oom"):
            break  # larger B will also OOM

    out = dict(
        schema="obri.exp-worm.gpu.benchmark/1",
        timestamp=datetime.now(timezone.utc).isoformat(),
        host=platform.node(),
        device=args.device,
        device_name=(torch.cuda.get_device_name(0) if args.device == "cuda" else
                     platform.processor() or "cpu"),
        torch=torch.__version__,
        threads=(args.threads if args.device == "cpu" else None),
        connectome=dict(source=conn["source"], N=conn["N"], synthetic=conn["synthetic"]),
        config=dict(duration=args.duration, dt=args.dt, method=args.method,
                    steps=steps, repeats=args.repeats, seed=args.seed),
        rows=rows,
    )
    if args.out:
        os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(out, f, indent=2)
        print(f"[bench] wrote {args.out}")
    return out


if __name__ == "__main__":
    main()
