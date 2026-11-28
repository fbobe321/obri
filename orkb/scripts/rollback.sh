#!/usr/bin/env bash
# ORKB FULL ROLLBACK — reverse the entire user-local install. NO sudo, NO system-wide changes.
# Clean precisely because there is NO pre-existing cluster / system service to preserve.
#   pg_ctl stop -> remove conda env -> remove ${ORKB_DATA_DIR} -> verify clean.
# Usage: rollback.sh --dry-run   (print actions)   |   rollback.sh --yes  (execute)
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"
MODE="${1:---dry-run}"
run(){ if [ "$MODE" = "--yes" ]; then eval "$@"; else echo "   DRY-RUN: $*"; fi; }

echo "== ORKB rollback ($MODE) =="
echo "-- 1. stop cluster"
if "$PGENV/bin/pg_ctl" -D "$PGDATA" status >/dev/null 2>&1; then
  run "\"$PGENV/bin/pg_ctl\" -D \"$PGDATA\" -m fast -w stop"
else echo "   (cluster not running)"; fi

echo "-- 2. remove isolated conda env"
run "\"$CONDA_BASE/bin/conda\" env remove -y -p \"$PGENV\" || rm -rf \"$PGENV\""

echo "-- 3. remove project root (data dir, logs, app) — backups on NAS are NOT touched"
run "rm -rf \"$ORKB_ROOT\""

echo "-- 4. verify clean"
if [ "$MODE" = "--yes" ]; then
  test ! -e "$PGDATA" && echo "   PGDATA gone: OK" || { echo "   PGDATA still present: FAIL"; exit 1; }
  test ! -e "$PGENV"  && echo "   conda env gone: OK" || { echo "   env still present: FAIL"; exit 1; }
  if ss -ltn 2>/dev/null | grep -q ":$PGPORT "; then echo "   port $PGPORT still listening: FAIL"; exit 1; else echo "   port $PGPORT free: OK"; fi
  echo "ROLLBACK COMPLETE — host returned to pre-install state. NAS backups retained."
else
  echo "   (dry-run) would verify: PGDATA absent, env absent, port $PGPORT free"
fi
