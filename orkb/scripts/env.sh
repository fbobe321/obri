#!/usr/bin/env bash
# ORKB shared config — USER-LOCAL PostgreSQL on .20 (NO sudo, NO system-wide changes).
# Everything lives under $ORKB_ROOT (local ext4), backups go to NAS. Localhost only.
set -euo pipefail

export ORKB_ROOT="${ORKB_ROOT:-${ORKB_DATA_DIR}}"
export PGENV="${PGENV:-$ORKB_ROOT/pgenv}"        # isolated conda env (postgresql + psycopg2 + python)
export PGDATA="${PGDATA:-$ORKB_ROOT/pgdata}"      # LOCAL data dir (NOT NFS)
export PGPORT="${PGPORT:-5440}"                   # unused localhost port (confirmed free via ss -ltn)
export PGHOST="${PGHOST:-localhost}"
export ORKB_DB="${ORKB_DB:-orkb}"
export ORKB_ROLE="${ORKB_ROLE:-orkb}"             # dedicated non-superuser role for ingestion
export ORKB_BACKUP_DIR="${ORKB_BACKUP_DIR:-${BACKUP_DIR}/orkb}"
export ORKB_APP="${ORKB_APP:-$ORKB_ROOT/app}"     # deployed scripts/schema/ingest
export ORKB_DSN="host=$PGHOST port=$PGPORT dbname=$ORKB_DB user=$ORKB_ROLE"
export CONDA_BASE="${CONDA_BASE:-~/miniforge3}"

# Put the conda env bin on PATH when it exists (psql/pg_ctl/initdb/python/psycopg2).
if [ -d "$PGENV/bin" ]; then export PATH="$PGENV/bin:$PATH"; fi
