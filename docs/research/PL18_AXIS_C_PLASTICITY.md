# EXP-PL18 — Axis-C null for PLASTICITY: real MB wiring vs a COMPETENT GENERIC of the class

**Date:** 2026-11-15 · **PRD:** OBRI v2.1 plasticity program · **Closes:**
`docs/research/META_WHAT_WIRING_BUYS.md` §4/§6 (the biggest UNTESTED axis-C gap) ·
**Evidence class:** `synthetic_validation`; `e3_biological = not_evaluable`. No external data; no
human→fly transfer. `torch.set_num_threads(1)`; runtime ≈ 199 s, 16 seeds, CPU.

> **The gap this closes.** The meta-analysis found OBRI's "the connectome adds no predictive value
> over a **competent generic of the matched architecture class**" thesis is **8–0 on axis C**, but
> flagged the **plasticity** results (PL03/PL08/PL09 "connectome predicts biology"-looking wins)
> as **UNTESTED** for axis C — no competent-generic null was ever run. Its proposed decisive
> experiment ("real vs generic **wiring** on PL03") is, however, **ill-posed**: PL03 is a
> **single-synapse** test. This experiment resolves the gap honestly in two correct parts.

---

## PART A — PL03 / PL08 / PL09 are SINGLE-SYNAPSE → reclassified NEUTRAL for axis C

Confirmed **by reading the frozen harnesses** (`run_pl18.part_a`, asserted in `tests/test_pl18.py`):

| result | synapse geometry | where the biology-looking content comes from |
|---|---|---|
| **PL03** (Yamada held-out PPR) | `W0 = [[1.0]]` — **one** KC→MBON synapse | a one-variable **release-probability model** (`synapse_ppr.ReleaseModel`: EPSC/PPR from a single presynaptic `p`) + the frozen **rule** + an **ENCODED** receptor sign |
| **PL08** (Handler timing sign) | `_single_synapse()` → `[[1.0]]` | the **STDP kernel / two-pathway eligibility kinetics** (the rule), not wiring |
| **PL09** (capstone) | single synapse (Handler+Yamada) + a **synthetic bouton sweep** (`linspace(0.05,1,50)`, `w0=ones`) for the Davidson split | rule + release model + a **parametric** bouton distribution — **not** real connectivity |

**None of these use the KC→MBON network, the PN→KC code, or any compartment wiring.** Their
held-out, biological-looking content is a property of the **synapse model + the frozen rule (+ an
encoded sign)** — there is **no connectome wiring to credit or discredit**. They are therefore
**NEUTRAL for axis C** (not "the connectome predicts biology"). This **removes** them as apparent
connectome-prediction wins — **consistent with the thesis, stated honestly**. The meta's "real vs
generic wiring on PL03" is ill-posed; the generic-class null belongs on the phenomena that *do* use
wiring (Part B).

---

## PART B — the competent-generic null on the plasticity phenomena that DO use real MB wiring

**The competent generic (axis-C null), not a scramble.** `experiments/EXP-PL18/generic_mb.py`
builds a **fresh random KC→MBON associative matrix** matched to the real MB's class statistics —
**per-MBON convergence (in-degree) and the per-compartment bouton/contact distribution**, matched;
sparsity, E/I (all-excitatory), #compartments and the **real PAM/PPL1 valence**, preserved — with
the **same frozen `magnitude_dependent` rule** (whose crossover `theta` is derived per-instance, so
it sits correctly for each compartment). Only **which KC connects to which MBON** (the specific
wiring, and cross-column KC co-occurrence) is randomised. This is a **generic competent member of
the matched class**, *not* a permutation of the real edges. Comparisons are **paired on the same
odor/DA inputs** across 16 seeds; we report mean(real − generic) with a 95% CI.

### Results (paired real − generic; CI excluding 0 ⇒ a genuine difference)

| phenomenon (uses real wiring) | metric | real | generic | mean diff [95% CI] | verdict |
|---|---|---:|---:|---|---|
| **PL02** Davidson split | split_gap (weak−strong bin Δg) | 0.489 | 0.474 | +0.014 [−0.020, +0.049] | **TIE** |
| **PL02** Davidson split | frac depress strong-bin | 0.975 | 0.966 | +0.009 [−0.001, +0.019] | **TIE** |
| **PL02** Davidson split | bidirectional (both signs) | 1.0 | 1.0 | — | **TIE** |
| **PL04** learning | acquisition \|CS+ %\| | 29.3 | 25.5 | +3.7 [−2.3, +9.7] | **TIE** |
| **PL04** learning | CS+/CS− specificity ratio | 21.8 | 16.3 | +5.5 [−6.3, +17.2] | **TIE** |
| **PL04** learning | generalization frac (overlap-graded) | 0.33 | 0.27 | +0.06 [−0.13, +0.24] | **TIE** |
| **PL11** interference | max leak onto unconditioned compartment | **0.0** | **0.0** | 0.0 | **TIE (both exactly 0)** |

Both arms are **competent learners**: 0/16 wrong-sign acquisitions. Cross-compartment interference
is **structurally zero for both** despite the conditioned and read-out compartments sharing ~24% of
their active KC fan-in — because storage is **per-(KC,compartment) and DA-gated**, so it is
**architectural**: any matched-column model gives it (confirming PL11's headline is not a
wiring property). The Davidson split is a **bouton-magnitude** property (matched by construction);
CS+/CS− specificity and overlap-graded generalization are **sparse-code** properties (the real
PN→KC code is used in **both** arms). On **every** metric a competent matched-class generic **ties**
the real wiring (every CI includes 0).

### The adversarial core — a FALSE counter from an INCOMPETENT generic (why "competent" is load-bearing)

A first pass used the meta §6 **literal** spec — match convergence + sparsity, draw contacts from
the **global** MB marginal. That generic **manufactured a false axis-C "counter"** (real appeared to
beat it on acquisition and specificity, CIs excluding 0). The cause, found by control:

| arm (PL04 γ1pedc) | acquisition \|%\| | specificity | **wrong-sign acq.** |
|---|---:|---:|:--:|
| real wiring | 29.3 ± 6.4 | 21.8 ± 10.3 | **0 / 16** |
| **competent** generic (per-compartment matched) | 24.2 ± 6.8 | 13.0 ± 7.1 | **0 / 16** |
| under-matched **global**-marginal generic | 9.1 ± 4.3 | 18.2 ± 20.8 | **7 / 16** ✗ |
| relabel **scramble** (axis-A/B null) | 20.6 ± 5.7 | 12.7 ± 5.8 | **0 / 16** |

The MB's associative compartments are **atypical**: MBON-γ1pedc has in-degree ≈ **2100** (vs median
≈ 440) and a **tighter, lighter-tailed** contact distribution than the global max (96). Drawing its
boutons from the **global** marginal **mis-sets the rule's `theta`** for that compartment, so the
generic **learns the wrong sign** (potentiates an aversive memory) on **7/16** odors — it is **not a
competent competitor**, and the task explicitly requires one. Matched **per-compartment**, the
generic is competent (**0/16** wrong-sign) and **ties** real. The **relabel scramble** (the
axis-A/B null, which also keeps the exact per-column bouton multiset) **ties** real too — so there
is **no axis-A routing advantage** for these functional metrics either.

---

## Axis-C plasticity verdict: **SUPPORTS**

A **competent** matched-class generic **ties** the real FlyWire MB wiring on **all three**
wiring-using plasticity phenomena — the Davidson bidirectional split (PL02), learning
acquisition/specificity/generalization (PL04), and zero cross-compartment interference (PL11) —
with every paired CI including 0. The **specific KC→MBON wiring adds no functional value** over the
matched **class** + the **frozen rule** + the **real valence**. This **extends the axis-C thesis
from the central complex to the mushroom-body plasticity program**, exactly as PL05's split-shuffle
predicted, and it **closes** the meta-analysis's biggest untested gap.

**Honest scope / limits.**
- Part B keeps the **PN→KC odor code real in both arms** and randomises the **KC→MBON associative
  layer** (where the plasticity lives and where "the connectome predicts biology" would be
  credited). The joint PN→KC→MBON code–readout structure is not separately nulled here.
- `synthetic_validation`, `e3_biological = not_evaluable` — these are **modelled** phenomena on real
  structure, not validated against a biological post-learning MB recording.
- The **COUNTER was left reachable and would have been reported as readily** (the runner's verdict
  logic flags a real-wins CI as COUNTER); it did not survive making the generic competent. The
  **false-counter episode is preserved** as a methodological result: an axis-C generic that is not
  made genuinely **competent** (here: matched to each compartment's own statistics, verified by
  correct-sign learning) can manufacture a spurious counter.

---

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL18/run_pl18.py        # ~199 s, 16 seeds, CPU
.venv/bin/python -m pytest tests/test_pl18.py -q
```

Generic/controls: `experiments/EXP-PL18/generic_mb.py` · runner:
`experiments/EXP-PL18/run_pl18.py` · results: `experiments/EXP-PL18/results_pl18.json` · tests:
`tests/test_pl18.py`. Reuses **READ-ONLY**: `projectv/circuits/mushroom_body.py`,
`projectv/circuits/plastic_synapse.py`, `experiments/EXP-PL02/run_pl02.py`,
`experiments/EXP-PL08/run_pl08.py`. No frozen baseline (PL02/03/04/05/11, `plastic_synapse.py`,
`unified_rule.py`), scoreboard, or META doc was edited.
