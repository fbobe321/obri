# ORI01 — Bounded Qualification Pilot: Results

**Date:** 2026-11-18 · **Scope:** Phase-1 narrow pilot, metadata-only, committed
in-repo under `ori/` · **PRD:** docs/PRD_ORI.md · **Decides:** is a NAS-backed
GraphRAG research memory justified by evidence yet?

This is a *measurement*, not a product. The question is whether a structured
research memory **measurably** reduces redundant work and improves OBRI's
decisions, **before** anyone scales it to the NAS/graph-DB architecture in the
PRD. A well-measured "not yet worth scaling" is an acceptable outcome, and is in
fact what the numbers support.

## What was built

| Artifact | Path | Count |
|---|---|---|
| Environment reality report | `ori/ENVIRONMENT_REALITY.md` | — |
| OBRI experiment registry | `ori/registry/experiments.jsonl` | **57 experiments** |
| OBRI findings registry (atomic claims) | `ori/registry/findings.jsonl` | **27 findings** |
| Critical Unknowns Register (seed) | `ori/registry/critical_unknowns.md` | **9 unknowns** |
| External-metadata pilot catalog | `ori/registry/literature.jsonl` | **118 refs** |
| Retrieval + duplicate-work benchmark | `ori/benchmark/` | 14 questions |
| Tests | `tests/test_ori01.py` | 11, all pass |
| Reproducible builders | `ori/registry_build.py`, `ori/ingest/*` | — |

The registries are a provenance-linked SEED parsed from OBRI's own source of
truth (`docs/SCOREBOARD.md` + `experiments/EXP-*/result_*.json` +
`docs/research/*_RESULTS.md`). Every experiment record carries its evidence
class (never upgraded beyond the scoreboard), verdict, key limitation, commit
hash, and the source file path(s) it was extracted from. Negatives are
first-class (e.g. the C. elegans falsified connectome-twin, the IBL01
shared-representation gap, the BWSI-04 structure-insufficiency result).

## Environment reality (the honest constraint)

**No NAS/NFS/CIFS on this host.** `findmnt -t nfs,nfs4,cifs,smb3` is empty; only
local block devices (`<root-dev>` root, `<block-dev>` → `${DATA_ROOT}`, 3.9 TB free)
and tmpfs. The PRD's NAS-tiered storage is an **owner-side** step and is not
attempted here. The pilot's total on-disk footprint is a few hundred KB.

All **7 ingestion APIs are reachable** (OpenAlex, Crossref, Europe PMC — now
re-verified 200, NCBI eutils, bioRxiv, DANDI, Zenodo; + DataCite fallback). The
only gotcha: OpenAlex's `/works/https://doi.org/…` URL form returns 504; the
`doi:` prefix form works. The literature catalog does not depend on OpenAlex.
Full table in `ori/ENVIRONMENT_REALITY.md`.

## Literature catalog — verified vs unverified

Bounded to **only the external references OBRI already cites** (every unique DOI,
DANDI dandiset, and Zenodo record grepped from `docs/` + `experiments/`, after
dropping funder DOIs and deduping Zenodo/DANDI DOIs against their bare records).

- **118 unique external references** (87 DOIs, 28 DANDI dandisets, 3 Zenodo records).
- **117 VERIFIED** via a real API lookup (Crossref 75, DANDI 28, DataCite 11,
  Zenodo 3), each with resolved title/authors/year/venue/type, source API +
  retrieval timestamp, content-hash of the normalized metadata, and the OBRI
  file(s) that cite it. **100/117 carry a license** (26 DANDI datasets CC-BY-4.0,
  1 CC0-1.0, etc.).
- **1 UNVERIFIED** (`10.5061/dryad.dfn2z353h`), which genuinely 404s on **both**
  Crossref and DataCite. It is flagged `status: unverified` with **no fabricated
  metadata** — exactly the required behavior when a lookup fails.

No invented citations, DOIs, or results. Metadata only; no PDF/data downloads;
0.5 s spacing between calls; checkpointed to the jsonl as it went.

## Benchmark: retrieval + duplicate-work detection

Corpus = the 84 registry records (57 experiments + 27 findings). Eval set = 14
realistic OBRI decision questions with **author-determined** ground truth; 4 are
phrased as a *proposed experiment that matches already-done OBRI work*
(duplicate-work detection). Two numpy-only retrievers (no heavy deps, no model
downloads): **BM25** (keyword/lexical) and **TF-IDF cosine** with transparent
domain-synonym query expansion (labeled "semantic-lite" — it is **not** a learned
embedding).

**Overall (hit-rate@k / recall@k, n=14):**

| retriever | hit@1 | hit@3 | hit@5 | recall@5 | MRR |
|---|---|---|---|---|---|
| BM25 (keyword) | 0.79 | 0.86 | 0.93 | 0.82 | 0.84 |
| TF-IDF (semantic-lite) | 0.79 | 0.93 | **1.00** | **0.84** | **0.87** |

**Duplicate-work detection subset (n=4):**

| retriever | hit@1 | hit@3 | hit@5 | recall@5 |
|---|---|---|---|---|
| BM25 (keyword) | **1.00** | 1.00 | 1.00 | 0.83 |
| TF-IDF (semantic-lite) | **1.00** | 1.00 | 1.00 | 0.75 |

### Honest reading of the numbers
- **The structured memory works for its primary purpose.** Every one of the 4
  "proposed experiment" descriptions surfaced the matching prior OBRI work at
  **rank 1** — for *both* retrievers. A researcher about to re-run the C. elegans
  connectome-twin, the MB-wiring-vs-generic test, the MB checkpoint, or the
  EPG-from-connectome prediction would be shown the prior (and in three of four
  cases, *negative*) result immediately.
- **Semantic retrieval does NOT decisively beat keyword on this set.** TF-IDF is
  marginally better on hit@3/hit@5/MRR; BM25 is marginally better on recall@3 and
  on duplicate-detection recall@5. This is a near-tie. On an in-repo registry of
  structured records, a trivial keyword index already captures almost all of the
  value. The measured gain from the semantic layer is small and well within what
  a 14-question set cannot distinguish from noise.
- **Therefore the value measured so far is in STRUCTURING the memory (the
  registries), not in a vector/graph layer on top of it.**

## VERDICT on the PRD scaling question

**Scaling to a NAS-backed GraphRAG is NOT YET justified by the evidence.**

1. The bounded, in-repo, keyword-indexed memory already delivers the load-bearing
   capability (reliable duplicate-work detection + source-linked retrieval of
   prior negatives) at ~100% on the duplicate cases.
2. The semantic retriever does not measurably beat the keyword baseline here, so
   the heavy embedding/graph machinery the full PRD proposes is **unsupported by a
   measured improvement** at this scale.
3. The environment cannot host the NAS tier anyway (owner-side), and the corpus
   (a few hundred KB) is orders of magnitude below where a flat index degrades.

This is the PRD's own stop condition ("don't expand just to grow doc count; no
graph entities that don't improve retrieval/decisions"): keep the structured
registries, index them with keyword/BM25, and **defer** the NAS/vector/graph
build.

### What WOULD make scaling worth it (pre-committed criterion)
Scale only when a **blinded, independently-answered** eval set (not author-tuned)
shows a semantic/graph retriever **beating keyword by a margin whose bootstrap CI
excludes 0** on *either*:
- **source-linked retrieval accuracy** on a larger (≥50-question) decision set, OR
- **preprint↔published duplicate detection** (the PRD's named gate), which this
  in-repo corpus cannot yet exercise (it has almost no near-duplicate pairs);
AND one of:
- corpus growth past the point where keyword recall@k measurably degrades (e.g.
  thousands of external papers after an owner unblocks ingestion), measured first; OR
- a demonstrated multi-hop/graph query (connecting independent evidence) that
  keyword retrieval provably cannot answer.

## Limitations (preserved)
- **Tiny eval set** (14 questions) with **author-determined, non-blinded** ground
  truth — this measures feasibility, not a tuned accuracy number, and must not be
  reported as an independent benchmark (PRD validation-gate discipline).
- **In-repo + metadata-only**; no full text, no graph entities, no vector store.
- **TF-IDF is not a learned embedding** — the "semantic" comparison is a lower
  bound on what a real embedding could do; it is an honest baseline, labeled.
- **The experiment registry is a curated SEED** (57 of ~90 scoreboard rows; the
  most consequential experiments across every program) — not every row is ingested.
- **Single ephemeral container**; indexing-after-interruption and monitoring
  (PRD P6) are out of scope for this pilot.

## Reproduce
```
.venv/bin/python -m ori.ingest.probe_apis          # API reachability
.venv/bin/python -m ori.registry_build             # experiments + findings jsonl
.venv/bin/python -m ori.ingest.build_literature    # literature.jsonl (real lookups)
.venv/bin/python -m ori.benchmark.run_benchmark    # benchmark -> results.json
.venv/bin/python -m pytest tests/test_ori01.py -q  # 11 tests
```
