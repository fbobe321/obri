# ORKB Phase-3 — Full-Corpus Ingestion (metadata + provenance-carrying claims)

**Status:** DONE — the full OBRI research corpus's metadata + extracted claims are ingested into the
existing user-local PostgreSQL `orkb` DB on `.20` (the Phase-2 pilot cluster), idempotently and with
evidence discipline preserved. **Date:** 2026-11-25 · **Owner authorization:** GO after the Phase-2
pilot passed its integrity + retrieval gate (`docs/ORKB_PHASE2_PILOT.md`).

Reuses the Phase-2 schema + ingestion machinery (`orkb/schema.sql`, `orkb/ingest.py`, `orkb/demo.py`,
`orkb/scripts/*`). **No PG reinstall. No schema change to any Phase-2 table/enum/invariant.** One
**additive, reversible** table (`orkb.document`) was added for the prose corpus (see §3). DB data is
NOT in git (lives on `.20` local + NAS backups); only code + the ingestion manifest + this doc are
committed.

---

## 1. What runs where (two stages — parse on `.22`, load on `.20`)

The full corpus lives in the working checkout on `.22`; the DB is on `.20`. So ingestion is split so
that nothing touches the protected `.22` controller services, the frozen receptor-sign run, or the
`.20` forge-train GPU job:

- **Stage A — `orkb/extract_phase3.py`** (runs where the corpus is, `.22`): parses the corpus into one
  content-hashed **manifest** `orkb/phase3_manifest.json` (committed). No DB contact. No bulk data.
- **Stage B — `orkb/ingest_phase3.py`** (runs on `.20`, localhost DB `-h 127.0.0.1 -p 5440 -U orkb`):
  loads the manifest **idempotently** (content-hash dedup), reusing the Phase-2 `source_ref` helper and
  honesty invariants. Then `orkb/ingest.py` (Phase-2 spine) is re-run — also idempotent — so
  `python3 ingest.py && python3 ingest_phase3.py` is the whole corpus load.

Corpus commit pinned in the manifest: `corpus_commit` (git short hash at extraction time). Every row
carries its exact source location (`path`, `locator`, `commit_hash`, `content_hash`).

---

## 2. Final per-table counts (live `orkb` schema on `.20`)

| table | Phase-2 pilot | **Phase-3 full** | what Phase-3 added |
|---|---|---|---|
| publication        | 119  | **119**  | (spine unchanged — external literature) |
| author             | 290  | **290**  | (spine unchanged) |
| dataset            | 35   | **35**   | (spine unchanged — metadata only, incl. DANDI:001075) |
| mechanism (F1–F8)  | 8    | **8**    | (biofidelity registry; tested-vs-untested status) |
| experiment         | 58   | **182**  | +124: on-disk `EXP-*` dirs + review/result-derived stubs |
| measurement        | 57*  | **591**  | +534: `result_*.json` metrics (scores/primary_metric blocks) |
| claim              | 32   | **154**  | +122: SCOREBOARD rows (evidence+status read from cells) |
| review             | 1    | **50**   | +49: all `*_REVIEW*.md` (verdict parsed) |
| document (NEW)     | 0    | **297**  | research notes 144 · experiment notes 101 · memories 33 · decisions 15 · dataset-inspections 4 |
| source_ref         | 587  | **1288** | +701 provenance rows (every claim/review/doc/result file) |
| claim_relationship | 5    | **5**    | contradiction/supersession graph (unchanged) |

\* The pilot's `measurement` had accumulated a duplicate copy (114 rows) because the Phase-2 insert used
`ON CONFLICT DO NOTHING` with no unique target. Phase-3 added a dedup guard (`NOT EXISTS` on
`experiment_id, metric_name`) to `ingest.py` and removed the 57 pre-existing duplicates, so the whole
pipeline is now idempotent.

**Idempotency — CONFIRMED.** Re-running `ingest_phase3.py` a second time reports
`{experiment_stubs:0, documents:0, scoreboard_claims:0, reviews:0, measurements:0, result_source_refs:0}`
— **0 duplicate rows**. Re-running `ingest.py` is likewise stable.

---

## 3. Additive schema (`orkb/schema_phase3.sql`) — reversible

The Phase-2 spine already models publications, datasets, experiments, measurements, claims, reviews and
the provenance graph. The one gap for "recover prior notes/decisions/memories by query" is the large
**prose** corpus, which is neither an external publication nor a single claim. `orkb.document` indexes
it as full-text-searchable **metadata + leading excerpt** (title + id + path + first 4 KB), each with a
`source_ref` and a `source_dataset` tag. It touches no Phase-2 object and is removable with a single
`DROP TABLE orkb.document CASCADE`. **No claims are fabricated from prose** — claims come only from
structured sources (SCOREBOARD cells, findings registry, review verdicts).

---

## 4. Evidence discipline preserved (owner, binding)

- **provenance_type / evidence_class / polarity are READ from the source**, never invented. SCOREBOARD
  `evidence` cell → `provenance_type` (SV→MODEL-PREDICTED, HOBP/causal→MEASURED, qualification→
  LITERATURE-INTERPRETED, else INFERRED); `status` cell → `polarity`.
- **Running/in-flight experiments carry NO verdict.** e.g. `CLM-WORM-RECEPTORSIGN-INPROGRESS` stays
  `provenance_type=MODEL-PREDICTED, polarity=unknown, review_status=in_review` — not promoted. The
  frozen receptor-sign experiment was never contacted; only its already-committed artifacts were read.
- **Negatives are first-class** (12 SCOREBOARD claims polarity=negative; falsified results retained).
- **Contradictions / supersessions preserved** as discoverable edges (claim_relationship).
- **Held-out hygiene:** every row tagged by `source_dataset`; `DANDI:001075` is in the DB as
  **metadata only** (`availability=locally_verified`, no raw data). No held-out raw data ingested.
- **DB honesty invariants intact:** every ingested claim gets a `source_ref` in the same txn (enforced);
  claims default `not_reviewed` (no false `independently_reviewed`).

---

## 5. Representative cited searches (run on `.20`, captured output)

**(1) "evidence that receptor-specific signs improve predictions"** — claims with evidence + review status:
```
CLM-WORM-METRIC-SIGNBLIND          MEASURED         mixed    independently_reviewed  (sign-insensitive metric)
CLM-WORM-RECEPTORSIGN-INPROGRESS   MODEL-PREDICTED  unknown  in_review               (in-flight, NO verdict)
CLM-SB-PL03-v2-1-M3-PARTIAL        MEASURED         mixed    not_reviewed
CLM-SHIU-PRIORART                  LITERATURE-INTERPRETED unknown not_reviewed        (Shiu 2024 prior art)
```

**(2) "which biological mechanisms tested vs untested"** — F1–F8 with representation status:
```
F1 Receptor-specific signaling      partial     | F5 Internal state / learning / plasticity  absent
F3 Realistic neuron dynamics        partial     | F2 Extrasynaptic / neuropeptide            absent
F4 Functional synaptic strengths    partial     | F8 Development / slow processes            absent
F6 Electrical gap junctions         functional  | F7 Sensory / muscular / environment loop   functional/partial
```

**(3) "what contradicts the data-limited conclusion"** — contradiction graph:
```
CLM-WORM-METRIC-SIGNBLIND        --contradicts--> CLM-WORM-RECEPTORSIGN-INPROGRESS
CLM-WORM-BASELINE-BELOW-STIMONLY --contradicts--> CLM-WORM-RECEPTORSIGN-INPROGRESS
```

**(4) Document recovery** "connectome & (insufficient | wiring)" → `docs/research/META_WHAT_WIRING_BUYS.md`
(the cross-cutting wiring-sufficiency thesis), `EXP-CAUSAL2HOP/PROPOSAL_v2.md`, `docs/research/PL18_AXIS_C_PLASTICITY.md`.

**(5) Review-verdict search** "CHANGES-REQUIRED / NO-GO" → EXP-WORM-RECEPTORSIGN
(`CHANGES-REQUIRED -> GO on candidate (b) only`), EXP-CAUSAL2HOP (`CHANGES-REQUIRED`), and the parsed
verdicts of 45/49 reviews (the other 4 retain their `artifact_path` for lookup).

**Exact recall** `EXP-CELEGANS01` → `status=done_pending_review, verdict=negative, 1 doc, 1 review`.

---

## 6. Backup / restore (refreshed + verified)

- `scripts/backup.sh`: `pg_dump -Fc` → `${BACKUP_DIR}/orkb/orkb_20261125_141150.dump` (610 KB, hard NFS).
- `scripts/restore_test.sh` (now also checks the `document` table): restored into scratch DB
  `orkb_restore_test` and asserted **all 11 tables' row counts match live** (publication 119, author 290,
  dataset 35, mechanism 8, experiment 182, measurement 591, claim 154, review 50, source_ref 1288,
  claim_relationship 5, document 297 — all MATCH), then dropped the scratch DB. Live DB untouched.

---

## 7. Excluded (metadata + facts only — never ingested)

- **~27k tool-agent JSON artifacts** — operational traces, not scientific records.
- **All multi-TB NWB / EM / calcium bulk data** — referenced via `dataset`/`source_ref` only.
- **Vendored third-party docs** (`external/venv`, `site-packages`, `node_modules`, `dist-info`, `build`)
  — 212 numpy/torch/pynwb LICENSE/README files that a naive `rglob('*.md')` swept in were filtered out.
- **The held-out raw `DANDI:001075`** stays the sole held-out truth — metadata only in the DB.

---

## 8. Readiness for Phase 5 (harness ↔ KB integration): **GO**

The KB now answers, by query with evidence + review discipline: prior experiments (182), papers (119),
datasets (35), the F1–F8 mechanism-status registry, 154 provenance-carrying claims, 50 review verdicts,
the contradiction graph, and 297 full-text-recoverable research documents. Idempotent re-ingestion means
the harness can **auto-ingest reviewed results** by re-running the manifest pipeline (0 duplicates), and
**query the KB before launching an experiment** (prior-art / "tested-vs-untested" / contradiction checks).
Recommended Phase-5 adds: a thin query API over these searches, a user-level nightly `backup.sh` cron,
and an incremental re-extract on commit. Still deferred (unchanged): pgvector/semantic until the
pre-committed blinded ≥50-Q criterion (ARCHITECTURE §6) is met.
