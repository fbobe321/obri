#!/usr/bin/env python3
"""Compute-resource inventory (PRD v1.4 Workstream E §8.1).

Inspects LOCAL resources only (CPU, RAM, GPU, disk, load) and writes a
machine-readable snapshot. Does NOT scan the network, try credentials, or touch
other hosts (PRD §8.1 safety constraints). Prints a short summary and writes
results/distributed/compute_inventory.json.

Usage:  .venv/bin/python scripts/inventory_compute.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import time


def cpu_info() -> dict:
    model = ""
    try:
        with open("/proc/cpuinfo") as fh:
            for line in fh:
                if line.startswith("model name"):
                    model = line.split(":", 1)[1].strip()
                    break
    except Exception:
        pass
    return {"logical_cores": os.cpu_count(), "model": model,
            "loadavg_1m": round(os.getloadavg()[0], 2)}


def mem_info() -> dict:
    info = {}
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                k, v = line.split(":", 1)
                info[k.strip()] = v.strip()
        total = int(info["MemTotal"].split()[0]) / 1024 / 1024
        avail = int(info["MemAvailable"].split()[0]) / 1024 / 1024
        return {"total_GiB": round(total, 1), "available_GiB": round(avail, 1)}
    except Exception:
        return {}


def gpu_info() -> list:
    if not shutil.which("nvidia-smi"):
        return []
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"], text=True)
    except Exception:
        return []
    gpus = []
    for line in out.strip().splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) == 4:
            name, tot, used, util = parts
            tot_f, used_f = float(tot), float(used)
            gpus.append({"name": name, "mem_total_MiB": tot_f, "mem_used_MiB": used_f,
                         "mem_used_frac": round(used_f / tot_f, 2) if tot_f else None,
                         "util_pct": float(util),
                         "available_for_projectv": used_f / tot_f < 0.5 if tot_f else False})
    return gpus


def disk_info(path: str) -> dict:
    try:
        u = shutil.disk_usage(path)
        return {"path": path, "total_GiB": round(u.total / 1e9, 1),
                "free_GiB": round(u.free / 1e9, 1)}
    except Exception:
        return {}


def ssh_hosts() -> list:
    cfg = os.path.expanduser("~/.ssh/config")
    hosts = []
    if os.path.exists(cfg):
        try:
            with open(cfg) as fh:
                for line in fh:
                    m = re.match(r"\s*Host\s+(\S+)", line)
                    if m and m.group(1) not in ("*",):
                        hosts.append(m.group(1))
        except Exception:
            pass
    # Reachability is NOT probed (do not disturb unrelated hosts, PRD §8.1/§12).
    return hosts


def main() -> int:
    inv = {"timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "cpu": cpu_info(), "memory": mem_info(), "gpus": gpu_info(),
           "disk": disk_info(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
           "ssh_configured_hosts": ssh_hosts(),
           "note": "local-only; network not scanned, hosts not probed (PRD §8.1)"}
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "results", "distributed", "compute_inventory.json")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w") as fh:
        json.dump(inv, fh, indent=2)
    c = inv["cpu"]; m = inv["memory"]
    print(f"CPU: {c['logical_cores']} cores  {c['model']}  load {c['loadavg_1m']}")
    print(f"RAM: {m.get('total_GiB')} GiB total, {m.get('available_GiB')} GiB avail")
    for g in inv["gpus"]:
        print(f"GPU: {g['name']}  {g['mem_used_MiB']:.0f}/{g['mem_total_MiB']:.0f} MiB used "
              f"({g['mem_used_frac']}), util {g['util_pct']}%  "
              f"{'AVAILABLE' if g['available_for_projectv'] else 'BUSY (unrelated workload)'}")
    d = inv["disk"]
    print(f"DISK {d.get('path')}: {d.get('free_GiB')}/{d.get('total_GiB')} GiB free")
    print(f"SSH-configured hosts (NOT probed): {inv['ssh_configured_hosts']}")
    print(f"wrote {os.path.relpath(out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
