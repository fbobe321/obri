# Track C — Biological Information-Sufficiency: Experiment Design

**Date:** 2026-11-10 · **PRD:** v1.5 Track C · **Status:** design (first experiment = EXP-TC01, P2)

> **Central question:** *What is the minimum biological information necessary to
> preserve an individual's functional cognitive organisation, memory, and capacity for
> continued learning?* Track C makes it quantitative by degrading a **known** biological
> reference to population-recording limitations and measuring what can — and cannot — be
> recovered. It is the convergence point of Track A (bottom-up, the reference) and
> Track B (top-down, the models trained on degraded observations), and a direct
> extension of the identifiability results EXP-NI01/NI02.

## Why this design (and its safeguard)

We cannot yet measure "the full biological state" of a real human neuron/circuit, so we
cannot directly ask what fMRI-scale recordings lose relative to it. But we **can** build
a biologically-characterised reference *model* (Track A), treat it as ground truth,
generate observations at a range of resolutions, and ask what is recoverable. **Safeguard
(PRD v1.5 §2):** synthetic degraded recordings are a *methodological test of
inferability*, NOT a substitute for real fMRI nor proof of human-brain reconstruction.
The result is a statement about *information*, conditioned on the reference model's
realism.

## Core protocol (the six steps, PRD v1.5 §2)

1. **Reference.** A small biologically-grounded circuit from Track A with KNOWN internal
   state and mechanisms — e.g. 2–8 AdEx neurons (fit to human cell 676839274) connected
   by Tsodyks–Markram synapses (`projectv/circuits/network.py`, `projectv/synapses/`),
   including at least one mechanism we KNOW is hard to identify (the accommodation
   mechanism from EXP-NI02; a short-term-plasticity state; an adaptation state).
2. **Degrade.** Generate observations along an explicit resolution ladder that brackets
   real population recordings:
   - *full*: every spike + Vm (the Track-A measurement).
   - *spike-only*: spike times, no sub-threshold Vm.
   - *population-rate*: summed/binned firing over the circuit (coarse temporal bins).
   - *fMRI-like*: a slow, saturating, spatially-aggregated, additive-noise transform of
     population activity (slow HRF-like kernel + down-sampling + noise matched to an NSD-
     style noise ceiling) — the Track-B observation regime.
3. **Model.** Train Track-B-style predictors (the EXP-TB01 family: template / linear /
   self-supervised next-step) on each degraded observation to predict held-out responses.
4. **Test.** Evaluate predictions against the reference's UNSEEN full responses
   (held-out stimuli / sessions), with the same baselines + noise-ceiling philosophy as
   EXP-TB01 and the biological repeatability ceilings of EXP-NF03.
5. **Identify the unrecoverable.** For each resolution, which internal parameters/states
   are identifiable (recoverable above noise) vs ambiguous — reusing the EXP-NI01
   forward-divergence d′ and synthetic-recovery machinery. Expectation (hypothesis, to be
   tested): the EXP-NI02 accommodation-mechanism form, already unidentifiable from full
   current-clamp, is *more* hidden under population/fMRI-like observation.
6. **Prescribe.** Which ADDITIONAL measurement (per the EXP-NI02 measurement-requirements
   map: voltage-clamp of inactivation, variable-rate drive, recovery intervals) most
   improves recovery at each resolution — and whether any is obtainable non-destructively.

## EXP-TC01 — first concrete instance (P2, implementable now)

Minimal, CPU-feasible, reuses existing code:
- **Reference:** 3 AdEx neurons (one driver, two targets) + TM synapses, known params;
  drive with the cell's recorded step/ramp protocols → ground-truth spikes.
- **Degraded observations:** (i) spike-only, (ii) population-rate (50 ms bins),
  (iii) fMRI-like (HRF-convolved, 1.6 s TR, Gaussian noise at a set SNR).
- **Models:** template + ridge-linear predictors of held-out-stimulus population response.
- **Metrics:** held-out prediction r vs the full-state ceiling; and recoverability of each
  known parameter (release U, τ_d, the accommodation state) via EXP-NI01-style synthetic
  recovery, as a function of observation resolution.
- **Deliverable:** an *information-loss curve* — reconstruction fidelity and
  parameter-identifiability vs observation resolution — and the first entry of a
  **"minimum-information" table**: which functional properties survive which resolution.

## Relationship to the evaluation ladder
Track C measures movement up `docs/VALIDATION_CRITERIA.md` levels *under degraded
observation*: can level-2 (predict unseen activity) and level-3 (predict change-through-
experience) be reached from fMRI-like observations of a known circuit, and what is lost at
level-4 (learning/memory state)? It never asserts level-5/6 (personal cognition / identity
continuity).

## Honesty invariants
Results are conditioned on the reference model's realism (a Track-A limitation, carried
explicitly). "Unrecoverable in this reference at this resolution" is the claim — not
"fundamentally unmeasurable." The non-destructive-feasibility axis (EXP-NI02) is attached
to every prescribed measurement.
