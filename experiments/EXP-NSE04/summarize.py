#!/usr/bin/env python
"""EXP-NSE04 -- summarize the emergence-vs-null results JSON into report tables.

Renders, per (size, protocol): for each dynamical signature, the real-vs-null mean,
Cohen's d, bootstrap 95% CI of the difference, and a separation flag -- and a
cross-size CONSISTENCY summary (which signatures separate real from the STRONGEST
matched nulls at every size). MEASURE the gap; negatives are reported, not hidden.
"""
from __future__ import annotations

import argparse
import json

STRONG = ("config_degree_ei", "chung_lu")


def fmt(x, nd=3):
    try:
        if x != x:
            return "nan"
        return f"{x:.{nd}f}"
    except Exception:
        return str(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json")
    ap.add_argument("--sig", nargs="+", default=None, help="restrict to these signatures")
    args = ap.parse_args()
    d = json.load(open(args.json))
    agg = d["aggregate"]
    sig_keys = args.sig or d["sig_keys"]

    print(f"EXP-NSE04 summary  ({d['n_runs']} runs, {d.get('gpu_name')}, "
          f"t_run={d['params']['t_run_ms']}ms)")
    print("real vs each null: real_mean | null_mean | Cohen_d | diff_CI95 | SEP")

    # per block tables
    for key in sorted(agg):
        blk = agg[key]
        print(f"\n===== {key}  (n_real_runs={blk['n_real_runs']}) =====")
        for nu in sorted(blk["nulls"]):
            sg = blk["nulls"][nu]["signatures"]
            print(f"  -- null: {nu} (n={blk['nulls'][nu]['n_null_runs']}) --")
            for sk in sig_keys:
                if sk not in sg:
                    continue
                r = sg[sk]
                flag = "SEP" if r["separated"] else "   "
                star = "*" if (r["separated"] and abs(r["cohens_d"]) >= 0.8) else " "
                print(f"   {flag}{star} {sk:22s} {fmt(r['real_mean']):>9} | {fmt(r['null_mean']):>9} | "
                      f"d={r['cohens_d']:+6.2f} | [{fmt(r['diff_ci95'][0])},{fmt(r['diff_ci95'][1])}]")

    # cross-size consistency vs strongest nulls (per protocol)
    print("\n" + "=" * 70)
    print("CONSISTENCY: signatures separating real from BOTH strong nulls at ALL sizes")
    protos = sorted(set(blk["protocol"] for blk in agg.values()))
    for proto in protos:
        blocks = {k: v for k, v in agg.items() if v["protocol"] == proto}
        print(f"\n[protocol={proto}]  ({len(blocks)} sizes)")
        for sk in sig_keys:
            hits, ds, dirs = 0, [], []
            total = 0
            for k, blk in blocks.items():
                ok_both = True
                for nu in STRONG:
                    if nu not in blk["nulls"] or sk not in blk["nulls"][nu]["signatures"]:
                        ok_both = False
                        break
                    r = blk["nulls"][nu]["signatures"][sk]
                    if not (r["separated"] and abs(r["cohens_d"]) >= 0.8):
                        ok_both = False
                    ds.append(r["cohens_d"])
                    dirs.append(1 if r["diff"] > 0 else -1)
                total += 1
                if ok_both:
                    hits += 1
            if hits:
                mean_d = sum(ds) / len(ds) if ds else float("nan")
                direction = "real>null" if sum(dirs) > 0 else "real<null"
                print(f"  {sk:22s} separated at {hits}/{total} sizes  mean|d|~{abs(mean_d):.2f}  ({direction})")


if __name__ == "__main__":
    main()
