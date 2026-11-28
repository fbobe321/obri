# EXP-TC06 — Does a blind reconstruction LEARN and REMEMBER like its reference?

**Date:** 2026-11-12 · **PRD:** v1.8 §11 (milestone M3) · **Evidence:** `synthetic_validation`
(not a real-brain claim, §16)

> The milestone: a reconstructed network that not only behaves like its reference initially
> but **learns, retains, and generalizes to a novel experience** similarly — and is
> distinguishable from a model that merely predicts the expected output (the TC04 lesson,
> made constructive).

## Setup
Reference = a controlled all-excitatory rate network (calcium adaptation for stability) with
**graded Hebbian plasticity**: a learned component M on excitatory pathways grows by
co-activation and decays with a forgetting timescale τ_forget (projectv/generative/plastic.py).
The learnable pathway **pop0→pop2 is absent at baseline**, so learning creates a *new*
association; pop2 occupies its own pooled-BOLD channel so the learning is observable. Hidden
learning rule: η=0.006, τ_forget=3000 ms. We observe pooled BOLD during two **training**
learning experiences, reconstruct the plastic network **blind** (random init; no truth
access), and test on a **novel** experience (unseen learning duration + a 5 s delay). Three
fits: plastic (BOLD), non-plastic output-predictor (η fixed 0), plastic (BOLD+calcium).

## Results

| reconstruction | OUT(train) | FUNC(novel, whole-BOLD) | η | τ_forget | M-traj corr |
|---|---|---|---|---|---|
| PLASTIC (BOLD) | 0.999 | 1.000 | 0.0052 | 6498 ms | **0.92** |
| NON-PLASTIC (BOLD) | 0.999 | 1.000 | 0 (fixed) | — | — |
| PLASTIC (BOLD+Ca) | 0.999 | 1.000 | 0.0034 | 5282 ms | — |

Hidden rule recovered within ~2× (η 0.005 vs 0.006; τ_forget ~5–6500 vs 3000 — **over-retains**).

**Acquisition+forgetting curve** (learned pop2 response to a pop0 probe, vs rest delay):

| delay (ms) | reference | PLASTIC | NON-PLASTIC |
|---|---|---|---|
| 500 | 0.56 | 0.91 | 0.04 |
| 2000 | 0.59 | 0.97 | 0.11 |
| 5000 | 0.43 | 0.97 | 0.22 |
| 9000 | 0.14 | 0.92 | 0.33 |
| 14000 | 0.04 | 0.81 | 0.34 |

Forgetting-curve match to the reference: **PLASTIC corr +0.72** vs **NON-PLASTIC corr −0.94**.

## What this shows (and what it does not)
- **Genuine learning transfers; output-prediction does not.** The blind plastic
  reconstruction reproduces the reference's **acquisition+forgetting trend** on an unseen
  experience (declining with delay, corr +0.72). The non-plastic model — fit to the *same*
  training data — produces the **opposite** trend (response *grows* with delay, corr −0.94).
  Recovering the learning **rule** (not just outputs) is what generalizes to novel learning.
- **Whole-signal metrics are blind to it.** Both models score FUNC = 1.000 on the whole
  pooled BOLD (dominated by the strongly stimulus-driven probe channel). Only a **targeted
  learned-pathway probe** (pop2 response vs delay) distinguishes genuine learning from
  output-prediction — a direct argument for learning/memory probes in the benchmark (PRD T3).
- **Directional, not precise.** The plastic reconstruction **over-retains** (τ_forget ~2×
  too long) and over-responds (≈0.9 vs reference ≈0.56). So this is a *qualitatively faithful*
  memory reconstruction, not a quantitatively exact one. Adding a sparse calcium measurement
  did **not** clearly help the learning-rule recovery here (W0 recovery stayed poor), unlike
  its clear benefit for the static calcium timescale in TC03b/TC05.

## Honest status vs milestone M3
**Partially achieved.** A blindly reconstructed network **learns, retains, forgets, and
generalizes the qualitative learning dynamics** of its reference, and is distinguishable from
an output-predictor — but only via a targeted probe, and only to within ~2× on the retention
timescale. Next: tighten quantitative recovery (richer/again multimodal observation of the
learned pathway; interference and relearning protocols), and fold this into the benchmark as
a T3 learning task with the forgetting-curve as the E2 metric.

## Design notes (independent-review record, PRD §10.7)
This result required fixing two artifacts caught in review before it was trustworthy:
(1) an **unobservable-learning** design (learn-pair pre-connected and pooled with a
stimulus-driven population → learning invisible) — fixed by an initially-absent pathway in an
isolated channel; (2) a **latching autapse bug** (the Hebbian `outer(e,e)` grew self-weights
M[i,i] → runaway self-excitation, no forgetting) — fixed by zeroing the plasticity diagonal.

## Reproduce
```bash
.venv/bin/python experiments/EXP-TC06/exp_tc06_memory_reconstruction.py
```
