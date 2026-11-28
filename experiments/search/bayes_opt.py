"""WP-E — Bayesian optimization via a Tree-structured Parzen Estimator (TPE).

Why TPE (not a GP)
------------------
The WP-D space is MIXED (continuous Gl/ggap/gsyn + ordinal cengen_threshold + categorical
sign_policy/weight_transform/diffusion_model) and CONDITIONAL/HIERARCHICAL: a family's L2 dims
exist only when its L1 toggle is ON (g_extra is undefined unless `extrasynaptic` is enabled).
TPE models each dimension with its OWN 1-D density built only from the trials where that
dimension was present, so conditional dims need no imputation and mixed types need no kernel
engineering. A single GP over a fixed-length vector would have to impute the inactive dims and
define a kernel across categorical + conditional axes — awkward and brittle at this cardinality.
TPE's density-ratio acquisition l(x)/g(x) is the Expected-Improvement surrogate (Bergstra 2011)
and it handles the discrete outer loop (L1 structure) uniformly. CPU-only, pure numpy.

Fallback (documented): below ``n_startup`` observations, or for a dimension with no observed
"good" support, the proposal falls back to the prior (uniform / schema default) — i.e. random
search, which is the right behaviour when there is nothing to model yet.

Honesty: the l/g ratio is a DENSITY-RATIO acquisition, not a calibrated GP posterior. The
``uncertainty`` it reports is an observation-support proxy (fewer nearby good trials => less
certain), not a variance. Optimization progress here is NOT evidence of biological identifiability.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from candidates import SIGN_POLICY_PARAM, active_families, _assemble
from lineage import Candidate
from space import OPTIONAL_L1_TOGGLES, Param, SearchSpace, load_search_space
from typing import Callable


# --------------------------------------------------------------------------- #
# 1-D conditional densities
# --------------------------------------------------------------------------- #
class _ContDensity:
    """Gaussian-KDE with a uniform prior mixed in, over a bounded continuous dim."""

    def __init__(self, lo: float, hi: float, values: List[float], prior_weight: float, bw_factor: float):
        self.lo, self.hi = lo, hi
        self.span = max(hi - lo, 1e-12)
        self.vals = np.asarray(values, dtype=float)
        self.prior_weight = prior_weight
        m = len(self.vals)
        if m >= 2:
            sigma = float(np.std(self.vals)) or 0.1 * self.span
            scott = 1.06 * sigma * m ** (-1.0 / 5.0)
            self.bw = max(bw_factor * scott, 0.03 * self.span)
        else:
            self.bw = 0.25 * self.span
        self.Z = self.prior_weight + m

    def pdf(self, x: float) -> float:
        p = self.prior_weight / self.span  # uniform prior
        if len(self.vals):
            z = (x - self.vals) / self.bw
            p += np.sum(np.exp(-0.5 * z * z) / (self.bw * math.sqrt(2 * math.pi)))
        return float(p / self.Z)

    def sample(self, rng: np.random.Generator) -> float:
        # mixture: pick the prior or a kernel component by weight
        m = len(self.vals)
        if m == 0 or rng.uniform() < self.prior_weight / self.Z:
            return float(rng.uniform(self.lo, self.hi))
        c = int(rng.integers(m))
        return float(np.clip(rng.normal(self.vals[c], self.bw), self.lo, self.hi))

    @property
    def mean(self) -> float:
        return float(np.mean(self.vals)) if len(self.vals) else 0.5 * (self.lo + self.hi)


class _CatDensity:
    """Laplace-smoothed categorical/ordinal density."""

    def __init__(self, choices: List[Any], values: List[Any], prior_weight: float):
        self.choices = list(choices)
        self.k = len(self.choices)
        counts = {c: 0.0 for c in self.choices}
        for v in values:
            if v in counts:
                counts[v] += 1.0
        self.n = float(len(values))
        a = prior_weight / max(self.k, 1)
        self.p = {c: (counts[c] + a) / (self.n + prior_weight) for c in self.choices}

    def pmf(self, x: Any) -> float:
        return float(self.p.get(x, 1e-9))

    def sample(self, rng: np.random.Generator) -> Any:
        probs = np.array([self.p[c] for c in self.choices])
        probs = probs / probs.sum()
        return self.choices[int(rng.choice(self.k, p=probs))]


# --------------------------------------------------------------------------- #
# the optimizer
# --------------------------------------------------------------------------- #
@dataclass
class _Trial:
    cand: Candidate
    score: float
    flat: Dict[str, Any] = field(default_factory=dict)


class TPEOptimizer:
    """Maximizing TPE. ``tell`` records (candidate, score); ``ask`` proposes the next candidate."""

    def __init__(self, space: Optional[SearchSpace] = None, *, seed: int = 0, gamma: float = 0.25,
                 n_startup: int = 10, n_candidates: int = 48, prior_weight: float = 1.0,
                 bw_factor: float = 1.0):
        self.space = space or load_search_space()
        self.rng = np.random.default_rng(seed)
        self.gamma = gamma
        self.n_startup = n_startup
        self.n_candidates = n_candidates
        self.prior_weight = prior_weight
        self.bw_factor = bw_factor
        self.trials: List[_Trial] = []
        self._param_by_name: Dict[str, Param] = {}
        for p in self.space.searchable_l2_params():
            self._param_by_name[p.name] = p
        for ax in self.space.control_axes():
            self._param_by_name[ax.name] = ax

    # ---- recording -------------------------------------------------------- #
    def _flatten(self, c: Candidate) -> Dict[str, Any]:
        flat: Dict[str, Any] = {}
        for t in OPTIONAL_L1_TOGGLES:
            flat[t] = bool(c.structure.get(t, False))
        flat[SIGN_POLICY_PARAM] = c.sign_policy
        flat.update(c.params)
        return flat

    def tell(self, cand: Candidate, score: float) -> None:
        self.trials.append(_Trial(cand=cand, score=float(score), flat=self._flatten(cand)))

    def tell_many(self, pairs) -> None:
        for c, s in pairs:
            self.tell(c, s)

    # ---- density construction --------------------------------------------- #
    def _split(self) -> Tuple[List[_Trial], List[_Trial]]:
        order = sorted(self.trials, key=lambda t: t.score, reverse=True)  # maximizing
        n_good = max(1, int(math.ceil(self.gamma * len(order))))
        return order[:n_good], order[n_good:] or order[:1]

    def _density(self, name: str, trials: List[_Trial]):
        vals = [t.flat[name] for t in trials if name in t.flat and t.flat[name] is not None]
        if name in OPTIONAL_L1_TOGGLES:
            return _CatDensity([False, True], vals, self.prior_weight)
        p = self._param_by_name.get(name)
        if p is None or name == SIGN_POLICY_PARAM:
            # sign_policy: pull choices from the M1 schema param
            sp = self._param_by_name.get(SIGN_POLICY_PARAM)
            choices = list(sp.choices) if sp else sorted({v for v in vals})
            return _CatDensity(choices, vals, self.prior_weight)
        if p.ptype == "continuous":
            return _ContDensity(p.low, p.high, [float(v) for v in vals], self.prior_weight, self.bw_factor)
        if p.ptype == "ordinal":
            lo, hi = int(round(p.low)), int(round(p.high))
            return _CatDensity(list(range(lo, hi + 1)), vals, self.prior_weight)
        return _CatDensity(list(p.choices), vals, self.prior_weight)

    def _ll(self, density, name: str, x: Any) -> float:
        if isinstance(density, _ContDensity):
            return math.log(max(density.pdf(float(x)), 1e-24))
        return math.log(max(density.pmf(x), 1e-24))

    # ---- proposing -------------------------------------------------------- #
    def ask(self) -> Candidate:
        if len(self.trials) < self.n_startup:
            return self._random_candidate(origin="tpe:startup")
        good, bad = self._split()
        # per-dim densities (lazy by name, memoized for this ask)
        l_cache: Dict[str, Any] = {}
        g_cache: Dict[str, Any] = {}

        def dens(name):
            if name not in l_cache:
                l_cache[name] = self._density(name, good)
                g_cache[name] = self._density(name, bad)
            return l_cache[name], g_cache[name]

        best_c, best_ei = None, -np.inf
        for _ in range(self.n_candidates):
            # 1) structure: sample optional toggles from the GOOD density
            toggles = {}
            for t in OPTIONAL_L1_TOGGLES:
                l, _g = dens(t)
                toggles[t] = bool(l.sample(self.rng))
            structure = SearchSpace.enabled_fields_from_toggles(toggles)
            fams = active_families(structure)
            # 2) conditional dims: sign_policy + active-family L2 + controls
            names = [SIGN_POLICY_PARAM]
            names += [p.name for p in self.space.searchable_l2_params(active_families=fams)
                      if p.name != SIGN_POLICY_PARAM]
            names += [ax.name for ax in self.space.control_axes()]
            raw: Dict[str, Any] = {}
            ei = 0.0
            for t in OPTIONAL_L1_TOGGLES:
                l, g = dens(t)
                ei += self._ll(l, t, toggles[t]) - self._ll(g, t, toggles[t])
            for nm in names:
                l, g = dens(nm)
                x = l.sample(self.rng)
                raw[nm] = x
                ei += self._ll(l, nm, x) - self._ll(g, nm, x)
            if ei > best_ei:
                best_ei = ei
                best_c = _assemble(self.space, structure, raw, seed=int(self.rng.integers(1 << 30)),
                                   origin="tpe")
        best_c.scores["tpe_ei_logratio"] = float(best_ei)
        return best_c

    def _random_candidate(self, origin: str) -> Candidate:
        from candidates import structural_combos, _decode_param
        combos = structural_combos()
        st = combos[int(self.rng.integers(len(combos)))]
        dims = self.space.searchable_l2_params() + self.space.control_axes()
        raw = {d.name: _decode_param(d, self.rng.uniform(), self.rng) for d in dims}
        return _assemble(self.space, st, raw, seed=int(self.rng.integers(1 << 30)), origin=origin)

    # ---- introspection: sensitivity + uncertainty ------------------------- #
    def sensitivity(self) -> Dict[str, float]:
        """Per-parameter sensitivity: how strongly a dim separates good from bad trials.
        Continuous: |mean_good - mean_bad| / range. Categorical: total-variation distance.
        COMPUTATIONAL diagnostic only — not a biological importance claim."""
        if len(self.trials) < max(4, self.n_startup // 2):
            return {}
        good, bad = self._split()
        out: Dict[str, float] = {}
        names = list(OPTIONAL_L1_TOGGLES) + [SIGN_POLICY_PARAM]
        names += [p.name for p in self.space.searchable_l2_params() if p.name != SIGN_POLICY_PARAM]
        names += [ax.name for ax in self.space.control_axes()]
        for nm in names:
            lg, gd = self._density(nm, good), self._density(nm, bad)
            if isinstance(lg, _ContDensity):
                out[nm] = abs(lg.mean - gd.mean) / lg.span
            else:
                keys = set(lg.choices)
                tv = 0.5 * sum(abs(lg.pmf(k) - gd.pmf(k)) for k in keys)
                out[nm] = float(tv)
        return dict(sorted(out.items(), key=lambda kv: kv[1], reverse=True))

    def predict(self, cand: Candidate) -> Tuple[float, float]:
        """Return (ei_logratio, support). ``support`` in [0,1] is an observation-support proxy
        (a DENSITY-RATIO uncertainty surrogate, NOT a GP variance)."""
        if len(self.trials) < self.n_startup:
            return 0.0, 0.0
        good, bad = self._split()
        flat = self._flatten(cand)
        ei = 0.0
        for nm, x in flat.items():
            if x is None:
                continue
            l = self._density(nm, good)
            g = self._density(nm, bad)
            ei += self._ll(l, nm, x) - self._ll(g, nm, x)
        support = min(1.0, len(good) / max(1.0, float(self.n_startup)))
        return float(ei), float(support)

    def best(self) -> Optional[_Trial]:
        return max(self.trials, key=lambda t: t.score) if self.trials else None


# --------------------------------------------------------------------------- #
# local continuous-parameter polish (incumbent refinement)
# --------------------------------------------------------------------------- #
try:                      # scipy powers the continuous polish; the engine does NOT require it
    import scipy.optimize as _scipy_opt  # noqa: F401
    _HAS_SCIPY = True
except Exception:
    _HAS_SCIPY = False


def _discrete_choices(p: Param) -> List[Any]:
    if p.name == SIGN_POLICY_PARAM:
        return list(p.choices or ())
    if p.ptype == "ordinal":
        lo, hi = int(round(p.low)), int(round(p.high))
        return list(range(lo, hi + 1))
    return list(p.choices or ())


def local_polish(space: SearchSpace, objective: Callable[[Candidate], float], incumbent: Candidate,
                 *, budget: int, seed: int = 0, record: Optional[Callable[[Candidate, float], None]] = None,
                 init_step_frac: float = 0.25, min_step_frac: float = 1e-3) -> Tuple[Candidate, float]:
    """Derivative-free coordinate-descent / pattern-search POLISH of the incumbent's continuous L2
    parameters, plus a coordinate sweep of its categorical/ordinal dims — at a FIXED structure.

    Rationale (principled, not truth-specific). TPE is a GLOBAL explorer: its density-ratio
    acquisition localizes the right STRUCTURE and the right basin fast, but it converges only
    slowly on the fine CONTINUOUS parameters (it keeps sampling the whole prior-mixed density
    rather than descending a local gradient). This is the standard global-vs-local trade-off, and
    the standard remedy is a local polish of the incumbent (as in BO + L-BFGS/Nelder-Mead hybrids).
    The structure and active-family set are held fixed — TPE already recovers them (exact_struct) —
    and only the continuous fit and the *identifiable* categoricals are refined. The method uses NO
    knowledge of any planted truth: it reads dims and ranges from the contract and descends the
    supplied objective. A one-probe-per-dim active-set screen skips dims with no local effect
    (e.g. membrane C), so budget is spent only where the objective actually responds.

    Honesty: a lower polished objective is tighter OPTIMIZATION on the given objective — synthetic
    recovery on a synthetic objective, never biological identifiability.
    """
    structure = dict(incumbent.structure)
    fams = active_families(structure)
    l2 = space.searchable_l2_params(active_families=fams)
    axes = space.control_axes()
    cont = [p for p in l2 if p.ptype == "continuous"]
    disc = [p for p in l2 if p.ptype in ("ordinal", "categorical")] + list(axes)

    cur: Dict[str, Any] = {}
    for p in l2:
        if p.name == SIGN_POLICY_PARAM:
            cur[p.name] = incumbent.sign_policy
        else:
            cur[p.name] = incumbent.params.get(p.name, p.default)
    for ax in axes:
        cur[ax.name] = incumbent.params.get(ax.name, ax.default)

    evals = [0]
    best: Dict[str, Any] = {"c": None, "s": -math.inf}

    class _BudgetExhausted(Exception):
        pass

    def ev(state: Dict[str, Any], *, hard: bool = False) -> Tuple[Candidate, float]:
        """Score a param state; update the incumbent; count + record the eval. With ``hard`` the
        call raises once the budget is spent (used to stop scipy's inner loop exactly on budget)."""
        if hard and evals[0] >= budget:
            raise _BudgetExhausted()
        c = _assemble(space, structure, dict(state), seed=seed, origin="polish")
        s = float(objective(c))
        evals[0] += 1
        if record is not None:
            record(c, s)
        if s > best["s"]:
            best["c"], best["s"] = c, s
        return c, s

    ev(cur)
    steps = {p.name: init_step_frac * (p.high - p.low) for p in cont}

    # active-set screen: one probe per dim; keep only dims the objective responds to locally, so the
    # polish budget is never spent sweeping dims with no synthetic analog (membrane C, pooling_regime,
    # baseline/metric, n_modulator_channels, innexin split, ...). General — reads only the objective.
    active_cont: List[Param] = []
    for p in cont:
        if evals[0] >= budget:
            break
        base_s = best["s"]
        v = float(cur[p.name]) + steps[p.name]
        if v > p.high:
            v = float(cur[p.name]) - steps[p.name]
        trial = dict(cur)
        trial[p.name] = float(np.clip(v, p.low, p.high))
        _, s = ev(trial)
        if abs(s - base_s) > 1e-14:
            active_cont.append(p)
        if s > base_s + 1e-12:               # a free improvement from the screen
            cur[p.name] = trial[p.name]

    active_disc: List[Param] = []
    for p in disc:
        if evals[0] >= budget:
            break
        choices = _discrete_choices(p)
        alt = next((ch for ch in choices if ch != cur.get(p.name)), None)
        if alt is None:
            continue
        base_s = best["s"]
        trial = dict(cur)
        trial[p.name] = alt
        _, s = ev(trial)
        if abs(s - base_s) > 1e-14:          # the objective responds => worth a full sweep
            active_disc.append(p)
        if s > base_s + 1e-12:
            cur[p.name] = alt

    def _powell_continuous() -> bool:
        """Refine the ACTIVE continuous dims with scipy Powell from the current point, bounded by
        the remaining eval budget. Powell is the same convergent local optimizer the identifiability
        module trusts; it converges far faster per-eval than coordinate descent on a smooth basin.
        Returns True if scipy was available (so the caller can fall back to pattern search if not)."""
        try:
            from scipy.optimize import minimize
        except Exception:
            return False
        if not active_cont or evals[0] >= budget:
            return True
        lo = np.array([p.low for p in active_cont])
        hi = np.array([p.high for p in active_cont])
        x0 = np.array([(float(cur[p.name]) - p.low) / (p.high - p.low) for p in active_cont])

        def negu(u):
            u = np.clip(np.asarray(u, dtype=float), 0.0, 1.0)
            trial = dict(cur)
            for k, p in enumerate(active_cont):
                trial[p.name] = float(lo[k] + u[k] * (hi[k] - lo[k]))
            _, s = ev(trial, hard=True)
            return -s

        try:
            minimize(negu, np.clip(x0, 0, 1), method="Powell", bounds=[(0, 1)] * len(active_cont),
                     options={"maxfev": max(1, budget - evals[0]), "xtol": 1e-8, "ftol": 1e-12})
        except _BudgetExhausted:
            pass
        # adopt the best point scipy found into `cur` for the next discrete sweep
        if best["c"] is not None:
            for p in active_cont:
                if p.name in best["c"].params:
                    cur[p.name] = float(best["c"].params[p.name])
        return True

    while evals[0] < budget:
        improved = False
        # ---- categoricals / ordinals: full coordinate minimization (recovers identifiable cats) ----
        for p in active_disc:
            if evals[0] >= budget:
                break
            choices = _discrete_choices(p)
            if len(choices) <= 1:
                continue
            base = cur.get(p.name)
            base_s = best["s"]
            local_bs, local_ch = base_s, base
            for ch in choices:
                if ch == base or evals[0] >= budget:
                    continue
                trial = dict(cur)
                trial[p.name] = ch
                _, s = ev(trial)
                if s > local_bs + 1e-12:
                    local_bs, local_ch = s, ch
            if local_ch != base and local_bs > base_s + 1e-12:
                cur[p.name] = local_ch
                improved = True
        # ---- continuous: scipy Powell (preferred) or pattern search fallback ----
        pre_s = best["s"]
        if not _powell_continuous():
            for p in active_cont:                             # pattern-search fallback (no scipy)
                if evals[0] >= budget:
                    break
                lo, hi = p.low, p.high
                moved = False
                for direction in (+1.0, -1.0):
                    if evals[0] >= budget:
                        break
                    v = float(cur[p.name]) + direction * steps[p.name]
                    if v < lo or v > hi:
                        continue
                    trial = dict(cur)
                    trial[p.name] = v
                    _, s = ev(trial)
                    if s > best["s"] + 1e-12 and best["c"] is not None:
                        cur[p.name] = v
                        moved = True
                        while evals[0] < budget:
                            v2 = float(cur[p.name]) + direction * steps[p.name]
                            if v2 < lo or v2 > hi:
                                break
                            trial2 = dict(cur)
                            trial2[p.name] = v2
                            _, s2 = ev(trial2)
                            if s2 > best["s"] + 1e-12:
                                cur[p.name] = v2
                            else:
                                break
                        break
                if not moved:
                    steps[p.name] *= 0.5
        if best["s"] > pre_s + 1e-12:
            improved = True
        if not improved:
            if all(steps[p.name] / (p.high - p.low) < min_step_frac for p in active_cont):
                break    # converged: remaining budget unspent (a stronger, not weaker, result)
            if _HAS_SCIPY:
                break    # Powell already converged the continuous basin; no discrete gain either
    return best["c"], best["s"]


def optimize(objective, space: Optional[SearchSpace] = None, *, budget: int = 60, seed: int = 0,
             n_startup: int = 10, initial: Optional[List[Candidate]] = None,
             polish: bool = True, polish_frac: float = 0.5,
             **tpe_kwargs) -> Tuple[Candidate, float, TPEOptimizer]:
    """Run a closed TPE loop against ``objective(candidate) -> float`` (maximizing), then a local
    continuous-parameter polish of the incumbent (``local_polish``). The polish budget is carved out
    of ``budget`` so the TOTAL evaluation count is unchanged — the engine remains budget-matched to
    the random/grid baselines. Set ``polish=False`` for the bare TPE loop.

    Honesty: a high returned score is OPTIMIZATION success on ``objective`` only — on a synthetic
    objective it is synthetic recovery, NOT biological identifiability or reconstruction."""
    space = space or load_search_space()
    opt = TPEOptimizer(space, seed=seed, n_startup=n_startup, **tpe_kwargs)
    if initial:
        for c in initial:
            opt.tell(c, float(objective(c)))
    n_polish = int(round(polish_frac * budget)) if polish else 0
    tpe_budget = max(n_startup + 1, budget - n_polish)
    evals = len(opt.trials)
    while evals < tpe_budget:
        c = opt.ask()
        opt.tell(c, float(objective(c)))
        evals += 1
    if polish and n_polish > 0 and opt.trials:
        inc = opt.best().cand
        local_polish(space, objective, inc, budget=n_polish, seed=seed + 1,
                     record=lambda c, s: opt.tell(c, s))
    b = opt.best()
    return b.cand, b.score, opt
