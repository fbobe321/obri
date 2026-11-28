# EXP-CHKPT04 — THE combined minimal checkpoint: do the per-axis frontiers COMPOSE?

**Project:** OBRI Biological Checkpoint Project — the **composition capstone** of milestones
C1/C2 (CHKPT01), C4 NPU (CHKPT02) and C3 (CHKPT03). **Date:** 2026-11-16.
**Code:** `experiments/EXP-CHKPT04/exp_chkpt04.py`; **results:**
`experiments/EXP-CHKPT04/result_chkpt04.json`; **tests:** `tests/test_chkpt04.py`.

## Scope and honesty (hard guardrails — read first)

Synthetic / in-silico **engineering-feasibility**, NOT biological validity. Evidence class =
`synthetic_validation / in-silico checkpoint-sufficiency`; `e3_biological = not_evaluable`. The
circuit is the PL04 gamma1pedc compartment (**real FlyWire/Shiu-630 connectome STRUCTURE** + a
biologically-motivated **MODELLED** plasticity rule, never fit to a learning recording). There is
**NO** "mind uploading", "captured a mind" or biological-reconstruction claim. PL01
(`baseline.py`), PL04 (`run_pl04.py`), PL18 (`generic_mb.py`), CHKPT01 (`chkpt.py`), CHKPT03
(`exp_chkpt03.py`) and `plastic_synapse.py` are reused **READ-ONLY**; all new logic is in this dir.
5 seeds; `torch.set_num_threads(1)`; no external data; ~261 s wall.

## The gap this closes

CHKPT01, CHKPT02 and CHKPT03 each ablated/compressed **ONE axis** of the checkpoint at a time and
found a per-axis minimality frontier. The project's central claim — *"here is THE minimal
checkpoint for the trained MB circuit"* — requires those compressions to **COMPOSE**: all applied
**SIMULTANEOUSLY** to a **single serialized artifact**, reconstructed in a separate sim, with
retention **and** generalization surviving every compression at once. Independently-found frontiers
can interact badly. This experiment builds THE combined minimal checkpoint, serializes it to **real
bytes**, reconstructs from those bytes in a fresh process-independent sim, and measures whether the
frontiers compose or interact harmfully — with honest baselines and a real size number.

## The combined minimal checkpoint (ALL minimizations applied together)

| component | treatment | source |
|---|---|---|
| NPU dynamic state | **DROPPED** (read protocol re-inits) | CHKPT01 (a) |
| KC→MBON identity | **DROPPED** → competent-generic **SEED** + contact values; trained consistent | CHKPT01 axis-C |
| PN→KC identity | **DROPPED** → competent-generic **SEED** + contact values; trained consistent | CHKPT03 T3 |
| learned gain | **SPARSE DELTAS** vs naive (g=1), quantized to **2-bit AND 4-bit** level codes | CHKPT01/03 |
| SPU traces + rule params | **DROPPED** (readout-only; needed only for FURTHER learning) | CHKPT01 (e) |
| contact VALUES (w0) + matched-class spec + SimConfig | **KEPT** (indispensable) + 2 seeds | CHKPT01/03 |

This is the honest **"generic-world"** minimal checkpoint: the circuit is **trained** on the
competent-generic PN→KC **and** competent-generic KC→MBON (both regenerated from stored seeds +
real per-column contact pools), so the stored learned gains are **consistent** with what the seeds
regenerate. A separate **"real-maps + stored gains"** variant (identical behaviour to the full
checkpoint) is kept only to isolate the **size** difference, not as a second minimal claim.

**Regeneration is bit-exact.** The checkpoint stores, per column, the **real** contact-value pool +
claw count + a seed instead of the explicit connectome identity. A from-pools regenerator
reproduces the frozen PL18 `build_generic_competent` (KC→MBON) and CHKPT03
`build_generic_pnkc_competent` (PN→KC) builders **bit-for-bit** (verified at runtime, both stages).
The learned gain is stored as **sparse deltas vs g=1** at the changed synapses only (untouched
synapses stay **exactly** naive), with each delta quantized to a 2- or 4-bit level code.

## Serialization → real bytes → reconstruct in a fresh sim (round-trip is exact)

The combined-minimal checkpoint is packed into an **actual bit-packed `bytes` blob** (np.packbits;
real measured size, not a theoretical bit count): 2 seeds + per-column contact VALUES (uint8, exact
— contacts ≤ 58) + per-column claw counts + sparse gain {2,4}-bit level codes + a 2-float codebook +
the SimConfig operating point. It is reconstructed in a **brand-new** spiking compartment, with KC
codes recomputed from the regenerated PN→KC. Round-trip, all 5 seeds, three_factor:

| check | result |
|---|---|
| regenerated PN→KC bit-exact to trained | **yes** |
| regenerated KC→MBON bit-exact to trained | **yes** |
| sparse-quantized gain + w0 exact | **yes** |
| fresh-sim KC codes == training-world codes | **yes** |

→ reconstructing from the serialized bytes changes **nothing** vs the in-memory combined checkpoint
(paired `from-bytes − pre-serialization` is a **TIE** on CS+ readout).

## Retention — the combined minimal ties the full checkpoint (three_factor, 5 seeds)

CS+ readout change (aversive depression), mean [95% CI]:

| arm | CS+ % |
|---|---|
| full checkpoint (real maps, fp gain) | **−70.45 [−70.51, −70.39]** |
| combined minimal, fp gain | −70.41 [−70.42, −70.41] |
| combined minimal, **2-bit** gain | −70.41 [−70.42, −70.41] |
| combined minimal, **4-bit** gain | −70.41 [−70.42, −70.41] |
| combined minimal, 4-bit, **reconstructed FROM BYTES** | −70.41 [−70.42, −70.41] |

Paired `combined_4bit − full` = **TIE** (+0.036 [−0.033, +0.105]). **Composing all compressions
preserves the learned readout.** (Note: because the depression-only rule drives the learned deltas
to near-saturation (g→0), delta-quantization retains magnitude even at **2 bits** here — cleaner
than CHKPT03's quantize-g-over-[0,2] recipe, which shifted the baseline and saturated CS+ to −100%;
quantizing the **delta** keeps untouched synapses exactly naive, so 2-bit keeps **both** direction
and, for this saturating rule, magnitude. For non-saturating changes, 4 bits remain the magnitude-
faithful choice per CHKPT03.)

## Generalization — survives all compressions, from bytes (three_factor)

The CHKPT03 overlap battery (swap 0.1–0.8, held-out unseen odors) on the **reconstructed-from-bytes**
circuit: **overlap-graded = yes** (slope CI > 0), **Spearman 0.95**, mean gen_frac **0.43**. Paired
vs the full checkpoint: gradient slope **TIE** ([−2.40, +15.46]) and mean gen_frac **TIE**
([−0.039, +0.055]). The byte-reconstructed minimal checkpoint **generalizes** to unseen odors (it is
overlap-graded, not a replay) and **ties** the full checkpoint's generalization gradient.

## Composition check (the key result): the frontiers COMPOSE CLEANLY — no harmful interaction

The combined-minimal gap vs full (4-bit) compared to the **max** and **sum** of the individual
single-axis gaps vs full (axis_km = KC→MBON identity drop; axis_pk = PN→KC identity drop; axis_q4 =
4-bit gain quantization; axis_npu-state = 0 by the read protocol), paired over 5 seeds:

| metric | combined gap | max single-axis gap | sum single-axis gaps | combined ties full? | harmful? |
|---|---|---|---|---|---|
| CS+ % (retention) | 0.036 | 0.031 | 0.054 | **yes** | **no** |
| specificity | 0.183 | 0.702 | 0.770 | **yes** | **no** |
| mean gen_frac | 0.008 | 0.018 | 0.021 | **yes** | **no** |
| gradient slope | 6.53 | 4.55 | 6.64 | **yes** | **no** |

**Verdict: CLEAN COMPOSITION.** The combined-minimal gap is not materially larger than the worst
single-axis gap on any metric, and the combined checkpoint **ties** the full checkpoint on retention
and every generalization metric. The independently-found per-axis minimality frontiers
(NPU-state-drop, KC→MBON-identity-drop, PN→KC-identity-drop, gain quantization) **COMPOSE** into a
single serialized minimal checkpoint without a super-additive harmful interaction — for the clean
`three_factor` rule, in silico. (This is the capstone's central positive finding: "THE minimal
checkpoint" is a legitimate composition of the per-axis results, not just four separate claims.)

## Baselines — the combined minimal BEATS both (required discipline)

A "minimal checkpoint" claim is empty unless the reconstruction beats trivial baselines
(PL18/CHKPT01 discipline). three_factor, specificity (mean):

| arm | specificity | paired vs combined |
|---|---|---|
| **combined minimal (4-bit)** | **7.87** | — |
| random-reinit gain (shuffle-all; memory destroyed) | 1.14 | combined **A>B** (CI [5.48, 7.99]) |
| incompetent generic (non-sparse PN→KC + under-matched KC→MBON) | 4.70 | combined **A>B** (CI [1.79, 4.56]) |

The combined minimal **beats** the random-reinit gain (also on discrimination) **and** the
incompetent generic on specificity, with CIs excluding 0. **Wrong-sign CS+ acquisition = 0/5** for
every arm (three_factor is depression-only, so CS+ wrong-sign is structurally impossible; the
competence bar is specificity + a graded gradient, which the incompetent null fails).

## Size accounting (real measured bytes) + compression ratio

| checkpoint | bytes | note |
|---|---|---|
| **full, dense** | 4,467,588 | connectome as dense fp32 (what torch.save stores; CHKPT01 ~9 MB at fp64) |
| **full, sparse** | 263,032 | connectome as nonzero edges (identity bits + uint8 values) + dense gain + NPU state + traces |
| **combined minimal, 4-bit** | **24,449** | **10.8× vs full-sparse, 182.7× vs full-dense** |
| **combined minimal, 2-bit** | **24,312** | 10.8× vs full-sparse |

**Where the bytes go.** Full-sparse (263,032 B) = connectivity 69,364 (PN→KC identity 42,219 +
KC→MBON identity 6,848 + PN→KC values 16,083 + KC→MBON values 4,214) + dense fp32 gain 32,256 + NPU
dynamic state 64,548 + SPU traces 96,776 + rule params 88. The combined minimal (24,449 B) is
dominated by the **kept contact values** (16,083 + 4,214 ≈ 20,297 B as uint8) + ~4 KB of sparse
gain (550 changed synapses × ~17 bits) + counts + header + SimConfig. The honest win vs full-sparse
is **(a)** dropping the per-edge **IDENTITY** (−49,067 B; regenerated from 2 seeds), **(b)** the
sparse+quantized gain (32,256 → ~1.2 KB), and **(c)** dropping NPU state + SPU traces (−161,324 B,
readout-only). Vs full-dense it additionally reflects not storing the ~98.5 % connectome zeros.
The gain-precision choice (2 vs 4 bits) barely moves the total — the learned state is already tiny;
the checkpoint's floor is the **kept contact values**, which are indispensable.

## Preserved negative — the noisy rule does not compose cleanly (spot-check)

`magnitude_dependent` (the v2.1 bidirectional candidate) is **weak/noisy** on this compartment
(as in PL04/CHKPT01/CHKPT03). In the **generic world** it fails: combined_fp CS+ = **+0.29 %**
(wrong sign), combined_4bit = **−0.47 %** (paired `combined − full` = **A>B**, i.e. it does **not**
reproduce the full checkpoint's −7.15 % depression); **wrong-sign 2/5**; the from-bytes
reconstruction is **not** reliably overlap-graded; it does **not** beat the baselines. This is the
expected negative (the competent generic is not a clean competent learner for this rule under PL04's
receptor sign, per CHKPT03's preserved caveat) — reported, not hidden. The **composition** test
itself is still "clean" for this rule only in the trivial sense that there is little signal to
degrade; the honest reading is that the **combined minimal checkpoint is established for the clean
`three_factor` rule**, and the noisy rule's checkpoint is inconclusive in this setup.

## What this does and does not show

- **Does (in silico, three_factor):** ALL established checkpoint minimizations **compose** into a
  single serialized ~24 KB artifact that round-trips the trained MB compartment's learned readout
  (retention TIE vs full) **and** its generalization to unseen odors (overlap-graded, TIE vs full),
  reconstructed bit-faithfully from real bytes in a fresh sim, beating a memory-destroyed and an
  incompetent-generic baseline, at **10.8×/182.7×** compression — with **no harmful interaction**
  between the per-axis frontiers.
- **Does NOT:** establish biological validity. This is checkpoint **sufficiency for a MODELLED
  circuit's behaviour**; it says nothing about whether PN→KC / KC→MBON / the plasticity / SimConfig
  variables are the *right* variables for a real neuron/circuit — the identifiability question
  (C4/C5), which requires biological measurements and is **data-blocked**. The SimConfig is one
  **shared** operating point (not per-cell AdEx fits), to which we apply the CHKPT02 quantization
  *philosophy* only — stated honestly, not a per-neuron NPU checkpoint. No mind-uploading /
  biological-reconstruction claim is made or implied.

## Biological-validity gap (explicit)

Everything above is checkpoint **sufficiency / minimality / composition for a MODELLED circuit's
behaviour + generalization**. The biological-validity gap (do these variables capture a REAL
cell/circuit?) is the C4/C5 identifiability question, which needs biological measurements and is
data-blocked. No mind-uploading / captured-a-mind / biological-reconstruction claim is made.
