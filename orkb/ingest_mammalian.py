#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion -- Wave 8 (FINAL): the MAMMALIAN measured-synaptic-weight /
functional-connectomics primary sources.

Thin driver over the paper-agnostic primary-source ingester (orkb/ingest_shiu2024.py, proven on
Shiu 2024 + reused verbatim by Randi 2023 + Creamer 2024 + neuropeptide 2023 + CeNGEN/NeuroPAL 2021
+ OpenWorm 2024 + Izquierdo-Beer 2013-2021). It reuses that module's UPSERT-by-canonical-id +
content-hash-gated enrich logic VERBATIM and only points it at the mammalian extraction JSON, so the
waves cannot drift.

INVERTED GUARDRAIL (the point of this wave): unlike the pure worm MODEL layers (OpenWorm Wave 6,
Izquierdo Wave 7, which are MODEL-PREDICTED / LITERATURE-INTERPRETED and NEVER MEASURED), the
mammalian sources include genuinely MEASURED data, so a NONZERO MEASURED provenance_type count is
EXPECTED and CORRECT. The extraction JSON tags MEASURED where the paper reports measured biology
(multipatch connection probability + PSP amplitude + short-term plasticity; co-registered EM
structure + calcium function; chronic longitudinal responses) and INFERRED / LITERATURE-INTERPRETED
where it does not (EM-predicted synaptic weight; slice->network-function inference; static-weight
assumption), keeping the two cleanly separated. These are ingested as REFERENCE / measured-weight
EXEMPLARS -- the OBRI mammalian single-neuron experimental leg is CLOSED
(docs/OBRI_DIRECTOR_DECISION_2026-11-25_MAMM_LEG_CLOSED.md); NO experiment is launched and NO OBRI
review row is asserted, so the DB honesty invariants hold trivially. The frozen
EXP-WORM-RECEPTORSIGN fits + held-out split are NOT touched (linked only, read-only).

THREE of the four papers are OPEN ACCESS (CC-BY) in PMC and read in FULL TEXT via the SANCTIONED
NCBI E-utilities efetch API (Seeman 2018 PMC6158007; Marks & Goard 2021 PMC8397766; MICrONS 2025
PMC11981939). The fourth (Campagnola et al. 2022 Science, PMC9970277) is NOT in the PMC OA subset
(isOpenAccess=N) and is ingested ABSTRACT-ONLY from the lawfully-public Europe PMC abstract (which
itself reports the measured findings) -- NO paywall / anti-bot bypassed. Relationships + source_refs
are NOT-EXISTS-guarded (idempotent). Metadata + extracted facts ONLY (measured datasets indexed as
METADATA only; 0 bytes of aisynphys / CAVE / Dryad payload bulk-ingested).

Usage (on .20, with the ORKB venv; repo code synced to /tmp/orkb_ingest or ${ORKB_DATA_DIR}/app):
    ORKB_PRIMARY_SRC=orkb/seed/mammalian_primary_source.json python orkb/ingest_mammalian.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the mammalian file next to this)
"""
from __future__ import annotations
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default this wave's source to the mammalian extraction unless the caller overrides it.
os.environ.setdefault("ORKB_PRIMARY_SRC", str(HERE / "seed" / "mammalian_primary_source.json"))

# Reuse the Wave-1 ingester VERBATIM (same upserts, same content-hash dedup, same honesty-safe order).
from ingest_shiu2024 import main  # noqa: E402

if __name__ == "__main__":
    main()
