"""WP-E — the search-space CONTRACT consumer.

Parses `experiments/search/search_space.json` (WP-D) into a typed, in-memory representation
the rest of the engine searches over. This is the single place that enforces the WP-D rules:

  * only dimensions flagged ``searchable_now: true`` are ever exposed to the optimizer
    (ABSENT / un-ranged dims — receptor kinetics, STP, plasticity rule, rectification — are
    NOT sampled);
  * only families with ``scope == "initial"`` are in the initial search;
  * the L1 -> L2 -> L3 staging rule is encoded (``StagingRule``): L3 stays LOCKED until the
    identifiability + predictive-value + per-element-constraint gates all pass; the engine
    asks this object whether L3 is unlocked — it never samples L3 by bypassing it.

Nothing here imports torch. The reduction to the modular ``ModuleConfig`` is expressed as the
plain ``enabled_fields`` dict (6 keys), which equals ``ModuleConfig.baseline().enabled_fields()``
for the baseline candidate (the reproduction gate). ``to_module_config`` lazily imports the
modular layer only if a caller actually needs a live simulator object (torch required then).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

# --------------------------------------------------------------------------- #
# The modular-layer binding (expressed WITHOUT importing torch).
# These mirror experiments/EXP-WORM/modular/contracts.py::ModuleConfig exactly.
# --------------------------------------------------------------------------- #
#: ModuleConfig.baseline().enabled_fields() — the reproduction gate. Kept as a literal so the
#: engine (and its tests) run with no torch; the live cross-check against the real dataclass is
#: in test_search_engine.py and only runs where torch is importable.
BASELINE_ENABLED_FIELDS: Dict[str, bool] = {
    "leak": True,
    "chemical": True,
    "gap_junction": True,
    "receptor_kinetics": False,
    "extrasynaptic": False,
    "adaptive_state": False,
}

#: Which ModuleConfig L1 flag each family toggles. ``None`` => the family lives on
#: always-on baseline flags (leak/chemical) and is not an independent L1 toggle.
FAMILY_TO_L1_FLAG: Dict[str, Optional[str]] = {
    "M1": None,              # sign carried on `chemical`; its toggle is the sign_policy categorical
    "M2": "extrasynaptic",
    "M3": None,              # leak+chemical baseline
    "M4": None,              # chemical weights
    "M5": "adaptive_state",
    "M6": "gap_junction",
}

#: Optional L1 toggles the STRUCTURE search may flip. receptor_kinetics is deliberately absent:
#: it is RESERVED (enabling it raises in the modular layer — it belongs to the frozen GPU
#: experiment), so the engine never samples it. (WP-D §4; contracts.ModuleConfig.worm_model.)
OPTIONAL_L1_TOGGLES: Tuple[str, ...] = ("gap_junction", "extrasynaptic", "adaptive_state")


# --------------------------------------------------------------------------- #
# Parameter / family / axis records
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Param:
    """One L2 dimension (or an axis choice). Carries its provenance so outputs can be labelled."""

    name: str
    family: str
    ptype: str                      # "continuous" | "ordinal" | "categorical"
    searchable_now: bool
    provenance: str
    low: Optional[float] = None
    high: Optional[float] = None
    choices: Optional[Tuple[Any, ...]] = None
    default: Any = None

    @property
    def is_absent(self) -> bool:
        """True for ABSENT/un-ranged dims (no module yet) — never sampled."""
        if not self.searchable_now:
            return True
        if self.ptype in ("continuous", "ordinal"):
            return self.low is None or self.high is None
        return not self.choices


@dataclass(frozen=True)
class L3Entry:
    name: str
    family: str
    dim: Any
    provenance: str
    gate: str                       # free-text gate description from the schema
    worm_blocked: bool              # True when a MEASURED per-element constraint is unavailable


@dataclass
class Family:
    id: str
    name: str
    scope: str                      # "initial" | "OUT-OF-INITIAL-SCOPE (recorded)"
    l1_flag: Optional[str]
    l2_params: List[Param] = field(default_factory=list)
    l3_gated: List[L3Entry] = field(default_factory=list)

    @property
    def in_initial_scope(self) -> bool:
        return self.scope == "initial" or self.scope.startswith("initial")

    def searchable_l2(self) -> List[Param]:
        return [p for p in self.l2_params if p.searchable_now and not p.is_absent]


@dataclass(frozen=True)
class Interaction:
    rank: int
    label: str
    itype: str
    source: str
    why: str


# --------------------------------------------------------------------------- #
# Staging rule (encoded, not bypassable)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class GateEvidence:
    """The evidence a family must present to unlock L3. Supplied by WP-F gates, NOT by the
    optimizer — the engine cannot fabricate these. All default False => L3 stays LOCKED."""

    identifiable_heldout: bool = False       # WP-F gate F2
    predictive_value_vs_control: bool = False  # WP-F gate F3
    # (c) is read from the schema per-family (a MEASURED/INFERRED per-element constraint exists);
    # worm_blocked families (e.g. M4 per-edge efficacy) can NEVER satisfy it on worm data.


class StagingRule:
    """L1 -> L2 -> L3 promotion logic from search_space.json::staging_rule.

    The optimizer asks ``l3_unlocked(family, evidence)`` before it is *ever* allowed to expose
    an L3 dimension. With no evidence (the default), every L3 dimension is LOCKED. This is the
    structural prevention of premature per-synapse search (WP-D §3)."""

    def __init__(self, raw: Dict[str, Any]):
        self.binding_rule: str = raw.get("binding_rule", "")
        self.why: str = raw.get("why", "")
        self.icr_before_mmb: str = raw.get("icr_before_mmb", "")
        self._gates: Dict[str, str] = raw.get("promotion_gates", {})

    def l1_to_l2_ok(self, family: Family) -> bool:
        # "satisfied by construction": a family may be searched at L2 once active + baseline-reducible.
        return family.in_initial_scope

    def l3_unlocked(self, family: Family, l3: L3Entry, evidence: GateEvidence) -> bool:
        """(a) identifiable AND (b) predictive value AND (c) per-element constraint exists
        (and is not worm-blocked). ICR controls are logically prior (enforced by WP-F ordering)."""
        if l3.worm_blocked:
            return False  # e.g. M4 per-edge efficacy — worm-data-blocked, stays LOCKED
        return bool(evidence.identifiable_heldout and evidence.predictive_value_vs_control)


# --------------------------------------------------------------------------- #
# The parsed space
# --------------------------------------------------------------------------- #
def _worm_blocked(l3_raw: Dict[str, Any]) -> bool:
    prov = (l3_raw.get("range_provenance", "") + " " + l3_raw.get("gate", "")).lower()
    return (
        "worm-blocked" in prov
        or "worm-data-blocked" in prov
        or "worm data-blocked" in prov
        or "absent" in prov
        or "locked" in prov
    )


class SearchSpace:
    """In-memory view of search_space.json. The engine searches over *this*, never the raw json."""

    def __init__(self, raw: Dict[str, Any], path: Optional[str] = None):
        self.raw = raw
        self.path = path
        self.schema = raw.get("schema")
        self.families: Dict[str, Family] = {}
        for fraw in raw.get("families", []):
            fam = self._parse_family(fraw)
            self.families[fam.id] = fam
        self.staging = StagingRule(raw.get("staging_rule", {}))
        self.controls = self._parse_controls(raw.get("controls_and_regime_axes", {}))
        self.interactions = [
            Interaction(
                rank=i.get("rank", 0),
                label=i.get("interaction", ""),
                itype=i.get("type", ""),
                source=i.get("source", ""),
                why=i.get("why", ""),
            )
            for i in raw.get("top_interactions_to_search", [])
        ]

    # ---- parsing ---------------------------------------------------------- #
    @staticmethod
    def _parse_param(fam_id: str, praw: Dict[str, Any]) -> Param:
        rng = praw.get("range")
        low = high = None
        if isinstance(rng, (list, tuple)) and len(rng) == 2 and rng[0] is not None:
            low, high = float(rng[0]), float(rng[1])
        choices = praw.get("choices")
        return Param(
            name=praw["name"],
            family=fam_id,
            ptype=praw.get("type", "continuous"),
            searchable_now=bool(praw.get("searchable_now", False)),
            provenance=praw.get("range_provenance", ""),
            low=low,
            high=high,
            choices=tuple(choices) if choices else None,
            default=praw.get("default"),
        )

    def _parse_family(self, fraw: Dict[str, Any]) -> Family:
        fam_id = fraw["id"]
        l2 = [self._parse_param(fam_id, p) for p in fraw.get("L2_params", [])]
        l3 = [
            L3Entry(
                name=l.get("name", ""),
                family=fam_id,
                dim=l.get("dim"),
                provenance=l.get("range_provenance", ""),
                gate=l.get("gate", ""),
                worm_blocked=_worm_blocked(l),
            )
            for l in fraw.get("L3_gated", [])
        ]
        return Family(
            id=fam_id,
            name=fraw.get("name", fam_id),
            scope=fraw.get("scope", ""),
            l1_flag=FAMILY_TO_L1_FLAG.get(fam_id),
            l2_params=l2,
            l3_gated=l3,
        )

    @staticmethod
    def _parse_controls(craw: Dict[str, Any]) -> List[Param]:
        out: List[Param] = []
        for ax in craw.get("axes", []):
            choices = ax.get("choices")
            if not choices:
                continue  # e.g. leakage_guard (a required method control, not a searchable axis)
            out.append(
                Param(
                    name=ax["name"],
                    family="CONTROL",
                    ptype="categorical",
                    searchable_now=True,
                    provenance=ax.get("provenance", ""),
                    choices=tuple(choices),
                    default=choices[0],
                )
            )
        return out

    # ---- the searchable surface the optimizer is allowed to see ----------- #
    def initial_families(self) -> List[Family]:
        return [f for f in self.families.values() if f.in_initial_scope and f.id in FAMILY_TO_L1_FLAG]

    def searchable_l2_params(self, active_families: Optional[List[str]] = None) -> List[Param]:
        """All ``searchable_now`` L2 dims of the initial families (optionally filtered to the
        active L1 families of a candidate — conditional/hierarchical space)."""
        params: List[Param] = []
        for fam in self.initial_families():
            if active_families is not None and fam.id not in active_families:
                continue
            params.extend(fam.searchable_l2())
        return params

    def control_axes(self) -> List[Param]:
        return list(self.controls)

    def l3_params(self) -> List[L3Entry]:
        out: List[L3Entry] = []
        for fam in self.families.values():
            out.extend(fam.l3_gated)
        return out

    def optional_l1_toggles(self) -> Tuple[str, ...]:
        return OPTIONAL_L1_TOGGLES

    # ---- the ModuleConfig reduction (torch-free) -------------------------- #
    @staticmethod
    def baseline_fields() -> Dict[str, bool]:
        return dict(BASELINE_ENABLED_FIELDS)

    @staticmethod
    def enabled_fields_from_toggles(active_toggles: Dict[str, bool]) -> Dict[str, bool]:
        """Reduce an L1 toggle choice to the ModuleConfig enabled_fields dict. leak/chemical are
        always ON; receptor_kinetics is always OFF (RESERVED). Only the optional toggles move."""
        fields = dict(BASELINE_ENABLED_FIELDS)
        for name in OPTIONAL_L1_TOGGLES:
            if name in active_toggles:
                fields[name] = bool(active_toggles[name])
        fields["receptor_kinetics"] = False  # reserved — never enabled by the search
        fields["leak"] = True
        fields["chemical"] = True
        return fields


def load_search_space(path: Optional[str] = None) -> SearchSpace:
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "search_space.json")
    with open(path, "r") as fh:
        raw = json.load(fh)
    return SearchSpace(raw, path=path)
