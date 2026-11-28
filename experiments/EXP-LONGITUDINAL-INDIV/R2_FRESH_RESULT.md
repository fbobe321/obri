# R2 individual-specificity — FRESH OUT-OF-SAMPLE CONFIRMATION result (DANDI:001676, sub-A0667)

**VERDICT: CONFIRMED.** On a THIRD, as-yet-unscored subject (**sub-A0667**), scored under a de-novo rule frozen
and committed (`2226a0c`) **before any score**, the richer tuning-fingerprint individual-identity signal **clears
the pre-committed floor (gates A+B) on ALL 3 of its scorable CellReg cohorts**, including the pre-designated
largest/highest-power cohort, and the **HD-shuffle artifact control collapses below the floor on every cohort**.
All three parts of the frozen CONFIRMED rule are satisfied. **This is the program's FIRST CONFIRMED
individual-specificity signal → FLAGGED FOR MANDATORY INDEPENDENT REVIEW. It is NOT self-promoted.**

- Fingerprint reused **byte-identical** to `PREREG_RICHER.md` (`5140cb1`); floor reused **byte-identical** to
  `PREREG_CONFIRM.md` (`a071dc1`); scorer `confirm_676_fresh.py` imports the **unmodified** richer scorer
  (`confirm_676_richer.py`) and runs **sub-A0667 only** → `artifacts676/r2_fresh_result.json` (the richer result
  was not touched). Freeze committed BEFORE scoring; sub-A0667 chose nothing.
- Light-CPU single-threaded, no NEURON. Raw data gitignored (never committed). CellReg = scoring label only.

## The confirmation subject (chosen outcome-blind, structure verified)
**sub-A0667** — not A0642 (discovery), not A0670 (richer-test replication subject); tuning never previously
extracted. Picked on acquisition structure only: 75 sessions (dandiset max, tied) and smallest raw footprint among
the 75-session subjects (7.0 GB) → fastest to acquire; a score-blind criterion. Structure h5py-verified before
freezing: `scratch/Cell registration` (+ scores) cross-session tracking, `DfOverF/ROI_dFF` graded dF/F,
`acquisition/head-direction` (range [0, 2π], 0 NaN), `PlaneSegmentation/id`. Three scorable CellReg cohorts:
creg183×40 (largest/primary), creg207×19, creg125×16 (75 files total).

## Primary result — all 3 A0667 cohorts, frozen floor, nperm=2000
| cohort | sess | obs top-1 | within-band chance | fold | z vs null | boot CI95 | floor 1.5×chance | gate A | gate B | PASS |
|---|---|---|---|---|---|---|---|---|---|---|
| **creg183×40 (LARGEST / primary)** | 40 | 0.3785 | 0.1426 | **2.65** | **139.6** | [0.3432, 0.4141] | 0.2139 | ✓ | ✓ | **PASS** |
| creg207×19 | 19 | 0.3287 | 0.1366 | **2.41** | 55.5 | [0.2751, 0.3657] | 0.2049 | ✓ | ✓ | **PASS** |
| creg125×16 | 16 | 0.3691 | 0.1757 | **2.10** | 40.9 | [0.3746, 0.4998] | 0.2635 | ✓ | ✓ | **PASS** |

- **Gate A (null separation):** z = 41–140, far beyond the 5-SD bar (null_mean ≈ 0.10–0.13, null_sd ≈ 0.002–0.006).
- **Gate B (CI-lower ≥ 1.5× chance):** every CI-lower (0.3432 / 0.2751 / 0.3746) clears its floor
  (0.2139 / 0.2049 / 0.2635). Each cohort **also clears at the point estimate** (fold 2.65 / 2.41 / 2.10, all
  > 1.5) — the passes do **not** depend on the cell-weighted-bootstrap center quirk.
- **3 of 3 cohorts pass** (100%), vs 4/6 on the richer test's prior two subjects. The signal is **stronger and
  more uniform on this fresh subject** than on the discovery/replication subjects.

## HD-shuffle artifact control (condition 2) — collapses below floor on ALL 3 (signal is HD-driven)
Fingerprint recomputed from `ROI_dFF` binned by circularly time-shifted HD, at reliability-floor 0 (same cells).
| cohort | normal fold (relfloor0) | HD-shuffle fold (relfloor0) |
|---|---|---|
| creg183×40 | 3.04× | **1.31×** |
| creg207×19 | 2.48× | **1.30×** |
| creg125×16 | 2.49× | **1.13×** |

All HD-shuffle folds (1.13–1.31) are **below** the 1.5× floor multiplier → the identity signal **cannot be
manufactured by a stable non-HD channel**; it is genuinely HD-tuning-driven. Collapse is clean (comparable to
A0670's 1.08–1.17 in the richer test, and cleaner than A0642's 1.13–1.38). Reliable cell-sessions drop ~6× under
shuffle (e.g. 2081→357), as expected when ΔF/F↔HD binding is broken.

## Frozen CONFIRMED rule (PREREG_FRESH §5) — all three parts MET
1. **Primary (largest) cohort passes floor A+B:** creg183×40 PASS (fold 2.65, z=139.6, CI-lower 0.3432 ≥ 0.2139). ✓
2. **≥50% of scorable cohorts pass:** 3/3 = 100% ≥ 50%. ✓
3. **HD-shuffle collapses (<1.5×) on every passing cohort:** 1.31 / 1.30 / 1.13, all < 1.5. ✓

→ **CONFIRMED.** The rule was frozen before scoring, names no cohort by identity, references no discovery cohort,
and was evaluated on a subject that was used to choose nothing. This is a clean held-out replication: not a
relaxation of the richer-test floor, not rule-shopping, not a re-read of the 6 prior cohorts.

## Honest caveats / notes for reviewers
- **Cell-weighted bootstrap center quirk (same frozen estimator).** On creg125×16 the CI-lower (0.3746) sits
  slightly **above** the pair-weighted point `obs` (0.3691) — the identical disclosed estimator behavior from the
  confirmation/richer runs, not a new favorable choice. It does not change the verdict: that cohort's **point**
  fold (2.10) and CI-lower both clear the floor independently.
- **Minor amplitude channel.** The richer fingerprint retains graded amplitude, a partially-stable non-HD
  property; A0667's shuffle residuals (1.13–1.31) are low and all sub-floor, so any amplitude contribution is
  bounded and does not reach a floor-clearing level. Disclosed, not corrected post-hoc.
- **Scope (unchanged, no overclaim):** 1P calcium, anterodorsal-thalamus HD cells, now a THIRD subject, up to
  ~weeks. This confirms **tuning-fingerprint IDENTITY PERSISTENCE** — a *necessary condition* for individual
  reconstruction. It is **NOT** reconstruction, **NOT** identity/consciousness, **NOT** a claim about recovering a
  neuron's computation. The null is preserved; gate A/B arithmetic is reproducible from the committed JSON.

## Status and governance
- **R2 individual-specificity signal: CONFIRMED on a fresh out-of-sample subject under a pre-frozen de-novo rule.**
  This is the program's **first** CONFIRMED individual-specificity result.
- **MANDATORY INDEPENDENT REVIEW REQUIRED before any promotion.** Per the frozen prereg this result is **NOT
  self-promoted**; it is flagged for adversarial independent review (verify: freeze-before-score ordering
  `2226a0c` precedes the result; scorer byte-identity to `5140cb1`; subject never previously scored; rule not
  tuned to the result; HD-shuffle validity; no leakage; CI/point-estimate robustness). Only after that review may
  status change.
- Artifacts: `PREREG_FRESH.md` + `confirm_676_fresh.py` (freeze `2226a0c`); `artifacts676/r2_fresh_result.json`;
  raw NWB gitignored under `${OBRI_DATA_DIR}/dandi/001676`.
