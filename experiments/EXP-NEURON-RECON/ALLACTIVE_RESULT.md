# EXP-NEURON-RECON (RECON-B1b) — ALL-ACTIVE held-out reconstruction RESULT

**Does the shipped Allen ALL-ACTIVE multi-compartment biophysical model (which USES
morphology) reconstruct a cell's held-out frozen-noise responses better than the
reduced single-compartment AdEx (B1) and passive?** Model-class / morphology
fidelity test — the all-active ceiling baseline that B1's `BENCHMARK_RESULT.md`
and `REVIEW.md` flagged as DEFERRED, now run.

CPU only, NEURON **9.0.2**, AllenSDK 2.16.2, scipy 1.10.1, numpy 1.23.5, Python
3.10.19 (`EXP-MAMM-NEURON01/external/venv310`). seed=20261127. 9 cells, 31 held-out
Noise-2 sweeps, total 3297 cell-wall-s on 4 cores (~14 min wall). Date 2026-11-27.

Primary metric = **gamma coincidence factor Γ** (Jolivet–Kistler, Δ=3.0 ms,
chance-normalized) on held-out **Noise-2** spike timing, epoch **[10,21] s** — the
SAME frozen splits / metric / data spikes as B1. The AdEx column, passive, the
within-cell reliability ceiling and per-cell MDE are **reused verbatim from B1**
(`results_full.json`); only the all-active Γ is new. No re-fit (all-active is
Allen's own fit). Code + `results_allactive.json` + `allactive/PREREG.md` committed;
raw data, per-cell checkpoints and NEURON working dirs gitignored.

> **CONSEQUENTIAL RESULT — flagged for independent result review, NOT promoted.**
> No ORKB claim registered. The pre-registered all-9 aggregate is a *positive point
> estimate whose cell-bootstrap CI includes zero*; the decisive structure is a
> **cre-line-dependent split** (excitatory + Pvalb win clearly; both Htr3a
> interneurons lose) that is a **post-hoc observation**, flagged as such.

---

## 1. PRE-REGISTRATION (frozen before scoring — `allactive/PREREG.md`)

Model = each cell's shipped all-active model (morphology `{cid}_recon.swc`,
AllActiveUtils 60 µm truncated-axon stub per Allen's pipeline / M2; biophysics
`{cid}_allactive_fit.json`), built with the official AllenSDK biophysical pipeline.
**Primary endpoint:** held-out Noise-2 Γ, all-active vs AdEx (own-fit, B1) vs passive
floor, per cell + aggregate Δ=Γ(AA)−Γ(AdEx) with cell-bootstrap CI, vs the B1 ceiling
+ per-cell MDE. Compute-bounded a priori: sim dt=0.025 ms (40 kHz NEURON floor);
clipped window [9,21] s (noise = 0 pA during [6,10] & [14,18] s → cell at rest at
t=10, so a 1 s zero-current pre-roll reproduces the t=10 state); model spikes on raw
soma Vm (timing is offset-robust — suprathreshold Vm amplitude is NOT a pass/fail
channel, the M2/B1 lesson). Primary = spike timing. No individual-specificity claim.

---

## 2. PRIMARY per-cell table (held-out Noise-1→Noise-2 Γ; AdEx/passive/ceiling/MDE from B1)

| cell | cre-line | L | nseg | Γ all-active | Γ AdEx (B1) | Δ(AA−AdEx) | Γ passive | ceiling | AA %ceil | AdEx %ceil | per-cell MDE | below-det |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 313862167 | Sst | 4 | 140 | 0.241 | 0.214 | **+0.027** | 0.0 | 0.553 | 44% | 39% | 0.129 | yes |
| 314642645 | Rorb | 4 | 121 | 0.171 | 0.074 | **+0.097** | 0.0 | 0.119 | 143%※ | 62% | 0.045 | no |
| 318808427 | Nr5a1 | 2/3 | 95 | 0.146 | 0.144 | **+0.001** | 0.0 | 0.623 | 23% | 23% | 0.072 | yes |
| 321906005 | Nr5a1 | 4 | 124 | 0.180 | 0.080 | **+0.100** | 0.0 | 0.223 | 81% | 36% | 0.121 | yes |
| **382982932** | **Nr5a1** | 2/3 | 155 | **0.518** | 0.145 | **+0.374** | 0.0 | 0.547 | **95%** | 26% | 0.152 | **no** |
| **396608557** | **Pvalb** | 5 | 84 | **0.702** | 0.578 | **+0.123** | 0.0 | 0.812 | **86%** | 71% | 0.050 | **no** |
| 473020156 | Rorb | 4 | 153 | 0.122 | 0.077 | **+0.044** | 0.0 | 0.227 | 54% | 34% | 0.090 | yes |
| **473943881** | **Htr3a** | 2/3 | 144 | 0.108 | 0.195 | **−0.087** | 0.0 | 0.570 | 19% | 34% | 0.103 | yes |
| **478110866** | **Htr3a** | 5 | 216 | 0.064 | 0.142 | **−0.077** | 0.0 | 0.515 | 12% | 27% | 0.049 | **no** |

All-active beats AdEx on **7/9** cells and beats passive (Γ=0 by construction when
data spikes) on **9/9**. ※314642645's "143% of ceiling" is an artifact of that cell's
**noisy low ceiling** (0.119, tiny MDE 0.045) — not a real super-ceiling fit; treat
its win cautiously. **2/9 cells (both Htr3a) are NEGATIVE**, one of them (478110866)
**above its MDE** — a *resolved* negative, not noise.

## 3. Aggregate (cell-bootstrap across the 9 cells)

| quantity | value |
|---|---|
| mean Γ all-active | **0.250** |
| mean Γ AdEx (B1) | **0.183** |
| **mean Δ (AA − AdEx)** — pre-registered primary | **+0.067** |
| cell-bootstrap 95% CI on Δ | **[−0.009, +0.158]** → **NOT separated from 0** |
| cells with AA > AdEx | 7 / 9 |
| mean AA fraction of within-cell ceiling | **62%** (vs AdEx **39%**) |

**Post-hoc cre-line split (EXPLORATORY — not pre-registered, flagged):**

| subgroup | n | mean Δ | cell-boot 95% CI | pos | AA %ceil / AdEx %ceil |
|---|---|---|---|---|---|
| **excitatory (Nr5a1/Rorb) + Pvalb** | 6 | **+0.123** | **[+0.046, +0.231]** (sep. from 0) | 6/6 | **80% / 42%** |
| Htr3a interneurons | 2 | −0.082 | [−0.087, −0.077] (n=2, not meaningful) | 0/2 | 15% / 30% |
| all (pre-registered) | 9 | +0.067 | [−0.009, +0.158] | 7/9 | 62% / 39% |

On the 6 excitatory+Pvalb cells the all-active model reaches **~80% of each cell's
own reliability ceiling** and beats AdEx on all 6 with a CI separated from zero
(382982932 reaches **95%** of ceiling, 396608557 **86%**). On both Htr3a cells the
shipped all-active model (not individual-refit, and it **under-fires** these cells —
e.g. 478110866: 47 model vs ~80 data spikes) **loses** to the individual-fit AdEx.

## 4. Honest caveats

1. **Pre-registered aggregate CI includes zero.** The all-9 Δ=+0.067 is a positive
   point estimate but **not statistically resolved** — the two Htr3a negatives pull
   the lower CI below 0. The clean win is the **post-hoc excitatory+Pvalb subgroup**;
   it must be treated as a hypothesis for a pre-registered confirmation, not an
   established subgroup claim.
2. **Not individual-specificity.** The all-active models are **Allen's own feature-
   optimized fits, NOT refit to these recordings** → this is a **model-class /
   morphology fidelity** test, not a new individual-specificity result. Individual
   specificity stays **0%** here. Count mismatches (over-fire on 473020156: 83 vs ~39;
   under-fire on 478110866: 47 vs ~80) reflect the un-refit shipped fit.
3. **Suprathreshold Vm amplitude is NOT scored** (M2 ceiling: NEURON 9.0.2 vs the
   original ~7.x reproduces spike *timing* but not amplitude; we score timing Γ only,
   on raw soma Vm — timing is offset-robust). Subthreshold Vm RMSE not used as a
   pass/fail channel, per the B1/REVIEW discipline.
4. **Compute-bounded dt/window** (0.025 ms, [9,21] s clip) applied identically to all
   models; the AdEx/passive/ceiling/MDE are the exact B1 numbers on the same epoch.
5. **314642645** nominal win is inside its noisy-ceiling regime (see §2 ※).

## 5. HONEST VERDICT — is the biophysical / morphology model class worth it? **QUALIFIED YES (cre-line-dependent); not a uniform win.**

For **excitatory (Nr5a1/Rorb) and Pvalb** cortical neurons, the all-active
multi-compartment biophysical model — which uses the cell's morphology and a rich
conductance genome — **clearly out-reconstructs the reduced single-compartment AdEx**
on held-out frozen-noise spike timing: +0.123 Γ (CI [+0.046,+0.231], 6/6 positive),
reaching ~80% of each cell's trial-to-trial reliability ceiling vs AdEx's ~42%. The
morphology/biophysics **earn real held-out predictive fidelity** on these classes.

For **Htr3a (5HT3a) interneurons**, the shipped all-active model **underperforms** the
individual-fit AdEx (−0.08 Γ, 0/2) — the richer, un-refit model class is **not worth
it** there. Consequently the **pre-registered all-9 aggregate (+0.067) is positive but
its CI includes zero** — the biophysical model class is worth it *for some cell
classes, not uniformly*, and the result is **not a clean across-the-board win**.

**Scope.** Single-cell, somatic, frozen-noise spike timing; model-class fidelity, not
individual specificity; mouse cortical cells; NEURON-9 timing (not amplitude). **Not**
a circuit, in-vivo, longitudinal, whole-brain, identity, or consciousness claim.

**Required before any promotion (do NOT promote from this file):** (a) independent
adversarial review of the all-active pipeline (axon-stub, dt/window, junction/offset
convention, the noisy-ceiling cells); (b) a **pre-registered confirmation** of the
cre-line split (more Htr3a + more excitatory/Pvalb cells) before any
"model-class-worth-it-for-class-X" claim; (c) note that this remains **model-class**
fidelity — an individual-refit all-active leg would be needed for any
individual-specificity statement. No ORKB claim is registered.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

## INDEPENDENT RESULT REVIEW — GO (scoped DESCRIPTIVE claim only), 2026-11-27
Reviewer verified: B1 reuse exact (0 mismatches), Γ metric symmetric, pipeline sound (NEURON sims not independently re-run — one honest limit). **This is the first OBRI reconstruction positive that does NOT collapse under the obvious control** (refit asymmetry runs AGAINST the all-active; subgroup survives dropping its dominant cell: Δ+0.073 CI[+0.029,+0.109] 5/5; structure is "only the 2 Htr3a negative, all 7 non-Htr3a positive incl Sst Δ+0.109 CI[+0.040,+0.207]"). A-priori plausible (Allen fits capture excit/Pvalb well, Htr3a/VIP-like poorly). But n=2 Htr3a + 7/9 sign-p≈0.09 → hypothesis, not established.
**PROMOTABLE (descriptive, scoped — verbatim):** "On 9 mouse cortical somatic cells (held-out frozen-noise spike timing, Γ), Allen's shipped per-cell all-active multi-compartment model (feature-optimized, NOT refit to the noise data) reconstructs timing about as well as a noise-refit reduced AdEx overall (mean Δ=+0.067, CI [−0.009,+0.158], unresolved). A post-hoc cre-line split shows all 7 non-Htr3a cells positive (excit+Pvalb Δ=+0.12 CI[+0.05,+0.23] 6/6; robust to dropping the dominant cell) while both Htr3a are negative — a hypothesis, not established. Model-class/morphology fidelity only; individual-specificity 0%; timing not amplitude; not a circuit/in-vivo/identity claim."
**MUST NOT claim** (until the 2 follow-ups): biophysical MODEL CLASS > reduced class (refit-confounded); established Htr3a-vs-rest cre-line effect (post-hoc, n=2).
**Required before strong/ORKB claim:** (1) pre-registered cre-line confirmation on NEW cells; (2) REFIT-MATCHED control (refit all-active to Noise-1, OR handicap AdEx to a generic/population fit) → clean model-class test. **(2) launched now (data-in-hand).**
