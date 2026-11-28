"""WP-F — baselines the adaptive engine is measured against (F1).

(a) random search              — the floor the engine MUST beat.
(b) conventional optimization  — budget-matched Nelder-Mead/Powell on the continuous dims, GIVEN
                                 the true structure (a deliberately GENEROUS reference: it does not
                                 have to discover structure or handle categoricals/conditionals).
(c) scoped grid / exhaustive   — a coarse grid over the few highest-sensitivity continuous dims at
                                 the true structure (where budget makes it feasible).
(d) reduced-mechanism ablation — the SAME engine but with a required L1 toggle forced OFF: its best
                                 achievable fit must be worse (shows the mechanism carries signal
                                 and the engine exploits it; a benchmark that an ablated engine
                                 solves equally well would not be testing mechanism recovery).

All baselines maximize `objective(cand) -> float` on the TRAIN split, exactly like the engine, so
evaluations are counted comparably. SYNTHETIC-ONLY throughout.
"""
from __future__ import annotations

import itertools
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

from candidates import active_families, sample_random
from lineage import Candidate
from metrics import active_cont_dims
from synthetic import CONT_DIMS, SyntheticInstance


def random_search(inst: SyntheticInstance, budget: int, seed: int = 0
                  ) -> Tuple[Candidate, float, List[Tuple[Candidate, float]]]:
    obj = inst.objective("train")
    trials: List[Tuple[Candidate, float]] = []
    best, best_s = None, -np.inf
    for i in range(budget):
        c = sample_random(inst.space, 1, seed=seed * 100000 + i)[0]
        s = obj(c)
        trials.append((c, s))
        if s > best_s:
            best_s, best = s, c
    return best, best_s, trials


def conventional_opt(inst: SyntheticInstance, budget: int, seed: int = 0, method: str = "Powell"
                     ) -> Tuple[Candidate, float, List[Tuple[Candidate, float]]]:
    """Budget-matched continuous optimizer at the TRUE structure (generous reference baseline)."""
    from scipy.optimize import minimize
    st = dict(inst.truth.structure)
    fams = active_families(st)
    dims = active_cont_dims(st)
    lohi = np.array([CONT_DIMS[d] for d in dims], dtype=float)
    lo, hi = lohi[:, 0], lohi[:, 1]
    # categoricals fixed at the planted truth (the generous handicap)
    cat = {k: v for k, v in inst.truth.params.items() if k not in CONT_DIMS}
    obj = inst.objective("train")
    trials: List[Tuple[Candidate, float]] = []

    def make(x_unit: np.ndarray) -> Candidate:
        vals = {d: float(lo[i] + x_unit[i] * (hi[i] - lo[i])) for i, d in enumerate(dims)}
        vals.update(cat)
        return Candidate(structure=dict(st), sign_policy=inst.truth.sign_policy,
                         params=vals, active_families=fams, origin="conventional")

    def neg(x_unit):
        x_unit = np.clip(x_unit, 0.0, 1.0)
        c = make(x_unit)
        s = obj(c)
        trials.append((c, s))
        return -s

    rng = np.random.default_rng(seed)
    x0 = rng.uniform(0.2, 0.8, size=len(dims))
    minimize(neg, x0, method=method, options={"maxfev": budget, "xtol": 1e-4, "ftol": 1e-6})
    trials = trials[:budget]
    best_i = int(np.argmax([s for _, s in trials]))
    return trials[best_i][0], trials[best_i][1], trials


def grid_search(inst: SyntheticInstance, key_dims: List[str], levels: int, seed: int = 0,
                base_at_truth: bool = True
                ) -> Tuple[Candidate, float, List[Tuple[Candidate, float]]]:
    """Coarse grid over `key_dims` at the true structure.

    base_at_truth=True  (ORACLE): every non-key dim pinned at the PLANTED TRUTH — only feasible
                        because the answer is already known; realistic only when very few dims matter.
    base_at_truth=False (RUNNABLE): non-key dims at the schema DEFAULT (the honest prior) — the best
                        grid you could actually run without knowing the answer. This is the
                        budget-matched grid alternative used at high dimensionality (where a full
                        exhaustive grid is infeasible)."""
    st = dict(inst.truth.structure)
    fams = active_families(st)
    obj = inst.objective("train")
    grids = [np.linspace(CONT_DIMS[d][0], CONT_DIMS[d][1], levels) for d in key_dims]
    if base_at_truth:
        base = dict(inst.truth.params)
    else:
        # non-key CONTINUOUS dims at the honest prior (schema default); categoricals generously at
        # the truth — so the ONLY thing this grid must still find is the continuous optimum.
        base = {}
        for p in inst.space.searchable_l2_params(active_families=fams):
            if p.name == "sign_policy":
                continue
            base[p.name] = p.default if p.ptype == "continuous" else \
                inst.truth.params.get(p.name, p.default)
        for ax in inst.space.control_axes():
            base[ax.name] = inst.truth.params.get(ax.name, ax.default)
    trials: List[Tuple[Candidate, float]] = []
    best, best_s = None, -np.inf
    for combo in itertools.product(*grids):
        vals = dict(base)
        for d, v in zip(key_dims, combo):
            vals[d] = float(v)
        c = Candidate(structure=dict(st), sign_policy=inst.truth.sign_policy, params=vals,
                      active_families=fams, origin="grid")
        s = obj(c)
        trials.append((c, s))
        if s > best_s:
            best_s, best = s, c
    return best, best_s, trials


def ablated_engine_best(inst: SyntheticInstance, forced_off: str, budget: int, seed: int = 0
                        ) -> Tuple[Candidate, float]:
    """Run the TPE engine but forbid a required toggle (structure pinned OFF). Returns its best fit.
    Should be WORSE than the full engine when `forced_off` is genuinely required."""
    import bayes_opt
    from candidates import structural_combos
    obj = inst.objective("train")
    opt = bayes_opt.TPEOptimizer(inst.space, seed=seed, n_startup=10)
    combos = [c for c in structural_combos() if not c.get(forced_off, False)]
    rng = np.random.default_rng(seed)
    # seed with structure-restricted random draws
    from candidates import _decode_param
    dims = inst.space.searchable_l2_params() + inst.space.control_axes()
    best, best_s = None, -np.inf
    evals = 0
    while evals < budget:
        if evals < 10:
            from candidates import _assemble
            st = combos[int(rng.integers(len(combos)))]
            raw = {d.name: _decode_param(d, rng.uniform(), rng) for d in dims}
            c = _assemble(inst.space, st, raw, seed=seed, origin="ablation_startup")
        else:
            c = opt.ask()
            if c.structure.get(forced_off, False):           # reject the forbidden toggle
                st = combos[int(rng.integers(len(combos)))]
                c = Candidate(structure=dict(st), sign_policy=c.sign_policy, params=dict(c.params),
                              active_families=active_families(st), origin="ablation")
        s = obj(c)
        opt.tell(c, s)
        if s > best_s:
            best_s, best = s, c
        evals += 1
    return best, best_s
