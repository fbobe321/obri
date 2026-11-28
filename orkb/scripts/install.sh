#!/usr/bin/env bash
# ORKB Phase-2 install — USER-LOCAL PostgreSQL via conda. NO sudo, NO systemd, NO apt.
# Idempotent: safe to re-run. Creates env + cluster + localhost-only config + role + DB + schema.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"

echo "== 1. isolated conda env with PostgreSQL + psycopg2 =="
if [ ! -x "$PGENV/bin/postgres" ]; then
  "$CONDA_BASE/bin/conda" create -y -p "$PGENV" -c conda-forge postgresql psycopg2 python
else
  echo "   env already present: $PGENV"
fi
"$PGENV/bin/postgres" --version

echo "== 2. initdb on LOCAL storage ($PGDATA), NOT NFS =="
mkdir -p "$ORKB_ROOT"
if [ ! -f "$PGDATA/PG_VERSION" ]; then
  "$PGENV/bin/initdb" -D "$PGDATA" --encoding=UTF8 --auth=trust -U "$ORKB_ROLE"
else
  echo "   cluster already initialized"
fi

echo "== 3. harden: localhost-only, chosen port =="
conf="$PGDATA/postgresql.conf"
grep -q "^# ORKB managed" "$conf" || cat >> "$conf" <<EOF

# ORKB managed (localhost only, user-local, no network exposure)
listen_addresses = 'localhost'
port = $PGPORT
unix_socket_directories = '$PGDATA'
max_connections = 50
EOF
# pg_hba: trust only local + loopback (user-local single-tenant instance)
hba="$PGDATA/pg_hba.conf"
grep -q "^# ORKB managed" "$hba" || cat >> "$hba" <<EOF

# ORKB managed — localhost only
local   all   all                 trust
host    all   all   127.0.0.1/32  trust
host    all   all   ::1/128       trust
EOF

echo "== 4. start cluster (pg_ctl, no systemd) =="
"$HERE/start.sh"

echo "== 5. create DB =="
"$PGENV/bin/psql" -h "$PGHOST" -p "$PGPORT" -U "$ORKB_ROLE" -d postgres \
  -tc "SELECT 1 FROM pg_database WHERE datname='$ORKB_DB'" | grep -q 1 \
  || "$PGENV/bin/createdb" -h "$PGHOST" -p "$PGPORT" -U "$ORKB_ROLE" "$ORKB_DB"

echo "== 6. apply schema =="
"$PGENV/bin/psql" -h "$PGHOST" -p "$PGPORT" -U "$ORKB_ROLE" -d "$ORKB_DB" -v ON_ERROR_STOP=1 -f "$ORKB_APP/schema.sql"

echo "INSTALL OK — PostgreSQL user-local on $PGHOST:$PGPORT, DB=$ORKB_DB, data=$PGDATA"
