# Allen Cell Types Acquisition — B1 Individual-Neuron Reconstruction Corpus

**Date:** 2026-11-27 · **Workstream:** A1 continuous biological-data-acquisition (OBRI / Project V) ·
**Priority:** supports P0/P1 B1 benchmark (EXP-MAMM-NEURON01 / EXP-RECON-01).
**Scope of this pass:** CPU + light network. Metadata characterization + §A3 gate + a SMALL representative
pull only (1 cell's SWC + model fit.json fetched & verified; no bulk download). **Commit = this .md +
manifest JSON only; raw data stays gitignored** (repo convention, `.gitignore:51`).
**Toolchain:** `experiments/EXP-MAMM-NEURON01/external/venv310` (AllenSDK 2.16.2, Python 3.10, verified live
this pass against `api.brain-map.org`).

**Governing prior art (do not re-verify here):** `experiments/EXP-MAMM-NEURON01/PRIOR_ART.md`
(REPRODUCE-FIRST / MODIFY gate; Gouwens 2018, Nandi 2022) and `REPRODUCE.md` (M2 all-active reproduction,
mouse cell 483101699). This acquisition serves the authorized B1 contribution: a leakage-safe
leave-out-protocol-class × leave-out-**cell** generalization curve + calibrated identifiability, anchored
against Allen's own published all-active model as the reproduce-ceiling.

---

## 0. Headline

- **107 Allen Cell Types cells have the FULL TRIPLE** we need: (a) current-clamp ephys sweeps
  (step/ramp/noise), (b) a reconstructed morphology SWC, and (c) a **published all-active biophysical
  model** (the reproduce-ceiling). **All 107 are mouse (Mus musculus).** Verified live against the Allen
  RMA API this pass (`[m__biophys_all_active$gt0]` → 107 rows; every row has both a reconstruction and
  extracted ephys features).
- **The 2 currently-held cells (531526539, 488386504) are HUMAN** and have ephys + SWC **but no published
  all-active model** and are **not** in the all-active catalog. They can seed a single-cell methods/
  toolchain pilot, but they **cannot** anchor the REPRODUCE-FIRST leg (no published model to reproduce)
  and **N=2 human cells give no cross-cell generalization statistics.** ⇒ **Expansion is the blocker for
  the B1 benchmark as designed.**
- **§A3 gate: PASS (GO — staged, bounded).** Canonical source, open research license, standard formats,
  clean dedup, access verified without bulk download.
- **Recommended acquisition:** **30 type-diverse mouse all-active cells** (12 cre-lines, cortical layers
  1/2-3/4/5/6a, 16 full + 14 dendrite-only reconstructions), each = ephys NWB + SWC + all-active model.
  **Estimated total ≈ 2.86 GB** (per-cell ≈ 97 MB; budget cap 3.5 GB). Staged in
  `experiments/data_acquisition/acquire_queue_allen_celltypes.json` for a **supervisor-launched** bounded
  pull. **Not run by this scout.**

---

## 1. Availability characterization (verified via AllenSDK, 2026-11-27)

### 1.1 Triple-completeness (the universe)

| Model class | Cells | Morphology SWC | Ephys sweeps | Full triple | Species |
|---|---|---|---|---|---|
| **all-active** (active conductances everywhere) | **107** | 107/107 | 107/107 | **107** | 100% mouse |
| perisomatic (passive dendrite / active soma) | 238 | — | — | (superset context) | mostly mouse |
| any biophysical model | 250 | — | — | — | — |
| **held human cells (ephys+SWC only, NO model)** | 2 | 2 | 2 | **0** | human |

The all-active set is the operative universe for B1 because it is the only tier that ships a published,
NEURON-runnable biophysical model to reproduce (the REPRODUCE-FIRST anchor). All 107 carry both a
reconstruction (`nr__reconstruction_type`) and extracted ephys features (`ef__*`), i.e. the full triple.

### 1.2 Breakdown of the 107 all-active cells

**By cortical layer:** L1 = 1 · L2/3 = 26 · L4 = 32 · L5 = 41 · L6a = 7.

**By reconstruction type:** `full` (axon + dendrite) = 25 · `dendrite-only` = 82.

**By cre-line (type diversity):**

| Cre-line | n | Class |
|---|---|---|
| Pvalb-IRES-Cre | 22 | inhibitory (FS) |
| Sst-IRES-Cre | 18 | inhibitory |
| Htr3a-Cre_NO152 | 17 | inhibitory |
| Rorb-IRES2-Cre | 17 | excitatory (L4) |
| Nr5a1-Cre | 9 | excitatory (L4) |
| Scnn1a-Tg3-Cre | 7 | excitatory (L4) |
| Rbp4-Cre_KL100 | 5 | excitatory (L5) |
| Gad2-IRES-Cre | 3 | inhibitory |
| Scnn1a-Tg2-Cre | 3 | excitatory |
| Cux2-CreERT2 | 3 | excitatory (L2/3/4) |
| Slc17a6-IRES-Cre | 2 | excitatory |
| Ntsr1-Cre_GN220 | 1 | excitatory (L6) |

Both broad classes are well represented (≈43 inhibitory across Pvalb/Sst/Htr3a/Gad2; ≈64 excitatory).

### 1.3 Current-injection protocols present (per cell)

Confirmed on representative cell 483101699 via `CellTypesCache.get_ephys_sweeps` — the standard Allen
battery is applied uniformly across Cell Types cells:

`Long Square` (28 sweeps) · `Short Square` (29) · `Ramp` (3) · `Ramp to Rheobase` (3) · `Noise 1` (3) ·
`Noise 2` (3) · `Square - 2s Suprathreshold` (12) · `Short Square - Triple` (21) ·
`Short Square - Hold -60mV` (15) · `Square - 0.5ms Subthreshold` (2) · `Test` (7).

This covers the three protocol **classes** B1's leave-out-protocol-class design requires:
**steps** (Long/Short Square), **ramps** (Ramp, Ramp-to-Rheobase), and **noise/pink** (Noise 1/2).

---

## 2. §A3 lightweight acquisition gate — **PASS (GO, staged/bounded)**

| §A3 criterion | Verdict | Evidence (this pass) |
|---|---|---|
| **Canonical source** | PASS | Allen Brain Map RMA API (`api.brain-map.org`) + AllenSDK `CellTypesCache` / `BiophysicalApi` — the documented primary route; 107-cell query + asset HEADs returned live. |
| **License / ToU** | PASS | Allen Institute Terms of Use — free for research with attribution/citation; **non-commercial honored.** Cite: Allen Cell Types Database, celltypes.brain-map.org. |
| **Format** | PASS | NWB (current-clamp sweeps) + SWC (morphology) + all-active model (`fit.json` + 16 mod files + manifest). All standard, AllenSDK-loadable; the EXP-MAMM-NEURON01 pipeline already runs this stack on NEURON. |
| **Dedup** | PASS | The 2 held cells are human and **not** in the all-active set → zero overlap. Representative pilot cell 333604946 already fetched (see §3); the queue excludes it from re-pull where complete. |
| **Access verified (no bulk)** | PASS | Metadata: 107 cells enumerated. HEAD on assets returned sizes. **Downloaded & sha256-verified** 333604946 SWC (309 257 B) + all-active `fit.json` (5 739 B). Processed ephys NWB confirmed fetchable (HEAD 67-115 MB). No S3 bulk sync, no full-set pull. |
| **Storage estimate** | PASS | Per cell ≈ **97 MB** (ephys ~95 MB + SWC ~0.5 MB + model ~2 MB). **N=30 ≈ 2.86 GB**; N=50 ≈ 4.8 GB. Fits `${DATA_ROOT}` comfortably; cap set at 3.5 GB. |

**Storage basis (measured this pass):** processed ephys NWB (the `NWBDownload` CellTypesCache file holding
the step/ramp/noise sweeps) measured across 5 mouse all-active cells = **67 / 87 / 94 / 105 / 115 MB**
(median ≈ 94; the 2 held **human** cells are smaller, 30-39 MB). SWC = 0.3-0.5 MB. All-active model
package beyond the stimulus NWB (fit.json + mod files + manifest + marker/morph) ≈ 1-2 MB. The full raw
EphysResult NWB (≈0.8 GB/cell) is **not** needed and is **excluded** — B1 uses the processed
CellTypesCache sweeps.

---

## 3. Representative pull (pipeline verification + pilot enrichment)

Fetched and verified this pass (kept in the gitignored `data/raw/allen_celltypes/`; provenance here and in
the manifest, matching the held-cell convention):

| Specimen | Cre / layer | Asset | Bytes | sha256 |
|---|---|---|---|---|
| 333604946 | Pvalb-IRES-Cre / L2/3 (full recon) | `333604946_recon.swc` | 309 257 | `7215269338ce2308c95b6f744a7237be5ed83d2b94ec8771ad597f009af6bf7b` |
| 333604946 | (all-active model 497230490) | `333604946_allactive_fit.json` | 5 739 | `8f30b0d5086b4a755202f57acc90e28e9450cf0cc6cd385034472357790c1dda` |

This confirms the end-to-end asset route (RMA query → NeuronalModel resolution → `well_known_file_download`
→ sha256) works for a new mouse all-active cell. The ephys NWB for this cell was deliberately **not**
pulled (bounded-network discipline); it is queued. 333604946 adds a **mouse all-active** pilot cell with
the full triple available — distinct from the 2 held human (model-less) cells.

---

## 4. Recommended target set + staged manifest

**Staged:** `experiments/data_acquisition/acquire_queue_allen_celltypes.json` — queue
`allen_celltypes_allactive_B1_2026-11-27`, **30 cells**, status `queued` (333604946 marked
`partially_fetched_verified`).

**Composition:** 12 cre-lines (inhibitory Pvalb/Sst/Htr3a/Gad2 + excitatory Rorb/Nr5a1/Scnn1a/Rbp4/
Ntsr1/Slc17a6/Cux2) · layers L1/L2-3/L4/L5/L6a · 16 full + 14 dendrite-only reconstructions. Each cell
lists its `neuronal_model_id_all_active`, `swc_wkf_id`, the three asset fetch methods, and per-asset size
estimates.

**Budget:** per-cell ≈ 97 MB → **total ≈ 2.86 GB**, cap **3.5 GB**. Download policy: **supervisor-launched,
bounded, CPU + light network, per-cell AllenSDK streaming** (`CellTypesCache.get_ephys_data` for sweeps,
`BiophysicalApi.cache_data` for model + stimulus, `well_known_file_download` for SWC), sha256-verify +
record in `experiments/data_acquisition/catalog.json`. **This scout does not run the bulk pull.**

**Recommendation:** **GO** — launch the staged queue. 30 cells give sufficient per-type replication for the
leave-out-cell generalization statistics while staying well under a flooding budget. N can extend toward 50
from the remaining 77 all-active cells if the B1 power analysis (`EXP-RECON-01_R4_POWER_GATE.md`) requires.

---

## 5. Can B1 pilot on the held data NOW? — **Partial: methods-pilot yes, benchmark no**

- **YES, a single-cell methods/toolchain pilot can start now.** The 2 held human cells (531526539,
  488386504) have ephys (step/ramp/noise) + SWC, enough to exercise the OBRI fit + within-cell
  cross-protocol-class generalization leg. The mouse all-active cell already reproduced in
  `REPRODUCE.md` (483101699, gitignored) further de-risks the NEURON pipeline.
- **NO, the B1 benchmark as designed cannot run on held data.** Two hard gaps:
  1. **No reproduce-ceiling.** The REPRODUCE-FIRST anchor (PRIOR_ART.md §2) requires cells **with a
     published all-active model**; the 2 held cells are human and **have none**. All 107 triple-complete
     cells are mouse.
  2. **No cross-cell statistics.** The authorized contribution is a leave-out-**cell** × leave-out-
     protocol-class generalization *curve* with calibrated identifiability — this needs N ≫ 2 cells
     spanning types. N=2 (both human, same lab prep) cannot produce it.

**⇒ Expansion is the blocker.** Launching the staged 30-cell mouse all-active queue (§4) unblocks B1:
it supplies both the published-model reproduce-ceiling and the cross-cell, cross-type sample the
generalization + identifiability endpoints require.

---

## 6. Provenance / footprint

Metadata characterization + §A3 gate + one small verified representative pull (0.3 MB SWC + 6 KB
fit.json). **No bulk download, no GPU, no agents, no S3 sync.** Raw data gitignored per repo convention;
only this .md + the manifest JSON are committed. Reproduction/acquisition of **published open Allen data**
only, under the Allen Institute Terms of Use (non-commercial, citation-required). Boundaries held:
availability ≠ a reconstruction claim; a published Allen model is a reproduce target, not an OBRI result.
