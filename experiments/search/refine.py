"""WP-E — hierarchical refinement: L1 structure -> L2 mechanism params -> L3 (GATED).

The search is staged, not flat:

  L1 (STRUCTURE)  the discrete outer loop over which mechanism families are active. We keep a
                  DIVERSE frontier: structurally-different families (drop-gap, +extrasynaptic,
                  +adaptive) stay in contention even if the baseline currently scores best — a
                  family is not discarded just because it differs from the favoured one.
  L2 (MECHANISM)  for a chosen structure, continuous/categorical global params are optimized
                  (delegated to the TPE optimizer, restricted to that structure's active dims).
  L3 (PER-ELEMENT) GATED. ``l3_candidates`` asks ``SearchSpace.staging`` whether the gate is open
                  for a family; with no WP-F evidence the gate is CLOSED and nothing L3 is ever
                  produced. Even when opened, L3 is entered as a STRUCTURED, constrained refinement
                  (class -> motif -> element) carrying the solution ensemble — never a free
                  per-synapse fit — and identifiability is re-checked at each sub-level. Worm-blocked
                  L3 (e.g. M4 per-edge efficacy) can NEVER open on worm data.

This is where the staging rule is OPERATIONALISED. The engine cannot bypass it: L3 content only
appears via ``expand_l3``, which refuses unless ``staging.l3_unlocked`` returns True.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from candidates import active_families, structural_combos
from lineage import Candidate
from space import Family, GateEvidence, L3Entry, SearchSpace, load_search_space

Objective = Callable[[Candidate], float]


# --------------------------------------------------------------------------- #
# L1: diverse structural frontier
# --------------------------------------------------------------------------- #
@dataclass
class L1Result:
    scored: List[Tuple[Dict[str, bool], float]]          # every structure + its score
    frontier: List[Dict[str, bool]]                      # the kept diverse frontier


def search_l1(objective: Callable[[Dict[str, bool]], float], space: Optional[SearchSpace] = None,
              *, top_k: int = 3) -> L1Result:
    """Score every L1 structural combination and keep a DIVERSE frontier: the top-k by score PLUS
    at least one representative for each optional toggle being ON and being OFF, so a structurally
    different family is never silently eliminated."""
    space = space or load_search_space()
    combos = structural_combos()
    scored = sorted(((st, float(objective(st)) ) for st in combos), key=lambda kv: kv[1], reverse=True)
    frontier: List[Dict[str, bool]] = [st for st, _ in scored[:top_k]]

    def _present(pred) -> bool:
        return any(pred(st) for st in frontier)

    # guarantee structural diversity across the optional toggles
    from space import OPTIONAL_L1_TOGGLES
    for tog in OPTIONAL_L1_TOGGLES:
        for want in (True, False):
            if not _present(lambda st, t=tog, w=want: st.get(t, False) == w):
                # add the best-scoring structure with that toggle at `want`
                for st, _ in scored:
                    if st.get(tog, False) == want:
                        frontier.append(st)
                        break
    # de-dup preserving order
    seen, uniq = set(), []
    for st in frontier:
        key = tuple(sorted(st.items()))
        if key not in seen:
            seen.add(key)
            uniq.append(st)
    return L1Result(scored=scored, frontier=uniq)


# --------------------------------------------------------------------------- #
# L2: refine a given structure (delegates to TPE)
# --------------------------------------------------------------------------- #
def refine_l2(structure: Dict[str, bool], objective: Objective, space: Optional[SearchSpace] = None,
              *, budget: int = 40, seed: int = 0, n_startup: int = 8,
              initial: Optional[List[Candidate]] = None) -> Tuple[Candidate, float, Any]:
    """Optimize L2 params for a FIXED L1 structure. The TPE optimizer is pointed at only the dims
    the active families of ``structure`` expose (conditional space)."""
    from bayes_opt import TPEOptimizer
    space = space or load_search_space()
    opt = TPEOptimizer(space, seed=seed, n_startup=n_startup)
    fams = active_families(structure)

    # seed with structure-constrained random draws if none provided
    if initial is None:
        from candidates import sample_random
        initial = sample_random(space, n=n_startup, seed=seed, structure=structure)
    for c in initial:
        opt.tell(c, float(objective(c)))

    evals = len(opt.trials)
    best_c, best_s = None, -np.inf
    for t in opt.trials:
        if t.score > best_s:
            best_s, best_c = t.score, t.cand
    while evals < budget:
        c = opt.ask()
        # pin the structure so L2 refinement stays within this family set
        c = Candidate(structure=dict(structure), sign_policy=c.sign_policy,
                      params={k: v for k, v in c.params.items()},
                      active_families=fams, seed=c.seed, origin="refine:L2",
                      parent_id=c.parent_id)
        s = float(objective(c))
        opt.tell(c, s)
        if s > best_s:
            best_s, best_c = s, c
        evals += 1
    return best_c, best_s, opt


# --------------------------------------------------------------------------- #
# L3: GATED per-element refinement
# --------------------------------------------------------------------------- #
@dataclass
class L3Plan:
    """A STRUCTURED L3 refinement plan (not a free per-synapse fit). Produced ONLY when the gate
    is open. Carries the solution ensemble and the sub-level schedule; every output is labelled
    COMPUTATIONAL (simulated structure, not a biological identifiability claim)."""

    family: str
    entry: str
    n_elements: Any
    constraint: str
    sub_levels: Tuple[str, ...] = ("class", "motif", "element")
    ensemble_size: int = 8
    label: str = "COMPUTATIONAL (simulated structured refinement; not biological identifiability)"


def l3_candidates(family: Family, evidence: GateEvidence,
                  space: Optional[SearchSpace] = None) -> List[L3Plan]:
    """Return the L3 refinement plans the gate ALLOWS for a family. With default (empty) evidence
    this is always ``[]`` — the structural prevention of premature per-synapse search. Worm-blocked
    entries (M4 per-edge efficacy, neuropeptide, ion channels, plasticity) never open."""
    space = space or load_search_space()
    plans: List[L3Plan] = []
    for l3 in family.l3_gated:
        if space.staging.l3_unlocked(family, l3, evidence):
            plans.append(L3Plan(family=family.id, entry=l3.name, n_elements=l3.dim,
                                constraint=l3.provenance))
    return plans


def expand_l3(parent: Candidate, family: Family, evidence: GateEvidence,
              space: Optional[SearchSpace] = None) -> List[Candidate]:
    """Attach an open L3 refinement to a parent candidate. Refuses (returns []) when the gate is
    closed — this is the single path by which any L3 content can enter a candidate, so the engine
    cannot bypass the staging rule."""
    space = space or load_search_space()
    plans = l3_candidates(family, evidence, space)
    out: List[Candidate] = []
    for plan in plans:
        l3_block = dict(parent.l3)
        l3_block[plan.entry] = {
            "family": plan.family,
            "n_elements": plan.n_elements,
            "constraint": plan.constraint,
            "sub_levels": list(plan.sub_levels),
            "ensemble_size": plan.ensemble_size,
            "identifiability_recheck": "required at each sub-level",
            "label": plan.label,
        }
        out.append(parent.child(l3=l3_block, origin=f"refine:L3:{plan.family}:{plan.entry}"))
    return out


# --------------------------------------------------------------------------- #
# full staged driver
# --------------------------------------------------------------------------- #
@dataclass
class RefinementReport:
    l1: L1Result
    best_per_structure: List[Tuple[Dict[str, bool], Candidate, float]]
    l3_unlocked: Dict[str, List[str]]                    # family -> opened L3 entries
    best: Optional[Candidate] = None
    best_score: float = float("-inf")


def hierarchical_search(objective: Objective, space: Optional[SearchSpace] = None, *,
                        l1_top_k: int = 3, l2_budget: int = 30, seed: int = 0,
                        evidence: Optional[GateEvidence] = None) -> RefinementReport:
    """L1 (diverse frontier) -> L2 (refine each frontier structure) -> L3 (only if gated-open).
    With ``evidence=None`` the L3 gate stays CLOSED for every family."""
    space = space or load_search_space()
    evidence = evidence or GateEvidence()

    def l1_obj(structure: Dict[str, bool]) -> float:
        # cheap structure score = best of a few random L2 draws for that structure
        from candidates import sample_random
        return max(float(objective(c)) for c in sample_random(space, n=5, seed=seed, structure=structure))

    l1 = search_l1(l1_obj, space, top_k=l1_top_k)
    best_per: List[Tuple[Dict[str, bool], Candidate, float]] = []
    best_c, best_s = None, float("-inf")
    for i, st in enumerate(l1.frontier):
        c, s, _ = refine_l2(st, objective, space, budget=l2_budget, seed=seed + i)
        best_per.append((st, c, s))
        if s > best_s:
            best_s, best_c = s, c

    unlocked: Dict[str, List[str]] = {}
    for fam in space.initial_families():
        plans = l3_candidates(fam, evidence, space)
        if plans:
            unlocked[fam.id] = [p.entry for p in plans]

    return RefinementReport(l1=l1, best_per_structure=best_per, l3_unlocked=unlocked,
                            best=best_c, best_score=best_s)
