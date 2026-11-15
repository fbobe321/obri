#!/usr/bin/env python3
"""Local manifest-driven experiment runner (PRD v1.4 Workstream E).

The smallest reliable mechanism (PRD §8.2) for running INDEPENDENT Project V
experiments concurrently on one host: bounded-concurrency CPU scheduling,
isolated per-job output directories, per-job logs, pinned code revision, retry
on transient failure, resume (skip already-succeeded jobs), and result
collection. No multi-machine orchestration stack, no persistent services.

Why local-only: the 2× RTX 4060 Ti GPUs are ~88% VRAM-committed to unrelated
workloads and these experiments are small CPU jobs (porting to GPU to occupy it
is explicitly discouraged, PRD §8.4); no dedicated Project V worker hosts are
configured. See docs/DISTRIBUTED_EXPERIMENT_EXECUTION.md.

Usage:
  .venv/bin/python scripts/run_experiments.py [manifest.yaml] [--workers N] [--force]
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = os.path.join(ROOT, "results", "distributed", "state")


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "unknown"


def _succeeded(job_id: str) -> dict | None:
    marker = os.path.join(STATE_DIR, f"{job_id}.json")
    if os.path.exists(marker):
        try:
            with open(marker) as fh:
                st = json.load(fh)
            if st.get("returncode") == 0:
                return st
        except Exception:
            pass
    return None


def run_job(job: dict, defaults: dict, out_root: str, rev: str) -> dict:
    jid = job["id"]
    retries = int(job.get("retries", defaults.get("retries", 1)))
    cwd = os.path.join(ROOT, job.get("cwd", defaults.get("cwd", ".")))
    out_dir = os.path.join(out_root, jid)
    os.makedirs(out_dir, exist_ok=True)
    cmd = job["cmd"]
    shell = isinstance(cmd, str)

    attempt, rc, dur = 0, None, 0.0
    while attempt <= retries:
        attempt += 1
        t0 = time.perf_counter()
        with open(os.path.join(out_dir, "stdout.log"), "w") as so, \
                open(os.path.join(out_dir, "stderr.log"), "w") as se:
            try:
                rc = subprocess.call(cmd, cwd=cwd, shell=shell, stdout=so, stderr=se)
            except Exception as e:
                se.write(f"\nrunner exception: {e}\n")
                rc = 255
        dur = time.perf_counter() - t0
        if rc == 0:
            break

    status = {"id": jid, "role": job.get("role", ""), "returncode": rc,
              "attempts": attempt, "duration_s": round(dur, 2),
              "cmd": cmd, "code_rev": rev, "out_dir": out_dir,
              "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
    with open(os.path.join(out_dir, "status.json"), "w") as fh:
        json.dump(status, fh, indent=2)
    if rc == 0:                                    # durable success marker (resume)
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(os.path.join(STATE_DIR, f"{jid}.json"), "w") as fh:
            json.dump(status, fh, indent=2)
    return status


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest", nargs="?", default=os.path.join(ROOT, "experiments", "manifest.yaml"))
    ap.add_argument("--workers", type=int, default=0, help="0 = ncpu-1 (reserve a core)")
    ap.add_argument("--force", action="store_true", help="re-run even if already succeeded")
    args = ap.parse_args()

    with open(args.manifest) as fh:
        man = yaml.safe_load(fh)
    defaults = man.get("defaults", {})
    jobs = man["jobs"]
    ncpu = os.cpu_count() or 2
    workers = args.workers or max(1, ncpu - 1)
    rev = git_rev()
    out_root = os.path.join(ROOT, "results", "distributed", time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out_root, exist_ok=True)

    todo, skipped = [], []
    for job in jobs:
        done = None if args.force else _succeeded(job["id"])
        (skipped if done else todo).append(job)

    print(f"manifest={os.path.relpath(args.manifest, ROOT)}  rev={rev[:10]}  "
          f"cores={ncpu} workers={workers}")
    print(f"  {len(todo)} to run, {len(skipped)} already-succeeded (resume){' [--force]' if args.force else ''}")
    load0 = os.getloadavg()[0]

    results = [{**_succeeded(j["id"]), "resumed": True} for j in skipped]  # type: ignore
    t0 = time.perf_counter()
    if todo:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(run_job, j, defaults, out_root, rev): j for j in todo}
            for fut in as_completed(futs):
                st = fut.result()
                results.append(st)
                flag = "ok " if st["returncode"] == 0 else "FAIL"
                print(f"  [{flag}] {st['id']:22} {st['duration_s']:>7.2f}s "
                      f"(attempts {st['attempts']}) role={st['role']}")
    wall = time.perf_counter() - t0

    summary = {"manifest": args.manifest, "code_rev": rev, "workers": workers,
               "ncpu": ncpu, "wall_s": round(wall, 2),
               "loadavg_before": round(load0, 2), "loadavg_after": round(os.getloadavg()[0], 2),
               "n_jobs": len(jobs), "n_ran": len(todo), "n_resumed": len(skipped),
               "n_failed": sum(1 for r in results if r.get("returncode") != 0),
               "jobs": results, "out_root": out_root}
    with open(os.path.join(out_root, "summary.json"), "w") as fh:
        json.dump(summary, fh, indent=2)
    serial_est = sum(r.get("duration_s", 0) for r in results if not r.get("resumed"))
    print(f"\nwall={wall:.1f}s  (sum of job times run this pass={serial_est:.1f}s "
          f"-> ~{serial_est / max(wall,1e-6):.1f}x parallel speedup)  failed={summary['n_failed']}")
    print(f"results: {os.path.relpath(out_root, ROOT)}/summary.json")
    return 1 if summary["n_failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
