# FISH01 — Fish1.5 same-animal structure→function: registration gate, Gate-4 reproduction, (gate-blocked) held-out-response prediction

**Date:** 2026-11-18 · **PRD:** PRD_CAUSAL_TWIN Flagship B · **Experiment:** EXP-FISH01 ·
**Agent:** OBRI Agent (modeling) · **Artifacts:** `experiments/EXP-FISH01/exp_fish01.py`,
`experiments/EXP-FISH01/result_fish01.json`, `tests/test_fish01.py`,
`data-manifests/fish15_zenodo19231045.yaml`.
**Method:** bounded HTTP range-reads of OPEN Zenodo 19231045 + the GitHub identity table.
**No bulk download of any file; no CAVE/auth volume; no large data committed.**

> **Independent review (`d9d2a70`): STOP STANDS, exploratory NEGATIVE STANDS as labeled (`claim_accepted=False`); no BLOCKER/MAJOR; 4 MINOR clarifications applied below.** The reviewer re-ran the experiment's own gate/counts/Gate-4/prediction on the cache and **reproduced every committed number to full precision** (gate residual 5.328 µm, ratio 0.818, unambiguous 0.40, 8/10 nearest, gate False; Gate-4 709 edges/990 synapses; prediction real r=0.025427, p(null≥real)=0.35667, no self-loops), and confirmed 8/8 tests. Clarifications: (1) the n=10 gate subsample is the **10 lowest functional_ids** — a deterministic ascending prefix, blind to residual (not cherry-picked), though not spatially random; (2) the pass rule `(n≥20) AND (frac_unambiguous≥0.6)` **fails on both arms independently** (n=10<20; 0.40<0.6); (3) the Umeyama-similarity residual is an **upper bound** (crude surrogate for the nonlinear ANTs warp) → pessimistic, can only withhold a claim, never manufacture one; (4) the **weight-shuffle null median (0.028) exceeds real (0.025)**, which strengthens the negative.

## Question (and the honest held-out axis)
Does REAL same-animal proofread **connectivity** improve prediction of **WITHHELD biological
RESPONSES** in the bounded 301-neuron hindbrain evidence-accumulation circuit, beyond strong
non-connectomic baselines? Fish1.5 is **OBSERVATIONAL** — the held-out axis is **responses /
stimuli / neurons**, **NOT** held-out causal interventions (contrast Flagship A, C. elegans
optogenetics). No targeted single-neuron perturbation exists here; this is **not** causal validation.

## Headline
**The hard registration-reliability gate does NOT pass → the single-cell structure→function claim
is UNDER-IDENTIFIED under the bounded independent check → the prediction test is reported as
EXPLORATORY/gate-blocked, not an accepted claim.** Gate-4 connectivity (registration-independent)
reproduces the published motif. The exploratory prediction test returns a **preserved negative**
(real connectivity does not beat the class-matched/null baselines), but it is underpowered and
should not be over-read in either direction.

## STEP 0 — Registration-reliability gate (HARD, done first) — **BORDERLINE / UNDER-IDENTIFIED**
What the open artifacts give: per functionally-imaged proofread neuron, the authors assign a
`functional_id` (its matched functional ROI). The gate asks whether that functional-ROI→EM-soma
assignment is **reliably unambiguous** at the real inter-soma packing.

- **Frame mismatch discovered (and handled honestly).** `unit_centroid_ants_registered` (functional
  h5) and the EM "mapped" SWC soma node live in **different coordinate frames** (functional-reg
  x[256,434] y[590,688] z[63,69] vs EM-soma x[119,250] y[160,354] z[1,120]); a raw cross-frame
  distance is meaningless (~400 µm). Exact reconciliation needs the OPEN `ANTs_dfield_inverse.nii.gz`
  (1.75 GB nonlinear warp) — **beyond the bounded budget**. A 7-parameter global **similarity** fit
  (Umeyama) on the matched pairs collapses residuals from ~400 µm to **median 5.33 µm (scale 0.836)**,
  which (a) **confirms** the `functional_id`→`neuron_<N>` h5 mapping is correct and (b) confirms both
  artifacts are the **same brain** related by ~similarity. The similarity is a **crude surrogate** for
  the authors' nonlinear ANTs warp (and was fit on the same points → mild downward bias).
- **Gate numbers (n = 10 matched centroids — bounded subsample; see Limitations):**
  | metric | value |
  |---|---|
  | aligned functional-ROI→EM-soma residual (median) | **5.33 µm** (IQR 4.1–6.1, max 9.55) |
  | inter-soma nearest-neighbour spacing (301 somata, median) | **6.51 µm** (IQR 4.6–9.5) |
  | residual / spacing | **0.82** |
  | author-assigned soma IS the spatially-nearest | 8/10 |
  | **unambiguous (nearest AND residual < ½·next-soma distance)** | **4/10 = 0.40** |
- **Verdict.** The estimated single-cell registration error (~5 µm) is **comparable to the inter-soma
  spacing (~6.5 µm)**. By a strict clear-margin criterion only **40%** of matches are unambiguous (and
  2/10 the author-assigned soma is not even the spatially nearest under the surrogate alignment). This
  does **not** meet the directive's "solid majority unambiguously matched" bar → single-cell
  structure→function is **under-identified** under the bounded independent check → **STOP the validated
  claim**; run the prediction test only as a clearly-labeled exploratory sensitivity.
- **This is NOT a claim that the authors' matches are wrong.** It is that they are **not independently
  verifiable-as-unambiguous within the bounded budget**. The authors likely used morphology + manual
  curation beyond nearest-soma, and the full nonlinear ANTs warp would shrink the residual.

## STEP 1a — Gate-4 reproduction (registration-independent) — **REPRODUCED qualitatively**
Directed pre→post connectivity among the 301 proofread neurons (partner `root_id` → cell → class),
from the SWC-header presynapse lists. 709 directed in-circuit edges, 990 synapses.

- class×class synapse-count matrix (rows=pre, cols=post; classes = motion_integrator,
  slow_motion_integrator, motion_onset, off-response): `[[79,16,44,3],[7,1,4,0],[32,5,6,0],[3,0,0,0]]`.
- **Recurrent excitation** among motion integrators: MI→MI excitatory = **21 synapses**.
- Motion integrators receive **more inhibition than excitation** (inh **152** vs exc **48**).
- Inhibition is predominantly **contralateral / interhemispheric** (**410** contra vs **106** ipsi).

→ qualitatively matches the published circuit: recurrent excitation + interhemispheric/ipsilateral
inhibition among motion integrators. (Evidence class = data-characterization reproduction; not a
structure→function claim.)

## STEP 1b — Held-out-RESPONSE prediction test — **EXPLORATORY (gate-blocked); preserved NEGATIVE**
Design (leave-one-neuron-out): predict a held-out imaged neuron's 4-stimulus dF/F amplitude vector
(mean dF/F over the fixed 20–60 s window) as the **synapse-count-weighted average of its IMAGED
presynaptic partners'** amplitude vectors. Leakage safeguards: the held-out neuron's own response is
never used in its own prediction; the stimulus window is fixed a-priori (no fitting/normalization on
held-out data); no trained global parameters. 97 imaged; **70** have ≥1 imaged presynaptic input.

Metric = pooled Pearson r across (neuron × stimulus), bootstrap 95% CI over neurons.

| model | pooled r |
|---|---|
| **real same-animal connectivity** | **0.025** (95% CI −0.156 … 0.183) |
| population-average baseline | 0.011 |
| class-matched null (edges shuffled within class) | median −0.001 (95% −0.169 … 0.177) |
| weight-shuffle null | median 0.028 |

Real (0.025) is **inside** the class-matched null distribution (**35.7%** of nulls ≥ real) and barely
above population-average → **real connectivity does NOT exceed the baselines**. This is a **preserved
negative**, consistent with the registered falsification criterion.

**Why the negative is WEAK (do not over-read it):** the gate did not pass (identities only
borderline-verified); the imaged↔imaged subgraph is **sparse** (only 70/97 neurons have any imaged
input — most synaptic partners are **not** functionally imaged in the open data, so any connectome
signal carried by unimaged partners is **untestable** here); the predictor is a simple static linear
input-average (no E/I sign, no dynamics); **calcium ≠ spikes**; synapse size/count ≠ functional
weight; the response is a coarse 4-value vector. The test shows no advantage **at this bounded scale
with this simple model**, not that the connectome has no predictive value in principle.

## Identifiable vs hidden
- **Identifiable (open, bounded):** EM somata (301), proofread **predicted** synaptic partners +
  sizes, morphology SWC, cell classes / E-I / projection / hemisphere, per-neuron dF/F to 4 stimuli
  (97), and the `functional_id` assignment (author-provided).
- **Hidden / not reachable here:** exact functional↔EM registration error (needs the 1.75 GB ANTs
  warp or the authors' registered coordinates in compact form); responses of the (majority) synaptic
  partners that are **not** functionally imaged; the whole ~62,745-cell volume and live synapse
  queries (**CAVE-auth-gated**, not used); true synaptic weights and spikes.

## Evidence ceiling & honesty (hard)
Evidence ceiling = held-out biological prediction (same-animal structure→function) — **here NOT
reached (gate-blocked)**. This is **not** causal validation (observational, no perturbation), **not**
memory/identity recovery, **not** synaptic-weight recovery (synapses are PREDICTED; size ≠ functional
weight), **not** mind-upload; calcium ≠ spikes; a model fit ≠ recovered function. Same-animal is the
real strength; the **class-matched shuffle is the labeled generic comparison** — no generic connectome
is substituted as if real. The independent whole-brain EM (biorxiv 2025.06.12.659365) is a **different
fish** and is not collapsed with this specimen.

## Leakage safeguards (for independent review)
Held-out neuron excluded from its own prediction (no self-loops in the graph; verified in
`tests/test_fish01.py`); stimulus-window normalization fixed a-priori, not fit on held-out; no global
trained parameters; class-matched / weight-shuffle nulls at equal fitting budget; gate failure
**enforced** to block the claim (`claim_accepted == gate_passed`, tested).

## Limitations / what would change the verdict
1. **Centroid subsample (n = 10 of 97).** The ANTs-registered functional centroids are scattered
   4-float datasets across a 589 MB, ~15,017-group HDF5 whose per-group direct reads cost ~15–30 s
   each under a bounded block-cache; reading all 97 would be a de-facto bulk read and exceeds the
   <18-min bound. Full-sample residuals + applying the real ANTs warp (instead of the similarity
   surrogate) would sharpen the gate.
2. **Sparse imaged subgraph** limits the prediction test's power; scaling functional coverage (or
   CAVE-auth whole-volume partners) is the single most valuable next step.
3. A richer, biophysically-signed dynamical response model (vs the static linear average) is the next
   modeling improvement before concluding anything about connectome value.

## Most valuable next real-world experiment
Obtain the authors' per-ROI **registered coordinates** (or budget to apply `ANTs_dfield_inverse` /
read all 97 centroids) to settle the registration gate at full sample; then, if it passes, expand the
functionally-imaged partner set (CAVE-auth whole-volume) so the connectome's predictive contribution
via currently-unimaged partners becomes testable.

## Sources
Zenodo 10.5281/zenodo.19231045 (CC-BY-4.0); mirror 10.5281/zenodo.16893093; GitHub
`jboulanger91/Zebrafish_CLEM` (`all_reconstructed_neurons.csv`) and `jboulanger91/fish1.5-notebooks`
(`scripts/extract_functional_data.py`); Boulanger-Weill et al., biorxiv 10.1101/2025.03.14.643363.
Full provenance: `data-manifests/fish15_zenodo19231045.yaml`.
