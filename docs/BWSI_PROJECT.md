# OBRI — Biological Weight & State Identification (BWSI) (PRD, 2026-11-16)

**Priority:** P0 (new research initiative) · **Parent:** builds directly on the NPU/SPU and
Biological Checkpoint work (`docs/CHECKPOINT_PROJECT.md`, CHKPT01–05). Runs alongside the fly +
human-neuron programs, which supply the models it probes.

## Motivation (the user's framing)
In an artificial network we *designed* where the weights and activations live. In a biological
neuron, nature designed it and we must **reverse-engineer** it. The closest biological analogue of an
LLM weight is **synaptic efficacy**, but it is not one number — it is a small set of parameters and
state variables (presynaptic release, postsynaptic receptors, dendritic location, plasticity state,
neuromodulation). The analogue of an activation is the neuron's rich **dynamic electro-chemical
state** (membrane & dendritic voltage, calcium, ion-channel states, short-term synaptic traces). A
spike is an *observable output*, not the whole internal state — two neurons can spike identically
today yet differ tomorrow if their hidden states differ.

## Two distinct questions (keep them separate — they may not share an answer)
- **Question A — Where does a biological neuron store information?** Synapses, receptors,
  cell-specific excitability, longer-lived molecular changes. **Empirical / biological.
  DATA-BLOCKED** for validation (needs real recordings).
- **Question B — What is the MINIMUM representation of that information required for a FUNCTIONAL
  digital copy?** An **engineering / information-theory** question, answerable **in silico** with
  known ground truth. **This is BWSI's autonomously-answerable target.**

A memory maintained by dozens of molecular processes may have its *functional consequences*
reproducible by a few NPU/SPU numbers. **That is the hypothesis BWSI tests** — in silico, for
modelled circuits — without asserting it holds for real brains.

## The method (the user's key move): reverse the usual approach
Do **not** start by deciding what a scanner must measure. Instead:
1. Start from a small circuit that has **learned** something (we have: the trained MB compartment,
   PL04/CHKPT01).
2. Determine which **variables must be reproduced** to retain the learning (CHKPT01–05 did this at the
   *variable* level; BWSI does it at the **measurement-channel** and **causal** level).
3. **Then** design the measurements that would recover those variables.

## Three sub-questions BWSI adds on top of CHKPT01–05
CHKPT01–05 read ground-truth variables directly. BWSI asks the harder, realistic questions:

### (I) The measurement-channel sufficiency ladder
You do **not** get the latent variables — you get only what a **technique would OBSERVE**, and must
**INFER** the checkpoint from those observables. Which channel first recovers behavior-retaining state?
Mapping the user's table onto what our models expose:

| Measurement channel (observable) | What it could recover | Ladder rung |
|---|---|---|
| Spikes only (MBON/KC counts to a probe battery) | output timing + some effective dynamics | L1 |
| Spikes + membrane/subthreshold readout | more electrical state / excitability | L2 |
| + paired stimulation (pre-spike → post-response) | functional connection strength per edge | L3 |
| + calcium / neurotransmitter-release proxy | pre- vs post-synaptic decomposition, release state | L4 |
| + structure (connectivity class) | anatomy tied to measured function | L5 |
| + before/after learning **+ causal perturbation** | which changes STORE the learning (causal) | L6 |

Verdict per rung = feed the inference algorithm ONLY that rung's observables from the trained
ground-truth circuit, reconstruct in a separate sim, test **retained learned behavior + unseen-input
generalization**. (Generalizes NI04/HUM10 from the single-neuron case to the full checkpoint.)

### (II) Current activation vs stored memory (the user's §5 insight)
We likely do **not** need the precise voltage of every neuron to recreate long-term memories, but we
**may** need particular synaptic / cellular states that **persist when the neuron is silent**. Sharp
in-silico dissociation: (a) hide all dynamic activation (reset to rest), keep persistent synaptic
state → behavior should RETAIN; (b) keep an activation snapshot, hide persistent synaptic state →
behavior should be LOST. Proving the memory lives in the silent-persistent synaptic state, not the
current activation. (Consistent with CHKPT01's "NPU dynamic state discardable" but made the explicit,
load-bearing claim.)

### (III) Causal necessity ≠ correlation (the user's Experiment C — "most important")
A change that **correlates** with learning is **not necessarily** the information that **stores** the
memory. BWSI requires **causal** evidence: ablate/reverse the candidate store → is learned behavior
abolished? restore → recovered? And the discriminating rigor test: plant a **correlated-but-non-causal
decoy** change (a variable that co-varies with training but does not drive the readout) and verify (a)
a naive "store everything that changed" reconstruction is misled by it, while (b) the causal
perturb-and-measure test correctly identifies the true store and rejects the decoy.

## Honesty guardrails (hard — carried from the whole program)
- BWSI answers **Question B in silico**: checkpoint/measurement **sufficiency for a MODELLED
  circuit's behavior**, and the **identifiability structure of the models**. It does **NOT** establish
  where real biological memories are stored (Question A) — that needs experimental recordings and is
  **DATA-BLOCKED**.
- **Distinguish recovering state in a synthetic model from discovering where real memories live** —
  everywhere, explicitly.
- **No mind-uploading / captured-a-mind / biological-reconstruction claims.** The user's north-star
  motivation (the biological equivalent of a portable checkpoint; whether nondestructive measurement
  could capture it) is acknowledged as *motivation*, not as a claim we have met.
- **Causal > correlational** (III): a sufficiency reconstruction must not be credited as "found the
  memory" without the causal test; preserve negatives; competent-generic / baseline discipline (PL18);
  no refit/leakage; frozen reuse read-only.

## Milestones
- **B1** measurement-channel sufficiency ladder (I) on the trained MB circuit: which rung first
  retains learned behavior + generalization, inferring the checkpoint from observables only.
- **B2** causal necessity (III): ablate/restore the candidate store + the planted-decoy discipline;
  show correlation-with-learning is insufficient and perturb-and-measure is the adjudicator.
- **B3** activation-vs-memory dissociation (II) formalized across circuits (silent-persistent state is
  the memory locus; current activation is not).
- **B4** SPU weight decomposition: is the "effective weight" (one measured number) sufficient, or are
  the pre/post/location/plasticity/neuromod components separately needed for held-out behavior?
  (ties to Davidson Ca≠ACh, PL16/PL17 — in silico).
- **B5** the measurement-design output: for each behavior-carrying variable BWSI identifies, the
  concrete recording that would recover it (the bridge; extends CHKPT05; data-blocked validation).
