"""Hardware + compute telemetry (FR-12).

Captures a best-effort snapshot of GPU, CPU, RAM, disk, and git commit so every
experiment run records the environment it ran in. Everything degrades
gracefully: missing nvidia-smi or psutil just omits those fields rather than
failing the run.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import time
from dataclasses import dataclass, field, asdict


def _git_commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=5,
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except Exception:
        return ""


def _gpus() -> list[dict]:
    if shutil.which("nvidia-smi") is None:
        return []
    try:
        out = subprocess.run(
            ["nvidia-smi",
             "--query-gpu=name,memory.total,memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
        )
        if out.returncode != 0:
            return []
        gpus = []
        for line in out.stdout.strip().splitlines():
            name, mem_total, mem_used, util = [p.strip() for p in line.split(",")]
            gpus.append({"name": name, "memory_total_mib": float(mem_total),
                         "memory_used_mib": float(mem_used),
                         "utilization_pct": float(util)})
        return gpus
    except Exception:
        return []


@dataclass
class HardwareSnapshot:
    platform: str = ""
    python: str = ""
    cpu_count: int = 0
    ram_total_gb: float | None = None
    disk_free_gb: float | None = None
    gpus: list[dict] = field(default_factory=list)
    git_commit: str = ""
    captured_at: float = 0.0

    def as_dict(self) -> dict:
        return asdict(self)


def capture_hardware(path: str = ".") -> HardwareSnapshot:
    snap = HardwareSnapshot(
        platform=platform.platform(),
        python=platform.python_version(),
        cpu_count=os.cpu_count() or 0,
        gpus=_gpus(),
        git_commit=_git_commit(),
        captured_at=time.time(),
    )
    try:  # psutil is optional
        import psutil  # type: ignore
        snap.ram_total_gb = round(psutil.virtual_memory().total / 1e9, 2)
    except Exception:
        pass
    try:
        usage = shutil.disk_usage(path)
        snap.disk_free_gb = round(usage.free / 1e9, 2)
    except Exception:
        pass
    return snap
