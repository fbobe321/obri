#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion — Wave 5: CeNGEN (Taylor et al. 2021) + NeuroPAL (Yemini et al. 2021).

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py,
proven on Shiu 2024 + reused verbatim by Randi 2023 + Creamer 2024 + neuropeptide 2023). It
reuses that module's UPSERT-by-canonical-id + content-hash-gated enrich logic VERBATIM and only
points it at the CeNGEN/NeuroPAL extraction JSON, so the waves cannot drift. Metadata + extracted
facts ONLY (no bulk expression matrices, no imaging data; the CeNGEN GEO deposits, cengen.org data,
NeuroPAL CGC strains, Zenodo imaging data and GitHub software are indexed as METADATA only and
never bulk-ingested).

Both targets ALREADY EXIST as stubs and are ENRICHED IN PLACE (never duplicated):
  * publication 10.1016/j.cell.2021.06.023 (CeNGEN/Taylor) — seeded by the neuropeptide wave;
  * publication 10.1016/j.cell.2020.12.012 (NeuroPAL/Yemini) — seeded by the Randi wave;
  * dataset RESOURCE:cengen — enriched (GEO GSE136049/GSE169137, receptor expression at threshold 4,
    license note CORRECTED from the earlier inaccurate CC-BY claim to the honest NIH-author-ms value);
  * dataset RESOURCE:neuropal — enriched from a bare stub (repo_url, species_strain, modality,
    license, primary_pub_doi, CGC/Zenodo/GitHub access).
Relationships + source_refs are NOT-EXISTS-guarded (idempotent). The DB's honesty invariants
(claim requires source_ref; independently_reviewed requires a review row) hold — no review rows are
asserted here. The frozen EXP-WORM-RECEPTORSIGN run + its held-out split are NOT touched (linked only).

Usage (on .20, with the ORKB venv; repo code synced to /tmp/orkb_ingest or ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/cengen2021_primary_source.json python orkb/ingest_cengen2021.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the CeNGEN/NeuroPAL file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the CeNGEN/NeuroPAL extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "cengen2021_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
