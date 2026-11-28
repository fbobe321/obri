# Synapse Generalization & EXP-VF01 — Does Chemistry Improve Fidelity?

**Date:** 2026-11-07 · **PRD:** v1.3 (Workstream A3 + cross-track EXP-VF01)
**Data:** Allen Synaptic Physiology, human TCx/MTG; `data/raw/aisynphys/measured_dynamics.json` (20 synapses, 50 Hz)
**Evidence level:** `biological_recording` (measured human STP); models fit/evaluated on it.

> Central Project V question (PRD v1.3 §3): do receptor/release/plasticity
> mechanisms improve prediction of real biological neural behaviour under
> conditions NOT used for fitting? Success is not predetermined; negatives count.

## Model ladder (controlled parameter budget)

| Model | Chemistry | STP params |
|---|---|---|
| M0 `fixed` | electrical-only synapse (no release dynamics) | 0 |
| M1 `single_tm` | dynamic Ca-dependent release (Tsodyks-Markram) | 3 |
| M2 `two_pool` | + second recovery timescale | 5 |

(`projectv/synapses/stp_models.py`; experiment `experiments/biological_neuron/exp_vf01_electrical_vs_electrochemical.py`.)

## Results

**A. Within-synapse held-out:** fit {PPR, induction}, predict held-out {250 ms recovery}.

| Model | median recovery error |
|---|---|
| M0 fixed | **0.083** |
| M1 single-TM | 0.086 |
| M2 two-pool | 0.115 |

**B. Cross-synapse generalization:** one shared population parameter set fit on a
train half, predict the held-out half's {PPR, induction, recovery}.

| Model | PPR err | induction err | recovery err | overall |
|---|---|---|---|---|
| M0 fixed | 0.275 | 0.286 | 0.086 | 0.164 |
| M1 single-TM | **0.195** | 0.315 | 0.086 | **0.159** |
| M2 two-pool | 0.196 | 0.314 | **0.074** | 0.160 |

## Interpretation (honest, mixed)

1. **Chemistry's clearest win is cross-synapse PPR:** a dynamic-release model
   predicts an unseen synapse's paired-pulse ratio ~29% better than the
   no-plasticity baseline (0.275 → 0.195). This is real evidence that release
   dynamics capture a generalizable feature of human synapses.
2. **But the benefit is modest and mixed.** Shared TM parameters *over-predict*
   steady-state induction (0.286 → 0.315, worse), and within-synapse recovery is
   **not** improved — by 250 ms most synapses have largely recovered, so the
   "no change" baseline is competitive. Overall cross-synapse improvement is
   marginal (0.164 → 0.159).
3. **Added mechanism does not help.** The 5-parameter two-pool model gives no
   overall gain over single-TM (consistent with EXP-VF02b) — complexity is not
   justified on this data.
4. **The data cannot decisively distinguish the models.** Single frequency
   (50 Hz), N = 20, and large synapse-to-synapse variability (release U ranges
   ~0.4–0.95) dominate the errors. A shared population parameter set is a weak
   predictor regardless of chemistry.

**Bottom line:** on the available human data, modeling neurochemistry improves
real-behaviour prediction **only modestly and only for some metrics (PPR)**; it
is not a decisive win, and more mechanism does not help. This is an honest,
controlled "partial yes" — not the foregone "chemistry obviously helps."

## EXP-VF01b — the DECISIVE multi-frequency test (2026-11-07)

A re-extraction of the aisynphys small DB found its *measured dynamics* table
holds short-term depression at **multiple frequencies** (10/20/25/50 Hz) — the
earlier "50 Hz only" was true only of the model table. **162 human synapses**
have induction at ≥2 frequencies, enabling the definitive test.

Model ladder, two protocols (`experiments/biological_neuron/exp_vf01b_multifreq_heldout.py`):

| | fixed (0) | single-TM (3) | two-pool (5) |
|---|---|---|---|
| **[A] fit 50 Hz → predict held-out frequency** (median induction err) | 0.225 | 0.368 | 0.360 |
| **[B] joint fit across all frequencies** (median residual) | 0.306 | **0.027** | 0.022 |

Measured human depression is strongly frequency-dependent (median induction:
10 Hz ≈ 0, 20 Hz −0.08, 50 Hz −0.27, 100 Hz −0.39).

**Findings — stated at the correct strength (claim corrected 2026-11-07):**
1. **[B] is goodness-of-FIT, not held-out prediction.** The ~10× figure (0.027
   vs 0.306) is a **joint-fit residual**: with chemistry, one parameter set can
   *reproduce* a synapse's measured frequency-response much better than a
   fixed-response model can. This shows the TM model has the right functional
   form to *describe* the data — it does **not** by itself establish that
   chemical modelling *predicts unseen conditions* ~10× better. (Flagged by the
   project lead; the earlier headline overstated this.)
2. **[A] held-out prediction currently FAVORS the simpler model.** Fit at 50 Hz,
   predicting a held-out frequency, single-TM (0.368) is *worse* than the
   trivial fixed baseline (0.225): a single stimulation condition under-
   constrains the model, which then extrapolates poorly (a facilitating-at-50 Hz
   synapse fit in isolation predicts implausibly strong low-frequency
   facilitation). **A faithful synapse cannot be inferred from one condition.**
3. **Added mechanism barely helps:** two-pool's joint residual (0.022) is only
   marginally below single-TM (0.027) and gives no held-out benefit — the extra
   timescale is not justified (consistent with EXP-VF02b).

**Honest bottom line:** chemistry clearly *describes* real human frequency-
dependent depression well; whether it *predicts* unseen conditions better than
a simpler model is **not yet established** and currently depends on how much
data constrains the fit. The decisive test is EXP-VF01c below.

**Reconstruction implication (direct):** faithful synapse reconstruction
requires **multiple stimulation conditions per synapse**; the model class
(single-timescale TM) is adequate, but the *measurement protocol* is the binding
constraint. Mouse (n=844, cross-species) shows the same pattern.

### EXP-VF01c — how much data identifies a faithful synapse? (held-out)

The decisive held-out test the lead asked for: fit on **k** stimulation
conditions, predict a **held-out** condition, sweeping k = 1, 2, 3
(`experiments/biological_neuron/exp_vf01c_data_sufficiency.py`, 171 human synapses).

| k (train conditions) | fixed | single-TM | two-pool | single-TM beats fixed |
|---|---|---|---|---|
| 1 | 0.250 | 0.312 | 0.284 | 45% |
| 2 | 0.233 | 0.267 | 0.278 | 45% |
| 3 | 0.156 | 0.309 | 0.364 | 33% |

**Result (honest negative):** chemical modelling does **not** overtake the
trivial fixed baseline on held-out prediction at *any* k — more observation
conditions did **not** make the chemical model a better predictor of an unseen
frequency. So, with the available data, we have **not** established that chemical
modelling predicts unseen biological conditions better than a simpler model.

**Why — a measurement-precision limit, not just model class.** Per-synapse
induction is measured with median **SEM 0.145** from only **~5 trials per
condition** — that is ~63% of the median signal (|induction| 0.259) and
comparable to the ~0.1 gaps between models' held-out errors. The irreducible
per-synapse noise floor is large enough that **no model can demonstrate superior
held-out prediction on this data**; the fixed baseline wins partly by not
overfitting noise.

**Implication for reconstruction / uploading (the key takeaway):** identifying a
biologically faithful synapse requires **both** (i) multiple stimulation
conditions **and** (ii) enough trials/precision per condition to beat
measurement noise — ~5 trials of summary statistics is insufficient. The binding
constraint here is **measurement precision per synapse**, which the small DB's
aggregate stats do not provide. Decisive progress needs per-pulse single-trial
data (medium/full aisynphys DB) or a higher-trial dataset, so the model can be
constrained below the noise floor. This directly maps to the uploading question:
*which synaptic states can be identified at all depends on how precisely, and
under how many conditions, each synapse is observed.*

## Prior Workstream-A note (superseded by the multi-frequency finding above)

The earlier belief that the small DB was 50 Hz-only bounded EXP-VF01 to
single-frequency metrics; the expanded extraction removed that limit. Raw
single-trial per-pulse traces still require the medium (~10 GB) or full
(~249 GB) DB and were not downloaded.

Receptor-aware models (M3) could not be tested: amplitude-ratio STP metrics do
not isolate receptor identity; distinguishing them needs isolated voltage-clamp
currents (not in this DB).

## Reproduce
```bash
.venv/bin/python experiments/biological_neuron/exp_vf01_electrical_vs_electrochemical.py
```
