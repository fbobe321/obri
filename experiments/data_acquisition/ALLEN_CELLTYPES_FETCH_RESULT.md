# Allen Cell Types Fetch Result — B1 Individual-Neuron Corpus

**Date:** 2026-11-27 · **Workstream:** A (biological-data acquisition) · **Supports:** P0/P1 B1
benchmark (EXP-MAMM-NEURON01 / EXP-RECON-01).
**Run mode:** CPU + network only. No GPU, no agents, bounded. Direct RMA / `well_known_file`
HTTP routes against `api.brain-map.org` (AllenSDK bypassed — its import chain is broken in the venv).
**Fetcher:** `experiments/data_acquisition/fetch_allen_celltypes.py`
**Catalog (manifest):** `experiments/data_acquisition/allen_celltypes_catalog.json`
**Raw data:** `data/raw/allen_celltypes/` — **gitignored, NOT committed** (`.gitignore:51`).

---

## Headline

- **30 / 30 cells fetched with the FULL TRIPLE** — ephys NWB + reconstructed morphology SWC +
  published all-active biophysical model (fit.json). **0 partial, 0 failures.**
- **Total corpus: 2.099 GB** (budget cap 3.5 GB — **not hit**). All 30 cells, no truncation.
- Every asset verified and sha256-recorded: NWB by HDF5 magic (`\x89HDF\r\n\x1a\n`) + size floor,
  SWC non-empty, fit.json valid-JSON.
- **Corpus is READY for B1** — supplies both the published-model reproduce-ceiling anchor and the
  cross-cell, cross-type sample the leave-out-cell × leave-out-protocol-class generalization curve
  and population-template claim require.

---

## What was fetched (per cell, 3 assets)

| Asset | File | Route (direct HTTP) | Verify |
|---|---|---|---|
| Ephys NWB (main) | `{sid}_ephys.nwb` | RMA `Specimen → ephys_result → well_known_files[NWBDownload] → download_link` | HDF5 magic + ≥1 MB |
| Morphology SWC | `{sid}_recon.swc` | `/api/v2/well_known_file_download/{swc_wkf_id}` | non-empty |
| All-active model | `{sid}_allactive_fit.json` | RMA `NeuronalModel → well_known_files[NeuronalModelParameters] → download_link` | valid JSON |

**NWB size distribution (n=30):** min 19 MB · median 69 MB · max 119 MB (the Allen processed
CellTypesCache sweeps holding the step/ramp/noise battery — the ~0.8 GB raw EphysResult NWB is
**not** fetched, matching the §A3 plan). SWC ≈ 0.1–0.6 MB, fit.json ≈ 5.7 KB.

## Corpus composition (type diversity for leave-out-cell statistics)

- **Cre-lines (12):** Sst 5 · Rorb 5 · Htr3a 5 · Pvalb 4 · Nr5a1 3 · Scnn1a-Tg3 2 · Scnn1a-Tg2 1 ·
  Gad2 1 · Rbp4 1 · Ntsr1 1 · Slc17a6 1 · Cux2 1. Both broad classes present
  (inhibitory Pvalb/Sst/Htr3a/Gad2 ≈ 15; excitatory ≈ 15).
- **Cortical layers:** L1 1 · L2/3 10 · L4 8 · L5 10 · L6a 1.
- **Reconstruction type:** full (axon+dendrite) 16 · dendrite-only 14.

## Failures

**None.** All 30 queued cells resolved all three assets on the first run; no retries exhausted,
no verification rejections, no `.part` leftovers, budget not reached. The previously
partially-fetched pilot cell 333604946 (SWC + fit.json only) was completed with its ephys NWB
(64.6 MB) this run.

## Readiness for B1

**READY — both hard gaps identified in the §A3 scout are now closed:**

1. **Reproduce-ceiling present.** All 30 cells ship a published all-active model (`fit.json`),
   so the REPRODUCE-FIRST anchor (PRIOR_ART.md §2) can be run per cell.
2. **Cross-cell / cross-type statistics possible.** 30 mouse cells across 12 cre-lines, 5 layers,
   and both reconstruction types give the leave-out-**cell** replication the generalization *curve*
   and calibrated-identifiability endpoints need — well beyond the N=2 held human cells (which have
   no published model and cannot anchor the benchmark).

The corpus supports both the **reproduce-ceiling** leg and the **population-template** claim. N can
extend toward 50 from the remaining 77 all-active cells if the B1 power analysis
(`EXP-RECON-01_R4_POWER_GATE.md`) requires; the fetcher is resumable and re-runs only on missing
cells.

## Provenance / discipline

- Published **open Allen data only**, under the **Allen Institute Terms of Use** (non-commercial,
  citation-required). Cite: **Allen Cell Types Database** (celltypes.brain-map.org).
- No GPU, no agents, no S3 bulk sync — per-cell streaming over documented RMA / well_known_file
  routes. Raw NWB/SWC/model data **gitignored, never committed**; only this `.md`, the catalog
  JSON, the fetcher, and the updated queue are committed. `${DATA_ROOT}` headroom confirmed (3.8 TB free).
- Boundary held: availability of a published Allen model is a **reproduce target**, not an OBRI
  reconstruction result.
