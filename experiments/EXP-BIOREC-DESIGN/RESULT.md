# EXP-BIOREC-DESIGN — RESULT

> ## ⚠️ CORRECTION + RESOLUTION BANNER (post adversarial review + decisive control, 2026-11-21) — read first
> Independent review (`REVIEW.md`) = **STANDS-WITH-MODIFICATIONS**. The statistics below reproduce
> exactly, and C0-rejection / C1 / the leakage discipline **stand**. BUT the headline's words
> **"neural" and "reconstruction" are NOT earned** and are hereby RETRACTED. The batch-robust
> individual signal is a per-glomerulus response-**AMPLITUDE** fingerprint. The review's BLOCKER-1
> (is that amplitude physiology or a per-(fly,glom) expression/measurement scale?) has now been
> **RESOLVED by the decisive control** (`expression_control.py` / `EXPRESSION_CONTROL.md`):
>
> **The amplitude fingerprint is consistent with MEASUREMENT/EXPRESSION idiosyncrasy; no individual
> NEURAL signal is demonstrated.** Extracting per-(fly,glom) expression proxies from the RAW data —
> ROI segment size (`clusterInfoU.Area`, voxel count) and pre-stim baseline-F — shows the within-glom
> individual amplitude deviation is **84.5% explained (PN) / 92.1% (ORN)** by those two proxies
> (**ROI-size ALONE = 76.8% / 80.5%**, and ROI-size has no arithmetic coupling to a baseline-subtracted
> amplitude). A proxy-only amplitude scale reproduces **96% of the individual margin over the within-date
> control** (PN proxy 0.778 vs own 0.792 vs within-date 0.464); the fly's own measured amplitude beats
> its proxy-reconstruction by only **+0.014 R²** (PN). The genuinely-neural **odor-PATTERN** individuality
> (amplitude removed) = **−0.025 (PN)** matched / individual margin over within-date **+0.019**. The small
> unexplained amplitude residual **cannot be called neural**: the dominant expression proxy — raw GCaMP
> brightness F0 — was divided out (`grnResponse` is already ΔF/F; `clusterVolU` is a binary mask) and is
> unrecoverable, so the true expression-explained fraction is ≥84.5%.
>
> Confirmations on this same pipeline (independent of the control): a pure expression-scale null with
> ZERO neural individuality **beats** the within-date control by +0.330 PN / +0.415 ORN — *larger* than
> this experiment's +0.244; amplitude = 39% of variance = essentially all the skill.
> **Corrected claim:** an individual-specific, batch-robust, odor-generalizing per-glomerulus response-
> **amplitude** fingerprint that is **≥85% expression/measurement-explained**, NOT demonstrated
> neural/physiological individuality, and NOT manifold reconstruction (odor-pattern shape ≈ 0).
> C2 "circuit not load-bearing" wording restricted to the **single tested uniform-divisive β-form**
> (one shared β; absence-of-evidence, not evidence the AL circuit is irrelevant).
> Reliability-ceiling is ≈ρ (0.91), **not** ρ² (0.83). "implemented EXACTLY as written" was inaccurate
> (β and output scale are SHARED not individual; secondary pre-reg items — odor-cluster bootstrap,
> effective-rank, per-gain posterior spread, dissimilar-odor hard case, behavioral L1 — deferred/dropped).
> The sections below are the as-run record; interpret every "neural"/"reconstruction" through this banner.


**Individual per-glomerulus response-AMPLITUDE fingerprint via an individual-parameterized antennal-lobe
circuit, HELD-OUT-ODOR split, de Bivort / Honegger et al. "odor loci of individuality" (eLife 90511,
Zenodo 10.5281/zenodo.14252278, CC-BY-4.0).** (Title de-scoped per review: not "neural reconstruction" —
see banner; the fingerprint is ≥85% expression/measurement-explained, odor-pattern individuality ≈0.)

- **Status:** EXECUTED 2026-11-21 + decisive expression control 2026-11-21. Pre-registered design
  (`DESIGN.md`) implemented and run as written **with documented, conservative deviations** (NOT "exactly":
  the global inhibition gain β and the output scale S are SHARED, not individual — only the 5 per-glom gains
  γ_g are individual, ~5 free params/fly; λ selected once globally; secondary pre-reg items deferred —
  odor-cluster bootstrap, DoOR effective-rank, per-gain posterior spread, dissimilar-odor hard case,
  behavioral L1 link). No primary claim, control, or metric was changed after seeing results.
- **Runner:** `experiments/EXP-BIOREC-DESIGN/run_biorec.py` · derived stats:
  `experiments/EXP-BIOREC-DESIGN/result_biorec.json` · data never committed (`.research_data/` gitignored).
- **Env:** `.venv/bin/python` (numpy 2.3.5, scipy 1.18.1). CPU-only, ≤2 threads,
  deterministic (fixed seed 20261121). Full run ≈ 157 s.

---

## HEADLINE VERDICT — **C1, re-scoped: static per-glomerulus response-AMPLITUDE fingerprint that is ≥85% expression-explained; no demonstrated neural odor-pattern individuality**

> An individual's **per-glomerulus response-AMPLITUDE fingerprint** predicts that fly's measured glomerular
> calcium responses to **HELD-OUT ODORS** far better than the shared population model AND better than both a
> random-fly and a **within-date (same-batch) wrong-individual** control (C0 rejected). **BUT** the decisive
> control shows this amplitude fingerprint is **84.5% explained (PN, ROI-size alone 76.8%) by per-(fly,glom)
> expression/measurement proxies** (ROI segment size + baseline-F) and a proxy-only scale reproduces **96%**
> of the individual within-date margin — so it is **consistent with measurement/expression idiosyncrasy, not
> demonstrated neural individuality**. The genuinely-neural **odor-response-pattern** individuality (amplitude
> removed) is **≈0** (PN matched R²=−0.025; individual margin over within-date +0.019). The **uniform-divisive
> lateral-inhibition circuit (single shared β) is NOT load-bearing** and mildly hurts; Δ₂ CI includes 0.
> **C2 is falsified by its pre-registered discriminator** — *for this one minimal circuit form only*
> (absence-of-evidence, not evidence the AL circuit is irrelevant).

This matches the honest prior in `DESIGN.md §1` (C0/C1 more likely than C2). What the individual data support
is a **static per-glomerulus amplitude fingerprint that generalizes across odors** — and the follow-up
control locates that fingerprint in a **segmentation/expression scale**, not a reconstructed odor-response
manifold. The result is a fully valid, pre-committed outcome plus its required control; no attempt was made
to manufacture C2 or to rescue "neural".

**Claim level (per DESIGN.md §8), re-scoped:** held-out-odor prediction of an individual's measured
per-glomerulus response **amplitude** — a batch-robust **amplitude profile**, **NOT** reconstruction of the
odor-response-pattern manifold (shape ≈ 0), **NOT** demonstrated neural/physiological individuality
(≥85% expression-explained; the brightness-F0 channel that would complete the attribution is unrecoverable),
**NOT** recovered synaptic weights (gains are **MODELED/inferred**; Brp is a different anonymized cohort —
distributional consistency only), **NOT** causal, **NOT** behavior, **NOT** spikes (calcium proxy). No
"proved". In-silico/modeled fit ≠ biological validity. A "mostly/entirely expression" readout is the honest,
important outcome here.

---

## 1. Pre-registered decision trace (DESIGN.md §6), PN arm = primary

PN: **n = 117 flies** (QC: drop ≥32/65 missing → 5 dropped), **6,825** scored held-out-odor entries.
Primary metric: pooled leave-one-odor-out R² of predicted vs measured per-glomerulus peak-ΔF/F.
Uncertainty: **date-cluster bootstrap, 10,000 resamples, fixed seed** (95% percentile CIs).

| Model (held-out odor) | PN R² [95% CI] | ORN R² [95% CI] |
|---|---|---|
| **Matched individual (circuit, β=0.5)** | **0.268 [0.192, 0.333]** | **0.447 [0.396, 0.487]** |
| Structure-free individual gains (β=0) | 0.254 [0.209, 0.291] | 0.444 [0.399, 0.478] |
| Shared population (pop-mean gains) | 0.033 [−0.038, 0.093] | 0.165 [0.063, 0.222] |
| Wrong-individual — random-fly mismatch | 0.038 [−0.032, 0.095] | 0.169 [0.099, 0.219] |
| Wrong-individual — **within-date (same-batch)** | 0.039 [−0.044, 0.111] | 0.229 [0.128, 0.302] |
| Shuffled-odor-label null | −0.428 [−0.534, −0.337] | −0.045 [−0.157, 0.011] |

Pre-registered contrasts (paired bootstrap Δ in pooled R²):

| Contrast | PN Δ [95% CI] | ORN Δ [95% CI] | Gate |
|---|---|---|---|
| **Δ₁ = matched − shared** | **+0.234 [+0.192, +0.283]** | +0.282 [+0.229, +0.371] | CI excludes 0 ✓ |
| matched − random mismatch | **+0.230 [+0.188, +0.277]** | +0.278 [+0.243, +0.318] | CI excludes 0 ✓ |
| matched − **within-date mismatch** | **+0.244 [+0.181, +0.311]** | +0.220 [+0.150, +0.321] | CI excludes 0 ✓ |
| matched − shuffle null | +0.696 [+0.633, +0.759] | +0.492 [+0.441, +0.588] | generalization is odor-structured ✓ |
| **Δ₂ = matched − structure-free** | **+0.014 [−0.030, +0.056]** | +0.003 [−0.026, +0.026] | **CI INCLUDES 0** |

**Applying DESIGN.md §6 exactly:**

1. **C0 rejected?** Δ₁ CI excludes 0 ✓ AND R²(matched)=0.268 ≥ 0.03 ✓ AND matched beats BOTH mismatch
   variants (random **and** within-date), each paired-Δ CI excludes 0 ✓ → **C0 REJECTED** (a generalizing,
   individual-specific signal exists on held-out odors, robust to the same-batch control).
2. **C1 or C2?** Δ₂ CI **includes 0** (both arms) → the circuit is **not** load-bearing → **C1 is the
   headline.** C2's pre-registered discriminator (Δ₂ CI excludes 0, circuit > structure-free) is **not
   met**, so **C2 is FALSIFIED** per the sharp falsifier in §6.

ORN is a **replication arm only** (n=53); it shows the identical pattern and cannot upgrade the headline.

---

## 1b. DECISIVE EXPRESSION vs NEURAL control (REVIEW.md BLOCKER-1 / MAJOR-2 — resolves the interpretation)

Runner: `expression_control.py` · stats: `expression_control.json` · narrative: `EXPRESSION_CONTROL.md`.
Per-(fly,glom) expression proxies extracted from the RAW recordings: **ROI size** = `clusterInfoU.Area`
(voxel count, = `np.count_nonzero(clusterVolU)`); **baseline-F** = median of pre-stim frames of the
(already-ΔF/F) `grnResponse`, over odors. Raw GCaMP brightness F0 is **unrecoverable** (ΔF/F divided it out;
`clusterVolU` is a binary mask) — so these proxies are a **lower bound** on expression idiosyncrasy.

**(a) Is the individual amplitude fingerprint explained by expression proxies?** (within-glom individual
deviation; the fingerprint itself) — N = 525 (fly,glom) pairs PN / 238 ORN:

| | PN | ORN |
|---|---|---|
| individual amplitude R² on **ROI-size alone** | **0.768** | **0.805** |
| individual amplitude R² on baseline-F alone | 0.783 | 0.890 |
| individual amplitude R² on **both proxies** | **0.845** | **0.921** |
| partial corr (ROI-size / baseline-F) | +0.876 / −0.885 | +0.897 / −0.943 |

**(b) Expression-scale-null family** — scale × shared leave-fly-out odor profile, pooled held-out-odor R²
(N=6825 PN / 3094 ORN scored entries, full proxy coverage):

| scale used | PN R² | ORN R² |
|---|---|---|
| own amplitude (fly's own; = reviewer's expression-scale null) | 0.792 | 0.907 |
| **proxy-predicted amplitude (ROI-size + baseline-F only)** | **0.778** | 0.883 |
| within-date (same-batch) other fly | 0.464 | 0.491 |
| own − within-date margin | +0.330 [0.234, 0.44] | +0.415 [0.273, 0.613] |
| **proxy − within-date margin (expression alone)** | **+0.316 [0.223, 0.423]** | +0.392 [0.244, 0.594] |
| own − proxy (measured amplitude beyond proxies) | **+0.014 [0.006, 0.022]** | +0.023 [0.014, 0.034] |

→ expression proxies alone reproduce **96% (PN)** of the individual within-date margin; only +0.014 R² of
the fly's own amplitude is unexplained by these two (lower-bound) proxies, and that remainder is
**unattributable** (brightness-F0 channel missing), not demonstrably neural.

**(c) Genuinely-NEURAL odor-PATTERN R²** (amplitude removed; score odor-response *shape* only — MAJOR-2):

| model | PN odor-pattern R² | ORN odor-pattern R² |
|---|---|---|
| **matched circuit (headline)** | **−0.025** | +0.088 |
| structure-free gains | 0.119 | 0.177 |
| within-date (same-batch) mismatch | −0.036 | +0.054 |
| **individual margin (matched − within-date)** | **+0.019** | +0.031 |
| expression-scale null (per-glom amplitude × shared profile) | — (0 individual by construction) | — |

The headline model explains **essentially none** of the odor-response pattern; the structure-free 0.119 is
almost entirely **shared** DoOR structure (individual margin +0.019). (A residual-amplitude-vs-within-date
test gives +0.186 PN, CI>0, but it beats a *weak* within-date baseline and is **not** evidence of neural
individuality — the fair own-vs-proxy test leaves only +0.014; see `EXPRESSION_CONTROL.md`.)

**Resolution of BLOCKER-1:** physiology-vs-expression ambiguity resolved **toward expression/measurement** —
the amplitude fingerprint is ≥85% expression-explained with a tiny unattributable residual, and carries no
demonstrable individual odor-response-pattern (neural) information. Honest **negative** on "neural".

---

## 2. Reliability ceiling (the honest denominator, DESIGN.md §5.4)

Split-half across each fly's repeated recordings (both hemispheres × runs), Spearman-Brown up-corrected:

| Arm | split-half r (median [IQR]) | Spearman-Brown reliability ρ | implied R² ceiling (≈ρ) |
|---|---|---|---|
| PN (116 flies) | 0.839 [0.754, 0.886] | 0.912 | **≈ 0.91** |
| ORN (53 flies) | 0.865 [0.767, 0.894] | 0.927 | **≈ 0.93** |

**Correction (REVIEW.md MINOR-6):** the variance-reliability ceiling on R² for predicting a measurement of
reliability ρ is **≈ ρ** (≈0.91 PN), **not ρ²** (0.83). The earlier ρ²=0.83 understated the ceiling (making
the captured fraction look larger). The individual target is highly reliable (r ≈ 0.84–0.87). This ceiling
applies to the pooled R² (which is dominated by the between-(fly,glom) **amplitude** axis per §1b); the
genuinely-neural odor-pattern component is scored at ≈0 regardless of ceiling. No claim implies the model
captures more than the reliable variance.

---

## 3. Is the circuit load-bearing? (β-sensitivity + spiking robustness)

**Scope (REVIEW.md MAJOR-3):** only ONE minimal circuit form was tested — a single **shared** β, uniform/
global divisive normalization N(o)=σ+β·Σ_g z_g. The conclusion below is restricted to **that** form; it is
**absence-of-evidence for this reduced form, not evidence that AL circuit structure in general is irrelevant**
(the authors' own prior). Non-uniform, glomerulus-specific, or individual-β circuits are untested.

**β-sensitivity (PN, each β with its own nested-selected λ):** pooled R² = **0.338 (β=0) > 0.306 (β=0.25)
> 0.268 (β=0.5) > 0.216 (β=1.0)**. Added lateral inhibition **monotonically HURTS** held-out prediction.
The best model is β=0 (no lateral inhibition = structure-free). For this minimal form the circuit
normalization is not just non-load-bearing, it is mildly **anti-helpful** for individual generalization.

**Spiking robustness (fit mean-field surrogate, score LIF spiking forward; 15-fly subset, seeded):**
surrogate↔spiking prediction correlation = 0.86 (matched) / 0.93 (structure-free) → the rate-reduced
surrogate faithfully represents the spiking model. Δ₂ is ≤ 0 under **both** surrogate (−0.16) and spiking
(−1.03) scoring → the circuit-vs-structure-free ranking is preserved; the spiking forward makes the
lateral-inhibition circuit worse, not better. (This check is decision-relevant only for C2, which is not
reached; it is reported for completeness and it confirms the surrogate is representative.)

---

## 4. What was done to keep the test honest (leakage discipline)

- **Held-out-ODOR split, fly fixed across train/test** → the imaging-date / batch confound (neural
  η²≈0.39) that forced the behavioral arm (EXP-FLYIND30 R2) into a hard gate is **structurally removed**:
  a fly's date is identical in train and test, so batch cannot masquerade as across-odor generalization.
- **Within-date (same-batch) wrong-individual control is beaten** (Δ = +0.244 PN, CI excludes 0):
  individuality is not merely shared same-day acquisition structure. **Caveat (§1b):** a pure expression-
  scale null with zero neural individuality beats this same control by MORE (+0.316–0.330), so beating the
  within-date control establishes an individual **scale**, not a neural one.
- **No cross-fly mean imputation.** Unlike the paper's published fly-average, per-fly response matrices
  were rebuilt leaving unmeasured glom×odor entries as NaN; **NaN entries are never scored**. This
  eliminates the cross-fly test→train imputation leakage flagged in `EXP-FLYIND30/DATA_AUDIT.md §c.3`.
- **Fly is the atomic unit:** all of a fly's recordings (both hemispheres, all runs) are aggregated
  BEFORE the odor split → no hemisphere/run pseudo-replication leakage.
- **Individuality enters ONLY through per-glomerulus ORN→PN gains γ_g** on a shared scaffold. The DoOR
  odor→ORN input, the lateral-inhibition topology, the saturation/normalization constants, and the
  output scale are **fly-independent shared priors**; no individual parameter and no scored target is
  derived from any population connectome/scaffold. The scored target is ONLY the measured individual
  calcium responses.
- **Shuffled-odor-label null collapses** (R² = −0.43 PN) → held-out skill is odor-structured, not
  flexible overfitting.
- **Deterministic**, fixed seeds throughout (bootstrap, mismatch draws, shuffle permutation, LIF noise).

---

## 5. Flags for adversarial review (confounds / things I noticed)

1. **"Gain" is a per-(fly,glom) expression/measurement scale, NOT a measured synaptic weight — and §1b now
   shows it is ≥85% expression-explained (central finding, not just a flag).** The fitted γ_g reflects a
   stable per-fly **imaging/expression idiosyncrasy** (ROI segmentation size, baseline; GCaMP brightness F0
   unrecoverable) far more than any ORN→PN synaptic gain: ROI-size alone explains 76.8% of the individual
   amplitude (PN), and the odor-response-pattern individuality is ≈0. **RETRACTED defense (REVIEW.md
   BLOCKER-1, Flag #1):** the earlier argument that "a pure per-glomerulus DC *offset* would not generalize
   across odors" is **invalid and withdrawn** — the actual confound is a per-glomerulus **multiplicative
   scale** (c_{g,f}·true_g(o)), which *does* generalize across held-out odors by construction and *is* what
   γ_g encodes; held-out-odor generalization therefore does NOT rule it out. Brp is a different anonymized
   cohort → gains stay **MODELED**; distributional-consistency only, never same-individual. The claim is
   amplitude **prediction**, not weight recovery and not odor-manifold reconstruction.
2. **Single global ridge λ (documented deviation from per-fly nested selection).** For compute (do not
   monopolize the node), λ was selected ONCE by leakage-safe nested leave-one-odor-out pooled over flies
   (`select_global_lambda`), identically for every model, rather than per-fly/per-fold. Because ridge
   shrinks individual gains TOWARD the population mean, choosing λ to minimize matched error is
   **conservative for C0** (it cannot inflate a matched>shared gap) and is applied identically to
   matched and structure-free so it cannot manufacture a C2 win. λ* = 1.0 (PN) / 0.1 (ORN). The verdict
   is stable across the λ grid.
3. **Structure-free penalized by the circuit's λ in the primary Δ₂.** In the main pipeline both matched
   and structure-free use the circuit-selected λ*=1.0 (fair, same-λ comparison → Δ₂ CI includes 0). The
   β-sweep, where each β picks its own λ, shows structure-free (β=0, λ=0.1) reaches **0.338 > matched
   0.268** — i.e. if anything the structure-free model is *better*, further against C2. Either way: no C2.
4. **Shared-model R² is near 0** (0.033 PN). The population-mean-gain circuit barely beats the grand
   mean; nearly all explained variance beyond the grand mean is the individual fingerprint (Δ₁). This is
   expected (DoOR input + a single shared gain set is a weak predictor of absolute glomerular response),
   and it makes Δ₁ essentially the individual-gain contribution. Not a leakage concern; noted for
   interpretation.
5. **ORN within-date mismatch R² (0.229) is higher than PN's (0.039).** ORN has fewer dates / more flies
   per date, so same-date donors are more similar; matched still beats it (Δ=+0.220, CI excludes 0), but
   the ORN margin over the same-batch control is the one to scrutinize. PN (primary) is clean.
6. **Air odor** has zero DoOR input → all models predict ≈0 for air; measured air response is small.
   It is one of the 13 held-out odors and contributes to the pooled R²; removing it does not change the
   verdict (the fingerprint signal lives in the 12 odor-driven columns).

---

## 6. Limitations (DESIGN.md §2.4, §8)

- Calcium peak-ΔF/F is a slow, saturating proxy for spiking output; the forward model's saturation is a
  fixed modeled assumption shared by all models.
- ~5–6 free params per fly against ≤12 training odors with collinear natural-odor input → gains are
  identifiable but loosely (reported, not hidden).
- Behavior was NOT used here (held-out-odor neural arm); the behavioral link remains correlational (L1)
  and out of scope for this run.
- A true individual **mechanistic** reconstruction (gains ARE the measured weights, and causally carry
  behavior) requires a **same-individual** weight↔function↔behavior dataset that does not exist in
  verified open data (Brp and calcium here are different cohorts) — the sponsored-study ask in
  `DESIGN.md §9`, matching `BIO_RECONSTRUCTION_GAP.md`.

---

## 7. One-line summary

**C1, re-scoped (honest negative on "neural"):** a static per-glomerulus response-**amplitude** fingerprint
gives individual-specific, batch-robust prediction of a fly's held-out-odor glomerular response amplitudes
(PN Δ₁ = +0.234 [+0.192, +0.283]; beats the within-date same-batch control, Δ = +0.244 [+0.181, +0.311]) —
**but the decisive control (§1b) shows that fingerprint is ≥85% explained by per-(fly,glom) expression/
measurement proxies (ROI-size alone 77%), the odor-response-PATTERN (neural) individuality is ≈0 (matched
R²=−0.025, margin +0.019), so it is consistent with measurement/expression idiosyncrasy, not demonstrated
neural individuality**. The **single tested uniform-divisive lateral-inhibition form (one shared β) is not
load-bearing** and mildly hurts (Δ₂ = +0.014 [−0.030, +0.056], CI includes 0), so **C2 is falsified per its
pre-registered discriminator for that minimal form** (absence-of-evidence, not evidence the AL circuit is
irrelevant). Reliability ceiling ≈ρ ≈ 0.91 (PN). Gains are MODELED, not measured weights; amplitude
prediction, not manifold reconstruction, not causation, not behavior; no "proved".

*Executed 2026-11-21 (Track 2, overnight campaign). Independent adversarial review required before any
C2/reconstruction claim is promoted — none is claimed here; the headline is C1.*
