#!/usr/bin/env bash
# TESTED ROLLBACK — exercises the exact rollback steps on a SCRATCH cluster (separate port + dir),
# so the live pilot is never touched. Proves: pg_ctl stop -> rm data dir -> port freed -> verify clean.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"
TPORT=5441
TDATA="$ORKB_ROOT/pgdata_rollbacktest"
echo "== rollback test on scratch cluster (port $TPORT, dir $TDATA) =="
rm -rf "$TDATA"
"$PGENV/bin/initdb" -D "$TDATA" --encoding=UTF8 --auth=trust -U "$ORKB_ROLE" >/dev/null
"$PGENV/bin/pg_ctl" -D "$TDATA" -o "-p $TPORT -k $TDATA -c listen_addresses=localhost" -w start
echo "-- scratch cluster up; applying rollback steps --"
"$PGENV/bin/pg_ctl" -D "$TDATA" -m fast -w stop
rm -rf "$TDATA"
test ! -e "$TDATA" && echo "   data dir removed: OK" || { echo "FAIL"; exit 1; }
if ss -ltn 2>/dev/null | grep -q ":$TPORT "; then echo "   port still bound: FAIL"; exit 1; else echo "   port $TPORT free: OK"; fi
echo "ROLLBACK TEST PASSED — stop + remove + port-free verified without touching the live pilot."
