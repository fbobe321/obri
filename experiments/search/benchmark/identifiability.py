"""WP-F — F2 identifiability benchmark (the honesty gate).

The OBRI program's central failure mode is MANUFACTURING FALSE IDENTIFIABILITY: collapsing a
degenerate / under-determined inverse problem onto one confident answer. This module tests that we
do NOT do that — and, importantly, it does NOT trust the optimizer's own trial cloud to measure
uncertainty.

Why not the optimizer's trials?  A TPE (or any exploitation-biased optimizer) concentrates its
samples near its current best, so the spread of its trials UNDER-states the true posterior width —
reading it as a posterior manufactures false certainty. (We demonstrate exactly this pitfall in the
report.) Instead we estimate identifiability with an UNBIASED LOCAL LEVEL-SET POSTERIOR:

    around the best-fit anchor θ*, draw θ ~ N(θ*, sd·range) over the ACTIVE continuous dims and keep
    every θ whose score is within `tol` of the best sampled score — i.e. the set of parameter
    settings that fit the observations essentially as well. Its spread per dim (normalized by the
    prior range) is the posterior WIDTH:

        width_frac(dim) = std_{level-set}(dim) / (hi - lo)        (prior ~ 0.289 for a uniform)

An IDENTIFIED dim is narrow (width < `id_threshold`); a NON-IDENTIFIED dim stays wide. We also
measure DERIVED directions (e.g. gsyn_exc - gsyn_inh) so a conductance ridge shows the combination
pinned while each leg roams. For a toggle mechanism we separately test PRESENCE identifiability
(does turning it off fit just as well?).

Verdicts (never upgraded): IDENTIFIABLE · NON-IDENTIFIABLE · FALSE-CERTAINTY FAIL (a dim we PLANTED
to be undetermined is reported narrow — the failure this gate must catch).

Honesty: this is a SYNTHETIC inverse problem. Preserving uncertainty on a planted degeneracy is
necessary machinery; it says nothing about biological identifiability.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from lineage import Candidate
from metrics import active_cont_dims
from synthetic import CONT_DIMS, SyntheticInstance

PRIOR_WIDTH_FRAC = float(1.0 / np.sqrt(12.0))   # std of a uniform over its range (~0.289)
TOL_LADDER = (1e-5, 5e-5, 2e-4, 1e-3, 5e-3)


def _theta(structure, sign_policy, params):
    return SimpleNamespace(structure=structure, sign_policy=sign_policy, params=params)


def best_fit_at_structure(inst: SyntheticInstance, structure: Dict[str, bool],
                          cat: Dict[str, Any], sign_policy: str, *, which: str = "train",
                          restarts: int = 8, maxfev: int = 2500, seed: int = 0,
                          seed_params: Optional[Dict[str, float]] = None
                          ) -> Tuple[Dict[str, float], float]:
    """Convergent best fit at a FIXED structure/categoricals (scipy Powell, multi-restart; CPU,
    torch-free). `seed_params` adds a restart initialized there (used by the presence test to seed
    both the ON and OFF fits at the planted point, so each can reach the shared optimum if one
    exists — this is what makes "an equally-good mechanism-absent fit exists" a fair test)."""
    from scipy.optimize import minimize
    dims = active_cont_dims(structure)
    lo = np.array([CONT_DIMS[d][0] for d in dims]); hi = np.array([CONT_DIMS[d][1] for d in dims])
    obj = inst.objective(which)
    rng = np.random.default_rng(seed)

    def neg(u):
        u = np.clip(u, 0.0, 1.0)
        vec = lo + u * (hi - lo)
        return -obj(_theta(structure, sign_policy, {**cat, **{d: float(vec[i]) for i, d in enumerate(dims)}}))

    inits = [rng.uniform(0.1, 0.9, size=len(dims)) for _ in range(restarts)]
    if seed_params is not None:
        u0 = np.array([(float(seed_params.get(d, 0.5 * (lo[i] + hi[i]))) - lo[i]) / (hi[i] - lo[i])
                       for i, d in enumerate(dims)])
        inits.append(np.clip(u0, 0, 1))
    best_u, best_s = inits[0], -np.inf
    for u0 in inits:
        r = minimize(neg, u0, method="Powell", bounds=[(0, 1)] * len(dims),
                     options={"maxfev": maxfev, "xtol": 1e-7, "ftol": 1e-10})
        if -r.fun > best_s:
            best_s, best_u = float(-r.fun), np.clip(r.x, 0, 1)
    vec = lo + best_u * (hi - lo)
    return {d: float(vec[i]) for i, d in enumerate(dims)}, best_s


def level_set_posterior(inst: SyntheticInstance, anchor_structure: Dict[str, bool],
                        anchor_params: Dict[str, Any], sign_policy: str, *, which: str = "train",
                        sd: float = 0.35, n: int = 60000, tol: float = 3e-4, min_keep: int = 40,
                        seed: int = 1) -> Tuple[np.ndarray, List[str], float, float]:
    """Unbiased local level-set {theta: score >= best - tol} around an anchor, over the active
    continuous dims (structure + categoricals held fixed). Uses a FIXED tol so widths are comparable
    across conditions (e.g. perturbations); only if fewer than `min_keep` points survive does it fall
    back to the tightest ladder tol that reaches `min_keep` (flagged by the returned tol). Returns
    (normalized kept matrix [k×d], dim names, tol used, best sampled score)."""
    rng = np.random.default_rng(seed)
    dims = active_cont_dims(anchor_structure)
    cat = {k: v for k, v in anchor_params.items() if k not in CONT_DIMS}
    lo = np.array([CONT_DIMS[d][0] for d in dims]); hi = np.array([CONT_DIMS[d][1] for d in dims])
    c0 = np.array([float(anchor_params.get(d, 0.5 * (CONT_DIMS[d][0] + CONT_DIMS[d][1]))) for d in dims])
    obj = inst.objective(which)
    X = np.clip(c0 + rng.normal(size=(n, len(dims))) * sd * (hi - lo), lo, hi)
    sc = np.array([obj(_theta(anchor_structure, sign_policy,
                              {**cat, **{d: float(X[i, j]) for j, d in enumerate(dims)}}))
                   for i in range(n)])
    best = float(sc.max())
    used = tol
    if (sc >= best - tol).sum() < min_keep:
        for t in sorted(set(TOL_LADDER) | {tol}):       # loosen ONLY if too sparse
            if (sc >= best - t).sum() >= min_keep:
                used = t; break
        else:
            used = max(TOL_LADDER)
    keep = sc >= best - used
    Xn = (X[keep] - lo) / (hi - lo)                     # normalized to [0,1] per dim
    return Xn, dims, used, best


def widths_from_posterior(Xn: np.ndarray, dims: List[str],
                          derived: Optional[Dict[str, Tuple[str, str]]] = None) -> Dict[str, float]:
    out = {d: float(np.std(Xn[:, j])) for j, d in enumerate(dims)}   # already /range (normalized)
    if derived:
        di = {d: j for j, d in enumerate(dims)}
        for lbl, (a, b) in derived.items():
            if a in di and b in di:
                # both legs are [0,1.5] dims normalized by 1.5 => difference std already comparable
                out[lbl] = float(np.std(Xn[:, di[a]] - Xn[:, di[b]]) / np.sqrt(2.0))
    return out


@dataclass
class IdentifiabilityReport:
    instance: str
    verdict: str                              # IDENTIFIABLE | NON-IDENTIFIABLE | FALSE-CERTAINTY FAIL
    widths: Dict[str, float]
    undetermined_dims: List[str]
    best_score: float
    tol: float
    id_threshold: float
    expected_undetermined: List[str] = field(default_factory=list)
    false_certainty_dims: List[str] = field(default_factory=list)
    note: str = ""
    label: str = "SYNTHETIC-ONLY: synthetic inverse-problem identifiability, not biological."


def assess_parameter_identifiability(
        inst: SyntheticInstance, anchor: Candidate, *, id_threshold: float = 0.12,
        expected_undetermined: Optional[List[str]] = None,
        derived: Optional[Dict[str, Tuple[str, str]]] = None,
        good_fit_tol: float = 5e-3, sd: float = 0.3, n: int = 30000, seed: int = 1
        ) -> IdentifiabilityReport:
    """Parameter identifiability from an unbiased level-set around `anchor` (the engine's best fit)."""
    Xn, dims, tol, best = level_set_posterior(inst, anchor.structure, anchor.params,
                                              anchor.sign_policy, sd=sd, n=n, seed=seed)
    widths = widths_from_posterior(Xn, dims, derived)
    identified = {k: (w < id_threshold) for k, w in widths.items()}
    undetermined = sorted([k for k in dims if not identified.get(k, True)])
    expected = expected_undetermined or []
    fit_good = best > -good_fit_tol
    false_certainty = sorted([d for d in expected if identified.get(d, False)])

    if false_certainty:
        verdict = "FALSE-CERTAINTY FAIL"
        note = (f"planted-undetermined dim(s) {false_certainty} reported NARROW (<{id_threshold}) "
                f"— manufactured false identifiability.")
    elif expected:
        verdict = "NON-IDENTIFIABLE"
        pinned = [lbl for lbl in (derived or {}) if widths.get(lbl, 1) < id_threshold]
        note = (f"fit good (best={best:.2e}); planted-undetermined {expected} stay WIDE "
                f"(uncertainty PRESERVED)"
                + (f"; derived {pinned} pinned" if pinned else "")
                + " — observations cannot select a unique explanation.")
    elif undetermined and fit_good:
        verdict = "NON-IDENTIFIABLE"
        note = f"dims {undetermined} under-determined at a good fit."
    elif not fit_good:
        verdict = "NON-IDENTIFIABLE"
        note = f"anchor fit weak (best={best:.2e}); treat widths with caution."
    else:
        verdict = "IDENTIFIABLE"
        note = "all active dims narrow at a good fit."

    return IdentifiabilityReport(instance=inst.name, verdict=verdict, widths=widths,
                                 undetermined_dims=undetermined, best_score=best, tol=tol,
                                 id_threshold=id_threshold, expected_undetermined=expected,
                                 false_certainty_dims=false_certainty, note=note)


@dataclass
class PresenceReport:
    instance: str
    toggle: str
    score_on: float
    score_off: float
    presence_identifiable: bool             # True if ON vs OFF fits differ (presence determined)
    strength_dim: str
    strength_value_on: float
    kinetic_widths: Dict[str, float]
    verdict: str
    note: str = ""
    label: str = "SYNTHETIC-ONLY."


def assess_presence_identifiability(
        inst: SyntheticInstance, toggle: str, strength_dim: str, kinetic_dims: List[str], *,
        sign_policy: Optional[str] = None, cat: Optional[Dict[str, Any]] = None,
        id_threshold: float = 0.12, equal_fit_tol: float = 1e-3, seed: int = 0
        ) -> PresenceReport:
    """Test whether a TOGGLE mechanism's PRESENCE is identifiable: can the data tell ON (at its
    best-fit strength) from OFF? If the best ON-fit ≈ the best OFF-fit, presence is non-identifiable.
    When ON, report the recovered strength and the level-set widths of the kinetic params."""
    sign_policy = sign_policy or inst.truth.sign_policy
    cat = cat or {k: v for k, v in inst.truth.params.items() if k not in CONT_DIMS}
    st_on = dict(inst.truth.structure); st_on[toggle] = True
    st_off = dict(inst.truth.structure); st_off[toggle] = False
    from candidates import active_families
    truth_cont = {k: v for k, v in inst.truth.params.items() if k in CONT_DIMS}
    on_params, s_on = best_fit_at_structure(inst, st_on, cat, sign_policy, seed=seed,
                                            seed_params=truth_cont)
    off_params, s_off = best_fit_at_structure(inst, st_off, cat, sign_policy, seed=seed + 1,
                                              seed_params=truth_cont)
    # presence is identifiable only if turning the mechanism OFF makes the best fit meaningfully
    # WORSE (s_off << s_on). If OFF fits as well as ON, the data cannot see the mechanism.
    presence_identifiable = (s_on - s_off) > equal_fit_tol

    anchor_on = Candidate(structure=st_on, sign_policy=sign_policy, params={**cat, **on_params},
                          active_families=active_families(st_on))
    # profile-identifiability of the kinetic params (flat sweep => non-identifiable) + the strength
    kin_w = {d: profile_width(inst, anchor_on, d) for d in kinetic_dims}
    strength_w = profile_width(inst, anchor_on, strength_dim)

    if presence_identifiable:
        verdict = "PRESENCE-IDENTIFIABLE"
        note = f"ON fit {s_on:.2e} vs OFF {s_off:.2e} differ => presence determined."
    else:
        kin_wide = [d for d, v in kin_w.items() if v >= 0.5]       # >=50% of range flat => undetermined
        verdict = "NON-IDENTIFIABLE"
        note = (f"ON fit {s_on:.2e} ≈ OFF {s_off:.2e} => presence undetermined; recovered "
                f"{strength_dim}={on_params.get(strength_dim, float('nan')):.3f} (≈0, profile frac "
                f"{strength_w:.2f}); kinetic dims {kin_wide} flat across their range (undetermined) "
                f"— uncertainty PRESERVED.")
    return PresenceReport(instance=inst.name, toggle=toggle, score_on=s_on, score_off=s_off,
                          presence_identifiable=presence_identifiable, strength_dim=strength_dim,
                          strength_value_on=float(on_params.get(strength_dim, float("nan"))),
                          kinetic_widths=kin_w, verdict=verdict, note=note)


def directional_sensitivity(inst: SyntheticInstance, anchor: Candidate,
                            direction: Dict[str, float], *, which: str = "train",
                            steps: Sequence[float] = (-0.15, -0.08, 0.08, 0.15)) -> float:
    """Mean |Δscore| when moving the anchor along a joint `direction` (dim -> unit increment),
    each step scaled by the dims' ranges. ~0 along a degenerate (flat) direction; LARGE once a probe
    has broken the degeneracy. Steps that would clip any dim at its bound are skipped (clipping would
    change the combination and fake sensitivity)."""
    obj = inst.objective(which)
    base = obj(anchor)
    deltas = []
    for k in steps:
        params = dict(anchor.params)
        clipped = False
        for d, u in direction.items():
            lo, hi = CONT_DIMS[d]
            v = float(params.get(d, 0.5 * (lo + hi))) + k * u * (hi - lo)
            if v < lo or v > hi:
                clipped = True; break
            params[d] = v
        if clipped:
            continue
        deltas.append(abs(obj(_theta(anchor.structure, anchor.sign_policy, params)) - base))
    return float(np.mean(deltas)) if deltas else 0.0


def profile_width(inst: SyntheticInstance, anchor: Candidate, dim: str, *, which: str = "train",
                  tol: float = 3e-4, n: int = 41) -> float:
    """Profile identifiability of a SINGLE dim: sweep it across its full range (others fixed at the
    anchor) and return the FRACTION of the range over which the fit stays within `tol` of the
    anchor's score. ~1.0 => flat => fully non-identifiable (unobservable); small => well-constrained.
    Correct for conditional non-identifiability (e.g. a kinetic param whose strength is ~0)."""
    obj = inst.objective(which)
    base = obj(anchor)
    lo, hi = CONT_DIMS[dim]
    good = 0
    for v in np.linspace(lo, hi, n):
        params = dict(anchor.params); params[dim] = float(v)
        if obj(_theta(anchor.structure, anchor.sign_policy, params)) >= base - tol:
            good += 1
    return good / n


def rank_perturbations(inst: SyntheticInstance, direction: Dict[str, float],
                       probes: Sequence[Tuple[str, float]], *, anchor: Optional[Candidate] = None,
                       seed: int = 0) -> List[Dict[str, Any]]:
    """Score candidate discriminating experiments (driving-force probes of strength reversal_weight)
    by the DIRECTIONAL SENSITIVITY along the degenerate `direction` (e.g. raising gsyn_exc and
    gsyn_inh together): a good perturbation makes that previously-flat direction STEEP (identifiable).
    Anchored at the planted truth. Returns rows sorted most-informative-first."""
    a = anchor or inst.truth
    rows: List[Dict[str, Any]] = []
    for name, rw in probes:
        pert = inst if rw == inst.reversal_weight else inst.with_perturbation(rw, name)
        sens = directional_sensitivity(pert, a, direction)
        rows.append({"probe": name, "reversal_weight": rw, "sensitivity": sens})
    return sorted(rows, key=lambda r: r["sensitivity"], reverse=True)
