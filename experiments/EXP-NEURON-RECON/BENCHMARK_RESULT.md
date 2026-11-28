# EXP-NEURON-RECON (B1) — FULL BENCHMARK RESULT

**Individual-neuron functional-reconstruction benchmark on the 30-cell Allen all-active corpus.**
Promotable experiment (the pilot was harness-validation only). CPU only, pinned venv
`experiments/EXP-MAMM-NEURON01/external/venv/bin/python` → **NEURON 9.0.2**, AllenSDK 2.16.2,
scipy 1.18.1, numpy 2.5.5. seed=20261127. Wall = 1465 s (4 cores). Date 2026-11-27.

Primary metric = **gamma coincidence factor Γ** (Jolivet–Kistler, Δ = 3.0 ms, chance-normalized),
reusing the pilot-VALIDATED harness unchanged (`loader.py` Cell, `adex.py` integrate/fit/metric —
metric, loader and AdEx were NOT rewritten). Raw data + per-cell fit checkpoints are gitignored;
code (`build_manifest_full.py`, `run_benchmark.py`, `render_benchmark.py`), the frozen manifest
(`frozen_manifest_full.json`), and this markdown are committed.

> **CONSEQUENTIAL RESULT — requires independent adversarial review before any promotion.**
> This file does NOT promote a claim and registers NO ORKB claim. The verdict below is a
> *bounded, aggregate-level positive that is individually underpowered* and must be adversarially
> reviewed (and the deferred all-active ceiling run) before it is treated as established.

---

## 1. PRE-REGISTRATION (frozen BEFORE any fit — `frozen_manifest_full.json`)

**Primary endpoint.** Held-out **Noise 1 → Noise 2** (seed-DISJOINT) spike-timing Γ, per cell,
comparing the cell's **own-fit AdEx** against a **WITHIN-TYPE population template** — the *mean*
held-out Γ over the AdEx models of **all other same-cre-line donor cells**, each fit on its own
Noise 1 through the identical pipeline / fit-budget / observation model (only donor params differ).
This isolates **individual-vs-type** specificity (the review's required control), not layer/subtype.
Also reported per cell: own vs **passive** floor (RC, no spike → Γ = 0 when data spikes) and own vs
**trivial-null** (a fit-Noise-1 spike train replayed as the Noise-2 prediction).

**Cell inclusion (pre-registered, structural + model-free):** PRIMARY-eligible iff
(i) n_noise1 ≥ 1, (ii) **n_noise2 ≥ 3** (≥ 3 held-out seeds → ≥ 3 reliability pairs → bootstrap CI
on the ceiling), (iii) a **within-type donor exists** (≥ 1 other same-cre-line cell with n_noise1 ≥ 1).
A PRIMARY-eligible cell is **reliability-valid** iff its Noise-2 reliability-ceiling bootstrap 95% CI
lower bound > 0 (its own frozen-noise response is reproducible above chance) — computed model-free,
before any fit score was read.

**Per-cell MDE** = 1.96·sd/√(n_pairs) of the **matching-protocol** (Noise-2) reliability Γ, per cell,
no pooling across protocols, computed BEFORE fits. **Below-detection** = |Γ_own − Γ_template| < MDE.

**Splits.** Split-C (primary): fit on the first ≤ 2 Noise-1 seeds (seed-disjoint), predict ALL
Noise-2 seeds, frozen suprathreshold epoch [10, 21] s, fit dt ≈ 0.2 ms / score dt ≈ 0.1 ms,
Γ Δ = 3 ms, spike threshold −20 mV / refractory 2 ms (all fixed a priori). Split-A (secondary,
rheobase-aware): rheobase from Long-Square spike onset; fit = supra-rheobase → mid-drive steps;
predict = higher steps with a 1-step amplitude gap (no overlap).

**All-active biophysical ceiling: DEFERRED (pre-registered).** A robust 30-morphology all-active
NEURON runner exceeds the bounded CPU budget (4 cores, ~45 min); modfiles exist for one model only.
Per the design, the **decisive bars remain the passive floor + the within-type template**. The
all-active ceiling (how close AdEx is to the biophysical model) is the **key follow-up baseline**
flagged for the review/promotion stage.

**Honesty rules.** Primary pre-registered; full per-cell table reported (no cherry-picking);
below-detection and excluded cells **counted, not dropped**; suprathreshold Vm is NOT a pass/fail
channel (inherits the M2 amplitude ceiling); a scoped negative is a valid pre-registered outcome.

**Corpus realized.** 30 cells. **9 PRIMARY-eligible** (meet all three criteria). 21 excluded,
all for pre-registered reasons (11 with n_noise2 < 3; 5 singletons with no within-type donor;
others with no Noise 1 / no Noise 2). 21 noise models fit (9 recipients + their within-type donors).

---

## 2. PRIMARY per-cell table (held-out Noise 1 → Noise 2 Γ)

| cell | cre-line | L | N1/N2 | Γ own | Γ within-type tmpl | Δ(own−tmpl) | Γ null | Γ passive | ceiling | per-cell MDE | own %ceil | reliab-valid | below-det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 313862167 | Sst | 4 | 3/3 | 0.214 | 0.159 | **+0.055** | 0.108 | 0.0 | 0.553 | 0.129 | 39% | Y | yes |
| 314642645 | Rorb | 4 | 2/3 | 0.074 | 0.032 | **+0.041** | 0.009 | 0.0 | 0.119 | 0.045 | 62% | Y | yes |
| 318808427 | Nr5a1 | 2/3 | 3/3 | 0.144 | 0.080 | **+0.064** | −0.018 | 0.0 | 0.623 | 0.072 | 23% | Y | yes |
| 321906005 | Nr5a1 | 4 | 1/3 | 0.080 | 0.144 | **−0.064** | 0.030 | 0.0 | 0.223 | 0.121 | 36% | Y | yes |
| 382982932 | Nr5a1 | 2/3 | 4/4 | 0.145 | 0.108 | **+0.036** | −0.003 | 0.0 | 0.547 | 0.152 | 26% | Y | yes |
| **396608557** | **Pvalb** | 5 | 1/4 | **0.578** | 0.278 | **+0.300** | 0.283 | 0.0 | 0.812 | 0.050 | 71% | Y | **no** |
| 473020156 | Rorb | 4 | 4/4 | 0.077 | 0.022 | **+0.055** | −0.010 | 0.0 | 0.227 | 0.090 | 34% | Y | yes |
| 473943881 | Htr3a | 2/3 | 4/4 | 0.195 | 0.166 | **+0.029** | 0.018 | 0.0 | 0.570 | 0.103 | 34% | Y | yes |
| **478110866** | **Htr3a** | 5 | 3/4 | 0.142 | 0.067 | **+0.074** | 0.050 | 0.0 | 0.515 | 0.049 | 27% | Y | **no** |

All 9 included cells are **reliability-valid** (Noise-2 ceiling CI lower bound > 0). **8/9** have
Γ_own > Γ_template (only 321906005 is negative). Only **2/9** (396608557, 478110866) clear their own
per-cell MDE; the other 7 are **below detection** (Δ real-signed but within single-cell noise). Own
reaches a **mean 39%** of the within-cell reliability ceiling. Passive is the floor (Γ = 0 by
construction when data spikes); own also beats trivial-null on 8/9 cells.

## 3. Aggregate (cell-bootstrap across the 9 reliability-valid cells)

| quantity | value |
|---|---|
| mean Γ own | **0.183** |
| mean Γ within-type template | **0.117** |
| **mean Δ (own − template)** | **+0.066** |
| cell-bootstrap 95% CI on Δ | **[0.014, 0.133]** → **CI-separated from 0** |
| cells with own > template | **8 / 9** (sign test one-sided p = 0.020) |
| cells above per-cell MDE | **2 / 9** |
| excluded-unreliable | 0 |

**Robustness (honesty checks).**
- **Leave-one-out jackknife:** every leave-one-out bootstrap CI lower bound remains > 0
  (min 0.005). The effect is not a single-cell artifact.
- **Drop the dominant cell (396608557, Δ = +0.30):** mean Δ = **+0.036**, CI **[0.005, 0.058]**,
  7/8 positive — still CI-separated from 0, but the magnitude roughly halves. The dominant Pvalb
  cell inflates the point estimate but is not necessary for the sign/separation.

## 4. Split-A f–I (secondary, rheobase-aware; held-out high amplitudes)

The rheobase-aware fit fixed the pilot's sub-rheobase Split-A collapse (every cell now has a
supra-rheobase fit window and ≥ 3 held-out higher-amplitude steps). The honest **F2 mismatch** is
intact and visible: the reduced AdEx fit to rheobase→moderate drive **systematically under-predicts
firing rate at strong drive** (e.g. 396608557: data 150 Hz vs model 5 Hz at 330 pA; 473943881:
27 Hz vs 2 Hz at 330 pA), consistent with fast-spiking adaptation / depolarization-block regimes the
fit window never saw; one cell (314642645) shows a runaway over-prediction at 170 pA. Split-A Γ is
near-floor for most cells. This is reported, not optimized — **f–I extrapolation to strong drive is a
pre-registered failure mode of the reduced family**, and suprathreshold Vm/rate is not a pass/fail
channel. (Full per-step f–I in `results_full.json`; summarized in `render_benchmark.py` output.)

## 5. Excluded cells (pre-registered, counted — not dropped)

21 of 30 cells excluded, all for pre-registered structural reasons: **11** for n_noise2 < 3
(insufficient held-out noise repeats for a reliability CI), **5** singletons with no within-type
donor (320207387 Scnn1a-Tg3, 471129934 Rbp4, 471819401 Ntsr1, 477127614 Slc17a6, 483101699 Cux2),
and **5** with no Noise 1 and/or no Noise 2 (314831019, 320668879, 323535089, 333604946, 473601979).
None dropped for outcome. Full table in `render_benchmark.py` output / `frozen_manifest_full.json`.

---

## 6. HONEST VERDICT

**Bounded POSITIVE at the population level; individually UNDERPOWERED. Not promotable without review.**

Across 9 reliability-valid cells spanning 4 cre-lines (Sst, Rorb, Nr5a1, Pvalb, Htr3a), an individual
neuron's **own-fit AdEx predicts its own held-out frozen-noise spike timing better than a within-type
(same-cre-line) population template**: mean Δ = **+0.066 Γ**, cell-bootstrap **95% CI [0.014, 0.133]
separated from zero**, **8/9 cells positive** (sign p = 0.020), robust to leave-one-out (all jackknife
CI lower bounds > 0) and to removing the dominant cell (Δ = +0.036, CI [0.005, 0.058]). This is a
cross-cell signal of **individual functional specificity** beyond cell type — the pilot could not test
this (n = 2 human cells, no within-type donor).

**But the result is small and individually underpowered, and must be stated as such:**
1. **Only 2/9 cells clear their own per-cell MDE** — for 7/9 cells the own-vs-template gap sits within
   that cell's trial-to-trial noise. The specificity signal is detectable **in aggregate**, not
   reliably **per cell**.
2. **Own reaches only ~39% of the within-cell reliability ceiling** — the reduced AdEx captures a
   minority of the predictable spike-timing structure; there is large unmodeled headroom (where the
   **deferred all-active ceiling** belongs).
3. The magnitude is **sensitive to one Pvalb cell** (396608557 contributes Δ = +0.30 of the +0.066
   mean); the sign/separation survive its removal but the effect size roughly halves.
4. Secondary **Split-A f–I extrapolation to strong drive fails** (honest F2 mismatch): any claim is
   confined to **frozen-noise spike-timing near the fitted drive regime**, not f–I generalization.

**Scope.** Single-compartment, somatic, reduced (AdEx) model; frozen-noise spike timing only. This is
**not** a circuit, in-vivo, longitudinal, whole-brain, identity, or consciousness claim. It is bounded
evidence that *specimen-specific* functional structure is present and population-detectable in these
mouse cortical somatic recordings, at a level most individual cells cannot resolve on their own.

**Required before any promotion (do NOT promote from this file):**
(a) **independent adversarial review** of the pipeline, leakage discipline, within-type-template
construction, and the aggregate vs per-cell-MDE framing; (b) run the **deferred all-active
biophysical ceiling** to position AdEx against the biophysical model on the same held-out noise;
(c) decide whether the aggregate-positive / per-cell-underpowered pattern meets the promotion bar.
No ORKB claim is registered.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
