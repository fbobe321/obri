# EXP-FLY08 — First regional connectome↔recording calcium comparison

**Date:** 2026-11-12 · **PRD:** v2.0 §22 (decisive first demonstration) · **Milestone:** M2/M3 ·
**Evidence:** forward model = `synthetic_validation` (SV); connectome↔recording comparison =
`held-out biological prediction` (HOBP) at **regional (R1–R2)** resolution — **weak/partial**,
reported honestly.

> First time OBRI puts a connectome-based spiking simulation and a real whole-brain calcium
> recording into the **same observable units** (predicted GCaMP6f fluorescence at the real
> 1.88 Hz volumetric rate) and measures their agreement against baselines with uncertainty.
> **Registration honesty (PRD §7):** the FlyWire connectome fly and the DANDI 000727 recording
> fly are **different individuals**; the recording is **voxel data with no neuron
> segmentation**. All comparisons are **population/regional (R1–R2)**. **No same-individual (R4)
> or per-neuron correspondence is claimed.** A weak result is expected and is the honest result.

## 1. Spike→GCaMP6f forward observation model (`projectv/living/calcium_obs.py`)
Reusable, documented, **parameter-fixed** forward model — spikes → predicted fluorescence. It is
**never fit to the recording** and has no knobs tuned to reduce neural-model error, so any
mismatch reflects the neural model / inter-individual / condition differences, not a laundered
transform (PRD §4.4, §22).

- **Kinetics:** causal double-exponential kernel `h(t)=exp(−t/τ_off)−exp(−t/τ_on)` (unit peak).
  Defaults **τ_on=0.07 s** (fast rise), **τ_off=0.29 s** (half-decay ≈ 0.20 s) — GCaMP6f regime
  from Chen et al., *Nature* 2013 (time-to-peak ~45–80 ms; half-decay ~0.14–0.20 s; fly in-vivo
  effective decay a few hundred ms). All overridable.
- **Nonlinearity:** Hill saturation on accumulated calcium → bounded `dF/F0` (indicators
  saturate at high rates); resting baseline `F0`.
- **Sampling:** continuous signal **integrate-and-sampled** (sensor-like, not point-sampled) at
  the **measured DANDI rate 1.8797 Hz** (frame period 0.532 s) — so both indicator kinetics and
  the slow volumetric acquisition filter the output.
- **API:** `spikes_to_calcium`, `population_to_regional_calcium`, `calcium_kernel`,
  `estimate_decay_tau`, `autocorr_timescale`. **Unit tests** (`tests/test_calcium_obs.py`, 9/9
  pass): single-spike transient; **configured τ_off recovered from the output** (±15%);
  monotonic in spike count; saturation bounded; baseline when silent; regional aggregation;
  autocorrelation ordering; rate = 1.88 Hz.

## 2. Comparison setup
- **Predicted:** Shiu LIF `sugarR` activation (external/shiu, 630 release; 21 right sugar
  neurons @ 150 Hz, 2×1 s trials; EXP-FLY02 output `results/fly/sugarR_bounded_n2.parquet`,
  394 neurons fire). Each neuron's spikes → forward model → peak `dF/F0`.
- **Observed:** bounded **streamed** slice of DANDI 000727 `sub-fly-089` (66.6 GB NWB) via
  `projectv/living/fly_nwb.py` — **3 z-planes × 152 volumes × down-sampled XY, 25 HTTP range
  requests, nothing downloaded.** Per-voxel `dF/F0` (F0 = temporal median); voxels pooled into
  **192 regional super-pixels** (8×8 grid × 3 planes) for real-SNR regional traces.
- **Baselines:** temporally **shuffled** traces (destroys autocorrelation) and single-voxel
  **noise floor**; **mean** (sparseness of a flat map = 0). **Uncertainty:** 1000× bootstrap
  CIs over regions/voxels.

## 3. Results (quantified, with baselines + uncertainty)

### Comparison A — temporal kinetics (does real regional calcium show the predicted smoothing?)
At 1.88 Hz the frame period (0.53 s) **exceeds** GCaMP6f decay, so the 1/e autocorrelation
*timescale* saturates at the sub-frame floor and cannot discriminate; **lag-1 autocorrelation**
is the sensitive statistic. **The slow acquisition, not the indicator, is the dominant temporal
filter** — itself an honest, non-obvious finding about this modality.

| quantity | lag-1 autocorr |
|---|---|
| forward model (continuously driven unit) | **0.38** |
| **observed regional** (pooled) | **0.037  [0.022, 0.051]** (bootstrap 95%) |
| observed single-voxel (noise floor) | 0.001 |
| shuffled baseline | −0.012 |

- **Real regional calcium carries genuine temporal autocorrelation**: 0.037, CI **excludes 0**
  and clearly exceeds the voxel noise floor (0.001) and shuffle (−0.012). The pipeline detects
  real structure and the forward model is in the right qualitative regime (positive smoothing).
- **But it is ~10× weaker than a continuously-driven forward-model unit (0.38).** This is
  expected and honestly reported: the predicted value is **drive-dependent** (steady Poisson
  drive → sustained calcium → high autocorr), whereas real spontaneous regional activity is
  sparse/bursty and partly noise-limited even after pooling. **Partial/weak consistency**, not a
  quantitative match.

### Comparison B — spatial activity concentration (sparseness)
| quantity | Gini concentration |
|---|---|
| predicted, full population (127,400) | **0.998** (only **0.31%** of neurons active) |
| predicted, active subset (394) | 0.374 |
| **observed regional** | **0.482  [0.478, 0.486]** |

- Predicted activity is **far sparser and pathway-concentrated** (sugar stimulus drives a tiny
  fraction of the brain) than the **broad whole-brain activity during spontaneous walking** in
  the recording. A large, expected mismatch — **different behavioral condition and different
  fly**. Honest **negative result** for same-condition/same-individual agreement.

## 4. Honest interpretation & limitations
- **What this demonstrates:** an end-to-end, reproducible pipeline — connectome spiking sim →
  biophysically-documented GCaMP6f forward model → streamed real whole-brain calcium →
  quantified comparison with baselines and bootstrap uncertainty. The forward model is
  validated against GCaMP6f biophysics (SV); real regional calcium shows **statistically clear
  but weak** temporal structure above the noise floor (HOBP).
- **What it does NOT demonstrate:** no per-neuron correspondence, no same-individual (R4)
  validation — intrinsic to voxel data from a different fly (PRD §7, FLY_FUNCTIONAL_INVENTORY).
  The sim condition (sugar activation) and recording condition (walking) are **unmatched**, so
  strong agreement was never expected; the sparseness mismatch is condition-driven, not evidence
  about reconstruction fidelity.
- **Confounds carried forward:** regional super-pixels are a coarse proxy — **no atlas
  registration** (connectome neuron coordinates / neuropil labels are not available locally;
  R2 registration is future work). Predicted lag-1 is drive-dependent. Only 2 sim trials,
  1 fly, 3 planes, 152 volumes (bounded first pass).
- **Next (to strengthen, not overclaim):** atlas registration → true neuropil regions (R2);
  matched condition (e.g., a sensory-stimulus recording vs the activation sim); multiple flies
  for inter-individual spread; a longer continuous sim for drive-matched temporal statistics.

## Reproduce
```bash
.venv/bin/python -m pytest tests/test_calcium_obs.py -q                 # forward-model tests
.venv/bin/python experiments/EXP-FLY08/compare_regional_calcium.py      # streams DANDI, compares
# -> results/fly/exp_fly08_regional.json
```
