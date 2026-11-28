#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion — Wave 2: Randi, Leifer et al. 2023.

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py,
proven on Shiu 2024). It reuses that module's UPSERT-by-canonical-id + content-hash-gated
enrich logic VERBATIM and only points it at the Randi extraction JSON, so the two waves
cannot drift. Metadata + extracted facts ONLY (no bulk data; the 4.07 TB DANDI:001075 raw
is OBRI's held-out truth and is NEVER ingested — dataset METADATA only).

Concurrency-safe against the live full-corpus ingestion (same guarantees as Wave 1):
  * every write is UPSERT-by-canonical-id, GATED on content_hash (enrich existing, never duplicate);
  * publications ENRICH across all stable fields (so the canonical Nature DOI record gains the
    full author list / venue / license without creating a duplicate);
  * relationships + source_refs are NOT-EXISTS-guarded (idempotent);
  * the pre-existing DANDI:001075 dataset + publication rows are preserved (non-destructive);
  * the DB's own honesty invariants (claim requires source_ref; reviewed requires a review row) hold.

Usage (on .20, with the ORKB venv; repo code synced to ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/randi2023_primary_source.json python orkb/ingest_randi2023.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the Randi file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the Randi extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "randi2023_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
