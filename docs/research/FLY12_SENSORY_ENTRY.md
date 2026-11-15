# EXP-FLY12 — Sensory-entry vs command-output drive: a preregistered test of FLY11's drive-mis-specification hypothesis

**Date:** 2026-11-14 · **PRD:** v2.2 Program D (P0) · **Nature:** CONTROLLED, preregistered
discrimination test. · **Evidence:** *analysis / held-out **ANATOMICAL** prediction* (SEZ
membership held out from the model) — **not** a held-out biological **activity** prediction
against a recording (none is runnable; see §5). Nothing fit; negatives preserved.

> **Why this experiment.** FLY11 diagnosed the fly connectome→activity prediction failures
> (FLY08b ρ=−0.34, FLY09 ρ=−0.19, FLY10 gated) and attributed ~40% of the gap to **drive
> mis-specification**: the connectome was driven through **command OUTPUT** (descending neurons,
> DN) rather than anatomically-correct **sensory ENTRY** (sensory receptor neurons). That was a
> *decomposition* read off isolation controls. FLY12 **tests the claim directly**: does
> anatomically-correct sensory-entry drive provide *independently measurable, target-specific*
> predictive value that command-output drive, nulls, and a drive-blind baseline do **not**?

## 0. Pre-commitment (fixed BEFORE any scoring)

The drive sets, propagation model, held-out ground truth, and primary metric are all in
[`experiments/EXP-FLY12/drive_metric_spec.json`](../../experiments/EXP-FLY12/drive_metric_spec.json),
committed before scoring. The only swept quantities (propagation β, K) are a documented
sensitivity, **never selected by the target**. The held-out SEZ ground truth is **never** used to
choose a drive, model, or parameter.

- **Held-out ground truth:** SEZ neuron membership — `external/shiu/sez_neurons.pickle`, the Shiu
  connectome-paper's anatomical SEZ cell-type definition (106 cell types → **369** unique neurons
  in the 127,400-neuron model; population base rate **0.29%**). The model sees **only** synaptic
  edges + the identity of the driven neurons; it **never** sees SEZ labels. The SEZ is the primary
  gustatory (taste) processing centre, so a **taste** sensory-entry drive should produce
  SEZ-enriched activation and an **olfactory** drive (ORNs → antennal lobe, not SEZ) should not.
- **Propagation model:** bounded **rectified-linear connectivity propagation** on the real signed
  Shiu weight matrix `M[post,pre] = Excitatory×Connectivity`:
  `a₀ = drive indicator; a_{k+1} = relu(M·a_k)` max-normalized; `activation = Σ_{k=1..K} βᵏ a_k`,
  fixed **β=0.5, K=3**. A cheap, faithful stand-in for feedforward excitatory propagation that lets
  us afford thousands of scrambled-graph nulls the full Brian2 LIF cannot. **Validated** against
  the committed LIF (§1).
- **Primary metric:** **SEZ log2-enrichment** = `log2( activation-weighted SEZ fraction / 0.0029 )`.
  **Secondary:** activation-weighted mean normalized DV (EXP-FLY07 frame; higher = ventral = SEZ).
- **Decision rule (pre-committed):** sensory-entry drive provides measurable value iff it (i) beats
  the scrambled-connectivity-null CI, (ii) beats the drive-blind degree baseline, and (iii) the
  gustatory-vs-olfactory cross-condition dissociation has disjoint bootstrap CIs. A NEGATIVE is
  acceptable and preserved.

## 1. Validation — the surrogate reproduces the committed LIF

| sugar sensory-entry (21 GRNs) | SEZ log2-enrichment |
|---|---|
| committed **Brian2 LIF** (EXP-FLY02 sugarR activation, 394 neurons) | **+5.30** |
| **propagation surrogate** (same 21 GRNs) | **+5.54** |

The cheap surrogate lands within 0.25 log2 of the full LIF: it is a credible stand-in for the
graph-scrambled nulls. (The LIF-anchored sugar value, +5.30, is itself an arm below.)

## 2. Five-arm result (taste condition, target = held-out SEZ)

| arm | drive | SEZ log2-enrichment | act-mean DV |
|---|---|---|---|
| **(a) sensory-entry** | gustatory receptor neurons (n=391) | **+5.29** | 0.73 |
| (a) sensory-entry | 21 published sugar GRNs | **+5.54** | 0.85 |
| (a) sensory-entry | committed **LIF** sugar activation | **+5.30** | — |
| **(b) command-output** | descending neurons (DN, surrogate) | +3.85 | 0.65 |
| (b) command-output | committed **LIF** DN activation (10,852 active) | +2.12 | — |
| (b) downstream-of-GRN injection (§6.1 convenience) | GRNs' direct postsyn partners | +4.45 | 0.63 |
| **(c) scrambled-connectivity null** | gustatory, edge-permuted graph (n=150) | +0.58 (CI [0.21, 1.01]) | — |
| **(d) degree-preserving null** | SEZ labels permuted in degree deciles (n=2000) | +1.34 (CI [−0.08, 2.70]) | — |
| **(e) statistical baseline** | drive-blind weighted in-degree | +1.37 | — |

**Reading:** sensory-entry (+5.29) **beats** the scrambled-connectivity null (CI top +1.01) by
~4.3 log2 (~20×), **beats** the drive-blind degree baseline (+1.37) by ~3.9 log2, and **beats**
the command-output config (DN +3.85 surrogate / +2.12 LIF) and even the downstream-of-GRN
convenience injection (+4.45). The real connectome topology routes taste drive to SEZ far more
than any of these.

## 3. Cross-condition specificity — the decisive, hub-artifact-free contrast

Same model, same metric, **different sensory entry** (bootstrap over drive subsets):

| sensory channel | anatomical target | SEZ log2-enrichment (boot mean, CI95) |
|---|---|---|
| **gustatory** (taste) | SEZ | **+5.28** [5.09, 5.42] |
| **olfactory** (ORNs) | antennal lobe (**not** SEZ) | **−0.62** [−0.66, −0.58] |
| mechanosensory | — | +3.89 |

**Dissociation gustatory − olfactory = +5.90 log2, CIs disjoint.** Because both channels share the
*same* propagation model and the *same* degree baseline, this dissociation **cannot** be a
hub-density artifact: it is the connectome routing *taste* drive **into** the SEZ and *odor* drive
**away from** it (olfactory is SEZ-*depleted*). This is the strongest evidence that the connectome
carries **real, stimulus-channel-specific sensory-entry structure**.

## 4. Robustness

Across the full β∈{0.3,0.5,0.7} × K∈{2,3,4} sweep (never selected by target): gustatory stays
**+4.96…+5.49**, olfactory stays **negative** (−0.46…−1.05), DN stays **+3.30…+4.27**. The ordering
sensory-entry ≫ command-output ≫ scrambled/baseline, and the gustatory/olfactory sign split, are
invariant.

## 5. Verdict, and exactly what it does / does not establish

**POSITIVE at the held-out ANATOMICAL level.** Anatomically-correct sensory-entry drive yields
target-specific, stimulus-channel-specific predictive value beyond command-output drive, scrambled
and degree-preserving nulls, and a drive-blind baseline. This **directly supports FLY11's
drive-mis-specification hypothesis**: *which door you drive* materially changes where connectome
propagation lands, and the sensory-entry door is the anatomically correct one — command output is
measurably worse and lacks stimulus specificity.

**What it establishes:** the connectome, driven through the correct sensory entry, carries real
anatomical routing information (taste→SEZ, odor→not-SEZ) that is destroyed by scrambling topology
and not explained by node degree. The FLY11 claim "the model was driven through the wrong door" is
now a measured, preregistered effect, not only a decomposition.

**What it does NOT establish (honest limitations, preserved):**
1. **This is held-out ANATOMY, not held-out ACTIVITY.** The target is SEZ *membership*, not a real
   taste-evoked calcium recording. Per **EXP-FLY08c**, no publicly streamable fly sensory-evoked
   whole-brain calcium with usable stimulus timing exists, so a taste/odor *evoked-activity*
   prediction is not runnable on public data. FLY12 therefore raises the drive-specification
   evidence from *diagnostic decomposition* (FLY11) to *preregistered held-out anatomical
   prediction* — but not to a held-out biological activity prediction. The sugar→SEZ case remains a
   **localization/reproduction** anchor, now made quantitative and discriminative.
2. **Command-output (DN) is not a null here** (+3.85 surrogate / +2.12 LIF): many descending and
   SEZ somata overlap and the SEZ is mildly hub-dense (degree baseline +1.37). The *discriminating*
   evidence is the sensory-entry **margin over the degree baseline** and the **cross-condition
   dissociation** (shared baseline), not the raw enrichment alone.
3. The propagation surrogate (validated vs the LIF) is a linear feedforward stand-in, not the full
   nonlinear LIF; it is used only to afford the graph-scramble nulls.
4. Connectome-**internal** anatomy, single individual, R2-era caveats. Nothing fit; β/K swept, never
   selected.

**Next concrete step (unchanged from FLY11 §5, now with a sharper drive mandate):** a *stimulus-
locked* whole-brain or ROI-segmented GCaMP recording with logged taste/odor onsets and detectable
evoked SNR would convert this held-out-anatomy positive into a held-out-activity prediction — with
the drive **pre-specified** as the sensory-entry receptor neurons (gustatory for taste, ORNs for
odor), never command outputs. Data availability (EXP-FLY08c) remains the binding external gap.

## Reproduce
```bash
.venv/bin/python experiments/EXP-FLY12/run_sensory_entry_test.py
# -> experiments/EXP-FLY12/results.json
# spec: experiments/EXP-FLY12/drive_metric_spec.json
# inputs (all local): external/shiu/{2023_03_23_completeness_630_final.csv,
#   2023_03_23_connectivity_630_final.parquet, sez_neurons.pickle},
#   results/fly/{sugarR_bounded_n2,locomotor_DN_only_r150_n2}.parquet,
#   FlyWire annotations (data/raw/flywire/, gitignored)
```
