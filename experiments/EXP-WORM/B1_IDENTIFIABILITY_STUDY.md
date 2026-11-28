# B1 Distinguishing-Design Identifiability Study (in-silico)

**Work package ON-1 · P0 · CPU-only · 2026-11-24**
**Status: COMPLETE — reports a CONSEQUENTIAL DESIGN CONCLUSION flagged for independent review.**

> ⚠️ **SYNTHETIC DESIGN-VALIDATION ONLY. NOT BIOLOGICAL EVIDENCE.** Every world, observation,
> and manifest here is flagged `synthetic=True`. This study launches no biological experiment and
> draws no biological conclusion. It asks a *methodological* question — can the proposed B1
> factorial recover a known truth — using planted toy circuits whose answer we already know.
> The frozen receptor-sign run and the .22/.21 GPUs were never touched (CPU, venv-eworm, numpy).

---

## 1. Why this study exists (the owner's binding requirement)

The Director Decision of 2026-11-25 (`docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_INITIATIVE.md`)
promotes **B1** to a concrete collaboration initiative and attaches a **binding design
principle**: before the owner spends time or money, the next investment must be **designed to
distinguish** three hypotheses about the anatomy→function gap:

- **H-weights** — measured functional synaptic strengths *alone* close the gap;
- **H-more** — multiple measured properties are additionally required;
- **H-model** — the residual gap is *model-structural*: no available measurement closes it.

The decision operationalizes this as an **add-one-measured-property-vs-matched-controls
factorial** on the modular arms, run through the leakage-safe validation harness
(`experiments/EXP-WORM/validation/`): add property A (measured weights), add property B (a second
property), add both; each scored held-out against DOF-matched shuffled controls.

**This study validates that factorial in-silico.** If the factorial cannot reliably tell the three
truths apart, the B1 experiment needs redesign *before* it is funded — and (per the work package)
**that negative is the most important possible finding.**

---

## 2. Method — synthetic ground-truth recovery

Code: `experiments/EXP-WORM/validation/b1_identifiability/` (`worlds.py`, `study.py`), reusing the
frozen `ValidationHarness` verbatim (leakage guard + matched nulls + exactly-once held scoring +
equal-DOF enforcement + GO→independent-review hook). Tests:
`validation/tests/test_b1_identifiability.py` (4 tests; full suite 21/21 green).

### 2.1 The planted worlds

A world is a small one-hop linear circuit of *N* neurons with a fixed binary anatomy `A_anat`.
The response of source/condition *i* to stimulus `x_i` is generated as

```
y_i = g0 · ((A_anat ⊙ W_true) @ x_i)  +  b_true  +  kappa · NL_i  +  noise
```

with three *measurable-or-not* ingredients:

| ingredient | meaning | revealed by |
|---|---|---|
| `W_true` | hidden **signed functional weights** (what anatomy-only lacks) | **property A** ("measured functional weights") |
| `b_true` | per-neuron tonic/baseline drive | **property B** (second independent property) |
| `NL_i` | a **saturating second-hop nonlinearity** — structure *outside* the one-hop-linear mechanism set | **no measurement** (model-form deficiency, sized by `kappa`) |

The three truths are planted by switching ingredients on/off:

- **H-weights**: `W_true` varied+signed, `b_true = 0`, `kappa = 0` → anatomy-only is wrong *only*
  by the weight field; property A alone should close it.
- **H-more**: `W_true` varied+signed, `b_true ≠ 0`, `kappa = 0` → both A and B are needed.
- **H-model**: `W_true` varied+signed, `b_true = 0`, `kappa` large → the residual is structural;
  no measured property closes the gap.

### 2.2 The factorial arms (equal DOF, train-only fit, held-out scored)

Each arm fits **exactly one** nuisance gain `g` on TRAIN ONLY (equal DOF → no capacity confound;
the manifest *refuses* unequal-DOF arms). The measured property enters as a **fixed** field, not a
fitted one. Held-out endpoint = per-held-source Pearson correlation between prediction and observed
response (deliberately gain-invariant, so the comparison is not confounded by per-arm scale).

Matched controls = the same arm with the measured field **shuffled** (edge-permuted W /
neuron-permuted b): identical DOF, structure destroyed — exactly the "weight-shuffled /
degree-matched control" the Director Decision names.

Four full leakage-safe harness runs per world:

| run | model vs baseline | decisive matched null | observable flag |
|---|---|---|---|
| A | +A vs anatomy | W-shuffled | `helpsA` |
| B | +B vs anatomy | b-shuffled | `helpsB` |
| AB | +AB vs anatomy | W&b-shuffled | `helpsAB` |
| SYN | +AB vs +A | +A with b-shuffled | `synergy` (does the *real* 2nd property beat a shuffled one?) |

### 2.3 Two classifiers

- **Observable classifier** (`worlds.classify`) — uses **only** the four GO flags, i.e. only what
  the *real* experiment can see:
  - `H-model` if nothing beats its matched control;
  - `H-more` if +AB helps **and** synergy (2nd property adds complementary info);
  - `H-weights` if a single property helps **and** no synergy.
- **Ceiling-referenced variant** (`study.classify_ceiling`, `tau`) — adds an **absolute
  "gap-closed" criterion**: +AB must reach held correlation ≥ `tau`. This requires *assuming a
  ceiling* the real data does not provide (the honest caveat), and is included precisely to test
  whether such an assumption would rescue H-model identifiability.

### 2.4 The sweep (bounded; no unbounded search)

3 hypotheses × 9 scenario cells × 12 seeds × 4 runs × 40 matched-null draws = 324 planted worlds,
~133 s wall, CPU. Cells stress **signal** (1.0/0.5/0.3), **sample size** (30/60/90 sources),
**observation noise** (0.15/0.35), and **structural dominance** `kappa` (0.5/1/2/4).
Reproduce: `external/venv-eworm/bin/python validation/b1_identifiability/study.py`
(summary JSON → `validation/b1_identifiability/outputs/b1_identifiability_summary.json`).

---

## 3. Results

### 3.1 Recovery accuracy (324 worlds, chance ≈ 0.33)

| true hypothesis | **observable** classifier | **ceiling-referenced** (tau=0.8) |
|---|---|---|
| H-weights | **1.00** (108/108) | 1.00 (108/108) |
| H-more | **1.00** (108/108) | 1.00 (108/108) |
| H-model | **0.00** (0/108) | 0.889 (96/108) |
| **overall** | **0.667** | 0.963 |

### 3.2 Confusion matrix (observable classifier — what the real experiment sees)

```
             predicted
true        H-weights  H-more  H-model
H-weights       108       0        0
H-more            0     108        0
H-model         108       0        0      ← every H-model world misread as H-weights
```

**The single confusion is total and one-directional: H-model → H-weights.** It holds in **every**
cell, including the strongest structural dominance tested (`kappa = 4.0`). H-weights and H-more are
*never* confused with each other across the whole grid — the synergy test (+AB vs +A with a
shuffled second property) separates "one property suffices" from "the combination is needed"
robustly, even at the weakest signal (0.3), smallest sample (30 sources), and highest noise (0.35).

### 3.3 Why H-model collapses into H-weights (the mechanism of the confusion)

The matched-control test asks *"does the real property beat a DOF-matched shuffle?"* But the
structural term `kappa·NL_i` is a **saturating transform of the weight-propagated input** — so the
**true** weights carry real held-out signal *even though the model can never fit the structure*.
True weights therefore always beat shuffled weights, and the factorial reads "a measurement helps"
→ `H-weights`. The factorial detects *"this property adds predictive information"*; it does **not**
detect *"this property closes the gap."* Those are different questions, and **H-model is defined by
the second one.**

### 3.4 The ceiling threshold — and why it does not survive transfer to real data

Adding an absolute "gap-closed" criterion recovers H-model, but only inside a window. Mean +AB
absolute held correlation (the gap-closed quantity; anatomy-only ≈ 0.00 throughout):

| world | kappa=0.5 | kappa=1.0 | kappa=2.0 | kappa=4.0 |
|---|---|---|---|---|
| H-model `+AB` corr | **0.867** | 0.714 | 0.471 | 0.263 |
| H-weights `+AB` corr | ≈ 0.94 (gap closed) | | | |
| H-more `+AB` corr | ≈ 0.99 (gap closed) | | | |

The ceiling variant's only errors (12/108, all H-model→H-weights) are the `kappa = 0.5` cell, where
the structural residual is so mild that +AB reaches 0.867 and **genuinely almost closes the gap** —
a near-degenerate regime where H-model and H-weights are operationally the *same* world and no
method should claim to separate them. The variant works **only because it is handed a `tau` placed
in the gap between gap-closing worlds (~0.94–0.99) and H-model (≤ ~0.71 once `kappa ≥ 1`).** On real
biology that `tau` is unknown: you do not know the achievable ceiling, so you cannot know whether
+AB "reaching 0.6" means the gap is closed (H-weights, low ceiling) or wide open (H-model). The
rescue is an *assumption*, not a measurement.

---

## 4. Verdict

**PARTIALLY IDENTIFIABLE — with one structural confound that the factorial, as proposed, cannot
resolve on real data.**

- ✅ **H-weights vs H-more IS identifiable**, robustly, across the full stress grid (signal down to
  0.3, 30 sources, noise 0.35). The add-property + synergy factorial reliably answers *"does a
  second measured property add complementary information beyond measured weights?"* — this part of
  the B1 design is sound and worth running.
- ⛔ **H-model is NOT separable from H-weights by the proposed factorial.** The matched-control
  comparison certifies *"a measurement adds signal,"* which is **not** the same as *"a measurement
  closes the gap."* Any measured property that carries *any* held-out signal — even through an
  unmodellable structural transform — beats its shuffle and is read as H-weights. This is the
  asymmetry OBRI already documents for the causal-2hop package (`|f|≈1` falsifies; `f≈0` fails to
  falsify): **a positive is informative; the H-model "null" is confounded with an underpowered or
  partial positive and cannot be certified from matched-control deltas alone.**
- ⚖️ A ceiling-referenced criterion recovers H-model (0.889) **but only given a ceiling assumption
  the real experiment cannot supply**, and it breaks precisely when the structural residual is
  mild (the regime where the distinction is least meaningful anyway).

### Consequence for the B1 investment (flagged for independent adversarial review)

> **This is a consequential design conclusion. Per PRD and the harness's own GO→review discipline,
> it is flagged for INDEPENDENT ADVERSARIAL REVIEW rather than asserted.**

The B1-B factorial is **safe to fund for what it can decide** (H-weights vs H-more: does a second
property help beyond measured weights), and a positive result there is a genuine bridge toward the
owner's milestone. But **it cannot, on its own, return a defensible H-model verdict** ("no
measurement closes the gap"). To make the H-model arm informative, the design needs at least one
of the following *added before funding*:

1. an **independent absolute-performance anchor** (a pre-registered achievable-ceiling estimate,
   e.g. an intra-animal noise ceiling / repeat reliability, so "gap closed" is measurable not
   assumed);
2. a **model-class-expansion arm** (fit a strictly larger mechanism family; H-model is supported
   only if *no* measured property closes the gap *and* a richer model does) — i.e. test the
   structural hypothesis directly rather than inferring it from a matched-control null;
3. explicit **power/MDE pre-registration** for the H-model arm, acknowledging it can only ever
   *fail to reject* the "measurement helps" hypothesis (asymmetric, like causal-2hop).

Without one of these, an H-model outcome from the factorial would be an acceptance-of-the-null
confounded with low power — the exact trap this study was built to catch.

---

## 5. Honesty record / boundaries

- **Synthetic throughout.** Toy one-hop circuits; the mapping to real worm/fly biology is
  illustrative of the *method's logic*, not of any biological quantity. No biological claim.
- **Scope of the negative.** "H-model unidentifiable" is demonstrated for the *proposed
  matched-control-delta* factorial and the structural family tested (saturating second hop). A
  different structural deficiency that *destroys* weight-correlated signal could in principle be
  caught by matched controls; the saturating-transform case (signal preserved, structure
  unmodellable) is the hard and arguably most realistic one, and the factorial fails it in 108/108.
- **No data committed.** Only code + this report. Outputs JSON is a run artifact (gitignored
  location under `validation/.../outputs/`), not evidence.
- **Reuse, not reinvention.** The study runs through the existing frozen `ValidationHarness`; it
  adds worlds + a classifier + a sweep, nothing in the guard layer was modified.

---

## 6. ≤8-line summary

1. Question: can the proposed B1 add-measured-property factorial distinguish H-weights / H-more / H-model? **Design-validation only — synthetic, not biology.**
2. H-weights vs H-more: **fully identifiable** (1.00/1.00 recovery) across signal 0.3–1.0, 30–90 sources, noise 0.15–0.35 — the synergy test is robust and well-powered.
3. H-model: **0.00 recovery** — every H-model world is misread as H-weights, in **every** cell up to strong structural dominance (kappa=4).
4. Key confusion: **H-model → H-weights**, total and one-directional.
5. Cause: matched controls certify *"a property adds signal,"* not *"a property closes the gap"*; true weights beat their shuffle even through an unmodellable structural transform.
6. A ceiling-referenced variant recovers H-model (0.89) **only** given a gap-closed threshold the real data cannot supply.
7. **Verdict: PARTIALLY IDENTIFIABLE / CONFOUNDED on H-model.** Fund the factorial for H-weights-vs-H-more; do **not** rely on it for an H-model verdict without an absolute-ceiling anchor or a model-expansion arm.
8. Consequential design conclusion — **flagged for independent adversarial review before B1 funding.**
