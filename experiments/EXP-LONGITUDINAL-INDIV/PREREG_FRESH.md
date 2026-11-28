# EXP-LONGITUDINAL-INDIV / 001676 — FRESH OUT-OF-SAMPLE CONFIRMATION pre-registration (FROZEN before scoring)

**Purpose.** The richer-fingerprint test (`PREREG_RICHER.md` `5140cb1`, `R2_RICHER_RESULT.md` `873d193`) produced a
large, two-subject-replicated lift (0/6 → 4/6 cohorts over the pre-committed floor, new-subject cohort at z=90,
HD-tuning-driven) but was adjudicated **NOT-CONFIRMED** by the independent governance review (`R2_RICHER_REVIEW.md`
`0b7dac9`) because the frozen CONFIRMED rule named the **discovery** cohort (A0642 creg465×20) as a required
conjunct and that cohort genuinely fails gate B (point fold 1.39× < 1.5×). The review's **sole disciplined route**
to a future CONFIRMED claim (recommendation b): a **FRESH pre-registration with a de-novo rule frozen BEFORE
scoring a NEW, as-yet-unscored subject** — never re-using A0642/A0670 and never re-reading the 6 scored cohorts
under a freshly-chosen rule (which would itself be post-hoc rule-selection).

This document is that fresh pre-registration. It is **frozen and committed BEFORE any score, feature, or tensor is
computed on the new subject.** It changes **nothing** about the fingerprint or the floor — both are reused exactly
— and adds **only** a de-novo CONFIRMED decision rule chosen on first principles as a standard out-of-sample
replication bar, justified below, and fixed before the confirmation data is touched.

**Date:** 2026-11-28. **Constraints:** private; predict-later-from-earlier (no leakage); CellReg = scoring label
ONLY, never a feature; GPU/light-CPU single-threaded; NO NEURON (RECON-B1c owns the cores); null preserved.

---

## 1. The CONFIRMATION SUBJECT — a THIRD, as-yet-UNSCORED subject (chosen outcome-blind)

**sub-A0667** (DANDI:001676). Selected **before any extraction or score**, on acquisition structure only, NOT on
any identity result:
- It is **not** sub-A0642 (discovery) and **not** sub-A0670 (the richer test's new subject). Its tuning has never
  been extracted and it was used to choose nothing in the richer/confirm work.
- It has the **maximum session count in the dandiset (75 sessions**, tied with A0668/A0670), so it carries the
  richest multi-cohort CellReg coverage available.
- Among the 75-session subjects it has the **smallest raw footprint (7.0 GB)**, chosen purely for fastest
  acquisition/verification. This criterion (max sessions, then min bytes) is uncorrelated with the HD-tuning
  individual-identity signal — it is an acquisition-efficiency choice, made blind to any score.
- **Structure verified via h5py before freezing** (one session, `sub-A0667_ses-20230330T090240`): same layout as
  A0642/A0670 — `scratch/Cell registration` (+ `Cell registration scores`) cross-session tracking,
  `processing/ophys/DfOverF/ROI_dFF` graded per-cell dF/F, `acquisition/head-direction` (range [0, 2π], 0 NaN),
  `processing/ophys/ImageSegmentation/PlaneSegmentation/id`. CellReg shape of that session = 125×16.

sub-A0667 is the **confirmation set**: it was never used to choose the fingerprint, the floor, or this rule.

## 2. The fingerprint — REUSED EXACTLY from `PREREG_RICHER.md` (`5140cb1`), UNCHANGED

The per-(cell,session) richer fingerprint is byte-identical to the frozen richer definition and is **not re-opened**:
- **Block A** — PD-aligned (von Mises µ), **mean-centered, NON-variance-normalized GRADED** tuning curve (120 bins,
  σ=1.5 circular smoothing; graded amplitude retained).
- **Block B** — the same **6 HD-derived session-local scalars**: MVL, peak-to-baseline, FWHM, circular skewness,
  secondary-peak ratio, **within-session odd/even split-half reliability**. The **circular / cross-session
  reliability feature is EXCLUDED as circular leakage** (it would require CellReg, the scoring label), exactly as
  in the richer prereg — only the within-session split-half reliability is used.
- All 126 dims z-scored across the cohort's present cell-sessions (label-free). Similarity = **negative
  standardized Euclidean distance**. 120 bins, σ=1.5, ±45° PD-matched distractor band, MVL ≥ 0.2 reliability
  floor, cells present in ≥5 sessions, all ordered earlier→later pairs, pair requires ≥10 jointly-reliable cells.

The scorer is `confirm_676_richer.py` (`5140cb1`), **reused unmodified**; a thin runner `confirm_676_fresh.py`
calls its byte-identical `run_subject_cohort` on **sub-A0667 only** and writes `artifacts676/r2_fresh_result.json`
(it does not touch `r2_richer_result.json`). No scoring logic is reimplemented.

## 3. The floor — REUSED EXACTLY from `PREREG_CONFIRM.md` (`a071dc1`), NOT re-opened

CONFIRMED-on-a-cohort requires **BOTH**, byte-identical to the confirmation freeze:
- **(A) Null separation:** observed PD-matched tie-fair top-1 > null_mean + 5·null_SD, null = within-band
  **shuffled-identity** permutation distribution, **nperm = 2000**.
- **(B) Fold-above-chance with CI separation:** bootstrap-95%-CI **lower bound ≥ 1.5 × within-band analytic
  chance** (chance = mean over queries of 1/band-candidate-count; bootstrap unit = global cell).

Primary statistic = **PD-matched-distractor (±45°) tie-fair top-1, predict-later-from-earlier**. No looser floor;
no post-hoc fingerprint or floor tuning after seeing scores.

## 4. HD-shuffle artifact control — REUSED EXACTLY (`a071dc1` condition 2)

Recompute the richer fingerprint from `ROI_dFF` binned by a circularly time-shifted head-direction (independent
large random shift per session; breaks ΔF/F↔HD binding, preserves per-signal temporal structure + per-cell
activity stats), at reliability-floor 0 (same cells both ways, so collapse is demonstrated, not an exclusion
artifact). A cohort's signal is **HD-driven (control PASSES)** iff its **relfloor-0 HD-shuffle fold < 1.5×**
(the floor multiplier) — i.e. the shuffled fingerprint cannot itself reach the 1.5×-chance bar. This is the exact
pass criterion the richer result and review applied (shuffle folds 1.08–1.38× all below 1.5×).

## 5. DE-NOVO CONFIRMED DECISION RULE (frozen BEFORE scoring sub-A0667 — the only new element)

**CONFIRMED** iff **all three** hold on sub-A0667 (and only sub-A0667):

1. **Primary cohort passes the floor.** sub-A0667's **LARGEST CellReg cohort** — pre-designated purely by
   structure as the cohort with the **most sessions** (ties broken by most global cells), i.e. the
   highest-statistical-power cohort, **fixed before any score** — clears the pre-committed floor (**gate A AND
   gate B**).
2. **Majority of cohorts pass the floor.** **≥ 50%** of sub-A0667's **scorable** CellReg cohorts clear the floor
   (A AND B). "Scorable" = the frozen scorer's own entry criteria (CellReg cohort with ≥8 sessions that yields a
   non-None score, i.e. ≥1 valid earlier→later pair with ≥10 jointly-reliable cells) — no new choice is
   introduced; the denominator is whatever the frozen scorer admits.
3. **HD-shuffle control passes on every passing cohort.** Each cohort counted as a pass in (1)/(2) must have
   relfloor-0 **HD-shuffle fold < 1.5×** — so every claimed pass is demonstrably HD-tuning-driven, not a stable
   non-HD (amplitude/baseline/ROI) artifact. If any passing cohort's shuffle fold ≥ 1.5×, that cohort does **not**
   count and the rule is re-evaluated without it.

**Why this rule, and why it is a standard out-of-sample replication bar (justified before seeing scores):**
- The **largest/highest-power cohort as the primary endpoint** is the governance review's own explicit
  recommendation ("largest cohort of a NEW, as-yet-unscored subject clears floor A+B with HD-shuffle collapse").
  It is designated by session count alone — a structural, score-blind property — so it cannot be chosen to match
  a hoped result.
- The **majority (≥50%) clause** guards against a single lucky cohort carrying the claim: replication must be the
  rule, not the exception, across the subject's independent CellReg cohorts.
- The **HD-shuffle-on-every-pass clause** directly answers the one substantive caveat the review raised about the
  richer fingerprint (graded amplitude can ride a partially-stable non-HD channel) — it forces each confirming
  cohort to be HD-driven.
- This rule does **not** name any specific cohort by identity, does **not** reference a discovery cohort (there is
  none on this subject), and is evaluated on data that chose nothing. It is strictly a held-out replication test.

**NOT-CONFIRMED** iff the three-part rule is not met (primary cohort fails, or <50% of cohorts pass, or a would-be
passing cohort fails HD-shuffle and the remainder no longer satisfies 1+2). Then **R2 stays
EXPLORATORY-POSITIVE-strengthened** — an accepted, honest endpoint. Do **not** stretch; do **not** relax the
frozen floor; do **not** re-shop the rule.

**PARTIAL** (explicitly labelled, never CONFIRMED): report exactly which of (1)/(2)/(3) held.

## 6. Post-verdict governance

- **CONFIRMED → this is the program's FIRST CONFIRMED individual-specificity signal → FLAG FOR MANDATORY
  INDEPENDENT REVIEW before ANY promotion. Do NOT self-promote.**
- **NOT-CONFIRMED → preserve R2 as EXPLORATORY-POSITIVE-strengthened; honest, acceptable endpoint.**

## 7. Scope guard

Tuning-fingerprint IDENTITY persistence — a **necessary condition** for individual reconstruction, NOT
reconstruction, NOT identity/consciousness. 1P calcium, ADn HD cells, now a third subject, up to ~weeks.
No overclaim. Null preserved.
