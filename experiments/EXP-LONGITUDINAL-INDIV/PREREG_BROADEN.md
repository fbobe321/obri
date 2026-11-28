# EXP-LONGITUDINAL-INDIV / 001676 — R2-BROADEN subject-generality pre-registration (FROZEN before scoring)

**Purpose.** The R2 individual-specificity (tuning-fingerprint identity-persistence) signal is **CONFIRMED on one
fresh out-of-sample subject** (sub-A0667; `R2_FRESH_RESULT.md` `1f97e24`, mandatory review `db5210f`), scoped as
*first-in-series, ONE independent confirmation subject*. The reviewer's path from first-in-series to a GENERAL
claim is **broader replication across more subjects**. This document freezes that broaden test **before any score,
feature, or tensor is computed on any new subject.** It changes **nothing** about the fingerprint or the floor —
both are reused **byte-identical** — and adds only (a) a frozen 5-subject target set chosen score-blind, (b) the
per-subject PASS rule (identical to the fresh-confirm de-novo rule), and (c) the BROADEN verdict rule.

**Date:** 2026-11-28. **Constraints:** private; predict-later-from-earlier (no leakage); CellReg = scoring label
ONLY, never a feature; GPU/light-CPU single-threaded; NO NEURON; null preserved; raw NWB gitignored
(`${OBRI_DATA_DIR}/dandi/001676`), never committed.

---

## 1. SCORE-BLIND TARGET SET — exactly 5 further 001676 subjects (FROZEN before scoring)

DANDI:001676 has **14 subjects**. Three are already scored and are **excluded**: sub-A0642 (discovery),
sub-A0670 (richer replication), sub-A0667 (fresh confirmation). The target set is selected by the **identical
acquisition-footprint criterion that picked A0667: session count (descending), then raw size (ascending)** —
an acquisition-efficiency ordering, uncorrelated with the HD-tuning identity signal, computed **blind to any
score** from the public DANDI asset manifest (`api.dandiarchive.org`, queried 2026-11-28).

Full 14-subject footprint (score-blind), already-scored marked `[S]`:

| rank | subject | sessions | raw GB | status |
|---|---|---|---|---|
| 1 | sub-A0670 | 75 | 6.08 | `[S]` already (richer replication) |
| 2 | sub-A0667 | 75 | 6.99 | `[S]` already (fresh confirmation) |
| 3 | **sub-A0668** | 75 | 17.88 | **TARGET 1** |
| 4 | **sub-A0662** | 72 | 5.00 | **TARGET 2** |
| 5 | sub-A0642 | 70 | 8.56 | `[S]` already (discovery) |
| 6 | **sub-A0683** | 7 | 0.38 | **TARGET 3** |
| 7 | **sub-A0682** | 7 | 0.63 | **TARGET 4** |
| 8 | **sub-A0678** | 7 | 1.19 | **TARGET 5** |
| 9 | sub-A0676 | 7 | 1.44 | (next in line; not in target set) |
| 10 | sub-A0671 | 7 | 2.41 | |
| 11–14 | sub-A8618/A8613/A8616/A8608 | 1 | 0.06–0.11 | single-session |

**FROZEN TARGET SET (the exact top-5 new subjects by the A0667 criterion):**
**sub-A0668, sub-A0662, sub-A0683, sub-A0682, sub-A0678.**

All 5 will be scored and **all 5 reported (including failures)**. No dropping, no adding-until-the-count-is-liked.

### 1a. KNOWN STRUCTURAL CEILING (disclosed score-blind, BEFORE scoring)

The frozen scorer admits only CellReg cohorts with **≥ 8 sessions** (`run_subject_cohort`: `if shape[1] < 8:
continue`) — the longitudinal depth the predict-later-from-earlier test needs. This is a property of the **frozen
scorer**, knowable from CellReg matrix *shape* (structure, not a score — the same pre-freeze structure check
PREREG_FRESH §1 applied to A0667). Across the whole dandiset **only 5 subjects have ≥8 sessions** (A0642, A0670,
A0667 — all already scored — plus **A0668 and A0662**). The other 9 subjects have ≤7 sessions.

Therefore, **before scoring**, by one-session structural inspection (CellReg shapes verified 2026-11-28):

- **sub-A0668** — probe CellReg 589×19 (≥8) → **scorable**.
- **sub-A0662** — probe CellReg 233×37 (≥8) → **scorable**.
- **sub-A0683** — CellReg 88×7; **sub-A0682** — 124×7; **sub-A0678** — 263×7. All registration blocks are
  **7-session (shape[1]=7 < 8)** → the frozen scorer admits **zero** scorable cohorts → these three are
  **structurally unscoreable** and will trivially register as NOT-CONFIRMED. This is a **structural ceiling of the
  open dataset, NOT a signal failure** — the dandiset simply does not contain 5 new subjects with the longitudinal
  depth this test requires. It is disclosed here, pre-freeze, so it cannot be used post-hoc to shop a denominator.

(All 5 targets have the required `DfOverF/ROI_dFF` graded dF/F and `acquisition/head-direction` [0,2π] present —
verified score-blind; the three 7-session subjects fail only on longitudinal depth, not data type.)

## 2. Fingerprint + floor — REUSED EXACTLY (byte-identical), NOT re-opened

- **Fingerprint:** `PREREG_RICHER.md` (`5140cb1`) — PD-aligned (von Mises µ), mean-centered, NON-variance-normalized
  **graded** 120-bin tuning curve + the same **6 HD-derived scalars** (MVL, peak-to-baseline, FWHM, circular
  skewness, secondary-peak ratio, within-session split-half reliability); **cross-session reliability EXCLUDED as
  circular leakage**. 126 dims z-scored across present cell-sessions (label-free). Similarity = **negative
  standardized Euclidean distance**. 120 bins, σ=1.5, ±45° PD-matched band, MVL≥0.2, cells in ≥5 sessions, all
  ordered earlier→later pairs, pair requires ≥10 jointly-reliable cells.
- **Floor:** `PREREG_CONFIRM.md` (`a071dc1`) — **(A)** obs PD-matched tie-fair top-1 > null_mean + 5·null_SD,
  within-band shuffled-identity null, **nperm=2000**; **(B)** bootstrap-95%-CI lower ≥ **1.5× within-band chance**,
  bootstrap unit = global cell. Primary statistic = PD-matched (±45°) tie-fair top-1, predict-later-from-earlier.
- **HD-shuffle artifact control:** `a071dc1` cond. 2 — refit fingerprint from `ROI_dFF` binned by a circularly
  time-shifted HD (per-session random shift), at reliability-floor 0 (same cells). A cohort is **HD-driven
  (control PASSES)** iff its **relfloor-0 HD-shuffle fold < 1.5×**.

The scorer is `confirm_676_richer.py` (`5140cb1`), reused **unmodified**. A thin runner `confirm_676_broaden.py`
calls its byte-identical `run_subject_cohort` on the 5 frozen targets and writes
`artifacts676/r2_broaden_result.json`. No scoring, fingerprint, floor, null, bootstrap, or HD-shuffle logic is
reimplemented. `r2_fresh_result.json` / `r2_richer_result.json` are NOT touched.

## 3. PER-SUBJECT PASS RULE — IDENTICAL to the fresh-confirm de-novo rule (PREREG_FRESH §5)

A subject **PASSES** iff **all three** hold on that subject (and only that subject):

1. **Primary cohort passes the floor.** The subject's **LARGEST CellReg cohort** (most sessions; ties → most global
   cells; fixed by structure before any score) clears the pre-committed floor **gate A AND gate B**.
2. **Majority of cohorts pass.** **≥50%** of the subject's **scorable** cohorts (the frozen scorer's own admission:
   ≥8-session CellReg cohort yielding a non-None score) clear the floor (A AND B).
3. **HD-shuffle collapses on every passing cohort.** Each cohort counted as a pass in (1)/(2) has relfloor-0
   HD-shuffle fold **< 1.5×**.

A subject with **zero scorable cohorts fails (1) and (2) vacuously → NOT-CONFIRMED (structural)**, reported as such
and distinguished from a signal failure. No looser floor; no post-hoc fingerprint/floor tuning after seeing scores.

## 4. BROADEN VERDICT RULE (FROZEN before scoring)

Two denominators are pre-stated (no post-hoc denominator shopping):

- **STRICT fraction = (subjects passing) / 5** over ALL frozen targets. By §1a its hard ceiling is **2/5** (the 3
  seven-session subjects are structurally unscoreable). Reported for completeness and honesty.
- **PRIMARY (signal-relevant) fraction = (subjects passing) / N_scorable** over the subjects the frozen scorer
  admits (expected N_scorable = 2: A0668, A0662).

**PRIMARY BROADEN verdict (pre-stated):**
- **SUBJECT-GENERAL (strengthens the confirmed claim toward general)** iff **ALL scorable new subjects pass**
  (expected 2/2). Combined with the 3 prior confirmations this would make **5 subjects** carrying the signal under
  the identical frozen rule → **FLAG FOR MANDATORY INDEPENDENT REVIEW before updating the claim's generality; do NOT
  self-promote.**
- **PARTIAL / SUBJECT-VARIABLE** iff **some but not all** scorable new subjects pass (e.g. 1/2). Honest, informative,
  accepted outcome: the signal is real but subject-variable; the confirmed first-in-series claim is **preserved and
  scope-qualified**, not promoted to general.
- **NON-REPLICATING** iff **0** scorable new subjects pass. Preserve prior CONFIRMED result, flag tension for review.

**Pre-stated scope limit (disclosed before scoring):** because DANDI:001676 contains only **2** new subjects with
≥8-session longitudinal depth, this open-data broaden test can reach at most *"replicated on 2 further subjects
(5 total)"* — it **cannot** attain a 4/5-subject general bar on this dataset. A broader-than-5-subject general claim
would require a different dataset (future work). This is an honest ceiling of the available open data, not a result.

## 5. Governance & scope guard

- SUBJECT-GENERAL → first move toward a general individual-specificity claim → **mandatory independent review**
  before any claim update. NOT self-promoted.
- PARTIAL / NON-REPLICATING → preserve the confirmed first-in-series claim; qualify scope honestly.
- **Scope (unchanged, no overclaim):** tuning-fingerprint IDENTITY PERSISTENCE — a *necessary condition* for
  individual reconstruction; 1P calcium, anterodorsal-thalamus HD cells, up to ~weeks. **NOT** reconstruction,
  **NOT** identity/consciousness, **NOT** recovery of a neuron's computation. Null preserved. Do not stretch; do not
  relax the frozen floor; do not re-shop the rule.
