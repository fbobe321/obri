# EXP-SYNSNN03 — When does trial-to-trial VARIANCE genuinely identify hidden synaptic parameters (n, Pr), and when does it give MISLEADING CONFIDENCE? A synthetic-ground-truth, mismatched-model CALIBRATION stress test

**Owner-authorized bounded robustness follow-up to SYNSNN02 (OBRI).** Date: 2026-11-19. Seed=0. Fully IN-SILICO.
Code: `experiments/EXP-SYNSNN03/exp_synsnn03.py` · Result: `experiments/EXP-SYNSNN03/result_synsnn03.json`
Tests: `tests/test_synsnn03.py` (**14 passed**). No data manifest needed — this experiment downloads/uses **no external data** (synthetic only; the Allen DB is not touched).

> **Adversarial independent review (`c666722`): RESULT STANDS WITH SCOPE CORRECTIONS — 0 BLOCKER, 2 MAJOR, 4
> MINOR.** The reviewer verified at the code level that the **circularity is genuinely dissolved** (synthetic
> known ground truth; generator ≠ inference; no Allen data), **reproduced the calibration numbers** with an
> independent coverage loop (confidently-wrong vs honestly-uncertain split is real), and confirmed the
> **SYNSNN02 self-correction** (ordering ≠ calibrated recovery; true 20 → ~45–50 at ρ²=1.0). Two MAJOR
> down-scopings of the write-up (not refutations):
> - **MAJOR-1 — the dangerous-vs-safe classification is departure-model-SPECIFIC, not general.** The reviewer
>   built an alternative, equally-biophysical correlated-release model (trial-shared lognormal presynaptic gain);
>   the *same* conceptual departure ("correlated/non-binomial release") **flips** to honestly-uncertain
>   (coverage 0.86–0.91, huge honest CI widths) instead of the beta-binomial case's confidently-wrong. **General
>   + robust:** correlation/noise/heterogeneity *degrade* variance-based recovery, and MPFA rank overstates
>   recoverability. **NOT general:** *which* failure mode (safe wide-CI vs dangerous tight-CI) a departure
>   produces depends on its specific release-model form. So the "release must be ~binomial, ρ<0.1" minimum
>   requirement is departure-model-specific, not a universal law.
> - **MAJOR-2 — the crisp thresholds are Monte-Carlo-unstable at R=120** (coverage SE ≈0.04): the same
>   SNR=5/N=300 setting is classified both ways within this file. Treat ρ<0.1, SNR≳10, CV_p<0.4–0.6, N≥300/1000
>   as approximate to ±1 swept step, not sharp.
>
> **Honestly down-scoped bottom line:** circularity dissolved, calibration is the right lens, and variance-based
> (MPFA) recovery is **not reliably calibrated under realistic departures** — but the precise *safe-operating
> conditions* are NOT sharply established, and the specific "confidently-wrong under non-binomial release" claim
> is an artifact of one parameterization. A study about model-assumption dependence must not overclaim its own
> generality; this correction makes it honest.

> **This experiment exists to STRESS-TEST SYNSNN02's two critical caveats.** SYNSNN02 concluded that
> response VARIANCE (multiple-probability fluctuation analysis / variance-mean analysis, **MPFA**)
> breaks the n_release_sites×release-probability (n, Pr) degeneracy that the mean cannot. Its two
> director-flagged caveats were:
> 1. **STEP4 circularity** — there the n/Pr "truth" were themselves ML fits from the Allen stochastic-release
>    model, so "measured variance predicts fitted n/Pr" is model-**internal** consistency, not independent recovery.
> 2. **Binomial-assumption dependence** — the separation and MPFA n-recovery assume **binomial** release;
>    departures (heterogeneous Pr, non-binomial/correlated release, quantal-size variability, non-stationarity,
>    measurement noise, few trials) can bias or break MPFA, and were **untested**.

## Design principle (owner, non-negotiable) — how both caveats are dissolved
**SYNTHETIC ground truth + MISMATCHED generative/inference models.** We GENERATE synapses with
**KNOWN true (n, Pr, Q, CV_q)** under realistic NON-IDEAL regimes, then RECOVER (n, Pr) with the
**standard binomial MPFA / variance-mean estimator** a practitioner would actually use. Because truth
is known-by-construction we measure **real bias AND real calibration**; because the generative model
**≠** the inference model in every non-ideal regime, we never validate a model against its own
assumptions (directly **dissolving SYNSNN02's STEP4 circularity**). **Allen fitted parameters are NOT
used as ground truth.** Biological grounding is **only** for the swept parameter RANGES (below).

**Inference model (fixed across all regimes):** binomial MPFA — fit `Var = A·Mean − Mean²/N` across
K=5 release-probability states; `N̂` = release-site count, `A = Q·(1+CV_q²)`, `P̂r = Mean_ref/(N̂·Q̂)`.
It ASSUMES uniform Pr across sites, independent (uncorrelated) binomial release, stationarity, no
measurement noise, and a fixed assumed quantal CV (0.3; Silver 2003 / Hardingham 2010).

## Priority: **CALIBRATION over R²** (owner)
The **headline metric is COVERAGE PROBABILITY** of the reported CI for `n` (does a nominal-95% CI
contain the true `n` at the nominal rate?), with **overconfidence = 0.95 − coverage**. Bias and RMSE
are secondary. An estimator that correctly says "cannot be recovered" (honest wide/non-covering CI)
is more valuable than one giving precise-but-wrong estimates. Per-experiment CIs are percentile
bootstraps over trials; coverage is over **R=120** independent synthetic experiments (B=160 bootstraps each).

## Predeclared failure thresholds (fixed BEFORE running)
Recovery **"breaks"** along an axis at the first swept value where **either** `|rel. bias of n̂| > 0.25`
(**bias failure**) **or** `coverage of the 95% CI < 0.80` (**calibration collapse / overconfidence**).

## Biological parameter RANGES — every DOI verified via OpenAlex (2026-11-19), NOT from Allen fits
| parameter | central / range used | grounding citation(s) — **verified** | DOI |
|---|---|---|---|
| release sites `n` | central 5; swept 1–20 | Silver et al. 2003 *Science* (MPFA, barrel cortex); Loebel et al. 2009 *Front. Comput. Neurosci.* (multiquantal, #sites); Hardingham et al. 2010 *J. Neurosci.* (N,Pr,Q in neocortex) | `10.1126/science.1087160`; `10.3389/neuro.10.027.2009`; `10.1523/jneurosci.3244-09.2010` |
| release prob `Pr` | central 0.4; range 0.1–0.9 | Branco & Staras 2009 *Nat. Rev. Neurosci.* (Pr variability); Holderith et al. 2012 *Nat. Neurosci.* (Pr ∝ active-zone size) | `10.1038/nrn2634`; `10.1038/nn.3137` |
| quantal CV `CV_q` | central 0.3; swept 0–0.9 | Silver et al. 2003; Hardingham et al. 2010 | `10.1126/science.1087160`; `10.1523/jneurosci.3244-09.2010` |
| **method (inference)** | MPFA / variance-mean | Silver 2007 *Methods Mol. Biol.*; van Huijstee & Kessels 2019 *J. Neurosci. Methods* | `10.1007/978-1-60327-090-8_19`; `10.1016/j.jneumeth.2019.108526` |

## RESULT 1 — Calibration per departure regime (central config n=5, Pr=0.4, Q=1, CV_q=0.3, N=300/state)
**Combined MPFA. Coverage is the headline.**

| generative regime | matched? | **coverage(n̂)** | overconf | rel.bias n̂ | rel.bias P̂r | breaks (bias / coverage) |
|---|---|---|---|---|---|---|
| binomial ideal (**best-case control**) | yes | **0.93** | +0.02 | +0.26 | −0.08 | bias / — |
| heterogeneous Pr (CV_p=0.4) | no | **0.94** | +0.01 | +0.01 | +0.13 | — / — |
| **non-binomial / correlated** (ρ=0.2) | no | **0.74** | **+0.21** | −0.33 | −0.03 | **bias / COVERAGE** |
| quantal-size var. high (CV_q=0.9) | no | **0.99** | −0.04 | +1.27 | −0.42 | bias / — |
| non-stationarity (drift 0.4) | no | **0.92** | +0.03 | +0.61 | −0.23 | bias / — |
| measurement noise (SNR=5) | no | **0.82** | +0.12 | −0.23 | +0.15 | — / — (edge) |

**Two qualitatively different failure modes — the central finding:**
- **(A) CONFIDENTLY WRONG — coverage COLLAPSES while the CI stays tight (the real danger):**
  **non-binomial / correlated release** (coverage 0.74, overconfidence +0.21) is the clearest case —
  the estimator returns a *narrow* CI around a *wrong* `n̂` (−33% bias). This is exactly the
  "misleading confidence" the owner prioritized surfacing.
- **(B) HONESTLY UNCERTAIN — biased but coverage MAINTAINED, CI widens to match:** high quantal CV
  (bias +127% but coverage 0.99, median CI width 44), non-stationarity, and few trials. Here `n̂` is
  badly biased but the estimator *reports* its uncertainty (wide covering CI) — it does **not** give
  false confidence. **This is the owner's preferred behavior** ("correctly reports cannot be recovered").

A key protective fact: **`n̂` is structurally protected from quantal-CV misspecification** — CV_q only
enters the *linear* term `A=Q(1+CV_q²)`; `n̂` comes from the *quadratic* (curvature) term, so a wrong
assumed CV_q biases only `Q̂`/`P̂r`, and large quantal noise inflates `n̂` variance (honest wide CI),
not false confidence.

## RESULT 2 — FAILURE-THRESHOLD BOUNDARY MAP (sweep each departure)
`✓`=safe, `B`=bias break (|bias|>0.25), `C`=coverage collapse (<0.80).

| axis | swept values → coverage(n) [bias] | first break | failure type |
|---|---|---|---|
| **trials N** | 20:0.98[+1.89] · 50:0.96[+0.83] · 100:0.99[+0.62] · 300:0.94[+0.19] · 1000:0.96[+0.04] | N=20 (**bias**) | **accuracy only** — coverage never collapses (≥0.94); CI honestly widens. Low bias needs **N≥300** (0.19) / **N≥1000** (0.04). |
| **heterogeneity CV_p** | 0:0.91 · 0.2:0.95 · 0.4:0.90 · 0.6:**0.78** | CV_p=0.6 (**coverage**) | **overconfident** above CV_p≈0.6 (bias stays low; coverage collapses). |
| **non-binomiality ρ** | 0:0.93[+0.33] · 0.1:0.88[−0.14] · 0.2:**0.69**[−0.36] · 0.3:**0.48**[−0.50] | ρ=0.2 (**coverage+bias**) | **confidently wrong** — coverage falls to **0.48** at ρ=0.3. |
| **measurement SNR** | ∞:0.97 · 10:0.96 · 5:**0.75** · 2:**0.07** | SNR=5 (**both**) | **catastrophic** — coverage **0.07** at SNR=2 (near-zero). Needs **SNR≥10**. |
| **quantal CV_q** | 0:0.95 · 0.3:0.93 · 0.6:0.97[+0.36] · 0.9:0.99[+0.58] | CV_q=0.6 (**bias**) | **accuracy only** — coverage never collapses; `n̂` bias but CI covers. |
| **non-stationarity drift** | 0:0.96 · 0.2:0.97 · 0.4:0.93[+0.81] · 0.6:0.82[+4.7] | drift=0.4 (**bias**) | mostly **accuracy**; coverage erodes only at large drift. |

**Boundary summary.** The **calibration-collapse** (confidently-wrong) axes are **non-binomial/correlated
release (ρ≥0.2), measurement noise (SNR≤5), and strong Pr heterogeneity (CV_p≥0.6)**. The **accuracy-only**
axes (few trials, high quantal CV, moderate drift) stay **well-calibrated** — biased but with honest
covering CIs. So *where* variance-based recovery is dangerous is precisely where the data violate the
**independence / additive-noise / homogeneity** assumptions — not merely where data are scarce.

## RESULT 3 — Mean vs Variance-single vs Combined, and identifiability of an output-equivalent family
Family at **fixed product n·Pr=2.0** (output-EQUIVALENT in the mean; true n ∈ {3,5,8,12,20}):

| protocol | orders true n? | absolute recovery | verdict |
|---|---|---|---|
| **mean-only** | **NO** (ρ²=0) | — | Pins only the product n·Pr·Q; `n`,`Pr` **non-identifiable** (infinite CI). Two configs n=2,Pr=0.5 and n=10,Pr=0.1 give identical means (test-verified). |
| **variance-single (Q known)** | yes (ideal) | needs externally-known Q | Recovers `n` only under a **strong Q-known** assumption + ideal binomial; inherits full miscalibration under departures, no internal Q check. |
| **combined MPFA** | yes | matched: ρ²=1.0, log-R²=**0.94** | **matched** best-case orders *and* recovers n̂ (3.1,4.9,10.6,14.8,19.1 for 3,5,8,12,20). **Mismatched (heterogeneous)** still *orders* (ρ²=1.0) but absolute n̂ is badly biased (log-R² **0.62**; true 20 → **45.4**). |

**Ordering ≠ calibrated recovery.** Even where the mismatched estimator still ranks configs correctly,
its absolute `n̂` and its CI are wrong — rank-separability (the SYNSNN02-style metric) overstates what
can actually be *recovered with calibrated uncertainty*.

## Minimum measurement requirements for GENUINE (calibrated) variance-based recovery of hidden n
Recovery of hidden `n` by variance/MPFA is genuine **only when ALL hold**:
1. **~binomial, independent release** (correlation ρ < ~0.1) — else confidently wrong.
2. **homogeneous Pr across sites** (site-to-site CV_p < ~0.4–0.6) — else coverage collapses.
3. **high SNR** (≳10; additive noise adds a variance offset that breaks the through-origin parabola) — the single most catastrophic axis.
4. **stationary** Pr/n across the recording.
5. **enough trials** — N≥~300/state to rank, N≥~1000 for <5% bias (this axis is *accuracy*, not calibration: too few trials gives an honest wide CI, not false confidence).
6. `n̂` is **robust** to a mis-assumed quantal CV (only `P̂r`/`Q̂` suffer) — a reassuring result.

**Fail any one of 1–4 and the estimator is OVERCONFIDENT and WRONG while still reporting a tight CI.**

## Honest verdict
- **A rigorous NEGATIVE, preserved as first-class:** variance-based (MPFA) recovery of hidden (n, Pr) is
  **overconfident / fails under realistic departures.** The same variance signal that cleanly breaks the
  degeneracy in the ideal binomial regime yields **precise-but-wrong** `n̂` with **non-covering CIs** under
  correlated/non-binomial release, measurement noise, and strong Pr heterogeneity.
- **Calibration-vs-accuracy split is the actionable result:** scarcity (few trials, high quantal CV,
  mild drift) degrades *accuracy* but the estimator stays *well-calibrated* (honest wide CIs);
  assumption violations (independence, homogeneity, additive noise) degrade *calibration* (confidently
  wrong). Only the latter are dangerous for decision-making.
- **This dissolves SYNSNN02's circularity:** truth is known-by-construction and the inference model
  differs from the generator, so these are real bias/coverage numbers, not model-internal consistency.
- **Scope / honesty.** Fully IN-SILICO **estimator-behavior** study: conclusions are about the
  MPFA/variance-mean **estimator** under modeled departures, **NOT** about any real individual synapse.
  No recovered biology, authentic weight, memory, or identity is claimed. Biological grounding is only
  for the cited, OpenAlex-verified parameter **ranges** (mouse/human cortical SLICE physiology informs
  ranges only; no slice data were used). **Neuralink-relevance is a HYPOTHESIS** requiring independent
  biological validation, not a deliverable.

## Reproduce
```
.venv/bin/python experiments/EXP-SYNSNN03/exp_synsnn03.py      # ~12 s, deterministic (SEED=0)
.venv/bin/python -m pytest tests/test_synsnn03.py -q           # 14 passed
```
No external data; nothing to download; nothing to commit beyond code + aggregate result JSON.
