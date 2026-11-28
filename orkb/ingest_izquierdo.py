#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion -- Wave 7: Izquierdo-Beer C. elegans neuromechanical / embodied models.

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py, proven on
Shiu 2024 + reused verbatim by Randi 2023 + Creamer 2024 + neuropeptide 2023 + CeNGEN/NeuroPAL 2021
+ OpenWorm/c302/BAAIWorm 2024). It reuses that module's UPSERT-by-canonical-id + content-hash-gated
enrich logic VERBATIM and only points it at the Izquierdo-Beer extraction JSON, so the waves cannot
drift.

These targets are MODELS / SIMULATIONS (evolved brain-body-environment models of klinotaxis and
forward locomotion), not measurements. The extraction JSON classifies every claim MODEL-PREDICTED
(a simulated result) or LITERATURE-INTERPRETED (a reading of the paper's architecture / assumptions
/ limitations) -- NEVER MEASURED -- and captures, for each model, the CONSUMES(measured connectome
topology) -vs- ASSUMES(synaptic signs/weights/physiology, set by evolutionary search) -vs-
VALIDATES(chemotaxis/locomotion demos, emergent kinematics, existence proofs -- qualitative, not
held-out neural prediction) distinction, with the authors' OWN non-identifiability caveats ('not a
unique model, but rather an ensemble of possible models'; 'a massively under-constrained problem').
Metadata + extracted facts ONLY (no model code, no simulation outputs; model software indexed as
METADATA only).

THREE of the four papers are OPEN ACCESS in PMC and read in FULL TEXT via the SANCTIONED NCBI
E-utilities efetch API (Izquierdo&Beer 2013 PMC3567170 CC-BY; Olivares 2018 PMC6145852 CC-BY;
Olivares 2021 PMC7930337 CC-BY). The fourth (Izquierdo&Beer 2018 'From head to tail' PMC6158225) is
NOT in the PMC OA subset (publisher disallows full-text download; isOpenAccess=N) and is ingested
ABSTRACT-ONLY from the lawfully-public Europe PMC abstract -- NO paywall / anti-bot bypassed.
Relationships + source_refs are NOT-EXISTS-guarded (idempotent). No review rows are asserted (no
OBRI experiment is reviewed here), so the DB honesty invariants hold trivially. The frozen
EXP-WORM-RECEPTORSIGN fits + held-out split are NOT touched (linked only, read-only).

Usage (on .20, with the ORKB venv; repo code synced to /tmp/orkb_ingest or ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/izquierdo_primary_source.json python orkb/ingest_izquierdo.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the Izquierdo file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the Izquierdo-Beer extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "izquierdo_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
