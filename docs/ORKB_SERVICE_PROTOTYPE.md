# ORKB Agent-Accessible Service — Stage-1 PRIVATE Prototype (MCP + REST)

**Status:** built + 2-client tested (2026-11-25). **Local/private only — nothing exposed publicly.**
Implements `docs/OBRI_DIRECTOR_DECISION_2026-11-25_ORKB_SERVICE.md` Stage 1, on top of the
director-audited read-only tool layer (`orkb/service/tools.py`, 34/34 benchmark, `orkb_ro` role).

This prototype **wraps** the existing tools — it reimplements no tool logic, opens no write path,
and exposes no arbitrary-SQL endpoint. Two transports (an MCP stdio server and a FastAPI REST API)
share **one** security + tool-registry layer.

---

## 1. Architecture

```
          ┌──────────────────────────────┐        ┌──────────────────────────────┐
 client → │ mcp_server.py  (MCP stdio)   │        │ rest_api.py (FastAPI/uvicorn)│ ← client
          │  JSON-RPC: initialize,       │        │  POST /<tool>, /tools,       │
          │  tools/list, tools/call      │        │  /healthz                    │
          └───────────────┬──────────────┘        └───────────────┬──────────────┘
                          │        both import the SAME layer      │
                          └──────────────┬────────────────────────┘
                                         ▼
                        service_common.py  (shared, no network)
                        • backend loader (ORKB_TOOLS_MODULE)
                        • tool registry + JSON-Schema input schemas
                        • AUTH (bearer, env/gitignored config, fail-closed)
                        • per-client token-bucket RATE LIMIT
                        • per-call wall-clock TIMEOUT
                        • ACCESS LOG (client/tool/status/latency only)
                        • input VALIDATION + error/response REDACTION
                                         ▼
                        orkb/service/tools.py  (UNCHANGED, read-only)
                        • psycopg2 as role `orkb_ro` (SELECT-only)
                        • session pinned read-only + statement_timeout
                        • parameterized queries only
                                         ▼
                        ORKB PostgreSQL on .20 (localhost:5432, DB orkb)
```

**Files (all committed; secrets are NOT):**

| File | Role |
|------|------|
| `orkb/service/service_common.py` | shared tool registry + all security controls |
| `orkb/service/mcp_server.py` | MCP stdio server (dependency-free JSON-RPC) |
| `orkb/service/rest_api.py` | FastAPI REST API |
| `orkb/service/run_mcp_server.sh` / `run_rest_api.sh` | launchers (REST binds 127.0.0.1) |
| `orkb/service/orkb_service.config.example` | auth-config template (real file gitignored) |
| `orkb/service/fixture_tools.py` | **off-.20 test double** (sqlite, real rows) — NOT production |
| `orkb/service/clients/mcp_client_demo.py` | independent client #1 (MCP stdio) |
| `orkb/service/clients/rest_client_demo.py` | independent client #2 (python-requests) |

### Production vs off-box backend

The server wraps whatever module `ORKB_TOOLS_MODULE` names (default `tools`).

- **Production (on .20):** `ORKB_TOOLS_MODULE=tools` → the audited `orkb/service/tools.py`
  → psycopg2 as `orkb_ro` → the live ORKB. This is the real, unchanged tool layer.
- **Off-.20 dev/CI (e.g. the .22 build box, where the .20 DB is firewalled off):**
  `ORKB_TOOLS_MODULE=fixture_tools` → a sqlite test double seeded with a dozen **real** ORKB rows
  (same persistent IDs + citations as the live-corpus benchmark). This exercises the server plumbing
  (auth, rate-limit, read-only transport, structured output, MEASURED-vs-MODEL-PREDICTED labels,
  citations, "insufficient") without the live DB. The 2-client transcripts below use this backend;
  the live-corpus **34/34** validation belongs to `tools.py` and is re-run on .20 with
  `validate_benchmark.py`.

---

## 2. Install & run (on .20, private)

```bash
cd orkb/service

# 0. (once) create the read-only role on the live DB
${ORKB_DATA_DIR}/pgenv/bin/psql -h 127.0.0.1 -p 5440 -U orkb -d orkb -v ON_ERROR_STOP=1 \
  -f role_orkb_ro.sql

# 1. configure auth (NEVER commit this file; it is gitignored)
cp orkb_service.config.example orkb_service.config
python3 -c 'import secrets;print(secrets.token_urlsafe(32))'   # paste into the config tokens

# 2a. REST API — localhost only
./run_rest_api.sh                      # -> http://127.0.0.1:8733  (ORKB_TOOLS_MODULE=tools)

# 2b. MCP server — launched by an MCP client (stdio); or manually:
ORKB_SERVICE_TOKEN=... ./run_mcp_server.sh
```

Dependencies: `fastapi`, `uvicorn`, `psycopg2` (already present in the ORKB pgenv on .20);
`requests` for the REST client. The MCP server uses **no** third-party MCP SDK — it speaks the MCP
stdio JSON-RPC protocol directly, so it has no extra install footprint.

---

## 3. Tool discovery

Both transports expose the same 7 tools with JSON-Schema input schemas.

- **MCP:** `tools/list` → `[{name, description, inputSchema}, ...]`.
- **REST:** `GET /tools` (auth required) → the same list; FastAPI also serves OpenAPI at `/docs`.

Tools: `search_research`, `get_evidence`, `trace_claim`, `find_contradictions`, `find_datasets`,
`get_research_status`, `get_research_context`. Every result carries persistent IDs,
`provenance_type`/`evidence_status`, `review_status`, and a derived `evidence_label`
(`MEASURED (published/biological)` vs `MODEL-PREDICTED (OBRI, UNREVIEWED)` …). Empty matches return
`evidence_status="insufficient"` with no invented citation.

### MCP client config snippet (for an agent that speaks MCP)

```json
{ "mcpServers": { "orkb-research": {
    "command": "python3",
    "args": ["orkb/service/mcp_server.py"],
    "env": { "ORKB_SERVICE_TOKEN": "<token>", "ORKB_TOOLS_MODULE": "tools",
             "ORKB_RO_DSN": "host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro" } } } }
```

---

## 4. Authentication

- Bearer token. REST: `Authorization: Bearer <token>`. MCP: token in the `initialize` params
  (`params.auth.token`).
- Tokens come from env (`ORKB_SERVICE_TOKEN`, or `ORKB_SERVICE_TOKENS="name:tok,..."`) or the
  gitignored JSON config (`orkb_service.config` → `{"tokens": {"client": "tok"}}`). **No token is
  ever hardcoded or committed.** The client *name* drives per-client rate-limits + access logs.
- **Fail-closed:** with no token configured, the REST API rejects every tool call (401) and the MCP
  server refuses to start.

---

## 5. Example query, answered identically via BOTH clients

**Question:** *"What evidence supports receptor-specific signaling in C. elegans, and which
competing explanations remain unresolved?"*

### Client #1 — MCP (stdio), real transcript

```
initialize -> {"name": "orkb-research", "version": "0.1.0"}
tools/list -> [search_research, get_evidence, trace_claim, find_contradictions,
               find_datasets, get_research_status, get_research_context]

[get_evidence] status=ok count=4
  - CLM-WORM-RECEPTORSIGN-INPROGRESS  [MODEL-PREDICTED (OBRI, UNREVIEWED)]
      cite: docs/research/EXP-WORM-RECEPTORSIGN.md:first-hop held-out eval
  - CLM-WORM-BASELINE-BELOW-STIMONLY  [MEASURED (published/biological)]
      cite: docs/research/CELEGANS01_RESULTS.md:held-out baseline comparison
  - CLM-F-CELEGANS01-FALSIFIED       [MEASURED (published/biological)]
      cite: docs/research/CELEGANS01_RESULTS.md:CELEGANS01 held-out falsification
  - CLM-F-AXIS-C                     [MODEL-PREDICTED (OBRI, UNREVIEWED)]
[find_contradictions] status=ok count=1
  - CLM-WORM-BASELINE-BELOW-STIMONLY ⟷ CLM-WORM-RECEPTORSIGN-INPROGRESS
[get_research_status] status=ok
  reviewed: EXP-CELEGANS01 verdict=negative — the negative is real and robust ...
  running (NO verdict): EXP-WORM-RECEPTORSIGN — carries no verdict
  open question: OQ-RECEPTORSIGN-BEYOND-FIRSTHOP
```

### Client #2 — REST (python-requests), real transcript

```
healthz -> {status: ok, tools: 7, auth_configured: True, backend: fixture_tools}
tools   -> [search_research, get_evidence, trace_claim, find_contradictions,
            find_datasets, get_research_status, get_research_context]
no-token request      -> HTTP 401
bad-argument request  -> HTTP 400

[get_evidence] status=ok count=4   (identical IDs + citations + labels as MCP)
  CLM-WORM-RECEPTORSIGN-INPROGRESS [MODEL-PREDICTED (OBRI, UNREVIEWED)]  cite: docs/research/EXP-WORM-RECEPTORSIGN.md
  CLM-WORM-BASELINE-BELOW-STIMONLY [MEASURED (published/biological)]     cite: docs/research/CELEGANS01_RESULTS.md
[find_contradictions] count=1  CLM-WORM-BASELINE-BELOW-STIMONLY <-> CLM-WORM-RECEPTORSIGN-INPROGRESS
[get_research_status] reviewed EXP-CELEGANS01 (negative); running EXP-WORM-RECEPTORSIGN (no verdict)
```

**Both transports return the SAME evidence-backed answer:** the support for receptor-specific
signaling is a **bounded, UNREVIEWED model-predicted** result (`CLM-WORM-RECEPTORSIGN-INPROGRESS`,
cited to `EXP-WORM-RECEPTORSIGN.md`); the **competing, unresolved** explanation is the **MEASURED,
independently-reviewed negative** `CLM-WORM-BASELINE-BELOW-STIMONLY` (connectome-only < stim-only,
cited to `CELEGANS01_RESULTS.md`), surfaced as a `contradicts` edge, while `EXP-WORM-RECEPTORSIGN`
is still running and **carries no verdict**. The MEASURED-vs-MODEL-PREDICTED line is explicit on
every claim, and no citation is invented.

---

## 6. Running the 2-client test yourself

```bash
cd orkb/service
export ORKB_TOOLS_MODULE=fixture_tools          # off-.20; use 'tools' on .20
export ORKB_SERVICE_TOKEN=$(python3 -c 'import secrets;print(secrets.token_urlsafe(32))')

# Client #1 (MCP) — spawns the server over stdio itself:
python3 clients/mcp_client_demo.py

# Client #2 (REST) — start localhost server, run client, stop server:
python3 -m uvicorn rest_api:app --host 127.0.0.1 --port 8733 --no-access-log & SRV=$!
sleep 2
ORKB_API_URL=http://127.0.0.1:8733 python3 clients/rest_client_demo.py
kill $SRV
```

See `docs/ORKB_SERVICE_SECURITY_REVIEW.md` for the attack-surface analysis and the proofs of
read-only / auth / rate-limit / fail-closed / redaction / localhost-only.

---

## 7. LIVE SMOKE-RUN ON .20 (2026-11-25)

The §5 two-client transcripts above were produced off-box (on the .22 build host) against the
`fixture_tools` sqlite test double, because .20's Postgres (`localhost:5432`) is firewalled off from
.22. This section closes that one gap: **the same committed service, run on .20 against the LIVE
ORKB corpus** (`ORKB_TOOLS_MODULE=tools` → psycopg2 as `orkb_ro` → `localhost:5432`). Deploy +
verify + teardown only; nothing was reimplemented and nothing is exposed publicly.

**Deployment (non-disruptive):** the committed `orkb/service/*.py` were rsynced to a scratch dir on
.20 (`${ORKB_DATA_DIR}/service_smoke/`, **not** a git checkout — the .20 `.` checkout is
stale + dirty, so it was left untouched). A `--system-site-packages` venv was built from the
existing ORKB `pgenv` Python 3.15 (inherits `psycopg2` 2.9.13); `fastapi`/`uvicorn`/`requests` were
`pip install`ed user-local (no sudo). The bearer token was generated at runtime into a gitignore-safe
scratch file (`chmod 600`, shredded at teardown) and passed via `ORKB_SERVICE_TOKEN` — **never
hardcoded, never committed**. The `orkb_ro` role already existed (no DB role change). Backend
confirmed live: `claim 184, experiment 185, publication 127, mechanism 8, dataset 36, document 297,
source_ref 1361, claim_relationship 34, review 50` (vs the fixture's ~dozen rows).

### 7.1 REST API vs LIVE corpus (bound 127.0.0.1:8733, `backend=tools`)

```
healthz -> {"status":"ok","service":"orkb-research","tools":7,"auth_configured":true,"backend":"tools"}
ss -ltn -> LISTEN 127.0.0.1:8733   (NO 0.0.0.0)

QUESTION: evidence for receptor-specific signaling in C. elegans + unresolved competing explanations

[get_evidence] status=ok count=1
  - CLM-WORM-RECEPTORSIGN-INPROGRESS  [MODEL-PREDICTED (OBRI, UNREVIEWED)]
      "Whether receptor-specific synaptic signs improve held-out C. elegans functional prediction
       is an OPEN, in-progress question ..."
      cite: experiments/EXP-WORM/RECEPTOR_SIGN_VERDICT_PLAN.md
            :Status: PRE-BUILD ONLY; no verdict from the live partial run
[find_contradictions] status=ok count=3   (richer than the fixture's 1 — live edges)
  - CLM-WORM-METRIC-SIGNBLIND        ⟷ CLM-WORM-RECEPTORSIGN-INPROGRESS
        a null may be a metric-blindness artifact, not biology (ADD_MEASURED_PROPERTY_REVIEW.md)
  - CLM-WORM-BASELINE-BELOW-STIMONLY ⟷ CLM-WORM-RECEPTORSIGN-INPROGRESS
        connectome-only below trivial stim-only (ADD_MEASURED_PROPERTY_REVIEW.md MAJOR-3)
  - CLM-DISCREP-SIGN-VS-OBRI         ⟷ CLM-SHIU-SIGN-PREDICTED-NT
        OBRI receptor-grounded POSTSYNAPTIC sign vs Shiu predicted PRESYNAPTIC-NT sign + zero-baseline
[get_research_status topic="receptor sign"] status=ok
  reviewed/surfaced: EXP-WORM-RECEPTORSIGN ; running (NO verdict): EXP-WORM-RECEPTORSIGN
[get_research_status topic="receptor sign worm C. elegans connectome"] status=insufficient
  (honest live "insufficient" — no fabricated citation; A10 holds on live)
```

**Live answer (same shape via both transports):** the only evidence *for* receptor-specific signaling
is the **bounded, UNREVIEWED model-predicted** `CLM-WORM-RECEPTORSIGN-INPROGRESS`, cited to the LIVE
`experiments/EXP-WORM/RECEPTOR_SIGN_VERDICT_PLAN.md` whose own locator reads **"PRE-BUILD ONLY; no
verdict from the live partial run"**. The **unresolved competing explanations** are the three live
`contradicts` edges — a MEASURED metric-blindness caveat (`CLM-WORM-METRIC-SIGNBLIND`), the MEASURED
connectome-only-below-stim-only baseline (`CLM-WORM-BASELINE-BELOW-STIMONLY`), and the OBRI-vs-Shiu
sign-convention discrepancy. Every claim carries its MEASURED-vs-MODEL-PREDICTED label and no citation
is invented. (The live corpus is richer than the fixture: 3 contradiction edges, not 1.)

### 7.2 MCP stdio server vs LIVE corpus

```
initialize -> {"name":"orkb-research","version":"0.1.0"}
tools/list -> [search_research, get_evidence, trace_claim, find_contradictions,
               find_datasets, get_research_status, get_research_context]   (7)
tools/call get_evidence -> status=ok count=1 isError=False
  - CLM-WORM-RECEPTORSIGN-INPROGRESS [MODEL-PREDICTED (OBRI, UNREVIEWED)]
      cite: experiments/EXP-WORM/RECEPTOR_SIGN_VERDICT_PLAN.md
            :Status: PRE-BUILD ONLY; no verdict from the live partial run
tools/call find_contradictions -> status=ok count=3   (same 3 live edges as REST)
```
Both transports return the SAME live-cited, identically-labelled answer. MCP is stdio-only — it opens
no network listener at all.

### 7.3 Security re-checks AGAINST LIVE (on .20)

| Control | Result on .20 / live |
|---------|----------------------|
| **Auth 401** (REST, no token) | `HTTP 401` |
| **Bad-arg 400** (REST, unknown key) | `HTTP 400` |
| **Rate-limit 429** (REST, burst of 30 rapid) | `14×200` then `16×429` — token bucket trips |
| **Localhost-only** | `ss -ltn` = `LISTEN 127.0.0.1:8733`; **no `0.0.0.0`**; MCP = no socket |
| **MCP bad-token** | `initialize -> error "unauthorized: invalid bearer token"` |
| **MCP no-token-configured** | server refuses to start, **exit 2** (fail-closed) |
| **Write rejected (`orkb_ro`)** | `INSERT` → `permission denied for table claim`; `UPDATE` → `permission denied for table claim`; `CREATE TABLE` → `permission denied for schema orkb` (all `InsufficientPrivilege`) |

### 7.4 Teardown — no listener left

Both servers were stopped. Post-teardown on .20: `ss -ltn` shows **no `:8733` listener** and
`pgrep` finds **no leftover `uvicorn`/`mcp_server` process**. The ORKB DB and its own listener are
untouched — `127.0.0.1:5432` still `LISTEN`, `orkb_ro` still reads `claim count: 184`. The runtime
bearer-token file was shredded; no `orkb_service.config` or token remains on disk; no secret committed.

**Verdict: GO — the Stage-1 PRIVATE prototype is complete and working on the LIVE ORKB corpus on
.20.** MCP + REST both serve the live corpus with one live-cited, MEASURED-vs-MODEL-PREDICTED answer;
all security controls (401 / 400 / 429 / localhost-only / fail-closed / read-only write-reject) hold
against live; servers stopped with no listener left behind. Local/private only — nothing exposed
publicly; public exposure remains owner-gated per `docs/ORKB_SERVICE_SECURITY_REVIEW.md` §5.
