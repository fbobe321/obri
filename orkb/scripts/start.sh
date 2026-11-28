#!/usr/bin/env bash
# Start the ORKB cluster via pg_ctl (no systemd).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"
if "$PGENV/bin/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1; then
  echo "already running:"; "$PGENV/bin/pg_ctl" -D "$PGDATA" status
else
  "$PGENV/bin/pg_ctl" -D "$PGDATA" -l "$ORKB_ROOT/pg.log" -o "-p $PGPORT" -w start
fi
