# MANDATORY INDEPENDENT REVIEW REQUEST — Cross-dataset R2 generality (DANDI:001431)

**Status: AWAITING INDEPENDENT REVIEW. Do NOT update the confirmed claim's generality until reviewed.**
Raised by: cross-dataset reconstruction subagent, 2026-11-28. This is a generality-UPGRADE result (would move
`CLM-INDIV-SPECIFICITY` from within-dataset to cross-dataset general), so per program discipline it carries a
mandatory-review gate and is NOT self-promoted.

## Claim under review
Individual tuning-fingerprint identity persistence, CONFIRMED within DANDI:001676 (1P calcium / ADn /
head-direction), **replicates on DANDI:001431 (ephys / mouse V1 / drifting-grating orientation-direction, 15
days)** under a frozen de-novo prereg. The rate-normalized tuning-SHAPE fingerprint clears the pre-committed
floor (gates A+B) pooled and in 5/5 animals, survives the condition-shuffle artifact control, and thus meets
the frozen CONFIRMED-GENERAL rule.

## What a reviewer should check
1. **Ancestry:** prereg `6ece5c0` precedes this result (git log). Floor + decision rule were frozen before any
   score. Confirm no back-fitting.
2. **Floor parity:** gates A (z≥5) and B (CI-lower ≥ 1.5×chance) are byte-identical in intent to the confirmed-676
   floor `a071dc1`; confirm they were not relaxed for 001431.
3. **The decisive decomposition:** SHAPE passes AFTER rate normalization (fold 4.16×). Confirm this is the
   correct analog of 676's PD/shape control and that RATE-ONLY also passing does not undercut the SHAPE claim
   (it is reported as a separable additional channel).
4. **Leakage:** reliability gate is within-day split-half (no cross-session info); identity used only as label
   + candidate restriction; predict-later-from-earlier. Confirm no leakage.
5. **Bootstrap weighting quirk** (CI centers below pair-weighted obs) — same as 676; gate B uses CI-lower and
   still clears. Confirm acceptable.
6. **Candidate band choice:** same-animal restriction as the hard-distractor analog. A reviewer may weigh
   whether a finer within-animal distractor band (e.g. preferred-orientation-matched) would be a stricter
   test, as 676's ±45° PD band was. The current band is less aggressive than 676's; whether the rate-normalized
   SHAPE control sufficiently substitutes is a reviewable judgment.
7. **Tracking co-dependence:** re-identification partially co-tests the authors' spike-sorting stability.

## Artifacts
- Prereg (frozen): `PREREG_CROSSDATASET.md` (`6ece5c0`)
- Code: `crossdataset_001431.py`
- Result: `R2_CROSSDATASET_RESULT.md`, `artifacts431/r2_crossdataset_result.json`
- Scout/feasibility: `CROSSDATASET_SCOUT.md`, `scout_crossdataset_001431_verify.py` (`d9d37d6`)

## Disposition options for the reviewer
- **UPHOLD →** upgrade `CLM-INDIV-SPECIFICITY` to CROSS-DATASET general (modality/region/variable-robust).
- **QUALIFY →** uphold with a stricter within-animal distractor band or additional dataset before upgrading.
- **REJECT →** identify a flaw (leakage, band too lenient, artifact) and keep the claim within-dataset.
