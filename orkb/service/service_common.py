#!/usr/bin/env python3
"""ORKB service — shared layer for the MCP server and the REST API.

This module is the SINGLE place that:
  * loads the read-only tool backend (``orkb/service/tools.py`` in production;
    swappable via ``ORKB_TOOLS_MODULE`` for off-.20 tests),
  * declares the SIX read-only tools + the context-package as a registry with
    JSON-Schema input schemas (for MCP ``tools/list`` discovery and REST docs),
  * enforces the binding security controls that wrap the tool layer:
      - bearer-token authentication (tokens from env / gitignored config — never
        hardcoded; the server fails closed if no token is configured),
      - per-client token-bucket rate limiting,
      - a wall-clock per-call timeout (defence-in-depth over the DB
        statement_timeout already set inside tools.py),
      - access logging (client + tool + status + latency; NEVER argument values
        or secrets),
      - input validation against the schema (type/enum/length/limit clamp),
      - error + response redaction (no DSN, credential, or absolute filesystem
        path ever leaves the process).

It opens NO network socket itself; the transports (MCP stdio, REST/uvicorn) do,
and both bind to localhost only. It NEVER connects to Postgres as anything other
than what ``tools.py`` uses (the ``orkb_ro`` read-only role). There is no
arbitrary-SQL path and no write path anywhere in the registry.
"""
from __future__ import annotations

import importlib
import json
import logging
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from typing import Any, Callable, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

# ---------------------------------------------------------------------------
# Config (all from env / gitignored file — NO secret is hardcoded here)
# ---------------------------------------------------------------------------
TOOLS_MODULE_NAME = os.environ.get("ORKB_TOOLS_MODULE", "tools")
CONFIG_PATH = os.environ.get(
    "ORKB_SERVICE_CONFIG", os.path.join(HERE, "orkb_service.config")
)
# per-client rate limit (requests per minute) + burst
RATE_PER_MIN = float(os.environ.get("ORKB_RATE_PER_MIN", "60"))
RATE_BURST = float(os.environ.get("ORKB_RATE_BURST", "20"))
# wall-clock cap on a single tool call (seconds); DB statement_timeout is inside tools.py
CALL_TIMEOUT_S = float(os.environ.get("ORKB_CALL_TIMEOUT_S", "20"))
MAX_QUERY_LEN = int(os.environ.get("ORKB_MAX_QUERY_LEN", "2000"))
LOG_PATH = os.environ.get("ORKB_ACCESS_LOG", os.path.join(HERE, "logs", "access.log"))

# ---------------------------------------------------------------------------
# Access logging — client/tool/status/latency only; never argument values
# ---------------------------------------------------------------------------
_log = logging.getLogger("orkb.service.access")
_log.setLevel(logging.INFO)
if not _log.handlers:
    _fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    _sh = logging.StreamHandler(sys.stderr)
    _sh.setFormatter(_fmt)
    _log.addHandler(_sh)
    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        _fh = logging.FileHandler(LOG_PATH)
        _fh.setFormatter(_fmt)
        _log.addHandler(_fh)
    except OSError:
        pass  # stderr logging still works if the file handler can't be created


def access_log(client: str, tool: str, status: str, latency_ms: float,
               transport: str, extra: str = "") -> None:
    # Argument VALUES are deliberately not logged (avoid persisting query text /
    # any secret). Only the tool name, arg KEYS count, and outcome.
    _log.info("transport=%s client=%s tool=%s status=%s latency_ms=%.1f %s",
              transport, client, tool, status, latency_ms, extra)


# ---------------------------------------------------------------------------
# Backend loader — wraps orkb/service/tools.py (NEVER reimplements the tools)
# ---------------------------------------------------------------------------
_backend = None


def backend():
    """Import and cache the read-only tool backend module.

    Production: ``tools`` (orkb/service/tools.py) → psycopg2 as ``orkb_ro``.
    Off-.20 tests: set ``ORKB_TOOLS_MODULE=fixture_tools`` (sqlite test double).
    Either way the server wraps a module that exposes the 7 tool callables; the
    server adds auth/limits/logging/validation around them and nothing else.
    """
    global _backend
    if _backend is None:
        _backend = importlib.import_module(TOOLS_MODULE_NAME)
    return _backend


# ---------------------------------------------------------------------------
# Authentication — bearer tokens from env / gitignored config; fail closed
# ---------------------------------------------------------------------------
class AuthError(Exception):
    pass


def _load_tokens() -> Dict[str, str]:
    """Return {token_value: client_name}. Sources (merged):
      * env ORKB_SERVICE_TOKEN           -> client "default"
      * env ORKB_SERVICE_TOKENS          -> "name:token,name2:token2"
      * JSON config file (ORKB_SERVICE_CONFIG): {"tokens": {"name": "token"}}
    The config file is gitignored; no token is ever stored in source.
    """
    tokens: Dict[str, str] = {}
    single = os.environ.get("ORKB_SERVICE_TOKEN")
    if single:
        tokens[single] = "default"
    multi = os.environ.get("ORKB_SERVICE_TOKENS", "")
    for pair in multi.split(","):
        pair = pair.strip()
        if ":" in pair:
            name, tok = pair.split(":", 1)
            if tok.strip():
                tokens[tok.strip()] = name.strip() or "client"
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH) as f:
                cfg = json.load(f)
            for name, tok in (cfg.get("tokens") or {}).items():
                if tok:
                    tokens[str(tok)] = str(name)
        except (OSError, ValueError):
            pass
    return tokens


def authenticate(authorization_header: Optional[str]) -> str:
    """Validate a bearer token, return the client name. Raises AuthError.

    Fails CLOSED: if no tokens are configured at all, every request is rejected
    (the server must be given a token via env/config to serve anything).
    """
    tokens = _load_tokens()
    if not tokens:
        raise AuthError("server has no credentials configured (fail-closed)")
    if not authorization_header:
        raise AuthError("missing Authorization bearer token")
    header = authorization_header.strip()
    if header.lower().startswith("bearer "):
        presented = header[7:].strip()
    else:
        presented = header
    # constant-time-ish compare against each configured token
    import hmac
    for tok, name in tokens.items():
        if hmac.compare_digest(presented, tok):
            return name
    raise AuthError("invalid bearer token")


# ---------------------------------------------------------------------------
# Rate limiting — per-client token bucket
# ---------------------------------------------------------------------------
class RateLimiter:
    def __init__(self, per_min: float, burst: float):
        self.rate = per_min / 60.0  # tokens per second
        self.burst = burst
        self._buckets: Dict[str, Tuple[float, float]] = {}  # client -> (tokens, last_ts)
        self._lock = threading.Lock()

    def allow(self, client: str) -> bool:
        now = time.monotonic()
        with self._lock:
            tokens, last = self._buckets.get(client, (self.burst, now))
            tokens = min(self.burst, tokens + (now - last) * self.rate)
            if tokens < 1.0:
                self._buckets[client] = (tokens, now)
                return False
            self._buckets[client] = (tokens - 1.0, now)
            return True


_rate_limiter = RateLimiter(RATE_PER_MIN, RATE_BURST)


def rate_check(client: str) -> bool:
    return _rate_limiter.allow(client)


# ---------------------------------------------------------------------------
# Redaction — defence-in-depth so no secret / internal path ever leaks out
# ---------------------------------------------------------------------------
_REDACT_PATTERNS = [
    re.compile(r"password=\S+", re.I),
    re.compile(r"host=\S+"),
    re.compile(r"port=\d+"),
    re.compile(r"dbname=\S+"),
    re.compile(r"user=\S+"),
    re.compile(r"/home/\S+"),
    re.compile(r"${DATA_ROOT}/\S+"),       # absolute internal filesystem paths
    re.compile(r"/root/\S+"),
]


def safe_error(exc: Exception) -> str:
    """Generic, redacted client-facing error string. Full detail is logged
    internally only."""
    msg = str(exc)
    for pat in _REDACT_PATTERNS:
        msg = pat.sub("[redacted]", msg)
    # Never echo a psycopg / DSN blob; collapse to a generic class.
    low = msg.lower()
    if "password" in low or "dsn" in low or "psycopg" in low or "connection" in low:
        return "internal tool error (details logged server-side)"
    return msg[:300]


# ---------------------------------------------------------------------------
# Tool registry — the 6 tools + context package, with JSON-Schema input schemas
# ---------------------------------------------------------------------------
_KIND_ENUM = ["claim", "experiment", "publication", "mechanism", "dataset", "document"]


def _validate_args(schema: Dict[str, Any], args: Dict[str, Any]) -> Dict[str, Any]:
    """Minimal, strict validation against the tool's input schema. Rejects
    unknown keys, wrong types, over-long strings; clamps integer bounds."""
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    props = schema["properties"]
    for key in args:
        if key not in props:
            raise ValueError(f"unknown argument '{key}'")
    for req in schema.get("required", []):
        if req not in args or args[req] in (None, ""):
            raise ValueError(f"missing required argument '{req}'")
    out: Dict[str, Any] = {}
    for key, spec in props.items():
        if key not in args or args[key] is None:
            continue
        val = args[key]
        t = spec.get("type")
        if t == "string":
            if not isinstance(val, str):
                raise ValueError(f"'{key}' must be a string")
            if len(val) > MAX_QUERY_LEN:
                raise ValueError(f"'{key}' exceeds max length {MAX_QUERY_LEN}")
            out[key] = val
        elif t == "integer":
            if isinstance(val, bool) or not isinstance(val, int):
                raise ValueError(f"'{key}' must be an integer")
            lo, hi = spec.get("minimum", 1), spec.get("maximum", 200)
            out[key] = max(lo, min(val, hi))
        elif t == "object":
            if not isinstance(val, dict):
                raise ValueError(f"'{key}' must be an object")
            sub = spec.get("properties", {})
            clean: Dict[str, Any] = {}
            for k, v in val.items():
                if k not in sub:
                    raise ValueError(f"unknown filter '{k}'")
                if v is None:
                    continue
                if "enum" in sub[k] and v not in sub[k]["enum"]:
                    raise ValueError(f"filter '{k}' must be one of {sub[k]['enum']}")
                if not isinstance(v, str):
                    raise ValueError(f"filter '{k}' must be a string")
                clean[k] = v
            out[key] = clean
        else:
            out[key] = val
    return out


# Each entry: description + JSON-Schema input + the backend attribute name.
TOOL_SPECS: Dict[str, Dict[str, Any]] = {
    "search_research": {
        "description": (
            "Full-text search across ORKB claims/experiments/publications/"
            "mechanisms/datasets/documents. Ranked, provenance-labelled results "
            "with persistent IDs. Read-only."),
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "free-text search query"},
                "filters": {
                    "type": "object",
                    "description": "optional filters",
                    "properties": {
                        "kind": {"type": "string", "enum": _KIND_ENUM},
                        "provenance_type": {"type": "string"},
                        "polarity": {"type": "string"},
                        "review_status": {"type": "string"},
                    },
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
            },
            "required": ["query"],
        },
    },
    "get_evidence": {
        "description": (
            "Return claims matching a topic (or an exact claim id) WITH their "
            "exact source_ref citations and evidence status. Says 'insufficient' "
            "and invents nothing when empty."),
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_or_topic": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 10},
            },
            "required": ["claim_or_topic"],
        },
    },
    "trace_claim": {
        "description": (
            "Follow a claim's depends_on/supersedes edges down to its primary "
            "measurements, labelling each step MEASURED vs INHERITED-ASSUMPTION."),
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string"},
                "max_depth": {"type": "integer", "minimum": 1, "maximum": 32, "default": 8},
            },
            "required": ["claim_id"],
        },
    },
    "find_contradictions": {
        "description": (
            "Find conflicting experiments/interpretations for a topic via "
            "'contradicts' edges. Both sides preserved, provenance labelled."),
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
            },
            "required": ["topic"],
        },
    },
    "find_datasets": {
        "description": (
            "Datasets relevant to a topic with their measurement limitations "
            "(availability, access conditions, modality, license)."),
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
            },
            "required": ["topic"],
        },
    },
    "get_research_status": {
        "description": (
            "Reviewed conclusions + open questions for a topic. Running "
            "experiments are surfaced separately and carry NO verdict."),
        "input_schema": {
            "type": "object",
            "properties": {
                "topic": {"type": "string"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 20},
            },
            "required": ["topic"],
        },
    },
    "get_research_context": {
        "description": (
            "'Everything OBRI knows about mechanism X' within a token budget: "
            "supporting papers + results + contradictions + open questions."),
        "input_schema": {
            "type": "object",
            "properties": {
                "mechanism": {"type": "string"},
                "token_budget": {"type": "integer", "minimum": 200, "maximum": 20000,
                                 "default": 2000},
            },
            "required": ["mechanism"],
        },
    },
}

TOOL_NAMES = list(TOOL_SPECS.keys())

_executor = ThreadPoolExecutor(max_workers=8)


def list_tools() -> List[Dict[str, Any]]:
    """MCP/REST discovery payload."""
    return [
        {"name": name, "description": spec["description"],
         "inputSchema": spec["input_schema"]}
        for name, spec in TOOL_SPECS.items()
    ]


def call_tool(name: str, arguments: Dict[str, Any], *, client: str,
              transport: str) -> Dict[str, Any]:
    """Validate + rate-limit + run one tool call against the read-only backend.

    Auth is handled by the transport BEFORE this is called (``client`` is the
    authenticated client name). This function enforces rate-limit, schema
    validation, the wall-clock timeout, and error redaction.
    """
    t0 = time.monotonic()
    if name not in TOOL_SPECS:
        access_log(client, name, "unknown_tool", 0.0, transport)
        raise ValueError(f"unknown tool '{name}'")
    if not rate_check(client):
        access_log(client, name, "rate_limited", 0.0, transport)
        raise AuthError("rate limit exceeded")  # caller maps to 429
    spec = TOOL_SPECS[name]
    try:
        clean = _validate_args(spec["input_schema"], arguments or {})
    except ValueError as e:
        access_log(client, name, "bad_request", 0.0, transport)
        raise
    fn: Callable[..., Dict[str, Any]] = getattr(backend(), name)
    try:
        future = _executor.submit(fn, **clean)
        result = future.result(timeout=CALL_TIMEOUT_S)
    except FutureTimeout:
        access_log(client, name, "timeout", (time.monotonic() - t0) * 1000, transport)
        raise TimeoutError("tool call exceeded time budget")
    except Exception as e:  # noqa: BLE001
        # Log full detail server-side; return a redacted message to the client.
        _log.error("transport=%s client=%s tool=%s EXCEPTION %r", transport, client, name, e)
        access_log(client, name, "error", (time.monotonic() - t0) * 1000, transport)
        raise RuntimeError(safe_error(e))
    latency = (time.monotonic() - t0) * 1000
    access_log(client, name, "ok", latency, transport,
               extra=f"count={result.get('count', result.get('evidence_status',''))}")
    return result
