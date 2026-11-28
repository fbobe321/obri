# EXP-CHKPT-REAL — OBRI checkpoint framework on a REAL-DATA model (the capstone)

**Date:** 2026-11-17 · **Project:** OBRI Biological Checkpoint Project — the real-data capstone ·
**Agent:** OBRI Agent (modeling) · **Evidence class:** `checkpoint_sufficiency_for_a_model /
held_out_biological_prediction` (**SAME-SESSION**). · **Runtime:** 8.6 s · deterministic (seed=0).
**Data:** DANDI **000021** (Allen Visual Coding Neuropixels), session `sub-699733573_ses-715093703`,
**CC-BY-4.0**, bounded NWB S3 range reads — **NO bulk download**, **no serialized model blob committed**.
**Artifacts:** `experiments/EXP-CHKPT-REAL/exp_chkpt_real.py`, `.../result_chkpt_real.json`,
`tests/test_chkpt_real.py` (11/11 pass, offline).

## Question
Can OBRI's checkpoint framework serialize/reload a **REAL-DATA** model with an **identifiable** latent
state and a **known REQUIRED-CALIBRATION**, and what does such a checkpoint actually contain versus what
stays **unidentifiable**? Built on the *validated* overnight results — the **ALLEN01** incomplete-
population reconstruction and the **IBL01** decoder — **not** synthetic.

The model under test is the **frozen, read-only ALLEN01 ridge population decoder**: it predicts a withheld
biological neuron's spike counts from an **incomplete** co-recorded population on **held-out stimuli**.
EXP-CHKPT-REAL reuses the ALLEN01 streaming + estimator helpers and its committed result **unchanged**,
and asks the checkpoint questions the synthetic CHKPT01–04 line answered in silico — now on real recordings.

## HONESTY (load-bearing, hard)
A fitted model's parameters are **ALGORITHM-learned decoding/reconstruction weights, NOT biological
synaptic parameters.** We do **not** infer synaptic weights. A successful decoder/reconstruction
checkpoint is **NOT** a reconstructed biological brain. Evidence ceiling = `held_out_biological_
prediction` / checkpoint-**sufficiency for a MODEL**; **not** causal, **not** individual-memory-state,
**not** mind-upload. **Latent dims ≠ neurons; decoder ≠ individual state.** **SAME-SESSION only**
(one session/subject in ALLEN01); cross-session is **DATA-BLOCKED**, not claimed.

## Results

### 1. Serialize / reload — BIT-EXACT, no refit
The compact ridge checkpoint {weights `w,b` · z-score `mu,sd` · `alpha` · predictor/target unit IDs} was
serialized to an in-memory blob (**3,036 bytes**), reloaded in a fresh namespace, and evaluated on the
held-out-**stimulus** test set with **NO refit**. `live R² = frozen R² = 0.244972023` (match < 1e-12),
and this **equals the committed ALLEN01 frozen reload** (match < 1e-6). Target-∉-predictors is asserted on
reload. The checkpoint round-trips a real-data model exactly. (Blob **not committed**.)

### 2. Parameter / latent IDENTIFIABILITY (the key new test)
Refit across **24 bootstrap resamples of the training presentations** (common held-out test). Metrics are
medians across the 12 target units / the observed population.

| object | stability metric | value | identifiable? |
|---|---|---|---|
| **held-out decode FUNCTION** | prediction stability (pairwise corr of test predictions) | **0.966** | **YES — identifiable** |
| individual **ridge weights** | weight stability (pairwise corr of `w`) | **0.927** | substantially, but **< the function** |
| **PCA latent SUBSPACE** (k=10) | subspace overlap (mean cos² principal angles) | **0.920** | **YES — identifiable** |
| individual **PCA axes** | axis-match stability (best \|corr\| per axis) | **0.857** | **only up to ROTATION** |
| predictor collinearity | effective rank / predictor count | **35.8 / 54** | ~18 collinear dims |

**Verdict (nuanced, honest).** The checkpoint's **I/O function** and its **latent subspace** are
**identifiable** — stable across refits. The **individual parameters are identifiable only up to a
transformation**: the individual ridge weights are *less* identifiable than the prediction function
(**collinearity trade-off** — effective predictor rank 36 < 54 means several weights can trade off while
holding the prediction fixed), and the individual PCA axes are identifiable only up to **rotation within
the identifiable subspace** (axis-match 0.857 < subspace overlap 0.920). The residual non-identifiability
is modest for the ridge weights under regularization but unambiguous for the latent axes.

This is exactly the **BWSI NI04 / HUM10 identifiability discipline**: *non-identifiable components need not
be checkpointed canonically; identifiable ones must.* Here that means: **checkpoint the identifiable
decode function + the identifiable latent subspace + the measured calibration**; do **not** reify the
individual weights/axes as canonical — and emphatically not as biological quantities.

### 3. REQUIRED-CALIBRATION curve (fidelity vs amount of calibration DATA)
How much measurement pins the checkpoint to a target fidelity? Fidelity (held-out-stimulus median R²) vs
the number of **training presentations** used to fit the checkpoint (the data axis **complementary** to
ALLEN01's observed-unit axis):

| n calibration presentations | median test R² | fraction of full fidelity |
|---|---|---|
| 50 | 0.011 | 0.06 |
| 100 | 0.025 | 0.13 |
| 200 | 0.087 | 0.46 |
| 400 | 0.138 | 0.72 |
| 800 | 0.158 | 0.83 |
| 1600 | 0.179 | **0.94** |
| 4700 (all) | 0.190 | 1.00 |

**≈1,600 measured presentations pin the checkpoint to 90 % of full fidelity.** The checkpoint carries a
**known, non-free REQUIRED-CALIBRATION**: without enough measured data the weights/calibration are
under-determined and fidelity collapses.

### 4. Predictive fidelity under INCOMPLETE observation (degradation curve)
Fidelity (recovery = R²/ceiling) vs the observed fraction of the co-recorded population:

| observed fraction | missing fraction | mean recovery |
|---|---|---|
| 0.25 | 0.75 | 0.480 |
| 0.50 | 0.50 | 0.696 |
| 0.75 | 0.25 | 0.816 |
| 1.00 | 0.00 | 0.919 |

Monotone degradation as the population becomes less observed; the full-population point (**0.9188**)
**cross-checks the committed ALLEN01 recovery-vs-fraction curve exactly** (abs diff 0.0). This is the
checkpoint's incomplete-observation degradation curve.

### 5. Schema mapping — what a REAL-DATA checkpoint contains vs what is unidentifiable / data-blocked
Mapping the ALLEN01 ridge checkpoint onto the BWSI-08 candidate schema. **Every populated field is a
MODEL-checkpoint fact, NOT a measured biological-synapse fact.**

| BWSI-08 field | real-data analogue | status |
|---|---|---|
| reusable library (NPU/SPU/plasticity/neuromod) | — (linear decoder, no biophysics) | **UNPOPULATED / data_blocked** |
| connectivity | predictor+target **recording-channel ID map** | MEASURED (recording identity) — **NOT** synaptic wiring |
| functional_synaptic_parameters | ridge weights `w` | **INFERRED-by-algorithm, partially identifiable** (collinearity trade-off); **NOT** release×gain |
| learned_modifications | — (static decode, no learning) | **UNPOPULATED** — plasticity/memory-trace **data_blocked** |
| cell_operating_points | per-unit **z-score calibration** `mu,sd` | **MEASURED** — this is the REQUIRED-CALIBRATION the checkpoint carries |
| persistent_molecular_states | — | **UNPOPULATED / data_blocked** |
| relevant_dynamic_state | — (discarded) | **DISCARDED** (not needed; consistent with BWSI) |
| latent_state | PCA shared-latent **subspace** | **SUBSPACE identifiable; individual axes up to ROTATION**; dims **≠ neurons** |

**What a real-data checkpoint CONTAINS:** recording-channel identity (measured) · per-unit z-score
calibration (measured, calibration-dependent) · ridge decode weights (function identifiable; individual
weights up to a collinearity trade-off) · PCA latent subspace (identifiable span; axes rotation-ambiguous)
· regularization `alpha` (a modelling hyperparameter).

**What stays UNIDENTIFIABLE / DATA-BLOCKED:** individual ridge weights as *canonical* values · individual
PCA axes (rotation) · **any biological synaptic weight / the RELEASE factor** (never provided by a
decoder — BWSI `critical_measurement_gap` remains open) · learned_modifications / plasticity state (no
learning measured) · persistent molecular states · **cross-session identity** (one session).

## Evidence ceiling & the honest gap
`held_out_biological_prediction` / checkpoint-**sufficiency for a MODEL**, **SAME-SESSION only**. A
reconstructed **unit ≠ a recovered neuron/synapse**; **latent dims ≠ neurons**; a **decoder ≠ an
individual's state/memory**. **No synaptic-weight inference, no causal/perturbation validation, no
memory/identity/mind-upload claim.** The decoder's weights being (mostly) identifiable says nothing about
the identifiability of the *biological synapse* — a decoder never measures release probability or
functional synaptic weight; that whole axis is data-blocked.

## Preserved negatives
- Individual ridge weights are **not canonically identifiable** (collinearity trade-off, effective rank
  36/54) — they must **not** be read as biological synaptic weights.
- Individual PCA latent **axes are identifiable only up to rotation** (the subspace, not the axes, is the
  identifiable object).
- The **memory-trace / plasticity-state** fields are **UNPOPULATED** (ALLEN01 is a static same-session
  decode; no learning measured) — data_blocked.
- **Cross-session identity is DATA-BLOCKED** (one session) — the checkpoint is same-session only.
- The **biological synaptic weight / release factor is never provided** by a decoder checkpoint (BWSI
  `critical_measurement_gap` remains open).

## Reuse / provenance
FROZEN read-only: `experiments/EXP-ALLEN01/exp_allen01.py` (streaming + estimator helpers) and
`result_allen01.json` (committed frozen reload + recovery curve); the BWSI-08 schema
(`experiments/EXP-BWSI08/checkpoint_schema.json`). None modified. Data CC-BY-4.0, bounded streaming, no
bulk download, no large data or model blob committed.
