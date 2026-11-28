# OBRI — CAUSAL-TWIN Initiative (PRD, 2026-11-18)

**Priority:** P0 · **Private research only; no automatic public release.** Owner-dependent MICrONS/BrainGate
access continues to be awaited (non-blocking). Preserve all prior baselines.

## Mission
The strongest real-data reconstruction OBRI can do without a wet lab: build a biologically-constrained
digital reconstruction of a SMALL neural system, fit it on a RESTRICTED set of measured observations, and
test it against **independent biological INTERVENTIONS**. The shift: from "can a model reconstruct missing
recordings" (correlational) to **"can it predict biological responses to previously-unseen CAUSAL
interventions"** — a real test of whether the underlying system (not just its familiar output) is captured.
**Success requires independently held-out biological predictions that BEAT strong NON-connectomic baselines.**
Not another decoder; not a synthetic demo.

## Honesty boundary (hard)
Evidence ceiling at most = held-out causal biological prediction. **NOT** mind-upload, NOT recovery of
biological memories/identity, NOT single-synapse weight recovery. Software checkpoint fidelity != recovery of
genuine biological information. Calcium != spikes (observation model). **Do NOT treat different animals as the
same individual; do NOT substitute a generic connectome without LABELING the substitution.** Preserve
negatives — a careful negative (which missing biological variable blocks reconstruction) is as valuable as a
positive.

## Flagship A — C. elegans Causal-Twin (DANDI 001075 "Neural signal propagation atlas", CC-BY; Randi/Leifer 2023 Nature 10.1038/s41586-023-06683-4)
Optogenetic stim of identified neurons + whole-brain calcium; ~23,433 stim/response pairs. Steps: verify
access + metadata (stim-neuron + response-neuron IDENTITIES per trial); obtain a versioned anatomically-
appropriate connectome (e.g. Cook 2019 / Witvliet 2021); reproduce an established signal-propagation result;
build a cell-identified network representing delivered stimulation; realistic calcium observation model; fit
on PERMITTED training interventions only; FREEZE; **predict responses to WITHHELD STIMULATED-NEURON IDENTITIES
(not merely more recordings of familiar stims)**; evaluate per-neuron + network propagation + timing +
uncertainty. Baselines: connectivity-randomized, cell-class, stimulus-only, EMPIRICAL RESPONSE-LIBRARY, fitted
statistical. Assess whether connectome-SPECIFIC structure adds predictive info; identify limits (stim
targeting, calcium kinetics, variable animal identity, missing physiological state).

## Flagship B — Fish1.5 Structure-to-Function Twin (Zenodo 19231045, CC-BY; jboulanger91.github.io/fish1.5-release)
Same-animal EM + calcium, single-cell registered (~62,745 cell bodies, ~15,017 functionally imaged). Steps:
verify access to PAIRED structural+functional; confirm cell identities + registration uncertainty; select a
bounded functionally-characterized circuit; recover connectivity/morphology/cell-class/stim-response; reproduce
a published result via provided code; test whether REAL structural info improves prediction of WITHHELD
biological responses; baselines = stimulus-only, class-matched generic network, connectivity nulls; assess
whether functionally-necessary info is recoverable from anatomy WITHOUT functional calibration. **If
programmatic CONNECTIVITY access needs authentication, do ALL open FUNCTIONAL tasks + prepare the exact
required access step** (do not promise end-to-end before access is qualified).

## Flagship C — Minimum Biological Checkpoint (synthesis from A/B)
Checkpoint = reusable neuron/synapse rules + measured/inferred connectivity + individual/cell-type params +
estimated functional state + observation params + explicit uncertainty/unidentifiable vars. Reload in an
independent execution; test whether predictions survive serialization + generalize to NEW interventions.
Software checkpoint fidelity != biological-memory recovery.

## Scientific gates (BEFORE expensive training)
(1) verify accessible biological data; (2) verify stimulus + neuron-identity metadata; (3) establish a
meaningful HELD-OUT evaluation (held-out INTERVENTIONS, not trials); (4) reproduce a published baseline; (5)
register the primary metric + falsification criteria; (6) check biological IDENTIFIABILITY under the available
observations. **Independent reviewer must check that withheld-intervention info cannot leak via model
selection / normalization / parameter tuning.**

## Execution (autonomous)
Qualify C. elegans + Fish1.5 access in PARALLEL (first deliverable). Proceed with the first scientifically
VALID flagship without waiting for the other. Isolated worktrees, bounded resources, durable intermediate
results, independent review of every consequential result. After a major experiment, advance to the next
justified unresolved question. NO synthetic-only projects to consume compute.

## Stop conditions
Requisite measurements absent/inaccessible; a strong trivial baseline already explains the signal with no
meaningful follow-up; cell identities can't be aligned enough to test the claim; evaluation would be
circular / can't distinguish competing models; further tuning would reuse held-out biological evidence.
Preserve failures + state their scientific significance.

## Final report (per flagship): datasets+provenance; reproduced published observations; causal predictions on
held-out interventions; strong-baseline comparison; incremental value of measured connectivity; identifiable
vs hidden properties; model/checkpoint size + runtime; independent-reviewer verdict; implications for a
biological brain checkpoint; most valuable next real-world experiment.
