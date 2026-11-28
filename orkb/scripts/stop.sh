#!/usr/bin/env bash
# Gracefully stop the ORKB cluster (pg_ctl, fast mode). No systemd.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"
if "$PGENV/bin/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1; then
  "$PGENV/bin/pg_ctl" -D "$PGDATA" -m fast -w stop
  echo "stopped."
else
  echo "not running."
fi
