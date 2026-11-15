# Human Cortical Reconstruction track — data inventory & plan (v2.0 supplement)

**Date:** 2026-11-12 · **PRD:** v2.0 supplemental (P1, parallel to the fly program) ·
**Principle:** fly = complete connectome-constrained *systems*; human = biological *fidelity*
of neurons/synapses/small circuits. Inspect before downloading (§15.1). Keep fly & human
parameterizations **separate**; assume **no** cross-species transfer.

## 1. Structural — H01 (Harvard–Google, human temporal cortex, 1 mm³)
- ~16,000 neurons, ~150M synapses; **raw EM ≈ 1.4 PB** (bucket `h01-release`, `data/.../4nm_raw`
  sharded) — **never bulk-download**.
- **Accessible bounded subsets:** `h01-scripts-supplementary-files/.../20200916c3_skeletons_6class_plus_myelin/*.zip`
  = per-neuron **skeletons (morphology), 6 cell classes + myelin**, ~100–400 MB each (thousands;
  pick a few). These constrain **morphology / cell-class**, not the synapse graph.
- **Connectivity graph** (synapse table, degree, density) is served via **BigQuery** (`goog...`
  public tables) and Neuroglancer precomputed — needs GCP tooling/auth; a published
  connectivity CSV subset is the target for a "small manageable circuit." Access path recorded;
  acquisition deferred until a concrete experiment needs it.
- **BigBrain** atlas = complementary anatomy only (no synapse-level connectivity) — noted.

## 2. Functional — human recordings
| dataset | content | size | status |
|---|---|---|---|
| **DANDI 000023** Patch-seq human cortex | human neuron **electrophysiology** (traces) | 12.4 GB | **LOCAL** (`data/raw/dandi_000023`); used by EXP-N01/N02, EXP-D05 |
| **DANDI 001336** organoid shell-MEA | human organoid **MEA ephys + electrical stimulation dose-response** | 34.5 GB total, **~0.11 GB/file** | **priority NEW, directly acquirable**: 32 NWB; e.g. sub-BO2 W1Stim at 40/50/60 µA (233 µs); `acquisition/ES/data` (2.35M samples × 3 ch) + `ES_STIM`. Streamed-inspected (3 requests). |
| DANDI 001603 | human/mouse/rat organoid firing sequences | 322 GB | inventory only |
| Allen aisynphys (human MTG) | human **synaptic physiology** (STP) | local subset | used by EXP-VF02 (14/14 PPRs reproduced) |

## 3. What OBRI already has (the electrical criterion is substantially met)
- **EXP-N01/N02** (`experiments/biological_neuron/exp_n01_n02.py`): LIF/AdEx/HH ladder fit to a
  **real human neuron** (DANDI 000023), **held-out** voltage prediction — AdEx best (6 params,
  held-out RMSE ≈ 6.3 mV); spike *timing* remains hard for all simple models.
- **EXP-VF02**: digital chemical synapse reproduces **14/14 measured human PPRs** (Allen MTG).
- **NI04**: intracellular Ca/SK identifiability (τ_Ca needs optical calcium).
So "a synthetic human-neuron model predicts independent human electrical recordings, and which
mechanisms improve prediction" is **already demonstrated** for single-neuron ephys. The *new*
value of this directive is: (a) **H01 structural** constraints, (b) **human organoid
calcium/MEA** functional data, (c) **benchmark integration**, (d) **paired structure+function**.

## 4. Plan (P1, parallel; bounded)
1. **Benchmark family `OBRI-RC-HUMAN-NEURON`** wrapping EXP-N01/N02 (electrical) + EXP-VF02
   (synaptic) as scored tasks — fastest concrete integration (reuses existing results).
2. **DANDI 001336 bounded acquisition** via the fly streaming loader pattern (`HTTPRangeFile`)
   — inventory organoid MEA channels/rate, then a bounded slice; human organoid = a *functional*
   complement with calcium/MEA activity + plasticity/neuromodulation.
3. **H01 morphology subset** (a few skeleton zips) → cell-class / morphology priors for the
   neuron ladder (N4 compartmental). Synapse-graph (BigQuery) deferred.
4. **Paired structure+function** actively sought (same organoid/culture with both) — **high
   priority** when found (the only route toward human internal-mechanism validation).

## 5. Honest limits
H01 (structure) and the functional recordings are **different specimens** → population-level
constraints, not same-circuit validation (mirrors the fly R-grade problem). No single-neuron
human structure↔function correspondence is available yet. Do not award mechanistic-reconstruction
credit where the biological connections are unknown (PRD §5).
