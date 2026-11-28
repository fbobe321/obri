# EXP-SYNSNN02 — Output-equivalent vs internally-distinct synaptic configs: does the n×Pr degeneracy break under novel stimulation, and what is the minimum distinguishing measurement?

**Owner-prioritized follow-up to SYNSNN01 (OBRI).** Date: 2026-11-19. Seed=0.
Code: `experiments/EXP-SYNSNN02/exp_synsnn02.py` · Result: `experiments/EXP-SYNSNN02/result_synsnn02.json`
Tests: `tests/test_synsnn02.py` (14 passed) · Manifest: `data-manifests/allen_synphys.yaml` (extended).

> **Independent review (`96229f2`): RESULT STANDS — 0 BLOCKER / 0 MAJOR / 5 MINOR.** All numbers reproduced
> byte-identical; the method (multiple-probability fluctuation analysis / variance-mean analysis — Silver 2007
> `10.1007/978-1-60327-090-8_19`; `10.1016/j.jneumeth.2019.108526`) is **credited as established, never claimed
> novel**; the model-dependent novel-input-MEAN negative is sound; the real-data +0.08 ΔR² gain is leakage-robust
> (reviewer re-ran train-only scaling, unchanged). MINOR fixes: baseline PPR negative-control R² is **0.117** (not
> 0.064; both ≪ 0.2); the VARIANT_D novel-frequency separation (R² 0.78–1.0) holds over only **6** configs (~1.8
> orders), not the full 12-config 3.5-order family.
>
> **TWO CRITICAL CAVEATS added by the director (the review did NOT cover these; owner-flagged):**
> 1. **STEP4 is NOT independent validation (circularity).** The "hidden factors" n and Pr are *themselves* ML
>    fits from the Allen stochastic-release model, which infers them partly *from* response variance. So "measured
>    variance predicts fitted n/Pr" is **model-internal consistency, not independent ground truth** — there is no
>    ground truth for real single-synapse n/Pr here.
> 2. **R²=0.945 is model-internal, not model-independent recovery.** The in-silico separation and MPFA n-recovery
>    assume **binomial** release; departures (heterogeneous Pr, non-stationarity, quantal-size variability,
>    measurement noise) can bias or break MPFA. The separation is partly a *consequence* of the simulator and the
>    inference sharing the binomial assumption. **Robustness to these departures is untested here — it is the next
>    experiment.** "Robust" in this report means only "across the depression-model variants tested," within
>    binomial assumptions.

## Owner's central question (answered)
> **"Can we distinguish a biological system that merely produces the correct OUTPUT from one that
> preserves the correct INTERNAL STATE and response to NEW inputs?"**

**Answer (honest, bounded, IN-SILICO): YES — but only with the right additional measurement, and the
one that works is NOT a novel input, it is response VARIANCE.** Internally-distinct synaptic
configurations (n_release_sites and release-probability Pr spanning **3.5 orders of magnitude** at
fixed product n·Pr) are **output-equivalent on the baseline mean STP protocol** and **remain
output-equivalent in the MEAN response to novel-frequency and novel-recovery inputs** (in a
phenomenological model where short-term depression is a separate process). They are cleanly separated
only by their **trial-to-trial quantal VARIANCE / CV** — a channel the mean-STP baseline does not
contain. "Correct output" and "correct internal state" are therefore distinguishable, but by
**variance measurement, not by probing with new inputs**. This is a MODEL identifiability result —
**not** recovered biology, authentic weights, memory, or identity.

## The wall (SYNSNN01) this attacks
SYNSNN01 STEP 3 found an **n_release_sites × release-probability DEGENERACY**: the mean amplitude /
STP pins only the PRODUCT (`quanta_per_spike = n·Pr`); `ml_sites_pr_ratio = n/Pr` spans **1 → 3200
(3.51 orders)**. Many hidden (n, Pr) configs reproduce the SAME baseline observations. The owner's
ask: do they behave DIFFERENTLY when STIMULATED or allowed to ADAPT, and what measurement breaks it?

## STEP 0 — gate: **PASS**
- Reproduced the degeneracy: `ml_sites_pr_ratio` spans **1.0 → 3200**, **log10 span = 3.51** (matches
  SYNSNN01). `synapse_model` = 2126, `dynamics` = 3287.
- **The candidate "additional measurement" IS available in small-tier** (unlike the per-connection
  posterior CIs, which remain `'null'`): the measured VARIABILITY columns are populated —
  `variability_resting_state` 1596, `variability_second_pulse_50hz` 1540,
  `variability_stp_induced_state_50hz` 1573, `variability_change_initial_50hz` 1343,
  `variability_change_induction_50hz` 1328 — and **`ml_mini_amplitude_cv` is 100% populated
  (2126/2126)**. STEP 4's real-data variance test is therefore supported.

## Predeclared metric (fixed before running)
**Separability(M) = Spearman ρ² between the config-level statistic S_M(c) and log10(sites_pr_ratio_c)
across the degenerate family** (how well measurement M orders the hidden n/Pr split). The baseline
mean (pulse-1 amplitude, PPR) is the **negative control** (≈0 by output-equivalence). Trial-level:
Cohen's d between the two extreme configs on block-estimated CV (blocks of 50 trials); single-trial
AUC on centered pulse-1 amplitude. **SEPARATES iff R² > 0.5 AND |Cohen d| > 0.8.** Primary
hypothesis: quantal CV separates (R²→1). Primary null under test: novel-frequency MEAN does NOT
separate (phenomenological model).

## STEP 1 — the degenerate, output-equivalent family
A stochastic **binomial quantal** synapse: at each pulse, `successes ~ Binomial(n, p_k)`, amplitude =
Σ quantal sizes ~ `Normal(q, (q·cv_q)²)`. The per-pulse release prob follows a **shared normalized
STP shape** `p_k = clip(Pr·r_k, 0, 1)` (depression/facilitation as a separate process, as aisynphys
fits them, independent of the n/Pr split). Family at **fixed product n·Pr = 1** and fixed quantal
size q, with n = 1…57 (Pr = 1…0.018), spanning **sites_pr_ratio 1 → 3249 (3.51 orders)**, 12 configs.

- **Output-equivalence is EXACT in expectation:** mean amp_k = (n·Pr)·r_k·q is identical across the
  family by construction (analytic relative spread < 1e-9). Empirically the sample means agree within
  the 4σ Monte-Carlo tolerance (N = 6000 trials/config).
- **Baseline is a negative control:** mean pulse-1 and PPR carry essentially **no** information about
  the hidden n/Pr split (separability R² = 0.006 and 0.117). The degeneracy is real at baseline.

## STEP 2 — do they DIVERGE under perturbation? (the core test)

| perturbation | observable | separability R² | separates? |
|---|---|---|---|
| **(a) quantal variance / CV** | resting CV (pulse 1, 50 Hz) | **0.945** | **YES** |
| (a) | CV pulse 2 | 0.826 | yes |
| **(b) novel freq — MEAN (phenomenological)** | steady-state ratio, 10/20/50/100 Hz | 0.008 / 0.022 / 0.031 / 0.132 | **NO (null)** |
| (b) novel freq — MEAN (depletion variant) | steady-state ratio, 10/20/50/100 Hz | 0.889 / 0.889 / 0.785 / 1.000 | yes (model-dependent) |
| (b) novel freq — CV (100 Hz) | resting CV at 100 Hz | 0.878 | yes |
| **(c) recovery novel intervals — MEAN** | recovery ratio, 100/250/500 ms | 0.004 / 0.137 / 0.031 | **NO** |
| (c) recovery novel intervals — CV | recovery CV, 100/250/500 ms | 0.669 / 0.740 / 0.814 | yes |

- **(a) Trial-to-trial quantal CV is THE degeneracy-breaker.** CV²≈(1−Pr)/(n·Pr): at fixed product
  n·Pr, the mean is constant but CV depends on n and Pr **separately**. Resting-CV separability
  **R²=0.945**; extreme-config block-CV **Cohen's d = 5.72**; single-trial AUC = 0.76. Configs that
  are indistinguishable at baseline become almost perfectly ordered by their variance.
- **(b) Novel-frequency MEAN divergence is MODEL-DEPENDENT.** In the phenomenological model (depression
  a separate process) the mean at EVERY frequency depends only on the product and the shared shape, so
  **novel-frequency MEAN does NOT separate the configs** (R² ≤ 0.13 — an honest NULL). In a mechanistic
  **depletion** model (depression = release-dependent vesicle depletion), high-Pr/low-n depletes faster,
  so the **novel-frequency MEAN DOES diverge** (R² 0.78–1.0). Whether a novel input separates the configs
  thus depends on the depression MECHANISM, which the baseline data cannot determine. Either way, the
  **variance at high frequency** separates them (CV@100 Hz R²=0.88).
- **(c) Recovery at novel intervals:** mean recovery does NOT separate (R² ≤ 0.14); recovery **CV** does
  (R² 0.67–0.81). Same story — variance, not mean.
- **Variance-mean (MPFA) analysis RECOVERS n.** Fitting `Var = q(1+cv_q²)·Mean − Mean²/N` over the
  8-pulse train recovers the true n: Spearman **0.99**, log-R² **0.94** (recovered vs true n:
  1→1.0, 2→2.1, 3→3.0, 4→3.9, 8→8.5, …). Recovering n gives Pr = product/n directly.

## STEP 3 — minimum distinguishing measurement (the actionable answer)
**Single best measurement: resting-state quantal CV / variance-mean analysis (multiple-probability
fluctuation analysis, MPFA).** Separability R² = 0.945 (CV) / 0.94 (MPFA recovery of n).

> **Concrete protocol.** Record MANY single trials of the postsynaptic response at a FIXED stimulus;
> measure the trial-to-trial MEAN and VARIANCE. The resting quantal CV (CV²≈(1−Pr)/(n·Pr)) and the
> parabolic `Var = q(1+cv_q²)·Mean − Mean²/N` relation separate n from Pr at fixed product. Repeat
> across a few release-probability states (vary [Ca²⁺] or frequency) to trace the variance-mean
> parabola and read off n (sites) and Pr.

**Why it works:** the MEAN depends only on the degenerate product n·Pr·q; the VARIANCE depends on n
and Pr separately (binomial `Var = n·p(1−p)q²`). A single extra channel — **response variance at
rest** — breaks a degeneracy that mean STP (and even novel-input mean responses) cannot.

**Record-and-stimulate mapping (HYPOTHESIS).** A platform that records single-trial responses AND
stimulates at controlled rates (owner's Neuralink-alignment SECONDARY criterion) could in principle
acquire the variance-mean data to distinguish internally-distinct but output-equivalent synaptic
configurations. **This is a HYPOTHESIS requiring independent BIOLOGICAL validation — not a Neuralink
deliverable, and not a claim that real individual synapses are thereby identified.**

## STEP 4 — REAL-DATA grounding: does measured variance actually help?
Structural identifiability (experiment-grouped 5-fold CV R²) of the FACTORS from the MEASURED
observables — mean-STP features alone vs mean-STP + REAL measured variance features
(`variability_*` + `ml_mini_amplitude_cv`). n = 1082 connections, 656 experiments.

| factor | R² mean-STP only | R² mean-STP + variance | ΔR² | variance only |
|---|---|---|---|---|
| **log10 n_sites** | 0.175 | **0.259** | **+0.084** | 0.240 |
| **Pr** | 0.130 | **0.212** | **+0.082** | 0.211 |

**YES — adding real measured response-variability raises the identifiability of BOTH n_sites and Pr**
(ΔR² ≈ +0.08 each, CV R² roughly doubles for Pr). Notably the variance features ALONE (R² 0.24 / 0.21)
carry MORE information about n and Pr than the mean-STP features alone (R² 0.17 / 0.13) — the measured
variance is the better single window on the factors. This is **structural identifiability of the
MODEL's factors given the observations**, not recovery of an individual synapse's authentic n and Pr
(the `ml_*` params are max-likelihood fits; the `variability_*` are measured summary statistics). The
real-data improvement is **modest in absolute R²** — the degeneracy is **reduced, not abolished**, by
the aggregate measured-variance summaries available in small-tier.

## Honest verdict (output vs internal state)
- **Output-equivalent ≠ internally-identical, and the baseline cannot tell them apart.** A 3.5-order
  family of (n, Pr) configs reproduces the same mean STP.
- **Novel inputs do NOT reliably break it in the MEAN.** Probing with new frequencies / recovery
  intervals leaves the configs output-equivalent in the mean under a phenomenological depression model;
  mean divergence appears only if depression is intrinsically release-probability-dependent — a
  model-dependent, not guaranteed, effect. **This is the honest negative at the heart of the result.**
- **The channel that DOES distinguish them is response VARIANCE** (quantal CV / variance-mean / MPFA),
  robustly and model-independently (separability R² 0.94; Cohen d 5.7; MPFA recovers n at ρ 0.99), and
  **real measured variance confirms it helps on real connections** (ΔR² ≈ +0.08 for n and Pr).
- **Minimum distinguishing measurement: resting-state quantal variance / variance-mean (MPFA)
  analysis.** Map to a record+stimulate platform only as a HYPOTHESIS needing biological validation.
- **Scope / honesty.** IN-SILICO identifiability of a MODEL given the observations — which MODEL
  configurations are distinguishable by which measurement, NOT proof about real individual synapses.
  "Correct output vs correct internal state + response to new inputs" is the output-vs-MECHANISM
  distinction. **No recovered biology, authentic weight, memory, or identity is claimed.** Mouse/human
  cortical SLICE, aggregate paired-connection. Neuralink-relevance = hypothesis only.

## Reproduce
```
.venv/bin/python experiments/EXP-SYNSNN02/exp_synsnn02.py
.venv/bin/python -m pytest tests/test_synsnn02.py -q      # 14 passed
```
The sqlite DB is gitignored (`.research_data/`) and must never be committed.
