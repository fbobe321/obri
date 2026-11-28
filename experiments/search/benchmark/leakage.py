"""WP-F — F4 leakage prevention (baked in).

Three disjoint stimulus splits live on every `SyntheticInstance`:

    train  — the ONLY data the search objective ever sees (candidate selection runs here)
    val    — model-selection / identifiability-threshold data (used AFTER search, for choosing)
    test   — FINAL held-out data; evaluated EXACTLY ONCE, on the single selected model

The engine must never repeatedly evaluate candidates on the final held-out set (that would leak the
test set into model selection and inflate the apparent result). `LeakageGuard` wraps the test
evaluator and records every access; `assert_discipline` fails if the test split was touched more
than `max_test_evals` times (default 1) or if the train objective depends on held-out rows.

`train_objective_independent_of_heldout` is the bit-identical check the WP-E doc §6 F4 asks for:
corrupting the val/test rows must NOT change the train objective's value for any candidate.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Sequence

import numpy as np

from lineage import Candidate
from synthetic import SyntheticInstance


@dataclass
class LeakageGuard:
    """Counts accesses to each split's evaluator so test-set leakage is detectable."""

    inst: SyntheticInstance
    max_test_evals: int = 1
    access: Dict[str, int] = field(default_factory=lambda: {"train": 0, "val": 0, "test": 0})
    _violations: List[str] = field(default_factory=list)

    def evaluator(self, which: str) -> Callable[[Candidate], float]:
        base = self.inst.objective(which)

        def ev(c: Candidate) -> float:
            self.access[which] += 1
            if which == "test" and self.access["test"] > self.max_test_evals:
                self._violations.append(
                    f"test split evaluated {self.access['test']} times "
                    f"(> allowed {self.max_test_evals}) — held-out leakage.")
            return base(c)

        return ev

    def violations(self) -> List[str]:
        return list(self._violations)


def train_objective_independent_of_heldout(inst: SyntheticInstance,
                                           probes: Sequence[Candidate]) -> bool:
    """Corrupt the val+test observation rows and confirm the TRAIN objective is bit-identical for
    every probe candidate (so no held-out row leaks into training)."""
    obj = inst.objective("train")
    before = [obj(c) for c in probes]

    import copy
    corrupt = copy.copy(inst)
    o = inst.obs.reshape(inst.S, inst.N).copy()
    held = np.concatenate([inst.splits["val"], inst.splits["test"]])
    o[held] += np.random.default_rng(0).normal(0.0, 100.0, size=(len(held), inst.N))
    corrupt.obs = o.reshape(-1)
    obj2 = corrupt.objective("train")
    after = [obj2(c) for c in probes]
    return all(a == b for a, b in zip(before, after))


@dataclass
class LeakageReport:
    splits: Dict[str, int]
    test_evals: int
    max_test_evals: int
    train_independent_of_heldout: bool
    violations: List[str]
    passed: bool
    label: str = "F4 leakage discipline (synthetic splits; same discipline WP-G applies to real data)."


def assess_discipline(guard: LeakageGuard, train_independent: bool) -> LeakageReport:
    viols = guard.violations()
    if not train_independent:
        viols = viols + ["train objective changed when held-out rows were corrupted."]
    passed = (not viols) and guard.access["test"] <= guard.max_test_evals and train_independent
    return LeakageReport(splits={k: int(len(v)) for k, v in guard.inst.splits.items()},
                         test_evals=guard.access["test"], max_test_evals=guard.max_test_evals,
                         train_independent_of_heldout=train_independent,
                         violations=viols, passed=passed)
