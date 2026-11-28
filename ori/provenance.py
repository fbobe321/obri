"""Shared provenance primitives for the ORI pilot.

Keep this tiny and dependency-free (stdlib only) so the registries, the
literature catalog, and the tests all agree on the same allowed vocabularies
and the same content-hash definition.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

# The ONLY evidence classes a registry experiment record may carry. These are
# the memory-record evidence classes defined in the ORI PRD deliverable spec.
# They are deliberately coarser than the scoreboard's own SV/HOBP/MBV tags: an
# experiment is filed under the STRONGEST class of claim it supports, and must
# never be upgraded beyond what the scoreboard states.
EVIDENCE_CLASSES = (
    "synthetic_validation",               # in-silico / simulator ground truth
    "held_out_biological_prediction",     # predicts withheld real measurements
    "cross_session_biological_generalization",  # across sessions/animals/days
    "causal",                             # predicts responses to interventions
    "qualification",                      # access / feasibility / gate / design / review
)

VERDICTS = ("positive", "negative", "mixed")


def normalize_for_hash(obj: Any) -> str:
    """Deterministic JSON serialization used as the hashing pre-image."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def content_hash(obj: Any) -> str:
    """SHA-256 (first 16 hex chars) of the normalized metadata.

    Used to dedup literature records and to detect drift in registry entries.
    Short prefix is enough for a bounded in-repo pilot and keeps the jsonl
    readable; collisions are astronomically unlikely at this corpus size.
    """
    pre = normalize_for_hash(obj).encode("utf-8")
    return "sha256:" + hashlib.sha256(pre).hexdigest()[:16]
