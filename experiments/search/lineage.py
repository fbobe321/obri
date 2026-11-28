"""WP-E — reproducible candidate lineage.

Every candidate carries:
  * a CONTENT-HASH id (sha256 over its defining content: the L1 structure reduction, the
    sign policy, the L2 params, and any unlocked L3 block) — content-addressed, so two runs
    that reach the same point get the same id (dedup-friendly for the WP-G distributed state);
  * its PARENT lineage (parent_id / root_id / generation / origin);
  * the SEED it was drawn with;
  * the ModuleConfig reduction it collapses to (``structure`` = enabled_fields dict), which
    equals the baseline dict for the baseline candidate (the bit-identical reproduction gate).

Serializable to/from plain JSON (no torch, no numpy in the persisted form) so the distributed
campaign (WP-G) can checkpoint and resume. ``to_module_config`` lazily builds a live modular
``ModuleConfig`` only when a caller needs a runnable simulator (torch required then).

Honesty labels travel WITH the candidate so no downstream consumer can silently upgrade an
optimization result into a biological claim.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

# labels stamped on every candidate — see package docstring / Fleet PRD §scientific gates
HONESTY_LABELS: Dict[str, str] = {
    "optimization_vs_prediction": "optimization success != predictive gain",
    "synthetic_vs_biological": "synthetic recovery != biological reconstruction / identifiability",
    "not_biology_validated": "engine NOT validated on biology; WP-F benchmarks before any real search",
}


def _canonical(value: Any) -> Any:
    """Canonicalize for hashing: round floats to 10 dp (stable across platforms), sort dict keys."""
    if isinstance(value, float):
        # normalize -0.0 and near-integers; 10 dp is well inside the schema's precision
        r = round(value, 10)
        return 0.0 if r == 0 else r
    if isinstance(value, dict):
        return {k: _canonical(value[k]) for k in sorted(value)}
    if isinstance(value, (list, tuple)):
        return [_canonical(v) for v in value]
    return value


def content_hash(structure: Dict[str, bool], sign_policy: Optional[str],
                 params: Dict[str, Any], l3: Optional[Dict[str, Any]] = None) -> str:
    payload = _canonical({
        "structure": structure,
        "sign_policy": sign_policy,
        "params": params,
        "l3": l3 or {},
    })
    blob = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return "cand_" + hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


@dataclass
class Candidate:
    """A point in the staged search space + its lineage. Pure-data, JSON-serializable."""

    structure: Dict[str, bool]                 # ModuleConfig enabled_fields reduction (6 keys)
    sign_policy: Optional[str]                 # M1 sign-policy choice (reduces to ModuleConfig.sign_policy)
    params: Dict[str, Any]                     # L2 + control-axis values (active, searchable dims only)
    active_families: List[str] = field(default_factory=list)
    l3: Dict[str, Any] = field(default_factory=dict)   # empty unless the L3 gate opened for a family
    seed: int = 0
    origin: str = "unknown"                    # "lhs" | "tpe" | "seed:<name>" | "refine" | ...
    generation: int = 0
    parent_id: Optional[str] = None
    root_id: Optional[str] = None
    labels: Dict[str, str] = field(default_factory=lambda: dict(HONESTY_LABELS))
    # optional recorded evaluation outcomes (filled by halving/bench; never defines the id)
    scores: Dict[str, float] = field(default_factory=dict)

    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = content_hash(self.structure, self.sign_policy, self.params, self.l3)
        if self.root_id is None:
            self.root_id = self.parent_id if self.parent_id else self.id

    # ---- lineage helpers -------------------------------------------------- #
    def child(self, *, structure=None, sign_policy=None, params=None, l3=None,
              origin: str = "refine", seed: Optional[int] = None) -> "Candidate":
        """Derive a child candidate, recording this one as the parent and preserving the root."""
        return Candidate(
            structure=dict(structure if structure is not None else self.structure),
            sign_policy=sign_policy if sign_policy is not None else self.sign_policy,
            params=dict(params if params is not None else self.params),
            active_families=list(self.active_families),
            l3=dict(l3 if l3 is not None else self.l3),
            seed=self.seed if seed is None else seed,
            origin=origin,
            generation=self.generation + 1,
            parent_id=self.id,
            root_id=self.root_id,
        )

    def reduces_to_baseline(self, baseline_fields: Dict[str, bool]) -> bool:
        """The reproduction gate: with all NEW modules OFF the structure == baseline dict."""
        return self.structure == baseline_fields

    # ---- serialization ---------------------------------------------------- #
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Candidate":
        d = dict(d)
        cid = d.pop("id", "")
        obj = cls(**d)
        if cid:
            obj.id = cid  # trust the stored id; integrity-checkable via verify()
        return obj

    def verify(self) -> bool:
        """Recompute the content hash and confirm it matches the stored id."""
        return self.id == content_hash(self.structure, self.sign_policy, self.params, self.l3)

    # ---- live modular reduction (torch required; lazy) -------------------- #
    def to_module_config(self):  # pragma: no cover - needs torch, not exercised in CPU unit tests
        """Build a live modular ``ModuleConfig`` from this candidate. Imports the modular layer
        (torch) lazily; used by WP-F/WP-G when a runnable simulator is needed, not in unit tests."""
        import os
        import sys
        here = os.path.dirname(os.path.abspath(__file__))
        modular = os.path.normpath(os.path.join(here, "..", "EXP-WORM", "modular"))
        if modular not in sys.path:
            sys.path.insert(0, modular)
        from contracts import ModuleConfig  # noqa: E402
        flags = {k: v for k, v in self.structure.items()
                 if k in ("leak", "chemical", "gap_junction", "receptor_kinetics",
                          "extrasynaptic", "adaptive_state")}
        return ModuleConfig(**flags)


def save_candidates(cands: List[Candidate], path: str) -> str:
    with open(path, "w") as fh:
        json.dump([c.to_dict() for c in cands], fh, indent=2, sort_keys=True)
    return path


def load_candidates(path: str) -> List[Candidate]:
    with open(path, "r") as fh:
        return [Candidate.from_dict(d) for d in json.load(fh)]
