#!/usr/bin/env python
"""EXP-NSE04 -- Emergent connectome dynamics vs matched nulls (orchestrator).

QUESTION. Does a connectome-constrained network produce EMERGENT dynamical
signatures BEYOND what matched null graphs of the same size produce? We MEASURE the
real-vs-null gap; we do not assume emergence.

DESIGN (matched nulls at EACH size; multiple seeds + bootstrap CIs; effect sizes;
negatives preserved):
  * Sizes: snowball (BFS) subgraphs of the real fly connectome at N nodes (plus the
    full graph), so local higher-order structure is retained. At EACH size we build,
    per real instance, four matched nulls of increasing stringency:
       erdos_renyi (edge count) < config_degree (exact in/out degree) <
       config_degree_ei (exact per-node E & I in/out degree) ~ chung_lu (expected
       degree from the real sequence).  The real subgraph keeps its ACTUAL motifs /
       reciprocity / convergent placement.
  * Drive protocols (identical driven indices across real & its nulls, so the direct
    external input is matched and only the WIRING differs):
       - local: a connected (mini-snowball) seed cluster driven at 150 Hz -> engages
         recurrent recruitment (the convergent-recruitment regime of NSE02).
       - distributed: a fraction of RANDOM nodes driven at a low rate -> matched
         direct input, minimal recurrent engagement (control).
  * Signatures (per run): mean rate; downstream (non-driven) recruitment & SPATIAL
    CONCENTRATION (Gini / top-1%); dimensionality (participation ratio, groups &
    neuron sample); assembly co-activation (mean |corr|, top eigenvalue fraction);
    criticality (branching ratio, distance to 1); intrinsic timescale.
  * Statistics: real distribution (n_real x n_drive) vs each null distribution
    (n_real x n_nullseed x n_drive). Bootstrap 95% CI of (real_mean - null_mean),
    Cohen's d, and a "separated" flag (difference CI excludes 0). NSE02 refinement:
    which signature, if any, separates real from the STRONGEST null (config_degree_ei
    / chung_lu), at matched size and matched input.

EXPLORATORY scaling evidence on SIMULATED dynamics over real wiring -- NOT biology,
NOT capability / intelligence. "Emergent" == a signature outside the matched-null
bootstrap distribution, nothing more.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import emergence_lib as EL  # noqa: E402

# signatures we test for real-vs-null separation (direction annotated for reporting)
SIG_KEYS = [
    "mean_rate_hz", "frac_fired",
    "nd_frac_fired", "nd_mean_rate_hz", "nd_concentration_gini", "nd_frac_in_top1pct",
    "pr_groups", "pr_sample", "mean_abs_corr", "top_eig_frac",
    "branching_ratio", "criticality_distance", "intrinsic_timescale_ms",
    "aval_size_cv", "aval_tail_slope",
]


def load_base(parquet):
    try:
        from projectv.scaling import graph_expand as gx  # repo layout
    except Exception:
        import graph_expand as gx  # standalone (e.g. a staging dir on a CUDA GPU host)
    return gx.load_real_connectome(parquet, release="630")


def run_one(arrs, driven_idx, device, args, gid, sample_idx, drive_rate, graph, proto,
            size, real_inst, null_seed):
    pre, post, contacts, sign, n = arrs
    A = EL.build_A(pre, post, contacts, sign, n, device)
    rows = []
    for d in range(args.n_drive):
        rec = EL.simulate_record(
            A, n, driven_idx, device, dt=args.dt, t_run_ms=args.t_run,
            seed=args.drive_seed_base + d, drive_rate_hz=drive_rate,
            bin_ms=args.bin_ms, n_groups=args.n_groups, group_id=gid, sample_idx=sample_idx)
        s = EL.signatures(rec, n, args.t_run, driven_idx=driven_idx)
        s.update({"graph": graph, "protocol": proto, "size": size, "n_nodes": n,
                  "n_edges": len(pre), "real_inst": real_inst, "null_seed": null_seed,
                  "drive_idx": d})
        rows.append(s)
    del A
    if device.type == "cuda":
        torch.cuda.empty_cache()
    return rows


def _boot_diff(real_vals, null_vals, n_boot=4000, seed=0):
    r = np.asarray([v for v in real_vals if v == v], dtype=np.float64)
    q = np.asarray([v for v in null_vals if v == v], dtype=np.float64)
    if len(r) < 2 or len(q) < 2:
        return None
    rng = np.random.default_rng(seed)
    diffs = rng.choice(r, (n_boot, len(r))).mean(1) - rng.choice(q, (n_boot, len(q))).mean(1)
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    sp = np.sqrt((r.var(ddof=1) + q.var(ddof=1)) / 2.0)
    d = float((r.mean() - q.mean()) / sp) if sp > 0 else float("nan")
    return {
        "real_mean": float(r.mean()), "real_sd": float(r.std(ddof=1)), "n_real": int(len(r)),
        "null_mean": float(q.mean()), "null_sd": float(q.std(ddof=1)), "n_null": int(len(q)),
        "diff": float(r.mean() - q.mean()), "diff_ci95": [float(lo), float(hi)],
        "cohens_d": d, "separated": bool(lo > 0 or hi < 0),
    }


def aggregate(rows):
    """Per (size, protocol, signature): real vs each null -> bootstrap diff + d."""
    sizes = sorted(set(r["size"] for r in rows))
    protos = sorted(set(r["protocol"] for r in rows))
    nulls = sorted(set(r["graph"] for r in rows if r["graph"] != "real"))
    agg = {}
    for size in sizes:
        for proto in protos:
            sel = [r for r in rows if r["size"] == size and r["protocol"] == proto]
            real = [r for r in sel if r["graph"] == "real"]
            key = f"N{size}:{proto}"
            agg[key] = {"size": size, "protocol": proto,
                        "n_real_runs": len(real), "nulls": {}}
            for nu in nulls:
                nr = [r for r in sel if r["graph"] == nu]
                sigres = {}
                for k in SIG_KEYS:
                    res = _boot_diff([r.get(k, float("nan")) for r in real],
                                     [r.get(k, float("nan")) for r in nr])
                    if res is not None:
                        sigres[k] = res
                agg[key]["nulls"][nu] = {"n_null_runs": len(nr), "signatures": sigres}
    return agg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parquet", required=True)
    ap.add_argument("--device", default="cuda", choices=["cpu", "cuda"])
    ap.add_argument("--sizes", type=int, nargs="+", default=[2000, 8000, 30000])
    ap.add_argument("--full", action="store_true", help="also run the full connectome size")
    ap.add_argument("--n-real", type=int, default=4, help="real snowball instances per size")
    ap.add_argument("--n-nullseed", type=int, default=2, help="null regenerations per real instance")
    ap.add_argument("--n-drive", type=int, default=3, help="drive (Poisson) seeds per graph")
    ap.add_argument("--protocols", nargs="+", default=["local", "distributed"])
    ap.add_argument("--dt", type=float, default=0.1)
    ap.add_argument("--t-run", type=float, default=1500.0)
    ap.add_argument("--bin-ms", type=float, default=5.0)
    ap.add_argument("--n-groups", type=int, default=64)
    ap.add_argument("--seed-cluster-k", type=int, default=24)
    ap.add_argument("--local-rate", type=float, default=150.0)
    ap.add_argument("--dist-frac", type=float, default=0.05)
    ap.add_argument("--dist-rate", type=float, default=5.0)
    ap.add_argument("--drive-seed-base", type=int, default=1000)
    ap.add_argument("--graph-seed-base", type=int, default=20260101)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    device = torch.device(args.device)
    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("ERROR: --device cuda but cuda not available")
    gpu = torch.cuda.get_device_name(0) if args.device == "cuda" else None

    print("=" * 84)
    print("EXP-NSE04 -- emergent connectome dynamics vs matched nulls (MEASURE the gap)")
    print(f"device={args.device} gpu={gpu} params={EL._PARAM_SOURCE} t_run={args.t_run}ms")
    print("=" * 84)
    base = load_base(args.parquet)
    print(f"base real connectome: {base.n_nodes:,} nodes {base.n_edges:,} edges "
          f"fexc={float((base.sign>0).mean()):.4f}")

    sizes = list(args.sizes)
    if args.full:
        sizes.append(base.n_nodes)

    rows = []
    graph_prov = []
    t_start = time.time()
    for size in sizes:
        print(f"\n########## SIZE N={size} ##########")
        for ri in range(args.n_real):
            gseed = args.graph_seed_base + size * 97 + ri
            if size >= base.n_nodes:
                rpre, rpost, rc, rsgn, rn = base.pre, base.post, base.contacts, base.sign, base.n_nodes
                if ri > 0:
                    break  # full graph is unique; one real instance
            else:
                rpre, rpost, rc, rsgn, rn, _ = EL.snowball_subgraph(
                    base.pre, base.post, base.contacts, base.sign, base.n_nodes, size, seed=gseed)
            real_arrs = (rpre, rpost, rc, rsgn, rn)
            rsum = EL.graph_summary(*real_arrs)
            # fixed recording basis + driven sets for this node-set (shared with nulls)
            rng = np.random.default_rng(gseed + 5)
            gid = rng.integers(0, args.n_groups, size=rn)
            ns = min(512, rn)
            sample_idx = np.sort(rng.choice(rn, size=ns, replace=False))
            local_seed = EL.local_cluster_seed(rpre, rpost, rn, args.seed_cluster_k, seed=gseed + 9)
            dist_seed = np.sort(rng.choice(rn, size=max(1, int(args.dist_frac * rn)), replace=False)).astype(np.int64)

            def driven_and_rate(proto):
                return (local_seed, args.local_rate) if proto == "local" else (dist_seed, args.dist_rate)

            graph_prov.append({"size": size, "real_inst": ri, "graph_seed": gseed,
                               "real_summary": rsum, "n_local_seed": int(len(local_seed)),
                               "n_dist_seed": int(len(dist_seed))})
            print(f"  [inst {ri}] real N={rn} E={len(rpre):,} recip={rsum['reciprocity']}")

            # REAL
            for proto in args.protocols:
                drv, rate = driven_and_rate(proto)
                t0 = time.time()
                rr = run_one(real_arrs, drv, device, args, gid, sample_idx, rate,
                             "real", proto, size, ri, -1)
                rows.extend(rr)
                ex = rr[0]
                print(f"    real/{proto:11s} ndfired={ex.get('nd_frac_fired', float('nan'))*100:5.2f}% "
                      f"PRg={ex['pr_groups']:5.1f} gini={ex.get('nd_concentration_gini', float('nan')):.3f} "
                      f"corr={ex['mean_abs_corr']:.3f} ({time.time()-t0:.1f}s x{args.n_drive})")
            # NULLS
            for nu, gen in EL.NULL_GENERATORS.items():
                for nsd in range(args.n_nullseed):
                    null_arrs = gen(rpre, rpost, rc, rsgn, rn, seed=gseed + 100 * (nsd + 1))[:5]
                    null_arrs = (null_arrs[0], null_arrs[1], null_arrs[2], null_arrs[3], rn)
                    for proto in args.protocols:
                        drv, rate = driven_and_rate(proto)
                        rr = run_one(null_arrs, drv, device, args, gid, sample_idx, rate,
                                     nu, proto, size, ri, nsd)
                        rows.extend(rr)
                print(f"    null {nu:16s} x{args.n_nullseed} done")

    agg = aggregate(rows)

    out = {
        "experiment": "EXP-NSE04",
        "question": ("does a connectome-constrained network produce emergent dynamical "
                     "signatures BEYOND matched null graphs of the same size? measured, "
                     "not assumed. EXPLORATORY simulated-dynamics evidence, NOT biology."),
        "device": args.device, "gpu_name": gpu,
        "torch_version": torch.__version__,
        "param_source": EL._PARAM_SOURCE,
        "params": {"v_th": EL.V_TH, "t_mbr": EL.T_MBR, "tau": EL.TAU, "t_rfc": EL.T_RFC,
                   "w_syn": EL.W_SYN, "w_poi": EL.W_POI, "dt_ms": args.dt, "t_run_ms": args.t_run,
                   "bin_ms": args.bin_ms, "n_groups": args.n_groups},
        "design": {"sizes": sizes, "n_real": args.n_real, "n_nullseed": args.n_nullseed,
                   "n_drive": args.n_drive, "protocols": args.protocols,
                   "seed_cluster_k": args.seed_cluster_k, "local_rate_hz": args.local_rate,
                   "dist_frac": args.dist_frac, "dist_rate_hz": args.dist_rate},
        "nulls": list(EL.NULL_GENERATORS.keys()),
        "sig_keys": SIG_KEYS,
        "graph_provenance": graph_prov,
        "n_runs": len(rows),
        "wall_total_s": time.time() - t_start,
        "aggregate": agg,
        "runs": rows,
    }
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        with open(args.out, "w") as f:
            json.dump(out, f, indent=2, default=float)
        print(f"\nwrote {args.out}  ({len(rows)} runs, {time.time()-t_start:.0f}s)")

    # headline: separated signatures vs strongest nulls
    print("\n" + "=" * 84)
    print("SEPARATED signatures (real vs strongest nulls; diff CI95 excludes 0, |d|>=0.8):")
    for key, blk in agg.items():
        for nu in ("config_degree_ei", "chung_lu"):
            if nu not in blk["nulls"]:
                continue
            for sk, res in blk["nulls"][nu]["signatures"].items():
                if res["separated"] and abs(res["cohens_d"]) >= 0.8:
                    print(f"  {key:22s} vs {nu:16s} {sk:22s} "
                          f"real={res['real_mean']:.3f} null={res['null_mean']:.3f} "
                          f"d={res['cohens_d']:+.2f}")


if __name__ == "__main__":
    main()
