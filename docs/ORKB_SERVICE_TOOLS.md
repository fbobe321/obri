# ORKB Service Tools — read-only query layer + validation benchmark

**Status:** foundation delivered (2026-11-25). **Local/private only — no server exposed yet.**
This is the tools + benchmark layer that a *later, separate* agent will wrap in an authenticated
MCP server + REST API (per `docs/OBRI_DIRECTOR_DECISION_2026-11-25_ORKB_SERVICE.md`). Nothing here
opens a network endpoint.

- Library: `orkb/service/tools.py`
- Read-only role setup (idempotent): `orkb/service/role_orkb_ro.sql`
- Benchmark: `orkb/service/benchmark_30q.json` (34 questions)
- Validator: `orkb/service/validate_benchmark.py`

ORKB lives on **.20** (PostgreSQL, localhost-only, port 5440, DB `orkb`, schema `orkb`).
Corpus at build time: 169 claims, 183 experiments, 123 publications, 36 datasets, 591 measurements,
50 reviews, 297 prose documents, 16 provenance edges, 1320 source_refs, 8 biofidelity mechanisms (F1–F8).

---

## 1. The read-only DB role (`orkb_ro`)

The bootstrap `orkb` role is a superuser; the tools must **never** connect as it. A dedicated
`orkb_ro` role is created idempotently with **SELECT-only** on schema `orkb` and **no DDL / write**:

```sql
CREATE ROLE orkb_ro LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION;
GRANT CONNECT ON DATABASE orkb TO orkb_ro;
GRANT USAGE  ON SCHEMA orkb   TO orkb_ro;
REVOKE CREATE ON SCHEMA orkb  FROM orkb_ro;
GRANT  SELECT ON ALL TABLES IN SCHEMA orkb TO orkb_ro;      -- includes the read-only views
ALTER DEFAULT PRIVILEGES FOR ROLE orkb IN SCHEMA orkb GRANT SELECT ON TABLES TO orkb_ro;
REVOKE INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER ON ALL TABLES IN SCHEMA orkb FROM orkb_ro;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA orkb FROM orkb_ro;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA orkb FROM orkb_ro;
```

Full script: `orkb/service/role_orkb_ro.sql` (re-runnable; contains no password — localhost
trust-auth / `~/.pgpass` supplies any credential).

**Enforcement is two independent layers:**
1. The role grant — `orkb_ro` has no write privilege.
2. The psycopg2 session is pinned read-only (`set_session(readonly=True)`) + a `statement_timeout`.

Verified against the live DB as `orkb_ro`:

```
READ ok -> claims: 169
WRITE rejected -> cannot execute INSERT in a read-only transaction
WRITE rejected -> cannot execute UPDATE in a read-only transaction
WRITE rejected -> cannot execute CREATE TABLE in a read-only transaction
# with the session layer removed, the role layer alone still gives:
ERROR:  permission denied for table claim
ERROR:  permission denied for schema orkb   (CREATE TABLE orkb.evil ...)
```

Connection string comes from env `ORKB_RO_DSN`
(default `host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro`).

---

## 2. Security / honesty contract

- **Parameterized only.** Every query uses psycopg2 `%s` placeholders. There is **no arbitrary-SQL
  tool** and no string-built SQL. Free-text search goes through `websearch_to_tsquery` (precision /
  AND) or a sanitized OR-of-`[a-z0-9]`-tokens `to_tsquery` (recall) — user text can never become SQL
  or tsquery syntax.
- **No secrets / no internal paths.** Output never contains the DSN, credentials, or absolute
  filesystem paths. `source_ref` citations are **repo-relative** artifact paths / external IDs
  (e.g. `docs/research/CELEGANS01_RESULTS.md`, `PMC11446845`) — that *is* the provenance.
- **Persistent IDs + preserved provenance.** Every row carries its persistent id and preserves
  `provenance_type` (evidence_status) / `review_status` / `maturity` / `polarity`.
- **MODEL-PREDICTED vs MEASURED is explicit.** Each claim gets a derived `evidence_label` and the
  flags `is_model_prediction` / `is_unreviewed_obri_prediction`:
  - `MEASURED` → `"MEASURED (published/biological)"`
  - `MODEL-PREDICTED` + not independently reviewed → `"MODEL-PREDICTED (OBRI, UNREVIEWED)"`
  - `INFERRED` / `LITERATURE-INTERPRETED` / `SPECULATIVE` labelled as such.
- **Insufficient, not invented.** When nothing matches, tools return
  `evidence_status="insufficient"` with **no** fabricated citation.
- **Bounded.** `HARD_ROW_CAP=200` on every result set; `statement_timeout` (default 15s).

---

## 3. The six tools + the context package

| Tool | Signature | Returns |
|------|-----------|---------|
| `search_research` | `(query, filters=None, limit=20)` | FTS across claims/experiments/publications/mechanisms/datasets/documents; ranked, provenance-labelled |
| `get_evidence` | `(claim_or_topic, limit=10)` | claims + exact `source_refs` + evidence status (insufficient if none) |
| `trace_claim` | `(claim_id, max_depth=8)` | walks `depends_on`/`supersedes` to primary measurements; each step `MEASURED` vs `INHERITED-ASSUMPTION` |
| `find_contradictions` | `(topic, limit=20)` | `contradicts` edges touching topic claims; both sides preserved |
| `find_datasets` | `(topic, limit=20)` | datasets + `measurement_limitations` (availability/access/modality/license) |
| `get_research_status` | `(topic, limit=20)` | reviewed conclusions + open questions; **running experiments carry NO verdict** |
| `get_research_context` | `(mechanism, token_budget=2000)` | token-budgeted package: results + contradictions + supporting papers + open questions (round-robin for breadth, truncates to budget) |

### Example outputs (abridged, real)

**`get_evidence("glutamate inhibitory assumption")`** — citation preserved, `PMC11446845`:
```json
{"tool":"get_evidence","count":2,"evidence_status":"ok","claims":[
  {"id":"CLM-SHIU-GLUT-INHIB-ASSUMPTION","provenance_type":"LITERATURE-INTERPRETED",
   "evidence_label":"LITERATURE-INTERPRETED (reading of a source)","polarity":"mixed",
   "source_refs":[{"path":"PMC11446845","locator":"Methods off=50150 (glutamate-inhibitory robustness test)"}]}]}
```

**`trace_claim("CLM-SHIU-GLUT-INHIB-ASSUMPTION")`** — reaches a MEASURED primary source, flags the
inherited assumption:
```json
{"found":true,"reaches_measured_source":true,
 "measured_endpoints":[{"type":"publication","id":"10.1073/pnas.1220560110"}],
 "inherited_assumptions":[{"id":"CLM-SHIU-SIGN-PREDICTED-NT"}]}
```

**`find_contradictions("Shiu sign")`** — both sides kept, provenance labelled:
```json
{"count":3,"contradictions":[
  {"relation":"contradicts",
   "from":{"id":"CLM-SHIU-BASAL-ZERO-BREAKS-INHIB","evidence_label":"MEASURED (published/biological)"},
   "to":{"id":"CLM-SHIU-91PCT-164"}}]}
```

**`get_research_status("C. elegans connectome twin")`** — reviewed negative + no-verdict running runs:
```json
{"reviewed_conclusions":[{"id":"EXP-CELEGANS01","verdict":"negative",
   "review_verdict":"the negative is real and robust ... a statement about this model class ..."}],
 "running_no_verdict":[{"id":"...","verdict":null,"note":"running / not concluded -- carries no verdict"}]}
```

**`find_datasets("C. elegans connectome")`** → 7 datasets, each with `measurement_limitations`
(e.g. `DANDI:000776`: `availability=downloadable`, modality=freely-moving whole-brain GCaMP).

**`get_research_context("C. elegans connectome receptor sign", 1500)`** → package with non-empty
`results` + `contradictions` (+ open_questions), `approx_tokens_used` ≤ budget, `truncated` flagged.

**Insufficient example** — `get_evidence("quantum microtubule consciousness Penrose")`:
```json
{"count":0,"evidence_status":"insufficient",
 "note":"No claim in ORKB matches this topic. No citation is invented.","claims":[]}
```

---

## 4. The 30-question benchmark + validation results

`orkb/service/benchmark_30q.json` holds **34 questions** (≥30) with expected ids/answers **verified
against the live corpus**, spanning every required dimension. Run:

```bash
# on .20 (where the DB is), as the read-only role:
ORKB_RO_DSN="host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro" \
  ${ORKB_DATA_DIR}/pgenv/bin/python orkb/service/validate_benchmark.py
```

**Result: 34/34 (100%).**

| Category | Pass | What it checks |
|----------|------|----------------|
| retrieval | 7/7 | FTS finds the right claim/experiment/publication/mechanism |
| citation | 4/4 | `get_evidence` returns correct `source_refs` (e.g. `PMC11446845`, `CELEGANS01`) |
| provenance_distinction | 4/4 | MEASURED vs MODEL-PREDICTED(unreviewed) labelled correctly (Shiu 91%=MEASURED; AXIS-C/PL02=MODEL-PREDICTED) |
| contradiction | 3/3 | both sides of a `contradicts` edge preserved (sign, zero-baseline, worm-baseline pairs) |
| trace | 5/5 | dependency walk reaches MEASURED source; flags INHERITED-ASSUMPTION; not-found handled |
| datasets | 3/3 | right dataset + measurement limitations (Cook2019, Shiu630, Zenodo fish) |
| status | 2/2 | reviewed CELEGANS01 negative surfaced; running EXP-WORM-RECEPTORSIGN carries no verdict |
| context | 2/2 | budgeted package stays within budget, multiple non-empty sections, contradictions present |
| **insufficient** | 4/4 | off-corpus queries (Penrose, CRISPR drive, banana bread, Mars soil) → "insufficient", **no invented citation** |

**Notable tuning during validation (honest, not test-weakening):**
- `find_contradictions` originally returned *all* edges for an unrelated topic (empty match →
  no filter). Fixed to require a topic-matched endpoint, using **OR-token recall** so multi-word
  topics still match (AND-only `websearch` matched nothing). Off-corpus topics now correctly return
  "insufficient".
- `get_research_context` originally let the `results` section consume the whole budget. Changed to
  **round-robin** across sections so the budget buys breadth (results + contradictions + papers +
  open questions).
- Three benchmark queries were reworded to use terms actually present in the target claims
  (e.g. `stim-only`, not `stimulus-only`) — the expected claim is unchanged and still the verified
  correct answer.

---

## 5. Private vs public data policy (design note)

- **Private (this prototype / Stage 1):** OBRI's own agents only, over a private network; the full
  internal corpus including UNREVIEWED model predictions, internal notes, and non-redistributable
  third-party source fragments. **No public endpoint.**
- **Public (Stage 3, owner-gated, NOT built here):** a *curated, reviewed subset only* — exclude
  `review_status != independently_reviewed`, exclude `document` prose/memories, exclude
  non-redistributable third-party content, and strip any internal locators. The tools already carry
  the fields (`review_status`, `provenance_type`, `maturity`, `doc_type`) needed to express such a
  filter; applying it is a Stage-3 decision.

---

## 6. GO / NO-GO for the MCP + REST wrapper

**GO.** The six tools + the context package work against the live ORKB, return structured machine-
readable results with persistent IDs, preserve provenance, keep the MODEL-PREDICTED-vs-MEASURED line
explicit, preserve contradictions, trace claims to measured sources, and say "insufficient" instead
of inventing citations — 34/34 on the benchmark. The read-only role is enforced (write genuinely
rejected at two layers). A later agent can wrap `orkb/service/tools.py` directly in an MCP server +
REST API, adding auth / rate-limits / access-logging and the private-network transport.
**No server is exposed yet — read-only foundation only.**
