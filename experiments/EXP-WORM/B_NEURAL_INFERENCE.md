# EXP-WORM / B-NEURAL-INFERENCE — GPU-batched parameter inference on REAL worm neural recordings (identifiability study)

**Date:** 2026-11-23 · **Device:** .21 RTX 4060 Ti (GPU0, sole tenant) · **Run:** once, detached, wall **3277 s (~55 min)**, 120,000 forward-evaluated parameter sets · **Data:** DANDI:001075 (Randi/Leifer optogenetic stim → whole-brain GCaMP atlas), on-disk `EXP-CELEGANS01/cache/trials.npz` (no new download) · **Code:** `experiments/EXP-WORM/gpu/worm_infer.py` (committed; posterior/sims/log gitignored).

> **Scope & honesty (binding).** This is a **simulation-based-inference IDENTIFIABILITY study**, NOT a fit-and-declare. A fast batched simulator is **engineering capability, NOT biological validation**: the connectome is the generic Cook 2019 cross-individual reference, parameters are nominal normalized units, and "fit" means amplitude-rank agreement with the measured interventional atlas. **The result is a bounded-NEGATIVE on held-out predictive skill plus a degenerate-ridge identifiability map — valid, expected, and preserved as such. It is the OPPOSITE of a consequential positive, so no adversarial-review escalation applies.**

---

## 0. Headline

On real held-out *C. elegans* optogenetic data, a **GPU-batched SBI** of **6 low-dimensional edge-CLASS parameters** of the field-standard graded-potential model (global leak/τ, excitatory vs inhibitory chemical conductance, gap-junction conductance, graded threshold + slope), conditioned on the Cook connectome as a fixed structural prior and fit leakage-safely on **TRAIN identities only**, **does NOT beat the trivial stimulus-only baseline on withheld neuron identities**:

| held-out estimator | amp-Spearman (n=29 held) | vs stim-only 0.1291 |
|---|---:|---:|
| **stimulus-only baseline** (reproduced exactly) | **0.1291** | — |
| posterior-mean θ | **0.0889** | −0.0401, CI [−0.087, +0.009] |
| MAP θ | **0.0825** | −0.0465, CI [−0.093, −0.002] (**worse, excl 0**) |
| posterior ensemble (300 draws) | median **0.0847**, CI95 [0.0828, 0.0949] | below baseline |
| *reference:* EXP-SNSR-01 functional twin | *0.1515* | *(not reached)* |

The best achievable **TRAIN** fit converged at amp-Spearman **0.0909** (ABC rounds 0→4: 0.0844, 0.0890, 0.0907, 0.0907, 0.0909) — already below the 0.129 bar **on the fitting set**, so the held-out shortfall is a model-class ceiling, not overfitting. The count-based connectome forward model under-predicts function; it does **not** recover even EXP-SNSR-01's small first-hop advantage (+0.0225).

---

## 1. What was run

**Forward model (reused + extended).** The verified device-agnostic batched graded 302-neuron sim (`worm_batch_sim.py`; batched==serial to ~1e-6 on the real Cook mask) with two changes needed for inference: (i) a **per-batch-element one-hot external stimulus** (one stimulated identified neuron per forward, driven at +0.5 normalized), and (ii) the single `gsyn` split into **per-NT-class** excitatory (`gsyn_exc`, non-GABA presyn) and inhibitory (`gsyn_inh`, GABA presyn) conductance scales. Response of neuron *j* to stimulation of *s* = tail-mean V under stim(*s*) minus no-stim baseline. Stim conditions × parameter draws are stacked into one GPU kernel.

**Inferred edge-CLASS parameters (6, deliberately low-dim).** `Gl` (leak → membrane τ), `gsyn_exc`, `gsyn_inh`, `ggap` (gap-junction), `Vth` (graded half-activation), `kw` (graded slope). The Cook/cect connectome separates only GABA vs non-GABA presynaptic identity, so the NT split is exc-vs-inh; a finer ACh/Glu split would need NT annotation this loader does not carry (**flagged, not faked**).

**Inference method.** GPU-batched **ABC** (SMC / neighbourhood-refined rejection): uniform prior → round-0 rejection (40k draws, keep 800) → 4 refinement rounds (20k each, perturb accepted, keep best). **SNPE was not used** — the `sbi` package is absent from the node torch env; ABC is the design's named fallback and is robust here. Summary distance = 1 − mean per-TRAIN-identity amplitude-Spearman of predicted vs measured responses.

**Reused leakage-safe apparatus (EXP-SNSR-01 / EXP-CELEGANS01).** Committed **145-train / 29-held / 174-eligible IDENTITY split** reconstructed bit-for-bit (104 animals, 26,419 identity-pooled pairs); `snsr01_twin.MeasuredFunctional`, `amp_spearman`, eligibility (`r≠s`, Cook-named, ≥5 responses), stimulus-only predictor; `snsr02_hopstrat.hop_distances` for FIRST (d=1) vs DEEP (d≥2) strata.

**Leakage guard PASSED (binding owner rule).** The TRAIN objective is **bit-identical** when every held-as-stim row is corrupted ×1e6 (`train_objective_bit_identical_under_held_corruption=True`); train targets independent of held; **audit ∩ held = ∅**. Held identities' measured responses enter ONLY final scoring. The stimulus-only baseline recomputed in-harness reproduces **0.1291** exactly, confirming the scoring is comparable to the registered CELEGANS01/SNSR bars.

---

## 2. The posterior — what the interventional data constrains vs leaves degenerate

Per-parameter marginal (std_ratio = posterior-std / prior-std; smaller = tighter):

| param | verdict | std_ratio | posterior mean | 95% CI | note |
|---|---|---:|---:|---|---|
| `Gl` (leak/τ) | CONSTRAINED* | 0.32 | 0.055 | [0.050, 0.061] | **railed to prior min 0.05** |
| `gsyn_exc` | CONSTRAINED* | 0.36 | 1.475 | [1.309, 1.500] | **railed to prior max 1.5** |
| `ggap` | CONSTRAINED* | 0.28 | 0.989 | [0.936, 1.000] | **railed to prior max 1.0** |
| `Vth` | CONSTRAINED* | 0.20 | −0.293 | [−0.300, −0.233] | **railed to prior min −0.3** |
| `kw` | CONSTRAINED* | 0.30 | 0.055 | [0.050, 0.073] | **railed to prior min 0.05** |
| `gsyn_inh` (GABA) | **PARTIAL / least-identifiable** | 0.60 | 0.086 | [0.000, 1.162] | broad; inhibition barely informed |

**\*Honest reading — the narrow marginals are a boundary + ridge artifact, not independent identification.** Five of six "constrained" marginals sit **at a prior-box edge** (the MAP is the corner `Gl=0.05, gsyn_exc=1.5, ggap=1.0, Vth≈−0.27, kw=0.05`): the data+model push toward ever-higher excitatory+gap excitability, lower leak and a sharp low threshold, and the box clips them. The parameters are **strongly correlated** — i.e. the atlas constrains essentially **one combined excitability direction**, not the individual conductances:

| strongest trade-offs | r |
|---|---:|
| `gsyn_exc ~ ggap` | **+0.97** |
| `Gl ~ ggap` | −0.96 |
| `Gl ~ gsyn_exc` | −0.95 |
| `Gl ~ kw` | +0.94 |
| `ggap ~ kw` | −0.90 |
| `gsyn_exc ~ kw` | −0.88 |

So: **CONSTRAINED along the ridge (overall effective gain / excitability), DEGENERATE across it** (chemical gain vs gap conductance vs leak cannot be separated by these stim→response amplitudes). The **inhibitory class `gsyn_inh` is genuinely the least-identifiable** standalone parameter (ratio 0.60, CI spanning 77% of its prior) — the interventional amplitude atlas barely informs inhibition, consistent with only 26 GABAergic neurons carrying the inhibitory signal.

---

## 3. Beyond-first-hop — honest stratum reading

Hop strata via directed BFS on the binarized Cook graph (anatomy-only, leakage-safe), MAP-θ model vs stimulus-only, paired over held identities:

| stratum | n | model | stim-only | Δ (model − stim) | paired CI | reading |
|---|---:|---:|---:|---:|---|---|
| FIRST (d=1) | 26 | 0.0769 | 0.1236 | **−0.0468** | [−0.213, +0.109] | below baseline; CI includes 0 |
| DEEP (d≥2) | 29 | 0.0699 | 0.1285 | **−0.0586** | [−0.106, −0.009] | **significantly BELOW baseline (excl 0)** |

**There is no beyond-first-hop advantage — and no first-hop advantage either.** The model is at/below stimulus-only on first-hop pairs and **significantly worse** than stimulus-only on the deep (≥2-hop) stratum. (The JSON field `deep_degenerate=false` is a flag about "model does not beat baseline on deep"; read literally it is **not** that deep is an inconclusive tie — the deep CI excludes 0 on the *negative* side, i.e. the count-based connectome actively mispredicts polysynaptic responses relative to the trivial grand-mean.) This **converges with EXP-SNSR-02** (no polysynaptic advantage over the real bar) and OBRI's three CAUSAL-TWIN negatives: the binding constraint is **measured functional/extrasynaptic weights**, not a richer forward model on the anatomical counts.

---

## 4. Which NEW measurement would break each degeneracy (→ M7 / causal-2hop / conductance-VC)

| degeneracy | why the atlas can't resolve it | measurement that breaks it |
|---|---|---|
| **`gsyn_exc ~ ggap ~ Gl` ridge** (r up to 0.97) | a chemical-gain increase, a gap-conductance increase, and a leak decrease are near-interchangeable for the steady-state amplitude pattern | **gap-junction-blocker intervention** (e.g. innexin perturbation / electrical-synapse block): isolates `ggap` from the chemical+leak axis — directly the **conductance-VC / causal-2hop** route in D2/M7 |
| **`gsyn_inh` unidentified** (GABA class, ratio 0.60) | the whole-brain amplitude atlas is dominated by excitatory/gap drive; inhibition leaves little signature in pooled amplitudes | **NT-class-specific (GABAergic) optogenetic perturbation** — stimulate/silence GABAergic presynapses specifically and read the differential response; the single most informative next experiment |
| **boundary-railing of `Vth`,`kw`,`gsyn_exc`** | amplitude-rank (sign-free) under-determines graded-release shape; the model wants a sharper/stronger regime than the prior allows | **graded-release voltage-clamp** (measured I–V / release curve) to pin `Vth`/`kw` from biophysics rather than rank-fit — the conductance-VC thread |

**Top next measurement:** NT-class-specific GABAergic optogenetics (resolves the least-identifiable parameter), with a gap-junction-blocker intervention as the close second (collapses the dominant `gsyn_exc~ggap` ridge).

---

## 5. Disposition

A clean, honest, GPU-enabled **bounded-NEGATIVE + identifiability result**. The batched engine mapped a 120k-draw posterior over 6 edge-class parameters in ~55 min on a single 16 GB GPU (leakage-safe, reproducible). The interventional atlas constrains **one combined excitability direction** and the graded forward model's achievable fit (0.091 train / 0.089 held) **sits below the trivial stimulus-only baseline (0.129)** and far below the EXP-SNSR-01 functional twin (0.1515); it shows **no first-hop or beyond-first-hop advantage**. This converges with the SNSR / causal-2hop conclusion — **the count-based wiring diagram under-predicts function; the binding constraint is measured functional/extrasynaptic weights, not a richer model or more compute.** Preserved as a valid negative; **not** a consequential positive, so no independent adversarial review is triggered. The identifiability posterior concentrates WITHIN a regime that does not predict held-out responses well — exactly the honest signature the owner integrity rule anticipates.

### Four-sentence summary
1. **Held-out:** the GPU-batched SBI model does **not** beat the trivial stimulus-only baseline on withheld identities (posterior-mean amp-Spearman 0.0889, MAP 0.0825, ensemble median 0.0847 vs stim-only 0.1291; MAP significantly worse), a bounded-negative far below EXP-SNSR-01's 0.1515.
2. **Identifiability:** the interventional atlas constrains a single strongly-correlated excitability ridge (|r| up to 0.97 among `gsyn_exc`/`ggap`/`Gl`/`kw`, several marginals railed to prior bounds), so individual conductances are degenerate across the ridge and the **inhibitory (GABA) class `gsyn_inh` is the least-identifiable** parameter.
3. **Beyond-first-hop:** there is no advantage at any depth — the model is at/below baseline on first-hop and **significantly below** stimulus-only on the ≥2-hop stratum (Δ −0.0586, CI [−0.106, −0.009]) — converging with EXP-SNSR-02 and the CAUSAL-TWIN negatives.
4. **Top next measurement:** NT-class-specific **GABAergic optogenetic** perturbation (to constrain `gsyn_inh`), with a **gap-junction-blocker** intervention second (to collapse the `gsyn_exc~ggap` ridge) — the D2/M7 conductance-VC / causal-2hop routes.

---

## 6. Reproducibility & provenance
- Deterministic seeds (prior + perturbation + ensemble from numpy default_rng; forward stim/params seeded). Posterior/sims/log GITIGNORED; code + this .md committed.
- Forward: steps 300, dt 0.5, Heun, stim_amp 0.5, tail 40%, reversals ±1, C=1. Connectome: Cook 2019 herm (N=302, 3709 chem, 2196 gap, 26 GABA) via the committed `cook_herm.npz`.
- Fleet discipline: **.21 GPU0 only** (`CUDA_VISIBLE_DEVICES=0`, sole tenant, ≤1 heavy job); sibling locomotion job + GPU1 + .20 llama server + .22 untouched; no data committed; no outreach/purchase.
- Run artifact: `outputs/worm_infer_posterior.json` (gitignored), `outputs/worm_infer_run.log`. Regenerate: `CUDA_VISIBLE_DEVICES=0 python experiments/EXP-WORM/gpu/worm_infer.py --device cuda --rounds 5 --n0 40000 --nper 20000 --keep 800 --chunk 1536 --ensemble 300 --seed 0`.
