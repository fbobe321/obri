# EXP-MAMM-NEURON01 — CLOSED (open-data line) — 2026-11-23

**Owner decision (2026-11-23, "Transition to Biological Collaboration"):** CLOSE the current open-data mammalian
single-neuron experimental line; preserve evidence + limitations; **reopen only upon a scientifically meaningful
change in data availability or experimental feasibility.** This is a disciplined STOP, not a failure.

## What was established (preserved)
- **M2 reproduce** of the Allen all-active biophysical model (AllenSDK + NEURON 9.0.2), re-anchored on the
  verified-sound cell 486239338 / model 496538888, with Allen's exact eFEL metrics (bit-for-bit reproducible):
  **spike TIMING reproduces to <2SD (time_to_first_spike z≈0.9); amplitude/threshold/width/resting do NOT**
  (amplitude z≈3–4.3 even with the correct peak−threshold metric). `M2_REANCHOR.md`.
- The NaV/version hypothesis was **falsified** (bit-identical across NEURON 7.8.2/8.0.2/9.0.2); cell 483101699 is a
  published-model outlier; the pipeline is sound. `M2_VERSIONFIX.md`.
- **M3 pre-registration** (timing-scoped) + **independent design review** = CHANGES-REQUIRED: weak LIF-timing
  baseline, leave-out-cell **data-blocked** (only 3 all-active V1 Cux2 cells), E2 noise-floor bug. `M3_PREREGISTRATION.md`,
  `M3_PREREG_REVIEW.md`.
- **E2 restructuring** (calibrated per-conductance identifiability) + **independent validation** = NEEDS-CHANGES:
  the novelty-vs-NI03 **foregone-risk is confirmed** (the "VC resolves it" half is NI03 re-imported; the non-trivial
  per-conductance partition is likely forced all-degenerate by the measured timing noise; the van Rossum primary
  channel has no valid σ). `M3_E2_RESTRUCTURE_RECOMMENDATION.md`, `E2_VALIDATION.md`.

## Limitations (preserved, explicit)
Accurate reproduction of a published model ≠ biological correctness. On open Allen current-clamp data the
single-neuron leg cannot yield a strong novel positive: the amplitude/shape dimension where biophysical richness
most matters is under a documented reproduction ceiling, the cross-cell generalization axis is data-blocked, and the
identifiability result is at-risk of being foregone from EXP-NI03. No held-out run was performed; no promotion made.

## Delivered value
**Cross-species confirmation of the measurement-limited (working) hypothesis:** even the field's gold-standard
single-neuron biophysical pipeline reproduces only timing — not amplitude — at a single somatic location, and the
measurement that would resolve the conductance degeneracy is **conductance voltage-clamp** (EXP-NI03, d′≈199) =
owner-gated new data, the mammalian analogue of the worm's measurement bottleneck. This strengthens, cross-species,
the conclusion driving the Track G causal-two-hop decision.

## Reopen conditions (any ONE)
1. Access to **conductance voltage-clamp** (or voltage-imaging) recordings for the modeled cell type → E2 becomes a
   real per-conductance identifiability + resolving-map result.
2. Access to the per-cell **BluePyOpt Hall-of-Fame ensemble** (not just the one served model) → the conductance-
   degeneracy / OED questions become directly answerable.
3. Materially more verified all-active cells of one type (≫3) → the leave-out-cell generalization axis unblocks.
4. A defensible timing-noise model that leaves room for a **non-uniform** per-conductance identifiability partition
   (the E2 revision's load-bearing uncertainty).

**Status: CLOSED. Evidence + reviews retained in-tree. No further autonomous work on this line until a reopen
condition is met.**
