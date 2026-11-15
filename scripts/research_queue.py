#!/usr/bin/env python3
"""Persistent research queue with automatic task selection + checkpointing.

Extends the local job runner (scripts/run_experiments.py) into a PERSISTENT,
PRIORITY-ORDERED queue (PRD v1.4 standing-execution directive). It repeatedly:
  1. selects the highest-priority ELIGIBLE task (status pending, all deps done),
  2. runs it with an isolated output dir + pinned code revision,
  3. checkpoints the outcome to durable on-disk state,
until no eligible task remains. State survives a session ending, so a later
session resumes the plan without reconstructing it.

HONEST SCOPE (important): this persists PRIORITIES and PROGRESS on disk. It does
NOT by itself keep an agent running after its session ends — unattended
continuation needs a supported execution mechanism (e.g. an externally provided
cron/systemd trigger), which this project is NOT authorized to install. Run this
from an active session, or wire it to a scheduler the environment supplies.

Queue file: experiments/queue.yaml   State: results/distributed/queue_state.json

Usage:
  .venv/bin/python scripts/research_queue.py            # drain all eligible tasks
  .venv/bin/python scripts/research_queue.py --once     # run one task then stop
  .venv/bin/python scripts/research_queue.py --status   # print queue + state
  .venv/bin/python scripts/research_queue.py --reset ID # mark a task pending again
  .venv/bin/python scripts/research_queue.py --workers N --max M
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUEUE = os.path.join(ROOT, "experiments", "queue.yaml")
STATE = os.path.join(ROOT, "results", "distributed", "queue_state.json")
OUT_ROOT = os.path.join(ROOT, "results", "distributed", "queue")
PRIORITY_RANK = {"P0": 0, "P1": 1, "P2": 2}


def git_rev() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    except Exception:
        return "unknown"


def load_state() -> dict:
    if os.path.exists(STATE):
        try:
            with open(STATE) as fh:
                return json.load(fh)
        except Exception:
            pass
    return {}


def save_state(state: dict) -> None:
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(state, fh, indent=2)
    os.replace(tmp, STATE)                      # atomic checkpoint


def load_queue() -> list:
    with open(QUEUE) as fh:
        return yaml.safe_load(fh)["tasks"]


def eligible(tasks: list, state: dict) -> list:
    done = {t["id"] for t in tasks if state.get(t["id"], {}).get("status") == "done"}
    out = []
    for t in tasks:
        st = state.get(t["id"], {}).get("status", "pending")
        if st in ("done", "running", "blocked"):
            continue
        if all(d in done for d in t.get("deps", [])):
            out.append(t)
    out.sort(key=lambda t: (PRIORITY_RANK.get(t.get("priority", "P2"), 3), t["id"]))
    return out


def run_task(task: dict, rev: str) -> dict:
    tid = task["id"]
    out_dir = os.path.join(OUT_ROOT, tid)
    os.makedirs(out_dir, exist_ok=True)
    cmd = task["cmd"]
    t0 = time.perf_counter()
    with open(os.path.join(out_dir, "stdout.log"), "w") as so, \
            open(os.path.join(out_dir, "stderr.log"), "w") as se:
        try:
            rc = subprocess.call(cmd, cwd=ROOT, shell=isinstance(cmd, str), stdout=so, stderr=se)
        except Exception as e:
            se.write(f"\nrunner exception: {e}\n")
            rc = 255
    return {"status": "done" if rc == 0 else "failed", "returncode": rc,
            "duration_s": round(time.perf_counter() - t0, 1), "code_rev": rev,
            "out_dir": out_dir, "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "priority": task.get("priority", "P2")}


def print_status(tasks: list, state: dict) -> None:
    print(f"{'task':16} {'prio':5} {'status':9} {'deps':24} {'dur':>7}")
    for t in sorted(tasks, key=lambda t: (PRIORITY_RANK.get(t.get('priority', 'P2'), 3), t['id'])):
        s = state.get(t["id"], {})
        print(f"{t['id']:16} {t.get('priority','P2'):5} {s.get('status','pending'):9} "
              f"{','.join(t.get('deps', [])) or '-':24} {str(s.get('duration_s','-')):>7}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--reset", metavar="ID")
    ap.add_argument("--workers", type=int, default=0, help="0 = cores-1")
    ap.add_argument("--max", type=int, default=0, help="max tasks this run (0 = unlimited)")
    args = ap.parse_args()

    tasks = load_queue()
    state = load_state()

    if args.status:
        print_status(tasks, state); return 0
    if args.reset:
        state.pop(args.reset, None); save_state(state)
        print(f"reset {args.reset} -> pending"); return 0

    rev = git_rev()
    workers = args.workers or max(1, (os.cpu_count() or 2) - 1)
    ran = 0
    print(f"research-queue  rev={rev[:10]} workers={workers}")
    while True:
        elig = eligible(tasks, state)
        if not elig:
            break
        batch = elig[:1] if args.once else elig[:workers]
        for t in batch:
            state[t["id"]] = {"status": "running", "started_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
        save_state(state)                                   # checkpoint "running"
        with ThreadPoolExecutor(max_workers=len(batch)) as ex:
            futs = {ex.submit(run_task, t, rev): t for t in batch}
            for fut in as_completed(futs):
                t = futs[fut]
                res = fut.result()
                state[t["id"]] = res
                save_state(state)                           # checkpoint each outcome
                ran += 1
                flag = "ok " if res["status"] == "done" else "FAIL"
                print(f"  [{flag}] {t['id']:16} {res['duration_s']:>7}s  ({res['status']})")
        if args.once or (args.max and ran >= args.max):
            break

    remaining = eligible(tasks, state)
    nfail = sum(1 for t in tasks if state.get(t["id"], {}).get("status") == "failed")
    print(f"\nran {ran} task(s) this pass; {len(remaining)} still eligible; {nfail} failed.")
    print(f"state: {os.path.relpath(STATE, ROOT)}  (resume by re-running)")
    return 1 if nfail else 0


if __name__ == "__main__":
    raise SystemExit(main())
