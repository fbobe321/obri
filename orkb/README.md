# ORKB — OBRI Research Knowledge Base (Phase-2 pilot)

User-local PostgreSQL provenance graph for OBRI scientific records. **NO sudo, localhost-only,
data dir on local ext4** (`${ORKB_DATA_DIR}/pgdata` on `.20`), backups to `${BACKUP_DIR}/orkb/`.
See `docs/ORKB_ARCHITECTURE.md` (schema/provenance) and `docs/ORKB_PHASE2_PILOT.md` (pilot results).

## Layout
- `schema.sql` — evidence schema (`orkb` schema): entities + provenance graph + closed vocabs +
  in-DB honesty invariants (claim requires source_ref; reviewed requires a review row).
- `ingest.py` — idempotent, content-hash-deduped ingestion (ORI registries + biofidelity + datasets
  + curated receptor-sign seed). Metadata + extracted facts only; no bulk data.
- `demo.py` — the three owner-required capabilities (exact search / citation retrieval / contradiction nav).
- `seed/receptor_sign_pilot.json` — curated provenance-rich slice (EXP-WORM receptor-sign + B1 + Shiu).
- `scripts/` — `env.sh` (config), `install.sh`, `start.sh`, `stop.sh`, `backup.sh`, `restore_test.sh`,
  `rollback.sh` (full), `rollback_test.sh` (scratch-cluster tested rollback).

## Run (on .20)
```
bash scripts/install.sh        # conda env + initdb + config + role + DB + schema
ORKB_SOURCES=... python ingest.py
python demo.py
bash scripts/backup.sh && bash scripts/restore_test.sh
bash scripts/rollback_test.sh  # proves rollback without touching the pilot
```

## NOT committed
`sources/` (pinned source snapshot), DB dumps, `pgdata/`, `pgenv/`, logs — the DB lives on `.20`
local storage + NAS backups, never git (see `.gitignore`).
