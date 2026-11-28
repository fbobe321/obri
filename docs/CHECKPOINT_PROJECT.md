# OBRI — Biological Checkpoint Project (PRD, 2026-11-16)

**Priority:** P0 (new primary research direction) · **Parent:** OBRI v2.x · runs alongside the
fly + human-neuron programs, which supply the models/benchmarks it probes.

## Central question
**What is the MINIMUM information required to capture a (biologically-grounded) neural circuit
and recreate its LEARNED behavior in a separate digital simulation** — such that the
reconstruction preserves learned information AND responds correctly to previously-unseen inputs?

This is a **sufficiency / identifiability** question, answerable IN SILICO with known ground truth
(the OBRI-RC philosophy) — no external data for the engineering-feasibility phase.

## Three components
- **NPU (Neuron Processing Unit):** a reusable computational model of a biological neuron — its
  processing rules (LIF/AdEx/ion-channel dynamics) + internal state. (We have: EXP-N01/N02 ladder,
  HUM10 identifiability, NI04.)
- **SPU (Synapse Processing Unit):** a model of each synapse — connection strength, transmission
  (PPR/release-probability), plasticity rule + plastic state. (We have: plastic_synapse.py,
  unified_rule.py, synapse_ppr.py, VF02.)
- **Biological checkpoint:** the smallest collection of {connectivity, parameters, states} needed
  to reconstruct a PARTICULAR trained circuit.

## The critical experiment (the loop)
1. **TRAIN** a bio-grounded circuit on a task (e.g. the MB odor-association circuit, PL04/PL11).
2. **CHECKPOINT** = capture {connectivity + NPU params/state + SPU params/plastic-state + valence}.
3. **RECONSTRUCT** the circuit in a SEPARATE simulation from the checkpoint.
4. **VERIFY** it preserves learned behavior AND generalizes to UNSEEN inputs.
5. **MINIMALITY FRONTIER:** systematically ABLATE/COARSEN the checkpoint (drop states, quantize
   params, store learned-weight-deltas vs full weights, **replace exact wiring with a COMPETENT
   GENERIC of the matched class + learned weights** [axis-C connection], drop non-identifiable
   params [HUM10/NI04]) to find the SMALLEST checkpoint that still preserves behavior + generalization.

## Connections to existing OBRI results
- **Axis-C thesis** (META_WHAT_WIRING_BUYS): if specific wiring adds no predictive value over a
  competent generic of the class, a minimal checkpoint may store {class + learned state}, NOT every
  synapse — a precise, testable minimum-information claim (the PL18 competent-generic machinery is
  directly reusable).
- **Identifiability** (NI04, HUM10): degenerate/non-identifiable NPU params need not be checkpointed
  (they don't change held-out I/O); identifiable ones must. The HUM10 degeneracy map IS a checkpoint
  spec for the human NPU.
- **Checkpoint/restore** already exists in PL01 (FixedWeightMBCompartment.checkpoint/restore) and the
  OBRI-RC interface (checkpoint()/restore()).

## HONESTY GUARDRAILS (hard — carried from the whole program)
- The engineering-feasibility phase is **SYNTHETIC / in-silico**: it establishes that a checkpoint
  can round-trip a KNOWN circuit's learned behavior. **It does NOT establish biological validity** —
  that a real neuron/circuit is captured by these NPU/SPU variables. That requires independent
  biological measurements (identifiability of the real cell's mechanisms), which are data-blocked.
- **Do NOT claim "mind uploading," "captured a mind," or biological reconstruction.** This measures
  checkpoint SUFFICIENCY for a MODELED circuit's behavior. The biological-validity gap is explicit.
- Minimality claims need the COMPETENT-GENERIC discipline (PL18 lesson): "smaller checkpoint still
  works" must beat a trivial baseline (e.g. a random-reinit of the dropped component), not just
  survive ablation.
- Preserve negatives (a component whose removal breaks reconstruction is indispensable — report it);
  distinguish engineering-feasibility (synthetic) from biological-validity (data-blocked) everywhere.

## Milestones — ALL in-silico milestones COMPLETE (2026-11-16); biological validity remains DATA-BLOCKED
- **C1** checkpoint round-trip: exact reconstruction of a trained circuit's learned behavior from a
  full checkpoint (engineering feasibility). **DONE — EXP-CHKPT01 [b742866]:** bit-exact round-trip.
- **C2** minimality frontier: which {connectivity / NPU / SPU / state} components + what precision are
  INDISPENSABLE vs discardable, with competent-generic baselines. **DONE — EXP-CHKPT01 [b742866]:**
  NPU state discardable, weights 2-bit min, gain sparse, KC→MBON identity discardable (axis-C).
- **C3** generalization: the reconstructed circuit responds correctly to UNSEEN inputs (not just
  replays training). **DONE — EXP-CHKPT03 [5aa57f6]:** overlap-graded generalization; PN→KC resolves
  into consistency+class+values indispensable, exact identity discardable (axis-C tie, no counter).
- **C4** NPU/SPU minimality per unit: the minimal per-neuron (NPU) + per-synapse (SPU) checkpoint that
  preserves held-out I/O (ties to HUM10/NI04 identifiability). **DONE — EXP-CHKPT02 [6f67c98]:**
  identifiability = a precision/bit-allocation rule (degeneracy is joint-refit, NOT a deletion licence).
- **Composition capstone** (serialized combined minimal checkpoint): **DONE — EXP-CHKPT04 [c8e8023]:**
  all minimizations compose cleanly; ~24 KB, ~11×/183× smaller; clean three_factor rule only.
- **C5** the biological-measurement spec: exactly what would need to be MEASURED in a real cell/circuit
  to populate a valid checkpoint (the bridge to biological validity; data-blocked, documented).
  **DONE — docs/research/CHKPT05_BIOLOGICAL_MEASUREMENT_SPEC.md:** measurement list + precision targets;
  biological validity (E3) explicitly DATA-BLOCKED on the named request-only measurements.

**Status:** the project's autonomously-answerable (in-silico sufficiency/identifiability) question is
ANSWERED. Remaining work is biological and data-gated (the C5 measurement list) — not autonomously
unblockable. Preserved negative throughout: results are clean for the `three_factor` rule; the noisy
`magnitude_dependent` (v2.1 bidirectional) rule does not yield a clean/composing minimal checkpoint.
