# LVL3-pair — Connected-Pair Held-Out Validation (Level 3)

**Date:** 2026-11-09 · **PRD:** v1.4 roadmap (Level 3) · **Evidence:** `biological_recording` (human)
**Data:** Allen Synaptic Physiology medium DB — human temporal-cortex connected pairs
**Experiment:** `experiments/LVL3/exp_lvl3_pair.py`

## What this establishes (and its honest scope)

The project lead's roadmap next functional system is a **biologically characterized
connected pair**: drive the synapse with the presynaptic train and predict the
**postsynaptic** response it was never fit to. Following the instruction to
*establish a controlled validation before adding complexity*, this is the first,
deliberately minimal such experiment.

**Scope (honest).** The medium DB stores per-pulse postsynaptic **amplitudes**, not
raw traces (raw traces are full-tier / unauthorized — see
`docs/BIOLOGICAL_COMPLETENESS_MATRIX.md`). So the observable is the per-pulse
amplitude **trajectory**, not the waveform. The presynaptic "spike train" is the
measured regular induction train (ISI = 1000/freq).

## Design — Leave-One-Frequency-Out (LOFO)

For each human pair with ≥4 induction frequencies (≥6 trials each), hold out one
frequency, fit the release model to the trial-averaged pulse-1-normalized
trajectories at the other frequencies, and predict the held-out frequency's 8-pulse
induction trajectory. Metric = RMSE across pulses 2–8 of the normalized amplitude.
Controlled baselines + a biological split-half ceiling.

## Result (16 human pairs, 64 LOFO evaluations, current-clamp)

| predictor | held-out trajectory RMSE [95% CI] |
|---|---|
| `fixed` (no STP, ratio ≡ 1) | 0.278 [0.20, 0.35] |
| copy-nearest-trained-frequency | 0.319 [0.20, 0.40] |
| **single_tm** (3p) | **0.272** [0.22, 0.38] |
| two_pool (5p) | 0.307 [0.22, 0.42] |
| **biological ceiling** (split-half) | **0.379** [0.27, 0.48] |

Held-out **high frequencies only** (≥100 Hz, n=16 — where depression is informative):

| predictor | held-out high-freq trajectory RMSE [95% CI] |
|---|---|
| `fixed` (no STP) | 0.301 [0.22, 0.62] |
| **copy-nearest-frequency** | **0.218** [0.19, 0.38] |
| single_tm (3p) | 0.444 [0.26, 0.56] |
| two_pool (5p) | 0.428 [0.19, 0.57] |

**Findings (honest):**
1. **At this trial count the overall metric is noise-limited.** The split-half
   trial-to-trial bound (0.379) is *above* every model's all-frequency error — the
   models predict within the biological noise band, so the metric cannot resolve them.
   (The split-half ceiling uses half-averages and over-estimates the irreducible error
   of the full-average target, but the qualitative point holds: this is a noisy
   observable.)
2. **On the per-pulse TRAJECTORY metric, TM chemistry does NOT beat naive baselines
   on held-out frequencies — and is worse at high frequency.** Holding out ≥100 Hz,
   single_tm (0.444) is *worse than the flat null* (0.301), and a **copy-nearest-
   frequency baseline is best (0.218)**. The TM form, fit jointly across frequencies,
   mispredicts the held-out high-frequency trajectory *shape* worse than simply
   copying a neighbouring frequency.
3. **This refines, not contradicts, V-038.** V-038 showed TM predicts the held-out
   *scalar* induction ratio (mean of pulses 5–8) at high frequency. Here the target is
   the full per-pulse *trajectory shape* under a joint multi-frequency fit — and that
   fine structure is **not** captured better by TM than by copying a neighbour. Same
   theme as V-040/041/042: TM captures gross frequency-dependence but not the fine
   per-pulse structure, and simple baselines are competitive.
4. **Added parameters overfit:** two_pool (5p) is worse than single_tm (3p) on
   held-out — more mechanism is not justified by this data.

### Scalar induction metric (V-038-style) — TM still doesn't beat copy-nearest

To isolate the quantity V-038 showed TM predicts (the scalar induction ratio =
mean pulses 5–8 / pulse 1), we scored it under the same LOFO:

| predictor | scalar \|error\| (all freqs) | scalar \|error\| (held-out ≥100 Hz) |
|---|---|---|
| `fixed` (no STP) | 0.227 | 0.270 |
| **copy-nearest-frequency** | **0.206** | **0.175** |
| single_tm (3p) | 0.246 | 0.287 |
| two_pool (5p) | 0.277 | 0.292 |
| biological ceiling (split-half) | 0.197 | — |

**Even on the scalar metric, TM chemistry does not beat the baselines** — and
**copy-nearest-frequency (0.206) sits right at the biological noise ceiling
(0.197)**. single_tm (0.246) is no better than the flat null (0.227). This does
not contradict V-038 (TM captures frequency-scaling vs a *fixed* null in a
train-low/predict-high setup), but it adds the crucial control: a **copy-nearest-
frequency baseline is near-ceiling and TM does not beat it**, so at this per-pair
data quality chemistry adds **no measurable** predictive value for an unseen
frequency — the limit is measurement noise, not the model. Beating copy-nearest
is the real bar, and no model clears it here.

## What this means / next steps

The controlled connected-pair validation **works and is reproducible**. Two results
matter: the all-frequency metric is noise-limited, and on the per-pulse trajectory
TM does not beat a copy-nearest-frequency baseline (worse at high frequency). To
sharpen it (without new data):
- **Score the scalar induction ratio** (mean pulses 5–8), not only the full
  trajectory — that is the quantity V-038 showed TM predicts; the full trajectory
  shape is a harder, noisier, and apparently TM-unfavourable target.
- **Use the voltage-clamp (`vc`) channel** — all 60 pairs, more trials/condition →
  a tighter ceiling and more power.
- **Drive with the measured presynaptic spike times** (medium DB `stim_spike`) and
  add the leave-one-recovery-interval-out axis (re-key by recovery delay) to isolate
  τ_d, per the scoping.
- **Beat copy-nearest-frequency** must become the bar for claiming any model adds
  value to pair prediction — a stronger control than the flat null.

**Blocked (not a prerequisite):** trace-level postsynaptic waveform reconstruction
needs the 249 GB full tier (unauthorized acquisition) — scoped as a separate,
authorization-gated follow-up, not required for the amplitude-level validation.

## Reproduce
```bash
.venv/bin/python experiments/LVL3/exp_lvl3_pair.py
```
