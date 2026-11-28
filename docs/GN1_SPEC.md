# G-N1 — Mechanistically Faithful Human Neuron (Track B)

**Milestone type:** Research specification · **Track:** B (Cellular fidelity)
**Status:** specified; execution not started · **Created:** 2026-11-04

---

## 0. Why this milestone exists

Project V's connectome track (Track A: Shiu → Eon → embodied circuits) models
*connectivity and simplified electrical dynamics*. Our ultimate goal —
non-destructive human whole-brain emulation — additionally requires the
**biochemical mechanisms** responsible for neuronal behavior, adaptation, and
learning. G-N1 opens a parallel track that builds a single human neuron with
mechanistic fidelity, so Project V does not collapse into a
connectome-simulation project.

The two tracks are complementary and are intended to converge:

```
Track A — Connectomes:      Shiu → Eon → embodied nervous systems → larger circuits
Track B — Cellular fidelity: human neuron → electrochemistry → plasticity → validated multicellular circuits
                                         ↘                                    ↙
                              biologically faithful whole-brain emulation
```

## 1. Objective

Build and validate a simulation of a **single human neuron** whose behavior is
**predictive under previously unseen stimulation and biochemical conditions,
including adaptation over time** — not merely a realistic-looking cell.

The governing success test (restated from the project lead):

> Success is **prediction of held-out behavior**, not reconstruction of a
> plausible-looking neuron. If the model is fit on some protocols, it must
> predict the neuron's response to protocols it never saw — spiking, calcium
> dynamics, plasticity, and time-dependent adaptation.

## 2. Scope — five mechanism layers

| Layer | Content | Candidate tooling | Primary validation signal |
|---|---|---|---|
| **L1 Anatomical structure** | Soma, dendrites, axon; compartmental morphology; relevant organelles (ER, mitochondria) as compartments/pools | NEURON, Arbor, NeuroML2; SWC morphologies | Passive properties (input resistance, τ_m, sag) match cell |
| **L2 Electrical behavior** | Ion channels (Na, K, Ca, HCN, …), membrane potential, action potentials, dendritic integration | NEURON/Arbor + NeuroML/LEMS channel models | f–I curve, AP waveform, spike-frequency adaptation on **held-out** current injections |
| **L3 Chemical signaling** | Neurotransmitters, receptors (AMPA/NMDA/GABA), intracellular **Ca²⁺**, second-messenger / signaling pathways | STEPS (stochastic reaction-diffusion), MOOSE (multiscale), COPASI/BioNetGen (pathway kinetics) | Predicted Ca²⁺ transients & receptor currents vs imaging/electrophysiology |
| **L4 Synaptic plasticity** | Activity-dependent change in synaptic strength; LTP/LTD; calcium-based / STDP rules; learning-related cascades | Calcium-based plasticity (Graupner–Brunel), MOOSE signaling → weight | Predicted weight change on **held-out induction protocols** (STDP curve, frequency dependence) |
| **L5 Cellular maintenance** | Energy (ATP) consumption, ion-pump load, protein production, homeostatic scaling — processes that *materially affect function* | Metabolic/ATP constraint models coupled to L2–L4 | Predicted firing/adaptation changes under metabolic perturbation |

L1–L2 are the electrophysiological core; L3–L5 are the biochemical additions
that distinguish Track B from the connectome models.

## 3. Approach

1. **Start with established tools** (do not reinvent): NEURON/Arbor for
   compartmental electrophysiology; NeuroML2/LEMS for portable, declarative
   channel & cell definitions; STEPS/MOOSE for reaction-diffusion chemistry;
   COPASI/BioNetGen for signaling pathway kinetics.
2. **Fit on a subset, predict the rest.** Partition each data source into
   fit/held-out protocol sets. Parameters (channel densities, pump rates,
   plasticity constants) are fit only on the fit set.
3. **Determine necessary mechanisms experimentally.** Add a mechanism only when
   a held-out prediction failure demonstrates it is needed — a *mechanism
   complexity ladder* mirroring the PRD's neuron/synapse complexity ladder
   (risk register). Each addition must earn its place by improving held-out
   prediction.
4. **Quantify, never eyeball.** Every claim is a held-out error metric with an
   uncertainty interval, recorded via the experiment registry and scorecard.

## 4. Biological data & validation sources (to be cataloged in a manifest)

> These are **living-organism** measurements — the only thing that can move a
> scorecard metric to `validated_against = biological_recording/behavior`.

- **Allen Cell Types Database** — human & mouse cortical neurons: standardized
  patch-clamp current-clamp protocols, reconstructed morphologies (SWC), and
  biophysically detailed / GLIF models. Primary L1–L2 fit + held-out source.
- **Allen biophysical models** — reference parameterizations (comparison, not
  ground truth).
- **NeuroMorpho.org** — human neuron morphologies (L1).
- **ModelDB / Channelpedia / ICGenealogy** — published channel kinetics (L2/L3
  priors; treated as inferred, not measured).
- **Human Brain Project / EBRAINS** — human cellular models & some
  electrophysiology.
- **Calcium-imaging / plasticity-induction datasets** — L3/L4 held-out targets
  (source TBD; human tissue where ethically available, else clearly labeled
  cross-species prior).

Acquisition, checksums, and provenance follow the same manifest convention as
Track A (`data-manifests/`), with the uncertainty ledger separating measured
vs. inferred vs. simulated parameters.

## 5. Sub-gate ladder (capability, not dates)

| Sub-gate | Capability | Exit criterion (held-out, biological) |
|---|---|---|
| **G-N1.0** | Tooling + data foundation | NEURON/Arbor + NeuroML + a chemistry engine installed & smoke-tested; Allen human-neuron data manifest with checksums; one morphology loads and simulates |
| **G-N1.1** | Passive + morphology (L1) | Passive properties (Rin, τ_m, sag) of a specific human neuron predicted within stated tolerance from morphology + passive fit |
| **G-N1.2** | Active electrical (L2) | f–I curve, AP waveform, and spike-frequency **adaptation** predicted on **held-out current-injection protocols**; error + uncertainty reported |
| **G-N1.3** | Chemical signaling (L3) | Ca²⁺ transients / receptor-mediated currents predicted on held-out stimulation |
| **G-N1.4** | Synaptic plasticity (L4) | Synaptic weight change predicted on **held-out induction protocols** (STDP timing curve, frequency dependence) |
| **G-N1.5** | Cellular maintenance (L5) | Metabolic/energetic constraints reproduce observed firing/adaptation changes under perturbation |
| **G-N1.6** | Integrated predictive neuron | Combined model predicts responses under **unseen combined electro-chemical conditions, including adaptation over time**; beats L2-only and reference-model baselines on held-out error |

## 6. Scorecard integration (honesty requirement)

G-N1 metrics MUST declare `validated_against` (see
`projectv.experiments.scorecard.VALIDATION_TARGETS`). Track B's reason to exist
is biological fidelity, so its headline metrics target
`biological_recording` / `biological_behavior`. A model that only matches
another simulation is reported as `reference_simulation` and does **not** count
toward G-N1 exit. The scorecard banner states plainly when no biological
validation has yet been achieved.

Baselines (per PRD): the integrated neuron must beat (a) an L2-only electrical
model and (b) the Track-A simplified-LIF neuron, on held-out biological
prediction — otherwise the added biochemical machinery is unjustified.

## 7. Relationship to Track A, and the G3 hold

- **Convergence:** validated Track-B neurons replace simplified units inside
  Track-A circuits once they demonstrably improve held-out biological
  prediction at the circuit level (future gate).
- **G3 hold:** Track-A perturbation work (G3 lesioning/silencing) is **on hold
  until biological validation criteria are defined** (§5 here supplies the
  template). The Shiu silencing path is a ready lesioning primitive, but a
  lesion prediction is only meaningful against a biological readout, not
  against another simulation. G3 resumes once a `biological_behavior` /
  `biological_recording` validation target and dataset are specified for the
  lesion experiments (V-011).

## 8. Risks specific to Track B

| Risk | Mitigation |
|---|---|
| Overfitting many parameters to few protocols | Strict fit/held-out split; report held-out error only; penalize parameter count |
| "Realistic-looking" mistaken for predictive | Success defined solely as held-out prediction incl. unseen conditions |
| Cross-species priors smuggled in as human fact | Uncertainty ledger: channel kinetics from non-human sources tagged `inferred`, never `measured` |
| Mechanism bloat | Complexity ladder — add a mechanism only when a held-out failure demands it |
| Tool/version drift (NEURON/NeuroML/STEPS) | Pin versions in a manifest; CPU-first reference before any GPU/Arbor acceleration |

## 9. First execution package (G-N1.0)

1. Stand up a Track-B environment (NEURON or Arbor + NeuroML2 + one chemistry
   engine); smoke-test an imported morphology simulating in the reference
   engine.
2. Create `data-manifests/track_b_cellular.yaml` cataloging Allen human-neuron
   electrophysiology + morphology with checksums and the fit/held-out split.
3. Add a `projectv` interface stub for single-cell models paralleling the
   network `NeuronModel` registry, so Track-A and Track-B units share tooling.
4. Define the G-N1.2 held-out protocol set concretely (which Allen stimulus
   sweeps are fit vs. held out) before any parameter fitting.

*No execution has begun; this document is the specification only.*
