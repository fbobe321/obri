# EXP-LONGITUDINAL-INDIV / CROSS-DATASET generality — pre-registration (FROZEN before scoring)

**Purpose:** test whether the CONFIRMED within-dataset individual-specificity signal
(`CLM-INDIV-SPECIFICITY` — confirmed on DANDI:001676: chronic 1P calcium, anterodorsal-thalamus
HEAD-DIRECTION cells; individual cells re-identifiable across weeks by a graded tuning fingerprint,
surviving a preferred-direction/SHAPE control; FRESH confirmation sub-A0667 freeze `2226a0c`, subject-
generality BROADEN 5 subjects freeze `ccd1950`) **GENERALIZES to a DIFFERENT modality, region and tuning
variable** on an independent dataset. A pass would upgrade the claim from within-dataset to CROSS-DATASET
general and must be flagged for mandatory independent review — NOT self-promoted. A negative is fully
acceptable and bounds the claim's generality.

**Dataset:** DANDI:001431 — extracellular **EPHYS**, mouse **VISUAL CORTEX**, drifting-grating
**orientation/direction** tuning, same neurons tracked **15 days**. (Scout feasibility + structure
verification: `CROSSDATASET_SCOUT.md`, `scout_crossdataset_001431_verify.py`, commit `d9d37d6`.) Different
from 001676 on three axes simultaneously: modality (ephys vs 1P calcium), region (V1 vs ADn thalamus),
variable (orientation/direction vs head-direction). Species same (mouse).

**Date:** 2026-11-28. Frozen BEFORE any identity scoring, before building the fingerprint tensor's
identification statistics, the shuffled-identity null, or the artifact control. Only the data STRUCTURE has
been inspected (shapes, column decoding, attendance semantics, animal grouping — see §Data below); NO
identity re-identification accuracy has been computed at freeze time.

**Constraints:** private; predict-later-day-from-earlier (no leakage); attendance/myMatrix neuron-id =
scoring label only, never a feature; single-threaded CPU (`.venv`, `OMP_NUM_THREADS=1`) / GPU-light; NO
NEURON, no heavy multi-core CPU. Preserve a null. Raw data gitignored (`${OBRI_DATA_DIR}/dandi/001431`).

---

## Data structure (verified at freeze, NOT scored)
- `tuning.nwb` `acquisition/attendance/data` = **(15 days × 1204 units) bool** present/absent — the
  cross-day same-unit tracking ground truth (the CellReg analog). `whichAnimalPerUnit` partitions the 1204
  units into **5 animals** (239 / 163 / 328 / 137 / 337 units). Units present ≥8 days: 880; ≥10: 820; all 15: 594.
- `tsdg.nwb` `acquisition/myMatrix/data` = (14,448,000 × 4) = columns **[neuron 1-1204, day 1-15, condition
  1-50, trial 1-16]**, verified perfectly nested in that order → direct reshape to a
  **(1204, 15, 50, 16)** per-trial spike-count tensor via `units/spike_times_index` differences (total =
  35,391,107 = `len(spike_times)`, exact).
- **50 DG conditions** (the fixed drifting-grating protocol), **16 trials** each, per unit per day. There is
  NO in-file stimulus-presentation table mapping condition→physical direction (the files are matnwb
  "storage example" exports with no stimulus metadata). The **condition index is a FIXED stimulus label
  shared across all 15 days** (same protocol each day), so condition *c* on day 1 is the same stimulus as
  condition *c* on day 15 — which is all the cross-day fingerprint comparison requires. The 50-condition
  response profile IS the per-unit DG tuning fingerprint; physical-direction semantics are neither available
  in-file nor required for an identity-persistence test, and will NOT be fabricated.
- Absent (unit,day) cells (attendance False) have **exactly zero** spikes across all 800 rows (verified) —
  present/absent is unambiguous and masked by `attendance`.
- **Firing-rate drift is present** (e.g. unit 3 mean spikes/trial day1 1.48 → day15 2.22), matching the
  dataset's own thesis that rate representations drift. This is exactly why a **rate-normalized SHAPE
  fingerprint is the mandatory control**: the identity signal must survive rate normalization to qualify as
  "tuning-shape identity," not "stable mean firing rate."

## Method adaptation from the confirmed 001676 pipeline (`confirm_676.py`, floor `a071dc1`)
| 001676 (confirmed) | 001431 (this test) |
|---|---|
| Identity = CellReg global-ROI table | Identity = `attendance` + `myMatrix` neuron id (explicit) |
| Fingerprint = HD tuning curve (120 HD bins of ΔF/F) | Fingerprint = **50-condition DG firing-rate tuning vector** (mean spike count / 16 trials) |
| SHAPE control = preferred-direction removed (von Mises µ alignment, z-score) | SHAPE control = **rate normalization** (z-score across the 50 conditions) — removes overall mean rate AND scale |
| Hard distractor band = ±45° PD-matched candidate set | Hard distractor band = **same-animal** candidate set (`whichAnimalPerUnit`) — prevents trivial cross-animal discrimination; 5 animals = 5 independent biological replicates |
| Reliability gate = tuning MVL ≥ 0.2 | Reliability gate = **within-day split-half (odd/even trials) Pearson ≥ 0.3** on BOTH days (label-free, no leakage) |
| Null = within-band shuffled-identity, nperm ≥2000 | Null = **within-animal shuffled-identity**, nperm = 2000 |
| Artifact control = HD-shuffle (break ΔF/F↔HD binding) | Artifact control = **condition-label shuffle** per (unit,day) (break response↔stimulus binding, preserve per-unit value distribution) |

## FINGERPRINTS (per unit u, day d; from the (50,16) spike-count slice)
- `r[u,d]` = mean spike count over 16 trials for each of 50 conditions → 50-vector (raw tuning curve).
- **SHAPE (rate-normalized — PRIMARY):** `s[u,d] = zscore(r[u,d])` across the 50 conditions (mean 0, unit
  variance). Removes overall mean rate and overall scale → pure tuning SHAPE.
- **RATE-INCLUSIVE (WITHOUT rate normalization — comparator):** raw `r[u,d]` (carries both overall rate and shape).
- **RATE-ONLY (collapse comparator):** scalar `m[u,d] = mean(r[u,d])` (overall mean firing rate, 1-dim).
- **Reliability** `REL[u,d]` = Pearson(mean over odd trials, mean over even trials) across the 50 conditions.

## IDENTIFICATION (tie-fair top-1, predict-later-from-earlier; machinery identical to `confirm_676.py`)
- Candidate restriction = **same animal**. Score each animal separately, then POOL (pair-weighted mean over
  all (pair, animal) units), exactly as 001676 pooled over cohorts.
- Pairs = all ordered earlier→later day pairs (e < l; 105 pairs) per animal. Query = later-day fingerprint;
  reference = earlier-day fingerprints.
- A unit enters a (pair, animal) candidate set iff **present on both days** (attendance) AND **REL ≥ 0.3 on
  both days** (primary rel_floor = 0.3; rel_floor = 0.0 also reported for the artifact-collapse demonstration).
- Similarity: SHAPE → Pearson(`s_q`,`s_r`); RATE-INCLUSIVE → −‖`r_q`−`r_r`‖₂ (magnitude-sensitive, so stable
  mean rate helps); RATE-ONLY → −|`m_q`−`m_r`|.
- **tie-fair top-1**: credit = 1 / (#candidates tied at the max similarity) if the true unit is among them,
  else 0 (identical to `confirm_676.py`).
- within-animal **chance** = mean over queries of 1/(#candidates in that query's set).
- **Null** = within-animal shuffled-identity permutation (relabel reference identities), nperm = 2000.
- **Bootstrap** CI95: resample over global unit ids (bootstrap unit = global unit), 2000 resamples; per-unit
  credit = mean top-1 credit across its pairs; CI = [2.5, 97.5] percentile.

## DE-NOVO EFFECT FLOOR (frozen; identical bars to confirmed-676 `a071dc1`, NOT relaxed)
A fingerprint PASSES the floor iff BOTH:
- **(A) Null separation:** obs top-1 > null_mean + 5·null_SD (one-sided p < 3×10⁻⁷; defined on the empirical
  within-animal shuffled-identity null's own dispersion).
- **(B) Fold-above-chance with CI separation:** bootstrap-95%-CI lower bound ≥ **1.5 × within-animal chance**
  (the residual fingerprint adds ≥50% discriminative information beyond chance; CI-lower, not point, must clear).

Rationale for de-novo justification BEFORE scoring: these are the exact bars the signal CLEARED on 001676
when it was confirmed (richer-fingerprint, `a071dc1` floor). Re-using them unchanged on a different
modality/region/variable is the fair generality test — a lower bar would be back-fitting to make 001431 pass;
a higher bar would be moving the goalposts against it. They are frozen here and will not be adjusted after
seeing results.

## CONFIRMED-GENERAL decision rule (frozen, de novo — stated BEFORE scoring)
**CONFIRMED-GENERAL** (→ upgrade claim to cross-dataset general → FLAG FOR MANDATORY INDEPENDENT REVIEW, do
NOT self-promote) requires ALL of:
1. The **rate-normalized SHAPE** fingerprint passes gates **A+B on the POOLED (all-animal) score**.
2. **Replication across biological replicates:** SHAPE passes A+B in a **majority of individually-scorable
   animals (≥3 of 5)** (the 001676 "≥50% of cohorts" analog; an animal is scorable if it has ≥10 candidate
   units in ≥1 pair).
3. **Artifact control survives:** the condition-label-shuffle fingerprint **collapses below the floor** at
   rel_floor = 0 (shape identity is stimulus-tuning-driven, not a stable non-tuning per-unit artifact).

**NEGATIVE / rate-carried** (→ identity on this modality/region/variable is carried by stable MEAN RATE, not
tuning shape → honest bound; signal is modality/region-specific or rate-carried): rate-normalized SHAPE FAILS
A+B (pooled, or <3 animals), while RATE-ONLY and/or RATE-INCLUSIVE pass. This is the decisive decomposition:
does tuning SHAPE carry identity *beyond* stable mean rate?

**NEGATIVE / no signal** (→ no persistent individual-identity fingerprint on this dataset): all fingerprints
fail A+B.

**PARTIAL** (explicitly labelled, NOT confirmed): SHAPE passes pooled but in <3 animals, or fails the
artifact control. Report exactly which; do not stretch into CONFIRMED-GENERAL.

No outcome is stretched. A NEGATIVE or PARTIAL is a legitimate, informative result that bounds the generality
of the confirmed within-dataset claim, and will be preserved honestly.

## Scope guard
Tuning-fingerprint IDENTITY persistence across days — a **necessary condition** for individual
reconstruction, NOT reconstruction, NOT identity/consciousness, NOT memory. Ephys / V1 / orientation-direction
/ 5 mice / 15 days. "Same neurons across days" is the dataset authors' published spike-sorting-stability claim;
this re-identification test partially co-tests that tracking, reported as co-dependent. No overclaim. Null preserved.
