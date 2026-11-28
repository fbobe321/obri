"""WP-E — interaction search (factorial subsets + sensitivity).

The WP-D gap report ranks mechanism interactions worth searching: H1 (M4 x eval-regime),
H3 (calcium observation model x ALL), H4 (M3 coarse class x M4 conductance), etc. This module
measures, for a pair of dimensions, the 2x2 FACTORIAL interaction contrast

    effect = f(A_hi,B_hi) - f(A_hi,B_lo) - f(A_lo,B_hi) + f(A_lo,B_lo)

holding the other dimensions at their ORKB-grounded priors, plus the main-effect sensitivities.
Candidates beyond a 2-level grid use the same contrast on chosen levels.

HONESTY (binding): a non-zero factorial effect is COMPUTATIONAL synergy in *this model under this
objective*. It is NOT evidence of biological necessity or a mechanistic interaction in the worm —
simulated synergy != biological interaction. Every result carries that label. (ICR controls remain
logically prior to any MMB claim; see search_space.json::staging_rule.)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from candidates import active_families, _assemble
from lineage import Candidate
from space import OPTIONAL_L1_TOGGLES, Param, SearchSpace, load_search_space

Objective = Callable[[Candidate], float]

COMPUTATIONAL_LABEL = (
    "COMPUTATIONAL: factorial synergy in this model/objective only; NOT biological necessity "
    "or a mechanistic worm interaction (simulated synergy != biological interaction)."
)


def _prior_values(space: SearchSpace) -> Dict[str, Any]:
    vals: Dict[str, Any] = {}
    for p in space.searchable_l2_params():
        vals[p.name] = p.default
    for ax in space.control_axes():
        vals[ax.name] = ax.default
    return vals


def _param(space: SearchSpace, name: str) -> Optional[Param]:
    for p in space.searchable_l2_params() + space.control_axes():
        if p.name == name:
            return p
    return None


def _levels(p: Param) -> Tuple[Any, Any]:
    """Two contrast levels (low, high) for a dim."""
    if p.ptype == "continuous":
        return p.low, p.high
    if p.ptype == "ordinal":
        return int(round(p.low)), int(round(p.high))
    # categorical: default vs the first choice that differs from default
    choices = list(p.choices)
    lo = p.default if p.default in choices else choices[0]
    hi = next((c for c in choices if c != lo), lo)
    return lo, hi


def _structure_for(space: SearchSpace, dim_names: List[str],
                   base: Optional[Dict[str, bool]] = None) -> Dict[str, bool]:
    """Enable whichever optional L1 toggles own the referenced dims (so conditional dims exist)."""
    structure = dict(base or space.baseline_fields())
    fam_of = {p.name: p.family for p in space.searchable_l2_params()}
    fam_to_toggle = {"M2": "extrasynaptic", "M5": "adaptive_state", "M6": "gap_junction"}
    for nm in dim_names:
        fam = fam_of.get(nm)
        tog = fam_to_toggle.get(fam)
        if tog:
            structure[tog] = True
    return structure


def _eval_at(space: SearchSpace, objective: Objective, base_vals: Dict[str, Any],
             overrides: Dict[str, Any], structure: Dict[str, bool]) -> float:
    vals = dict(base_vals)
    vals.update(overrides)
    cand = _assemble(space, structure, vals, seed=0, origin="interaction")
    return float(objective(cand))


@dataclass
class InteractionResult:
    dim_a: str
    dim_b: str
    effect: float                      # 2x2 factorial interaction contrast
    cells: Dict[str, float]            # the 4 corner evaluations
    main_a: float                      # main effect of A (hi-lo averaged over B)
    main_b: float
    label: str = COMPUTATIONAL_LABEL

    @property
    def abs_effect(self) -> float:
        return abs(self.effect)


def factorial_interaction(objective: Objective, dim_a: str, dim_b: str,
                          space: Optional[SearchSpace] = None,
                          base_structure: Optional[Dict[str, bool]] = None) -> InteractionResult:
    space = space or load_search_space()
    pa, pb = _param(space, dim_a), _param(space, dim_b)
    if pa is None or pb is None:
        raise KeyError(f"unknown dim(s): {dim_a!r}/{dim_b!r}")
    a_lo, a_hi = _levels(pa)
    b_lo, b_hi = _levels(pb)
    base_vals = _prior_values(space)
    structure = _structure_for(space, [dim_a, dim_b], base_structure)

    def f(a, b):
        return _eval_at(space, objective, base_vals, {dim_a: a, dim_b: b}, structure)

    hh, hl, lh, ll = f(a_hi, b_hi), f(a_hi, b_lo), f(a_lo, b_hi), f(a_lo, b_lo)
    effect = hh - hl - lh + ll
    main_a = 0.5 * ((hh + hl) - (lh + ll))
    main_b = 0.5 * ((hh + lh) - (hl + ll))
    return InteractionResult(dim_a=dim_a, dim_b=dim_b, effect=effect,
                             cells={"hh": hh, "hl": hl, "lh": lh, "ll": ll},
                             main_a=main_a, main_b=main_b)


def rank_interactions(objective: Objective, pairs: List[Tuple[str, str]],
                      space: Optional[SearchSpace] = None) -> List[InteractionResult]:
    """Rank candidate interactions by |factorial effect| (descending). COMPUTATIONAL labels only."""
    space = space or load_search_space()
    results = [factorial_interaction(objective, a, b, space) for a, b in pairs]
    return sorted(results, key=lambda r: r.abs_effect, reverse=True)


# --------------------------------------------------------------------------- #
# the WP-D ranked interaction set (mapped to concrete dims)
# --------------------------------------------------------------------------- #
def wpd_interaction_pairs() -> List[Tuple[str, str]]:
    """Concrete dim pairs for the WP-D top interactions (schema::top_interactions_to_search):
      H1 M4 x eval-REGIME      -> gsyn_exc x pooling_regime
      H3 observation x ALL     -> gsyn_exc x observation_model
      H4 M3 x M4               -> cell_class_split x gsyn_exc
      H2 M1 x M4               -> sign_policy x gsyn_exc  (sign_policy handled as an L2 categorical)
      M6 x M4                  -> ggap x gsyn_exc
    """
    return [
        ("gsyn_exc", "pooling_regime"),
        ("gsyn_exc", "observation_model"),
        ("cell_class_split", "gsyn_exc"),
        ("sign_policy", "gsyn_exc"),
        ("ggap", "gsyn_exc"),
    ]


@dataclass
class SensitivityReport:
    main_effects: Dict[str, float] = field(default_factory=dict)
    label: str = COMPUTATIONAL_LABEL


def sensitivity_scan(objective: Objective, space: Optional[SearchSpace] = None,
                     dims: Optional[List[str]] = None) -> SensitivityReport:
    """One-at-a-time main-effect sensitivity (hi - lo at prior) for each dim. COMPUTATIONAL."""
    space = space or load_search_space()
    base_vals = _prior_values(space)
    rep = SensitivityReport()
    params = space.searchable_l2_params() + space.control_axes()
    if dims is not None:
        params = [p for p in params if p.name in dims]
    for p in params:
        lo, hi = _levels(p)
        structure = _structure_for(space, [p.name])
        f_hi = _eval_at(space, objective, base_vals, {p.name: hi}, structure)
        f_lo = _eval_at(space, objective, base_vals, {p.name: lo}, structure)
        rep.main_effects[p.name] = abs(f_hi - f_lo)
    rep.main_effects = dict(sorted(rep.main_effects.items(), key=lambda kv: kv[1], reverse=True))
    return rep
