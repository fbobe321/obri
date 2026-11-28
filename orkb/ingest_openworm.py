#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion — Wave 6: OpenWorm / c302 / BAAIWorm (the MODEL/SIMULATION layer).

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py,
proven on Shiu 2024 + reused verbatim by Randi 2023 + Creamer 2024 + neuropeptide 2023 +
CeNGEN/NeuroPAL 2021). It reuses that module's UPSERT-by-canonical-id + content-hash-gated
enrich logic VERBATIM and only points it at the OpenWorm/c302/BAAIWorm extraction JSON, so the
waves cannot drift.

These targets are MODELS / SIMULATIONS, not measurements. The extraction JSON classifies every
claim MODEL-PREDICTED (a simulated result) or LITERATURE-INTERPRETED (a reading of the paper's
architecture / assumptions / limitations) — NEVER MEASURED — and captures, for each model, the
CONSUMES(measured wiring + CeNGEN-adjacent expression) -vs- ASSUMES(dynamics / params / synaptic
signs / weights) -vs- VALIDATES(qualitative locomotion demo / imitation game, not held-out neural
prediction) distinction. Metadata + extracted facts ONLY (no model code, no NeuroML files, no
simulation outputs; the OpenWorm / c302 / eworm GitHub repos are indexed as METADATA only).

All four papers are OPEN ACCESS in PMC (c302 PMC6158223 CC-BY; OpenWorm-2014 PMC4217485 CC-BY;
OpenWorm-overview-2018 PMC6158220 CC-BY; BAAIWorm PMC11659166 CC BY-NC-ND). Full text read via the
SANCTIONED NCBI E-utilities efetch API; NO paywall / access-control bypassed. Relationships +
source_refs are NOT-EXISTS-guarded (idempotent). No review rows are asserted (no OBRI experiment is
reviewed here), so the DB honesty invariants (claim requires source_ref; independently_reviewed
requires a review row) hold trivially. The frozen EXP-WORM-RECEPTORSIGN fits + held-out split are
NOT touched (linked only, read-only).

Usage (on .20, with the ORKB venv; repo code synced to /tmp/orkb_ingest or ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/openworm_primary_source.json python orkb/ingest_openworm.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the OpenWorm file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the OpenWorm/c302/BAAIWorm extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "openworm_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
