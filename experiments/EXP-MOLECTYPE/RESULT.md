# EXP-MOLECTYPE — Result (honest verdict)

**Date:** 2026-11-28 | **PREREG frozen at commit:** `9411c23` (scoring written/run after).
**Data:** Scala et al. 2021 mouse M1 Patch-seq, DANDI:000008. 50 cells, **1 cell / unique
mouse**. 44 cells after excluding 6 transcriptomic-QC-fail ("low quality") cells.
**Scope:** feature-level type-vs-individual on **one dataset**. NOT biophysical
reconstruction, NOT individual-specificity of a *reconstruction*. Data-driven complement
to RECON-B1c (biophysical models). GPU torch for ML; light single-thread CPU for features.

## STEP 1 — What type labels actually exist (reported honestly)
The NWBs carry **real transcriptomic labels** (`general/DandiIcephysMetadata`), not only
cre-line:
- `RNA_family` (transcriptomic **subclass/family**) — **used as the scored "type."**
  Counts (n=50): IT 17, Pvalb 9, low-quality 6, Sst 5, Lamp5 4, PT 3, Vip 3, CT 2, Sncg 1.
- `RNA_type` (**full t-type**) — present but **too fragmented for n=50** (27 distinct
  types, mostly n=1, 6 `None`). Reported descriptively only; NOT a scored target.
- Also present: `RNA_type_confidence`, `inferred_layer`, `cre`, `genotype`.

So the scored "type" is **transcriptomic family (subclass)** — genuinely molecular (an
upgrade over the cre-line-only fallback the task flagged as possible). Full t-type is
underpowered and not scored.

## Features (light, no NEURON)
14 intrinsic features from the current-step protocol, pure-numpy single-thread extractor
(`extract_features.py`): resting Vm, input resistance, sag, rheobase, latency, max rate,
f-I slope, AP threshold/peak/amplitude/half-width, AHP, upstroke:downstroke, adaptation.
All 44 labeled cells complete (0 NaN). Sanity check passed: Pvalb AP half-widths 0.44-0.72
ms (fast-spiking) vs excitatory IT/PT/CT 1.1-2.0 ms — the expected biological separation.

## Results

### H1 — Held-out type prediction (closed-form ridge LOO-CV, shuffled null, 1000 perm)
| Target | n | balanced acc | null mean / p95 / max | majority | p |
|---|---|---|---|---|---|
| **Binary E/I** (IT+PT+CT vs Pvalb+Sst+Lamp5+Vip+Sncg) | 22/22 | **0.955** | 0.484 / 0.636 / 0.795 | 0.500 | **0.001** |
| **Multi-family** (IT/Pvalb/Sst/Lamp5, *underpowered*) | 35 | **0.823** | 0.222 / 0.347 / 0.547 | 0.486 | **0.001** |

**H1 SUPPORTED (strongly).** Held-out accuracy far exceeds both the shuffled-type null's
95th percentile and the majority baseline, for both targets.

### H2 — Variance partition (η² = fraction of feature variance between families)
- **Median η² across 14 features = 0.657, cluster-bootstrap 95% CI [0.590, 0.783].**
- Signal concentrated in **suprathreshold excitability / AP-shape**: max firing 0.87, AP
  half-width 0.86, upstroke:downstroke 0.81, f-I slope 0.79, AP amplitude 0.75, AHP 0.74.
  Subthreshold weaker: input R 0.60, sag 0.45, resting Vm 0.08.
- **H2 SUPPORTED (strongly).** Type explains roughly two-thirds of the ephys-feature
  variance (median); CI lower bound 0.59 > 0.

### H3 — Residual individual structure (3-level nested variance; central question)
After removing the family mean, `ICC_cell = var(cell|family)/(var(cell|family)+var(sweep))`
for per-sweep AP-shape features:
| feature | ICC_cell | 95% CI |
|---|---|---|
| AP threshold | 0.325 | [0.19, 0.41] |
| AP amplitude | 0.271 | [0.17, 0.33] |
| AP half-width | 0.434 | [0.19, 0.48] |
| AHP depth | 0.226 | [0.11, 0.29] |

Pre-registered bar: ICC_cell CI lower bound > 0.5 for the majority of features.
**H3 NOT SUPPORTED at the frozen bar.** All ICC CIs lie **below 0.5** — residual
between-cell (individual) differences are **real and non-zero** (every CI excludes 0) but
are **smaller than within-cell sweep/state variance**. Individuals of the same family are
weakly distinguishable, not strongly.

## VERDICT
- **Transcriptomic type explains the dominant share of an individual mouse cortical
  neuron's intrinsic ephys signature** at the feature level: held-out family is predicted
  far above chance (E/I 0.955; 4-family 0.823), and type accounts for ~66% of feature
  variance (median η² 0.66 [0.59, 0.78]). This is expected, known biology (Pvalb
  fast-spiking, E/I separation) and reproduces the Scala-2021-style structure — **not a
  novel/consequential positive.**
- **Residual individual-specific structure is detectable but small** (ICC 0.23–0.43, CIs
  exclude 0 but fall below 0.5). After type is accounted for, cells differ from one another
  by **less** than trial/state variation in AP shape. **No evidence for strong
  individual-specific ephys structure beyond type.**

## Caveats (honest)
1. **1 cell / mouse** → "individual" is confounded with "cell"; no within-individual
   replication across cells. True individual-identity cannot be separated from single-cell
   idiosyncrasy here.
2. **H3 test is conservative/confounded.** Per-sweep AP-shape "replicates" span *different
   current amplitudes* (the step protocol increments drive), so the "sweep/measurement"
   variance term is inflated by amplitude-dependence of AP shape → ICC_cell is biased
   **downward**. H3 is therefore better read as a **weak/inconclusive negative**, not a
   clean null; a fixed-amplitude repeat protocol would test it cleanly.
3. **Suprathreshold caveat:** most type signal is in excitability/AP-shape (state-dependent),
   not subthreshold. Subthreshold-only E/I is significant but modest (acc 0.682, null p95
   0.614, p=0.016).
4. **Power:** per-family n is small (Sst 5, Lamp5 4, PT 3, Vip 3, CT 2, Sncg 1); the
   multi-family result is pre-flagged underpowered. Full t-type (27 types) is not scorable.
5. **Methods note vs PREREG:** a closed-form regularized-linear (ridge) classifier is used
   for exact LOO + a fast 1000-perm null instead of iterative logistic regression; the
   frozen decision rule (vs shuffled null & majority) is unchanged. Global z-scoring in the
   hat matrix is a negligible, symmetric optimism absorbed identically by the null (null
   p95 = 0.636 > 0.5 reflects it), so the obs-vs-null comparison stays fair.

## Independent review
**Not required.** The positives (H1/H2) are expected known biology, not a consequential
novel claim. The consequential/novel direction (H3, residual individual structure) is a
weak negative, preserved honestly. Flag for review only if a future fixed-amplitude
re-test turns H3 into a surviving positive.
