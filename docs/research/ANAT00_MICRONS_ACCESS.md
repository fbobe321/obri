# ANAT00 — MICrONS anatomy-to-function: access verification, licensing & suitability recon

**Date:** 2026-11-17 · **PRD:** v2.3 Program C (anatomy-to-function) · **Milestone:** M1 (dataset access verified) ·
**Agent:** OBRI Agent D (recon) · **Evidence class:** `data_characterization` — **NO modeling result, no biological
fit claimed.** · **Method:** metadata + bounded sample only (no bulk download).
**Artifacts:** `experiments/EXP-ANAT00/microns_access.json`, `.../cave_probe.py`, `.../dandi_probe.py`,
`.../static_access_probe.sh`.

## The question (PRD §23/Program C)
Can functional activity (2P calcium) and structural reconstruction (EM connectome) be linked to the **SAME
neurons** in public MICrONS data — so that ANAT02 ("does connectivity predict activity for the same cells")
is even possible — and under what license / access route? This is **access verification**, not modeling.

## Headline findings
- **The same-neuron link EXISTS and is public.** MICrONS publishes functional↔EM **coregistration tables**
  mapping each 2-photon functional unit to an EM-reconstructed cell (`root_id` + `nucleus_id`) in the **same
  mouse, same tissue volume**. Scale: **~13,952–15,352 coregistered neurons** (`coregistration_manual_v4` =
  15,352 root_ids / 19,181 ROIs; the wiring-rule paper analyses 13,952 excitatory matches). That is ~20% of
  the ~75,000 calcium-imaged neurons and ~7% of the ~200,000 EM-segmented cells. **ANAT02 is possible.**
- **License VERIFIED = CC-BY-4.0** (microns-explorer.org/terms-and-conditions). Reuse with attribution is
  permitted; no redistribution of raw recordings beyond CC-BY terms; no PII present (mouse data).
- **A token-free route to the crux table exists.** The coregistration release sample
  `func_unit_em_match_release.csv` (14,392 bytes, **200 matched functional-unit↔EM-cell rows**, last column =
  EM `root_id`) downloads **anonymously** from BossDB open-data S3 — **PROVEN** (HTTP 206, no credentials).
  So does the synapse graph CSV, nucleus/cell-type tables, and digital-twin feature-weight readouts.
- **Functional traces are open on DANDI.** `DANDI:000402` "MICrONS Two Photon Functional Imaging" — **PROVEN**
  open via REST (19 assets, ~1.35 TB NWB: calcium traces + inferred spikes + stimuli). No token.
- **The FULL 14–15k coregistration + live synapse/cell-type/digital-twin tables need a FREE CAVE token.**
  `CAVEclient('minnie65_public')` raised **`AuthException`** with no token (PROVEN). The token is free
  (Google sign-in + accept the MICrONS CC-BY ToU); it is registration, **not a paywall**. This session has
  none — recorded as a soft blocker, **not bypassed**.

## Same-vs-same classification (PRD — never collapsed)
| Level | Public MICrONS | Basis |
|---|---|---|
| same-animal | **YES** | single `minnie65` mouse; 2P and EM from the same animal |
| same-tissue-volume | **YES** | 2P field coregistered into the ~1.3 × 0.87 × 0.82 mm EM volume |
| **same-neuron** | **YES** | coregistration table: functional ROI → EM `root_id` for ~14–15k cells |
| same-synapse | **NO** | EM gives synapse **structure** (cleft size, contact count) only; **no functional
measurement at individual synapses**; synaptic weight/strength is **not measured** |

**Do NOT imply same-synapse functional data exists.** The **EM contact count ≠ synaptic weight** rule is in
force throughout (PRD Program C; also the explicit caveat in Ding et al.).

## Access routes (verified)
| Route | What | Credential | Verified |
|---|---|---|---|
| **BossDB open-data S3** `bossdb-open-data.s3.amazonaws.com/iarpa_microns/minnie/…` | synapse graph CSV (~51 GB), nucleus (11 MB), cell-type SVM (13 MB), proofreading (57 KB), **coregistration sample (14 KB / 200 rows)**, digital-twin readouts | **none (anonymous)** | **PROVEN** (HTTP 206) |
| **DANDI 000402** | processed 2P functional NWB (calcium + spikes + stimuli), ~1.35 TB | none | **PROVEN** (REST) |
| **CAVE `minnie65_public`** | full `coregistration_manual_v4`, synapse table, cell types, `digital_twin_properties_bcm_coreg_v4` | **free token** (Google + ToU) | **PROVEN gated** (`AuthException`) |
| **Zenodo 10.5281/zenodo.16744240** | connectome graph + cell types (HDF5, 761 MB), CC-BY-4.0 | none | metadata-verified (no coregistration, no synapse locations) |

DANDI 001532 (3.6 GB) / 001778 (8.8 GB) are related open 2P+transcriptomics sets but are **not** the
coregistered MICrONS EM volume. **Caveat:** the DANDI 000402 record's `license` field is **null** — the
governing license is MICrONS CC-BY-4.0 from the terms page, not asserted in the DANDI metadata.

## Proposed flagship subset
**Tier 1 — token-free, bounded (do first):** `func_unit_em_match_release.csv` (200 coregistered pairs) +
`nucleus_neuron_svm.csv` (cell types) + digital-twin `readout_weights.npy` + a **stream-filtered** slice of
`synapses_pni_2.csv` restricted to those 200 `root_id`s (NOT the 51 GB whole file) + the matching units'
calcium traces from DANDI 000402. Disk < a few GB; no EM imagery, no full synapse CSV, no 1.35 TB pull.
**Tier 2 — full scale (needs free CAVE token):** `coregistration_manual_v4` (13,952 excitatory) + synapse
table + cell types + `digital_twin_properties_bcm_coreg_v4`.

## Experiment plan
**ANAT01 (reproduction).** Reproduce the **like-to-like rule** (Ding et al., `10.1038/s41586-025-08840-3`):
on the coregistered subset, higher digital-twin **feature-weight similarity** (or signal correlation) →
**more / larger synapses**, *controlling for axon-dendrite proximity (ADP)*. Evidence ceiling:
`retrospective_biological_fit` (→ `held_out_biological_prediction` if scored on held-out stimuli/pairs).

**ANAT02 (structural predictive value).** Does **measured connectivity** improve activity prediction for the
**same cells** beyond simpler baselines, at **equal fitting budgets on held-out stimuli**? Must beat:
(1) stimulus-only, (2) population-average, (3) cell-type-only, (4) degree-preserving configuration null,
(5) **ADP null** (critical — the published claim is that feature similarity predicts connectivity *beyond
proximity*), vs (6) real measured connectivity. **Evidence ceiling: `held_out_biological_prediction`.**
It **cannot** reach causal validation (no perturbation), cross-session generalization (single volume, single
animal), or any memory/upload claim. **Never infer exact synaptic weights from EM contact counts** (ANAT03
territory).

## Blockers
1. Full 14–15k coregistration + synapse + digital-twin tables need a **free CAVE token** — director registers
   once (not bypassed here).
2. DANDI 000402 license field null → document CC-BY-4.0 from MICrONS terms explicitly.
3. Full datasets are very large (EM 117 TB; synapse CSV 51 GB; functional 1.35 TB) → stay bounded.

## Sources
- MICrONS Consortium, *Functional connectomics spanning multiple areas of mouse visual cortex*, Nature
  640:435–447 (2025), doi:10.1038/s41586-025-08790-w.
- Ding et al. (MICrONS), *Functional connectomics reveals a general wiring rule in mouse visual cortex*,
  Nature (2025), doi:10.1038/s41586-025-08840-3.
- MICrONS Explorer terms (CC-BY-4.0): https://www.microns-explorer.org/terms-and-conditions
- CAVE / static tutorials: https://tutorial.microns-explorer.org/static-repositories.html ,
  https://allenswdb.github.io/anatomy/microns-em/em-functional_data.html
- DANDI:000402 (MICrONS Two Photon Functional Imaging); Zenodo doi:10.5281/zenodo.16744240.
