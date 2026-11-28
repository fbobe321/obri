# R2 individual-specificity — SUBJECT-GENERALITY BROADEN result (DANDI:001676)

**VERDICT: SUBJECT-GENERAL (meets the pre-stated PRIMARY bar).** Under the frozen prereg `PREREG_BROADEN.md`
(freeze `ccd1950`, committed **before any score**), the richer tuning-fingerprint individual-identity signal
**replicates on BOTH new subjects that the frozen scorer admits** — sub-A0668 and sub-A0662 — each passing all
three parts of the de-novo per-subject rule (largest cohort clears floor A+B; ≥50% of cohorts clear; HD-shuffle
collapses on every passing cohort). **PRIMARY (signal-relevant) replication fraction = 2/2 scorable new subjects.**
Combined with the 3 prior confirmations (A0642 discovery, A0670 replication, A0667 fresh confirmation), **5 subjects
now carry the signal under the identical frozen rule.** → **FLAGGED FOR MANDATORY INDEPENDENT REVIEW before updating
the confirmed claim's generality. NOT self-promoted.**

- Fingerprint reused **byte-identical** to `PREREG_RICHER.md` (`5140cb1`); floor **byte-identical** to
  `PREREG_CONFIRM.md` (`a071dc1`); scorer `confirm_676_broaden.py` imports the **unmodified** richer scorer
  (`confirm_676_richer.py`) and runs the **5 frozen targets only** → `artifacts676/r2_broaden_result.json`.
  Freeze committed BEFORE scoring; targets chose nothing.
- Light-CPU single-threaded, no NEURON. Raw NWB gitignored (never committed; `${OBRI_DATA_DIR}/dandi/001676`).
  CellReg = scoring label only (cross-session reliability excluded as leakage).

## Frozen target set (score-blind, `ccd1950`) and the structural ceiling (disclosed pre-freeze)
Selected by the **identical A0667 criterion** (session count desc, then raw size asc), excluding already-scored
A0642/A0670/A0667: **sub-A0668, sub-A0662, sub-A0683, sub-A0682, sub-A0678.**

The frozen scorer admits only ≥8-session CellReg cohorts (`shape[1] < 8: continue`). Across the whole 14-subject
dandiset **only 5 subjects have ≥8 sessions** (the 3 already-scored + A0668 + A0662). This was disclosed **before
scoring** (`PREREG_BROADEN §1a`): the three 7-session targets (A0683 88×7, A0682 124×7, A0678 263×7) are
**structurally unscoreable** (zero admissible cohorts) — a **dataset ceiling, not a signal failure**. Both
denominators were pre-stated; the strict ceiling of 2/5 was named in advance.

## Primary result — all admitted cohorts, frozen floor, nperm=2000
| subject | cohort | sess | glob | obs top-1 | chance | fold | z vs null | boot CI95 | floor 1.5×chance | A | B | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **A0668** | **creg448×40 (LARGEST)** | 40 | 448 | 0.1717 | 0.0669 | **2.57** | 105.8 | [0.1487, 0.1826] | 0.1004 | ✓ | ✓ | **PASS** |
| A0668 | creg589×19 | 19 | 589 | 0.1379 | 0.0634 | **2.17** | 39.8 | [0.1246, 0.1602] | 0.0951 | ✓ | ✓ | **PASS** |
| A0668 | creg347×16 | 16 | 347 | 0.1989 | 0.0838 | **2.37** | 38.7 | [0.1782, 0.2325] | 0.1257 | ✓ | ✓ | **PASS** |
| **A0662** | **creg233×37 (LARGEST)** | 37 | 233 | 0.4396 | 0.1373 | **3.20** | 122.7 | [0.3963, 0.4807] | 0.2059 | ✓ | ✓ | **PASS** |
| A0662 | creg86×20 | 20 | 86 | 0.4293 | 0.1602 | **2.68** | 74.0 | [0.3611, 0.4849] | 0.2403 | ✓ | ✓ | **PASS** |
| A0662 | creg100×15 | 15 | 100 | 0.3637 | 0.1397 | **2.60** | 51.8 | [0.3287, 0.4517] | 0.2096 | ✓ | ✓ | **PASS** |
| A0683 | — (7-session) | — | — | — | — | — | — | — | — | — | — | **n/a: 0 scorable cohorts (structural)** |
| A0682 | — (7-session) | — | — | — | — | — | — | — | — | — | — | **n/a: 0 scorable cohorts (structural)** |
| A0678 | — (7-session) | — | — | — | — | — | — | — | — | — | — | **n/a: 0 scorable cohorts (structural)** |

- **Gate A (null separation):** z = 39–123, far beyond the 5-SD bar on every admitted cohort.
- **Gate B (CI-lower ≥ 1.5× chance):** every CI-lower clears its floor; every cohort also clears at the **point
  estimate** (folds 2.17–3.20, all > 1.5).
- **6 of 6 admitted cohorts pass** (A0668 3/3, A0662 3/3).

## HD-shuffle artifact control — collapses below floor on ALL 6 admitted cohorts (signal is HD-driven)
| subject | cohort | normal fold (relfloor0) | HD-shuffle fold (relfloor0) | collapses (<1.5×)? |
|---|---|---|---|---|
| A0668 | creg448×40 | 2.87× | **1.35×** | ✓ |
| A0668 | creg589×19 | 2.49× | **1.46×** | ✓ (tighter margin; disclosed) |
| A0668 | creg347×16 | 2.67× | **1.33×** | ✓ |
| A0662 | creg233×37 | 3.33× | **1.15×** | ✓ |
| A0662 | creg86×20 | 2.96× | **1.34×** | ✓ |
| A0662 | creg100×15 | 2.78× | **1.21×** | ✓ |

All HD-shuffle folds (1.15–1.46) are **below** the 1.5× floor multiplier → every claimed pass is demonstrably
HD-tuning-driven, not a stable non-HD (amplitude/baseline/ROI) artifact.

## Frozen per-subject PASS rule (PREREG_BROADEN §3) — applied
- **sub-A0668: PASS.** (1) Largest cohort creg448×40 passes A+B ✓; (2) 3/3 = 100% of scorable cohorts pass ✓;
  (3) HD-shuffle < 1.5× on all three passing cohorts (1.35 / 1.46 / 1.33) ✓.
- **sub-A0662: PASS.** (1) Largest cohort creg233×37 passes A+B ✓; (2) 3/3 = 100% ✓; (3) HD-shuffle 1.15 / 1.34 /
  1.21 all < 1.5× ✓.
- **sub-A0683 / A0682 / A0678: NOT-CONFIRMED (structural).** Zero scorable cohorts (7-session; shape[1]=7 < 8) →
  fails parts (1)/(2) vacuously. Exactly as pre-registered — dataset ceiling, not a signal failure.

## Replication fraction & BROADEN verdict (PREREG_BROADEN §4)
- **PRIMARY (signal-relevant) fraction = 2 / 2 scorable new subjects pass (100%).**
- **STRICT fraction = 2 / 5 frozen targets** — hits the pre-stated structural ceiling of 2/5 exactly (the 3
  seven-session subjects are structural non-scores, not signal failures).
- Pre-stated rule: **SUBJECT-GENERAL iff ALL scorable new subjects pass.** 2/2 → **SUBJECT-GENERAL.**

## Honest caveats / notes for reviewers
- **Open-data ceiling (pre-disclosed).** DANDI:001676 contains only 2 new subjects with ≥8-session depth, so this
  test can reach at most *"replicated on 2 further subjects (5 total)"* — it **cannot** attain a 4/5-subject general
  bar on this dataset. A broader general claim needs a different dataset (future work). This was frozen before
  scoring, not a post-hoc rationalization.
- **Subject-variable signal STRENGTH (passes on both, strength differs).** A0668's folds (2.17–2.57) and absolute
  top-1 (0.14–0.20) are lower than A0662's (2.60–3.20; top-1 0.36–0.44). A0668 has larger cohorts (more global
  ROIs → lower within-band chance → a harder tie-fair task), yet all gates clear comfortably. The signal is real
  and replicates, but its magnitude is subject-variable — relevant for any future generality claim.
- **One tighter HD-shuffle margin.** A0668 creg589×19 HD-shuffle fold = 1.46 (< the 1.5× floor, so the pre-committed
  control passes), a smaller collapse margin than the other five cohorts (1.15–1.35). Still a clean pass of the
  frozen control; disclosed, not corrected post-hoc.
- **Scope (unchanged, no overclaim):** 1P calcium, anterodorsal-thalamus HD cells, up to ~weeks. This is
  **tuning-fingerprint IDENTITY PERSISTENCE** — a *necessary condition* for individual reconstruction. **NOT**
  reconstruction, **NOT** identity/consciousness, **NOT** recovery of a neuron's computation. Null preserved;
  gate A/B arithmetic reproducible from the committed JSON.

## Status and governance
- **R2 individual-specificity signal now replicates on 2 further fresh subjects (5 total) under a pre-frozen rule →
  SUBJECT-GENERAL by the pre-stated bar.** This is the first move from first-in-series toward a general claim.
- **MANDATORY INDEPENDENT REVIEW REQUIRED before updating the confirmed claim's generality.** Per the frozen prereg
  this result is **NOT self-promoted**; flagged for adversarial review (verify: freeze-before-score ordering
  `ccd1950` precedes the result; scorer byte-identity to `5140cb1`; targets never previously scored; score-blind
  selection; the 2/5 structural ceiling was pre-disclosed not post-hoc; HD-shuffle validity incl. the 1.46 margin;
  no leakage). Only after that review may the claim's generality change.
- Artifacts: `PREREG_BROADEN.md` + `confirm_676_broaden.py` (freeze `ccd1950`); `artifacts676/r2_broaden_result.json`;
  raw NWB gitignored under `${OBRI_DATA_DIR}/dandi/001676`.
