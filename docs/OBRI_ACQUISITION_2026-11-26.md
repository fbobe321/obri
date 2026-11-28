# OBRI Persistent Data Acquisition — pipeline + Batch-1 (owner directive 2026-11-26)

**Directive:** "Continue downloading publicly accessible, relevant datasets... Prioritize processed data... Verify and catalog everything... Keep acquisition independent of experiment design... Download incrementally, with checkpoints and resumable transfers. The weekly AI usage limit should not prevent an already-approved Python downloader from collecting open data. Establish a persistent, LLM-free acquisition queue covering DANDI 001623, 000981, 000692... Start with selected processed assets, not entire multi-hundred-gigabyte collections. Keep the copper-boundary dataset access-blocked, continue everything else."

This is a **separate pipeline from experiment design.** It acquires + verifies + catalogs open data regardless of whether any experiment is designed to consume it yet.

## The pipeline (LLM-free, resumable, checkpointed)
`experiments/data_acquisition/acquire.py` — a plain Python worker (no LLM calls), launched detached from the main-thread shell. Per asset:
1. **Resolve** the DANDI asset (REST API → asset_id → download endpoint → S3).
2. **Download** streaming to `${OBRI_DATA_DIR}/dandi/<dandiset>/<path>`, **resumable** via HTTP Range; guards against redirect-dropped-Range by requiring `206` and restarting clean on `200` (prevents silent corruption).
3. **Verify** — size + **sha256** + HDF5 magic + NWB structure peek (h5py).
4. **Processed-check** — reports whether a `processing` group exists and which modules (the owner's processed-first priority).
5. **Catalog** — append to `catalog.json` (sha256, size, structure, subject, timestamp); idempotent: verified assets are skipped on re-run.
6. **Budget** — `ACQUIRE_BUDGET_GB` caps bytes per run (default 6); stops cleanly and resumes next launch.

Queue: `experiments/data_acquisition/acquire_queue.json` — `assets` (active batch) + `pending` (staged open targets). Extend by moving `pending` → `assets`. Copper-boundary (Dryad 4707115) stays OUT (401 access-blocked). Data lives under `${OBRI_DATA_DIR}/` and is **never committed** (only code + catalog + registry are).

## Batch-1 result (2026-11-26, ran LLM-free under the weekly AI limit)
**DANDI:000981 — "Whole-brain chemosensory responses of both C. elegans sexes"** (Current Biology 2026, doi:10.1016/j.cub.2026.08.040, **CC-BY-4.0**). 47 assets / 82.3 GB total. Downloaded the **4 smallest** (processed-first, both sexes), **4/4 verified, 5.01 GB**:

| asset | MB | sha256 verified | processing modules |
|---|---|---|---|
| sub-20220630-h6 | 1200.4 | ✓ | CalciumActivity, NeuroPAL |
| sub-20220630-h7 | 1232.4 | ✓ | CalciumActivity, NeuroPAL |
| sub-20220428-m1 | 1284.9 | ✓ | CalciumActivity, NeuroPAL |
| sub-20220701-m1 | 1296.3 | ✓ | CalciumActivity, NeuroPAL |

All four contain **processed** content (not raw-only like 001623): `CalciumActivity` + `NeuroPAL` processing modules, a top-level `/stimulus` group (chemosensory delivery), and NeuroPAL subject identity. h6/h7 are a same-session hermaphrodite pair; m1 assets add male + sex-dimorphism coverage.

### COMPLETE (2026-11-26, owner GO — all 47 assets)
After the storage-durability prerequisite was resolved (`.22` is the fleet store-exporter; end-to-end fleet read/scp verified — see `docs/OBRI_FLEET_CONNECTIVITY_2026-11-26.md`), the full dataset was acquired: **47/47 verified, 82.27 GB, all processed (CalciumActivity+NeuroPAL), 22 hermaphrodite + 25 male, 47 unique sha256 (no duplicates), zero failures.** Storage-health guard active throughout (free held ~4.1 TB). Data at `${OBRI_DATA_DIR}/dandi/000981/`, fleet-accessible, never committed.

### Batch-2 (2026-11-26, supervisor-wake expansion, ran LLM-free)
Expanded the 000981 corpus by **8 more smallest-first assets (~10.7 GB)** → **12/12 verified total, 15.73 GB, all processed, balanced 6 hermaphrodite + 6 male.** Self-imposed budget cap (owner had not set one): ~10 GB/batch, holding ~16 GB of 47 assets (≈ half the dataset deferred to owner's expansion decision). **000692** metadata-peeked via DANDI `variableMeasured` = `ProcessingModule`+`PlaneSegmentation` (NOT raw-only), but at 9 GB/file it is lower-priority than 000981's 1.2–2.8 GB files; staged, not downloaded.

**Scientific relevance (noted, NOT an experiment commitment):** this is a **chemosensory stimulus→response, both-sexes, many-animals** corpus — the same endpoint family (stimulus→response transitions, individual/sex variation) the Continuous-Execution directive flagged as under-tested. Experiment design remains a separate activity; this batch just makes the data available + verified.

### DANDI:000692 pilot → value verdict: HOLD at pilot (do NOT expand)
Owner GO: acquire smallest 000692 asset, verify processed traces, compare value vs ORKB before expanding. **Pilot done** (`sub-231013-01`, 8.5 GB, verified): processing = CalciumActivity (`SignalCalciumImResponseSeries` 1645 tp × 147 neurons) + NeuroPAL — processed traces confirmed present. **But the dandiset is *"Whole-brain SPONTANEOUS GCaMP activity with NeuroPAL... of semi-restricted worms"* — `/stimulus` is EMPTY, no behavior module**, 9 animals. **Verdict: REDUNDANT value.** It is spontaneous/observational only — the category OBRI has already characterized (converges on the low-rank Flavell trap + the answered cross-animal amplitude marginal); it offers no stimulus→response (unlike 000981) and no neural↔behavior (unlike 000776). **→ Do NOT download the remaining 8 assets (~72 GB).** The 1 verified pilot asset is kept as a provenance sample. This is the design-first discipline applied to acquisition: don't hoard redundant raw-heavy spontaneous data.

## ORKB registration (staged)
`orkb/sources/docs/ri/DATASET_REGISTRY.json` updated with **DANDI:000981** (`availability: locally_verified`, 4/47 assets verified, evidence_ref → catalog.json). Takes effect on the next reviewed `ingest_datasets` run on `.20` (ORKB :5432 is LAN-local, not reachable from the cloud container; registration is idempotent content-hash UPSERT). No scientific *claim* was promoted — this is a dataset/source record only.

## Honesty invariants
Calcium ≠ voltage/spikes; NeuroPAL = identity not wiring; a verified download ≠ a validated experiment; "processed present" is a structure peek, not a QC of trace quality. Acquisition is decoupled from — and makes no commitment about — any future experiment.

## Pending (open, staged; not yet downloaded)
- **DANDI:000981** remaining 43 assets (1.3–2.8 GB each) — stage in batches after first-4 confirm.
- **DANDI:000692** 9 assets (~8.5–9.4 GB, raw-heavy) — peek one for processed ROI traces before committing bytes.
- **DANDI:001623** — ACCESS-BLOCKED-FOR-ENDPOINT (open deposit raw-only; derived data = owner-gated Kato-lab request).
- **Copper-boundary (Dryad 4707115)** — ACCESS-BLOCKED (401); owner browser-download is the unblock.
