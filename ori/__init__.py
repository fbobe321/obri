"""ORI -- OBRI Research Intelligence (Phase-1 bounded qualification pilot).

A provenance-aware research-memory SEED for the OBRI brain-reconstruction
program. This package is METADATA-ONLY and committed in-repo. It does NOT
implement the full NAS/GraphRAG system described in docs/PRD_ORI.md -- it is a
narrow pilot whose purpose is to MEASURE whether a structured research memory
reduces redundant work, before anyone scales it.

Source of truth: OBRI's own evidence archive (docs/SCOREBOARD.md, the
experiments/EXP-*/result_*.json artifacts, and docs/research/*_RESULTS.md).
Every record here is traceable to a real source path. No invented citations,
DOIs, or results.
"""

__all__ = ["EVIDENCE_CLASSES", "VERDICTS", "content_hash"]

from .provenance import EVIDENCE_CLASSES, VERDICTS, content_hash
