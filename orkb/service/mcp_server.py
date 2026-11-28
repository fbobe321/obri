#!/usr/bin/env python3
"""ORKB MCP server (stdio transport) — read-only, authenticated.

Exposes the SIX read-only ORKB tools + ``get_research_context`` as MCP tools
with discovery (``tools/list``) and JSON-Schema input schemas. It WRAPS the
read-only tool backend (``orkb/service/tools.py`` → ``orkb_ro`` role) through
``service_common``; it reimplements no tool logic and has no write/SQL path.

Transport: newline-delimited JSON-RPC 2.0 over stdio. stdio is inherently
local/private — the parent process spawns this child and owns its stdin/stdout,
so there is no network listener here at all. Authentication is still enforced:
the client must present the bearer token in the ``initialize`` request
(``params.auth.token``); the server also fails closed if no token is configured.

Methods: initialize, notifications/initialized, tools/list, tools/call, ping.

Run:  ORKB_SERVICE_TOKEN=... [ORKB_TOOLS_MODULE=tools] python3 mcp_server.py
(The client normally launches this via the mcp config in the docs.)
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import service_common as svc  # noqa: E402

PROTOCOL_VERSION = "2024-11-05"
SERVER_INFO = {"name": "orkb-research", "version": "0.1.0"}

_state = {"client": None}  # authenticated client name after initialize


def _resp(msg_id, result):
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def _err(msg_id, code, message):
    return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": code, "message": message}}


def _tool_error_content(message):
    # MCP convention: tool-level failure is returned as isError content, not a
    # protocol error, so the model sees the reason.
    return {"content": [{"type": "text", "text": message}], "isError": True}


def handle(msg):
    """Return a response dict, or None for notifications."""
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}

    if method == "initialize":
        # Authenticate from the initialize params (bearer token). Fails closed.
        token = (params.get("auth") or {}).get("token") or os.environ.get("ORKB_SERVICE_TOKEN")
        try:
            client = svc.authenticate(f"Bearer {token}" if token else None)
        except svc.AuthError as e:
            return _err(msg_id, -32001, f"unauthorized: {e}")
        _state["client"] = client
        return _resp(msg_id, {
            "protocolVersion": PROTOCOL_VERSION,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER_INFO,
            "instructions": "Read-only OBRI research knowledge base. All results carry "
                            "persistent IDs, provenance, and a MEASURED-vs-MODEL-PREDICTED label.",
        })

    if method == "notifications/initialized":
        return None  # notification, no response

    if method == "ping":
        return _resp(msg_id, {})

    # Everything below requires a successful initialize/auth.
    if _state["client"] is None:
        return _err(msg_id, -32002, "not initialized / unauthorized")

    if method == "tools/list":
        return _resp(msg_id, {"tools": svc.list_tools()})

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            result = svc.call_tool(name, arguments, client=_state["client"], transport="mcp")
        except svc.AuthError as e:
            return _resp(msg_id, _tool_error_content(f"rate_limited: {e}"))
        except (ValueError, TimeoutError, RuntimeError) as e:
            return _resp(msg_id, _tool_error_content(str(e)))
        text = json.dumps(result, default=str, indent=2)
        return _resp(msg_id, {"content": [{"type": "text", "text": text}],
                              "structuredContent": result, "isError": False})

    return _err(msg_id, -32601, f"method not found: {method}")


def main():
    # Fail closed at startup if no credential is configured.
    if not svc._load_tokens():
        sys.stderr.write("orkb-mcp: refusing to start — no ORKB_SERVICE_TOKEN configured\n")
        return 2
    sys.stderr.write(f"orkb-mcp: ready (backend={svc.TOOLS_MODULE_NAME}, tools={len(svc.TOOL_NAMES)})\n")
    sys.stderr.flush()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            sys.stdout.write(json.dumps(_err(None, -32700, "parse error")) + "\n")
            sys.stdout.flush()
            continue
        resp = handle(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, default=str) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
