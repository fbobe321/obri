# EXP-NF01 — Biological Neuron Functional Validation

**Date:** 2026-11-08 · **PRD:** v1.4 Workstream A (+ V-043 follow-up) · **Evidence:** `biological_recording` (human)
**Cell:** 676839274 (human, DANDI 000023 Allen Patch-seq) · passive Rin ≈ 102 MΩ, τ ≈ 15 ms, Vrest −75.5 mV
**Experiments:** `experiments/EXP-NF01/`, `experiments/EXP-NF03/`, `experiments/V-043/`

> Reproducing a neuron's response is **electrical/functional predictive fidelity
> under the tested conditions**, NOT cellular or biochemical equivalence (PRD §12).

> **Fitting-method correction (important).** The spiking-model fits originally used
> `least_squares` on an integer spike-count objective, whose numerical gradient is
> zero almost everywhere — so the optimizer never moved from its seed and the
> models were *reference-parameterized, not fitted*. All numbers below use a
> derivative-free **differential-evolution** fit (`projectv/validation/fitting.py`,
> tested). This corrected one earlier conclusion: with proper fitting, AdEx **does**
> capture this cell's spike-frequency adaptation (the apparent "adaptation gap" was
> a fitting artifact). See V-043.

## Central question

Given a subset of one human neuron's recordings, how accurately can we predict its
response to **previously unseen stimulation**? Three whole-protocol held-out tests,
each interpreted against a **biological repeatability ceiling** from byte-identical
repeats (PRD §4.4). Models: passive → LIF → AdEx (numpy reference ladder); HH
with squid kinetics was shown (NEURON_ENGINE.md) to mispredict without human
kinetics and is not re-run (PRD §4.2).

## TEST A — in-range spiking + functional battery (held-out long-square levels)

Interleaved split (train 6, hold out 5), differential-evolution fit.

| model | params | held-out count err | Γ (timing) | fire/no-fire acc | adaptation (bio/model) |
|---|---|---|---|---|---|
| passive | 0 | 9.0 | 0.00 | 0.20 | 0.70 / — |
| LIF | 3 | 2.0 | 0.084 | 0.60 | 0.70 / ~0 |
| **AdEx** | 6 | **2.0** | 0.095 | **0.80** | 0.70 / **0.73** |
| baseline: nearest-amplitude lookup | — | **1.0** | — | — | — |
| baseline: predict no spikes | — | 9.0 | — | — | — |
| **biological ceiling** (repeated levels) | — | count CV **0.014** | **Γ 0.273** | — | — |

**Findings (honest):**
1. **A trivial nearest-amplitude lookup (count err 1) is still marginally better
   than the fitted mechanistic models (err 2)** on in-range held-out counts —
   mechanism roughly *matches* dense-ladder interpolation but does not beat it. The
   value of mechanism is **generalization** (Tests B/C), not in-range interpolation
   (PRD §2.1).
2. **Spike timing is limited by biology.** Even *identical* repeated stimuli
   reproduce timing only at **Γ = 0.273**; the models reach Γ ≈ 0.08–0.10 — below
   the ceiling (genuine model limitation), but the ceiling caps what is achievable.
   Spike **counts** are highly reproducible (CV 0.014) — a fair target.
3. **Adaptation is captured once properly fit:** AdEx within-sweep ISI-adaptation
   **0.73 ≈ bio 0.70** (the earlier 0.22 was a fitting artifact). No new mechanism
   is needed for adaptation on this cell.
4. **Fire/no-fire is right 80% of held-out** for AdEx (improved with proper fit).

## TEST B — novel stimulus class, subthreshold (held-out naturalistic noise)

Passive model predicts the C1NSD1/C1NSD2 naturalistic-noise voltage trajectory (a
stimulus class never fitted; subthreshold in this cell). Ceiling = RMSE between the
two byte-identical noise repeats.

| quantity | value |
|---|---|
| passive-model voltage RMSE | **1.77 mV** |
| flat-Vrest null baseline RMSE | 10.65 mV |
| passive vs biological correlation | **0.999** |
| within-cell reproducibility ceiling (RMSE) | **0.206 mV** |

**Finding:** the passive RC model captures **99.9% of the subthreshold variance**
under a complex naturalistic input (6× better than the flat baseline). But the
correlation is **not** 99.9% fidelity: the 1.77 mV residual is **8.6× the 0.206 mV
biological noise floor** → real, reproducible subthreshold structure the passive
model misses. A diagnostic (V-043) shows the residual correlates with voltage
(corr 0.95), not with dV/dt (−0.05), implicating a **voltage-dependent outward
subthreshold conductance** — a hypothesis, not a fitted claim.

## TEST C — out-of-range stress case (held-out ramp), honest negative

Predict the ramp protocol, whose current ramps to **800 pA = 2.8× the training
max (290 pA)**. Reported as firing **rate**.

| model | predicted rate | biological rate |
|---|---|---|
| passive | 0.0 Hz | — |
| LIF | 26.2 Hz | — |
| AdEx | 23.0 Hz | — |
| **biology** | — | **0.51 Hz** |

Biological timing ceiling (2 identical ramps): **Γ = −0.01**, count CV 0.176.

**Finding:** simple models **over-fire ~45×** on the ramp — and this persists after
proper fitting and even though AdEx now captures step adaptation. The real cell
accommodates to near-silence (0.5 Hz); the models lack the accommodation /
firing-suppression this requires. (We do **not** assert this is depolarisation
block specifically — V-043 tests the accommodation hypothesis.) Separately, the
neuron's own ramp timing is irreproducible at 4 ms (ceiling Γ ≈ 0), so timing is
not a well-posed target on this protocol.

## V-043 — which mechanism closes the gaps on held-out data, without degrading?

`experiments/V-043/` compares, under the project lead's critical requirement
(improve held-out *without* degrading what works), three properly-fitted models;
the ramp is never used for fitting:

| model | held-out ramp | in-range count err | adaptation | closes ramp? | degrades in-range? |
|---|---|---|---|---|---|
| M1 AdEx (count fit) | 23.0 Hz | 2 | 0.73 | no | no |
| M2 AdEx (adaptation-aware fit) | 19.5 Hz | **4** | 0.66 | no | **yes** |
| M3 AdEx + adaptive threshold | 20.2 Hz | **1** | 0.68 | no | no |

(bio ramp 0.51 Hz; bio adaptation 0.70.)

**Conclusions:**
1. **The adaptation gap was a FITTING limitation, now resolved.** Count-fit AdEx
   already adapts (0.73 ≈ 0.70); the adaptation-weighted fit (M2) is unnecessary and
   *degrades* in-range counts. No new mechanism is justified for adaptation.
2. **No tested mechanism closes the ramp gap.** The adaptive-threshold
   accommodation mechanism (M3) *can* mechanistically suppress firing (unit-tested),
   and it does not degrade in-range (err 1, best), but fit **only to long-square
   step data** it does not select ramp-suppressing parameters (ramp 20 Hz ≫ 0.5 Hz).
   The accommodation behaviour is **not identifiable from step data** — closing the
   ramp gap needs ramp/accommodation-probing recordings in training (V-044), or a
   more tightly constrained mechanism. This is an **identifiability** result, fully
   consistent with the caution against assuming depolarisation block.

## V-044 — the ramp gap IS an identifiability problem (confirmed)

`experiments/V-044/` tests the V-043 hypothesis directly: if we **include a ramp in
training**, does the accommodation mechanism then predict a *held-out* ramp without
degrading steps? We fit the AdEx core to steps, then fit only the 2 accommodation
parameters (adaptive-threshold jump + recovery), steps-only vs steps+ramp1, and
evaluate on the held-out second ramp + held-out step counts.

| model | held-out ramp2 (bio 0.61 Hz) | held-out step err |
|---|---|---|
| AdEx (no accommodation) | 23.0 Hz | 2 |
| AdEx-AT, accommodation fit to **steps only** | 22.7 Hz | 2 |
| AdEx-AT, accommodation fit to **steps + ramp** | **0.79 Hz** | 8 |

**Findings:**
1. **Accommodation is identifiable from ramp data — the ramp gap closes.** With a
   ramp in training, the mechanism predicts the held-out ramp firing rate almost
   exactly (0.79 vs 0.61 Hz), vs 23 Hz without. This confirms V-043: the ramp
   over-firing was fundamentally a **data/identifiability** problem, not an absent
   mechanism. Fit to steps only, the accommodation parameters collapse to no effect
   (22.7 Hz) — steps genuinely cannot constrain them.
2. **But the mechanism trades off — robustly, across two mechanism forms.** Fitting
   accommodation to the ramp degrades held-out step counts. V-046
   (`experiments/V-046/`) fit all 8 **adaptive-threshold** params jointly to steps +
   ramp: predicts the held-out ramp (0.45 Hz) but degrades steps (err 8). V-047
   (`experiments/V-047/`) tested a *different* candidate — a slow **voltage-level-
   dependent inactivation** of spike generation (`simulate_adex_block_trace`), chosen
   because the ramp reaches far higher voltage (~800 pA) than any step (≤290 pA), so a
   voltage-gated block should spare steps. Joint fit: it too predicts the held-out
   ramp (**0.42** vs bio 0.61 Hz) but **still degrades held-out steps (err 9)**.

   | model | held-out ramp2 (bio 0.61 Hz) | held-out step err |
   |---|---|---|
   | AdEx (steps only) | 23 Hz | 2 |
   | +adaptive threshold, joint (V-046) | 0.45 Hz | 8 |
   | +voltage-dependent block, joint (V-047) | 0.42 Hz | 9 |

   **So the steps-vs-ramp tradeoff is fundamental across BOTH tested accommodation
   forms**: either mechanism can predict the held-out ramp, but only by degrading
   held-out step counts. A *single* added accommodation mechanism, fit jointly, cannot
   capture both this neuron's step f-I and its ramp accommodation. This mirrors the
   synapse track (V-040→V-045: no single mechanism form explains the depression
   residual) — in both, the **model form is the limit, and one extra mechanism trades
   off rather than resolving**. The likely resolutions are a multi-mechanism model fit
   to richer protocol data, or protocol-weighted fitting that separates the regimes —
   backlog V-048n.

**Part B — subthreshold outward rectifier: negative.** A 1-parameter
depolarisation-activated outward conductance, fit on subthreshold steps (g_rect ≈
11.8 nS), **worsens** held-out naturalistic-noise RMSE (1.77 → 5.05 mV) — it does
not generalize. The subthreshold residual's mechanism is not this simple rectifier;
the hypothesis needs a different (e.g. kinetic / properly voltage-gated) form.

## EXP-NF03 — adaptation & protocol-dependent repeatability ceiling (Workstream C)

**C1 — within-sweep adaptation:** bio ISI-adaptation 0.60 (late/early rate 0.80);
properly-fit AdEx now reproduces strong adaptation (≈ 0.73 ISI-adaptation,
consistent with V-043 M1) — correcting the earlier seed-based 0.22.

**C4 — biological functional variability (identical repeats), the key result:**

| protocol | repeat groups | spike-count CV | first-spike jitter | pairwise Γ (timing) |
|---|---|---|---|---|
| long-square (sustained) | 4 | 0.014 | 0.67 ms | **0.273** |
| triple-pulse (brief, strong) | 11 | **0.000** | **0.03 ms** | **1.000** |

**The biological repeatability ceiling is strongly protocol-dependent.** To brief
strong stimuli the neuron is **essentially deterministic** (Γ = 1.0) — there, a
model *could* predict spikes exactly and any failure is pure model error. To
sustained stimulation, late spikes accumulate jitter (Γ = 0.27) — timing is partly
irreducibly variable. So the Γ≈chance timing result is *not uniformly* model
failure; it depends on the protocol's own reproducibility. (This C4 result is
fit-independent — it concerns the biological repeats.)

## What this answers (PRD §2.1, §4.5)

For this human neuron, with proper fitting and biological ceilings:

- **In-range interpolation:** predictable; a lookup matches/edges out mechanism.
- **Novel subthreshold stimulus:** passive generalizes well (99.9% variance) but
  sits 8× above the biological floor → missing a voltage-dependent subthreshold
  conductance.
- **Adaptation:** captured by properly-fit AdEx (no new mechanism needed).
- **Novel out-of-range (ramp):** the dominant, robust gap — models over-fire ~45×;
  the accommodation needed is **not identifiable from the available step data**.
- **Timing:** bounded by a *protocol-dependent* biological ceiling (Γ 0.27
  sustained, 1.0 brief).

**For individual-neuron reconstruction (the uploading question):** faithfully
predicting a particular neuron's novel-stimulus responses needs (a) a mechanism for
active subthreshold conductances, (b) accommodation for strong input **and the
data to constrain it**, and (c) the per-protocol repeatability ceiling to know what
is even predictable. Measuring the right *protocols* is as important as the
mechanism — a recurring identifiability theme.

## Cross-cell robustness (cell 685740095)

Re-running on a second human cell replicates the qualitative negative: simple
models over-fire the out-of-range ramp. But that cell's naturalistic-noise sweeps
are *suprathreshold* (the subthreshold test does not apply) and it has only 2
repeated levels — so protocol suitability is cell-specific (PRD §3.1); 676839274
remains the clean full-battery cell.

## Deliverables / acceptance (PRD §13)

AC-1 (held-out benchmark + baselines, negatives preserved) ✅; AC-2 (measured vs
simulated, discrepancies exposed) ✅; AC-4 (fit/validation/eval separation;
plausibility ≠ held-out accuracy) ✅. Tests: `tests/test_functional_validation.py`,
`tests/test_fitting.py`, `tests/test_traces.py` (adaptive-threshold sim).

## Reproduce
```bash
.venv/bin/python experiments/EXP-NF01/exp_nf01_functional_benchmark.py
.venv/bin/python experiments/EXP-NF03/exp_nf03_adaptation_variability.py
.venv/bin/python experiments/V-043/exp_v043_richer_neuron.py
```
Results + scorecards under `results/biological_neuron/runs/{EXP-NF01,EXP-NF03,V-043}_*`.
