"""Uncertainty ledger.

Core operating principle from the PRD (sections 2.2, 5.1, 12):

    "Measured versus inferred versus simulated versus hypothetical attributes
     visibly separated."
    "Never label estimated edges as observed."

This module gives the whole codebase one vocabulary for *how we know* a value,
and a guard that refuses to silently upgrade an estimate into a measurement.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from enum import IntEnum
from typing import Any, Iterable


class Provenance(IntEnum):
    """How a value came to be, ordered from weakest to strongest evidence.

    The integer ordering encodes evidential strength: a MEASURED value may be
    freely used where a HYPOTHETICAL one is expected, but never the reverse
    without an explicit, logged downgrade.
    """

    HYPOTHETICAL = 0  # assumed / placeholder; no observation or model behind it
    SIMULATED = 1     # produced by our own model dynamics
    INFERRED = 2      # predicted from data by a model (e.g. AI-completed synapse)
    MEASURED = 3      # directly observed / annotated in source imagery or recording

    @property
    def label(self) -> str:
        return self.name.lower()


# Attributes that must *never* be presented as MEASURED unless they truly are
# observed. These are the places the PRD explicitly warns about (AI-completed
# synapses, decoded semantics, imputed edges).
OBSERVATION_SENSITIVE = frozenset(
    {"synapse", "edge", "weight", "connectivity", "neurotransmitter"}
)


class ProvenanceError(ValueError):
    """Raised when an estimate would be presented as an observation."""


@dataclass
class Attribute:
    """A single value together with how we know it."""

    name: str
    value: Any
    provenance: Provenance
    source: str = ""          # DOI / URL / run-id / model name
    note: str = ""

    def as_dict(self) -> dict:
        d = asdict(self)
        d["provenance"] = self.provenance.label
        return d


@dataclass
class UncertaintyLedger:
    """Records the provenance of every attribute asserted about a model.

    The ledger is append-mostly: assertions accumulate, and a value can only be
    *upgraded* in evidential strength through :meth:`promote`, which forces an
    explicit source so the promotion is auditable.
    """

    attributes: list[Attribute] = field(default_factory=list)

    def assert_(
        self,
        name: str,
        value: Any,
        provenance: Provenance,
        source: str = "",
        note: str = "",
    ) -> Attribute:
        """Record an attribute. Refuses to tag observation-sensitive, non-sourced
        values as MEASURED (the "never label estimated edges as observed" rule).
        """
        kind = name.split(".")[-1].split("_")[-1].lower()
        if (
            provenance is Provenance.MEASURED
            and kind in OBSERVATION_SENSITIVE
            and not source
        ):
            raise ProvenanceError(
                f"Refusing to mark {name!r} as MEASURED without a source. "
                "Observation-sensitive attributes may only be 'measured' when "
                "traceable to annotated imagery or a recording."
            )
        attr = Attribute(name=name, value=value, provenance=provenance,
                         source=source, note=note)
        self.attributes.append(attr)
        return attr

    def promote(self, name: str, to: Provenance, source: str, note: str = "") -> Attribute:
        """Strengthen the evidence level of an attribute, with a mandatory source."""
        if not source:
            raise ProvenanceError("promote() requires a source for the stronger claim")
        current = self.latest(name)
        if current is None:
            raise KeyError(f"no attribute named {name!r} to promote")
        if to <= current.provenance:
            raise ProvenanceError(
                f"promote() must increase evidence: {current.provenance.label} -> {to.label}"
            )
        return self.assert_(name, current.value, to, source=source, note=note)

    def latest(self, name: str) -> Attribute | None:
        for attr in reversed(self.attributes):
            if attr.name == name:
                return attr
        return None

    def by_level(self, level: Provenance) -> list[Attribute]:
        return [a for a in self.attributes if a.provenance is level]

    def summary(self) -> dict[str, int]:
        """Count of *distinct* attribute names at their strongest recorded level."""
        best: dict[str, Provenance] = {}
        for a in self.attributes:
            if a.name not in best or a.provenance > best[a.name]:
                best[a.name] = a.provenance
        counts = {p.label: 0 for p in Provenance}
        for level in best.values():
            counts[level.label] += 1
        return counts

    def observed_fraction(self, names: Iterable[str] | None = None) -> float:
        """Fraction of attributes that are MEASURED — a headline honesty metric."""
        best: dict[str, Provenance] = {}
        for a in self.attributes:
            if names is not None and a.name not in set(names):
                continue
            if a.name not in best or a.provenance > best[a.name]:
                best[a.name] = a.provenance
        if not best:
            return 0.0
        measured = sum(1 for p in best.values() if p is Provenance.MEASURED)
        return measured / len(best)

    def to_json(self) -> str:
        return json.dumps([a.as_dict() for a in self.attributes], indent=2)

    def save(self, path: str) -> None:
        with open(path, "w") as fh:
            fh.write(self.to_json())
