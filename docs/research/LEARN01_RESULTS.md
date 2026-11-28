# LEARN01 — Biological learned-state checkpoint recovery (DANDI 001425 BraiDyn-BC): RESULTS

**Date:** 2026-11-17 · **PRD:** v2.3 Program E (memory & learning preservation) / Continuation Workstream C ·
**Agent:** OBRI Agent (modeling) · **Builds on:** EXP-LEARN00 (access/suitability audit, `data_characterization`).
**Evidence class ACHIEVED:** `held_out_biological_prediction` + `cross_session_biological_generalization`
attempted — **result is a NEGATIVE / drift-confounded / data-limited finding.** **No learning claim is made.**
**Artifacts:** `experiments/EXP-LEARN01/exp_learn01.py`, `.../result_learn01.json`, `tests/test_learn01.py`,
`data-manifests/dandi001425_braidyn.yaml`.

## Question
Can a **persistent per-subject learned-state component, inferred ONLY from TASK-OFF resting-state cortical dF/F**
(the "silent state"), predict **genuinely withheld LATER behavior** better than a checkpoint WITHOUT it — and,
critically, better than **drift / session-index / UV-isosbestic** surrogates? This operationalizes "recover what
persists after the learning activity stops" (the biological analogue of stored weights), at the **mesoscale,
44-region** level. Dataset = DANDI 001425 (CC-BY-4.0), 25 mice, wide-field 1p GCaMP6s, dual-wavelength.

## Method (bounded, deterministic)
- **Streaming only** the analysis-ready `DfOverF/dFF` (blue, hemodynamic-corrected) + `dFF_V` (UV isosbestic) +
  tiny downsampled covariates/trials via remfile HTTP byte-range. **Raw ~18 GB widefield stacks NEVER
  materialized.** Total streamed = **609 MB**; runtime **679 s** (~11.3 min). Seed 1425. numpy/scipy only.
- **Learning curve (GATE):** per-subject success-rate (`trial_outcome`) and median reaction-time across task-days
  1..15, from the trials tables of **all 25 subjects** (364 task sessions probed).
- **Learned-state latent (resting-only):** per subject × resting-day {0,1,7,8,15}, after regressing out a within-
  session drift basis (linear+quadratic time) + movement (motion) + arousal (pupil, eye position) + environmental
  (room temp, CO2) covariates, the **per-region log-power (variance) of residual resting dF/F** (44-dim), reduced
  to **PC1 fit inside each CV fold** (no leakage). Same pipeline on `dFF_V` gives a **UV drift surrogate**.
- **Checkpoint WITH vs WITHOUT:** pooled (subject × task-day) prediction of success-rate. WITHOUT = behavior
  history (early success) + motion + pupil + **session/day index**. WITH = + resting blue latent. Plus a pure
  **session-index DECOY**, the **UV surrogate**, and **STATE-only**.
- **Held-out:** (1) **later-in-time** (train task-days ≤7, predict days ≥8); (2) **leave-subject-out** (LOSO).
  **No recording was ever split into fake sessions.** Bootstrap CIs over subjects.

## GATE result — **PASSED (learning is real but modest/heterogeneous)**
| Criterion | Learners / 25 |
|---|---|
| Success-rate gain (late d11-15 − early d1-4 > 0.05) | 11 |
| Reaction-time improvement (> 10%) | 13 |
| Positive success-rate-vs-day rank slope (ρ > 0.3) | 9 |
| **Any criterion** | **19 / 25 (76%)** |

Mean success-rate gain **+0.027**, mean RT gain **+0.035 s**. Learning is heterogeneous: several subjects learn
strongly (e.g. #52 SR +0.40, #124 +0.36, #51 +0.30, #127 +0.17; large RT drops in #51 −0.33 s, #116 −0.22 s),
several plateau or regress. RT improvement is the more common signature than raw success-rate. **Gate passes** (a
clear majority show genuine across-day improvement), so the learned-state experiment was run.

## Learned-state experiment — **NEGATIVE / DRIFT-CONFOUNDED**
174 pooled (subject × day) samples, 12 model subjects.

**WITH vs WITHOUT (does the resting latent help?) — NO, it hurts:**
| Scheme | BASE (no state) R² | WITH learned-state R² | WITH − BASE |
|---|---|---|---|
| Later-in-time (≤7 → ≥8) | −0.317 | **−0.404** | −0.087 |
| Leave-subject-out | −0.0099 | **−0.0215** | **−0.0116, CI95 [−0.0215, −0.0032]** |

The WITH−BASE CI is **entirely below zero** — adding the resting latent **significantly degrades** held-out
prediction. (All absolute R² are ≤0, i.e. no model beats the mean — predicting day-level success rate from these
features is itself near-impossible here; the comparative verdict is what matters.)

**The 4 confound discriminators — ALL FAIL (0/4):**
| # | Discriminator | Result | Verdict |
|---|---|---|---|
| (a) | **curve-SHAPE not session-index** | latent↔behavior \|r\| = **0.447**; latent↔day-index \|r\| = **0.547** (symmetric reduction, review MAJOR#2 fix) | **FAIL** (marginal) — latent tracks the day ramp slightly more than the behavioural curve; downweighted vs (1)+(d) |
| (b) | **session-index DECOY** | LOSO: WITH R² −0.022 vs **decoy (day-index) R² +0.014** | **FAIL** — a pure session-index regressor *beats* the learned state |
| (c) | **subject-specific** (permutation, 200×) | permuted-latent mean R² −0.013 ≈ true −0.022; **p = 0.86** | **FAIL** — own-subject latent carries no individual information |
| (d) | **UV isosbestic drift control** | blue-WITH R² −0.022 vs UV-surrogate R² −0.039; blue−UV CI95 **[−0.075, +0.189]** (spans 0) | **FAIL** — UV (pure drift) surrogate matches blue; effect not above drift |

**Latent stability:** within-session split-half power reliability **r = 0.975** (the feature is *highly reliable*),
but across-probe day7-vs-day8 reproducibility was **not computable** — none of the 12 model subjects had both a
day-7 and a day-8 resting probe in the streamed subset (resting day-8 coverage is sparse). So the latent is a
*reliable* measurement that nonetheless carries **no learning-specific, subject-specific, or curve-shape signal** —
the signature of a drift/bleaching component riding the same across-day axis as learning.

## Verdict
**NEGATIVE — best stated as BOTH an uninformative-weak-target null AND a drift-dominated latent (not recoverable
by this design).** A persistent per-subject learned-state checkpoint is **NOT recoverable** from the task-OFF
resting-state 44-region dF/F at this mesoscale/N-limited resolution with this design.

> **Independent-review reframing (director, 2026-11-17; `LEARN01_REVIEW.md` [8546f78]; verdict STANDS, 0 blocker):**
> The load-bearing evidence is **(1) the resting latent does not beat the no-state baseline — it HURTS** (LOSO
> WITH−BASE R² CI95 [−0.0215, −0.0032], entirely below 0) and **(2) discriminator (d): the latent is
> indistinguishable from the UV-isosbestic DRIFT surrogate** (fair, same-pipeline control). These are
> target-independent. **DOWNWEIGHTED (per review MAJOR#1): discriminators (b) session-index decoy and (c)
> subject-specificity are NEAR-VACUOUS here** because every absolute held-out R²≤0 (day-level success-rate is a
> near-unpredictable target) — "decoy out-predicts" is inside the noise floor, so do NOT lead with it. **Code fix
> (review MAJOR#2): discriminator (a)'s reduction was asymmetric (signed behaviour-r vs absolute day-index-r),
> biasing toward FAIL; corrected to symmetric |r| and re-run — the overall verdict is unchanged because it rests
> on (1)+(d), not (a).** **Honest scope: this is "not recoverable BY THIS DESIGN/TARGET," NOT "learned-state does
> not persist biologically."** Minor: the "reproducible" flag reflects *within-session* split-half reliability
> (r=0.975) only — the *across-probe* day-7-vs-day-8 checkpoint-stability test was **uncomputed** (0 subjects had
> both probes in the subset), so latent checkpoint-stability is UNTESTED, not confirmed.

This satisfies stopping conditions **2 and 4** (the learned-state cannot be separated from drift/bleaching and does
not beat the baseline), so it is reported as an **honest negative — no learning claim is manufactured.**

### What would change the verdict (not pursued here)
- Predict **task-evoked neural maps / kinematics** rather than coarse day-level success-rate (weak, high-variance
  target — note all absolute R²≤0).
- Richer resting features (full functional-connectivity structure, task-region-restricted MOp/MOs/SSp loadings)
  with more subjects; denser resting-day-8 coverage to enable across-probe stability.
- These remain mesoscale/observational and could at most reach the same evidence ceiling.

## Honesty / scope (hard)
- Evidence ceiling = `held_out_biological_prediction` + `cross_session_biological_generalization`. **NOT**
  `causal_biological_validation` (no perturbation in the data), **NOT**
  `individual_specific_memory_state_preservation`.
- **Mesoscale region-level, NOT single-neuron / synaptic.** The latent is **NOT synaptic weights, NOT an engram.**
  Motor-skill learning **≠** declarative/autobiographical memory. **Decoding ≠ memory. No mind-upload claim.**
- Observational within a 2-week window; no long-delay retention / extinction / reversal probe.
- **Independent review** required before any learning claim would be accepted — here there is **no positive claim
  to review**; the contribution is a rigorously-controlled negative with the confound battery that produced it.

## Access / streaming notes
- DANDI:001425 v0.250705.0947, **CC-BY-4.0**, `dandi:OpenAccess`, token-free. Asset download endpoint → public
  anonymous S3; remfile byte-range + h5py. **No bulk download; no large data committed; no PII (subject = mouse).**
- Metadata quirk (from LEARN00): optophysiology `excitation_lambda` labels appear swapped (design unambiguous) —
  flag to curator. `ethicsApproval` DANDI field empty (protocol presumably in the preprint).
- Resting day-8 probes are sparse across subjects (limits across-probe stability testing); noted as a data limit.
