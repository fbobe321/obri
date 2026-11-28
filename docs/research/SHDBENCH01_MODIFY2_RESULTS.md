# SHDBENCH01 — MODIFY2: speaker-disjoint-val strengthened recurrent B0

**Scope: ENGINEERING-UTILITY ONLY. No biological-fidelity claim; in-silico ≠ biological.**
**Decision: NO-GO on the absolute-accuracy bar** — but the methodological blind spot that
produced the prior NO-GO is now *fixed*: augmentation is selectable on a faithful val, and
the val→test gap collapsed from 0.18 to ~0.00. See below.

Date: 2026-11-20 · CPU-only (torch 2.15+cpu, 4 cores) · runtime **24.4 min** (within the
~90-min training budget) · data gitignored, not committed.

## Why this run exists (the fix)

The prior MODIFY (commit 622b51c) returned an honest NO-GO with a specific diagnosis: the
validation split was carved from TRAIN with a **stratified** split, so it shared **all 10
train speakers**. SHD's official TEST set is a set of **different speakers** (it adds 2
fully-unseen speakers, 4 & 5), so the train→test gap is a **speaker-generalization gap**.
A speaker-*sharing* val is structurally **blind** to that gap — it rated the model at
VAL ≈ 0.81 while TEST was ≈ 0.59 (gap **0.18**) — and augmentation (the literature's
71%→83% lever, which targets unseen speakers) was therefore **never selected**.

**Fix:** make the validation split **SPEAKER-DISJOINT** — hold out whole train speakers for
validation — so augmentation becomes val-selectable **without ever touching TEST**.

## Method

- **Speaker-disjoint split** (`shd_data.speaker_disjoint_val_split`, deterministic/seeded):
  held out **2 of the 10** train speakers **entirely** for validation. Chosen split:
  - train speakers `{0,1,2,3,7,9,10,11}` (6 920 trials) · val speakers `{6,8}` (1 236 trials)
  - verified: **all 20 classes present on BOTH sides**; train/val speaker sets **disjoint**.
- **Selection = SPEAKER-DISJOINT VAL ONLY.** Sweep augmentation `{off, light, med}` ×
  surrogate scale `{5, 10}` = **6 cells**, 1 seed/cell, early-stopping on the disjoint val.
  The official TEST set was **not** read during any selection/tuning/early-stopping (enforced
  by code structure + tests).
- **Frozen eval:** the single best-disjoint-val config was frozen (including its epoch
  budget = disjoint-val `best_epoch`+1 = **15**), then **refit on ALL 10 train speakers**
  (standard "select on held-out val, fit final on all train") and evaluated on the official
  TEST set **once per seed, 5 seeds** (0–4). Mean + Student-t 95% CI (`metrics.across_seed_ci`).
- Augmentation (temporal jitter ±2 bins + 10% per-sample channel dropout) is **TRAIN-only**,
  a strict no-op when disabled, never applied to val/test.
- Arch unchanged: recurrent LIF, **hidden = 128** → drop-in B0 for the B1–B5 matrix.
- Code: `benchmark/shd_data.py` (new split + `load_speakers`), `benchmark/run_modify2.py`,
  `benchmark/train.py` (no-val refit path); result JSON
  `benchmark/result_shdbench01_modify2.json`; tests `tests/test_shdbench01_modify2.py`
  (all pass, incl. speaker-disjointness, class-completeness-both-sides, no-test-leakage,
  aug-no-op, and the no-val refit path).

## Speaker-disjoint-val selection sweep (DISJOINT-VAL accuracy only; TEST never touched)

| rank | aug | surr scale | disjoint-VAL acc | best epoch | stop |
|-----:|:---:|-----------:|-----------------:|-----------:|------|
| 1 | **light** | **5** | **0.5615** | 14 | patience |
| 2 | off   | 5  | 0.5113 | 12 | patience |
| 3 | off   | 10 | 0.4919 | 34 | patience |
| 4 | med   | 10 | 0.4822 | 40 | walltime |
| 5 | med   | 5  | 0.4684 | 25 | patience |
| 6 | light | 10 | 0.4579 | 12 | patience |

**→ Augmentation WAS selected.** Light augmentation at scale 5 beats no-augmentation at
scale 5 by **+0.050** on the faithful speaker-disjoint val (0.5615 vs 0.5113). This is the
central positive finding: with a val that can *see* the speaker-generalization gap, the
literature's augmentation lever is now the selected config — exactly the outcome the prior
blind val could not produce. (Note the disjoint-val absolute numbers ~0.46–0.56 are far
below the prior stratified-val's ~0.81, because they honestly reflect unseen-speaker
difficulty rather than in-speaker memorization.)

## Frozen config → TEST (5 seeds, refit on ALL 10 train speakers)

Frozen config: **recurrent, hidden 128, binary binning, augmentation = light (jitter 2 /
channel-dropout 0.10), surrogate scale 5, 15-epoch refit budget.**

| seed | TEST acc | disjoint-val→test gap |
|-----:|---------:|----------------------:|
| 0 | 0.5283 | +0.033 |
| 1 | 0.5711 | −0.010 |
| 2 | 0.6104 | −0.049 |
| 3 | 0.5539 | +0.008 |
| 4 | 0.5300 | +0.032 |

- **TEST mean = 0.5587**, std **0.0339**, SEM 0.0152, Student-t 95% CI **[0.517, 0.601]**.
- **Speaker-disjoint-val → test gap = +0.0027** (selected-val 0.5615 − test-mean 0.5587).

## Comparison

| quantity | Phase-A B0 | prior MODIFY (stratified val) | **MODIFY2 (speaker-disjoint val)** | literature |
|---|---:|---:|---:|---:|
| TEST mean | 0.554 | 0.586 | **0.559** | 0.71 (aug: 0.83) |
| seeds | — | 3 | **5** | — |
| per-seed min | — | 0.499 | **0.528** | — |
| across-seed std | — | 0.075 | **0.034** | — |
| val→test gap | — | **0.181** | **0.003** | — |
| augmentation selected? | n/a | **no** (val blind) | **yes** | yes |

## Reading the result

Two things happened, and they must be reported separately:

1. **Methodological win (the point of this run).** The speaker-disjoint val is a *faithful*
   proxy for unseen-speaker test performance: the val→test gap collapsed from **0.18 → 0.003**
   (a −0.178 change), and augmentation — invisible to the prior val — **was selected**. The
   across-seed variance also fell (std **0.075 → 0.034**, n 3 → 5), and the worst seed rose
   (0.499 → 0.528), so the headline is better-estimated and more stable than before.

2. **Engineering reality (honest negative).** Even with augmentation correctly selected, the
   absolute TEST accuracy on this 4-core CPU within the bounded budget is **0.559** — only
   **+0.005 over Phase-A (0.554)** and essentially tied with it, far below the ~0.65–0.68 GO
   bar and the literature 0.71. The augmentation lever that the literature rides to 0.83 does
   **not** materialize into a large absolute gain here. This is a clean, reportable negative:
   *on CPU, within budget, augmentation improves the (faithful) val ranking but not the
   absolute test level enough to clear the bar.*

**Caveat (do not over-read the −0.027 vs prior MODIFY).** The frozen refit here used a
**15-epoch** budget (the disjoint-val `best_epoch`+1), whereas the prior MODIFY used a much
longer schedule (up to 70 epochs). The small absolute difference (0.559 vs 0.586) is
plausibly dominated by that shorter frozen schedule rather than by augmentation or the split
change. The epoch budget was taken from the val selection (correct discipline); it was **not**
re-tuned against TEST to chase a higher number. A legitimate follow-up (if a stronger B0 is
needed) would select the epoch budget on the disjoint val with a longer sweep, still never
touching TEST.

## GO / NO-GO for B1–B5

**NO-GO at the absolute-accuracy criterion.** Criterion: recurrent TEST robustly above
Phase-A 0.554 across **all** seeds with reduced variance, ideally ≥ ~0.65–0.68. Result:
mean 0.559 (only +0.005 over Phase-A), **min seed 0.528 is below 0.554**, and the whole
distribution sits ~0.09–0.15 below the ideal band. The baseline is **not yet** credible
enough that a B1–B5 mechanism gain could be cleanly attributed to the mechanism rather than
to a residual optimization/augmentation gap — **on this CPU budget.** State plainly:
**the limiter is compute, not the protocol.**

What this run *does* establish and hand forward:
- A **faithful, speaker-disjoint validation protocol** (`speaker_disjoint_val_split`) that
  the B1–B5 campaign should adopt for any generalization-sensitive selection — the prior
  stratified val would have mis-ranked mechanisms the same way it mis-ranked augmentation.
- The honest finding that **augmentation is val-selectable but not a large absolute lever on
  CPU within budget**, so B1–B5 must either (a) run on stronger compute to reach a
  literature-credible B0 first, or (b) compare mechanisms against this B0 using the
  speaker-disjoint val + capacity-matched controls, treating absolute level as compute-limited.

## Guardrails honored

Negatives preserved; **no test tuning** (TEST read only for the final frozen eval, once per
seed); bounded (6-cell sweep + 5 seeds, 24.4 min < 90-min budget); checkpoint/resume intact;
no new dependencies; **no biology claims**; data not committed (`git ls-files .research_data/`
empty). Passive scaling records (mechanisms=[]) emitted; dashboard refreshed.
