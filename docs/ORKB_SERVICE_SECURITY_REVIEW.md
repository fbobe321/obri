# ORKB Service — Security Review (Stage-1 Private Prototype)

**Date:** 2026-11-25. **Scope:** the MCP server + REST API that wrap the read-only ORKB tool layer
(`orkb/service/{mcp_server,rest_api,service_common}.py`). **Verdict: GO for Stage-1 private use**
(localhost/private network, OBRI's own authenticated agents). **NO-GO for any public exposure**
without the Stage-2/3 work in §5 — owner-gated.

The design principle is **defence in depth**: every protection has at least two independent layers,
so a single mistake does not open the database.

---

## 1. Attack surface → mitigation

| # | Attack surface | Mitigation (and where) | Proven |
|---|----------------|------------------------|--------|
| A1 | **Write / data tampering** (INSERT/UPDATE/DELETE/DDL) | (1) DB role `orkb_ro` has SELECT-only grants, no write/DDL/sequence/function privilege; (2) psycopg2 session pinned `readonly=True`; (3) the service registry exposes **only** the 6 read tools + context package — there is literally **no** write handler or SQL passthrough to call. | role verified in `ORKB_SERVICE_TOOLS.md` (INSERT/UPDATE/CREATE rejected at both layers); registry has 7 read tools, 0 write |
| A2 | **SQL injection** | Every query in `tools.py` is parameterized (`%s`); free text only reaches `websearch_to_tsquery` / a sanitized `[a-z0-9]`-token `to_tsquery` — user text can never become SQL or tsquery syntax. No string-built SQL anywhere. The service adds schema validation (type/enum/length) **before** the call. | code audit of `tools.py`; `_validate_args` rejects unknown keys/types |
| A3 | **Arbitrary-SQL endpoint** | Not built. There is no "run SQL" tool in the registry and no path that accepts SQL. | registry enumerates 7 fixed tools |
| A4 | **Unauthenticated access** | Bearer-token auth on every tool call; **fail-closed** — no token configured ⇒ all calls 401 (REST) / server won't start (MCP). | REST no-token → **401**; REST no-token-configured → **auth_configured:false, 401**; MCP no-token → **refuses to start (exit 2)** |
| A5 | **Credential theft from source / git** | No token is hardcoded; tokens come from env or the gitignored `orkb_service.config`. `.gitignore` excludes `orkb_service.config`, `*.token`, `logs/`. The DSN carries no password (localhost trust-auth / `~/.pgpass`). | `.gitignore` entries added; only `*.example` is tracked |
| A6 | **Secret / internal-path leakage in responses or errors** | `tools.py` emits only repo-relative citation paths (never absolute FS paths or the DSN). The service adds a redaction net: `safe_error()` scrubs `host=/port=/user=/password=/dbname=` and `/home/${DATA_ROOT}//root/` paths and collapses psycopg/connection errors to a generic message; a FastAPI catch-all handler redacts any unhandled error. | redaction test: DSN+password+`${DATA_ROOT}` string → `"internal tool error (details logged server-side)"` |
| A7 | **Resource exhaustion / DoS** | (1) Per-client token-bucket rate limit (default 60/min, burst 20) → HTTP 429; (2) per-call wall-clock timeout (default 20 s) → HTTP 504; (3) DB `statement_timeout` (15 s) inside `tools.py`; (4) `HARD_ROW_CAP=200` on every result set; (5) input length cap (`MAX_QUERY_LEN=2000`). | rate-limit test: burst 3 → req 4,5 = **HTTP 429** |
| A8 | **Public network exposure** | REST binds `127.0.0.1` only (hard-coded in `run_rest_api.sh`, never `0.0.0.0`); MCP uses stdio (no socket at all). No domain, no hosting, no public port. | bind check: `LISTEN 127.0.0.1:8733`; `0.0.0.0:8733` **not** present |
| A9 | **Over-broad / malformed input** | Strict per-tool JSON-Schema validation: unknown args rejected (400), wrong types rejected, `filters.kind` constrained to an enum, integer bounds clamped, strings length-capped. | REST bad-arg (`{"bogus":1}`) → **HTTP 400** |
| A10 | **Fabricated evidence / hallucinated citations** | The tool contract returns `evidence_status="insufficient"` with an explicit note and **no** citation when nothing matches; MEASURED vs MODEL-PREDICTED(UNREVIEWED) is labelled on every claim so a consumer cannot mistake an OBRI prediction for a biological measurement. | 34/34 benchmark incl. 4 "insufficient" cases (Penrose, CRISPR drive, banana bread, Mars soil) |
| A11 | **Privilege escalation via the service process** | The service never connects as the `orkb` superuser; it imports a module that connects only as `orkb_ro`. Even a full RCE in the service process reaches the DB only as a read-only role. | `tools.py` DSN uses `user=orkb_ro`; superuser never referenced |
| A12 | **Access blind spot** | Every call is access-logged (timestamp, transport, client, tool, status, latency) to stderr + a gitignored logfile. **Argument values are never logged** (no query text / secret persistence). | log line observed: `transport=rest client=default tool=get_evidence status=ok latency_ms=3.7` |

---

## 2. Trust boundaries

1. **Client ↔ transport:** untrusted client input crosses here. Gated by auth → rate-limit →
   schema validation before any tool runs.
2. **Service ↔ tool layer:** the service calls fixed Python functions by name from a closed
   registry; it never forwards raw SQL or arbitrary attributes.
3. **Tool layer ↔ Postgres:** crossed only as `orkb_ro`, read-only session, parameterized,
   bounded. This is the hard security perimeter — even if layers 1–2 failed, the DB role still
   permits only SELECT.

---

## 3. What is deliberately NOT exposed

- No arbitrary-SQL tool, no write/update/delete/ingest tool, no schema-introspection dump.
- No raw DB credentials, DSN, or absolute filesystem paths in any response or error.
- No public endpoint, domain, or `0.0.0.0` bind. No outbound calls.
- No unreviewed-content *filter* is applied yet (private Stage 1 intentionally serves the full
  internal corpus, including UNREVIEWED predictions, to OBRI's own agents — **clearly labelled**).
  That filter is a Stage-3 requirement (§5).

---

## 4. Residual risks (private Stage 1)

- **R1 — stdio MCP auth is lightweight.** On stdio the parent process controls the child; the token
  check is a secondary gate, and a local user who can exec the server and read the env already has
  local access. *Acceptable* for a single-tenant private box; for a networked MCP transport (SSE/HTTP)
  the bearer header + TLS in §5 become mandatory.
- **R2 — token management is minimal.** Tokens are static, no rotation/expiry, equal-privilege.
  Compare is constant-time (`hmac.compare_digest`), but there is no per-tool scoping yet. *Top
  residual risk.* Mitigate before Stage 2 with per-client scopes + rotation.
- **R3 — rate-limit state is in-memory & per-process.** Multiple workers would each hold a separate
  bucket; run a single worker (as the launcher does) or move to a shared store for multi-worker.
- **R4 — no TLS / mutual auth** (not needed for localhost; required the moment traffic leaves the
  host — see §5).
- **R5 — logs persist client names + tool names.** No argument values are logged, but access
  patterns are; the logfile is gitignored and local-only. Rotate/retain per policy before Stage 2.
- **R6 — content-level disclosure.** The private corpus contains non-redistributable third-party
  fragments and unreviewed predictions; safe **only** because access is OBRI-internal. Any widening
  of the audience requires the curated-subset filter (§5) first.

None of R1–R6 permits writing to or corrupting ORKB, and none leaks DB credentials — they bound
*who may read what*, which is exactly the Stage-2/3 gating decision reserved for the owner.

---

## 5. Recommendation for eventual internet deployment (owner-gated)

**Do not expose publicly as-is.** A defensible path, in order:

1. **Stage 2 — controlled research access (private network / tunnel, selected collaborators):**
   - Serve a **separate, reviewed, read-only collection** — apply the already-available filter
     fields: exclude `review_status != independently_reviewed`, exclude `document` prose/memories,
     exclude non-redistributable third-party content, strip internal locators.
   - Put the REST API behind a reverse proxy terminating **TLS**; add per-client **scoped** tokens
     with **rotation/expiry**; move rate-limit + access logs to a shared, retained store; add
     alerting on 401/429 spikes.
   - Keep the DB `orkb_ro` role and the localhost DB bind unchanged; the proxy, not Postgres, faces
     the network.
2. **Stage 3 — public scientific knowledge service:** publish **only** the curated reviewed subset
   via the public API + MCP + a human-browsable portal; independent security review + a data-license
   audit of every published citation first; abuse/quarantine controls; a clear MEASURED-vs-PREDICTED
   disclaimer surfaced in the UI.

Public-exposure, hosting, and domain decisions remain **owner-gated** per the director decision and
are explicitly **out of scope** for this prototype. This build changes nothing about the frozen
receptor-sign run, the .22 controller, the .20 forge-train, the ingestion pipeline, or any ORKB
record; it is read-only and localhost/private only.
