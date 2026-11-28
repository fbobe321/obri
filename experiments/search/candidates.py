"""WP-E — candidate generation.

Produces biologically-plausible candidates from the WP-D contract:

  1. SPACE-FILLING initial design — Latin-Hypercube (LHS) over the L2 continuous ranges +
     stratified draws for ordinal/categorical dims + the L1 structural combinations. LHS is
     used over Sobol because it needs no external dependency, gives good low-sample coverage,
     and the stratification is exact for the small n of a cheap screen.
  2. ALTERNATIVE-HYPOTHESIS seeds — explicit candidates pinned to the WP-D ranked interactions
     (H1 within-animal regime, H3 calcium forward model, H4 coarse class split, H2 receptor
     sign x efficacy), so the search does not have to rediscover the ICR controls by luck.
  3. ORKB-GROUNDED priors — the schema `default`s are fitted ABC posteriors / measured
     methodology (provenance MEASURED); a prior seed sits exactly there and a few
     prior-centred jittered draws concentrate early budget near the ORKB posterior.

Hard rules (enforced here, from the contract):
  * ONLY ``searchable_now`` dims are ever sampled (ABSENT dims — receptor kinetics, STP,
    plasticity rule, rectification — are skipped);
  * L3 (per-element) dims are NEVER placed on a candidate here (they are gated — see refine.py);
  * every candidate reduces to ModuleConfig enabled_fields, and the baseline candidate reduces
    to ``ModuleConfig.baseline()`` exactly;
  * the conditional space is respected: a family's L2 dims appear only when its L1 flag is ON.
"""
from __future__ import annotations

import itertools
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from lineage import Candidate
from space import OPTIONAL_L1_TOGGLES, Param, SearchSpace, load_search_space

SIGN_POLICY_PARAM = "sign_policy"  # the M1 categorical that reduces to ModuleConfig.sign_policy


# --------------------------------------------------------------------------- #
# conditional structure: which families are active under an L1 toggle choice
# --------------------------------------------------------------------------- #
def active_families(structure: Dict[str, bool]) -> List[str]:
    """Families whose L2 dims are exposed under this L1 structure. M1/M3/M4 ride the always-on
    leak+chemical core; M6/M2/M5 are conditional on their toggle."""
    fams = ["M1", "M3", "M4"]  # always active (chemical/leak baseline)
    if structure.get("gap_junction", True):
        fams.append("M6")
    if structure.get("extrasynaptic", False):
        fams.append("M2")
    if structure.get("adaptive_state", False):
        fams.append("M5")
    return sorted(fams)


def structural_combos() -> List[Dict[str, bool]]:
    """Enumerate the L1 structural combinations the search covers: all 2^3 on/off settings of the
    optional toggles (gap_junction, extrasynaptic, adaptive_state). leak/chemical always ON;
    receptor_kinetics RESERVED (never flipped). baseline() is one point in this set."""
    combos = []
    for bits in itertools.product((False, True), repeat=len(OPTIONAL_L1_TOGGLES)):
        structure = SearchSpace.enabled_fields_from_toggles(dict(zip(OPTIONAL_L1_TOGGLES, bits)))
        combos.append(structure)
    return combos


# --------------------------------------------------------------------------- #
# low-level sampling
# --------------------------------------------------------------------------- #
def _lhs_unit(n: int, d: int, rng: np.random.Generator) -> np.ndarray:
    """Latin-Hypercube samples in the unit cube, shape (n, d)."""
    if d == 0:
        return np.zeros((n, 0))
    out = np.empty((n, d))
    cut = np.linspace(0.0, 1.0, n + 1)
    for j in range(d):
        u = rng.uniform(size=n)
        pts = cut[:n] + u * (cut[1:] - cut[:n])
        rng.shuffle(pts)
        out[:, j] = pts
    return out


def _decode_param(p: Param, unit: float, rng: np.random.Generator) -> Any:
    """Map a unit-cube coordinate (or a fresh draw) to a value in the param's domain."""
    if p.ptype == "continuous":
        return float(p.low + unit * (p.high - p.low))
    if p.ptype == "ordinal":
        lo, hi = int(round(p.low)), int(round(p.high))
        k = hi - lo + 1
        idx = min(k - 1, int(unit * k))
        return lo + idx
    if p.ptype == "categorical":
        choices = p.choices
        idx = min(len(choices) - 1, int(unit * len(choices)))
        return choices[idx]
    raise ValueError(f"unknown ptype {p.ptype}")


# --------------------------------------------------------------------------- #
# candidate assembly
# --------------------------------------------------------------------------- #
def _assemble(space: SearchSpace, structure: Dict[str, bool], raw_values: Dict[str, Any],
              *, seed: int, origin: str) -> Candidate:
    """Filter a full value dict down to the active families + controls, split out sign_policy,
    and build the lineage-stamped Candidate."""
    fams = active_families(structure)
    params: Dict[str, Any] = {}
    sign_policy = None
    for p in space.searchable_l2_params(active_families=fams):
        if p.name == SIGN_POLICY_PARAM:
            sign_policy = raw_values.get(p.name, p.default)
            continue
        if p.name in raw_values:
            params[p.name] = raw_values[p.name]
    for ax in space.control_axes():
        if ax.name in raw_values:
            params[ax.name] = raw_values[ax.name]
    return Candidate(structure=dict(structure), sign_policy=sign_policy, params=params,
                     active_families=fams, seed=seed, origin=origin)


def _prior_values(space: SearchSpace) -> Dict[str, Any]:
    """ORKB-grounded prior = every searchable dim at its schema default (fitted posterior /
    measured methodology)."""
    vals: Dict[str, Any] = {}
    for p in space.searchable_l2_params():
        vals[p.name] = p.default
    for ax in space.control_axes():
        vals[ax.name] = ax.default
    return vals


# --------------------------------------------------------------------------- #
# alternative-hypothesis seeds (tied to WP-D ranked interactions)
# --------------------------------------------------------------------------- #
def alternative_hypothesis_seeds(space: SearchSpace, seed: int = 0) -> List[Candidate]:
    base = _prior_values(space)
    seeds: List[Candidate] = []
    baseline = space.baseline_fields()

    def mk(name: str, overrides: Dict[str, Any], structure: Optional[Dict[str, bool]] = None):
        vals = dict(base)
        vals.update(overrides)
        seeds.append(_assemble(space, structure or baseline, vals, seed=seed, origin=f"seed:{name}"))

    # H1 (rank 1): M4 x eval-REGIME — the decisive ICR fork. within-animal pooling.
    mk("H1_within_animal", {"pooling_regime": "within-animal(leave-one-stimulated-identity-out)"})
    # H3 (rank 2): calcium forward model x ALL.
    mk("H3_calcium_forward", {"observation_model": "calibrated-GCaMP-forward-model"})
    # H4 (rank 3): M3 coarse cell-class split x M4 conductance scales.
    mk("H4_coarse_class", {"cell_class_split": "coarse(B-type/D-type/command/regenerative-minority)"})
    # H2 (rank 4): M1 receptor sign x M4 efficacy.
    mk("H2_receptor_sign", {"sign_policy": "ReceptorGroundedSign(CeNGENxFenyves)"})
    # ICR baseline/metric control: stimulus-only reference endpoint.
    mk("ICR_stimulus_only", {"baseline/metric": "stimulus-only(0.1291)"})
    return seeds


# --------------------------------------------------------------------------- #
# the public generators
# --------------------------------------------------------------------------- #
def generate_initial(space: Optional[SearchSpace] = None, n: int = 32, seed: int = 0,
                     include_seeds: bool = True, include_prior: bool = True,
                     prior_jitter: int = 4) -> List[Candidate]:
    """Build the initial candidate pool: ORKB prior seed (+jitter), alt-hypothesis seeds, then
    LHS space-filling over the L1 structural combos x the maximal L2 cube."""
    if space is None:
        space = load_search_space()
    rng = np.random.default_rng(seed)
    out: List[Candidate] = []
    baseline = space.baseline_fields()

    # --- ORKB-grounded prior seed + prior-centred jitter --- #
    if include_prior:
        out.append(_assemble(space, baseline, _prior_values(space), seed=seed, origin="seed:orkb_prior"))
        for _ in range(prior_jitter):
            vals = dict(_prior_values(space))
            for p in space.searchable_l2_params(active_families=active_families(baseline)):
                if p.ptype == "continuous":
                    span = p.high - p.low
                    v = float(vals[p.name]) if vals[p.name] is not None else 0.5 * (p.low + p.high)
                    v = v + rng.normal(0.0, 0.10 * span)
                    vals[p.name] = float(np.clip(v, p.low, p.high))
            out.append(_assemble(space, baseline, vals, seed=seed, origin="seed:orkb_prior_jitter"))

    # --- explicit alternative-hypothesis seeds --- #
    if include_seeds:
        out.extend(alternative_hypothesis_seeds(space, seed=seed))

    # --- LHS space-filling over the maximal cube, cycling L1 structures --- #
    n_fill = max(0, n - len(out))
    if n_fill > 0:
        all_params = space.searchable_l2_params()              # maximal (all families active)
        axes = space.control_axes()
        dims = all_params + axes
        unit = _lhs_unit(n_fill, len(dims), rng)
        combos = structural_combos()
        for i in range(n_fill):
            structure = combos[i % len(combos)]
            raw = {dims[j].name: _decode_param(dims[j], unit[i, j], rng) for j in range(len(dims))}
            out.append(_assemble(space, structure, raw, seed=seed, origin="lhs"))
    return out


def sample_random(space: Optional[SearchSpace] = None, n: int = 1, seed: int = 0,
                  structure: Optional[Dict[str, bool]] = None) -> List[Candidate]:
    """Uniform-random candidates (the BO fallback + the benchmark control baseline)."""
    if space is None:
        space = load_search_space()
    rng = np.random.default_rng(seed)
    combos = structural_combos()
    out: List[Candidate] = []
    dims = space.searchable_l2_params() + space.control_axes()
    for i in range(n):
        st = structure if structure is not None else combos[rng.integers(len(combos))]
        raw = {d.name: _decode_param(d, rng.uniform(), rng) for d in dims}
        out.append(_assemble(space, st, raw, seed=seed, origin="random"))
    return out
