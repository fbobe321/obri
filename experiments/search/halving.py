"""WP-E — successive halving over a staged fidelity ladder.

The search cannot afford a high-fidelity evaluation of every candidate, so candidates climb a
BUDGET/FIDELITY ladder:

    cheap screen  ->  intermediate  ->  high-fidelity  ->  independent-validation

At each rung all survivors are evaluated at that rung's fidelity and only the top fraction is
promoted. Cheap rungs let many candidates be triaged for the cost of a few expensive ones.

The danger (called out by the Fleet PRD rigor rules): a cheap rung that SYSTEMATICALLY rejects
good models — because its proxy is biased, not merely noisy — would quietly control the whole
search and discard the right answer. So the ladder is EMPIRICALLY CHECKABLE: ``check_rank_validity``
measures the Spearman rank correlation between a cheap rung and a reference (high-fidelity) rung on
a calibration sample. If it is below ``min_rank_corr`` the rung is NOT a trustworthy ranker, and
``successive_halving(..., validity_guard=...)`` records/raises instead of silently trusting it.

Pure numpy. No biology is run here; ``evaluate(candidate, rung)`` is supplied by the caller
(WP-F provides the synthetic known-answer objective; WP-G the real staged evaluator).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np


# --------------------------------------------------------------------------- #
# rank correlation (numpy; no scipy dependency)
# --------------------------------------------------------------------------- #
def _rankdata(a: np.ndarray) -> np.ndarray:
    order = np.argsort(a, kind="mergesort")
    ranks = np.empty(len(a), dtype=float)
    ranks[order] = np.arange(1, len(a) + 1, dtype=float)
    # average ties
    a_sorted = a[order]
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and a_sorted[j + 1] == a_sorted[i]:
            j += 1
        if j > i:
            ranks[order[i:j + 1]] = np.mean(ranks[order[i:j + 1]])
        i = j + 1
    return ranks


def spearman(x: Sequence[float], y: Sequence[float]) -> float:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) < 2 or np.all(x == x[0]) or np.all(y == y[0]):
        return 0.0
    rx, ry = _rankdata(x), _rankdata(y)
    rx -= rx.mean()
    ry -= ry.mean()
    denom = math.sqrt(float(np.sum(rx * rx)) * float(np.sum(ry * ry)))
    return float(np.sum(rx * ry) / denom) if denom > 0 else 0.0


# --------------------------------------------------------------------------- #
# the fidelity ladder
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Rung:
    name: str
    level: int                 # 0 = cheapest; higher = more faithful/expensive
    keep_fraction: float = 0.5  # fraction promoted to the next rung
    cost: float = 1.0           # relative cost (for budget accounting)


def default_ladder() -> List[Rung]:
    """The staged ladder the PRD describes. Levels are ordinal fidelity, not biology."""
    return [
        Rung("cheap_screen", 0, keep_fraction=0.5, cost=1.0),
        Rung("intermediate", 1, keep_fraction=0.5, cost=4.0),
        Rung("high_fidelity", 2, keep_fraction=0.5, cost=16.0),
        Rung("independent_validation", 3, keep_fraction=1.0, cost=64.0),
    ]


EvalFn = Callable[[Any, Rung], float]


@dataclass
class RungResult:
    rung: Rung
    evaluated: List[Any]
    scores: List[float]
    promoted: List[Any]


@dataclass
class HalvingResult:
    rungs: List[RungResult] = field(default_factory=list)
    survivors: List[Any] = field(default_factory=list)
    total_cost: float = 0.0
    validity: Dict[str, float] = field(default_factory=dict)   # rung.name -> rank corr vs reference
    warnings: List[str] = field(default_factory=list)

    def final_scores(self) -> List[Tuple[Any, float]]:
        if not self.rungs:
            return []
        last = self.rungs[-1]
        return sorted(zip(last.evaluated, last.scores), key=lambda kv: kv[1], reverse=True)


# --------------------------------------------------------------------------- #
# rank-validity hook
# --------------------------------------------------------------------------- #
def check_rank_validity(sample: Sequence[Any], evaluate: EvalFn, cheap: Rung, reference: Rung,
                        n: Optional[int] = None, rng: Optional[np.random.Generator] = None) -> float:
    """Spearman rank correlation between the cheap rung and a high-fidelity reference rung over a
    calibration sample. ~1 => the cheap rung ranks like the truth (safe to triage on); <= 0 => the
    cheap proxy is DECEPTIVE and must NOT control the search."""
    items = list(sample)
    if n is not None and n < len(items):
        rng = rng or np.random.default_rng(0)
        idx = rng.choice(len(items), size=n, replace=False)
        items = [items[i] for i in idx]
    cheap_scores = [evaluate(it, cheap) for it in items]
    ref_scores = [evaluate(it, reference) for it in items]
    return spearman(cheap_scores, ref_scores)


# --------------------------------------------------------------------------- #
# successive halving
# --------------------------------------------------------------------------- #
def successive_halving(candidates: Sequence[Any], evaluate: EvalFn,
                       ladder: Optional[List[Rung]] = None, *,
                       min_keep: int = 1,
                       validity_guard: bool = False, min_rank_corr: float = 0.3,
                       validity_sample: int = 0,
                       rng: Optional[np.random.Generator] = None) -> HalvingResult:
    """Promote survivors up the fidelity ladder, keeping ``keep_fraction`` each rung.

    If ``validity_guard`` is set, before trusting a rung (above the cheapest) each cheaper rung is
    rank-correlated against the top rung on a calibration sample; a rung whose correlation is below
    ``min_rank_corr`` is flagged in ``result.warnings`` (a deceptive cheap rung must not silently
    control the search). The guard reports; it never fabricates a better ranking."""
    ladder = ladder or default_ladder()
    rng = rng or np.random.default_rng(0)
    result = HalvingResult()
    survivors = list(candidates)

    if validity_guard and len(ladder) >= 2:
        ref = ladder[-1]
        n = validity_sample or min(len(survivors), 16)
        for r in ladder[:-1]:
            corr = check_rank_validity(survivors, evaluate, r, ref, n=n, rng=rng)
            result.validity[r.name] = corr
            if corr < min_rank_corr:
                result.warnings.append(
                    f"rung '{r.name}' rank-corr {corr:.3f} < {min_rank_corr} vs '{ref.name}': "
                    f"cheap proxy may reject good models — do NOT let it control the search.")

    for r in ladder:
        scores = [evaluate(c, r) for c in survivors]
        result.total_cost += r.cost * len(survivors)
        ranked = sorted(zip(survivors, scores), key=lambda kv: kv[1], reverse=True)
        k = max(min_keep, int(math.ceil(r.keep_fraction * len(ranked))))
        k = min(k, len(ranked))
        promoted = [c for c, _ in ranked[:k]]
        result.rungs.append(RungResult(rung=r, evaluated=list(survivors),
                                       scores=scores, promoted=promoted))
        survivors = promoted
    result.survivors = survivors
    return result
