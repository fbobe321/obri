"""WP-F — F5 scientific interpretation: the claim ladder (kept strictly distinct).

Every WP-F result sits at ONE rung of this ladder and must NEVER be reported as a higher rung.
The ladder (ascending; each step is a SEPARATE, stronger claim requiring its own evidence):

  1 COMPUTATIONAL_OPTIMIZATION   the optimizer found a high-scoring point on a synthetic objective
  2 SYNTHETIC_RECOVERY           it recovered the PLANTED synthetic parameters / structure
  3 PREDICTIVE_IMPROVEMENT       (WP-G, real data) held-out predictive gain over a matched control
  4 BIOLOGICAL_IDENTIFIABILITY   the biological parameter is determined by the real observations
  5 MECHANISTIC_VALIDATION       the mechanism is shown necessary/sufficient in the real system
  6 CAUSAL_PREDICTION            withheld-intervention responses predicted
  7 FAITHFUL_RECONSTRUCTION      the circuit is reconstructed

WP-F can only ever establish rungs 1-2 (SYNTHETIC-ONLY). Rungs 3+ are explicitly out of scope and
are listed so the report cannot silently drift upward.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List

LADDER = [
    "COMPUTATIONAL_OPTIMIZATION",
    "SYNTHETIC_RECOVERY",
    "PREDICTIVE_IMPROVEMENT",
    "BIOLOGICAL_IDENTIFIABILITY",
    "MECHANISTIC_VALIDATION",
    "CAUSAL_PREDICTION",
    "FAITHFUL_RECONSTRUCTION",
]

WPF_MAX_RUNG = 2   # WP-F cannot establish anything above SYNTHETIC_RECOVERY


@dataclass
class Claim:
    statement: str
    rung: str

    def __post_init__(self):
        if self.rung not in LADDER:
            raise ValueError(f"unknown rung {self.rung!r}")

    @property
    def level(self) -> int:
        return LADDER.index(self.rung) + 1

    @property
    def within_wpf_scope(self) -> bool:
        return self.level <= WPF_MAX_RUNG

    def labelled(self) -> str:
        scope = "WP-F SCOPE" if self.within_wpf_scope else "OUT-OF-SCOPE (WP-G+)"
        return f"[{self.rung} · rung {self.level}/7 · {scope}] {self.statement}"


def assert_no_overclaim(claims: List[Claim]) -> List[str]:
    """Return the statements that exceed WP-F's scope (should be NONE in the WP-F report)."""
    return [c.statement for c in claims if not c.within_wpf_scope]
