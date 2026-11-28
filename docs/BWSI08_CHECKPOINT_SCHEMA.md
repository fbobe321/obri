# BWSI-08 — Candidate Biological Checkpoint Schema (scientific justification)

**Milestone BWSI-08 of BWSI Phase II.** Companion to `experiments/EXP-BWSI08/checkpoint_schema.json`
(versioned, machine-readable, v0.1-candidate). 2026-11-17. Integrates BWSI-01..07 + the independent
review. No new experiment — a synthesis/specification.

> **Status (read first).** This is a **CANDIDATE** schema derived from **in-silico modelling
> (Question B)** and **literature synthesis**. The biological validity of **every** field is
> **DATA-BLOCKED (Question A)**. It is **not** a validated biological specification, and it is **not**
> a claim that any memory can be read from preserved tissue or that a mind can be uploaded. Per the
> program rule: **no synthetic variable is promoted to a mandatory *biological* requirement without
> biological evidence** — none exists yet, so every field carries an explicit evidence tag in
> `{in_silico, literature, data_blocked}`.

## Structure
The schema has two parts, mirroring the PRD §8:
1. **Reusable processing library** — model *types* + defaults shared across individuals (neuron, synapse,
   dendrite, plasticity, neuromodulation). The checkpoint references a library *version*, it does not
   re-store these per individual.
2. **Individual-specific checkpoint** — what must be measured/stored for *one* circuit: connectivity,
   functional synaptic parameters, learned modifications, cell operating points, persistent molecular
   states, relevant dynamic state.

Every field records: biological justification · acquisition method · required precision · measurement
uncertainty · evidence level · known reconstruction failures.

## What the phase established, mapped onto the schema

**The memory is the learned gain + its localization (persistent); everything fast is recoverable state.**
BWSI-07's recovery asymmetry is the backbone: the per-synapse learned gain `g` does **not** self-recover
after perturbation (persistent, memory-bearing), while electrical state, short-term traces, and intrinsic
excitability all self-recover (temporary). So `learned_modifications` + the `connectivity` that
*localizes* them are mandatory; `relevant_dynamic_state` is discardable for restoring a prior memory.

**A scalar weight is not enough — the synapse model must carry pre/post.** BWSI-03: a single effective
weight reproduces only a *linear* readout under a non-presynaptically-read rule; the nonlinear spiking
response and continued learning under the Davidson rule both need the W2 (release × postsynaptic-gain)
decomposition. Hence `synapse_model_SPU` mandates pre/post, and `functional_synaptic_parameters` splits
into a structurally-measurable postsynaptic factor and a **release** factor.

**The release factor is the one field structure cannot give you — and it is the whole bottleneck.**
Three independent results converge on it: BWSI-05 (no preservation method demonstrably retains release
probability / functional weight / plasticity state), BWSI-04 corrected (static structure recovers the
memory *pattern* but not its functional *magnitude*; and the sensitivity sweep showed that even a little
living-tissue calibration does **not** reliably recover release once it carries realistic unrecoverable
variance — the earlier S4 "win" was contingent and was retracted), and BWSI-06 (release-probability
recovery is a *designed null* — the experiment's job there is to quantify the gap, not close it). This
is captured as the schema's single `critical_measurement_gap`.

**Continued learning needs more than restoration.** BWSI-07's restore≠continue (and the dopamine-ablation
diagnostic) is why `plasticity_rule` and `neuromodulation` are in the library as continue-essential but
restore-unnecessary: you can lose the ability to learn while keeping a stored memory, and vice versa.

**Honest nulls kept as nulls.** `dendritic_integration` is an architectural null in the tested
point-neuron MBON (BWSI-07 F) — recorded as "not established as a store here," not inflated into a
requirement; `cell_operating_points` gate *expression* but store nothing (BWSI-07 E).

## Evidence-level distribution (the honesty ledger)
- **in_silico** (OBRI modelling sufficiency/identifiability): NPU precision, SPU pre/post requirement,
  gain sparsity/precision, connectivity localization, plasticity/neuromod roles, dynamic-state
  discardability, operating-point gating.
- **literature** (BWSI-05 verified): connectivity/geometry/receptor-count preservation; release/weight/
  plasticity-state NOT preserved.
- **data_blocked**: the release factor, the full functional weight, the molecular-substrate→gain map,
  and the *biological validity of every field*. This is the majority of what matters for a real
  individual, and it is explicitly unresolved.

## Highest-value next biological step
Close the `critical_measurement_gap`: determine whether the functional weight — specifically its
**release** component — can be recovered from preserved tissue, validated against the *same synapse's*
prior living function. That is exactly the experiment **BWSI-06** specifies, and it is the field's
missing experiment (BWSI-05). Until it is run, the schema's mandatory functional fields remain
candidates with a data_blocked validity gap.

> **Scope correction (director/user, 2026-11-17) — do not over-read the release result.** BWSI-04 shows
> that an *irreducible-release-variance assumption in our MODELS* prevents recovery, and BWSI-05 shows
> release probability has no *demonstrated* static structural correlate *in the current literature*.
> Neither establishes that **real** biological release probability lacks a recoverable molecular/
> structural signature. Active-zone protein stoichiometry (RIM, Munc13, Bassoon, RIM-BP), docked-vesicle
> count, Ca_v channel density, and cleft geometry are candidate signatures that *might* predict release
> and *might* survive preservation — **this is open.** BWSI-06 must be framed to **test release-signature
> recoverability as its primary hypothesis**, with the null (no recoverable signature) as the fallback
> outcome — not assumed from the outset.

## What this schema does and does not establish
**Does:** give a versioned, machine-readable, evidence-tagged *candidate* for the minimum information a
behaviour-reproducing checkpoint of a modelled circuit needs, with every field's provenance, precision,
uncertainty, and known failure modes — and it localizes, sharply, the one measurement that gates the
whole enterprise (the release/functional-weight factor). **Does not:** establish that real neurons are
captured by these fields, that preserved tissue exposes them, or that any real memory can be read or a
mind uploaded. It is a hypothesis-structuring artifact; biological validity is data-blocked.
