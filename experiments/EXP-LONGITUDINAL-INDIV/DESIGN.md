# EXP-LONGITUDINAL-INDIV — Design & Feasibility

**Direction:** WP-B / R2 individual-specificity (director top-priority breakthrough target)
**Date:** 2026-11-28
**Status:** DESIGN + light feasibility (CPU-free). No scaled run. Flagged for independent design review.
**Modality scope:** 2-photon calcium (NOT the ephys reconstruction benchmark). This tests individual
IDENTITY PERSISTENCE — a *necessary condition* for individual reconstruction, not reconstruction itself.

## The R2 question
Does an individual tracked cell carry a STABLE, individual-specific ICMS-response fingerprint across time,
such that cell-i at time T identifies cell-i at time T+Δ BETTER than a mismatched (different) cell — the
gold-standard within-individual-stability vs across-individual-confusability test?

This is distinct from:
- RECON-B1c (biophysical-model transplant): this is temporal within-cell identity on real tracked cells.
- molectype (type-explains-features): this is single-cell identity, not type membership.

## Dataset (acquired + verified this campaign)
DANDI:001868 "Chronic ephys + 2P calcium of mouse S1 during ICMS learning" (CC-BY, OPEN).
`${OBRI_DATA_DIR}/dandi/001868` (gitignored). sub-ICMS43 = 8 ophys sessions, 2022-01-11 → 2022-03-03 (~7 wk).

### What the fingerprint actually IS (feasibility finding — reshapes the design)
Each cell's per-session fingerprint = the `activation` row in `PlaneSegmentation_ControlSurvey`:
a **BINARY (0/1)** vector over ICMS `stimulus_conditions` = (current_uA ∈ {2,5,7,10}) × (stim_channel).
It is "was this cell activated by this ICMS condition, yes/no" — **NOT graded ΔF/F**. Sparse: mean ~2–3
active of 28 conditions per cell.

### Verified same-cell tracking
`roi_id_source` is the cross-session tracker. **250 cells are present in ALL 8 sessions** (confirmed).

### CRITICAL feasibility constraint — stimulation channels DRIFT across sessions
The experimenters changed which electrodes they stimulated over the learning course:

| sessions | dates | stim channels |
|---|---|---|
| 1–4 | Jan 11, Jan 21, Jan 27, Feb 05 | {8,12,14,17,23,25,32} — identical, all 28 conditions |
| 5 | Feb 12 | {8,12,14,28,32} |
| 6 | Feb 19 | {6,12,14,27,28,32} |
| 7 | Feb 25 | {6,7,12,14,21,28,32} |
| 8 | Mar 03 | {6,22,28,30} |

- **0 conditions are common to all 8 sessions.** Union = 56 conditions.
- **Session 1 vs session 8 share ZERO conditions** → a fixed-condition fingerprint across the full 7-week
  span is **impossible**. The "7-week individual-specificity test" as literally framed is NOT testable here.
- Channel choice is itself part of the ICMS-learning protocol (electrodes were changed as learning
  progressed), so **channel drift is entangled with the learning trajectory** — it is the dominant confound,
  and it is structural (you cannot hold stimulation fixed across the span).

### The clean usable window
- **Sessions 1–4 (Jan 11 → Feb 05, ~3.5 weeks): identical 28-condition set, 250 tracked cells.** This is the
  only block with fixed stimulation and is the PRIMARY test window.
- Sessions 1–7 share a reduced 12-condition set (channels {12,14,32} × 4 currents) → a longer window
  (~6.5 wk) but a tiny sparse fingerprint (SECONDARY / exploratory, low power).

### Fingerprint information ceiling (honest limitation)
On the clean block, fingerprints are sparse binary: active conds/cell ≈ [2.09, 3.06, 1.31, 3.09] per session.
Unique fingerprints per session among 250 cells = 73 / 107 / 68 / 59 → **many cells share identical sparse
fingerprints (ties)**. All-zero cells per session = 36 / 5 / 72 / 2. Implications:
- Per-cell information is LOW; identification has a low ceiling and must be **tie-aware**.
- All-zero-fingerprint cells in a session carry no signal that session → must be excluded or scored as null.
- A within-individual-stability signal, if present, will be modest; the mismatched-cell null is the arbiter.

## Design (what IS feasible)
The test is identification: does an earlier-session fingerprint pick out the SAME cell in a later session
better than chance / better than a mismatched-cell null? Primary analysis on the clean 4-session block.
Confound-control analyses separate a stable individual component from the learning-driven change. Full
pre-registered manifest + decision rule in `PREREG.md` (frozen before any scoring).

## Honesty / boundary statements
- Full 7-week fixed-condition individual-specificity is **untestable** with this representative sample
  (zero common conditions end-to-end). The clean claim window is ~3.5 weeks (sessions 1–4).
- This is a LEARNING paradigm: tuning drifts by design, AND stimulation itself was changed. "Stability" is
  confounded with learning stage; the design isolates relative-ranking persistence as the learning-robust
  component (see PREREG §Confounds).
- Positive result would be a *necessary condition* for individual reconstruction (identity persists), NOT
  reconstruction, NOT identity/consciousness. No overclaim.
- A null is preserved and fully specified.
