# Project V — Revised Roadmap v1.5: Dual-Track Reconstruction & Functional Emulation

**Date:** 2026-11-10 · **Status:** approved strategic direction · supersedes v1.4 priorities where they conflict.
**Mission:** scientifically validated methods for digitally reconstructing the *information-processing functions* of an individual biological brain, ultimately investigating **non-destructive** human mind uploading.

> Project V is no longer exclusively a neuron-by-neuron reconstruction effort. It
> is a **multiscale** program asking whether a mind's essential information-processing
> functions can be reconstructed from biological **structure**, observed neural
> **dynamics**, or a combination. Prioritise demonstrable *functional fidelity* over
> unnecessary biological complexity — without assuming behavioural imitation proves
> memory preservation or subjective continuity.

## The three tracks

**Track A — Bottom-up biological reconstruction** (continues the existing program).
Neurons, synapses, circuits from electrical/biochemical/structural models. Extend
validation beyond immediate electrical responses to plasticity & learning,
intracellular state & adaptation, long-term state transitions, interacting circuits,
and the mechanisms needed to *retain learned behaviour*. **Do not add molecular detail
without falsifiable justification.** Carries forward the V-043→EXP-NI02 identifiability
findings (`docs/MODEL_IDENTIFIABILITY.md`, `docs/MEASUREMENT_REQUIREMENTS.md`,
`docs/SYNAPSE_IDENTIFIABILITY.md`).

**Track B — Top-down functional brain modelling** (new). Generative/predictive models
of brain activity from existing fMRI (NSD first; EEG/others later). Objective: learn
the *dynamics* well enough to **predict new responses, changing states, and
learning-related behaviour** — not merely reproduce recorded signals. Baselines before
any foundation model. First POC: **EXP-TB01** (`experiments/EXP-TB01/`,
`docs/TOPDOWN_FMRI.md`).

**Track C — Convergence & information sufficiency** (the bridge). Using a
biologically-characterised Track-A circuit: build a detailed reference → generate
*degraded / population-level* observations → train Track-B-style models on them →
test against unseen biological responses → identify hidden states that cannot be
inferred → determine which extra measurements help. This is the quantitative form of
the mind-uploading question and a direct extension of EXP-NI01/NI02.
Design: `docs/INFORMATION_SUFFICIENCY.md`.

**Central scientific question:** *What is the minimum biological information necessary
to preserve an individual's functional cognitive organisation, memory, and capacity
for continued learning?*

## Near-term priorities (prioritised backlog in `experiments/backlog.yaml` / `queue.yaml`)

| id | track | priority | what |
|---|---|---|---|
| **EXP-TB01** | B | P1 | top-down fMRI POC: predict an individual's unseen NSD responses; baselines + held-out; done-first |
| **EXP-NI03** | A | P1 | conductance-level model → quantify the voltage-clamp discriminator; extend the measurement-requirements map |
| A-plasticity/state | A | P1 | which **hidden biological states** influence future neuronal behaviour & learning (don't repeat exhausted single-mechanism searches) |
| **EXP-TC01** | C | P2 | multiscale convergence: full biological-state vs progressively reduced observations on a small circuit |
| cognitive-eval-spec | C | P2 | design (not run) a future cognitive-assessment protocol; **no new human data collection authorised** |

## Evaluation ladder — never present one level as proof of the next (PRD v1.5 §4)
`docs/VALIDATION_CRITERIA.md` defines these precisely.
1. generate plausible brain signals → 2. predict an individual's **unseen** neural
activity → 3. predict how dynamics **change through experience** → 4. preserve
functional **learning & memory** → 5. reconstruct personal **cognitive
characteristics** → 6. establish **subjective identity continuity**. All tracks: held-out
validation, simple baselines, reproducible, explicit uncertainty.

## Hardware strategy (§5)
Use existing CPU/GPU first; benchmark sim speed, memory, biological-time-per-wallclock,
energy. FPGA/neuromorphic are *future* options — do **not** assume simplified artificial
neurons reproduce full biological function. **No hardware purchases; no large dataset
downloads outside existing storage/resource limits.** Additional authorised internal
hosts are inventoried in the internal compute-resource inventory; the GPUs on
the primary host are ~88% VRAM-committed to unrelated workloads, so Track-B baselines run
on CPU first.

## Autonomous execution (§6)
The standing policy holds: translate strategy → backlog; preserve experiments, negatives,
history; begin the highest-value feasible work without routine approval; run independent
tasks concurrently; keep persistent, resumable, reproducible records; report **actual
results separately from hypotheses/proposed experiments**; local-only repo; request
authorisation only at resource/safety/access/spending/mission boundaries.

## Honesty invariants (unchanged)
Distinguish measured_biological / simulator_agreement / inferred_equivalence /
unvalidated_assumption. Synthetic degraded recordings are *methodological tests*, not
substitutes for real fMRI or proof of human-brain reconstruction. Predicting fMRI-
resolution activity is not cognition/memory/identity.
