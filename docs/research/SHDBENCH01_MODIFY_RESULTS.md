# SHDBENCH01 — MODIFY sub-step: strengthening the recurrent B0 baseline

**Scope: ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico ≠ biological.**
**Decision: NO-GO** (strengthened TEST not yet literature-credible; see below).

Date: 2026-11-20 · CPU-only (torch 2.15+cpu, 4 cores) · runtime 39.3 min (within the
~75-min training budget) · data gitignored, not committed.

## Goal

Lift the Phase-A recurrent **B0** baseline from TEST ≈ 55% toward the literature ≈ 71%
(Cramer et al. 2020, IEEE TNNLS), so the gated B1–B5 mechanism campaign runs against a
literature-credible baseline rather than a weak one where a mechanism could "help" merely
by closing an augmentation/optimization gap. The strengthened config must remain a drop-in
B0 (recurrent LIF, hidden 128).

## Method (methodology is the point — see guardrails)

- **Levers (reuse-first, minimal):** (1) light **TRAIN-only** augmentation — temporal
  jitter (±2 bins) + per-sample channel dropout (10%) [+ optional additive noise spikes],
  a strict no-op when disabled and **never** applied to val/test; (2) **surrogate-gradient
  steepness** `SurrGradSpike.scale` ∈ {5, 10, 20}; (3) **count-vs-binary binning** A/B
  (`binarize=False` recovers the ~28% of spikes binary binning discards); (4) a slightly
  longer bounded schedule for the frozen config.
- **Selection = VALIDATION ONLY** (stratified 90/10 of TRAIN, seed 0). The official TEST
  set was **not** used for any selection/tuning/early-stopping. 12-cell sweep
  (binning × aug × scale), 1 seed/cell, all completed within the wall-clock guard.
- **Frozen eval:** single best-VAL config frozen, then trained + evaluated on the official
  TEST set **once per seed, 3 seeds** (0,1,2). Mean + Student-t 95% CI (`metrics.across_seed_ci`).
- Code: `benchmark/augment.py`, `benchmark/run_modify.py`; result JSON
  `benchmark/result_shdbench01_modify.json`; tests `tests/test_shdbench01_modify.py` (31
  SHDBENCH tests pass, incl. the new no-op / no-leakage / count-binning checks).

## Validation-selection sweep (VAL accuracy only; TEST never touched)

| rank | binning | aug | surr scale | VAL acc | epochs | stop |
|-----:|---------|:---:|-----------:|--------:|-------:|------|
| 1 | binary | off | **5** | **0.8137** | 42 | patience |
| 2 | count  | on  | 5  | 0.7966 | 42 | epochs |
| 3 | binary | on  | 5  | 0.7341 | 36 | patience |
| 4 | count  | on  | 10 | 0.7328 | 40 | patience |
| 5 | binary | on  | 10 | 0.7292 | 42 | epochs |
| 6 | binary | off | 10 | 0.7255 | 33 | patience |
| 7 | count  | off | 10 | 0.7157 | 31 | patience |
| 8 | binary | off | 20 | 0.7120 | 37 | patience |
| 9 | binary | on  | 20 | 0.7022 | 42 | epochs |
| 10 | count | off | 5  | 0.6985 | 31 | patience |
| 11 | count | on  | 20 | 0.6471 | 34 | patience |
| 12 | count | off | 20 | 0.6213 | 33 | patience |

**What the sweep says (on validation):**
- **Surrogate scale is the dominant knob**: scale 5 > 10 > 20 almost monotonically. A
  *softer* surrogate (5) lifts VAL from the Phase-A ≈ 0.726 (binary, scale 10) to **0.814**.
- **Augmentation did NOT win on validation.** No aug-on cell beats the best aug-off cell;
  the top aug-on cell (count+aug+scale5, 0.797) is below binary+aug-off+scale5 (0.814).
- **Count binning is mixed**: it helps *with* augmentation (0.797) but hurts without it at
  scale 5 (0.699) — i.e. counts add signal and noise and interact with regularization.

**Frozen config (selected on VAL only):** recurrent LIF, hidden 128, **binary binning,
augmentation OFF, surrogate scale = 5.0**, schedule epochs≤60 / patience 10. Selection
VAL acc = 0.8137. This is a valid drop-in B0 (same architecture; only the surrogate
steepness changed).

## Frozen config on the official TEST set (3 seeds, evaluated once)

| seed | VAL | TEST | val→test gap | spike rate |
|-----:|----:|-----:|-------------:|-----------:|
| 0 | 0.8137 | 0.6343 | +0.179 | 0.247 |
| 1 | 0.6924 | 0.4991 | +0.193 | 0.233 |
| 2 | 0.7941 | 0.6237 | +0.170 | 0.238 |

- **Strengthened TEST = 0.586 ± 0.043 (mean ± SEM), Student-t 95% CI [0.399, 0.772],
  per-seed [0.634, 0.499, 0.624].**
- vs **Phase-A 0.554** → Δ = **+0.032**. vs **literature 0.71** → still **−0.124**.
- **Mean val→test gap = +0.181** (VAL ≈ 0.77, TEST ≈ 0.59).

## Decision: **NO-GO** (not yet literature-credible)

Criterion: recurrent TEST clearly above Phase-A 55% **for all seeds**, ideally ≥ ~68%.
- `all_seeds_above_phase_a = False` — **seed 1 TEST = 0.499 is *below* the Phase-A mean (0.554)**.
- `hit_68_target = False` — mean 0.586 ≪ 0.68, and far below literature 0.71.
- The t-CI [0.399, 0.772] is wide (n=3, high seed variance) and includes values below Phase-A.

The softer surrogate (scale 5) reliably improves **validation** (+~0.09) and nudges the
**mean** TEST up (+0.032), but it does not deliver a robust, all-seeds improvement and does
not approach the credibility bar.

## Why the gap did not close — the load-bearing honest finding

The obstacle is **not** validation accuracy (which reached ~0.81) but the **persistent
~0.18 val→test gap**. SHD's official test set is a set of **different speakers**; the gap
is a *speaker-generalization* gap. Critically:

> **The validation split is carved from TRAIN, so it shares speakers with TRAIN and does
> not reflect the test-time speaker-generalization challenge.** A training-time regularizer
> aimed at speaker generalization (augmentation — the literature's main 71%→83% lever)
> therefore does **not** improve this VAL split and **cannot be selected** by a val-only
> protocol. The no-leakage rule is correct and non-negotiable, but it makes the val split
> structurally blind to the very lever most likely to close the test gap.

This explains the sweep cleanly: the knob that helps *optimization on seen speakers*
(softer surrogate) wins on VAL; the knob that would help *unseen speakers* (augmentation)
is invisible to VAL and so is never chosen. We did **not** work around this by peeking at
TEST (that would be test-set tuning and is forbidden); the negative is preserved.

## Recommendation (to reach a literature-credible B0 without test leakage)

1. **Speaker-disjoint validation split.** Carve the 90/10 val split from TRAIN by *speaker*
   (SHD HDF5 carries speaker metadata), so VAL reflects the generalization challenge. Then
   augmentation can be selected on VAL *without ever touching TEST*, and the literature
   augmentation lever becomes selectable. This is the single highest-value next step and is
   the principled route to ~68–71%.
2. **Keep the softer surrogate (scale 5)** — it is a free, val-justified improvement and a
   valid drop-in B0; fold it into the baseline regardless.
3. **More seeds / longer bounded schedule** to shrink the n=3 variance before any B1–B5
   comparison (seed 1's collapse shows the baseline is currently too noisy to be a clean
   control).
4. Until (1)–(3) land, **do not launch B1–B5**: a mechanism tested against a 0.586±0.043,
   high-variance baseline could "win" by closing optimization/variance slack rather than by
   any mechanism effect — exactly the confound this sub-step exists to prevent.

## Guardrails honored

- No test-set tuning (selection val-only; TEST evaluated once per seed). Augmentation never
  touched val/test (strict no-op when off; structurally absent from the eval path).
- Bounded compute (12-cell sweep + 3 frozen seeds, 39.3 min; per-run early-stop + wall-clock
  cap + checkpoint/resume). No bounds removed; honest best reported rather than a tuned number.
- No new dependencies. Passive **scaling records** emitted for the 3 frozen runs
  (`mechanisms=[]`; knobs recorded in the run config, not the mechanism list); dashboard
  stays single-size → **WATCH ONLY** (correct).
- Data not committed (`git ls-files .research_data/` is empty). No biology claims.
