#!/usr/bin/env bash
# Launch the ORKB MCP server (stdio). stdio is local/private by construction —
# the MCP client spawns this process; there is no network listener.
# Read-only: wraps orkb/service/tools.py (orkb_ro role).
#
# Auth: ORKB_SERVICE_TOKEN (or gitignored orkb_service.config). Fails closed.
# This is normally launched by an MCP client via its config, e.g.:
#   { "mcpServers": { "orkb-research": {
#       "command": "python3",
#       "args": ["orkb/service/mcp_server.py"],
#       "env": { "ORKB_SERVICE_TOKEN": "...", "ORKB_TOOLS_MODULE": "tools" } } } }
set -euo pipefail
cd "$(dirname "$0")"
: "${ORKB_TOOLS_MODULE:=tools}"
export ORKB_TOOLS_MODULE
: "${ORKB_RO_DSN:=host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro}"
export ORKB_RO_DSN
exec python3 mcp_server.py
