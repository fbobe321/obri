#!/usr/bin/env bash
# Restore the latest NAS dump into a SCRATCH database and assert row counts match the live DB.
# Non-destructive to the live DB. Drops the scratch DB at the end.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"
SCRATCH="orkb_restore_test"
DUMP="${1:-$(ls -t "$ORKB_BACKUP_DIR"/orkb_*.dump | head -1)}"
echo "restoring: $DUMP -> scratch DB '$SCRATCH'"

PSQL=("$PGENV/bin/psql" -h "$PGHOST" -p "$PGPORT" -U "$ORKB_ROLE")
"${PSQL[@]}" -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;"
"${PSQL[@]}" -d postgres -c "CREATE DATABASE $SCRATCH;"
"$PGENV/bin/pg_restore" -h "$PGHOST" -p "$PGPORT" -U "$ORKB_ROLE" -d "$SCRATCH" "$DUMP"

echo "== row-count comparison (live vs restored) =="
TABLES="publication author dataset mechanism experiment measurement claim review source_ref claim_relationship document"
ok=1
for t in $TABLES; do
  live=$("${PSQL[@]}" -d "$ORKB_DB" -tAc "SELECT count(*) FROM orkb.$t")
  rest=$("${PSQL[@]}" -d "$SCRATCH" -tAc "SELECT count(*) FROM orkb.$t")
  if [ "$live" = "$rest" ]; then status=MATCH; else status=MISMATCH; ok=0; fi
  printf "   %-22s live=%-5s restored=%-5s %s\n" "$t" "$live" "$rest" "$status"
done
"${PSQL[@]}" -d postgres -c "DROP DATABASE IF EXISTS $SCRATCH;"
[ "$ok" = 1 ] && echo "RESTORE TEST OK — all row counts match" || { echo "RESTORE TEST FAILED"; exit 1; }
