# EXP-MOLECTYPE — Pre-registration (FROZEN BEFORE SCORING)

**Date:** 2026-11-28
**Campaign:** OBRI overnight WP-B. Data-driven complement to RECON-B1c (which tests
biophysical MODELS). Central individual-vs-type question, at the **feature level**.
**Owner agent:** OBRI reconstruction subagent (GPU + light CPU).

## 0. Scope and framing (read first)
This experiment asks, on **one dataset**, whether **molecular/transcriptomic type**
explains an individual mouse cortical neuron's **intrinsic electrophysiological
feature vector**, and whether **residual individual-specific structure** remains after
type is accounted for.

This is **NOT**:
- biophysical reconstruction (no NEURON, no model fitting here — that is RECON-B1c),
- a claim about individual-specificity of a *reconstruction*,
- a claim beyond feature-level statistics on this single dataset.

A negative or underpowered result will be preserved honestly.

## 1. Data and label availability (determined in STEP 1, pre-scoring)
- **Dataset:** Scala et al. 2021 mouse M1 Patch-seq, DANDI:000008.
  50 cells, **1 cell per unique mouse** (so "individual" == "cell"; there is **no
  within-individual replication across cells**).
- Protocol: "Current clamp square" current-step protocol, 25 kHz, 1 s sweeps,
  ~77-79 sweeps/cell. Voltage in mV (NWB mislabels 'volts'); current in pA
  (mislabels 'amperes') — standard for this dataset.
- **TYPE labels present in NWB** (`general/DandiIcephysMetadata`): this dataset carries
  **real transcriptomic labels**, not only cre-line:
  - `RNA_family` (transcriptomic **subclass/family**) — the usable scored target.
  - `RNA_type` (**full t-type**) — present but **too fragmented for n=50** (27 distinct
    types, most n=1, 6 `None`); NOT used as a scored classification target.
  - `RNA_type_confidence`, `inferred_layer`, `cre`, `genotype` also present.
- **RNA_family counts (n=50):** IT 17, Pvalb 9, low quality 6, Sst 5, Lamp5 4, PT 3,
  Vip 3, CT 2, Sncg 1.
  - The 6 `low quality` cells (failed transcriptomic QC) are **excluded** from all
    label-dependent scoring → 44 labeled cells.
- Honesty note: the scored "type" is the **transcriptomic family (subclass)**, which is
  genuinely molecular. Full t-type is reported descriptively only (underpowered).

## 2. Ephys feature matrix (extraction frozen; see extract_features.py)
Single-threaded, niced, pure-numpy (no NEURON). 14 cell-level intrinsic features:
`resting_vm, input_resistance_Mohm, sag_ratio, rheobase_pA, latency_ms,
max_firing_rate_hz, fi_slope_hz_per_pA, ap_threshold, ap_peak, ap_amplitude,
ap_halfwidth_ms, ahp_depth, upstroke_downstroke_ratio, adaptation_index`.
All 50 cells have complete (non-NaN) features. AP-shape features taken from the first
spike of the rheobase sweep; per-suprathreshold-sweep AP-shape features
(`threshold, amplitude, halfwidth_ms, ahp_depth`) are also saved for the 3-level
variance decomposition.

**Suprathreshold caveat (flagged):** all features except `resting_vm`,
`input_resistance_Mohm`, `sag_ratio` are suprathreshold / state-dependent (excitability).
Results are reported with this caveat; a subthreshold-only sensitivity re-run is included.

## 3. Hypotheses
- **H1 (type carries ephys signal):** a held-out classifier predicts transcriptomic
  family from the ephys feature vector **above a shuffled-type null** and above the
  majority-class baseline.
- **H2 (type explains variance):** transcriptomic family explains a non-trivial,
  statistically supported fraction of ephys-feature variance.
- **H3 (residual individual structure):** after type is accounted for, **between-cell
  (individual) variance significantly exceeds within-cell (sweep/measurement) variance**,
  i.e. cells of the same family are reliably distinguishable beyond trial noise.

## 4. Methods (frozen)
### 4a. Held-out type prediction (GPU, torch)
- **Primary target — binary E/I:** Excitatory = IT+PT+CT (n=22); Inhibitory =
  Pvalb+Sst+Lamp5+Vip+Sncg (n=22). Balanced 22/22.
- **Secondary target — multi-family (restricted):** families with n>=4: IT(17),
  Pvalb(9), Sst(5), Lamp5(4) = 35 cells, 4 classes. **Flagged underpowered**
  (Sst/Lamp5 small); reported with per-class n.
- **Model:** logistic regression (torch, GPU) as primary; a small MLP as secondary
  robustness check.
- **CV:** **leave-one-cell-out** (= leave-one-mouse-out; cell-disjoint by construction).
  Multi-family uses stratified leave-one-out. Metric: **balanced accuracy** (+ AUROC for
  binary).
- **Leakage controls:** z-scoring fit on **train fold only**; 1 cell/mouse makes CV
  mouse-disjoint automatically.
- **Null:** **shuffled-type** — permute family labels across cells, re-run the *entire*
  CV pipeline; 1000 permutations on GPU. Report observed metric vs null distribution
  (empirical p, 95th percentile).

### 4b. Variance partition (type vs residual/individual)
- Per feature: one-way variance decomposition with family as factor →
  **eta-squared (η²) = fraction of feature variance between families**; residual
  (1-η²) = within-family = individual + subtype + noise.
- Aggregate: mean/median η² across the 14 features.
- **Bootstrap CIs:** resample **cells** (cluster bootstrap over cells/mice), 2000 reps.
- Families with n>=3 used; low-quality excluded.

### 4c. Residual individual structure — 3-level nested components (central question)
Using per-suprathreshold-sweep AP-shape features (replicated within cell):
nested variance components **family / cell-within-family / sweep-within-cell**.
- Operational definition of "residual individual structure EXISTS":
  the **cell-within-family** variance component is significantly larger than the
  **sweep-within-cell** (measurement/state) component — i.e. an intraclass-style ratio
  `ICC_cell = var(cell|family) / (var(cell|family) + var(sweep))` has a **cluster-bootstrap
  95% CI lower bound > 0.5**. This means same-family cells differ from one another beyond
  trial noise, after removing the family mean.

## 5. Decision rules (frozen)
- **H1 supported** iff held-out balanced accuracy > 95th percentile of shuffled null
  **and** > majority baseline (binary primary is the decisive test; multi-family is
  corroborating-but-underpowered).
- **H2 supported** iff bootstrap 95% CI lower bound of median η² > 0 with a reported
  magnitude (small/moderate/large by η²).
- **H3 supported** iff `ICC_cell` bootstrap 95% CI lower bound > 0.5 for at least the
  majority of AP-shape features.
- **UNDERPOWERED verdict** declared for any target where a needed class has n<5; the
  multi-family analysis is pre-flagged underpowered regardless.
- **Negative preserved:** if H1/H2 hold (type matters) but H3 fails (no residual
  individual structure beyond noise), that is reported as "type explains the feature-level
  signature; no evidence of residual individual structure at feature level" — not spun.
- **Independent review** flagged if a *consequential positive* on H3 (residual individual
  structure) survives all controls.

## 6. Pre-registered expectations (not outcomes)
Known biology predicts Pvalb fast-spiking (narrow AP) separates strongly → H1 binary E/I
is expected easy; the scientifically live questions are the **magnitude of η² (H2)** and
**whether H3 (residual individual structure) holds** after type is removed.

*Frozen at commit time. Scoring code (score.py) written and run only AFTER this commit.*
