# OBRI PRD v2.3 — Real Biological Reconstruction, Neuralink-Compatible Checkpoints, Multimodal Brain Data

**Date:** 2026-11-17 · **Priority:** P0 · **Status:** new research direction (pivot to REAL biological
data). **Preserve ALL BWSI/CHKPT/FLY/PL/HUMAN baselines (frozen).** Public repo live
(github.com/fbobe321/obri); **no new public release authorized; no outreach sent.**

## Why this phase exists
Synthetic models (BWSI/CHKPT) establish what information is SUFFICIENT within a MODELLED circuit; they
cannot establish that the same information can be MEASURED or RECOVERED from a living/preserved brain.
v2.3 prioritizes REAL biological measurements.

## Honesty boundary (load-bearing — carried from the whole program)
Ultimate MOTIVATION (not a claim): nondestructive reconstruction of an individual brain as a functional
digital twin; consciousness/identity preservation is unresolved and out of scope. **Our immediate target
is NOT mind uploading** — it is a reproducible, independently-reviewed demonstration that OBRI can
recover meaningful functional information from REAL biological measurements and predict held-out activity
better than appropriate simpler baselines. HARD distinctions, never collapsed:
- **Decoding a movement intention != recovering memory/personality.**
- **Reconstructing a missing electrode channel != reconstructing a specific missing neuron/synapse.**
- Latent dimensions / decoder params / reconstructed electrodes are NOT literal synapses without evidence.
- **No "uploaded memory" / consciousness / individual-memory-preservation claim without DIRECT evidence.**

## Primary scientific question
What information can be recovered about a biological neural system from incomplete electrical recordings,
structural measurements, and accessible observations, and how much future behavior can be predicted from
it? Five parts, kept quantitatively distinct: (1) which states are observable from extracellular
recordings; (2) which properties are stable across sessions; (3) can degraded/missing recordings be
reconstructed; (4) does measured anatomy improve activity prediction; (5) what individual-specific
information remains inaccessible.

## Programs
- **A — Neuralink-compatible functional reconstruction (P0):** reconstruction on BCI-like multichannel
  extracellular signals (spikes/spike-band/LFP), robust to drift / channel loss / session variation.
  Experiments NL01 representation; NL02 missing-channel reconstruction; NL03 session-to-session
  stability (ONLY on genuinely multi-session data — never fake sessions by splitting one recording);
  NL04 functional checkpoint recovery (frozen / small-calibration / full-retrain / subject-independent
  transfer, kept distinct); NL05 representation identifiability (unique vs up-to-transformation vs
  underdetermined).
- **B — Open human neural recording data (P0):** qualify BrainGate (lead: Dryad doi:10.5061/dryad.x0k6djj1h
  — VERIFY raw-vs-summary; electrode-performance stats != raw longitudinal activity) + discover DANDI /
  OpenNeuro / CRCNS / public intracortical-BCI / ECoG. Select a flagship only after verifying ACTUAL
  file access + suitability. Goal = an independently-evaluated neural representation retaining predictive
  info across sessions incl. channel change/loss. (A decoding/state-estimation milestone, NOT memory.)
- **C — Anatomy-to-function (P0, extends BWSI-04/06):** MICrONS (microns-explorer.org). Predict activity
  from structure; distinguish same-animal / same-tissue / same-neuron / same-synapse (NOT
  interchangeable). ANAT01 reproduction; ANAT02 structural predictive value vs stimulus-only /
  population-avg / cell-type / degree-preserving-null / real connectivity (equal fitting budgets,
  held-out stimuli); ANAT03 functional-weight inference + identifiability; ANAT04 biological checkpoint
  reconstruction. **Do NOT infer exact synaptic weights from EM contact counts.**
- **D — Biological checkpoint integration (P0):** unify BWSI NPU/SPU checkpoint with real measurements;
  layers = reusable library / individual structural / individual functional / dynamic state /
  UNCERTAINTY (measured/inferred/unidentifiable/missing). Validation rule: reconstruct predictions from
  AVAILABLE measurements; NEVER claim memory preservation when the data is only motor/task decoding.
- **E — Memory & learning preservation (P1):** recover persistent learned representations from real
  before/after-learning data (animal data may fit better than human BCI); decoder accuracy != memory.
  MEM01 learned-state recovery (real causal perturbation != simulated ablation); MEM02 rarely-activated
  memories (mark data-blocked if unsupported). 
- **F — Neuralink collaboration readiness (P1):** reproducible demo on properly-licensed real data +
  a narrowly-scoped collaboration brief (owner-gated, drafts only, no Neuralink endorsement implied).

## Data acquisition & provenance (hard)
Per dataset record: source, publication, DOI/accession, version, LICENSE, N participants/preps, modality,
channels+rate, sessions, conditions, behavioral labels, anatomical metadata, raw/processed, file size,
checksums, access restrictions, known limitations. **No PII in public artifacts. No redistribution of
recordings unless the license explicitly permits. Do NOT download large datasets just because available
— acquire only the subset an approved design justifies (prefer metadata/manifests + bounded samples).
Do NOT bypass access restrictions or treat downloadable community copies as authorized.** (Disk is a
fixed per-session allowance — stay small.)

## Evidence classification (never collapsed)
synthetic_demonstration / synthetic_identifiability / retrospective_biological_fit /
held_out_biological_prediction / cross_session_biological_generalization / causal_biological_validation /
individual_specific_memory_state_preservation. **The last is NOT claimed without direct evidence.**

## Safeguards (§11): prevent data leakage, subject leakage, session misrepresentation, weak baselines,
architecture leakage (GT unavailable at real acquisition time), false-memory claims, unjustified
biological interpretation. Preserve all failures.

## Milestones
M1 dataset access verified (>=1 real dataset downloaded/inspected/licensed/documented) · M2 published
baseline reproduced · M3 held-out neural reconstruction · M4 longitudinal checkpoint (only if genuine
multi-session data) · M5 anatomy-to-function benchmark (structure beats simpler baselines?) · M6
integrated checkpoint · M7 independent review (negatives preserved) · M8 collaboration-ready demo.
If a milestone is data-blocked, document the missing data and continue other authorized milestones.

## Fleet discipline (§12/§14)
Stage launches by data access; don't run all at once (RAM/GPU/disk). Agents A (Neuralink audit), B
(human dataset selection), C (neural reconstruction), D (MICrONS anatomy-to-function), E (checkpoint
integration), F (independent review). On finishing a workstream: review -> integrate -> update
scoreboard -> pick highest-value remaining biological uncertainty -> launch next -> freeze the baseline.
Prefer real-data tests / stronger baselines / cross-dataset replication / meaningful failure analysis.
AVOID repetitive synthetic tuning, unjustified larger sims, upload claims, inconclusive sweeps, duplicate
searches, needless infrastructure. Stay productive, don't manufacture work.

## Owner priority order
1) MICrONS (anatomy+function, same neurons) — strongest for the checkpoint question.
2) BrainGate / public BCI — fastest route to persistent-representation / missing-channel / longitudinal.
3) Neuralink — parallel methods review + a demo on a problem relevant to their recording tech.

## Execution note (director)
M1 (real, licensed, accessible data) gates everything. First wave = bounded ACCESS-VERIFICATION +
licensing + suitability recon for the priority sources (metadata/manifests + tiny samples only), NOT
heavy modeling. Experiments launch only against verified-accessible data. All public-push / outreach /
website actions remain owner-gated and are NOT taken.
