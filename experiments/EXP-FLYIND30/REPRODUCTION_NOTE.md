# EXP-FLYIND30 · Published-association reproduction (dev data) — harness validation

**Not the held-out test.** This recomputes the paper's own full-sample descriptive correlations from
the released reduced tables (de Bivort, eLife 90511; Zenodo 10.5281/zenodo.14252278, CC-BY-4.0), to
confirm we parse/understand the data and to probe the reliability ceiling. No pre-registration is
locked here; the blind leave-one-fly-out test is a separate protocol (R2/R3). Data gitignored;
derived stats only in `results/result_reproduce_association.json`. numpy-only, 10k bootstrap, seed 0.

## Results (full sample)

| association | n | r | r² | 95% bootstrap CI (r) |
|---|---|---|---|---|
| **PN PC2 (Fig 1M, predicted) vs OCT-MCH preference** | 69 | **+0.450** | **0.203** | [+0.25, +0.61] |
| PN PC2 interpreted (Fig 2C) vs preference | 69 | +0.346 | 0.120 | [+0.14, +0.52] |
| ORN Brp-Short PC2 vs preference | 53 | +0.297 | 0.088 | [+0.09, +0.49] |
| behavior persistence 0h vs 3h (test–retest) | 51 | +0.353 | 0.125 | [+0.12, +0.57] |

## Reading

- **The published individual-prediction association reproduces** — an individual's PN PC2 neural
  score predicts its OCT-MCH odor preference at r≈0.45 (r²≈0.20), CI excludes 0. This confirms the
  data parse is correct and the core effect (idiosyncratic neural → idiosyncratic preference) is
  present and moderate, not large. The ORN structural (Brp) arm is weaker (r≈0.30) and its CI only
  just clears 0.
- **This is a correlate (L1), not a reconstructed mechanism** — full-sample Pearson r on the paper's
  own reduced PC scores. It does not isolate individual-specificity (that needs the mismatched-fly
  control) and does not touch held-out scoring.

## Integrity flag for R2 (reliability ceiling)

The **3-hour behavioral persistence r²=0.125 is *below* the PN cross-sectional predictive r²=0.203.**
**Correction (owner, 2026-11-21):** this does **not** by itself prove an impossibility. The two
quantities describe **different measurement conditions, timescales, and sources of variation**
(a 0h–3h within-fly test–retest vs a cross-sectional neural→behavior correlation), so they are **not
directly comparable** and one is not a strict ceiling on the other. The correct conclusion is narrow:
**persistence cannot be used as the reliability ceiling without first establishing comparability** —
rejecting it as the denominator was right; calling the ordering "impossible" was an overstatement.
**Action for R2 (per owner step 2):** establish the *within-protocol* behavioral reliability
(repeated preference measurements under the same assay/timescale that underlies the neural
correlation). **If an appropriately comparable within-protocol repeat is unavailable, report the
reliability ceiling as UNKNOWN** rather than substituting the non-comparable persistence number.

## Next (R2, pending owner framing confirmation — not yet locked)

1. Build the leave-one-fly-out loader from raw per-fly files (65-dim odor×glomerulus features +
   per-fly preference + within-protocol repeats).
2. Freeze: primary endpoint (leave-one-fly-out predicted-vs-measured preference, continuous),
   **mismatched-fly control**, population baseline, strong regularized decoder (R4), reduced-budget
   axis (glomeruli/odors, R5), minimum meaningful effect, and the honest within-protocol ceiling.
3. Only then run the held-out blind test once.
