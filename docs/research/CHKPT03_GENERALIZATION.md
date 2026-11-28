# EXP-CHKPT03 — C3 generalization, and the first MEASUREMENT of PN→KC indispensability

**Project:** OBRI Biological Checkpoint Project, milestone **C3 (generalization to unseen inputs)**,
plus the first *measurement* of the PN→KC minimality claim that CHKPT01 only **asserted**.
**Date:** 2026-11-16. **Code:** `experiments/EXP-CHKPT03/exp_chkpt03.py`;
**results:** `experiments/EXP-CHKPT03/result_chkpt03.json`; **tests:** `tests/test_chkpt03.py`.

## Scope and honesty (hard guardrails — read first)

Synthetic / in-silico **engineering-feasibility**, NOT biological validity. Evidence class =
`synthetic_validation / in-silico checkpoint-sufficiency`; `e3_biological = not_evaluable`. The
circuit is the PL04 gamma1pedc compartment (**real FlyWire/Shiu-630 connectome STRUCTURE** + a
biologically-motivated **MODELLED** plasticity rule, never fit to a learning recording). There is
**NO** "mind uploading", "captured a mind" or biological-reconstruction claim. All of PL01
(`baseline.py`), PL04 (`run_pl04.py`), PL18 (`generic_mb.py`) and CHKPT01 (`chkpt.py`) +
`plastic_synapse.py` are reused **read-only**; the matched-class **PN→KC** generators are new here
(PL18 only had KC→MBON generators). 5 seeds; `torch.set_num_threads(1)`; no external data; ~156 s.

## Why this experiment

CHKPT01 established the minimal MB checkpoint `{matched-class spec + generic seed + learned state}`
and listed **PN→KC connectivity as INDISPENSABLE** — *"maps UNSEEN odors to KC codes; generalization
fails without it."* But CHKPT01's axis-C test only nulled **KC→MBON**; the PN→KC claim was
**ASSERTED, not MEASURED**, and C3 (respond to unseen inputs, not replay) had no dedicated test.
This experiment measures both, with three tests, using CHKPT01's clean `three_factor` rule as
primary and the noisy v2.1 `magnitude_dependent` as a spot-check.

The unseen-odor **battery** presents novel odors at a graded CS+ KC-overlap sweep
(`similar_pn(csplus, swap_frac ∈ {0.1,0.2,0.3,0.4,0.6,0.8})`), all **held out** from training. A
response is a genuine *generalization* (not a replay of the trained odor) iff its magnitude is
**overlap-graded** — monotone in CS+ KC-overlap. We measure the gradient as the slope and the rank
(Spearman) correlation of the depression magnitude vs CS+ Jaccard overlap.

---

## T1 — C3 generalization battery: the minimal reconstruction GENERALIZES, and ties the full checkpoint (three_factor, 5 seeds)

The minimal checkpoint is reconstructed in a **separate** circuit per CHKPT01 (NPU state dropped;
KC→MBON **identity dropped** → regenerated from a competent-generic **seed** + contact values, and
**retrained**; PN→KC **kept**; learned gain as sparse deltas). We separate two reconstruction arms
to isolate the axis-C identity-drop from quantization:

| arm | gradient slope (95% CI) | Spearman | mean gen_frac (CI) | CS+ % | overlap-graded |
|---|---|---|---|---|---|
| full (real KC→MBON, fp gain) | 87.7 [78.9, 96.5] | 0.99 | 0.421 [0.384, 0.457] | −70.4 | **yes** |
| **minimal_fp** (KC→MBON identity dropped+retrained, fp) | 83.2 | 0.97 | 0.424 | −70.4 | **yes** |
| minimal_2bit (+ sparse 2-bit gain, CHKPT01 recipe) | 157.4 | 0.97 | 0.232 | −100.0 | yes |

- **Positive C3 result:** every reconstruction is **overlap-graded** (slope CI > 0, Spearman ≈ 0.97,
  monotonicity ≥ 0.88). gen_frac falls monotonically with swap (full: 0.59 → 0.53 → 0.52 → 0.44 →
  0.28 → 0.18 across swap 0.1→0.8). The reconstructed circuit **generalizes to unseen odors**, it
  does not merely replay the training odor.
- Dropping the **KC→MBON edge identity** (minimal_fp: regenerated from a seed + retrained) does
  **NOT** harm the generalization gradient: paired `minimal_fp − full` is a **TIE** on both slope
  (CI includes 0) and mean gen_frac. So CHKPT01's axis-C KC→MBON-identity result **extends to
  generalization**, not just to the trained readout.
- **Honest caveat (preserved):** the 2-bit gain (the full CHKPT01 minimal recipe) preserves the
  overlap-graded **structure** (Spearman 0.97, monotone) but **distorts magnitude** — it saturates
  CS+ to −100 % and compresses gen_frac (slope `minimal_2bit − full` = A>B). This matches CHKPT01's
  documented result (*"≥2 bits keep the sign/direction; exact magnitude needs more bits"*). For an
  **exact-magnitude** generalization match, store ≥4 bits.

---

## T2 — PN→KC CONSISTENCY: a mismatched map BREAKS the stored checkpoint (grounds "indispensable")

Train with the real PN→KC (→ the stored KC→MBON gains), then **reconstruct with a different PN→KC**
(a *competent, internally-valid* matched-class expander — a different seed) while keeping the learned
gains indexed as stored. Because the gains are tuned to the KC identities defined by the **training**
PN→KC, a different map makes different KCs fire for CS+, so the tuned depression misses:

| | consistent (training map) | mismatched map | CS+ retention frac (CI) |
|---|---|---|---|
| CS+ readout change | **−70.45 %** | **−9.46 %** | **0.134 [0.10, 0.17]** |

The stored memory collapses to ~13 % of its consistent value — retention + generalization break.
(The mismatch gen_frac is a normalization artifact once CS+ ≈ 0, so T2 is read off **retention** +
the raw mismatch magnitude, not gen_frac.)

**This MEASURES what CHKPT01 asserted, and refines it:** a checkpoint must encode the **PN→KC map
USED IN TRAINING** — as a matrix **or** a regenerable seed. The indispensable property is
**CONSISTENCY** between the stored KC→MBON gains and the PN→KC that generated the KC codes they were
learned on. This is categorically distinct from CHKPT01's KC→MBON-identity result (droppable because
it is regenerated **and retrained**); here the gains are **not** retrained, so a mismatch is a
**broken checkpoint**, not an axis-C null. (T2 ≠ T3.)

---

## T3 — axis-C for PN→KC: does the SPECIFIC wiring buy generalization? (the real open question)

Build a **competent class-matched** PN→KC and **train consistently** (generic PN→KC in BOTH training
and readout — the axis-C discipline, *not* the T2 mismatch). Matched-class statistics (stated
exactly): **per-KC in-degree / claw count** (real median 4, mean-nonzero 4.3) matched **per KC**;
**per-KC contact-value distribution** drawn from each KC's own contacts; overall **density 0.0152**
and KC-code **sparseness** (real 0.071 vs competent 0.067). The required **incompetent** control is
a **non-sparse / wrong-claw-count** null (in-degree 40, density 0.141, sparseness 0.193).

| arm (three_factor) | slope (95% CI) | mean gen_frac | **specificity** | sparseness |
|---|---|---|---|---|
| **real PN→KC** | 87.7 [78.9, 96.5] | 0.421 | **7.69** | 0.071 |
| **competent generic** | 89.8 [82.9, 96.7] | 0.439 | **8.39** | 0.067 |
| incompetent null | 89.2 [86.0, 92.3] | 0.450 | **4.89** | 0.193 |

**Paired, 5 seeds:**
- **real vs competent generic:** slope **TIE**, mean gen_frac **TIE**, specificity **TIE** (all CIs
  include 0). Wrong-sign acquisition = **0/5** for every arm (three_factor is depression-only, so
  CS+ wrong-sign is structurally impossible; the competence bar is specificity + a graded gradient).
- **competent vs incompetent:** **specificity A>B (CI excludes 0)** → the competent generic is a
  **fair** null and the incompetent is **clearly worse where it matters**. Note the incompetent null
  still shows a positive overlap-slope (any PN-overlapping odor drives overlapping codes), but it
  **over-generalizes** and loses **CS+/CS− specificity** (depresses CS− nearly as much as CS+) — so
  **specificity**, not the raw slope, is the discriminating competence metric here.

### T3 CALL (three_factor): **TIE → PN→KC IDENTITY is DISCARDABLE.**
A competent class-matched PN→KC, trained consistently, **ties** the real wiring on the generalization
gradient, generalization fraction **and** specificity, while the incompetent (non-sparse) null is
clearly worse on specificity. This is **not** a counter — it is the axis-C thesis holding at the
**input stage**: store a competent-generic **seed**, not every PN→KC synapse identity. We
double-checked it is not a class-stat-mismatch artifact (the competent generic matches real
claw-count/density/sparseness; the incompetent is the deliberately mismatched one).

### Preserved negatives (the noisy rule)
`magnitude_dependent` (v2.1 bidirectional) is **weak/noisy** on this compartment (as in PL04/CHKPT01):
consistent CS+ only −7.15 %; T2 mismatch retention 0.33 **[0.04, 0.61]** → `breaks=False` (the signal
is too weak for the mismatch test to resolve a clean collapse). T3 real-vs-competent is a TIE on all
metrics, but the competent-vs-incompetent **specificity is a TIE** (incompetent spec 6.00 ≈ real 5.84)
→ the competence gate **fails** → axis-C call **INCONCLUSIVE** (the rule cannot be cleanly nulled
here). minimal_fp is **not** reliably overlap-graded for this rule. All reported, not hidden.

---

## Updated indispensable / discardable status for PN→KC

| PN→KC aspect | CHKPT01 (asserted) | CHKPT03 (measured, three_factor) |
|---|---|---|
| **consistency** (map used in training is in the checkpoint) | — | **INDISPENSABLE** — T2: a mismatched map collapses retention to 0.13 of consistent |
| **exact identity** (which PN→which KC) | "INDISPENSABLE" (blanket) | **DISCARDABLE** — T3 axis-C TIE: a competent-generic seed, trained consistently, ties real on the generalization gradient + specificity |
| **class spec + contact values** (claw count, sparsity, contacts) | implicit | **INDISPENSABLE** — define the competent generic and the KC-code operating point; the incompetent (non-sparse) null is clearly worse |

So CHKPT01's blanket "PN→KC is indispensable" **resolves into**: *a **consistent** PN→KC of the
**matched class** is indispensable; its **exact identity** is **discardable** (store a seed).* This
mirrors the KC→MBON axis-C result and makes the minimal checkpoint's input stage a
`{class spec + contact values + a regenerable consistent seed}`, not an explicit PN→KC matrix — for
the clean `three_factor` rule, in silico. No biological-validity claim (that is C4/C5, data-blocked).

## Biological-validity gap (explicit)

Everything above is checkpoint **sufficiency / minimality for a MODELLED circuit's behaviour +
generalization**. It says nothing about whether PN→KC / KC→MBON / the plasticity variables are the
*right* variables for a real neuron/synapse — that is the identifiability question (C4/C5), which
requires biological measurements and is data-blocked. No mind-uploading / biological-reconstruction
claim is made or implied.
