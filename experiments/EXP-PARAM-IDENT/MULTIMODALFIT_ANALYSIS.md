# EXP-PARAM-IDENT — multimodalfitting "measured degeneracy" analysis

**Date:** 2026-11-28 · **Agent:** OBRI reconstruction subagent (WP-C, parameter identifiability on real data)
**Source:** `alejoe91/multimodalfitting` @ `24e8e616` (Apache-2.0), rat HD-MEA in-vitro cultured neurons
(Buccino et al.). Raw repo gitignored under `${OBRI_DATA_DIR}/multimodalfitting`.
**Compute:** light-CPU only (pure JSON vector analysis). No NEURON, no simulation, no GPU needed.
**Flag:** CONSEQUENTIAL METHODS CORRECTION — recommend independent review.

---

## TL;DR verdict

The premise that this repo ships **"fitted all-active models + multiple degenerate parameter sets
per cell"** is **not supported by the shipped files.** The `parameters_release*.json` files are
**bound-midpoint reference/initialization templates, not fitted parameter sets**, and the
`abd / abd_ra / cm_ra` variants are **different model configurations, not degenerate solutions.**

**Does the real data unblock the per-cell identifiability leg without the CPU-heavy sample-gen?
NO.** There is no measured degenerate ensemble to characterize. Generating per-cell degeneracy
still requires running the BluePyOpt/NEURON optimization — exactly the deferred ~300–400 CPU-hr
sample-gen. The repo is a genuine *substrate to generate* such fits (real model + real same-cell
measured target data), but not a shortcut around them.

---

## 1. Inventory (light, no sims)

Two experimental cells, each with a base model + model-structure variants:

| cell | release files (candidate "fits") | free-param counts | n candidate "sets" |
|---|---|---|---|
| cell1_211006_3148 | release, release_abd, release_abd_ra | 62 / 78 / 79 | 3 |
| cell1_211011_3436 | release, release_abd, release_abd_ra, release_cm_ra | 62 / 78 / 79 / 60 | 4 |

- Non-`release` files (`parameters*.json`) carry **`bounds`** = the optimization **search space**
  (42 bounded/"optimized" slots in base; rest frozen). The `release_*` files carry **`value`** only.
- Variants are **model-structure changes**, not re-fits of one model:
  `abd` adds an *axon-bearing-dendrite* section block; `abd_ra` additionally frees `Ra`;
  `cm_ra` frees `cm`+`Ra`. Hence the differing param counts.

## 2. The decisive structural test

For every slot that has bounds (the "optimized" params), I compared the release value to the
bound midpoint `(lo+hi)/2`:

| file | optimized slots == exact bound midpoint |
|---|---|
| 3148 release | **42 / 42** |
| 3148 release_abd | **32 / 32** |
| 3148 release_abd_ra | **32 / 33** (1 off = `Ra` clamp) |
| 3436 release | **42 / 42** |
| 3436 release_abd | **32 / 32** |
| 3436 release_abd_ra | **32 / 33** |
| 3436 release_cm_ra | **42 / 44** (2 off = `Ra`/`cm` clamps) |

Essentially **every optimized value equals the exact midpoint of its search bounds** (e.g.
`gSKv3_1bar` rel=0.5 in [0,1]; `decay_CaDynamics_DC0` rel=160 in [20,300]; `g_pas` rel=3.5e-5 in
[1e-5,6e-5]). A real fit does not land every free parameter on the precise centre of its box. These
are **neutral placeholder templates**, not optimization outputs.

Cross-variant check: on the 61 (3148) / 58 (3436) **shared** slots, the release variants are
**byte-identical** (log10-span = 0 for all). The only differences are the added axon-bearing-dendrite
sections (`abd`) or the freed `Ra`/`cm` (`abd_ra`/`cm_ra`) — structure, not solution.

## 3. Confirmed by the repo's own code

- `multimodalfitting/models/model.py:169` — *"If True, the frozen **release** parameters are
  returned. Otherwise, the unfrozen parameters with bounds are returned."* → "release" = a frozen
  reference parameter set used to **build** a ground-truth/initial model, not an optimization result.
- `multimodalfitting/models/evaluator.py:452 get_release_params` — returns the reference model's
  release values. For the synthetic `hay`/`hay_ais` models these would be the published Hay et al.
  values; for an **experimental** cell with no published "true" model, the frozen reference is a
  **bound-midpoint placeholder** — which is exactly what we observe.
- The **target data is real**: `fitting/efeatures/*.json` hold genuine measured same-cell efeatures
  (e.g. `IDrest_150` soma `mean_frequency` = 6.90 ± 1.15 Hz, n=10 repeats) and protocols. What is
  missing is the **fitted parameters**, not the data.

## 4. What is actually shipped vs. not

**Shipped:** morphology (`morphology_corrected.swc`), mechanisms, parameter **bounds**, real
same-cell intra/extracellular measured **efeatures + protocols**, and bound-midpoint reference
templates.
**NOT shipped:** any hall-of-fame / checkpoint / optimized parameter **ensemble**. None found in the
repo. The notebook `2-create-runs-pkl-from-checkpoints.ipynb` *builds* such ensembles by **running
the optimization** (the NEURON-heavy step).

## 5. Comparison to the GPU pilot hypotheses — cannot be tested

The pilot's hypotheses (soma `gbar_NaV` the tightest-pinned conductance; specific compensatory
parameter pairs) require an ensemble of equally-good fits of **one** model to **one** cell. **No such
ensemble exists in the shipped data.** Therefore:
- Pinned-vs-degenerate structure: **not measurable** here (all shared values identical templates).
- Compensatory pairs: **not measurable** here (n=3/4 identical-on-shared templates; the pairwise
  table in the results JSON is vacuous and labelled as such).
- The pilot's upper-bound degeneracy claim and its compensatory-pair hypotheses are **unchanged and
  still DEFERRED.** This resource does **not** convert them from hypothesis to measurement.

## 6. Honest scope / caveats

- **n = 2 cells**, rat in-vitro HD-MEA culture — distinct substrate from the Allen mouse all-active
  line used in the pilot. Even had fits existed, this would be a **methods/identifiability
  demonstration, NOT a claim about the Allen cells.**
- The negative here is about the **shipped artifacts**, not about the method: multimodalfitting is a
  legitimate, high-quality multimodal (intra+extracellular) fitting pipeline. Its value to us is as a
  **substrate to generate** per-cell degenerate ensembles (real model + real measured target),
  should a B1c-free CPU window open.

## 7. Verdict on the UNBLOCK question (core deliverable)

**NEGATIVE / does not unblock.** The shipped "degenerate fits" are not fits and not degenerate. They
carry zero fitted information (bound midpoints). Characterizing per-cell identifiability/degeneracy
still requires the deferred NEURON sample-gen (run BluePyOpt on these models against the shipped
real targets to produce a hall-of-fame ensemble, then analyze that ensemble). The acquisition
catalog's description over-interpreted the filenames and should be annotated.

**Preserved negative.** This is a clean null on the "real data gives us measured degeneracy for free"
hypothesis. No overclaim; no compensatory-pair or pinned-parameter result is promoted.

---

### Artifacts
- `multimodalfit_analyze.py` — analysis script (re-runnable, light-CPU).
- `multimodalfit_results.json` — inventory + midpoint evidence + `DECISIVE_FINDING`/verdict block.
  (Per-cell spread/pair tables retained only as evidence of the template structure, flagged vacuous.)

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
