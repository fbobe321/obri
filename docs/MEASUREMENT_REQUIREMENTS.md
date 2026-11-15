# Biological Measurement-Requirements Map (EXP-NI02)

**Date:** 2026-11-10 · **PRD:** v1.4 · **Cell:** 676839274 (human, DANDI 000023)
**Experiment:** `experiments/EXP-NI02/exp_ni02_measurement_requirements.py`
**Builds on:** EXP-NI01 (`docs/MODEL_IDENTIFIABILITY.md`)

> The central question is no longer "which mechanism fits best" but **which
> biological measurements are required to distinguish competing internal mechanisms
> that produce similar observable responses.** EXP-NI01 found two accommodation
> mechanisms (AdEx + spike-triggered adaptive threshold, V-046; AdEx + subthreshold
> voltage-dependent inactivation, V-047) that both explain the held-out ramp yet are
> observationally near-identical (d′ ≈ 1–2). This experiment asks what measurement
> would tell them apart, and whether it is obtainable — especially non-destructively.

> **Safeguard (held throughout):** a protocol on which the *simulated* models diverge
> is a HYPOTHESIS for a discriminating experiment. It is NOT biologically validated
> until actual recordings confirm the distinction. And divergence must be weighed
> against whether the measurement can realistically be obtained.

## The map — can each protocol distinguish the two accommodation mechanisms?

Discriminability d′ = RMS(spike-count difference) / biological count noise (σ, CV
0.014). Both models here are the ramp-explaining fits, which accommodate strongly
and fire sparsely, so absolute counts are small.

| protocol | measurement | d′ (spike-count) | existing data? | invasive now | non-destructive |
|---|---|---|---|---|---|
| current steps (f-I) | current-clamp | 2.0 | **yes** (DANDI) | routine patch | **none** |
| variable-rate ramp | current-clamp | 2.0 | partial (1 slope) | routine patch | **none** |
| subthreshold conditioning + test | current-clamp | 2.0 | no | routine patch | **none** |
| recovery interval | current-clamp | 0.0 | partial | routine patch | **none** |
| **voltage-clamp conditioning + test** | **voltage-clamp** | 2.0* | no (VC sweeps are QC-only) | VC patch (routine in slice) | **NONE** |

\* the spike-count d′ understates voltage clamp — see below.

## Core finding: the accommodation mechanism is unidentifiable from current clamp

**No current-clamp protocol in the search separates the two mechanisms** — every one
gives d′ ≈ 2 (a ~1-spike difference, at the noise floor). The reason, diagnosed
directly: the two mechanisms differ *only* in the subthreshold-voltage regime **above
the block's activation voltage (v_half ≈ −55 mV) held without firing** — and current
clamp **cannot access that regime**. At currents just below rheobase the membrane only
reaches ≈ −59 mV (below v_half, so the block barely inactivates, availability stays
0.81); at rheobase the regenerative spike upstroke carries the voltage past −55 mV too
fast to dwell there. The adaptive threshold is driven by *spikes*; the block by
*subthreshold voltage* — and the voltage window that separates them is CC-inaccessible.

**Voltage clamp is the principled discriminator.** Only VC can *hold* the membrane at,
e.g., −50 mV (above v_half, above the CC firing threshold) **without firing** (the clamp
suppresses the regenerative spike), driving the block's availability down (av → 0.7 at
−54 mV, → 0.39 at −46 mV over 1–2 s) while the spike-triggered adaptive threshold is
left untouched. In the simulation, after VC conditioning the block model's test response
collapses to 0 spikes while the adaptive-threshold model still fires — a **qualitative**
separation current clamp cannot produce. The spike-count d′ is only ~2 here **because
both ramp-fit models are near-silent**; the true VC signature is the **inactivation
current** itself (a slow, voltage-dependent current relaxation), whose quantitative
simulation needs a conductance-level model — a flagged next modelling step, but the
mechanistic conclusion is unambiguous: the distinguishing signal lives in the VC regime.

## What existing datasets can establish — and what remains unidentifiable

- **DANDI 000023 (this cell):** current-clamp steps and one ramp → can confirm *that*
  accommodation is present (V-044) but **cannot distinguish its mechanism**. Its VC
  sweeps are QC/channel protocols, not conditioning protocols → not usable here.
- **To distinguish the mechanism:** a voltage-clamp conditioning protocol (hold a
  depolarised subthreshold command, measure the slow inactivation current / its effect
  on a test pulse) — **not in any dataset we hold**, and requiring new invasive recording.
- **Non-destructive feasibility:** **none** of the discriminating measurements has a
  current non-destructive analog. Distinguishing the internal accommodation mechanism
  requires holding and clamping a single neuron's membrane — invasive by every method
  available today.

## Why this matters for reconstruction / uploading (the honest headline)

**A digital neuron can reproduce every achievable current-clamp recording of this cell
while having the wrong internal accommodation machinery** — the two mechanisms are
functionally indistinguishable under current clamp, and the measurement that would
separate them (voltage-clamp isolation of a slow inactivation current) is invasive with
no non-destructive route. For individualised whole-brain reconstruction this is a
first-class, sobering data point: for at least one well-studied mechanism, the internal
state is **not inferable from the non-destructive measurements the north-star goal
assumes** — and scaling an unidentified internal state to billions of neurons multiplies
that uncertainty. The framework also works where models *do* differ (EXP-NI01: LIF vs
AdEx are distinguishable by steps/ramp, d′ 8–18) — so this is a specific, mechanistic
non-identifiability, not a trivial one.

## EXP-NI03 — the voltage-clamp discriminator, QUANTIFIED (conductance level)

EXP-NI02 argued voltage clamp is the discriminator but could only show it qualitatively
(phenomenological spike-count readout understated it). EXP-NI03
(`experiments/EXP-NI03/`) builds a **conductance-level** HH neuron (leak + fast Na m³h +
K n⁴) with an explicit **slow Na-inactivation gate s** (the voltage-block made
biophysical; τ_s = 400 ms, v½ = −48 mV), vs the same model with s fixed = 1 (no-slow).

| measurement | discriminability d′ (slow vs no-slow) |
|---|---|
| **voltage clamp** (−50 mV hold, σ=5 pA current noise) | **199** (slow current relaxation −996 pA, τ_slow 400 ms recovered exactly) |
| voltage clamp (−45 mV) | 559 |
| **current clamp** (steps 300–1400 pA + ramp, spike-count, bio CV 0.014) | **2.9** (RMS; at the biological noise floor) |
| **VC / CC contrast** | **≈ 68× (−50 mV) … 190× (−45 mV)** |

**Finding (quantified):** at the conductance level, **voltage clamp resolves the mechanism
that current clamp cannot** — a directly measured slow current relaxation (amplitude +
τ_slow), d′ in the hundreds, vs CC d′ ≈ 2–3. The mechanistic reason is explicit: CC
repetitive firing has deep spike after-hyperpolarisations, so the membrane never dwells
depolarised-above-s-activation without firing → s stays ~0.8–0.9 → slow and no-slow
spike counts are near-identical; a VC hold keeps V depolarised continuously → s fully
inactivates → a large, gentle-to-read current signature. 7 unit tests
(`tests/test_conductance.py`).

**Evidence level: `simulator_agreement` / `reference_simulation`, NOT measured_biological**
— there is no biological VC recording of this cell's slow inactivation; this quantifies
what a VC measurement *would* distinguish in a conductance model, not the real cell's
mechanism. The robust, defensible result is the d′ **contrast** (survives any reasonable
VC noise). **For the uploading question:** VC isolation is invasive with no non-destructive
analog — so the measurement that *could* identify this mechanism destroys/deeply perturbs
the cell, now with a measured ~68–190× VC-over-CC advantage behind the claim.

## EXP-NI04 — an intracellular Ca state: the first NON-DESTRUCTIVE discriminator

Extending the map from a *membrane* hidden state (slow-Na, EXP-NI02/03) to an
*intracellular* one: the EXP-NI03 conductance neuron plus a calcium variable (per-spike
Ca²⁺ influx, decay τ_Ca) driving an SK/medium-AHP current `I_SK = g_SK·(Ca/(Ca+K_d))·(V−E_K)`.

**Findings (quantified; `simulator_agreement`):**
- The Ca/SK mechanism is **plainly present in CC** — it produces spike-frequency
  adaptation (adaptation index up to +0.23; forward d′≈10 vs a no-Ca cell).
- **τ_Ca is NOT identifiable from the CC spike train.** Refitting the SK conductance
  g_SK at each candidate τ_Ca reproduces a *wrong* τ_Ca within the biological noise floor
  (residual d′≈1.1, threshold 3) — the Ca time constant **trades off with g_SK** and is
  unrecoverable from CC spiking alone.
- SK-Ca vs slow-Na accommodation are only **weakly distinguishable in CC** (best cross-fit
  d′≈4.4): SK plateaus to a flat adapted rate and slow-Na cannot quite match that shape,
  but the margin is far below the forward signal (d′≈10).
- **Measurement that identifies the Ca state:** invasively by an **AHP voltage-clamp
  tail current** (d′≈63; recovers τ_Ca, order-correct, ~1.9× biased high by the saturating
  Ca/(Ca+K_d) term), **or — the key result — NON-DESTRUCTIVELY by Ca imaging**, which
  optically observes Ca(t) decay = τ_Ca at the source.

**Why this matters (the contrast):** unlike the slow-Na membrane state (EXP-NI02/03),
which is resolvable **only** by invasive voltage clamp, an **intracellular Ca state admits
a non-destructive optical discriminator**. This is the first entry in the feasibility
column that is *not* destructive — evidence that *which* hidden-state class a mechanism
belongs to (membrane-electrical vs intracellular-chemical) partly determines whether it
can be identified without destroying the cell. 4 unit tests (`tests/test_ni04.py`).

## Next (ranked)
1. **Apply the framework to other model distinctions** (adaptation sub-types, subthreshold
   conductances) to extend the map beyond accommodation.
2. **Continue the non-destructive catalogue** — which hidden states have optical / other
   non-invasive discriminators (the EXP-NI04 result suggests chemical states may; pursue
   voltage-sensitive-dye and genetically-encoded-indicator analogs in-model).
3. **Connect to the v1.7 generative simulator:** EXP-TC03 will degrade a known circuit to
   fMRI-like observation and ask which of these cellular states survive — linking the
   single-cell identifiability map to large-scale reconstruction.

## Reproduce
```bash
.venv/bin/python experiments/EXP-NI01/exp_ni01_model_identifiability.py
.venv/bin/python experiments/EXP-NI02/exp_ni02_measurement_requirements.py
.venv/bin/python experiments/EXP-NI04/exp_ni04_calcium_identifiability.py
```
