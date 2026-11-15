# Project V — Comparative Validation Criteria (v1.5)

**Date:** 2026-11-10 · Applies to Tracks A, B, C. Every experiment must state which
**level** it reaches and must not present one level as proof of the next (PRD v1.5 §4).

## The achievement ladder (strictly separated)

| # | achievement | what counts as evidence | what it does NOT prove |
|---|---|---|---|
| 1 | **Generate plausible brain signals** | model output resembles real recordings in distribution | nothing about a specific individual's unseen responses |
| 2 | **Predict an individual's unseen neural activity** | held-out prediction beats baselines, approaches the biological noise ceiling (e.g. EXP-TB01 r=0.258 at ceiling; EXP-NF01 held-out) | that the model has the right internal mechanism |
| 3 | **Predict how dynamics change through experience** | predict responses *after* learning/adaptation/time from *before* (longitudinal, plasticity) | that learned content/memory is preserved |
| 4 | **Preserve functional learning & memory** | a validated persistent-state-modification mechanism + held-out retention test | that personal cognitive characteristics are reconstructed |
| 5 | **Reconstruct personal cognitive characteristics** | individual-specific behaviour/representation reproduced across tasks, vs population baseline | subjective continuity |
| 6 | **Establish subjective identity continuity** | — (no known operational test) | — |

Project V is currently at **level 2** (both tracks), with first **level-3** probes
(EXP-TB01 longitudinal; Track-A plasticity). Levels 4–6 are explicitly unproven.

## Mandatory evaluation requirements (all tracks)

1. **Held-out validation** — withhold entire stimuli / sessions / protocols, never random
   time-points from the same recording (leakage). State the split.
2. **Simple baselines** — always include the baselines a mechanistic/learned model must
   beat: a null (mean/no-change), a memorisation/lookup (nearest-neighbour; copy-nearest-
   frequency; shuffled template), and — for Track B — a non-personalised (grand-mean /
   population) predictor. A model that does not beat these adds no demonstrated value.
3. **Biological ceiling** — report the measurement's own reproducibility ceiling (repeat
   reliability / split-half / inter-repeat) and read error *relative to it*; a model at
   the ceiling has saturated the data (EXP-NF03, EXP-TB01).
4. **Uncertainty** — bootstrap/CI on every headline number; identifiability (cross-fit
   parameter CV) where parameters are claimed.
5. **Reproducibility** — seeded, registry-logged (code revision, data version, params),
   one-command reproduce.
6. **Evidence level** — tag each result measured_biological / simulator_agreement /
   inferred_equivalence / unvalidated_assumption.

## Comparing Track A (bottom-up) vs Track B (top-down)

They predict different observables, so compare them **through Track C** on a shared
substrate, not head-to-head on raw error:

- **Common currency:** held-out predictive information about *unseen responses*, expressed
  as a fraction of the biological noise ceiling (level 2), and recoverability of named
  internal states (identifiability), both as a function of **observation resolution**.
- **Track A** answers: given invasive, high-resolution measurement of a unit, which
  internal mechanisms are identifiable (EXP-NI01/NI02 — some are not, and need
  measurements with no non-destructive analog).
- **Track B** answers: given coarse, non-invasive population measurement, how much of an
  individual's response dynamics is predictable (EXP-TB01 — substantial, at the fMRI noise
  ceiling, but at fMRI resolution).
- **Track C** is the comparator: degrade the Track-A reference to Track-B-like observation
  and measure what Track-B models recover vs the known ground truth → the *information-loss
  curve* and the *minimum-information table*. Convergence = both tracks agreeing on what is
  recoverable at a given resolution and what is not.

## Decisive negative results are first-class
"No current-clamp protocol distinguishes the mechanism" (EXP-NI02) and "TM does not beat
copy-nearest" (LVL3) are results, not failures — they bound what the measurements can
establish. Preserve them; they define the measurement-requirements map that is the
program's upload-relevant deliverable.
