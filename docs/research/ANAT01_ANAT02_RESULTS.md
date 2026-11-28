# ANAT01 / ANAT02 — MICrONS anatomy-to-function: like-to-like wiring rule + connectivity-vs-activity pilot

**Date:** 2026-11-17 · **PRD:** v2.3 Program C (anatomy-to-function) · **Milestones:** M2 (reproduction),
M5 (anatomy-to-function benchmark, pilot) · **Agent:** OBRI Agent D (modeling) ·
**Data:** token-free, CC-BY-4.0 MICrONS (BossDB open-data S3); **NO CAVE token; NO bulk download.**
**Artifacts:** `experiments/EXP-ANAT01/exp_anat01.py` + `result_anat01.json`,
`experiments/EXP-ANAT02/exp_anat02.py` + `result_anat02.json`, `tests/test_anat01_anat02.py`.

## TL;DR (honest)
The token-free tier gives **functional feature vectors for the coregistered neurons** (digital-twin
readout embedding, fetched as a ~0.4 MB ranged `.npy` slice — not the 213 MB whole matrix) but **NOT their
pairwise synaptic connectivity** (needs the 51 GB synapse-graph scan = a bulk download, forbidden here, or
targeted CAVE queries = a free token, a pending owner action). So:
- **ANAT01**: we deliver a **real, token-free retrospective_biological_fit** of the *proximity/functional*
  structure that the wiring rule must be controlled against, and a **validated like-to-like + ADP-control
  estimator** (synthetic ground truth). The published **synapse-count rule itself is DATA-BLOCKED token-free
  — reported as such, not fabricated.**
- **ANAT02**: the central **connectivity-vs-nulls activity test is DATA-BLOCKED and structurally underpowered**
  at the 190-pair scale. We deliver a **real, token-free held_out_biological_prediction** (anatomy → single-cell
  function) and a **validated connectivity-vs-nulls pilot pipeline** (synthetic) with the competent degree/ADP
  nulls and held-out stimuli, ready for the full CAVE-token run.

Coregistration join: 190 / 200 release pairs matched to digital-twin units on `(session, scan_idx, unit_id)`
(10 units absent from the v2 export). Brain areas among matched: V1 114, RL 58, AL 18.

---

## EXP-ANAT01 — reproduce the like-to-like wiring rule
**Target:** Ding et al. 2025, Nature, doi:10.1038/s41586-025-08840-3 — feature-similar neurons form more /
larger synapses, **controlling for axon-dendrite proximity (ADP)**.

### Real token-free result (evidence class: `retrospective_biological_fit`)
Functional similarity = cosine of the 512-d digital-twin readout embedding; soma distance = Euclidean on
digital-twin anatomy coordinates. 190 neurons → 17,955 pairs. CIs are cluster bootstrap over **neurons**.

| Quantity | Estimate | 95% CI |
|---|---|---|
| Spearman(functional similarity, soma distance) | **−0.206** | [−0.260, −0.159] |
| within-area − cross-area functional similarity | **+0.022** | [+0.014, +0.032] (MWU p≈2e−52) |
| func-sim vs shared-area, **raw** Spearman | +0.113 | — |
| func-sim vs shared-area **controlling soma distance (partial)** | **−0.005** | [−0.045, +0.041] |

**Reading.** Functionally similar coregistered neurons sit closer and are more likely to share a visual area
— i.e. there is a **real proximity confound**, exactly the one the published rule controls for. And when we run
the **ADP-control estimator on the real data** (partial correlation), the apparent shared-area functional
similarity (raw +0.11) **collapses to ~0 once soma distance is controlled** — in this 190-cell sample, areal
identity adds no functional-similarity signal beyond proximity. (Caveat: area and distance are collinear here —
cross-area pairs are also more distant — so this is a demonstration of the control working, not a strong
dissociation.)

### Synapse-count rule: DATA-BLOCKED token-free (not fabricated)
Reproducing the actual **more/larger synapses** claim needs pairwise synapse count/cleft size among the
coregistered neurons. Token-free that is only the 51 GB `synapses_pni_2.csv` whole-file scan (a bulk download,
forbidden) — S3 Select is anonymous-denied and the CSV is unindexed by `root_id`, so there is no token-free
targeted query. **True ADP** (axon-dendrite skeleton proximity / contact area) likewise needs skeletons/contacts
(token-gated). We use **soma-soma distance as a labeled PROXY**, never as the paper's ADP control.

### Pipeline validation (evidence class: `synthetic_demonstration`)
The deliverable estimator — **partial Spearman(functional similarity, synaptic weight | ADP)** with bootstrap
CIs — validated on a synthetic connectome with known ground truth:
- **like-to-like present** (synapses depend on proximity AND functional similarity): partial corr **+0.43**
  [+0.42, +0.44] → **detects the rule beyond ADP**.
- **pure-ADP control / wrong-model test** (synapses depend on proximity only): partial corr **+0.008**
  [−0.006, +0.020] → **the ADP control correctly nulls** and does NOT manufacture a false like-to-like signal.

**Hard rule enforced:** EM *contact count* and *synaptic weight* are kept as DISTINCT variables; contacts are
never mapped to an exact weight.

**Evidence ceiling:** `retrospective_biological_fit` (real) / `synthetic_demonstration` (pipeline). NOT
held-out, NOT causal, NOT cross-session, NOT memory.

---

## EXP-ANAT02 (PILOT) — does connectivity predict same-cell activity beyond baselines?

### Real token-free result (evidence class: `held_out_biological_prediction`, single animal → NOT cross-session)
Does single-cell **anatomy** (soma x,y,z, field, brain-area one-hot) predict single-cell **function** (top-5 PCs
of the readout embedding) on **held-out NEURONS** (5-fold), beyond simpler baselines? Ridge; CI = bootstrap over
neurons.

| Model | Held-out R² |
|---|---|
| global-mean baseline | −0.011 |
| brain-area-mean baseline (cell-type-like) | **0.075** |
| anatomy ridge (soma position + area) | 0.101 |
| anatomy − area advantage | +0.026, **95% CI [−0.004, +0.048]** |

**Reading.** Brain-area identity predicts coarse function (0.075 > 0). Adding **soma position** nudges R² to
0.101 but the advantage's CI **includes 0** → **preserved negative**: in this 190-cell sample, soma anatomy does
not reliably beat the area baseline. This is a connectivity-FREE slice; it is NOT the connectivity test.

### Connectivity-vs-nulls test: DATA-BLOCKED + structurally underpowered (not fabricated)
Measured connectivity + true ADP among the coregistered cells are token-gated/bulk-only. Beyond access: **190
coregistered cells are a sparse random subset of ~200,000 EM cells**, so the expected number of *internal*
connected pairs is ~0 — **underpowered by construction even with the token.** **Power note:** the full
`coregistration_manual_v4` (13,952 excitatory) scales within-sample connected pairs by ~(13952/190)² ≈ **5,400×**
→ thousands of connected pairs → adequately powered.

### Pipeline validation (evidence class: `synthetic_demonstration`, PILOT)
Full harness: predict **held-out-STIMULUS** activity; **equal fitting budget** (per-neuron stimulus tuning + a
single connectivity scalar); competent nulls = **degree-preserving** + **ADP**. Connectivity enters only by
borrowing neighbours' *observed non-stimulus residuals* through the graph (a purely stimulus-linear mixing is
absorbed by the per-neuron model and would be correctly invisible — a subtlety the harness handles).

| Held-out R² | stim-only | pop-avg | cell-type | **real** | ADP-null | degree-null | real−ADP CI |
|---|---|---|---|---|---|---|---|
| **A: connectivity matters** | 0.742 | 0.746 | 0.749 | **0.850** | 0.828 | 0.742 | **[+0.021, +0.024]** |
| **B: pure-ADP control** | 0.671 | 0.676 | 0.679 | 0.784 | **0.809** | 0.671 | **[−0.027, −0.024]** |

**Reading.** CASE A: real connectivity **beats both the ADP and degree nulls** (CI excludes 0) → the pipeline
detects genuine functional-specific wiring. CASE B: when activity is ADP-driven, real connectivity **does NOT
beat the ADP null** (CI below 0; the ADP graph is the best model) → **preserved negative** — the connectome must
beat ADP, not a trivial floor.

**Pilot verdict.** At token-free 190-pair scale **no real connectivity-vs-nulls verdict is possible** (data
token-gated + underpowered). The validated pipeline shows the test is well-posed and the nulls are competent.
The real token-free signal delivered is the (weaker) anatomy→function held-out prediction above.

**Evidence ceiling:** `held_out_biological_prediction` (real anatomy→function, single animal) /
`synthetic_demonstration` (connectivity pipeline). NOT causal, NOT cross-session, NOT memory.

---

## What the full CAVE-token run adds
`coregistration_manual_v4` (13,952 excitatory) + CAVE synapse table + `digital_twin_properties_bcm_coreg_v4`
+ (with skeletons) true ADP → run **exactly these two pipelines on biology**: a real retrospective fit of the
like-to-like synapse rule (ANAT01) and a real `held_out_biological_prediction` of whether the connectome beats
the ADP/degree nulls for activity (ANAT02), at adequate power.

## Safeguards honoured
EM contact count ≠ synaptic weight (connectivity is a graph, never an inferred weight) · held-out **stimuli**
(not just trials) + held-out **neurons** · equal fitting budgets; degree + ADP nulls are the competent baselines
· single volume / single animal → no cross-session / causal / memory / upload claim · **no bulk data downloaded**
(20 MB per-file cap + ranged `.npy` slice; total cache < 20 MB) · **no large data committed** (`.anat_data/`
git-ignored) · CC-BY-4.0 attribution; no redistribution of bulk data; no PII (mouse data) · evidence classes
kept distinct; **negatives preserved** (ANAT01 R3 ~0; ANAT02 real anatomy adv CI includes 0; ANAT02 CASE B).

## Reproduce
```
.venv/bin/python experiments/EXP-ANAT01/exp_anat01.py   # ~110 s (190 ranged reads + bootstrap)
.venv/bin/python experiments/EXP-ANAT02/exp_anat02.py   # ~3 s after readout slice cached
.venv/bin/python -m pytest tests/test_anat01_anat02.py -q
```

## Sources
- Ding et al., *Functional connectomics reveals a general wiring rule in mouse visual cortex*, Nature (2025),
  doi:10.1038/s41586-025-08840-3.
- MICrONS Consortium, Nature 640:435–447 (2025), doi:10.1038/s41586-025-08790-w.
- Digital-twin v2 exported properties, BossDB open-data (`iarpa_microns/minnie/functional_data/
  digital_twin_properties/v2/`); coregistration sample `functional_coregistration/func_unit_em_match_release.csv`.
- License CC-BY-4.0: microns-explorer.org/terms-and-conditions. See `docs/research/ANAT00_MICRONS_ACCESS.md`.

---

## Independent-review corrections (director, 2026-11-17; see `V23_REALDATA_REVIEW.md` [18f7d5d])
No blockers; evidence-ceiling honesty PASSED. Corrections applied:
- **(MAJOR) ANAT01 pair-level p is PSEUDOREPLICATED — retracted as inference.** The MWU p≈2e−52 was
  computed over ~17,955 PAIRS from only 190 neurons (non-independent), inflating a tiny +0.022 cosine
  effect. **The sole valid inference is the neuron CLUSTER-BOOTSTRAP CI [+0.014, +0.032]** (already
  reported); disregard the pair-level p. This does not change the direction, only the (over-)stated
  significance.
- **(MINOR) ANAT02 real "function" target is the digital-twin READOUT EMBEDDING** (a model-derived
  proxy for tuning), NOT raw calcium activity — read ANAT02's real anatomy→function result as
  "predicting a model-derived functional descriptor," which further softens it.
- **(MINOR) ANAT02 synthetic CASE-A** uses the EXACT generative graph as the "real" candidate, so it
  demonstrates the test's power+specificity GIVEN ground truth (an UPPER BOUND), honestly scoped as
  synthetic_demonstration/PILOT — "no real biological verdict possible token-free" stands.
Reviewer confirmed the synthetic "shared non-stimulus component" fix is SOUND (not circular): CASE B is
a genuine preserved negative where the real graph LOSES to the ADP null.
