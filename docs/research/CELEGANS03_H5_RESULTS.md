# EXP-CELEGANS03-H5 — the "models-too-simple" control (H5) on the C. elegans causal twin

**Program F (primary biological-reconstruction mission). Date 2026-11-21. Seed 0. 5-fold.
In-silico model-capacity control — NOT a biological-validity claim.**

## Question
CELEGANS01 falsified a **linear** connectome-propagation causal twin on held-out
stimulated-neuron identities: it lost to a **stimulus-only** baseline (held-out
amp-Spearman **0.074 vs 0.129**) and beat only a degree-null. CELEGANS01/02 are explicitly
scoped to the **linear model class**. The gap analysis (`BIO_RECONSTRUCTION_GAP.md` §2/§5)
flags **H5 — is that failure a MODELS-TOO-SIMPLE artifact, or a genuine measurement/
structure gap? — as the control that must be ruled out FIRST** before any measurement-gap
claim.

**Decisive question:** does **added model capacity** (nonlinearity / saturation / multi-
order structure, regularized) let the **connectome structure** beat the stimulus-only
baseline on held-out interventions where the **linear** model could not — on the SAME data,
the SAME leakage-free held-out protocol, the SAME baselines?

## Method (matched, leakage-free, capacity-controlled)
- **Data / protocol reused verbatim from CELEGANS01** (DANDI 001075 Randi/Leifer 2023 +
  Cook 2019; committed offline cache — **no re-download**). Held-out unit = a whole
  **stimulated-neuron IDENTITY** never seen in training / selection / feature-scaling /
  thresholds. Decisive metric = **amplitude Spearman(|pred|,|measured ΔF/F|)** per held
  identity over its Cook-named response neurons (CELEGANS01-identical `score_identity`).
- **5-fold CV** over the 144 eligible ≥2-animal identities (each scored once held-out) for
  power, **plus an exact reproduction** of CELEGANS01's committed 29-identity split.
- **Baselines reproduced:** `stimulus_only` (per-response-neuron training mean) and the
  **exact CELEGANS01 linear `ConnectomeTwin`** (imported, not re-implemented).
- **Richer model class** (regularized MLP, torch; weight decay 1e-3 + dropout 0.1 +
  inner-validation early stopping by identity):
  - **`mlp_conn`** — MLP on **connectome-structure features only** (19 feats: multi-order
    signed linear propagation `(I−αA)⁻¹` at α∈{0.3,0.6,0.9}, direct / 2-hop / 3-hop signed
    reachability, gap-junction propagation, **a genuinely nonlinear saturating `tanh`
    propagation** `Hₜ₊₁=tanh(αHₜA)` at two gains, node-degree features). **No functional/
    target feature.**
  - **`mlp_stim`** — MLP on the target-responsiveness feature only (nonlinear transform of
    `stimulus_only`): controls for flexibility itself.
  - **`mlp_conn_stim`** — MLP on connectome + target-responsiveness.
- **Capacity control:** all models compared at the identical held-out protocol; weight
  decay + dropout + early stopping; **train-vs-held gap** reported; **capacity sweep**
  over hidden∈{8,24,64}. A more flexible model that merely overfits is *not* "better".

## Results (held-out amp-Spearman, n=144 identities, bootstrap 95% CI)

| model | held-out amp-Spearman | 95% CI | sign-acc |
|---|---|---|---|
| **stimulus_only** (baseline that beat the linear twin) | **0.123** | [0.106, 0.140] | 0.771 |
| mlp_stim (flexible, target-responsiveness only) | 0.069 | [0.055, 0.084] | 0.772 |
| mlp_conn_stim (connectome + target-responsiveness) | 0.059 | [0.043, 0.075] | 0.774 |
| linear_twin (exact CELEGANS01) | 0.056 | [0.036, 0.076] | 0.763 |
| **mlp_conn** (richer connectome-only) | **0.017** | [0.000, 0.033] | 0.772 |

**Reproduction check (harness validity):** on CELEGANS01's committed 29-identity split,
`stimulus_only` = **0.12909** and `linear_twin` = **0.07373** — **bit-identical** to the
committed CELEGANS01 numbers.

### Decisive comparisons (paired, bootstrap CI over held identities)
- **V1 (primary H5) — `mlp_conn` vs `stimulus_only`:** Δ = **−0.106**, CI [−0.133, −0.080]
  → **does NOT beat** (loses decisively).
- **V2 (isolate connectome) — `mlp_conn_stim` vs `mlp_stim`:** Δ = **−0.010**,
  CI [−0.027, +0.007] → **does NOT beat** (connectome features add nothing — in fact
  slightly hurt — over target-responsiveness inside a matched flexible model).
- **V3 — `mlp_conn` vs `linear_twin`:** Δ = **−0.039**, CI [−0.061, −0.019] → the nonlinear
  connectome model is **even worse** than the linear twin.
- Aux: both `linear_twin` and `mlp_conn_stim` lose to `stimulus_only` (Δ≈−0.067, −0.063;
  CIs exclude 0).

### Capacity / overfitting control
- **Capacity sweep** (`mlp_conn`): hidden 8 → 0.018, 24 → 0.017, 64 → 0.009. **Flat and
  well below stimulus_only at every size** — not a knife-edge, not under-capacity.
- **No overfit collapse:** train≈held amp-Spearman (`mlp_conn` 0.018 vs 0.017;
  `mlp_conn_stim` 0.064 vs 0.059; `mlp_stim` 0.066 vs 0.069). The low connectome score is
  **genuine signal poverty, not an overfitting artifact** — regularization is doing its job.

## Verdict — **H5 REFUTED**
A richer (nonlinear / saturating / multi-order, **regularized**) model class **does NOT**
let the connectome structure beat the stimulus-only baseline on held-out interventions.
Every connectome-based model (nonlinear `mlp_conn` 0.017, linear twin 0.056, combined
`mlp_conn_stim` 0.059) **loses decisively to `stimulus_only` (0.123, CIs well separated)**,
and the nonlinear connectome model is **worse** than the linear one. Adding connectome
features to a matched flexible target-responsiveness model adds nothing (V2 straddles 0,
slightly negative). The result is stable across model capacity and shows no overfitting.

**Therefore CELEGANS01's failure is NOT fixable by model complexity on the same data.** The
best held-out predictor of "which neuron responds, how much" remains the identity of the
*response* neuron (its average responsiveness), **not** the connectome path from the
stimulated neuron to it. This is exactly the signature of a **real measurement/structure
gap**, not a linear-model artifact: the information needed to predict unseen interventions
is not latent in the static wiring diagram waiting for a better function approximator — it
is **absent from the measured structure**. H5 is ruled out; the measurement-gap explanation
(H1 functional weights / H2 neuromodulatory state / H3 intrinsic state) is **strengthened**.

## Honest scope
- **In-silico model-capacity control, NOT biological validity.** A fitted model is not
  recovered wiring / weights / memory / identity; no parameter-recovery claim.
- Cook 2019 is a **generic cross-individual** reference connectome (labeled substitution);
  calcium ≠ spikes; across-animal pooling ≠ same individual.
- `amp-Spearman` is **rank-only**; sign-acc is non-discriminative (~0.77 for all models, as
  CELEGANS01 noted) — the registered decisive metric is amplitude rank, as in CELEGANS01.
- Refuting H5 **strengthens but does not prove** the measurement-gap explanation: it
  establishes that *this data + a substantially richer, well-regularized model class*
  cannot make the connectome beat a stimulus-only baseline. It does not test every possible
  model (e.g. full biophysical simulation with per-cell dynamics), nor does it supply the
  missing measurement. The negative is the finding.
- **Neighbor-courtesy:** bounded to ≤2 CPU threads (OMP/MKL/OPENBLAS/NUMEXPR=2); runtime
  ~47 s. Real data only; data not committed.

## Reproduce
```
cd experiments/EXP-CELEGANS03-H5
OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 NUMEXPR_NUM_THREADS=2 \
  ../../.venv/bin/python exp_celegans03_h5.py          # -> result_celegans03_h5.json
../../.venv/bin/python tests/test_h5.py                # 7/7 protocol + reproduction guards
```
