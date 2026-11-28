#!/usr/bin/env bash
# Launch the ORKB REST API — LOCALHOST ONLY (127.0.0.1). Never 0.0.0.0.
# Read-only: wraps orkb/service/tools.py (orkb_ro role). Private prototype.
#
# Auth: provide a token via env ORKB_SERVICE_TOKEN, or a gitignored
#       orkb/service/orkb_service.config (see orkb_service.config.example).
# Usage:  ORKB_SERVICE_TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))') \
#           ./run_rest_api.sh
set -euo pipefail
cd "$(dirname "$0")"

HOST="127.0.0.1"          # HARD-CODED localhost bind — do not change to 0.0.0.0
PORT="${ORKB_API_PORT:-8733}"
: "${ORKB_TOOLS_MODULE:=tools}"   # production backend (live DB on .20); set fixture_tools off-box
export ORKB_TOOLS_MODULE
# On .20, the live read-only DSN (orkb_ro). No password here (trust-auth / ~/.pgpass).
: "${ORKB_RO_DSN:=host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro}"
export ORKB_RO_DSN

echo "ORKB REST API -> http://${HOST}:${PORT}  (backend=${ORKB_TOOLS_MODULE}, read-only, localhost-only)"
exec python3 -m uvicorn rest_api:app --host "${HOST}" --port "${PORT}" --no-access-log
