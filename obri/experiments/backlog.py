"""Structured experiment backlog (PRD 7).

Loads the 20 experiments from ``experiments/backlog.yaml`` into typed objects
so tools (and the G0 check) can query them by id/priority and link runs back to
the question they address.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

try:
    import yaml  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError("Project V requires PyYAML") from exc

_DEFAULT = os.path.join(os.path.dirname(__file__), "..", "..",
                        "experiments", "backlog.yaml")


@dataclass
class BacklogItem:
    id: str
    title: str
    priority: str            # P0 | P1 | P2
    gate: str = ""           # capability gate this item serves (G0..G8)
    notes: str = ""


class Backlog:
    def __init__(self, items: list[BacklogItem]):
        self.items = items

    @classmethod
    def load(cls, path: str | None = None) -> "Backlog":
        path = path or os.path.abspath(_DEFAULT)
        with open(path) as fh:
            data = yaml.safe_load(fh) or {}
        items = [BacklogItem(**rec) for rec in data.get("experiments", [])]
        return cls(items)

    def get(self, exp_id: str) -> BacklogItem:
        for it in self.items:
            if it.id == exp_id:
                return it
        raise KeyError(exp_id)

    def by_priority(self, priority: str) -> list[BacklogItem]:
        return [it for it in self.items if it.priority == priority]

    def __len__(self) -> int:
        return len(self.items)
