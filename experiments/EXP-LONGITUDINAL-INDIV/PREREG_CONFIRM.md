# EXP-LONGITUDINAL-INDIV / 001676 — CONFIRMATION pre-registration (FROZEN before scoring new data)

**Purpose:** promote the EXPLORATORY-POSITIVE shape-beyond-PD individual-specificity signal (review
`R2_001676_REVIEW.md`, commit 45c37d5, GO-WITH-QUALIFICATION) to CONFIRMED, or honestly fail it.
**Date:** 2026-11-28. Frozen BEFORE extracting/scoring cohorts 2–3, the HD-shuffle control, or the new
subject (sub-A0670, downloading at freeze time; its tuning is NOT yet extracted). Discovery cohort-1 tensor
exists but is re-scored here only under the NEW de-novo rule.
**Constraints:** private; predict-later-from-earlier (no leakage); CellReg = scoring label only, never a
feature; GPU/light-CPU; NO NEURON. Preserve a null.

## Primary confirmation statistic (fixed)
**PD-matched-distractor identification on circular-mean-aligned SHAPE fingerprints.**
- Fingerprint: per-cell HD tuning = mean `ROI_dFF` binned by continuous `head-direction` (120 bins, light
  circular smoothing), exactly as in the amended discovery prereg (commit 35fbab4).
- SHAPE (PD removed): each (cell,session) curve is circularly aligned by its **circular-mean direction = the
  von Mises µ (MLE)** (the robust PD-removal the review used), NOT argmax. Then z-scored.
- PD-matched distractor: for each query cell (later session), the candidate reference set (earlier session)
  is restricted to cells whose preferred direction is within **±45°** of the query's PD, so PD itself cannot
  discriminate within the candidate set. Identification = tie-fair top-1 that the true cell is the
  most-similar (Pearson on aligned curves) within its PD band.
- Leakage control: query = later session, reference = earlier session; all ordered earlier→later pairs.
- Reliability floor: both sessions of a pair must have tuning MVL ≥ 0.2 for a cell to enter that pair.

## Condition 1 — DE-NOVO EFFECT FLOOR (derived from first principles, frozen before any new scoring)
The original g3 ("3× top-5-chance" → 0.44) was mathematically broken and is DISCARDED. We do NOT reuse the
back-fit 0.06. New floor, justified below, defined relative to the ACTUAL null/chance of each dataset so it
scales correctly with N and tie structure. **CONFIRMED on a dataset requires BOTH:**

- **(A) Null separation (z ≥ 5):** observed top-1 > null_mean + 5·null_SD, where the null is the
  within-band shuffled-identity permutation distribution (≥2000 perms). Rationale: 5 SD (one-sided
  p < 3×10⁻⁷) is stringent enough to survive multiple comparisons across cohorts × subjects × the few
  variants, and it is defined on the empirical null's own dispersion — not an arbitrary absolute number.
- **(B) Fold-above-chance with CI separation:** bootstrap-95%-CI lower bound ≥ **1.5 × analytic within-band
  chance** (chance = mean over queries of 1/band-N). Rationale: a 1.5× fold means the residual tuning shape
  adds ≥50% discriminative information beyond what PD-matching already removes — a modest, non-trivial,
  pre-committed minimum. Requiring the CI LOWER bound (not the point estimate) to clear it guards against
  noise inflation. (The discovery review observed ~2×; 1.5× is deliberately conservative, below the observed
  effect but clearly above triviality.)

Both (A) and (B) must hold. Passing one alone = NOT confirmed on that dataset.

## Condition 2 — HD-SHUFFLE / NON-HD-ARTIFACT CONTROL (frozen)
Risk: a stable per-cell NON-HD artifact (ROI bleed-through, motion, baseline fluorescence) could mimic
"shape identity." Control: recompute each cell's fingerprint from `ROI_dFF` binned by a **circularly
time-shifted head-direction** series (independent large random shift per session: breaks the true ΔF/F↔HD
binding while preserving each signal's own temporal autocorrelation AND each cell's activity statistics /
artifacts). Re-run the identical primary statistic on these HD-shuffled fingerprints.
- **PASS (signal is HD-driven):** HD-shuffled identification FAILS the de-novo floor (collapses toward null).
- **FAIL / DOWNGRADE:** HD-shuffled identification still passes the floor → "individual identity" is partly a
  stable non-HD artifact → do NOT confirm; report as artifact-contaminated.
(After HD-shuffle the tuning is ~flat so "PD" is ill-defined; the PD band then uses the shuffled curve's own
circular-mean — the question is only whether ANY reproducible cell-specific structure survives HD removal.)

## Condition 3 — REPLICATION (data scored only after this freeze)
Run the frozen primary statistic + de-novo floor on:
- (a) sub-A0642 **cohort-2** (CellReg 409×35) and **cohort-3** (276×15) — already on disk.
- (b) **≥1 further subject**: sub-A0670 (75 sessions, full longitudinal), largest CellReg cohort; raw under
  ${OBRI_DATA_DIR}/dandi/001676 (gitignored), registered in datasets_to_register.json.
Report per-cohort/per-subject whether shape-beyond-PD passes the de-novo floor (A+B), CI-separated.

## FINAL VERDICT RULE (frozen)
- **CONFIRMED** (program's first CONFIRMED individual-specificity signal → final independent review before
  promotion): de-novo floor (A+B) passed on the discovery cohort-1 re-score AND on **≥1 additional A0642
  cohort AND ≥1 new subject**, AND the signal **survives the HD-shuffle control** (shuffle collapses below
  floor) on at least the discovery cohort and the new subject.
- **NOT-CONFIRMED:** floor fails on the discovery cohort under the de-novo rule, OR fails to replicate on the
  new subject, OR does NOT survive the HD-shuffle control (artifact-explained). Preserve honestly, keep
  EXPLORATORY. A modest or failed replication is a legitimate, valuable outcome — do not stretch.
- **PARTIAL** (explicitly labelled, not CONFIRMED): passes on some cohorts/subjects but not uniformly; report
  exactly which, keep EXPLORATORY.

## Scope guard
Tuning-fingerprint IDENTITY persistence — a necessary condition for individual reconstruction, NOT
reconstruction, NOT identity/consciousness. 1P calcium. No overclaim. Null preserved.
