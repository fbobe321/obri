# Track D — Functional Reconstruction Report

**Date:** 2026-11-05 · **Gates:** G-D0 (done) + first experiment
**Datasets:** DANDI 000023 (human Patch-seq, open); NSD (blocked)

> Validation here is against **living human cells** (DANDI 000023) —
> `validated_against=biological_recording`. A model matching a cell is
> functional prediction, not recovery of its channels, chemistry, or memories.

## 1. First experiment selection

The PRD's first experiment, **EXP-D01** (repeated-trial signal recovery), is
tied to **NSD fMRI**, which is **blocked** on the Data Access Agreement (see
`LIVING_DATA_INVENTORY.md`). Per the directive ("implement EXP-D01 when its
required data are accessible"; "report blocked datasets rather than silently
substituting"), EXP-D01 is **deferred**, not substituted. Patch-clamp data are
already high-SNR and lack repeated-identical-stimulus trials, so they are not a
valid stand-in for the fMRI repeated-trial averaging question.

Instead, the first **accessible** experiment is **EXP-D05** (human-neuron
functional digital twin) on DANDI 000023 — its intended dataset.

## 2. EXP-D05 — Human-neuron functional digital twin

**Question:** Can LIF / adaptive-exponential (AdEx) models fit to a *subset* of
a human neuron's current-clamp f-I sweeps predict *held-out* sweeps better than
a trivial linear-f-I baseline?

**Method.** For each of 9 human neurons (DANDI 000023), extract the best
long-square f-I curve, measure passive properties (Rin, τ, Vrest) from
subthreshold sweeps, fit LIF, AdEx, and a linear baseline to an interleaved
*fit* subset of suprathreshold amplitudes, and evaluate held-out amplitudes.
Aggregated over all 9 cells (no cherry-picking). Code:
`experiments/living_brain/exp_d05_human_neuron_twin.py`;
models in `projectv/living/reconstruction.py`.

**Result (held-out f-I RMSE, Hz; lower is better):**

| Model | Median held-out RMSE | Cells where best (of 9) |
|---|---|---|
| **linear baseline** | **0.64** | **8** |
| AdEx (adaptive) | 9.75 | 1 |
| LIF | 24.04 | 0 |

Median biological within-sweep adaptation index ≈ **0.10** (LIF structurally 0;
AdEx as fit ≈ 0 because it was fit to rates, not ISI structure).

**Finding (honest negative result):** rate-only fitting of mechanistic IF
models does **not** beat a trivial linear baseline on held-out human f-I — it is
markedly worse. The IF f-I is steep near rheobase, so fitting to a few summary
rates is ill-conditioned and extrapolates poorly; AdEx (with adaptation)
consistently beats LIF but still loses to linear in 8/9 cells. EXP-D05's
success criterion (exceed simple baselines) is therefore **NOT met by
rate-only fitting**. This is a measured result, not a tuning accident: it
reproduces across all 9 cells and the spike detector was validated against
`scipy.find_peaks`.

**Interpretation & recommendation.** Summary f-I is too weak a target. A real
functional twin (full EXP-D05) requires **trace-level / ISI-level fitting** —
fit to the membrane-voltage waveforms and spike times (e.g. BluePyOpt
multi-objective: spike count, AP shape, ISI/adaptation, subthreshold Vm), which
is G-D2 proper. The ~0.10 biological adaptation that no rate-fit model captured
is exactly the feature such fitting must target. This connects directly to the
Track-B G-N1.0 finding (a generic model fit only to summary/passive features
fails to generalize to spiking).

## 2b. EXP-D05b (G-D2) — adaptation-aware fitting

**Question:** EXP-D05 showed rate-only fits lose to a linear baseline on f-I
*rate*. Does an adaptation-aware mechanistic fit predict something the rate
baseline *structurally cannot* — held-out within-sweep spike-frequency
adaptation (a flat/linear model predicts adaptation = 0)?

**Method.** AdEx fit with a **multi-objective** target (f-I rates + within-sweep
adaptation index on fit sweeps; `reconstruction.fit_adex_multiobj`), then
predict held-out sweeps' adaptation. Aggregated over 6 human cells with ≥2
adaptation-measurable sweeps (dt = 0.1 ms to bound compute). Code:
`experiments/living_brain/exp_d05b_tracelevel.py`.

**Result (held-out adaptation-index MAE; lower is better):**

| Model | Median held-out adaptation MAE | Beats zero-baseline |
|---|---|---|
| AdEx (adaptation-aware) | **0.091** | **5 / 6 cells** |
| LIF / linear (structurally 0) | 0.098 | — |

**Finding (honest, nuanced).** Adaptation-aware fitting gives a **small but
consistent** directional improvement over the zero-adaptation baseline (5/6
cells), confirming a mechanistic model can carry functional information a rate
baseline cannot. **But** the phenomenological AdEx still badly **under-predicts**
human adaptation magnitude — it outputs ~0.003–0.02 where biology is 0.05–0.64
(≈5–10× too small). The win is real but marginal, not decisive.

**Why, and what's next.** Fitting adaptation from sparse near-rheobase spike
trains (3–5 spikes) is weakly constrained, and AdEx's single adaptation current
is too simple for human cortical adaptation. A decisive result needs: (i) more
and longer suprathreshold sweeps (more spikes → better-conditioned adaptation
targets), (ii) full-voltage-trace objectives (waveform + ISI, not summary
indices), and (iii) richer mechanisms (I_M + SK), i.e. the Track-B G-N1.2
channel set fit with BluePyOpt. This is the concrete G-D2→G-N1.2 convergence
point.

## 2c. EXP-D01 (G-D1) — repeated-recording signal recovery (NSD) ✅

**Unblocked** by the owner completing the NSD Data Access Agreement. Downloaded
a **bounded** subset — NSD subj01, 8 sessions (3.9 GB, not the 65 GB full
subject) — masked to the `nsdgeneral` visual ROI (15,724 voxels). 606 images
were shown 3× within these sessions.

**Method.** Hold out one repeat; estimate the response from k=1 vs k=2 repeats;
measure per-voxel test-retest reliability (across-image correlation with the
held-out repeat). Code: `experiments/living_brain/exp_d01_repeated.py`.

**Result (reliable voxels, n=10,098):**

| repeat count k | held-out reliability r |
|---|---|
| 1 | 0.200 |
| 2 | **0.267** |
| Spearman-Brown ideal for k=2 | 0.333 |

Noise ceiling (3-repeat average, reliable voxels) ≈ **44.6%**.

**Finding (positive, with an honest caveat).** Repeated observations **do**
improve the signal estimate — averaging 2 repeats raises held-out reliability
by +0.067. But the gain is **below the Spearman-Brown ideal** (0.267 observed vs
0.333 predicted), i.e. the across-repeat noise is **not fully independent** —
session effects / non-stationarity leave structured variance that averaging
can't remove. This is precisely the PRD's required distinction between *improved
signal estimation* and *idealized recovery*: stacking helps, but less than
i.i.d.-noise theory, and it recovers a better estimate of a ~1.8 mm / 1.6 s
measurement — **not** neurons, sub-resolution detail, or memories.

**Next for Track D:** EXP-D02 (personalized vs population prediction) needs
image features — bounded next download (NSD stimuli subset or precomputed
features). The acquisition pipeline + loader (`projectv/living/nsd.py`) are in
place and reusable.

## 3. Status vs PRD V1.1 milestones

| Milestone | Status |
|---|---|
| G-D0 Acquisition & Environment | ✅ open human-neuron half; NSD half blocked on agreement |
| EXP-D05 (first accessible experiment) | ✅ run; honest negative result + recommendation |
| EXP-D01 / EXP-D02 (NSD) | ⛔ blocked on NSD Data Access Agreement |
| EXP-D03/D04 (ds000117), EXP-D07 (Allen) | 📋 datasets inventoried; not started |

## 4. Recommended next experiments (ranked)

1. **Unblock NSD** (lead completes the access agreement) → run **EXP-D01**
   (repeated-trial signal recovery) and **EXP-D02** (personalized prediction) —
   the repeated-observation questions the PRD centers on. Highest scientific
   value; low compute once data is local.
2. **EXP-D05 trace-level refit** (G-D2): BluePyOpt fit of AdEx/HH to voltage
   traces + ISI structure; target held-out spike timing and adaptation, not
   just rate. Directly builds on this result and on Track-B G-N1.2.
3. **EXP-D04 multimodal** (ds000117, CC0, already inventoried): one subject,
   MEG+EEG vs fMRI, with strict session-effect controls.
4. **EXP-D07 living-circuit** (Allen Neuropixels): population response
   prediction; note mouse, not human.

## 5. Reproduce

```bash
.venv/bin/python -c "from projectv.living import dandi; print(len(dandi.list_assets('000023','0.210914.1900')),'assets')"
.venv/bin/python experiments/living_brain/exp_d05_human_neuron_twin.py
```
