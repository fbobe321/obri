# EXP-LONGITUDINAL-INDIV — Pre-registration (FROZEN before scoring)

**Freeze commit:** recorded in git log for this file; no hypothesis scoring was run before this file was
committed. The exploratory pilot (`pilot_identification.py`) is run AFTER this freeze and is labelled
EXPLORATORY — it does not substitute for the pre-registered analysis, which requires the full asset set and
independent design review before it runs.

## Hypothesis
**H1 (individual-specificity):** A tracked cell's binary ICMS-activation fingerprint identifies the SAME cell
in a later session better than a mismatched (different) cell — within-individual stability exceeds
across-individual confusability, above a shuffled-identity null.

**H0 (null, preserved):** Fingerprint similarity between cell-i(T) and cell-i(T+Δ) is no greater than between
cell-i(T) and a random other cell-j(T+Δ); identification accuracy ≈ shuffled-identity null.

## Frozen data manifest
- Dataset: DANDI:001868 sub-ICMS43, 8 ophys sessions (sorted by date).
- Cells: the **250 `roi_id_source` present in all 8 sessions** (`artifacts/tracked_ids.npy`).
- Fingerprint: the binary `activation` row per cell, columns = conditions aligned by (current_uA, stim_channel).
- **PRIMARY window:** clean block = sessions {2022-01-11, 2022-01-21, 2022-01-27, 2022-02-05}, 28 shared
  conditions (`artifacts/fp_clean_block.npy`, shape (4,250,28)).
- **SECONDARY window (exploratory, low power):** sessions 1–7, 12 shared conditions (channels {12,14,32}×4)
  (`artifacts/fp_reduced_sess7.npy`).
- **EXCLUDED:** full-8-session fixed-condition test — 0 common conditions, structurally impossible.

## Primary analysis (pre-registered)
**Direction / leakage control:** always predict a LATER session from an EARLIER session (train=earlier T,
query=later T+Δ). No same-session identification. Nulls are cell-disjoint by construction (identity shuffle).

**Similarity metric:** Jaccard similarity on binary fingerprints (primary); cosine as a robustness check.
Cells with an all-zero fingerprint in EITHER session of a pair are excluded from that pair (no signal).

**Identification score (tie-aware):** for each query cell-i(T+Δ), rank all 250 reference cells(T) by similarity.
- Top-1 accuracy with **tie-fair credit**: if cell-i's true match is tied with k others at the top, credit = 1/(#tied at max). Report top-1 and top-5 accuracy.
- Primary statistic: **mean tie-fair top-1 identification accuracy**, averaged over all ordered
  earlier→later session pairs in the clean block (6 pairs).

**Null distribution:** permute the query→reference identity map (shuffle which later-cell corresponds to which
earlier-cell) ≥ 5000 times; recompute identification accuracy each shuffle. This is the mismatched-cell null.

**Uncertainty:** cluster bootstrap over CELLS (resample the 250 cells with replacement, 2000 draws) for a 95%
CI on the observed accuracy. The cell is the resampling unit (identification scores across pairs for the same
cell are not independent).

**Decision rule (FROZEN):**
- **GO / positive (individual-specificity supported):** observed mean tie-fair top-1 accuracy exceeds the 99th
  percentile of the shuffled-identity null (one-sided, α=0.01) AND the bootstrap 95% CI lower bound exceeds
  the null median AND accuracy > top-5 chance (5/250=0.02) by a factor ≥ 3 (i.e. ≥ 0.06 top-1). All three
  must hold.
- **NULL / negative:** observed accuracy within the null's 95% interval → fingerprints do NOT carry a
  recoverable individual signature at this information level. Report as a scoped honest negative; preserve H0.
- **AMBIGUOUS:** passes permutation but fails bootstrap-CI or effect-size floor → underpowered;
  report as "signal too weak to be useful," do not claim individual-specificity.

## Confound controls (pre-registered — the learning confound is primary)
This is an ICMS-LEARNING dataset: tuning drifts by design and stimulation channels were changed. Controls:

1. **Global activity-drift control.** Per-session activation rate differs (0.04–0.14). Recompute identification
   after per-session mean-centering / rate-matching (rank-transform similarities within session). A signal that
   survives rate control is not an artifact of some cells being globally more active.

2. **Relative-ranking persistence (learning-robust component).** Build the 250×250 cell-cell fingerprint
   similarity matrix per session; Mantel-correlate the matrix at T with the matrix at T+Δ (permutation test).
   Rationale: even if every cell's absolute tuning drifts with learning, a STABLE individual component predicts
   that the *cell-to-cell similarity geometry* persists. This is the learning-robust version of the claim.

3. **Learning-gap dependence.** Compute identification accuracy as a function of inter-session gap (adjacent
   early pairs vs far pairs within the block). If accuracy decays to null as the learning gap grows, the
   fingerprint is NOT separable from the learning trajectory → report that boundary honestly. If accuracy is
   gap-insensitive, a stable individual component is supported.

4. **Fingerprint-richness floor.** Repeat the primary test restricted to cells with ≥2 active conditions in
   both sessions (removes trivially-tied sparse cells). Report whether the effect is carried only by richer cells.

## Secondary (exploratory, explicitly low-power)
Reduced 12-condition fingerprint over sessions 1–7 (~6.5 wk). Same metric/null. Flagged low-power (tiny sparse
vector); used only to probe whether any signal extends beyond the 3.5-week clean window. Not part of the GO rule.

## What would make this a SCALED run (requires independent design review first)
- Acquire the remaining sub-ICMS43 assets / any additional tracked animals in DANDI:001868 to raise the number
  of tracked cells and sessions with fixed conditions.
- Confirm whether richer per-condition response data (graded ΔF/F traces, not just binary activation) is
  available in the full assets — graded fingerprints would raise the information ceiling substantially.
- If the pilot shows power on the clean block, pre-commit the scaled multi-animal version before running.

## Non-negotiables
Private; preregister+FREEZE before scoring (this file); predict-later-from-earlier (no leakage); cell-disjoint
nulls; honest about the learning confound and the representative-sample limit; preserve a null; no overclaim
toward reconstruction / identity / consciousness.
