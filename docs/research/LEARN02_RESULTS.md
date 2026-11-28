# LEARN02 — A better biological learning target (task-EVOKED cortical maps & movement kinematics): GATE RESULTS

**Date:** 2026-11-17 · **PRD:** v2.3 Program E (memory & learning preservation) / Continuation Workstream C ·
**Agent:** OBRI Agent (modeling) · **Builds on / follows:** EXP-LEARN00 (access audit), EXP-LEARN01 (NEGATIVE:
coarse day-success-rate near-unpredictable, drift-dominated latent). **Evidence class:** `data_characterization` +
`held_out_biological_prediction` (gate-level feasibility only — STEP 2 NOT run). **Artifacts:**
`experiments/EXP-LEARN02/exp_learn02.py`, `.../result_learn02.json`, `tests/test_learn02.py`.

## Question
LEARN01 failed because it predicted a COARSE per-day success-rate that was near-unpredictable (all held-out
R²≤0) with a drift-dominated resting latent. LEARN02 asks whether DANDI 001425 permits a **more biologically
meaningful target with REAL signal**: the single-trial **task-EVOKED cortical response map** (peri-lever-pull
44-region dF/F) and **movement kinematics** (reaction time, peak lever displacement). Before running any
experiment, a **hard 5-condition GATE** (cheap feasibility) must pass.

## Headline verdict: **GATE FAILED (condition c) → STOP. STEP 2 NOT run. Honest negative; no learning claim manufactured.**

The stronger target has genuine within-session signal, persistence, and subject-identity — a real improvement over
LEARN01's near-unpredictable target — **but the learning-specific across-day change is STILL not separable from
UV-isosbestic drift/bleaching**, the same confound that sank LEARN01, now shown to also contaminate the stronger
target's across-day axis. Per the gate rule (ANY condition fails → stop), the full experiment was not run.

## Method (bounded, deterministic)
Streamed only analysis-ready `DfOverF/dFF` (blue, hemodynamic-corrected) + `dFF_V` (UV isosbestic) + downsampled
lever/motion + trials, via remfile HTTP byte-range, for **40 task sessions** (8 subjects × 5 days ≈ {1,5,9,13,15}):
5 behavioural **learners** (#52,#124,#51,#127,#73) + 3 **non-learners** (#130,#117,#105), learner status reused from
the VERIFIED LEARN01 gate (19/25 learners). Per trial with a finite `pull_onset`: evoked map = mean dF/F in
[0,1] s post-pull − baseline [−1,−0.3] s, giving a 44-region evoked vector (blue & UV) + kinematics. **Raw ~18 GB
widefield stacks NEVER materialized.** Seed 1425; session iteration order sorted so network completion order cannot
perturb the rng-based CV splits (verified identical across repeat runs). numpy/scipy only. Streamed **~1.5 GB**,
runtime **~4.2 min**. Nothing large committed; subject = mouse (no PII).

## The GATE — 5 conditions (a–e)

| # | Condition | Result | Verdict |
|---|---|---|---|
| **a** | target has SIGNAL above trivial baselines | evoked-map split-half reliability **r = 0.964** (region-shuffle null ≈ 0.00); held-out-TRIAL single-trial decode **R²>0 above shuffle** (reaction_time R²≈**0.047** vs shuffle −0.11; peak-lever R²≈**0.033** vs shuffle −0.06) | **PASS** |
| **b** | meaningful train/test separation (held-out trials/sessions, not fake) | real held-out-TRIAL split with signal (a); held-out-SESSION (train earlier days→predict latest day) barely positive (best peak-lever R²≈**+0.008**); leave-subject-out **negative** (RT −0.10, lever −0.12) | **PASS** (held-out split real) — but cross-session/cross-subject generalization is **marginal-to-absent** |
| **c** | genuine LEARNING / adaptation distinction (vs 19/25 learners), drift-separable | across-day forelimb-evoked **AMPLITUDE** tracks behavioural sr_gain at **r = 0.68** (learners +0.023 vs non-learners −0.017) **but FAILS the UV drift control** (blue |slope| 0.021 < UV 0.034); the **drift-robust amplitude-normalized PATTERN** metric also fails UV (blue 0.0136 < UV 0.0160) and its behaviour-tracking is weak/negative (r = −0.35); scale-invariant **decodability** change tracks only weakly (r = 0.23 < 0.30) | **FAIL** |
| **d** | materially differs from LEARN01 | target = single-trial 44-region evoked map + kinematics (reliable, R²>0) vs LEARN01's coarse day-success-rate (R²≤0) — structurally different, with real signal | **PASS** |
| **e** | relevance to PERSISTENT neural state | within-subject across-day evoked-map correlation **r = 0.88**; cross-session subject identifiability **0.75** vs chance **0.125** (6×) → persistent, subject-specific cortical representation, not a within-session transient | **PASS** |

**Overall: a ✓ · b ✓ · c ✗ · d ✓ · e ✓ → GATE FAILED (c).**

## Why (c) fails — the load-bearing evidence gap
The ONLY across-day neural change that tracks the behavioural learning curve is the **evoked-map AMPLITUDE**
(r = 0.68 with sr_gain, learners > non-learners in the expected direction). This is tantalizing, but it does **not
survive the UV-isosbestic control**: the pure-drift UV channel changes *more* across days than the blue channel
(|slope| 0.034 > 0.021). An amplitude change present equally/more strongly in the isosbestic channel is the
signature of **photobleaching / hemodynamic drift riding the same across-day axis as learning** — exactly the
LEARN01 confound. Two drift-robust reformulations were tested specifically to rescue (c): (i) an
**amplitude-normalized PATTERN-shape** change (removes global bleaching scaling) — blue still < UV, and its
behaviour correlation is weak/negative; (ii) a **scale-invariant per-day DECODABILITY** change — tracks behaviour
only weakly (r = 0.23). Neither provides a drift-separable learning signal. So there is no credible, drift-clean
learning/adaptation distinction to build a persistent-learned-state experiment on.

## What LEARN02 DID establish (the improvement over LEARN01)
Unlike LEARN01's near-unpredictable target, the stronger target is **real**: the single-trial task-evoked map is
**highly reliable** (split-half r = 0.96, forelimb somatosensory SSp_ul/ll/tr + motor dominated), decodes
single-trial kinematics **above a shuffle baseline within session** (R²>0), is **reproducible across sessions**
(within-subject map r = 0.88) and **identifies the subject across sessions** at 6× chance — i.e. a genuinely
persistent, subject-specific cortical representation. The negative is therefore **sharper and more informative than
LEARN01's**: the obstacle is not "the target has no signal" (it does) but specifically that the *learning-related
across-day component* remains drift-confounded even for a target with strong signal.

## Decision (per directive)
GATE condition (c) FAILED → **STOP: STEP 2 (checkpoint WITH vs WITHOUT a learned-state latent) was NOT run.** No
learning claim is manufactured. The evidence gap is recorded here and in `result_learn02.json` (`gate_pass=false`,
per-condition PASS/FAIL with evidence).

## What would be needed to pass (c) in future (NOT pursued here)
- A learning metric provably **orthogonal to the isosbestic drift axis** (e.g. regress the per-region UV across-day
  trajectory out of the blue trajectory first, then test residual learning structure) — on **more subjects** and
  **more task days per subject** (here 5 days × 8 subjects) to power a learner-vs-non-learner contrast.
- Trial-type–specific evoked contrasts (success vs miss) are underpowered here (success base-rate 0.78–0.92).
- These remain **mesoscale / observational** and could at most reach `held_out_biological_prediction` +
  `cross_session_biological_generalization` — never causal, synaptic, engram, or memory-preservation.

## Honesty / scope (hard)
- Evidence ceiling = `held_out_biological_prediction` + `cross_session_biological_generalization`. **NOT** causal
  (no perturbation), **NOT** individual-memory-state, **NOT** synaptic weights / engram, **NOT** mind-upload.
- **Mesoscale region-level, NOT single-neuron / synaptic.** Motor-skill learning **≠** declarative memory.
  **Decoding ≠ memory.** The evoked map is a functional cortical response, not a stored weight.
- Observational, within a 2-week window. Independent review required before any learning claim — here **there is no
  positive claim**; the contribution is a rigorously-controlled, drift-aware **gate-fail negative**.

## Access / provenance
DANDI:001425 v0.250705.0947, **CC-BY-4.0**, `dandi:OpenAccess`, token-free. remfile byte-range + h5py. No bulk
download; no large data committed; no PII (subject = mouse). Metadata quirk (from LEARN00): optophysiology
`excitation_lambda` labels appear swapped (design unambiguous) — flag to curator. Behavioural learner labels reused
from the verified LEARN01 gate (result_learn01.json) to stay bounded.

---

## Independent-review corrections (director, 2026-11-17; `LEARN02_REVIEW.md` [6ad4eb1]; gate-fail STANDS, 0 blocker/major, 5 minor)
Reviewer re-ran 13/13 tests + recomputed every gate number (match) and verified the gate-(c) STOP is sound. Corrections:
- **Number consistency:** evoked-map split-half reliability is **0.964** (committed JSON), not 0.977/0.98 — corrected above.
- **Gate-(c) STRENGTHENED (reviewer ran the doc's "future work" control):** regressing the UV across-day trajectory out of blue, the **partial correlation blue-amplitude ↔ success-gain | UV collapses to 0.22 (<0.3)** — the residualization rescue **CONFIRMS the FAIL, does not flip it.** The magnitude-only UV control was not over-conservative. Gate-(c) is airtight.
- **Confound label:** blue↑/UV↓ are ANTI-correlated (r=−0.70), so the confound is **NOT classic co-directional photobleaching** — relabel as an "isosbestic-captured, behaviour-aligned, non-neural across-day confound." (The isosbestic correctly captures it either way.)
- **Candor (gate b):** gate (b) passes only on a razor-thin cross-session +0.008 R² (leave-subject-out is NEGATIVE) — reinforces the negative; cross-session/subject transfer is at the noise floor.
- **(e) persistence caveat:** cross-subject map r=0.756 is high → the evoked maps are a **largely shared stereotyped motor map**; the subject-specific increment is modest (0.881 vs 0.756) and may partly reflect stable anatomy/alignment, **not** necessarily a functional individual trace. (Doc already avoids any memory/engram reading.)
- **Framing:** this is a GATE-FAIL (feasibility ceiling; STEP 2 never ran), distinct from LEARN01's ran-and-failed experiment — the "sharper negative" is honest (reviewer: understated).
