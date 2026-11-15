# EXP-GN01 — Generative-fMRI Dataset Audit & Protocol

**Date:** 2026-11-11 · **PRD:** v1.7 Workstream G1 · **Status:** Phase-1 audit

> OBRI v1.7 reverses the arrow: instead of *stimulus → encoder → predicted fMRI*,
> we build a **generative** recurrent neural system whose own dynamics produce
> activity, pass it through a **hemodynamic observation model**, and compare the
> predicted fMRI to **withheld** biological measurements. This document audits what
> our existing data can and cannot support, picks the initial region, and fixes the
> leakage-safe evaluation protocol. **Start small; validate; expand only on evidence.**

## 1. What we actually have (inventory)

| asset | form | note |
|---|---|---|
| `data/raw/nsd/subj01,subj02/betas_func1pt8mm/betas_session01..08.nii.gz` | **single-trial GLM betas** (int16, %-signal × 300) | **NOT continuous BOLD time-series** |
| `.../nsdgeneral.nii.gz` | ROI mask on the 1.8 mm func grid | our visual ROI |
| `nsd_expdesign.mat` | `masterordering` (trial→image slot 1..10000, each shown ≤3×), `sharedix` (1000 slots shared across subjects), `subjectim` (slot→73k id) | stimulus timing/identity |
| `nsd_stimuli.hdf5` (37 GB) | 73k images (425²×3) | stimulus pixels |

**8 sessions × 750 stimulus trials = 6000 trials per subject** currently local.

## 2. The critical distinction (PRD §5.2) — betas are not a time-series

NSD `func1pt8mm` betas are **per-trial response amplitude estimates** from a GLM
(`betas_fithrf_GLMdenoise_RR`). They are **not** sampled BOLD at a TR. Consequences,
honored throughout v1.7:

- **We can** do a **trial-response** experiment: drive the generative network with
  each stimulus, read out a *single scalar response amplitude per population/voxel*,
  and compare to the measured beta. This is EXP-GN04's first, explicitly-labelled mode.
- **We cannot** validate **continuous temporal BOLD dynamics** from this data — there
  is no measured time course to predict. Temporal validation (second-scale BOLD,
  autonomous persistence vs. a real trace) needs a **time-series** dataset
  (Narratives / StudyForrest / NeuroMod — see `BRAIN_DATASET_ATLAS.md`). We will
  **not invent** a time course for the betas (PRD §5.2: "Do not reconstruct or invent
  missing temporal measurements").
- The hemodynamic model (EXP-GN03) therefore reduces, for *this* dataset, to a
  **steady-state / integrated-response** read-out (area-under-HRF → scalar), with the
  full convolutional/Balloon-Windkessel form reserved for time-series data. Both are
  implemented; only the scalar mode is *validated against biology* here.

## 3. Initial spatial scope (PRD §5.3)

Visual system, subject **subj01** (deepest local coverage). We do **not** attempt
whole-brain. Initial populations map to a small set of visual ROIs within
`nsdgeneral`; the first network uses **~4–16 interacting populations** (e.g. early
visual V1–V3 vs. higher ventral/lateral), realized as either neural-mass units (M1)
or spiking populations (M2). ROI→population mapping is **explicit** and recorded in the
manifest; one neuron ≠ one voxel, one voxel ≠ one independent population (PRD §7.4).

## 4. Held-out protocol (PRD §5.4) — leakage-safe by construction

- **Test = NSD "shared" images** (`sharedix`): entire *images* withheld from fitting.
  This is image-level held-out (not trial-level), so a model never sees a test image's
  response during calibration.
- **Train/val = subject-specific images**, split by *image* (val images disjoint from
  train images). Architecture selection uses val only; the test set is touched once.
- Repeats (≤3× per image) are kept **within a split** (used to estimate the noise
  ceiling), never spread across splits.
- **Critical rule (PRD §3.4/§5.4):** during held-out evaluation the network is driven
  by the **stimulus only** — the target beta is **never** injected. A separate,
  distinctly-labelled *data-assimilation* experiment may use observations, but is
  reported apart from autonomous prediction.

## 5. Baselines the generative model must beat (or honestly tie)

- **M0-mean:** per-voxel mean response (no stimulus info) — the trivial floor.
- **M0-encoder:** OBRI's existing EXP-TB03 deep-feature ridge encoder (≈0.93 of the
  noise ceiling on held-out images). A *generative* network that merely ties a
  black-box encoder has not yet justified its biology — but it must first be in the
  same ballpark to be credible (PRD §9).
- **Noise ceiling:** from repeat reliability, the upper bound any model can reach.

## 6. Deliverables (this workstream)

- `experiments/EXP-GN01/exp_gn01_dataset_audit.py` — emits counts + split manifests.
- `data-manifests/gn01_subj01_splits.json` — train/val/test **image** lists, ROI voxel
  count, repeat histogram, provenance (code commit, data keys).
- This document.

## 7. Evidence labelling (PRD §16) used downstream

`observed_agreement` (reproduces fit data) · `heldout_prediction` (predicts withheld
betas) · `dynamic_generalization` (new stimuli/sessions) · `synthetic_validation`
(known simulated reference) · `mechanistic_plausibility` · `unvalidated_hypothesis`.
Matching betas is at most `heldout_prediction` — **never** evidence of reconstructed
neurons or cognition.
