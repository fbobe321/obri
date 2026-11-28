"""WP-F — recovery metrics for the known-answer benchmark (all SYNTHETIC-ONLY).

Given a planted `SyntheticInstance` and an engine's best candidate (or its trial history),
compute the checkable recovery metrics the Fleet PRD §9 asks for:

  * parameter recovery error      — normalized RMSE over the ACTIVE continuous dims
  * mechanism-selection accuracy  — did the engine include every REQUIRED mechanism, and avoid
                                    spurious high-strength ones; plus exact-structure match
  * evaluations-to-target-score   — first trial index whose score >= target (fraction of the
                                    planted max, which is 0: target = -eps)
  * reproducibility               — identical best-id under a fixed seed (lineage guarantee)

Honesty: "recovery error" is the distance to a PLANTED synthetic parameter. It is NOT a biological
parameter-recovery error. A small value means the optimizer inverted our own forward model, nothing
about the worm.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from synthetic import CONT_DIMS, DIM_TOGGLE, SyntheticInstance
from lineage import Candidate

OPTIONAL = ("gap_junction", "extrasynaptic", "adaptive_state")


def active_cont_dims(structure: Dict[str, bool]) -> List[str]:
    """Continuous dims that are live under a structure (always-on + active toggles)."""
    out = []
    for nm in CONT_DIMS:
        tog = DIM_TOGGLE.get(nm)
        if tog is None or structure.get(tog, False):
            out.append(nm)
    return out


def param_recovery_error(inst: SyntheticInstance, best: Candidate) -> Dict[str, Any]:
    """Normalized RMSE over the dims that are active in BOTH truth and the recovered candidate.
    Per-dim |err|/range reported too. Dims active in only one are listed as not-comparable."""
    t = inst.truth
    shared, per_dim, missed, spurious = [], {}, [], []
    for nm, (lo, hi) in CONT_DIMS.items():
        in_t = nm in t.params
        in_b = nm in best.params
        if in_t and in_b:
            e = abs(float(best.params[nm]) - float(t.params[nm])) / (hi - lo)
            per_dim[nm] = e
            shared.append(e)
        elif in_t and not in_b:
            missed.append(nm)
        elif in_b and not in_t:
            spurious.append(nm)
    nrmse = float(np.sqrt(np.mean(np.square(shared)))) if shared else float("nan")
    return {"norm_rmse": nrmse, "per_dim": per_dim,
            "dims_only_in_truth": missed, "dims_only_in_recovered": spurious}


def mechanism_selection(inst: SyntheticInstance, best: Candidate) -> Dict[str, Any]:
    """Did the recovered structure include every REQUIRED mechanism (non-negligible planted
    strength)? Also exact-match over the optional toggles. A mechanism turned ON at ~0 strength is
    NOT counted as an error (it is an equivalent explanation — flagged separately)."""
    req = set(inst.required_mechanisms)
    got = {t for t in OPTIONAL if best.structure.get(t, False)}
    required_recovered = req <= got
    exact = {t: bool(inst.truth.structure.get(t, False)) for t in OPTIONAL} == \
            {t: bool(best.structure.get(t, False)) for t in OPTIONAL}
    sign_ok = best.sign_policy == inst.truth.sign_policy
    # toggles ON in recovery but OFF/absent in truth-required => potentially spurious (strength tells)
    spurious_on = sorted(got - req)
    return {"required": sorted(req), "recovered_toggles": sorted(got),
            "required_recovered": required_recovered, "exact_structure": exact,
            "sign_policy_recovered": sign_ok, "spurious_toggles_on": spurious_on}


def evals_to_target(trials: Sequence[Tuple[Candidate, float]], target: float) -> Optional[int]:
    """1-based index of the first trial reaching `target` (None if never). `trials` in eval order."""
    for i, (_, s) in enumerate(trials, start=1):
        if s >= target:
            return i
    return None


def target_score(inst: SyntheticInstance, which: str = "train", frac: float = 0.98) -> float:
    """A fixed target: `frac` of the planted-max minus the floor. Max is 0 (perfect fit); the floor
    is the median random score. target = floor + frac*(0 - floor) => near-perfect recovery."""
    from candidates import sample_random
    obj = inst.objective(which)
    rnd = [obj(c) for c in sample_random(inst.space, n=64, seed=12345)]
    floor = float(np.median(rnd))
    return floor + frac * (0.0 - floor)
