# EXP-LONGITUDINAL-INDIV / 001676 — RICHER-FINGERPRINT pre-registration (FROZEN before scoring)

**Purpose.** The confirmation test (`PREREG_CONFIRM.md`, `R2_CONFIRM_RESULT.md`, floor frozen at `a071dc1`)
found a REAL, REPLICATED (2 subjects, 6 cohorts, z=16–80 above the mismatched-cell null), HD-tuning-driven
(HD-shuffle artifact control PASSED) shape-beyond-preferred-direction individual-identity signal that is
**MODEST**: it failed the pre-committed de-novo magnitude floor on all 6 cohorts (point folds 1.39–2.07×
within-band chance; bootstrap-CI-lower never reached 1.5× chance) → NOT-CONFIRMED, EXPLORATORY-POSITIVE.

That test used a **SHAPE-ONLY** fingerprint: per-cell tuning curve, PD-removed by circular-mean (von Mises µ)
alignment, then **per-curve z-scored** — which *discards graded amplitude* and reduces each cell to a unit-norm
residual shape. **Hypothesis (reviewer pt 4 / confirm-agent route i):** a richer per-cell fingerprint that
**retains graded amplitude** and adds **multiple HD-derived shape features** (beyond the single PD label) carries
more individual-discriminative information and may lift the effect over the **SAME, UNCHANGED** pre-committed
floor.

**This is ONE disclosed test — the LAST fingerprint variant on 001676.** The fingerprint and metric below are
frozen (committed) BEFORE any score is computed. The floor and all controls are IDENTICAL to `PREREG_CONFIRM.md`
and are NOT re-opened. If it fails, the honest endpoint is: "individual tuning-identity signal is real +
replicated but modest; not confirmable with available fingerprints on this substrate." No further variants.

**Date:** 2026-11-28. **Constraints:** private; predict-later-from-earlier (no leakage); CellReg = scoring label
ONLY, never a feature; light-CPU single-threaded; NO NEURON; null preserved.

---

## 1. The RICHER fingerprint (frozen definition — the ONLY thing that changes vs `a071dc1`)

Per `(cell, session)`, starting from the **identical** tuning curve as the confirmation: mean `ROI_dFF` binned by
continuous `head-direction`, 120 bins, light circular smoothing (σ=1.5 bins). PD = von Mises µ (MLE), same as
confirmation. The fingerprint is the concatenation of two blocks:

**Block A — PD-aligned GRADED tuning curve (amplitude RETAINED).** The tuning curve, circularly aligned by its
von Mises µ (exactly the confirmation's PD-removal), then **mean-centered only** (subtract the curve's own mean to
drop the DC/baseline-fluorescence offset) and **NOT variance-normalized**. Length 120. Because it is not divided
by its own std, each cell's tuning *depth/amplitude* is retained as the vector's scale — this is the single
substantive departure from the shape-only confirmation (which z-scored each curve to unit norm, erasing
amplitude).

**Block B — HD-derived scalar shape features (all 6 computed per session, all session-local, all beyond the single
PD label):**
1. **MVL** — mean vector length (tuning concentration).
2. **Peak-to-baseline amplitude** — (max − min) of the smoothed curve (graded tuning depth).
3. **FWHM width** — full width at half-max of the main peak, in bins (tuning sharpness; distinct from MVL).
4. **Circular skewness** — 2nd-harmonic circular skewness of the tuning distribution (peak asymmetry).
5. **Secondary-peak ratio** — (2nd-highest local maximum − baseline) / (main peak − baseline) (multimodality).
6. **Within-session split-half reliability** — Pearson r between the cell's odd-timepoint and even-timepoint
   tuning curves (HD-derived, session-local tuning stability).

**Standardization + metric (frozen):** every one of the 120 + 6 = **126 dimensions** is z-scored across the
*population of all present (not-NaN) cell-sessions in the cohort* (population statistics only — uses NO CellReg
identity, so no leakage; a single, reliability-independent transform, which is robust for both the normal and the
HD-shuffled extractions where tuning reliability collapses; standardizing Block-A per-bin-across-cells **retains
each cell's graded amplitude relative to the population**, the opposite of the confirmation's per-curve
normalization). Similarity between two standardized
fingerprints = **negative standardized Euclidean distance** (`S = −‖fp_later − fp_earlier‖₂`). Euclidean (not
cosine/correlation) is chosen deliberately so that graded amplitude differences contribute to discrimination —
the whole point of the richer fingerprint. (Pearson-on-shape, the confirmation's metric, is amplitude-blind.)

**Why "cross-session reliability" is NOT a feature (leakage guard).** The route-(i) sketch listed "cross-session
tuning reliability." Computing that requires linking the same cell across sessions = using CellReg, which is the
scoring label — a feature built from the label then used to predict the label is circular leakage. It is therefore
**excluded**; feature 6 uses only *within-session* odd/even split-half reliability, which needs no cross-session
link.

Everything else is byte-identical to the confirmation (`confirm_676.py`, freeze `a071dc1`): 120 bins, σ=1.5,
von Mises-µ alignment, ±45° PD-matched distractor band, reliability floor MVL ≥ 0.2, cells present in ≥5 sessions,
all ordered earlier→later session pairs, pair requires ≥10 jointly-reliable cells.

## 2. Pre-committed floor — REUSED UNCHANGED from `PREREG_CONFIRM.md` (NOT re-opened)

CONFIRMED on a cohort requires **BOTH**, exactly as frozen at `a071dc1`:
- **(A) Null separation:** observed top-1 > null_mean + 5·null_SD, null = within-band **shuffled-identity**
  permutation distribution (≥2000 perms).
- **(B) Fold-above-chance with CI separation:** bootstrap-95%-CI **lower bound ≥ 1.5 × within-band analytic
  chance** (chance = mean over queries of 1/band-candidate-count). Bootstrap unit = global cell (identical to
  confirmation).

Primary statistic = **PD-matched-distractor (±45°) tie-fair top-1**, predict-later-from-earlier. No looser floor,
no post-hoc tuning of the fingerprint after seeing scores.

## 3. Controls — IDENTICAL to the confirmation

- **(a) HD-shuffle artifact control.** Recompute the richer fingerprint from `ROI_dFF` binned by a circularly
  time-shifted head-direction (independent large random shift per session; breaks ΔF/F↔HD binding, preserves each
  signal's own temporal autocorrelation + per-cell activity stats). Richer-fingerprint identification **MUST
  collapse toward chance** under HD-shuffle, or the lift is a non-HD artifact (DOWNGRADE, do not confirm). Run at
  reliability-floor 0 (same cells both ways) so collapse is demonstrated, not an exclusion artifact.
- **(b) Replication.** Run the frozen statistic + floor on sub-A0642 cohorts (incl. the discovery cohort) AND
  sub-A0670 cohorts, exactly the 6 cohorts of the confirmation.

## 4. FINAL VERDICT RULE (frozen)

- **CONFIRMED** (program's FIRST confirmed individual-specificity signal → FLAG FOR MANDATORY INDEPENDENT REVIEW
  before any promotion): richer fingerprint clears the pre-committed floor (A+B) on the **discovery cohort** AND
  **≥1 further A0642 cohort** AND **≥1 new-subject (A0670) cohort**, AND survives the HD-shuffle control (shuffle
  collapses below floor) on ≥ the discovery cohort and the new subject.
- **NOT-CONFIRMED:** richer fingerprint also sub-threshold (fails floor on the discovery cohort, or fails to
  replicate on the new subject, or does not survive HD-shuffle). Preserve honestly; R2 stays EXPLORATORY-POSITIVE;
  report the ceiling. **This is the last fingerprint variant on 001676 — no further variants proposed.**
- **PARTIAL** (explicitly labelled, not CONFIRMED): passes on some but not the required set; report exactly which.

## 5. Scope guard

Tuning-fingerprint IDENTITY persistence — a necessary condition for individual reconstruction, NOT reconstruction,
NOT identity/consciousness. 1P calcium, ADn HD cells, 2 subjects. No overclaim. Null preserved.
