# EXP-TB01 — Top-Down Functional fMRI Prediction (Track B proof of concept)

**Date:** 2026-11-10 · **PRD:** v1.5 Track B · **Evidence:** `biological_recording` (human)
**Data:** NSD subj01, 8 sessions (6000 trials), nsdgeneral visual ROI (15,724 voxels),
single-trial betas (access agreement completed by owner 2026-11-05; bounded subset on disk).
**Experiment:** `experiments/EXP-TB01/exp_tb01_topdown_fmri.py`

> The objective is not to reproduce recorded signals but to **predict an individual's
> unseen neural responses** and quantify how much individual-specific information the
> recordings carry. Baselines before any foundation model (PRD v1.5 §3). **Honesty:**
> predicting a ~1.8 mm / ~1.6 s fMRI pattern is prediction of brain *activity at that
> resolution* — NOT learning, memory preservation, cognition, or identity (PRD v1.5 §4).

## Results (606 images with ≥3 presentations; held-out; bootstrap 95% CI)

**A. Held-out presentation prediction** — predict a held-out presentation's
image-specific voxel pattern from the other presentations (personalised template):

| predictor | pattern r [95% CI] |
|---|---|
| **personalised per-image template** | **0.258** [0.244, 0.280] |
| shuffled-template baseline | −0.017 [−0.025, −0.007] |
| repeat noise ceiling (single→single rep) | 0.247 [0.226, 0.261] |

The personalised template predicts an unseen presentation far above the shuffle
baseline (~0) and **at/above the repeat noise ceiling** — the prediction is as good as
the measurement's own reliability allows (the 2-repeat template beats a single repeat
because averaging suppresses noise). This is level-2 on the ladder (predicting an
individual's unseen neural activity), not mere signal generation.

**B. Image-identity decoding** — classify a single held-out presentation among all 606
images by nearest template:

| metric | value |
|---|---|
| top-1 accuracy | **0.163** |
| chance (1/606) | 0.0017 |
| over chance | **99×** |
| median rank of correct image | top **2.5%** |

From one unseen fMRI presentation we identify which image was viewed 16% of the time
(99× chance), and the correct image is in the top 2.5% of candidates on average —
substantial individual-response information in the recordings. (This is decoding of a
*visual-response pattern*, not of a memory or a thought.)

**C. Longitudinal / future prediction** — early-session templates → held-out
late-session responses:

| | pattern r [95% CI] |
|---|---|
| early (sessions ≤5) → late (≥6) | **0.164** [0.132, 0.188] |

Early recordings predict held-out future-session responses above zero but below
within-session reliability — the individual's representation is temporally stable yet
drifts across sessions (a real target for *personalised adaptation using repeated
recordings*, PRD v1.5 Track B).

## What this establishes / its honest limits

- **Establishes:** a reproducible top-down pipeline on real human fMRI that predicts an
  individual's unseen responses at the noise ceiling, decodes response identity at 99×
  chance, and predicts future sessions — with held-out validation, baselines, and CIs.
- **Limits (stated):** one subject (so the "population vs personalised" contrast is only
  approximated by the non-personalised grand-mean baseline — a true cross-subject
  population model needs more subjects, not downloaded); no stimulus images on disk (so
  image-*conditioned* encoding/decoding and "conditioning on controlled visual
  experiences" await the NSD stimuli file — a large download, **not** authorised); fMRI
  resolution bounds everything. None of this is evidence of cognition, memory, or
  identity.

## EXP-TB02 — image-conditioned encoding (predict response to UNSEEN images)

With the NSD stimulus images downloaded (`data/raw/nsd/nsd_stimuli.hdf5`, 39.56 GB,
owner-authorized 2026-11-10), EXP-TB02 (`experiments/EXP-TB02/`) tests the richer,
stimulus-**conditioned** question: predict the voxel response to a *previously unseen
image* from the image's content. Baseline encoder (CPU, no foundation model): 14
low-level features — luminance, RMS contrast, colour, edge energy, and an 8-filter
**Gabor bank** (4 orientations × 2 scales; the classic V1 model). Ridge regression;
**held out by image** (test images never in training; no leakage).

| predictor (held-out images, 11,801 reliable voxels) | voxel encoding r [95% CI] |
|---|---|
| **low-level + Gabor encoder** | **0.121** [0.120, 0.123] |
| null (training-mean response) | 0.000 |
| shuffled-feature baseline | 0.006 |
| repeat noise ceiling | 0.207 [0.204, 0.209] |
| **fraction of noise ceiling explained** | **0.59** |

**Finding:** a simple CPU encoder predicts an individual's response to **images never
used for training** at r=0.12 — far above the null/shuffle baselines and **~59% of the
noise-ceiling maximum (0.207)**. This is genuine image-conditioned, level-2 prediction
(predict unseen activity, now conditioned on the stimulus). The remaining ~41% of
achievable signal is headroom for richer features (deep vision features / a foundation
model — a GPU job for an internal CUDA host, not yet run). **Honest limits:** low-level features
mainly drive *early visual cortex* (hence a V1-style encoder does this well); this is
prediction of fMRI-resolution activity from image statistics — NOT perception, visual
experience, or cognition, and not evidence of any of the higher ladder levels.

## EXP-TB03 — deep (object) features vs Gabor

Does a model that represents **objects and visual concepts** predict brain activity
better than one that only detects edges/contrast? Same pipeline + **identical
held-out-by-image split**; a pretrained ImageNet **ResNet18** (mid layer = layer2,
high layer = penultimate avgpool), global-avg-pooled, PCA-200, ridge.

| encoder (held-out images, 11,801 reliable voxels) | r [95% CI] | fraction of ceiling |
|---|---|---|
| gabor (low-level, EXP-TB02) | 0.121 [0.120, 0.123] | 0.59 |
| cnn_mid (ResNet18 layer2) | 0.182 [0.179, 0.184] | 0.88 |
| **cnn_high (ResNet18 avgpool)** | **0.192** [0.190, 0.195] | **0.93** |
| repeat noise ceiling | 0.207 [0.204, 0.209] | — |

**Finding:** deep features **decisively beat Gabor** — semantic (object-level) features
reach **93% of the noise ceiling** vs 59% for Gabor, with tight non-overlapping CIs; even
mid-level CNN features (88%) far exceed Gabor. So object/concept representation predicts
this individual's visual-cortex responses to unseen images much better than edge/contrast
detection. The one-time CNN feature extraction is CPU-feasible (minutes); an internal
CUDA GPU host (verified free) is reserved for GPU-bound work (bigger models / the deferred
foundation model). **Honest:** better encoding = better prediction of fMRI-resolution
*activity*; it does NOT show the brain computes like a CNN, and it is not perception or
cognition. Headroom to the ceiling is now small (~7%), so further gains require either
better single-trial SNR (more repeats) or genuinely better representations.

## EXP-TB04 — does the response change with repeated exposure? (adaptation vs familiarity vs learning)

NSD images are seen ~3× (often days apart). We measured, per image (606 with 3 reps),
the response magnitude and image-specific pattern expression per presentation, and
separated **recency (adaptation)** from **cumulative exposure (familiarity)**; learning is
**not** claimed (needs behavioural evidence).

| quantity | result |
|---|---|
| magnitude p3/p1 ratio | **0.983 [0.962, 1.011]** — CI includes 1 → no significant repetition suppression |
| pattern expression p1/p2/p3 | 0.72 / 0.74 / 0.71 — flat (stable across exposures) |
| standardized **count** coef (familiarity) | −0.049 |
| standardized **lag** coef (recency/adaptation) | **+0.119** |
| recency corr(change, lag) | +0.17 |
| held-out p3 magnitude \|err\|: static → repetition-gain model | 0.446 → 0.427 (+4%, marginal) |

**Finding (honest):** at the NSD single-subject **GLM-beta** level, this individual's
responses are **largely stable across repeated exposure.** The small detectable change
tracks **recency (adaptation-like, lag-coef 0.119)** more than cumulative exposure
(familiarity, count-coef −0.049) — i.e. what little drift exists is adaptation-flavoured,
**not** a cumulative familiarity/learning signal — and modelling it barely improves
held-out prediction (+4%). **Key caveat:** NSD betas are session-normalised GLMdenoise
estimates, which **remove** global repetition-suppression, so this measures *image-specific
pattern stability* more than it measures adaptation amplitude. To see adaptation/learning
cleanly would require less-normalised responses (or a within-session recency design). So:
the "predict how the brain changes through experience" milestone is **not** reached here —
the honest result is near-stability, with only a weak recency effect, and no learning.

## EXP-TB05 — personalised / person-specific structure (the central question)

*Can we predict something about a person's brain that cannot be predicted from the
stimulus alone, because it is specific to that individual?* With two subjects (subj01,
subj02) we use **representational similarity** (RDMs in image space — no voxel
correspondence needed) on the images both saw, and partition subj02's reliable
response geometry into stimulus (deep features), population (the other brain), and
person-specific.

| quantity (subj02 geometry, 54 shared images) | value |
|---|---|
| RDM corr with deep-feature stimulus model | 0.024 |
| RDM corr with the OTHER subject (population) | **0.531** |
| subj02 split-half noise ceiling | **0.522** |
| R² features only | 0.001 |
| R² features + population | 0.283 |
| R² split-half ceiling | 0.273 |
| **person-specific fraction of ceiling** | **0.0** |

**Finding (honest, preliminary):** the other person's brain predicts subj02's visual
representational geometry **at its own noise ceiling** (0.53 ≈ 0.52) — i.e. the
geometry is **largely SHARED/generic across the two people**, and we detect **no
person-specific component** beyond the ceiling. So *at this scale* the answer to the
central question is **no** — the generic/shared structure dominates.

**Strong caveats (do not over-read):** (1) only **54 shared images** were present in both
subjects' 8 downloaded sessions — severely underpowered to detect a *small* person-
specific signal; (2) the deep-feature RDM correlates near-zero here (0.024) despite deep
features *encoding* responses strongly in EXP-TB03 (r=0.19) — RSA on 54 images is noisy
and this discrepancy is unresolved; (3) fMRI betas, early/ventral visual cortex only. So
this is a **preliminary null**, not a confident claim that nothing is person-specific.
**Next:** more shared images (download more sessions for both subjects — bounded, budget
permitting) to properly power the person-specificity test, and reconcile the RSA-vs-
encoding discrepancy. "Person-specific reliable structure" would in any case be
response-geometry beyond the stimulus/other-brain — NOT memory, identity, or
reconstruction of the person.

## Next (Track B backlog)
- **EXP-TB02:** cross-validated encoding/decoding *with stimulus features* (needs the NSD
  stimuli images — pending authorisation for that download) or a CPU image-feature proxy.
- **Personalised-vs-population** properly, once ≥2 subjects are available.
- **Self-supervised temporal prediction** (predict next-TR / masked-voxel) as the
  pre-foundation-model baseline; only then consider a GPU foundation model (GPUs
  currently ~88% VRAM-committed to other work).
- Feeds **Track C** (`docs/INFORMATION_SUFFICIENCY.md`): these Track-B predictors are the
  models trained on *degraded* observations of a Track-A reference.

## Reproduce
```bash
.venv/bin/python experiments/EXP-TB01/exp_tb01_topdown_fmri.py
```
Builds on `projectv/living/nsd.py` and the EXP-D01 repeated-recording pipeline.
