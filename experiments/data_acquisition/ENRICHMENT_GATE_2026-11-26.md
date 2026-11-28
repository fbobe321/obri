# Enrichment Acquisition Gate — Measured-Physiology Datasets (2026-11-26)

Agent F (WP-D, data enrichment). Bounded VERIFY-access/license/semantics gate for datasets that
could enrich OBRI's synaptic-reconstruction work. Only SMALL processed samples acquired; no
bulk/raw downloads. ORKB (:5432 on .20) unreachable from this container — staged registration
written to `datasets_to_register.json` (entry `ALLEN:CellTypes`), apply on .20 via `register_orkb.py`.

## Context / what F1 needs
OBRI has established (reviewed, in ORKB) that synaptic weight (M4), STP (M5), and electrical
coupling coefficient (M6) are largely NOT predictable from cell *type* in Allen SynPhys. F1 asks
whether RICHER MEASURED biology — morphology, receptor expression, molecular state, intrinsic
ephys — explains more. Target = datasets that supply those richer per-cell predictors with ground
truth.

## Ranked findings

| # | Dataset | What it MEASURES (→ map) | Access / auth | License | Small-tier size | Fit note |
|---|---------|--------------------------|---------------|---------|-----------------|----------|
| 1 | **Allen Cell Types Database** | per-cell patch-clamp **intrinsic ephys** (rheobase, input R, tau, sag, AP threshold/trough/peak, upstroke:downstroke, adaptation, F-I slope) + **morphology** metrics (bifurcations, stems, euclidean dist, contraction) + Cre `line_name` (molecular proxy) + biophys/GLIF model flags → **M1 + morphology + molecular** | **No auth.** RMA API `api.brain-map.org/api/v2/data/query.json` (`model::EphysFeature`, `model::ApiCellTypesSpecimenDetail`); also AllenSDK `CellTypesCache` | Allen Institute Terms of Use — research/non-commercial, attribution, no commercial redistribution | ~3.0 MB (2 CSVs) **ACQUIRED+VERIFIED** | **Top fit.** Directly supplies measured intrinsic + morphology that SynPhys cells lack; standing API, trivially refreshable |
| 2 | **Patch-seq (Scala 2020 / Gouwens; mouse cortex)** | same cells with **ephys + morphology + transcriptome** (1221 QC-passed neurons; 78/90 t-types) → M1 + morphology + **full molecular** | Open. Extracted ephys features + read counts on GitHub `berenslab/mini-atlas`; NWB traces in DANDI; FASTQ in NeMO | BICCN **CC-BY-ND 4.0** (ND = no derivatives — flag for any redistributed processed table) | feature/readcount tables ~tens of MB (NOT downloaded); raw FASTQ/NWB = GB-scale, avoid | Adds the **molecular** axis (true transcriptome, not just Cre line) aligned to ephys+morph — the one predictor Allen Cell Types only proxies. ND license is a redistribution caveat |
| 3 | **Gap-junction / electrical-coupling physiology (2nd dataset)** | measured coupling conductance / coeff → M6 | — | — | — | **No standing open DB found beyond SynPhys.** Measured coupling values live in paper supplements, not a queryable open resource. A 2nd-dataset M6 confirmation would need per-paper supplement curation; NOT a cheap acquire. Finding: SynPhys remains the main open measured electrical-coupling source |
| 4 | **IUPHAR/BPS Guide to PHARMACOLOGY** | curated receptor/ion-channel biophysical+pharmacological reference params (families, conductances, kinetics; reversal potentials sparser) → **M1 reference priors** | No auth; bulk CSV/TSV/ZIP at `guidetopharmacology.org/download.jsp` (v2026.1) | **CC-BY-SA 4.0** + ODbL (ShareAlike) | ZIP/CSV small (MB) | Reference/curated priors (not per-cell ground truth) — useful to parameterize M1 channel/receptor models, not to *test* type-predictability. Keep as a reference lookup, lower priority than 1–2 |

## What was acquired + verified (target #1 only)
Path `${OBRI_DATA_DIR}/allen_cell_types/` (NOT committed — data stays local):
- `allen_ephys_features.csv` — 2336 cells × 56 intrinsic-ephys cols — 1,594,331 B — sha256 `f2b23607fbfac549b9808c7763903a40d3005b3631cb319cabd1d66ed06b6ea7`
- `allen_specimen_detail.csv` — 2333 cells × 54 cols (species, `line_name`, morphology metrics, model flags) — 1,396,393 B — sha256 `1a520bf1a1c1c9f5033262313923c3083b248aaf1f8b050d2e0f2414cd29840d`
- raw JSON (`ephys_features_raw.json`, `specimen_detail_raw.json`) retained locally; checksums in `_acquire_meta.json`

Verification: RMA `success=true`, `total_rows` 2336 / 2333; both CSVs reopened and column-verified;
join confirmed `specimen_detail.specimen__id == ephys.specimen_id` → **2333/2336** overlap (clean
1:1; 3 ephys cells lack specimen detail). Composition: **1920 mouse + 413 human**; **667 cells carry
a morphology reconstruction** (richest multimodal subset).

## Access / license flags
- **Allen Cell Types**: open, no auth, STANDING API (easy refresh). License = Allen Terms of Use:
  research/non-commercial, attribution required, **no commercial redistribution** — fine for OBRI
  internal research; do not redistribute commercially.
- **Patch-seq (BICCN)**: **CC-BY-ND 4.0** — No-Derivatives clause is a redistribution flag if a
  processed/derived table were ever published; internal analysis is fine. Raw tiers are GB-scale — do
  not bulk download.
- **IUPHAR**: **CC-BY-SA 4.0 / ODbL** — ShareAlike obligation if redistributed.
- **Gap-junction 2nd source**: none open/standing found.

## TOP-2 ACQUIRE-NEXT
1. **Deepen Allen Cell Types (already acquired) — next: pull the matched morphology SWC + any
   per-cell transcriptomic labels for the 667-reconstruction subset.** Justification: no auth, cheap,
   standing API, and it already gives measured intrinsic + morphology — the exact richer predictors
   SynPhys lacks. The 667 multimodal cells are the natural first F1 test set. (Still avoid raw NWB
   sweeps.)
2. **Patch-seq extracted feature + transcriptomic-readcount tables from `berenslab/mini-atlas`
   (Scala 2020).** Justification: adds the one axis Allen Cell Types only proxies via Cre line — a
   true per-cell transcriptome aligned to ephys+morphology — enabling a direct test of whether
   molecular state adds predictive power beyond type. Download only the extracted tables (tens of MB),
   not FASTQ/NWB; honor CC-BY-ND (no redistributed derivatives).

Gap-junction 2nd-dataset (M6 confirmation) is DEFERRED — no cheap open source; would require
per-paper supplement curation.
