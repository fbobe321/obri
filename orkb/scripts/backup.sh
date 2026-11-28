#!/usr/bin/env bash
# pg_dump -Fc the ORKB DB to the NAS backup target (hard NFS, writable). Never dumps the live data dir.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; source "$HERE/env.sh"
mkdir -p "$ORKB_BACKUP_DIR"
STAMP="$(date -u +%Y%m%d_%H%M%S)"
OUT="$ORKB_BACKUP_DIR/orkb_${STAMP}.dump"
"$PGENV/bin/pg_dump" -h "$PGHOST" -p "$PGPORT" -U "$ORKB_ROLE" -Fc -f "$OUT" "$ORKB_DB"
ls -lh "$OUT"
echo "BACKUP OK -> $OUT"
