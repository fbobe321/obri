#!/usr/bin/env python3
"""G0 capability-gate check (PRD section 6).

G0 exit criterion: "All primary sources cataloged; installation script runs."

This script verifies, and prints a pass/fail summary for:
  1. The package imports and its core round-trips work.
  2. The acquisition manifest loads and every primary source is cataloged.
  3. The experiment backlog loads with the expected 20 items.
  4. A tiny deterministic simulation reproduces bit-for-bit across two runs.

Exit code 0 means G0 is satisfied; non-zero means a criterion failed.
"""

from __future__ import annotations

import os
import sys

# Allow running from a source checkout without installation.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

REQUIRED_SOURCES = {
    "shiu_drosophila_model", "eon_fly_brain_code", "flywire_fafb_v783",
    "malecns_v1_weights", "flygym_2x", "h01_human_cortex",
}


def _check(label: str, ok: bool, detail: str = "") -> bool:
    mark = "PASS" if ok else "FAIL"
    line = f"  [{mark}] {label}"
    if detail:
        line += f" — {detail}"
    print(line)
    return ok


def main() -> int:
    print("Project V — G0 foundation check\n")
    results: list[bool] = []

    # 1. Package imports + core round-trip
    try:
        from projectv.connectome import generators
        from projectv.models import get_model, available
        from projectv.simulators import SimulationRuntime
        c = generators.erdos_renyi(n=50, p=0.05, seed=0)
        rt = SimulationRuntime(c, get_model("lif"), seed=0)
        res = rt.run(10)
        ok = res.steps == 10 and {"lif", "rate"} <= set(available())
        results.append(_check("package imports + LIF/rate models", ok,
                              f"models={available()}"))
    except Exception as exc:  # noqa: BLE001
        results.append(_check("package imports", False, repr(exc)))

    # 2. Acquisition manifest cataloged
    try:
        from projectv.provenance import Manifest
        man = Manifest.load(os.path.join(ROOT, "data-manifests",
                                         "acquisition_plan.yaml"))
        names = {a.name for a in man.artifacts}
        missing = REQUIRED_SOURCES - names
        results.append(_check("primary sources cataloged", not missing,
                              f"{len(names)} artifacts; missing={sorted(missing)}"))
    except Exception as exc:  # noqa: BLE001
        results.append(_check("acquisition manifest loads", False, repr(exc)))

    # 3. Experiment backlog
    try:
        from projectv.experiments import Backlog
        bl = Backlog.load(os.path.join(ROOT, "experiments", "backlog.yaml"))
        results.append(_check("experiment backlog loads", len(bl) >= 20,
                              f"{len(bl)} experiments"))
    except Exception as exc:  # noqa: BLE001
        results.append(_check("experiment backlog loads", False, repr(exc)))

    # 4. Determinism (FR-08)
    try:
        from projectv.connectome import generators
        from projectv.models import get_model
        from projectv.simulators import SimulationRuntime
        c = generators.erdos_renyi(n=80, p=0.04, seed=1)
        h1 = SimulationRuntime(c, get_model("lif"), seed=7).run(100).content_hash()
        h2 = SimulationRuntime(c, get_model("lif"), seed=7).run(100).content_hash()
        results.append(_check("deterministic re-run (FR-08)", h1 == h2,
                              f"hash={h1[:12]}"))
    except Exception as exc:  # noqa: BLE001
        results.append(_check("determinism", False, repr(exc)))

    passed = all(results)
    print("\n" + ("G0 SATISFIED ✅" if passed else "G0 NOT satisfied ❌"))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
