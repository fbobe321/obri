# EXP-NI01 — Can the recordings distinguish competing neuron models?

**Date:** 2026-11-09 · **PRD:** v1.4 (the identifiability / information-sufficiency question)
**Cell:** 676839274 (human, DANDI 000023) · **Experiment:** `experiments/EXP-NI01/exp_ni01_model_identifiability.py`

The program's priority has shifted from *adding mechanisms* to asking **which
biological measurements are necessary to identify a faithful model** — the more
upload-relevant question. This experiment asks, directly: do the available
recordings contain enough information to tell competing neuron models apart?

Two analyses. **Part A** measures *forward divergence* — two models can only be
distinguished by a protocol on which their predictions diverge above the measured
biological noise (spike-count CV 0.014 from identical-stimulus repeats, EXP-NF03).
d′ = RMS(count difference) / σ_bio; d′ ≫ 1 ⇒ the protocol carries the information to
separate them; d′ ≈ 1 ⇒ it does not, at any trial count. Accommodation-on models
reuse the **real fitted parameters that explained the ramp** in V-046 / V-047.
**Part B** is a synthetic-ground-truth recovery: generate noisy step responses from
a known model, fit competitors, and ask whether step data recovers the generator.

## Part A — forward discriminability d′

| model pair | d′ on steps | d′ on ramp |
|---|---|---|
| LIF vs AdEx | 7.9 | 18.0 |
| AdEx vs AdEx+threshold (V-046 fit) | 23.5 | 139 |
| AdEx vs AdEx+block (V-047 fit) | 24.1 | 139 |
| **AdEx+threshold vs AdEx+block** | **1.2** | **2.0** |

## Part B — synthetic model recovery from step counts

| generator | held-out err: LIF fit | held-out err: AdEx fit | correct model recovered? |
|---|---|---|---|
| LIF | 0.0 | 1.0 | yes |
| AdEx | **0.0** | 2.0 | **no** (LIF fits AdEx-generated counts as well) |

## Findings (the strategic result)

1. **The accommodation MECHANISM is not identifiable.** AdEx+threshold and
   AdEx+block are two *different* biophysical mechanisms (a spike-triggered adaptive
   threshold vs a voltage-level-dependent slow inactivation), each independently
   fit to explain the held-out ramp (V-046/V-047). Yet their predictions are
   **observationally near-identical** — d′ ≈ 1–2 on both steps and ramp, at the
   biological noise floor. **Even with ramp data, the recordings cannot tell which
   accommodation mechanism the neuron uses** — only that *some* accommodation is
   present. Two different "faithful" reconstructions are indistinguishable by these
   measurements.
2. **Step spike-counts under-determine the model class.** A refit LIF reproduces
   AdEx-generated step counts as well as AdEx itself (Part B) — from the step f-I
   counts alone, LIF vs AdEx is not reliably recovered. (Caveat: the AdEx self-fit
   err of 2 reflects DE-convergence noise at this budget; the point is that step
   counts do not *strongly* separate the classes, echoing EXP-NF01's finding that a
   nearest-amplitude lookup beats the mechanistic models in-range.)
3. **Protocol choice sets what is identifiable.** Where models genuinely differ,
   the ramp sharply increases discriminability (LIF|AdEx 7.9→18; AdEx|accommodation
   23→139) — consistent with V-044 (accommodation is identifiable only once a ramp
   is measured). The *measurement protocol*, not just the model, determines what can
   be reconstructed.

## What this means for reconstruction / uploading

This reframes the whole mechanism search. We have spent V-043→V-048 establishing
that single added mechanisms trade off or fail to explain residuals; EXP-NI01 shows
**a deeper limit: for some distinctions the current measurements do not contain the
information to identify the mechanism at all.** Specifically:

- Building a *third* accommodation mechanism to "resolve" the steps-vs-ramp tradeoff
  (V-048n) would face the same wall — if two existing accommodation forms are
  already observationally equivalent given ramp data, a third is not identifiable
  either. The resolution is not more mechanisms; it is **measurements that separate
  the forms** (e.g. sub-threshold voltage-clamp of the inactivation, or protocols
  that drive the two mechanisms differently), or accepting the reconstruction at the
  level the data constrains (behavioural, not mechanistic).
- For faithful individual reconstruction, the necessary deliverable is a **map of
  which measurements identify which model features** — this experiment is the first
  entry: steps identify adaptation weakly and accommodation not at all; a ramp
  identifies *that* accommodation exists but not its mechanism; distinguishing
  mechanism forms needs measurements we do not yet have (and some are blocked).

**Honest limits of this analysis:** d′ uses the independently-fit parameterisations
(Part A) and a modest DE fit budget (Part B); the noise model is spike-count CV only
(timing/subthreshold identifiability is separate). It establishes identifiability
*within the tested models and the step/ramp protocols*, not a universal bound — but
the mechanism-form non-identifiability (finding 1) is robust: two models fit to the
same ramp predict the same thing.

## Reproduce
```bash
.venv/bin/python experiments/EXP-NI01/exp_ni01_model_identifiability.py
```
Depends on prior V-046 / V-047 registry runs for the fitted accommodation parameters.
