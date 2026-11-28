#!/usr/bin/env python
"""EXP-NSE01 pilot: construct 1x/2x/5x connectome graphs under both growth rules.

Bounded GRAPH-CONSTRUCTION pilot only (PRD v2.0 Workstream G). We load the real
630-release connectome once, then generate 2x and 5x graphs with Strategy A
(circuit replication) and Strategy B (proportional expansion), and report the
MEASURED node/edge counts, mean degree, E/I fraction, memory and generation time.
We also report (without allocating) the memory ESTIMATE for a 10x graph.

NO neural simulation is run. Scaling here is EXPLORATORY infrastructure: a bigger
graph is not a bigger brain, and no emergence / capability is claimed.

Usage:
    .venv/bin/python experiments/EXP-NSE01/run_pilot.py [--scales 2 5] [--seed 20260101]
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from projectv.scaling import graph_expand as gx

REPO = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "pilot_stats.json"
# A small inter-copy budget for replication: 0.1% of base edges per copy (ring).
INTER_COPY_FRAC = 0.001


def _row(label: str, summary: dict, gen_s: float, est: dict | None) -> dict:
    return {
        "config": label,
        "n_nodes": summary["n_nodes"],
        "n_edges": summary["n_edges"],
        "mean_degree": round(summary["mean_degree"], 4),
        "frac_excitatory": round(summary["frac_excitatory"], 6),
        "frac_inhibitory": round(summary["frac_inhibitory"], 6),
        "mean_contacts": round(summary["mean_contacts"], 4),
        "edge_list_gib": round(summary["edge_list_gib"], 4),
        "estimate_total_gib": round(est["total_gib"], 4) if est else None,
        "generation_seconds": round(gen_s, 3),
        "self_loops": summary["self_loops"],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scales", type=int, nargs="+", default=[2, 5])
    ap.add_argument("--seed", type=int, default=20260101)
    ap.add_argument("--release", default=str(REPO / gx.DEFAULT_RELEASE))
    args = ap.parse_args()

    print("=" * 78)
    print("EXP-NSE01 pilot — connectome graph expansion (construction + stats only)")
    print("Scaling is EXPLORATORY infrastructure. A larger graph is NOT a larger")
    print("brain; emergence / capability is NOT claimed. Measuring, not assuming.")
    print("=" * 78)

    t0 = time.perf_counter()
    base = gx.load_real_connectome(args.release, release="630", with_source_hash=True)
    load_s = time.perf_counter() - t0
    base_summary = base.topology_summary()
    print(f"\nLoaded real 630 connectome in {load_s:.1f}s: "
          f"{base_summary['n_nodes']:,} nodes, {base_summary['n_edges']:,} edges, "
          f"mean_degree={base_summary['mean_degree']:.2f}, "
          f"frac_exc={base_summary['frac_excitatory']:.4f}")

    rows: list[dict] = []
    invariants: dict[str, dict] = {}

    # 1x baseline (real).
    rows.append(_row("real_1x", base_summary, load_s, gx.estimate_memory(
        base.n_nodes, base.n_edges)))

    # Strategy A: circuit replication.
    for s in args.scales:
        g = gx.replicate(base, s, seed=args.seed, inter_copy_frac=INTER_COPY_FRAC)
        summ = g.topology_summary()
        rows.append(_row(f"replicate_{s}x", summ,
                         g.provenance["generation_seconds"],
                         g.provenance["memory_estimate"]))
        invariants[f"replicate_{s}x"] = gx.validate_replication(base, g, s)
        print(f"  [A] replicate {s}x: {summ['n_nodes']:,} nodes, "
              f"{summ['n_edges']:,} edges "
              f"({g.provenance['intra_edges']:,} intra + "
              f"{g.provenance['inter_edges_total']:,} inter), "
              f"{summ['edge_list_gib']:.2f} GiB, "
              f"{g.provenance['generation_seconds']:.2f}s")
        del g

    # Strategy B: proportional expansion.
    for s in args.scales:
        g = gx.proportional(base, float(s), seed=args.seed)
        summ = g.topology_summary()
        rows.append(_row(f"proportional_{s}x", summ,
                         g.provenance["generation_seconds"],
                         g.provenance["memory_estimate"]))
        invariants[f"proportional_{s}x"] = gx.validate_proportional(base, g, float(s))
        print(f"  [B] proportional {s}x: {summ['n_nodes']:,} nodes, "
              f"{summ['n_edges']:,} edges "
              f"(target {g.provenance['target_n_edges']:,}, "
              f"-{g.provenance['self_loops_removed']:,} self, "
              f"-{g.provenance['duplicates_removed']:,} dup), "
              f"{summ['edge_list_gib']:.2f} GiB, "
              f"{g.provenance['generation_seconds']:.2f}s")
        del g

    # 10x memory estimate ONLY (no allocation) — demonstrates the budget guard.
    est10_rep = gx.estimate_memory(10 * base.n_nodes,
                                   10 * base.n_edges + int(round(INTER_COPY_FRAC * base.n_edges)) * 10)
    est10_prop = gx.estimate_memory(10 * base.n_nodes, 10 * base.n_edges)
    print(f"\n10x ESTIMATE ONLY (not allocated): replicate ~{est10_rep['total_gib']:.2f} GiB, "
          f"proportional ~{est10_prop['total_gib']:.2f} GiB "
          f"(budget {gx.DEFAULT_MAX_BYTES / 1024**3:.0f} GiB).")

    result = {
        "experiment": "EXP-NSE01",
        "framing": ("graph construction + topology stats ONLY; scaling is exploratory; "
                    "emergence/capability NOT claimed; a scaled graph is not a larger animal"),
        "release": "630",
        "source_sha256": base.provenance.get("source_sha256"),
        "seed": args.seed,
        "inter_copy_frac": INTER_COPY_FRAC,
        "table": rows,
        "invariants": invariants,
        "estimate_10x_replicate": est10_rep,
        "estimate_10x_proportional": est10_prop,
    }
    OUT.write_text(json.dumps(result, indent=2))
    print(f"\nWrote {OUT}")

    # Pretty table.
    cols = ["config", "n_nodes", "n_edges", "mean_degree", "frac_excitatory",
            "edge_list_gib", "generation_seconds"]
    widths = {c: max(len(c), *(len(f"{r[c]:,}" if isinstance(r[c], int) else str(r[c]))
                               for r in rows)) for c in cols}
    print()
    print(" | ".join(c.ljust(widths[c]) for c in cols))
    print("-+-".join("-" * widths[c] for c in cols))
    for r in rows:
        cells = []
        for c in cols:
            v = f"{r[c]:,}" if isinstance(r[c], int) else str(r[c])
            cells.append(v.ljust(widths[c]))
        print(" | ".join(cells))

    print("\nInvariant validation:")
    for name, chk in invariants.items():
        print(f"  {name}: all_passed={chk['all_passed']}")


if __name__ == "__main__":
    main()
