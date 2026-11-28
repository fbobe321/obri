# OBRI — BWSI Phase II: Recovering Biological Weights from Preserved Neural Tissue (PRD, 2026-11-17)

**Priority:** P0 · **Program:** Biological Weight & State Identification (BWSI), continues
`docs/BWSI_PROJECT.md` (BWSI-01/02 done; B4/B5 subsumed below). **Publication:** no new public release
authorized.

**Mission:** discover the minimum physical information required to reconstruct a biological circuit's
learned state. **Ultimate motivation (north star, NOT a claim):** nondestructive mind uploading
through faithful digital reconstruction. See the honesty boundary below.

## Honesty boundary (load-bearing — read first)
The "mind uploading" objective is the program's **motivation**, carried verbatim from the directive.
**No OBRI deliverable asserts that mind uploading has been achieved, is achievable, or that any
synthetic reconstruction reads out a real memory.** Everything here is **in-silico sufficiency /
identifiability for MODELLED circuits** (Question B) plus **literature synthesis + experiment design**;
it does **not** establish where real memories are stored or what real tissue exposes (Question A,
data-blocked). Per §9 of the directive: *a model that reconstructs synthetic weights from synthetic
measurements demonstrates only the properties of its simulated measurement process.* A lack of
biological measurements is always an explicit limitation. No mind-upload / captured-a-mind /
"read a brain's weights" claim.

## Five foundational questions
- **Q1** Where is learned information physically represented? (connectivity / efficacy / pre-state /
  post-state / dendritic+neuronal / distributed relations / transient state) — storage vs correlation.
- **Q2** Can one effective scalar weight reproduce biological behaviour — for immediate transmission
  AND for future plasticity (tested separately)?
- **Q3** Which physical properties survive preservation (fixation / resin / cryo / vitrification / ASC
  / other)? Structural preservation ≠ functional-information preservation.
- **Q4** Can functional properties be inferred from STATIC measurements (morphology + molecular
  markers → efficacy, release prob, post responsiveness, STP, LTP, learned responses)?
- **Q5** What is the minimum sufficient biological checkpoint (preserves associations, retention,
  generalization, unseen-input responses, continued learning, relevant dynamics)?

## Experiments
- **BWSI-03 (P0) — Synaptic Weight Decomposition.** Model ladder W0 (connectivity only) → W1 (scalar
  efficacy) → W2 (pre/post) → W3 (location-aware) → W4 (dynamic STP state) → W5 (mechanistic). For
  each: train on MULTIPLE memories, checkpoint, reconstruct in a separate sim, test immediate
  equivalence / retention / unseen inputs / **continued learning** / compute+storage. Deliverable: a
  **complexity-vs-fidelity curve** showing when extra synaptic variables become necessary. Critical:
  a scalar weight may reproduce a PRIOR response yet fail SUBSEQUENT learning — test separately.
- **BWSI-04 (P0, FLAGSHIP) — Static Biological Checkpoint Reconstruction.** Ground-truth circuit with
  known {connectivity, strengths, pre/post states, dendritic params, plasticity, multiple memories};
  train; freeze. The reconstruction agent gets NO hidden params — only **simulated measurements
  resembling what preserved-tissue imaging could reveal**, along a ladder S0 anatomy → S1 synapse
  morphology → S2 +molecular markers → S3 enhanced structural → S4 +limited living-tissue calibration
  → S5 full-state upper bound (inaccessible). Per channel: define the observable, its NOISE, the
  biological assumption that generated it, prevent parameter leakage; multiple independent circuits;
  rarely-activated memories; held-out inputs; retention + subsequent learning. **Safeguards:** do NOT
  encode hidden weights directly into synthetic morphology; do NOT build a measurement simulator whose
  inverse trivially reveals the answer; use **independent generative mappings + adversarial decoys**.
  Deliverable: a **minimum-measurement frontier**. A successful synthetic reconstruction does NOT
  establish real tissue exposes the same information.
- **BWSI-05 (P0) — Preservation & Information Loss.** Focused literature review (web access available):
  synapse morphology pre/post fixation, vesicles/active zones, PSD, receptor localization, molecular
  labeling post-prep, ultrastructure, cryo artifacts, vitrification/fixation tradeoffs, CLEM,
  expansion microscopy. For each method record the 10-field evidence schema (species/tissue, prep,
  modality, resolution, structures measured, markers surviving, pre-preservation function measured?,
  same synapses re-identified?, information lost/not-demonstrated, human-relevance). Deliverable: a
  **preservation information matrix** (state-variable × method × measurement-capability × evidence
  quality) with explicit unknowns. Rule: do NOT infer memory preservation from visible-synapse
  preservation. Every external claim cited + marked verified/PENDING; no invented DOIs/numbers.
- **BWSI-06 (P0, biological-validation DESIGN) — Living-to-Preserved Synapse Ground Truth.** Design (NOT
  run) the experiment that would determine whether preserved synaptic properties predict prior LIVING
  functional strength: measure function alive → condition → preserve SAME tissue → relocate synapses →
  image structure/markers → infer functional params → compare to withheld living recordings. Candidate
  preps (cultured neurons / rodent slices / Drosophila MB / other). Deliverable: a **wet-lab-ready
  measurement specification** (prep, instruments, resolution, controls, metadata schema, sample size,
  data format, analysis protocol, technical risks, potential collaborators). Design task only; no
  authorization to run human/animal experiments; collaborator outreach is owner-gated (drafts only).
- **BWSI-07 (P1) — Memory Storage vs Processing State.** Controlled checkpoint interventions A–F
  (preserve learned synaptic state/reset activity; preserve activity/reset learned state; preserve
  connectivity/randomize functional params; preserve strength/reset STP; preserve learned params/
  perturb intrinsic excitability; preserve operating points/perturb dendritic processing). Evaluate
  immediate / associations / retention / generalization / subsequent learning / recovery. A variable
  may be unnecessary to RESTORE a prior behaviour yet essential to CONTINUE learning — report
  separately. Coordinate interfaces with BWSI-03.
- **BWSI-08 (P1) — Minimum Biological Checkpoint Architecture.** Integrate into an explicit, versioned,
  machine-readable **candidate checkpoint schema**: reusable processing library (neuron/synapse/
  dendrite/plasticity/neuromod models) + individual-specific checkpoint (connectivity, functional
  synaptic params, cell operating points, persistent molecular/cellular states, learned mods, relevant
  dynamic state). Every field carries biological justification, acquisition method, required precision,
  measurement uncertainty, evidence level, known reconstruction failures. Do NOT promote a synthetic
  variable to a mandatory biological field without biological evidence.

## Independent scientific review (§9)
A reviewer independent of the implementation agents checks every experiment for: ground-truth leakage,
synthetic-measurement assumptions, circular reconstruction, hidden refitting, overfitting to generated
morphology, artificially-easy inverse problems, missing biological baselines, unsupported molecular
claims, statistical uncertainty, unreported negatives.

## Execution (staged fleet — dependency-aware, compute-economical)
Directive §10 names parallel Agents A–F. To respect dependencies (BWSI-04/06/07/08 build on BWSI-03's
decomposition; the reviewer runs on completed work) and the directive's own "avoid unnecessary compute"
+ "on interrupt, preserve partial work and resume only incomplete tasks" (we hit a session rate limit
in Phase I), the fleet runs in WAVES, each experiment audited + scoreboard-integrated by the director
before dependents launch:
- **Wave 1 (no upstream dependency):** BWSI-03 (decomposition ladder) + BWSI-05 (preservation lit).
- **Wave 2:** BWSI-04 (flagship, on BWSI-03's component ladder) + BWSI-06 (wet-lab design, informed by
  BWSI-03/04).
- **Wave 3:** BWSI-07 + BWSI-08 + independent review (BWSI-R) over all completed experiments.

## Acceptance criteria (§11)
(1) scalar-weight sufficiency known in the tested models; (2) conditions requiring pre/post or
intracellular state identified; (3) checkpoint fidelity vs simulated structural/molecular information
measured; (4) documented assessment of what real preservation retains + unknowns; (5) a technically
specific living-to-preserved experiment design; (6) a candidate checkpoint schema with uncertainty +
evidence classes; (7) all results (incl. failures) independently reviewed + reproducible. A lack of
biological measurements remains an explicit limitation throughout.

## Governing principle
A memory has a physical basis, but not every physical detail is necessary to reconstruct it. OBRI's
objective is the minimum sufficient physical representation of learned neural information, then whether
it can be measured and preserved — not the most detailed simulator. Preserve frozen baselines + negative
results. No new public findings without approval.
