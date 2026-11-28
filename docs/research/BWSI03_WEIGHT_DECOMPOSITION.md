# BWSI-03 — Synaptic Weight Decomposition (complexity-vs-fidelity)

**Program:** OBRI BWSI Phase II, Q2 (P0). **Evidence class:** `synthetic_validation` / in-silico
(Question B — minimum sufficient *representation* for a MODELLED circuit). **e3_biological:**
`not_evaluable` (no biological synaptic-decomposition recording; DATA-BLOCKED).
**Code:** `experiments/EXP-BWSI03/exp_bwsi03.py` · `result_bwsi03.json` · `tests/test_bwsi03.py`.

## Question (Q2)
Is a single **scalar** synaptic weight sufficient to reproduce biological behaviour, or are separate
internal variables necessary — and does the answer **differ** for (a) reproducing a **prior learned
response** vs (b) supporting **continued learning**?

## Honesty boundary (read first)
This measures the sufficiency of per-synapse **representations** for a MODELLED circuit's behaviour
and its continued learning (Question B). It does **not** establish where real memories live
(Question A), nor what real preserved tissue exposes. **No mind-uploading / captured-a-mind /
biological-readout claim.** Each checkpoint below W5 stores **only** its level's variables (no
ground-truth leakage; enforced by a key-set self-check — `tests/test_bwsi03.py::test_no_ground_truth_leakage`).
No refit on the scored held-out memories. Negatives and per-seed disagreement are preserved.

## Setup
Ground-truth circuit = the PL01 `gamma1pedc` mushroom-body compartment (REAL FlyWire structure:
263 PN, 4032 KC, 2 MBON, 2 DAN, 4214 KC→MBON edges; MODELLED dynamics). It is trained by the
frozen `plastic_synapse` LOCAL rule (PL04 protocol) on **2 distinct prior memories** (odor pairs
A, B: CS+ paired with compartmental PPL1 dopamine, CS− unpaired). We then checkpoint the trained
state at each ladder level, reconstruct a **separate** rule from that checkpoint only, and evaluate
both axes against the direct ground-truth circuit. Primary rule = `three_factor` (directive); the
bidirectional **`magnitude_dependent`** (Davidson strong-depress/weak-potentiate) rule is reported
alongside. 4 seeds, `torch.set_num_threads(1)`, ~108 s wall.

### The ladder (how richly each KC→MBON synapse is stored)
| Level | Per-synapse representation | Models | Abstracts |
|---|---|---|---|
| **W0** | connectivity + one **population-average** efficacy (no individual strength) | which edges exist | the memory itself — **FLOOR** |
| **W1** | **scalar efficacy** `w_eff = g·w0` (one number/edge; CHKPT01 baseline) | the linear MBON readout | the presynaptic release scale + the separate gain |
| **W2** | **pre/post**: raw contact (→ bouton **and** baseline `w0`) + learned gain `g` | pre/post decomposition | dendritic location, dynamics, biochemistry |
| **W3** | W2 + dendritic-location weight | electrotonic position | (point neuron ⇒ no location term) |
| **W4** | W3 + short-term plasticity state (Tsodyks-Markram `u,x`) | release dynamics | (memory not stored in STP here) |
| **W5** | W4 + receptor/calcium variables == **full ground truth** | mechanism | — **UPPER BOUND** |

**What the model actually uses.** The MBON readout consumes **only** `g·w0`; the presynaptic bouton
**never** enters it. Plasticity **does** read it: the magnitude-dependent rule's *sign* is set by the
presynaptic Ca proxy (bouton), and the three_factor rule's weight-dependent bound acts on the
separated gain `g`. That dissociation is the whole result.

## Complexity-vs-fidelity curve
Fidelity = behavioural agreement with the ground-truth circuit, normalized by the W0 floor
(0 = floor, 1 = exact GT); mean over 4 seeds. Prior fidelity is on the **linear rate readout** (the
standard MB behavioural readout, which plasticity acts on). Storage is analytic (edge identity +
float64 values).

| Level | floats/edge | storage (bytes) | **prior** fidelity | **continued** fidelity `three_factor` | **continued** fidelity `magnitude_dependent` |
|---|---|---|---|---|---|
| W0 | 0.0 | 6 855 | 0.00 | 0.00 | 0.00 |
| **W1** | 1.0 | 40 559 | **1.00** | **1.00** | **0.855 ± 0.086** |
| **W2** | 2.0 | 74 271 | 1.00 | 1.00 | **1.00** |
| W3 | 3.0 | 107 983 | 1.00 | 1.00 | 1.00 |
| W4 | 5.0 | 175 407 | 1.00 | 1.00 | 1.00 |
| W5 | 6.0 | 209 135 | 1.00 | 1.00 | 1.00 |

Compute per level (reconstruct + evaluate) is ~0.03–0.05 s/level/seed; dominated by the one-off KC
code computation, not by the representation.

## Lowest-sufficient-W (≥ 0.90 of GT fidelity; continued also requires GT-sign match on all seeds)
| Rule | prior response (a) | continued learning (b) | **gap** |
|---|---|---|---|
| `three_factor` (primary) | **W1** | **W1** | **0 levels** |
| `magnitude_dependent` (Davidson) | **W1** | **W2** | **1 level** |

## Headline
- **A scalar synaptic weight (W1) is sufficient to reproduce the PRIOR learned response** —
  immediate linear readout (bit-exact), retention, and unseen-input (novel-odor) generalization — at
  1 float/synapse.
- **For the bidirectional Davidson rule it is INSUFFICIENT for CONTINUED learning.** Reconstructing
  subsequent plasticity needs the **pre/post decomposition (W2)**, which recovers the presynaptic
  release/bouton scale and separates the learned gain. From the scalar alone the bouton must be
  inferred from `w_eff` (col-normalized, already-trained efficacy — not the raw release scale), so
  the magnitude-split crossover `theta` is wrong and new learning diverges from ground truth
  (fidelity 0.855, CI below 0.90). **W2 recovers the true bouton exactly and matches GT.** This
  **W1→W2 gap** is the result.
- **The gap is rule-dependent (preserved honestly, not averaged away).** For `three_factor`
  (multiplicative, depression-only, reads **no** presynaptic sign variable) the g/w0 split *commutes*
  through the update, so the scalar W1 already matches GT for continued learning — **no gap**.
  Whether a scalar suffices for continued learning therefore depends on whether the plasticity rule
  reads a **readout-irrelevant presynaptic state variable**.

## Preserved negatives / honest caveats
- **Richer than W2 buys nothing here.** W3 (location), W4 (STP), W5 (biochemistry) reconstruct a
  behaviourally identical rule to W2 on both axes — the GT MBON is a point neuron (no dendritic-
  location term) and the protocol uses binary KC codes with per-presentation trace clearing, so the
  memory does not live in short-term/biochemical state. Storage grows 2→6 floats/edge for **zero**
  fidelity gain. We do not inflate complexity (HUM06/PL18 discipline).
- **The W0 population-average floor fails both axes** (fidelity 0): no individualized strength
  reproduces neither the prior memory nor GT continued learning.
- **Prior-response sufficiency is readout-dependent.** The scalar is exact for the *linear* rate
  readout, but the *nonlinear through-circuit SPIKING* response at W1 is the **naive** response (CS+
  45 Hz) rather than the trained one (GT 21.7 Hz `three_factor` / 41.7 Hz `magnitude_dependent`),
  because the spiking compartment integrates raw-contact conductance × learned gain and recovering
  that from `w_eff` needs the baseline contact scale. **W2 matches the GT spiking response exactly on
  every seed.** So even the prior response needs W2 if one wants the faithful nonlinear circuit
  output — a second, independent reason the pre/post decomposition matters.
- **The bidirectional rule is itself marginal on a fresh memory.** GT `magnitude_dependent`
  new-memory discrimination is near zero (mean +0.003; wrong-sign on 2/4 seeds) because a novel
  odor's boutons split into potentiating/depressing. We therefore score **representation**
  sufficiency as *reproducing what GT does* (sign-match to GT on all seeds for the sufficient
  levels), not as the rule learning "correctly" — the two are kept distinct.
- The DAN→MBON valence (compartmental dopamine) is stored once in the reusable processing library,
  not per synapse; it is indispensable for continued learning and discardable for pure prior readout
  (consistent with CHKPT01). It is orthogonal to this per-synapse ladder.

## Relation to the program
Confirms the BWSI Q2 hypothesis for the biologically-motivated bidirectional rule: a scalar weight
can reproduce a prior response yet fail subsequent learning. Feeds BWSI-04 (the component ladder a
static-reconstruction frontier is built on) and BWSI-07/08 (which variable is needed to *continue*
learning vs merely *restore* a behaviour). **In silico only; a lack of biological measurements
remains an explicit limitation.**
