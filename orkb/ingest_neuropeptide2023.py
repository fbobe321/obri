#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion — Wave 4: Ripoll-Sanchez, ... Beets, Vertes, Schafer 2023.

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py,
proven on Shiu 2024 + reused verbatim by Randi 2023 + Creamer 2024). It reuses that module's
UPSERT-by-canonical-id + content-hash-gated enrich logic VERBATIM and only points it at the
neuropeptide-connectome extraction JSON, so the waves cannot drift. Metadata + extracted facts
ONLY (no bulk data; the ~31k inferred network edges + Figshare data + GitHub code are indexed
as METADATA only and never bulk-ingested).

Concurrency-safe against the live corpus (same guarantees as Waves 1-3):
  * every write is UPSERT-by-canonical-id, GATED on content_hash (enrich existing, never duplicate);
  * publications ENRICH across stable fields;
  * datasets ENRICH in place (the pre-existing stub RESOURCE:neuropeptide_connectome gains repo_url,
    license, modality, access_conditions, primary_pub_doi; RESOURCE:cengen gains its CeNGEN primary_pub_doi);
  * relationships + source_refs are NOT-EXISTS-guarded (idempotent);
  * the DB's honesty invariants (claim requires source_ref; reviewed requires a review row) hold.

Usage (on .20, with the ORKB venv; repo code synced to /tmp/orkb_ingest or ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/neuropeptide2023_primary_source.json python orkb/ingest_neuropeptide2023.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the neuropeptide file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the neuropeptide extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "neuropeptide2023_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
