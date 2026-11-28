# CHKPT05 — The Biological-Measurement Spec (C5): what a wet lab would need to record to populate a valid checkpoint

**Milestone C5 of the OBRI Biological Checkpoint Project.** Synthesis document (director),
2026-11-16. No new experiment — this consolidates the measured results of CHKPT01–04 into a single
answer to the project's bridging question: *given that the in-silico experiments tell us which
variables a checkpoint must carry, exactly what would a biologist have to MEASURE in a real cell /
circuit to populate a checkpoint that reproduces its learned behaviour?*

> **Read this first — the biological-validity gap (hard honesty).** Everything below is derived from
> **synthetic / in-silico** experiments on **modelled** circuits (AdEx NPUs, a connectome-constrained
> MB compartment, biologically-motivated plasticity rules). They establish **checkpoint SUFFICIENCY
> for a modelled system's behaviour** and the **identifiability structure of the models**. They do
> **NOT** establish that a real neuron *is* an AdEx unit, that a real synapse *is* our SPU, or that a
> real MB *is* captured by these variables. This document specifies the measurements that *would be
> needed to test that* — it is the bridge, and the bridge is **data-blocked**. No claim of mind
> uploading, captured minds, or biological reconstruction is made or implied.

---

## 1. The checkpoint, as established in silico

A behaviour-reproducing checkpoint of the trained MB circuit decomposes into four parts. For each,
CHKPT01–04 measured what is **indispensable**, what is **discardable** (regenerable or
non-identifiable), and at **what precision** — always against a competent-generic / random-reinit
baseline (the PL18 discipline), never by bare ablation.

| Part | Indispensable (must store / measure) | Discardable (regenerate or omit) | Established by |
|---|---|---|---|
| **Connectivity** | matched-class **spec** (degree/sparsity/claw statistics) + **contact VALUES** (w0) + a **consistent** map (matrix or a regenerable seed) | the exact synapse-by-synapse **identity**, at BOTH stages (PN→KC and KC→MBON) — a competent class-matched generic ties real | CHKPT01 (KC→MBON), CHKPT03 (PN→KC), CHKPT04 (both, composed) |
| **NPU** (per-unit) | operating-point params; for the AdEx cell: passive core + `vth` (~10 bits) + `DeltaT` (~8 bits), measured **per-neuron** | dynamic state (re-inits); `vreset` (~1 bit); `a`, and `b`/`tau_w` individually (coarse pair) | CHKPT02 (C4), CHKPT01 (state) |
| **SPU** (per-synapse) | the **learned gain** `g` (the memory) — as sparse deltas, ≥2 bits for sign/direction, ≥4 bits for magnitude | eligibility traces + rule params **for readout** of an already-trained circuit (needed again only for FURTHER learning) | CHKPT01, CHKPT03, CHKPT04 |
| **State** | for mid-trajectory restart: the **fast membrane V** | adaptation `w` in weakly-adapting regimes; all state for rest-start reads (re-equilibrates) | CHKPT02 |

The composed, serialized minimal checkpoint (CHKPT04) is **~24 KB — ~11× smaller than the compact
full checkpoint and ~183× smaller than dense** — and reconstructs learned behaviour + unseen-input
generalization bit-faithfully for the clean `three_factor` rule. **It does not compose for the noisy
`magnitude_dependent` rule** (preserved negative): the spec below is stated for the regime where the
local rule produces a clean, identifiable learned state.

---

## 2. The biological-measurement spec

What a recording program would have to deliver to *populate* (not yet validate) such a checkpoint.

### 2a. Per-neuron (NPU) — from CHKPT02
**MUST measure, per neuron:**
- **Passive core** `gL, C, EL` — subthreshold current steps.
- **`vth`** (spike threshold) — rheobase + f–I curve.
- **`DeltaT`** (spike-onset sharpness) — phase-plane `dV/dt` at threshold / f–I curvature near rheobase.

**NEED NOT measure precisely / per-neuron (for a step-input behaviour checkpoint):**
- `vreset` — weakly identified; a canonical `EL`-relative value suffices (~1 bit).
- `a` (subthreshold adaptation coupling) — degenerate, ~zero held-out effect.
- `b`, `tau_w` **individually** — charge-degenerate pair; only a **coarse identified combination** is needed.

> **Load-bearing caveat (corrected finding, CHKPT02):** this "need-not-measure" set is **relative to
> the held-out input class** (here, long-square steps). The degeneracy of `a`, `b`, `tau_w` is a
> *joint-refit* property, **not a licence to delete them** from a fixed checkpoint. If the behaviour
> to be reproduced spans **recovery-gap / sub-rheobase ZAP** protocols (the HUM10 disambiguating
> stimuli), adaptation becomes **identifiable and I/O-relevant**, and those params re-enter the
> checkpoint at higher precision. *The minimal checkpoint is defined with respect to the input
> distribution it must generalize over.* A measurement program must therefore first fix the target
> behavioural input class, then measure to the identifiability that class demands.

### 2b. Connectivity — from CHKPT01, CHKPT03, CHKPT04
**MUST measure:**
- The **class statistics** of each projection: PN→KC claw-count / convergence / sparsity; KC→MBON
  per-MBON convergence and per-compartment contact counts.
- The **contact VALUES** (the `w0` baseline efficacy the readout uses) — per the EM/physiology caveat
  below, these are the single most load-bearing connectivity quantity.
- A **consistent** realization of each map. The exact wiring can be stored as a seed, **but the seed
  used at reconstruction must be the one the learned gains were trained against** (CHKPT03 T2: a
  mismatched-but-competent map collapses retention −70%→−9%). Biologically this means: you do not need
  to trace every synapse, but you **do** need the learned weights to be indexed to *a* fixed, recorded
  wiring realization.

**NEED NOT measure:**
- The **exact identity** of which PN contacts which KC, or which KC contacts which MBON. A competent
  class-matched generic + the learned state ties the real wiring on specificity and unseen-input
  generalization at **both** stages (axis-C held, **no counter** found). This is the strongest and
  most surprising part of the spec: *for reproducing learned behaviour, the connectome's value is its
  class + contact strengths, not its specific edge list.*

> **The EM-contacts ≠ functional-strength caveat (program-wide, PL01/PL13/BV01) is the key open
> biological risk here.** Our `w0` comes from EM contact counts; the spec says contact *values* are
> indispensable, but whether EM contact count is a faithful proxy for functional synaptic weight is an
> **empirical question requiring physiology** (paired recordings / per-bouton release measurements —
> exactly the Davidson/Hige and Stahl data OBRI has flagged as request-only). If contact count is a
> poor proxy, the "measure contact values" requirement becomes "measure functional weights," which is
> substantially harder.

### 2c. Per-synapse learned state (SPU) — from CHKPT01, CHKPT04
**MUST measure:** the **learned weight change** at each plastic synapse — equivalently, the
*before→after* synaptic efficacy across conditioning — as a **sparse** quantity (only ~7% of synapses
change) at modest precision (≥2 bits for the sign/direction of the memory trace, ≥4 bits to also
reproduce its magnitude). Biologically this is: compartment-resolved KC→MBON efficacy before and after
learning, for the subset that changes.

**NEED NOT measure for readout:** the eligibility traces and rule parameters — *unless* the checkpoint
must support **further learning**, in which case the plasticity-rule parameters become indispensable.

### 2d. State — from CHKPT02
**MUST measure** only for mid-trajectory restart, and then it is the **fast membrane voltage** that
dominates (not the slow adaptation variable, in weakly-adapting cells — the opposite of the naive
guess). For the standard "reset and present a stimulus" read protocol, **no state need be measured**
(the circuit re-equilibrates).

---

## 3. What this spec does and does not buy

**Does:** it converts "capture the circuit" into a **finite, prioritized measurement list** with
explicit precision targets, and it says what you can *skip* — most of the per-edge connectome, most of
the adaptation-parameter precision, and all dynamic state for reset-reads. It makes the minimality
claims falsifiable: each "need-not-measure" is a bet that a competent generic + the measured state
reproduces held-out behaviour, testable the moment real data exists.

**Does not:** validate that the chosen model family (AdEx NPU, our SPU, the MB plasticity rule) is the
right one for the real system. That is the **E3 / biological-validity** step, and it is **data-blocked**
on exactly the measurements this document specifies — most pointedly the **per-bouton functional
weight** data (Davidson/Hige) that would settle the EM-contacts≠strength risk, and the
**compartment-resolved before/after efficacy** that would populate §2c. Those are request-only datasets
(see `docs/correspondence/`, drafts only, owner-gated — not sent).

**The honest status of the whole project:** CHKPT01–04 answer the **engineering-feasibility /
sufficiency** question — *a checkpoint of these variables, at these precisions, round-trips a modelled
circuit's learned behaviour and generalizes to unseen inputs, and the minimal such checkpoint is small
and composes cleanly.* C5 specifies the **bridge** to biological validity. Crossing it requires the
biological measurements named above; until then, every claim here is **in-silico, about models**, and
the minimal checkpoint is a statement about **information sufficiency for a modelled system**, not
about any real brain.

---

## 4. Milestone status

| Milestone | Status | Artifact |
|---|---|---|
| C1 checkpoint round-trip (engineering feasibility) | DONE | EXP-CHKPT01 |
| C2 circuit minimality frontier | DONE | EXP-CHKPT01 |
| C3 generalization to unseen inputs + PN→KC minimality | DONE | EXP-CHKPT03 |
| C4 NPU/SPU per-unit minimality (identifiability) | DONE | EXP-CHKPT02 |
| Composition capstone (serialized combined minimal checkpoint) | DONE | EXP-CHKPT04 |
| **C5 biological-measurement spec (the bridge)** | **DONE (this doc) — biological validity remains DATA-BLOCKED** | CHKPT05 |

The Biological Checkpoint Project's in-silico milestone set is complete. The remaining work is
**biological** and **data-gated**: the measurements in §2, which would move individual requirements
from "specified" to "tested." Those are not autonomously unblockable.
