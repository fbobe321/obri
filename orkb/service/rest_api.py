#!/usr/bin/env python3
"""ORKB REST API — read-only, authenticated, localhost-only.

Exposes the SIX read-only ORKB tools + ``get_research_context`` as JSON
endpoints, wrapping the read-only tool backend (``orkb/service/tools.py`` →
``orkb_ro`` role) through ``service_common``. Same structured output, persistent
IDs, preserved provenance/evidence_status/review, and the explicit
MEASURED-vs-MODEL-PREDICTED labels as the MCP server — one shared tool layer.

Security (enforced here + in service_common):
  * Bearer-token auth on every tool endpoint (HTTP 401 on failure; fails closed
    if no token configured). Health/discovery of schemas needs auth too except
    ``/healthz``.
  * Per-client token-bucket rate limiting (HTTP 429).
  * Per-call wall-clock timeout (HTTP 504) over the DB statement_timeout.
  * Access logging (client/tool/status/latency — never argument values).
  * Strict input validation (HTTP 400); no arbitrary-SQL / no write endpoint.
  * Redacted errors — no DSN, credential, or absolute filesystem path leaks.

Binding: the run script starts uvicorn on 127.0.0.1 ONLY (never 0.0.0.0). This
module sets no public host; see run_rest_api.sh.
"""
from __future__ import annotations

import os
import sys
from typing import Any, Dict, Optional

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import service_common as svc  # noqa: E402

app = FastAPI(
    title="ORKB Research Knowledge Service (read-only)",
    version="0.1.0",
    description="Read-only, authenticated access to the OBRI Research Knowledge Base. "
                "Private prototype (Stage 1) — localhost only.",
)


def _auth(authorization: Optional[str]) -> str:
    try:
        return svc.authenticate(authorization)
    except svc.AuthError as e:
        raise HTTPException(status_code=401, detail=str(e))


def _run(tool: str, args: Dict[str, Any], client: str) -> Dict[str, Any]:
    try:
        return svc.call_tool(tool, args, client=client, transport="rest")
    except svc.AuthError as e:          # rate limit
        raise HTTPException(status_code=429, detail=str(e))
    except ValueError as e:             # validation / unknown tool
        raise HTTPException(status_code=400, detail=str(e))
    except TimeoutError as e:
        raise HTTPException(status_code=504, detail=str(e))
    except RuntimeError as e:           # already-redacted backend error
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/healthz")
def healthz():
    # No auth, no data — liveness + whether a credential is configured.
    return {"status": "ok", "service": "orkb-research", "tools": len(svc.TOOL_NAMES),
            "auth_configured": bool(svc._load_tokens()), "backend": svc.TOOLS_MODULE_NAME}


@app.get("/tools")
def tools(authorization: Optional[str] = Header(default=None)):
    """Tool discovery (names + descriptions + input schemas)."""
    _auth(authorization)
    return {"tools": svc.list_tools()}


# --- one generic endpoint + named convenience endpoints ----------------------
@app.post("/tools/{tool_name}")
async def call_named(tool_name: str, request: Request,
                     authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="request body must be a JSON object")
    return _run(tool_name, body, client)


# Named endpoints (nice REST surface + explicit schemas in /docs)
@app.post("/search_research")
async def search_research(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("search_research", body, client)


@app.post("/get_evidence")
async def get_evidence(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("get_evidence", body, client)


@app.post("/trace_claim")
async def trace_claim(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("trace_claim", body, client)


@app.post("/find_contradictions")
async def find_contradictions(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("find_contradictions", body, client)


@app.post("/find_datasets")
async def find_datasets(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("find_datasets", body, client)


@app.post("/get_research_status")
async def get_research_status(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("get_research_status", body, client)


@app.post("/get_research_context")
async def get_research_context(request: Request, authorization: Optional[str] = Header(default=None)):
    client = _auth(authorization)
    body = await request.json()
    return _run("get_research_context", body, client)


@app.exception_handler(Exception)
async def _redact_unhandled(request: Request, exc: Exception):
    # Last-resort redaction so an unexpected error never leaks a DSN/path.
    return JSONResponse(status_code=500, content={"detail": svc.safe_error(exc)})
