# PROJECT V — Whole-Brain Emulation

> **Current directive: PRD v1.5 (2026-11-10) — Dual-Track Reconstruction &
> Functional Emulation.** Full roadmap: **`docs/ROADMAP_v1.5_DUAL_TRACK.md`**;
> live state + how to resume: **`RESUME.md`**. Governing principle: **fidelity
> before performance / functional fidelity over unnecessary complexity.** Original
> v1.0 text kept below for provenance.
>
> **v1.5 — three parallel tracks.** Project V is no longer only a neuron-by-neuron
> effort. **Track A** (bottom-up biological reconstruction — the existing program,
> incl. the V-043→EXP-NI02 identifiability work). **Track B** (NEW: top-down
> functional brain modelling from fMRI — predict an individual's unseen neural
> dynamics; first POC **EXP-TB01** on NSD, `docs/TOPDOWN_FMRI.md`). **Track C**
> (NEW: convergence / information sufficiency — degrade a known Track-A reference to
> population-recording limits and measure what is recoverable;
> `docs/INFORMATION_SUFFICIENCY.md`). Central question: *what is the minimum
> biological information necessary to preserve an individual's functional cognitive
> organisation, memory, and continued learning?* A **standing autonomous-execution
> directive** remains in force (select the next justified task; don't stop
> per-milestone; stop only at mission/spending/access/safety boundaries).
> Evaluation ladder + comparison rules: `docs/VALIDATION_CRITERIA.md`.
>
> **Current status (headline findings).**
> - **Functional neuron** (EXP-NF01/03, cell 676839274): subthreshold prediction
>   under novel input is excellent (corr 0.999, but 8× the biological noise
>   floor); adaptation is captured once *properly* fit (a fitting-bug fix, V-043);
>   the dominant gap is **ramp/accommodation** — identifiable only once a ramp is
>   measured (V-044). `docs/NEURON_FUNCTIONAL_VALIDATION.md`.
> - **Convergent negative:** adding a single mechanism trades off rather than
>   resolving — for neurons (V-046/V-047, two accommodation forms) and synapses
>   (V-040→V-048, the single-synapse model *form* is the ceiling;
>   `docs/SYNAPSE_IDENTIFIABILITY.md`).
> - **Identifiability (EXP-NI01/NI02 — the pivot):** two *different* accommodation
>   mechanisms are observationally **indistinguishable under any current-clamp
>   protocol**; distinguishing them needs **voltage-clamp isolation of a slow
>   inactivation current — invasive, no non-destructive analog**. A digital neuron
>   can match all achievable CC recordings while having the wrong internal
>   machinery. `docs/MODEL_IDENTIFIABILITY.md`, `docs/MEASUREMENT_REQUIREMENTS.md`.
> - **Connected pair** (LVL3): amplitude-level held-out validation established;
>   near the measurement-noise ceiling; simple baselines (copy-nearest-frequency)
>   unbeaten. Trace-level reconstruction blocked on an unauthorized 249 GB tier.
>   `docs/CONNECTED_PAIR_VALIDATION.md`.
>
> **Status at v1.5 cutover:** Track B is live (EXP-TB01 predicts an individual's
> unseen NSD responses at the noise ceiling, 99× chance identity decoding).
> **Next (prioritised backlog):** EXP-NI03 (Track A — quantify the voltage-clamp
> discriminator); A-hidden-state (which internal states drive future behaviour);
> EXP-TC01 (Track C — information-loss curve on a known circuit); EXP-TB02 (Track B
> — encoding/decoding, pending stimulus-image authorisation). The current/program
> level on the evaluation ladder is **level 2** (predict unseen activity), with
> first level-3 probes; levels 4–6 explicitly unproven.
>
> Every result distinguishes **measured_biological / simulator_agreement /
> inferred_equivalence / unvalidated_assumption**; passing an engineering gate
> does NOT imply emulation, memory preservation, or consciousness transfer.
> Earlier engine docs: `docs/SYNAPSE_ENGINE.md`, `docs/NEURON_ENGINE.md`,
> `docs/GN2_SPIKE_TIMING.md`.

**Product Requirements Document (PRD)** · Version 1.0 · November 3, 2026

**Status:** Research kickoff
**North Star:** Individual human whole-brain emulation
**Initial execution:** Public data, reproducible simulations, controlled experiments

> This is the canonical PRD text, checked in alongside the code that implements
> its G0 foundation. The working version is maintained as an editable Word
> document; when a result changes strategy, update this file and the decision
> log (`docs/DECISION_LOG.md`).

---

## 1. Executive Summary

Project V is a long-horizon research and engineering program to investigate
whether a particular biological brain can be reconstructed and computationally
emulated with measurable fidelity.

The ultimate target is a whole human brain, not merely a convincing
conversational digital twin.

Initial work will reproduce existing insect-brain models, quantify biological
fidelity, integrate sensory and motor loops, and develop reusable tools for
experiments on increasingly complex connectomes.

Project V has two related but distinct tracks:

- **Track A — Faithful biological emulation.** Reconstruct and simulate
  identified biological neural circuits, progressively increasing anatomical
  and functional fidelity.
- **Track B — Connectome-inspired computational architectures.** Investigate
  alternative neural architectures inspired by biological connectomes,
  including network expansion, reinforcement learning, plasticity, and
  training.

Track B may reveal valuable AI designs but cannot by itself demonstrate
faithful emulation or personal continuity.

## 2. Mission, Scope, and Principles

### 2.1 North-Star Objective

Develop the scientific evidence, data pipelines, computational models, and
validation methods required to create and evaluate a high-fidelity digital
emulation of an individual human brain.

Personal identity and subjective continuity remain unresolved scientific and
philosophical matters. Project V will not equate behavioral mimicry with
verified continuity.

### 2.2 Operating Principles

- Shoot for the moon; progress through falsifiable milestones rather than
  arbitrary deadlines.
- Prioritize runnable, inspectable, and reproducible experiments over
  demonstrations alone.
- Treat anatomical reconstruction, functional modeling, embodiment, and
  identity as separate evidence layers.
- Preserve traceability to every original dataset, paper, transformation,
  parameter, and experimental run.
- Make connectomes, neuron models, plasticity rules, sensory interfaces, and
  body simulators independently replaceable.
- Benchmark against biological measurements and simple controls, including
  random graphs, shuffled weights, and conventional networks.
- Prefer locally feasible datasets; query petabyte-scale imaging remotely and
  download regions of interest only.

### 2.3 Out of Scope for First Release

- Claiming to upload human consciousness or recover a deceased person's
  individual memories.
- Building a consumer avatar or generic chatbot imitation as a substitute for
  brain emulation.
- Acquiring or imaging a complete human brain at synaptic resolution.
- Unbounded compute purchases before profiling actual workloads.

## 3. Research Baseline and Evidence

Current fly connectomes are structural reconstructions, not recordings of the
full biological state.

Shiu et al. (Nature, 2024) modeled whole-brain sensorimotor processing using a
simplified neuron model.

Eon Systems (March 2026) connected related fly-brain modeling to a MuJoCo body
and explicitly described its system as an early integration with incomplete
brain–body mapping.

Neither is proof of conscious transfer or full neuronal biophysical fidelity.

In human tissue, Harvard/Google H01 reconstructs approximately 1 mm³ of cortex
at nanoscale detail and reports 1.4 PB of imaging data. That is not an entire
human brain.

Whole-brain anatomical histology and MRI/fMRI provide broad coverage at much
lower resolution. AI completion of missing synapses must be evaluated as a
prediction, not accepted as a measurement.

### 3.1 Evidence Levels

| Evidence level | Example measurable claim | What it does not establish |
|---|---|---|
| Structure | Neuron/synapse graph matches annotated imagery | Correct dynamics, memories, or consciousness |
| Dynamics | Simulated signals match recorded neural responses | Whole-organism behavior or identity |
| Behavior | Sensorimotor performance matches held-out tasks | Exact circuit equivalence |
| Individuality | Distinctive stable response patterns reproduced | Subjective or numerical continuity |

## 4. System Requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| FR-01 | Import and version biological connectome graphs | Deterministic graph counts, edge statistics, provenance manifest |
| FR-02 | Pluggable neuron and synapse dynamics | Same graph runs with LIF plus at least one alternative model |
| FR-03 | Reproduce reference publication outputs | Published test cases rerun with deviations and causes documented |
| FR-04 | Execute sensory–brain–body closed loop | Environment sensor events alter neural state; neural outputs alter body |
| FR-05 | Checkpoint and replay model state | Repeatable restart within stated numerical tolerance |
| FR-06 | Support controlled network scaling and rewiring | Graph transformations reversible, parameterized, and logged |
| FR-07 | Support trainable variants | Learning traces, retention tests, and frozen-connectome controls |
| FR-08 | Quantify biological and behavioral fidelity | Held-out tests, baselines, uncertainty intervals |
| FR-09 | Import functional observations when available | Time alignment, spatial metadata, uncertainty propagation |
| FR-10 | Offer human-cortex subset workflows | Remote region-of-interest access and constrained local graph extraction |
| FR-11 | Maintain open research ledger | Paper/data/code inventory, hypotheses, results, and decisions |
| FR-12 | Profile compute and storage | Measured GPU memory, throughput, energy, and run cost |

## 5. Proposed Modular Architecture

```
Data acquisition and metadata
  (papers, microscopy, connectomes, functional imaging)
        │
Connectome normalization  (neurons, synapses, graph structure, provenance)
        │
Circuit model and simulation runtime
   ├─ Neuron dynamics
   ├─ Learning / plasticity
   ├─ Sensory and motor interfaces
   └─ Physics environment / virtual body
        │
Observation, validation, and experiment registry
   (biological comparisons, behavioral tests, performance metrics, reproducibility)
```

A functional-imaging branch maps MRI/fMRI/EEG/MEG and electrophysiology
observations into coarse constraints and held-out evaluation targets. A
reconstruction branch maps high-resolution morphology to uncertain graph
predictions.

### 5.1 Core Components

- **Connectome store:** Neurons, directed synapses, weights/counts,
  neurotransmitter sign/probability, cell classes, spatial coordinates,
  confidence, and version.
- **Simulation engines:** Reference implementation first; accelerator-optimized
  implementation only after numerical parity checks.
- **Embodiment interface:** Explicit mappings between stimulus channels,
  afferent populations, motor-control outputs, and a body model.
- **Experiment runner:** Seeded runs, parameter sweeps, hardware telemetry,
  experiment IDs, artifacts, and reports.
- **Uncertainty ledger:** Measured versus inferred versus simulated versus
  hypothetical attributes visibly separated.

## 6. Milestone Ladder — Capability Gates, Not Dates

Progress is measured by demonstrated capability rather than fixed schedules.

| Gate | Name | Focus | Exit criterion |
|---|---|---|---|
| G0 | Foundation | Verified bibliography, source inventory, reproducible environment | All primary sources cataloged; installation script runs |
| G1 | Reproduction | Reference fly brain on available workstation | Documented replication of selected Shiu or Eon tests |
| G2 | Embodiment | Closed-loop virtual fly with recorded sensorimotor traces | Repeatable behavior; body-controller baseline |
| G3 | Perturbation | Silencing, lesioning, rewiring, sensory interventions | Model predictions compared to reference/held-out behavior |
| G4 | Learning | Plasticity/RL variant and frozen baseline | Measured generalization and retention on held-out tasks |
| G5 | Scaling | Expanded networks and matched random/structured controls | Performance versus scale, quality, and compute curves |
| G6 | Human microcircuit | H01 region/subgraph acquisition and analysis | Auditable extracted graph and known missing-edge limits |
| G7 | Multiscale | Structural and functional constraints in circuit models | Independent neural and behavioral metrics improve |
| G8 | Toward human WBE | Explicitly defined individual-scale fidelity criteria | Evidence-based feasibility assessment; no assumed timeline |

### 6.1 Track B addendum — Cellular-fidelity ladder (added 2026-11-04)

The G0–G8 ladder above is **Track A** (connectomes). A first-principles review
established that connectivity + simplified electrical dynamics are insufficient
for the north star, which requires biochemical mechanisms of neuronal behavior,
adaptation, and learning. **Track B** runs in parallel and begins with:

| Gate | Name | Focus | Spec |
|---|---|---|---|
| G-N1 | Mechanistically faithful human neuron | Single human neuron: structure, electrical, chemical signaling, plasticity, cellular maintenance — validated by **held-out biological prediction** | `docs/GN1_SPEC.md` |

**PRD v1.2 (2026-11-05)** refined Track B into a *biologically grounded neuron
simulation engine* with its own milestone ladder G-N1…G-N8 (working neuron →
mechanism comparison → chemical synapse → 2-neuron circuit → plasticity →
scalable runtime → hardware eval → connectome integration) and experiments
EXP-N01…N08. Status: **G-N1 met** (trace-level reproduction of a human neuron +
held-out metrics) and the **first G-N2 ablation** (passive/LIF/AdEx/HH) done —
see `docs/NEURON_ENGINE.md`. Chemical-synapse datasets inventoried
(`docs/CHEMICAL_SYNAPSE_DATASETS.md`); G-N3+ gated on biological validation.

The tracks converge: validated Track-B cells replace simplified units in
Track-A circuits once they improve held-out biological prediction. Note that
**G3 (perturbation) is on hold** until biological validation criteria are
defined (see `docs/GN1_SPEC.md` §7).

### 6.2 Track D addendum — Living neural observation & reconstruction (added 2026-11-05)

A fourth track (full spec: PRD V1.1, handed off as a directive) acquires real
recordings of living neural activity and asks what can be reconstructed from
repeated observation. Milestones **G-D0 … G-D5**; experiments **EXP-D01 …
EXP-D08**. Status: **G-D0** foundation built (DANDI 000023 human Patch-seq
acquired + loader + tests; NSD, ds000117, Allen Observatory inventoried) and a
first accessible experiment (**EXP-D05**) run. See `docs/LIVING_DATA_INVENTORY.md`
and `docs/FUNCTIONAL_RECONSTRUCTION.md`. **Track C (V-Bench)** — independent
evaluation of biological digital twins — is defined but its public
implementation is deferred. Headline honesty rule: reconstructing a measurement
(fMRI beta, voltage trace) is functional prediction, **not** recovery of
neurons, chemistry, or memories.

## 7. Running Experiment Backlog

See `experiments/backlog.yaml` for the machine-readable list of 20 experiments
(V-001 … V-020) with priorities P0/P1/P2 and the gate each serves.

## 8. Key Experiment Protocols

### 8.1 V-015: AI-Assisted Connectome Super-Resolution

**Hypothesis:** Morphology and statistical priors can recover some missing
circuit properties from degraded imaging, but unique synaptic wiring may be
fundamentally underdetermined.

**Protocol:** Obtain high-resolution, ethically available human-cortex
subvolumes; degrade them to specified imaging resolutions, with realistic
noise, section gaps, and distortions; reconstruct with multiple machine-learning
methods. **Evaluate:** graph-edit distance; synapse precision and recall;
network motif preservation; downstream simulation agreement on strictly
held-out tissue. **Never label estimated edges as observed.**

### 8.2 V-016 / V-017: Structural and Functional Fusion

Test whether observed fMRI, EEG/MEG, or electrophysiological responses
constrain a simulation in ways structural imaging alone does not. Separate
spatial and temporal resolution, and hemodynamic-versus-electrical
measurements. Hold out stimuli and subjects; quantify predictability and
uncertainty. A decoded semantic category or text guess is not a synapse-level
measurement.

### 8.3 V-004 / V-005: Expanded and Trained Connectomes

Compare copied motifs, degree-preserving expansion, modular growth, and
randomized wiring at matched parameter counts, training budgets, and
environment interactions. Use RL or local plasticity with a control group
retaining original fixed synapses. **Report:** learning efficiency,
generalization, stability, spike activity, energy and compute cost. Success is
computational utility, not evidence of biological fidelity.

## 9. Data and Software Acquisition Plan

See `data-manifests/acquisition_plan.yaml` (a provenance manifest). Record
SHA-256 checksums where available, source DOI/URL, dataset version,
transformations, and local paths for every artifact.

### 9.1 Storage Strategy

Initial disk allocation: 100–200 GB working space. Expand based on measured
needs. The existing ~30 TB RAID is ample for structured connectomes but not for
petascale imaging.

## 10. Initial Hardware Plan

Use the existing development GPU first and system RAM for sparse graph
processing. Evaluate larger-VRAM GPUs only when memory profiling demonstrates a
need. No claim of assured real-time performance before benchmarks. CPU-first
reference parity precedes multi-GPU optimization.

> **Deployment note (this checkout):** the actual host exposes 2× RTX 4060 Ti
> 16 GB rather than the PRD's assumed RTX 3090 24 GB. All numbers remain
> benchmark-gated; see `results/` telemetry captured by the experiment registry.

## 11. Evaluation Scorecard

Implemented in `projectv.experiments.scorecard`. Categories: Scientific,
Engineering, Embodiment, Learning/AI, Human reconstruction.

## 12. Risk Register

| Risk | Mitigation |
|---|---|
| Partial body wiring mistaken for complete organism emulation | Tag anatomical completeness; explicit interface adapters and controls |
| Good-looking simulated movement mistaken for neural accuracy | Held-out behavior and neural interventions; body-only controller baselines |
| Sparse graph approximations omit important biochemical state | Neuron/synapse complexity ladder; quantify error |
| AI hallucination of individual human synapses | Mask uncertainty; blind downsampling; abstain when unidentifiable |
| Excessive dataset transfer or cloud cost | Fetch ROIs, cache derived graphs, log estimates before downloads |
| Benchmarks overfit published examples | Held-out datasets, biological perturbations, reproducible seeds |
| Identity continuity claims outrun evidence | Define measured fidelity separately from philosophical claims |

## 13. First Execution Package

1. **Repository layout** — see `README.md`.
2. **Reference simulation** — pin and run Shiu / Eon code; record versions.
3. **Acquire connectome data** — FlyWire v783 + MaleCNS; validate counts; edge-schema adapter.
4. **Embodiment environment** — install FlyGym 2.x; test a standalone body before neural integration.
5. **Reference experiments** — evoked sensory activity; lesioning/silencing; closed-loop navigation/grooming.
6. **Experiment tracking** — registry + baseline scorecard; failures are first-class results.
7. **Research documentation** — living bibliography (`docs/BIBLIOGRAPHY.md`) and decision log (`docs/DECISION_LOG.md`).

## 15. Open Decisions for Research Review

Tracked in `docs/DECISION_LOG.md`. **Decision policy:** the long-term
whole-human-brain objective remains fixed; intermediate architecture and
research priorities change in response to experimental results.

---

*End of Project V — Whole-Brain Emulation PRD v1.0.*
