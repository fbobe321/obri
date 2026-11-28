# PL13 — WHY the learned MBON *readout* direction fails to track valence (diagnosis)

**Experiment:** EXP-PL13 · **PRD:** v2.1 (P3), readout diagnosis for the decisive milestone ·
**Date:** 2026-11-13 · **Evidence class:** `synthetic_validation`; **e3_biological = `not_evaluable`**

> **The problem (from PL11 / PL04).** At scale the connectome MB *learns and retains* a weight
> change (PL11 §1–2), but the **MBON readout direction does not track the encoded valence** and
> is noisy / sign-flipping. A circuit that **stores + retains** but cannot **express** the
> appropriate learned preference has **not yet reproduced the learning FUNCTION**. This file
> **localises the cause** among (a) readout architecture, (b) baseline synaptic strengths w0,
> (c) a missing physiological mechanism — with a targeted probe for each. **Diagnostic, not a
> declared fix.** The valence sign is **ENCODED** (receptor hook), not predicted; nothing here
> is credited as a biological result.

**Scope / strictness.** Read-only reuse of the exact PL11 scale circuit + unified rule
(`experiments/EXP-PL11/run_pl11.py :: FullMBPlastic`); this file only **analyses the learned gain
`g`** and tries **alternative READOUTS on the same `g`** — it never edits `plastic_synapse.py`,
`unified_rule.py`, `baseline.py`, `mushroom_body.py`, or any EXP-PL0x..PL12 file. 3 seeds, CPU,
`torch.set_num_threads(1)`, ~2 s.

---

## The readout, and why its weighting matters

The behaviourally-relevant readout is the per-compartment MBON response
`r_c = mean_j Σ_i kc_i · g_ij · w0_ij`, with **`w0 = col_normalise(contacts)`** (PL01/PL04): each
MBON's input weights are the **column-normalised EM contact counts**. The learned readout *change*
is `Δr_c = Σ_i kc_i · Δg_ij · w0_ij`.

Two quantities both derive from the **same raw EM contact count**:
- **`w0_ij`** — the **readout weight** (how much bouton *i* contributes to the MBON sum);
- **`bouton_ij` = contacts/max** — the **presynaptic-response (Ca) scale** that the Davidson
  magnitude split uses to set the **plasticity SIGN** (`s = tanh((θ−ca)/width)`: high-contact →
  high Ca → `s<0` → **depress**; low-contact → **potentiate**).

Within an MBON column `w0` and `bouton` are **monotone in the same contacts**, so they are
**rank-identical**: *the boutons that dominate the readout are exactly the ones whose plasticity
sign is set by magnitude.* This coupling is the crux.

---

## Probe A — READOUT ARCHITECTURE: strong vs weak sign structure (dominant)

Decompose `Δr_c` into per-bouton contributions `kc_i·Δg_ij·w0_ij`, split boutons at the magnitude
crossover θ into **strong** (above θ → depressing arm) and **weak** (below θ → potentiating arm),
and compare their signed sums to the ENCODED valence (aversive → readout should ↓ = −1;
appetitive → ↑ = +1).

| compartment | valence | readout sign (seeds 0/1/2) | matches valence | **weak-pool sign = valence?** | governed by strong arm |
|---|---|---|---:|:--:|:--:|
| γ1pedc | aversive | **+1 / −1 / +1** (flips) | 1/3 | **✓ (3/3)** | mixed |
| γ2 | aversive | −1 / −1 / −1 | 3/3 | **✓ (3/3)** | no (weak wins) |
| γ3 | appetitive | −1 / −1 / −1 | **0/3** | **✓ (3/3)** | **yes (3/3)** |
| γ4 | appetitive | −1 / −1 / −1 | **0/3** | **✓ (3/3)** | **yes (3/3)** |
| γ5 | appetitive | −1 / −1 / −1 | **0/3** | **✓ (3/3)** | **yes (3/3)** |

**Key finding — the valence-correct direction EXISTS but is swamped.** In **15/15**
compartment-seed cases the **weak-bouton pool carries the valence-correct sign**. The failure is
not that the circuit lacks the signal — it is that the **w0-weighted sum up-weights the strong
arm**, whose sign is magnitude-set and **opposite** to the weak bulk:
- **Appetitive compartments fail SYSTEMATICALLY** (0/3 all seeds): `rec=+1`, so strong boutons
  **depress**; they dominate the w0-weighted readout, so the readout **falls** where appetitive
  conditioning should raise it.
- **Aversive compartments fail NOISILY**: `rec=−1` flips the strong arm to **potentiation**
  (wrong) while the weak arm **depresses** (correct). Whether the net tracks valence then depends
  on which arm wins — γ2's weak pool wins (robustly correct), **γ1pedc sign-flips across seeds**
  (PL11's "sign-flipping readout", reproduced exactly).

**Honest nuance on "a few boutons swamp it".** It is **not** a literal handful: the top-5% highest-
w0 boutons carry only ~**20–28%** of |Δr| (participation ratio ≈ 700–1540 of ~1400–4000 boutons).
The decisive fact is the **coherent sign asymmetry**, not extreme concentration: the strong arm is
coherently signed one way (magnitude) and the weak arm the other (valence), and the heavy-tailed
w0 weighting tips the net sum toward the strong arm. So **(a) is real but it is a consequence of
the w0 distribution (b)**, not of a separate architectural choice.

## Probe B — BASELINE SYNAPTIC STRENGTHS w0: the root (sensitivity test)

Recompute the readout change on the **same learned `g`** under alternative readout weightings
(each a column-normalised transform of the same contacts, so a pure redistribution of readout
weight across boutons). Count compartment-seed cases (/15) that track valence:

| readout weighting | tracks valence (/15) | note |
|---|---:|---|
| **`w0` baseline** (the real MBON) | **4 / 15** | the PL11 failure |
| `uniform` (= the gain-space metric) | **12 / 15** | big recovery |
| `sqrt(contacts)` | 8 / 15 | tail compression → partial recovery |
| `log1p(contacts)` | 8 / 15 | stronger compression |
| `winsor90` (cap top decile) | 4 / 15 | capping the extreme top alone does **not** help |
| `rank` | 4 / 15 | monotone order preserved → still fails |

**Finding — the w0 *distribution* is the root cause.** Flattening the readout weight toward
**uniform recovers valence-tracking to 12/15** — and `uniform` is (up to normalisation) the
**gain-space metric**, whose 12/15 = **4/5 compartments × 3 seeds** reproduces PL11's "gain
direction matches valence for 4/5" *exactly* (γ4 is the lone compartment whose sign contradicts
valence even unweighted — PL11's single-global-normalisation effect — so no readout weighting can
fix γ4). Compressing the tail (`sqrt`/`log1p`) partially recovers; **winsorising the top decile or
rank-weighting does not**, confirming it is the **whole heavy-tailed, monotone-in-contacts
distribution** that couples readout weight to the magnitude sign — not just a few extreme boutons.
This is the **PL01 contacts→strength caveat made load-bearing**: because contacts→w0 and
contacts→Ca are the *same uncalibrated* count, the readout-dominant boutons are precisely the
sign-flipped ones.

## Probe C — MISSING PHYSIOLOGY: opponent / difference readout (principled, insufficient alone)

Condition a **single valence at a time** (appetitive-only, then aversive-only) and compare the
per-compartment readout sign to an **opponent** variable
`V = mean(appetitive-pool readout) − mean(aversive-pool readout)` (approach-vs-avoidance MBON
balance; Aso 2014 / Owald 2015). Minimal valence-discrimination test: do the two conditionings move
`V` in **opposite** directions?

- **Opponent discriminates valence in only 2/3 seeds** (seed 0 fails: both move the same way).

**Finding — principled but insufficient alone.** An opponent readout is the biologically motivated
mechanism (behaviour reads a *balance* across compartments, not a per-compartment sign), and it
helps, but it **does not fix the WITHIN-compartment strong-bouton domination** — each pool term is
still a w0-weighted sum with the same sign asymmetry — so it is not robust across seeds. The
compartment→behaviour sign (e.g. GABAergic MBON-γ1pedc output is **inhibitory**, so *lower* output =
*more* approach; PL04) is itself **ENCODED/assumed**, so an opponent readout that "works" is partly
a bookkeeping choice; what is diagnostic is that the difference is **not** reliably more robust than
the per-compartment sign here.

---

## Verdict — which cause dominates

**Dominant cause: (a)+(b) jointly, rooted in (b).** The readout fails because it is a
**w0-weighted sum (a)** and **w0 is the same heavy-tailed EM-contact count that sets the magnitude
plasticity sign (b)** — so the readout-dominant (strong) boutons are exactly the ones the Davidson
split signs by magnitude, *anticorrelated with w0* and opposite to the valence-correct direction
carried by the many weak boutons. The valence receptor hook multiplies the whole bracket but
cannot rescue the **net** readout because the sign is dominated by the strong high-w0 arm. **(c)**
(opponent readout) is a principled, biologically-motivated mechanism that helps but is insufficient
alone. Probe evidence: A (weak pool carries valence 15/15; strong arm governs appetitive 3/3),
B (uniform/compressed readout recovers tracking; baseline 4/15 → uniform 12/15), C (opponent 2/3).

## Candidate fix direction (minimal) — and what it would / would not establish

- **Readout-only, FITTING:** compress the w0 tail (`sqrt`/`log1p`) or use a flatter readout
  weighting → recovers valence-tracking to 8–12/15. **This is a fitting choice, not principled:**
  the real MBON physically sums `g·efficacy`, and down-weighting strong boutons is not
  independently motivated — it would **establish only** that the valence signal is *present and
  decodable* (it is — the weak pool carries it), **not** that the model's readout is biologically
  right.
- **Readout-only, PRINCIPLED:** an **opponent / approach-vs-avoidance** readout across compartments
  (Aso 2014 / Owald 2015). Well-motivated biology, but here **insufficient alone** (2/3 seeds) —
  it would establish the *form* of the behavioural read, not fix the within-compartment sign.
- **The principled ROOT fix is NOT a readout change** and is **out of scope** (it touches the
  rule/baseline the stability agent owns): the magnitude sign-variable should not be the *same*
  uncalibrated contact count that dominates the readout — i.e. calibrate **contacts→w0** and
  **contacts→Ca independently** (PL01 caveat). Only that decouples readout weight from plasticity
  sign at the source.

**Prototype (before/after, on the SAME learned `g`).** Probe B *is* the prototype — an alternative
readout applied to the PL11-learned gains, no change to the learning rule: valence-tracking goes
from **baseline w0 = 4/15 → uniform 12/15 / sqrt 8/15**. Labelled honestly: the recovery is a
**readout-reweighting (fitting)** demonstration that the signal exists, not a principled mechanism.

## What biological recording would confirm the real readout structure

1. **Paired per-bouton** measurement of KC→MBON **synaptic weight** (EM contact / EPSC) **and** the
   presynaptic-response magnitude that sets LTD/LTP sign (Davidson Ca/ACh) — to test whether readout
   weight and the plasticity-sign variable are truly the **same** quantity (as modelled here) or are
   **decoupled** in vivo. This is the single most decisive datum: the whole failure rests on their
   being identical.
2. **Compartment-resolved MBON output before/after** conditioning (GCaMP / whole-cell) for
   γ1pedc/γ2 (aversive) and γ3–γ5 (appetitive) — to test whether the real per-compartment MBON
   direction follows valence or is strong-bouton-dominated (**falsifiable**: PL11's honest
   prediction is that it need **not** follow valence).
3. Whether behaviour reads a **single compartment** or an **opponent balance** across
   approach/avoidance MBONs (manipulate one compartment, measure the valence read-out).

## Honest evidence level

`synthetic_validation`; `e3_biological = not_evaluable`. This is a **mechanistic localisation of a
modelled failure**, not a biological finding. The appetitive/aversive sign is **ENCODED** via the
receptor hook, never predicted. Negatives preserved: the baseline w0 readout does **not** track
valence (4/15); γ4 fails even in gain space; the opponent readout is not robust (2/3).

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL13/probe_pl13.py        # ~2 s, 3 seeds, CPU
.venv/bin/python -m pytest tests/test_pl13.py -q
```
Probe: `experiments/EXP-PL13/probe_pl13.py` · results: `experiments/EXP-PL13/results_pl13.json` ·
tests: `tests/test_pl13.py`. Reuses **READ-ONLY**: `experiments/EXP-PL11/run_pl11.py`,
`experiments/EXP-PL09/unified_rule.py`, `projectv/circuits/plastic_synapse.py`,
`experiments/EXP-PL01/baseline.py`. No shared rule/baseline file is edited.
