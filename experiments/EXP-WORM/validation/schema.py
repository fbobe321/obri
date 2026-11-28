"""EXP-WORM / WP-F — validation RECORD schema (EXTENDS WP-C, does not fork it).

WP-C's `biofidelity_benchmark.BenchmarkRecord` is the shared comparison record (model vs
baseline, nulls, honesty). A *validation run* additionally carries the immutable manifest it
executed, the exactly-once held scores for every arm, the matched-null ensemble + rank-based p,
confidence intervals, the compute/complexity ledger, the GO decision, and the independent-review
flag. `ValidationRecord` wraps a `BenchmarkRecord` (reused verbatim) with those fields so a
reviewer reads a WP-F run through the SAME lens as a WP-C/Shiu record, plus the provenance a
leakage-safe run must prove.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import List, Optional

import _bootstrap  # noqa: F401
# REUSE the WP-C schema verbatim (extend, do not fork):
from biofidelity_benchmark import (BenchmarkRecord, Comparison, Honesty, MetricResult,
                                    ModelSpec, NullResult)

SCHEMA_ID = "obri.exp-worm.validation-record/1"


@dataclass
class ComputeComplexity:
    """Per-run compute-cost + model-complexity accounting (PRD §13)."""
    fit_method: str = "none"
    device: str = "cpu"
    arm_free_params: dict = field(default_factory=dict)   # arm -> int DOF
    arm_wall_s: dict = field(default_factory=dict)         # arm -> seconds
    n_null_draws: int = 0
    total_wall_s: float = 0.0


@dataclass
class ValidationRecord:
    manifest_id: str
    manifest_checksum: str
    manifest_verified: bool
    synthetic: bool                  # loud label: True => self-test / fixture, NOT biology
    benchmark: BenchmarkRecord       # the reused WP-C comparison record
    nulls: List[NullResult] = field(default_factory=list)
    decision: str = "PENDING"        # "GO" | "NO-GO" | "PENDING"
    p_decisive_null: Optional[float] = None
    ci: Optional[list] = None
    ci_excludes_0: Optional[bool] = None
    requires_independent_review: bool = False
    review_reason: str = ""
    compute: Optional[ComputeComplexity] = None
    provenance: dict = field(default_factory=dict)
    leakage_guard: dict = field(default_factory=dict)
    schema: str = SCHEMA_ID

    def to_dict(self) -> dict:
        d = asdict(self)
        # delegate the benchmark block to WP-C's own serializer (handles honesty.not_)
        if self.benchmark is not None:
            d["benchmark"] = self.benchmark.to_dict()
        return d
