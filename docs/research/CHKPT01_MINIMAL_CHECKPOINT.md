# EXP-CHKPT01 — The checkpoint→reconstruct loop and the minimal checkpoint that preserves learned behaviour

**Project:** OBRI Biological Checkpoint Project (milestones C1 round-trip + C2 minimality frontier).
**Date:** 2026-11-16. **Code:** `experiments/EXP-CHKPT01/` (`chkpt.py`, `run_chkpt01.py`),
`tests/test_chkpt01.py`. **Results:** `experiments/EXP-CHKPT01/results_chkpt01.json`.

## Scope and honesty (hard guardrails — read first)

This is **synthetic / in-silico engineering-feasibility**, NOT biological validity. It establishes
that a *serialized checkpoint* can round-trip a **modelled** MB circuit's learned behaviour, and
measures the **minimum checkpoint** that still does. Evidence class =
`synthetic_validation / in-silico checkpoint-sufficiency`; `e3_biological = not_evaluable`.

It does **NOT** establish that the NPU/SPU variables capture a **real** neuron/circuit — that needs
independent biological identifiability measurements, which are **data-blocked**. There is **NO**
"mind uploading", "captured a mind", or biological-reconstruction claim. The circuit is the PL04
gamma1pedc compartment: **real FlyWire/Shiu-630 connectome STRUCTURE** + a **biologically-motivated
MODELLED** plasticity rule (never fit to a learning recording). The biological-validity gap is the
explicit subject of milestone C5, not of this experiment.

All of PL01 (`baseline.py`), PL04 (`run_pl04.py`), PL18 (`generic_mb.py`) and
`projectv/circuits/plastic_synapse.py` are reused **read-only**; all new logic lives in this dir.
Multiple seeds; `torch.set_num_threads(1)`; no external data.

## The circuit and the learned behaviour

gamma1pedc compartment: PN 263 → KC 4032 → MBON 2 (+ DAN 2), `edges_KC_MBON = 4214`. Trained with
the PL04 protocol (CS+ paired with compartmental PPL101 dopamine, CS− unpaired; the per-synapse
KC→MBON gain `g` is updated **only** by the local plasticity rule — no backprop). We run the whole
frontier for **two** rules: `three_factor` (unidirectional, clean strong signal) and
`magnitude_dependent` (the v2.1 bidirectional candidate; weak/noisy signal on this compartment —
negatives preserved).

The **full checkpoint** = { connectivity: KC→MBON + PN→KC + DAN→MBON valence } + { NPU: SimConfig
params + membrane/adaptation state } + { SPU: per-synapse gain `g` + rule params + plastic-rule
state (θ/width, receptor_mod) + fast traces }.

## C1 — the full checkpoint round-trips the learned behaviour BIT-EXACTLY (engineering feasibility)

Train → serialize the full checkpoint to **bytes** (`torch.save`) → reload → **reconstruct a
separate, fresh** `(circ, sim, rule)` from the checkpoint **only** → verify. Result (all rules, all
5 seeds):

| check | result |
|---|---|
| learned CS+/CS− rate readout | **bit-exact** (max abs diff 0.0) |
| retention curve (PL04 passive-recovery) | **bit-exact** |
| through-circuit **spiking** MBON readout | **bit-exact** |
| held-out **novel-odor** KC code (unseen input, recomputed by the fresh sim) | **bit-exact** |
| learned gain `g`, baseline `w0`, connectivity | **bit-exact** |

So the checkpoint→reconstruct loop is **faithful**: a fresh simulation built from the serialized
bytes reproduces the trained circuit's learned discrimination, its retention, and its response to a
**previously-unseen** odor, exactly. (Seed-0 `three_factor`: CS+ −70.3%, CS− −6.1%, specificity
11.5, generalization 0.62; full checkpoint ≈ 4.79 Mbit analytic / ≈ 9.1 MB on disk.)

## C2 — the minimality frontier (each component vs its random-reinit baseline, PL18 discipline)

A component counts as **discardable** only if the reconstruction still **beats a random-reinit
baseline** on held-out behaviour (paired, 95% CI), not merely "survives ablation".

### (a) NPU dynamic state — DISCARDABLE
The read protocol re-initializes membrane state before each odor, so the learned memory lives in the
**synapses**, not neuron state. Reconstruction with the state **dropped** and with **random** state
give identical behaviour; the spiking KC code is invariant to the initial membrane state (all
seeds). → the dynamic NPU state is **non-identifiable from behaviour** and is dropped.

### (b) Weight precision — minimum **2 bits** (three_factor) beats the random baseline
Uniform quantization of the learned gain, discrimination margin vs the full-precision reference and
vs the **shuffle-all** random-reinit baseline (which relocates the learned depression onto random
synapses, collapsing discrimination to ≈ 0):

| bits | three_factor disc | beats random baseline? |
|---|---|---|
| reference (fp64) | +0.048 | — |
| shuffle-all baseline | +0.001 | — |
| 4-bit | +0.054 | **yes** (CI excludes 0) |
| 2-bit | +0.090 | **yes** (CI excludes 0) |
| 1-bit | +0.000 | **no** (ties baseline) |
| sign-only (ternary) | +0.048 | **yes** |

→ **2 bits** of weight precision (or a ternary sign-only code) preserve the CS+/CS− discrimination
*direction* above the random baseline; 1 bit does not. Exact readout *magnitude* needs more bits
(coarse quantization distorts magnitude even while keeping sign). For `magnitude_dependent` the
discrimination bar is also met at ≥2 bits, but its generalization metric is unstable (its net CS+
change is tiny/noisy — an honest negative, matching PL04).

### (c) Learned-weight deltas vs full weights — sparse, numerically lossless
Only ≈ **7.1%** of KC→MBON synapses change (≈ 572 / 8064); storing sparse deltas vs the known naive
baseline (g_naive = 1, a structural constant) reconstructs `g` **numerically losslessly**
(max error ≤ 1 ULP ≈ 1e-16; bit-exact for `three_factor`). Dense gain ≈ 8064×64 bit vs sparse ≈
572×(13+64) bit — a ~12× reduction on the learned-weight component with no behavioural loss.

### (d) AXIS-C (key): generic wiring + learned weights — the exact connectome is DISCARDABLE
Replace the **exact** KC→MBON connectome with a **competent generic** of the matched class (PL18
`build_generic_competent`: per-MBON convergence + per-column bouton distribution matched, KC
identities randomized) and **learn** on it with the same protocol/odors/DA. Controls: the
under-matched **global-marginal** generic (incompetent), the relabel **scramble** (axis-A/B), and the
**competent-generic-naive** arm (learned state dropped = the random-reinit baseline for the learned
state). For `three_factor` (competent generic is a clean correct-sign learner, wrong-sign = 0/5):

| arm | specificity (mean) | CS+ sign |
|---|---|---|
| real wiring + learned | 8.05 | correct (depress) |
| **competent generic + learned** | 7.95 | correct |
| competent generic **naive** (no learning) | 0.0 | none |

- real vs competent generic: **TIE** (paired CI includes 0) — the generic **reproduces** the learned
  behaviour and specificity.
- competent generic vs its naive baseline: **A>B, CI excludes 0** — the **learned state** (not the
  wiring) carries the behaviour.
- the incompetent global-marginal generic manufactures a false comparison by being a poor learner
  (as PL18 documented) — so the competent-generic discipline is required.

→ **The exact KC→MBON connectome identity is DISCARDABLE for reconstructing learned behaviour.** A
minimal checkpoint can store **{matched-class spec + a generic seed + learned state}** instead of
every KC→MBON synapse identity — a minimum-information result consistent with the axis-C thesis.
**Negative preserved:** for the noisy `magnitude_dependent` rule under PL04's default receptor sign
the competent generic is **not** a clean competent learner here (wrong-sign 3/5), so the axis-C
conclusion is **not** cleanly supported for that rule in this setup (PL18 established it separately
with the aversive receptor sign and 16 seeds). PN→KC wiring is **kept** (it maps unseen odors to KC
codes — see below).

### (e) Non-identifiable SPU params/traces — DISCARDABLE for readout, indispensable for further learning
The fast traces (e, ca, a_pre, x_pre, y_post) and the plasticity-rule params (η, τ, θ, width) are
**not** needed to reproduce an already-learned readout (which uses only `g` and `w0`); they **are**
needed to continue learning. Reported as a conditional, not hidden.

## Indispensable vs discardable (summary)

| component | verdict |
|---|---|
| PN→KC connectivity | **INDISPENSABLE** — maps UNSEEN odors to KC codes; generalization fails without it |
| KC→MBON **exact identity** | **DISCARDABLE** (axis-C: competent generic + learned weights ties real, beats naive) |
| KC→MBON **contact values** (→ w0) | **INDISPENSABLE** — set the baseline efficacy the readout uses |
| DAN→MBON valence | indispensable for **further learning**; discardable for pure readout |
| NPU params (SimConfig) | **INDISPENSABLE** — operating point for KC-code computation |
| NPU dynamic state | **DISCARDABLE** — read protocol re-inits; behaviour invariant |
| SPU learned gain `g` | **INDISPENSABLE** — carries the memory; randomizing it destroys discrimination |
| SPU rule params + traces | discardable for readout; **indispensable** for further learning |
| SPU weight precision | **≥ 2 bits** (three_factor) still beats the random baseline |

## Minimal checkpoint size

Behaviour-reproduction minimal checkpoint (three_factor): drop NPU dynamic state, drop SPU
traces + rule params (needed only for further learning), store the learned gain as **sparse
deltas quantized to the minimum bits**, and (axis-C) **drop the KC→MBON edge identity**
(regenerated from a competent-generic seed + per-column stats). Kept: PN→KC (for unseen odors) +
KC→MBON contact values. Headline savings vs the full checkpoint: the learned-weight component
drops from dense ~8064×64 bit to sparse ~572×(13+2) bit, and the **KC→MBON identity bits**
(~5.5×10⁴ bit) are removed entirely. Exact figures in `results_chkpt01.json`
(`minimal_checkpoint_size_bits`).

## Biological-validity gap (explicit)

Everything above is checkpoint **sufficiency for a modelled circuit's behaviour**. It says nothing
about whether these NPU/SPU variables are the *right* variables for a real neuron/synapse — that is
the identifiability question (C4/C5), which requires biological measurements and is data-blocked.
No mind-uploading / biological-reconstruction claim is made or implied.
