"""Path bootstrap so the validation harness can REUSE the existing OBRI pieces by bare
module name without copying or rewriting them:

  * ../biofidelity_benchmark.py        (WP-C comparison schema: BenchmarkRecord/...)
  * ../gpu/fleet/fleetq.py             (immutable manifests, checksums, exactly-once accept)
  * ../gpu/measured_constraint.py      (frozen-exp matched-null taxonomy; LAZY/heavy -> torch)
  * ../modular/contracts.py            (WP-B ModuleConfig module-on/off control; LAZY -> torch)

This file imports NOTHING heavy and has no side effects beyond extending sys.path.
Heavy integrations (torch-backed) are imported lazily where used, so the schema + guard
layer runs under the zero-dependency runner exactly like WP-B's suite.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_WORM = os.path.normpath(os.path.join(HERE, ".."))
GPU = os.path.join(EXP_WORM, "gpu")
FLEET = os.path.join(GPU, "fleet")
MODULAR = os.path.join(EXP_WORM, "modular")

for p in (EXP_WORM, GPU, FLEET, MODULAR):
    if p not in sys.path:
        sys.path.insert(0, p)
