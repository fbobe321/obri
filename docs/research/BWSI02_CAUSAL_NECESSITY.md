# EXP-BWSI02 — Causal necessity ≠ correlation: ablate/restore the candidate store + a planted decoy

**Project:** OBRI Biological Weight & State Identification (BWSI), **milestone B2** (the user's
"most important" insight, Experiment C). **Date:** 2026-11-16.
**Code:** `experiments/EXP-BWSI02/exp_bwsi02.py`, `tests/test_bwsi02.py`.
**Results:** `experiments/EXP-BWSI02/result_bwsi02.json`. 5 seeds, `torch.set_num_threads(1)`,
deterministic, ~31 s wall.

## Scope and honesty (hard guardrails — read first)

This is **synthetic / in-silico CAUSAL IDENTIFICATION in a MODELLED circuit** with known ground
truth. It answers **Question B** (what the minimum/causal representation is, in silico), **NOT
Question A** (where *real* biological memories are stored — empirical, **DATA-BLOCKED**). Evidence
class = `synthetic_validation / in-silico causal identification`; `e3_biological = not_evaluable`.
There is **NO** mind-uploading / "captured a mind" / biological-reconstruction claim. The decoy X
is a **fair, fully-documented** construction (a real, measurable, co-varying presynaptic signal),
**not a strawman** — we state exactly how it correlates with learning and why it is causally inert,
and we preserve negatives and per-seed values. Frozen CHKPT01/PL01/PL04/PL18 + `plastic_synapse`
are reused **read-only**; no refit/leakage; no external data; generalization read on **held-out
unseen odors**.

## The claim being tested (the user's Experiment C)

A change that **correlates** with learning is **not necessarily** the information that **stores** the
memory. A sufficiency reconstruction ("I stored X and the circuit works") does not prove X *is* the
memory. You need **causal** evidence: ablate/reverse the candidate store → learned behaviour
abolished? restore → recovered? And the rigor test: a naive "store everything that changed during
learning" reconstruction can be **misled** by a correlated-but-non-causal variable; the causal
perturb-and-measure test must correctly **reject** it.

## Ground truth and the candidate store

Ground truth = the trained MB **gamma1pedc** compartment (PL04/CHKPT01, `three_factor` rule — the
clean, strong-signal rule). PN 263 → KC 4032 → MBON 2 (+ DAN 2); 4214 KC→MBON edges. Trained with
the PL04 odor-association protocol (CS+ paired with compartmental PPL101 dopamine, CS− unpaired; the
per-synapse KC→MBON gain `g` changes **only** via the local plasticity rule, no backprop).

The **candidate memory store** = the learned KC→MBON **gain deltas g** (naive `g = 1` everywhere).
The valence readout is `MBON response = kc @ (g · w0)`, where `kc` is the sparse KC membership code
and `w0` is the structural (naive) baseline efficacy.

---

## T1 — candidate store g: necessity + sufficiency (the clean causal baseline)

The causal perturb-and-measure protocol, established on the true store (5 seeds, 95% CI):

| state | CS+ depression | discrimination margin (CS− − CS+) |
|---|---|---|
| **trained** (store present) | **−70.4%** [−70.5, −70.4] | **+0.0479** [0.0396, 0.0562] |
| **ABLATE g** (reset deltas → naive) | **+0.0%** [0.0, 0.0] | +0.0016 [−0.0116, 0.0149] |
| **RESTORE g** | **−70.4%** [−70.5, −70.4] | +0.0479 [0.0396, 0.0562] |

- **Sufficiency:** storing **only g** on a fresh naive circuit (the frozen CHKPT01
  checkpoint→reconstruct loop) reproduces the learned CS+/CS− readout **bit-exactly** (all seeds)
  and the held-out novel-odor generalization (`generalization_frac = 0.497` [0.42, 0.58], identical
  to the trained circuit). Confirms g is sufficient.
- **Necessity:** ablating g (reset the learned deltas to naive) **abolishes** the learned behaviour —
  the CS+ readout returns **exactly** to baseline (**fraction of the learned CS+ effect remaining =
  0.0**, all seeds) and the discrimination collapses to the gain-independent structural floor
  (+0.0016, CI includes 0).
- **Restore:** reinstating g **recovers** the behaviour exactly (**fraction recovered = 1.0**, all
  seeds); restored discrimination == trained discrimination (+0.0479).

Note on the metric: the discrimination margin carries a small **gain-independent structural floor**
(≈+0.0016; the two odors activate slightly different KC sets), so "abolished" is measured on the
**learned CS+ depression** directly (which goes to exactly 0), not on the raw margin. This is an
honest-metric choice, reported transparently.

→ **g is both necessary and sufficient.** This is the causal baseline against which the decoy is judged.

---

## T2 — the planted correlated-but-non-causal decoy X (the key rigor test)

**Construction (fair, documented).** X = a persistent **presynaptic consolidation marker** on the
KC→MBON synapses, accumulated once per reinforced CS+ trial on the CS+-active, dopamine-bathed
synapses. Biologically it stands in for a **presynaptic Ca / release-site potentiation marker** —
exactly the quantity that **calcium imaging OBSERVES** and that the PL02 `ObservationModel` safeguard
and Davidson 2023 (Ca ≠ ACh ≠ weight) caution about. It lives on the **same synapses** as the real
memory g and is driven by the **same CS+/DA pairing events**, but the valence readout `kc @ (g·w0)`
**never reads X**.

**(i) X measurably changes during learning — quantified (5 seeds):**

| quantity | value (mean, CI) |
|---|---|
| synapses where X changed | 572 (≈ identical to the 572 where g changed) |
| changed-support overlap(g, X), Jaccard | **1.000** [1.0, 1.0] |
| temporal corr(X, learning signal) over trials | **+0.988** [0.988, 0.988] |
| spatial corr(\|Δg\|, decoy magnitude) over synapses | **+1.000** |
| observable dF/F on CS+ synapses / off CS+ synapses | **0.992** / 0.000 |

X changes on exactly the memory's synapses, rises monotonically with CS+ exposure (temporal r≈0.99),
and is **observable** (near-saturating calcium-like dF/F on CS+ synapses, zero elsewhere). A
measurement *would* see it — this is the real confound, not a strawman.

**(ii) X is causally inert for the readout.** Ablating X (X→0) leaves **every behaviour readout
bit-identical** (all seeds) — because `kc @ (g·w0)` does not contain X. Ablation changes nothing.

**(iii) The naive "store-everything-that-changed" reconstruction is misled — two failure modes:**
- **Wasteful:** a detector keyed on "changed during learning" flags **both** g and X (Jaccard
  overlap 1.0 — it cannot tell them apart) and spends **≈44,013 extra bits** (CI ≈ [40.5k, 47.5k])
  storing the inert decoy deltas.
- **Active misattribution:** if the naive pipeline attributes the salient CS+-specific **calcium**
  change to X and stores **X as the memory while dropping g**, the reconstruction is **broken** —
  discrimination collapses to the structural floor (+0.0016, down from +0.0479; learned effect lost).

**The 2×2 — the causal test classifies correctly:**

| variable | changed during learning? | ablation abolishes behaviour? | verdict |
|---|---|---|---|
| **g** | **YES** (572 synapses) | **YES** (CS+ effect → 0) | **THE STORE (causal)** |
| **X** | **YES** (572 synapses, r≈0.99) | **NO** (readout bit-identical) | **EPIPHENOMENON (correlated, inert)** |

→ Correlation-with-learning cannot distinguish the store from the epiphenomenon (both changed, on the
same synapses, with r≈1.0). **Only perturb-and-measure adjudicates:** ablate g → behaviour abolished
(causal); ablate X → nothing (inert).

---

## T3 — implication for the checkpoint (sufficiency-minimality vs causal-necessity)

**Where they AGREE (the decoy case).** Minimality-by-sufficiency (CHKPT01–04) asks "what is the
smallest set of variables whose storage still reconstructs the behaviour?" Dropping X **still
reconstructs** (X is inert), so a sufficiency-only pipeline **drops X** — and the causal test also
**rejects X**. Here sufficiency-minimization and causal-necessity **agree**: X is dropped either way,
and neither is fooled into *storing* X. Sufficiency-minimization is therefore **correct about what to
store**; the causal test is what **licenses calling g "the memory."**

**Where they can DIVERGE (a constructed redundant second store).** We construct two parallel KC→MBON
gain copies `g_A, g_B` onto the same MBONs with effective gain `0.5·g_A + 0.5·g_B`, `g_A = g_B =` the
learned gain (5 seeds):

| perturbation | discrimination | learned fraction retained |
|---|---|---|
| both copies present | +0.0479 | 1.00 |
| ablate copy A only | +0.0248 | **0.50** |
| ablate copy B only | +0.0248 | **0.50** |
| ablate **both** | +0.0016 | **0.00** (abolished) |

- **Single-ablation necessity is fooled:** ablating either copy leaves **50%** of the learned
  discrimination intact → a single-ablation test would call **each copy "not necessary"** (a false
  negative), all seeds.
- **Sufficiency-minimization is fooled the other way:** each copy alone is sufficient, so it would
  **drop one** and never learn that the original circuit held **two** real stores.
- **Only COMBINATORIAL causal perturbation** (ablate both → abolished) reveals both are real,
  jointly-causal stores.

**Honest limits.** The redundancy here is **constructed** to exhibit the logical structure
(sufficiency-minimization and single-ablation necessity can each **miss** a redundantly-stored
memory; combinatorial perturbation recovers it). It does **not** claim real memories are redundantly
stored — that is Question A, data-blocked.

---

## Preserved negatives / honest framing

- The discrimination margin has a seed-varying **gain-independent structural floor** (≈+0.0016, CI
  includes 0); causal "abolition" is therefore read on the learned CS+ depression, not the raw margin.
- X's inertness is a property of **this valence readout** (membership code × postsynaptic gain). A
  readout that depended on KC **firing-rate magnitude** would not be inert to a presynaptic
  excitability decoy — the caveat is preserved, and is exactly why the measurement channel (BWSI-B1)
  matters.
- Single-variable necessity and sufficiency-minimization both have a documented **failure mode under
  redundancy** (T3); the fix (combinatorial perturbation) is stated, not glossed.
- All results are in-silico sufficiency/identification for a **modelled** circuit; they say nothing
  about where real biological memories live (data-blocked).

## Takeaway

Minimality by sufficiency is correct about **what to store**, but the **causal perturb-and-measure
test** is what licenses calling a stored variable **"the memory."** On the clean fly-MB circuit the
two agree (the inert calcium-like decoy X is dropped either way), yet a naive "record everything that
changed" approach is demonstrably misled — it wastes bits on X or, worse, misattributes the memory to
the observable calcium signal and breaks the reconstruction. Under constructed redundancy the two
criteria diverge and only combinatorial perturbation recovers all real stores.
