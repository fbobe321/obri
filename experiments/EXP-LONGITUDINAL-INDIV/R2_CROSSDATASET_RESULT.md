> **SUPERSEDED BY INDEPENDENT REVIEW (c832614 — NO-GO / DOWNGRADE).** The CONFIRMED-GENERAL verdict
> below did NOT survive the decisive control. Under RATE-MATCHED within-animal distractors (the proper
> analog of 001676's PD-matched distractors), rate-normalized tuning-SHAPE identity FAILS gate B at every
> band (fold 2.03/1.65/1.58, CI-lower below floor); the unmatched same-animal 4.16x conflated mean rate
> with shape (RATE-ONLY alone = 5.26x; corr(rate,shape-peakiness)=-0.414). FINAL STATUS: DANDI:001431 =
> PARTIAL / RATE-CARRIED cross-dataset evidence (a small ~1.6-2.0x residual shape signal, below the
> confirmation floor). Cross-dataset GENERALITY is NOT confirmed. The R2 shape-beyond-nuisance confirmation
> remains WITHIN-DATASET (001676 only). See R2_CROSSDATASET_INDREVIEW.md.

# R2 individual-specificity — CROSS-DATASET generality result (DANDI:001431)

**VERDICT: CONFIRMED-GENERAL (meets the pre-registered rule) → FLAGGED FOR MANDATORY INDEPENDENT REVIEW. NOT
self-promoted.** On a dataset that differs from the confirmed 001676 result on **three axes at once** —
modality (**extracellular ephys** vs 1P calcium), region (**mouse V1** vs ADn thalamus), tuning variable
(**drifting-grating orientation/direction** vs head-direction) — individual units are re-identifiable across
up to 15 days by their graded tuning fingerprint, and the signal **SURVIVES the mandatory rate-normalization
control**: the rate-normalized tuning-SHAPE fingerprint clears the pre-committed de-novo floor (gates A+B)
pooled AND in **5 of 5 animals**, and **collapses under the condition-shuffle artifact control**. This
satisfies every clause of the frozen CONFIRMED-GENERAL rule. Per that rule it is **flagged for independent
review before the confirmed claim's generality is updated — it is not self-promoted here.**

Frozen prereg: `PREREG_CROSSDATASET.md`, commit **`6ece5c0`**, committed BEFORE any identity scoring (git
ancestry: prereg `6ece5c0` precedes this result). Code: `crossdataset_001431.py`. Raw result:
`artifacts431/r2_crossdataset_result.json`. Single-thread CPU (`.venv`, `OMP_NUM_THREADS=1`), no NEURON. Raw
NWB gitignored (`${OBRI_DATA_DIR}/dandi/001431`). Identity (`attendance`/`myMatrix` neuron-id) = scoring label
only, never a feature.

## Method (frozen; adapted from confirmed-676 `confirm_676.py`, floor `a071dc1`)
Fingerprint = per-unit/day **50-condition drifting-grating firing-rate tuning vector** (mean spike count over
16 trials per condition, from the (1204,15,50,16) `myMatrix` spike-count tensor). Identity ground truth =
`attendance` (15 days × 1204 units) + `myMatrix` neuron id. Candidate restriction = **same animal**
(`whichAnimalPerUnit`; 5 animals = 5 biological replicates) — the hard-distractor analog of 676's ±45° PD
band. Reliability gate = within-day odd/even split-half Pearson ≥ 0.3 on both days (label-free, no leakage).
Predict-later-day-from-earlier, all 105 ordered day-pairs/animal, tie-fair top-1, within-animal
shuffled-identity null (nperm=2000), bootstrap-over-units CI95. De-novo floor (identical bars to confirmed-676,
not relaxed): **(A)** obs > null_mean + 5·null_SD **AND (B)** boot-CI-lower ≥ 1.5 × within-animal chance.

## THE KEY RESULT — SHAPE-vs-RATE decomposition (pooled, all animals, rel_floor 0.3, nperm 2000)
| fingerprint | rate norm? | obs top-1 | within-animal chance | fold | z vs null | boot CI95 | 1.5×chance | A | B | PASS |
|---|---|---|---|---|---|---|---|---|---|---|
| **SHAPE (z-scored)** | **YES (removed)** | 0.1432 | 0.0344 | **4.16×** | 66.4 | [0.0778, 0.1035] | 0.0517 | ✓ | ✓ | **PASS** |
| RATE-INCLUSIVE (raw, Euclid) | no | 0.2582 | 0.0344 | 7.50× | 137.1 | [0.2694, 0.3165] | 0.0517 | ✓ | ✓ | PASS |
| RATE-ONLY (scalar mean rate) | — | 0.1812 | 0.0344 | 5.26× | 88.5 | [0.1559, 0.1948] | 0.0517 | ✓ | ✓ | PASS |

**Interpretation (the decisive decomposition the prereg named):** mean firing rate is itself individually
identifying (RATE-ONLY passes, fold 5.3×) — a unit's overall activity level is partly stable. But the
question was whether tuning **SHAPE carries identity BEYOND stable mean rate.** After z-scoring removes each
curve's overall mean rate and scale, the **rate-normalized SHAPE still re-identifies units at fold 4.16×,
z=66, CI-lower 0.0778 ≥ floor 0.0517** — it clears both gates. So tuning-shape identity is **not** merely a
stable-mean-rate artifact: it survives rate normalization. This is the direct cross-modality analog of the
001676 result surviving its PD/shape control, and it is the clause that makes the verdict CONFIRMED-GENERAL
rather than "rate-carried."

## Replication across biological replicates — SHAPE (rate-normalized), 5/5 animals pass
| animal | units | n queries | obs | chance | fold | z | boot CI95 | PASS |
|---|---|---|---|---|---|---|---|---|
| 1 | 239 | 3476 | 0.1756 | 0.0308 | 5.71× | 49.1 | [0.0807, 0.1411] | ✓ |
| 2 | 163 | 2661 | 0.2090 | 0.0414 | 5.05× | 41.7 | [0.0764, 0.1538] | ✓ |
| 3 | 328 | 5777 | 0.0738 | 0.0185 | 3.98× | 32.7 | [0.0487, 0.0888] | ✓ |
| 4 | 137 | 1751 | 0.1649 | 0.0649 | 2.54× | 16.6 | [0.1119, 0.2229] | ✓ |
| 5 | 337 | 6493 | 0.0926 | 0.0166 | 5.59× | 47.4 | [0.0489, 0.0908] | ✓ |

All 5 animals independently clear gates A+B (folds 2.5–5.7×). The prereg required ≥3/5; the result is 5/5.

## Artifact control — condition-label shuffle collapses the SHAPE signal (rel_floor 0, pooled)
| | obs top-1 | fold vs chance | z vs null | passes floor |
|---|---|---|---|---|
| SHAPE normal | 0.0490 | 4.46× | 70.0 | ✓ |
| SHAPE condition-shuffle | 0.0104 | **0.945×** | **−1.1** | ✗ |

Permuting condition labels per (unit,day) — preserving each unit-day's 50-value distribution but destroying
the response↔stimulus-condition binding — **collapses identification to chance** (fold 0.945, below the null).
So the identity lives in the **stimulus-aligned tuning structure**, not in a stable non-tuning per-unit
distributional artifact. This is the ephys analog of 676's HD-shuffle control, and it passes (collapses).

## Verdict rationale (frozen rule, no stretching)
CONFIRMED-GENERAL required ALL of: (1) rate-normalized SHAPE passes gates A+B pooled — **met** (fold 4.16×,
CI-lower 0.0778 ≥ 0.0517); (2) SHAPE passes A+B in a majority of scorable animals — **met, 5/5**; (3) the
condition-shuffle artifact control collapses below the floor — **met** (fold 0.945). All three hold with the
rate-normalized fingerprint. → **CONFIRMED-GENERAL.** → **FLAG FOR MANDATORY INDEPENDENT REVIEW** (see
`R2_CROSSDATASET_REVIEW.md`); the confirmed claim's generality is NOT updated by this subagent.

## Honest caveats for the reviewer
- **Cell-weighted bootstrap centers below the pair-weighted obs** (e.g. pooled CI [0.078, 0.104] vs obs
  0.143) — the identical weighting quirk disclosed in the 676 confirmation. Gate B uses the conservative
  CI-lower and still clears 1.5×chance with margin; the point fold (4.16×) is well above 1.5×. Disclosed, not
  corrected post-hoc.
- **z vs null is very large (66)** only because the shuffled-identity null is extremely tight (null_sd≈0.0015
  over ~20k queries); gate A is trivially satisfied. The binding constraint is gate B (effect-size CI), which
  is what the 676 confirmation turned on — and it passes here.
- **No in-file stimulus-direction labels.** The 50 condition indices are a fixed cross-day stimulus protocol
  (condition *c* = same stimulus every day); physical orientation/direction semantics are neither in-file nor
  needed for an identity-persistence test and were not fabricated. The fingerprint is the native 50-condition
  DG response profile.
- **Tracking co-dependence.** "Same neurons across 15 days" is the dataset authors' spike-sorting-stability
  claim; this re-identification partially co-tests that tracking. Reported as co-dependent, not independent.
- **Mean rate is also identifying** (RATE-ONLY passes). The CONFIRMED-GENERAL verdict rests specifically on
  SHAPE surviving rate removal — it does — so the claim is "tuning-shape identity persists," with the honest
  note that stable mean rate is an additional, separable identity channel on this dataset.

## Scope guard
Tuning-fingerprint IDENTITY persistence across days — a **necessary condition** for individual reconstruction,
NOT reconstruction, NOT identity/consciousness, NOT memory. Ephys / V1 / orientation-direction / 5 mice / 15
days. If independent review upholds it, the claim upgrades from within-dataset (001676) to **cross-dataset
general** (holds across modality, region and tuning variable). Null preserved. No overclaim.
