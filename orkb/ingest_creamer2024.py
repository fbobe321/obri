#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion — Wave 3: Creamer, Leifer & Pillow 2024.

Target: 'Bridging the gap between the connectome and whole-brain activity in C. elegans' — a
connectome-constrained latent LINEAR dynamical-system (LDS) model of C. elegans (bioRxiv PREPRINT,
DOI 10.1101/2024.09.22.614271; v3 2025-09-26; PMID 41040343; PMC12485687).

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py, proven on
Shiu 2024 + Randi 2023). It reuses that module's UPSERT-by-canonical-id + content-hash-gated enrich
logic VERBATIM and only points it at the Creamer extraction JSON, so the waves cannot drift.
Model equations + trained-parameter provenance + experimental comparisons + code/dataset METADATA +
extracted facts ONLY (no bulk data; the external Creamer_LDS_2024 clone + its shipped pretrained
models/data stay GITIGNORED and are NEVER committed/ingested — metadata only).

Concurrency-safe + NON-DESTRUCTIVE (same guarantees as Waves 1-2):
  * every write is UPSERT-by-canonical-id, GATED on content_hash (enrich existing, never duplicate);
  * the Creamer publication 10.1101/2024.09.22.614271 ALREADY EXISTS (seeded in the Wave-2 randi2023
    seed as a provenance publication) and is ENRICHED here across stable fields (PMID/PMCID, version,
    full venue, citing_files) — NOT duplicated;
  * the pre-existing Randi publication (10.1038/s41586-023-06683-4), the DANDI:001075 dataset, the
    EXP-CAUSAL2HOP / EXP-SNSR-* experiment rows and the CLM-RANDI-* claims (incl. the receptor-sign
    held-out split) are PRESERVED untouched — referenced by id in relationships, never re-upserted;
  * relationships + source_refs are NOT-EXISTS-guarded (idempotent);
  * the DB's own honesty invariants (claim requires source_ref; reviewed requires a review row) hold.

CRITICAL honesty (owner's recurring line): the Creamer LDS is a NON-PEER-REVIEWED PREPRINT; its
silencing/causal readings are OBRI EXTRAPOLATIONS beyond the authors' validated analyses — ingested
as MODEL-PREDICTED / LITERATURE-INTERPRETED, NOT measured biology. The proxy-artifact finding (the
twin-vs-LDS disagreement in the proxy's form vanishes on the real fitted LDS) is a first-class claim.

Usage (on .20, with the ORKB venv; repo code synced to ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/creamer2024_primary_source.json python orkb/ingest_creamer2024.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the Creamer file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the Creamer extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "creamer2024_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
