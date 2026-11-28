# EXP-PL02 — Local three-factor plasticity on the real MB circuit

**Date:** 2026-11-13 · **PRD:** v2.1 §6 (PL02) · **Milestone:** PL02 ·
**Evidence:** `synthetic_validation` with real connectome structure
(COMPUTATIONAL learning only — NOT biological-mechanism reconstruction)

> **PL02 goal.** Implement INTERCHANGEABLE *local* learning rules on the KC→MBON synapses
> of the MB sub-circuit extracted from the FlyWire/Shiu 630 connectome, each a special
> case of `Δw_ij = η · e_ij(t) · M_ij(t)`, and demonstrate the key v2.1 advance over
> EXP-FLY16: **bidirectional, magnitude-dependent** plasticity — strongly-responding
> boutons DEPRESS, weakly-responding boutons POTENTIATE (Davidson 2023) — which the
> FLY16 unidirectional rule cannot produce. **No global backprop** through the network.

## Honesty / scope (PRD §6, §13)
- Connectome **STRUCTURE is real/measured** (which neurons are KC/MBON/DAN/PN and how they
  wire; FlyWire/Shiu 630). `extract_circuit` is reused **read-only** — `mushroom_body.py`
  is not edited; the rules live in a **new** module `projectv/circuits/plastic_synapse.py`.
- The learning **DYNAMICS are biologically-MOTIVATED MODELS**, **not fit to any biological
  data** (fitting + held-out biological prediction is **PL03**, gated on the data audit).
- This demonstrates **computational learning** with local rules. It does **not** establish
  that these are the fly's mechanisms. `E3-as-biological = not_evaluable`. All parameters
  are **documented, plausible defaults** (below), chosen without reference to measurements.
- **Safeguards honoured:** dopamine ≠ universal positive reward (it is a *gating* third
  factor whose effect can be depression, potentiation, or nothing); reward does **not**
  strengthen every participating synapse (the bidirectional rule depresses some and
  potentiates others under the *same* DA); Ca / ACh-release / efficacy are kept in
  **separate** models (a Ca change is never auto-equated to a weight change, §4.4); an
  efficacy change is a **gain** on an existing synapse, **not** a new structural synapse;
  **no human→fly parameter transfer**; offline fitting (none here) kept distinct from
  in-circuit learning.

## 1. The interface — one generic form, five interchangeable rules
`LocalPlasticityRule` (in `projectv/circuits/plastic_synapse.py`) learns a per-synapse
**gain** `g` on the baseline KC→MBON efficacy `w0` (naive `g=1`, efficacy `w = g·w0`,
`g ∈ [g_min, g_max] = [0, 2]`). FLY16 restricted `g∈[0,1]` (depression only); allowing
`g>1` is what makes **potentiation** representable. One `step(pre, post, da)` consumes a
KC-activity vector, an MBON-activity vector, and a **compartmental dopamine** vector
`d_j` (from the real DAN→MBON wiring) and updates `g` using **only synapse-local state**:
efficacy `g`, eligibility/biochemical trace `e`, presynaptic Ca proxy `ca`, per-pre/post
timing traces, and a per-compartment DA-receptor modulation vector. Every update is an
outer product of local vectors → **no network backprop**.

| rule | form (special case of `Δg = η·e·M`) | DA-gated? | signs it can produce |
|---|---|---|---|
| **(a) fixed** | `η=0` | no | none (PL01 baseline) |
| **(b) Hebbian** | `Δg = η·(a_pre·post)·(g_max−g)` | **no** | **potentiation only** |
| **(c) STDP** | `Δg = η·(A₊ x_pre·post − A₋ pre·y_post)` | **no** | both, set by **timing** |
| **(d) three-factor** | `Δg = −η·a_pre·d_j·g` (FLY16 form) | yes | **depression only** |
| **(e) magnitude-dependent** | `Δg = η·a_pre·d_j·rec_j·[s⁺(g_max−g) − s⁻(g−g_min)]` | yes | **both, set by presyn magnitude** |

In **(e)** the per-synapse sign comes from a **local** presynaptic-response (Ca) proxy:
`s_ij = tanh((θ − ca_ij)/width)` — high `ca` (strong bouton) → `s<0` → **depression**;
low `ca` (weak bouton) → `s>0` → **potentiation** (Davidson 2023). `rec_j` is a
compartment/receptor modulation hook (Stahl 2022 / Handler 2019; distinct DA receptors
can flip the sign — exposed via `set_receptor_mod`, never inferred). Soft bounds make it
bidirectional, bounded, and stable. The crossover `θ` and `width` are derived at init
from the circuit's own bouton-strength distribution (`θ` = median reference Ca); the
"bouton strength" is the per-synapse presynaptic scale from the **raw contact counts**
(which span orders of magnitude), a presynaptic structural proxy kept distinct from the
postsynaptic efficacy gain.

**Observation ≠ plasticity (§4.4).** A separate `ObservationModel` maps the internal Ca
proxy through a saturating indicator (GCaMP-like Hill) to a dF/F signal and gives an
ACh-release proxy — these are what you would *measure*, never equated to `g`.

## 2. Protocol battery — the real MB circuit
Circuit: PN 563, KC 5,095, MBON 83, DAN 298; 51,172 plastic KC→MBON synapses. A CS+ odor
→ sparse KC code (255 active KCs via the real PN→KC wiring + k-WTA); one DAN channel →
compartmental DA over the real DAN→MBON wiring (targeted MBON compartment = 18/83). The
CS+/DA-reachable synapse set (active KC × DA-bathed MBON) = **713**. Protocols:
odor-alone / DA-alone / paired / odor→DA / DA→odor / activity levels / DA compartments.
Runtime ≈ 14 s on CPU, 2 seeds; `experiments/EXP-PL02/results_pl02.json`.

## 3. Result — which synapses change, and does the sign-split appear?
**Paired odor+DA (reachable synapses, strengthen / weaken):**

| rule | ↑ strengthen | ↓ weaken | bidirectional? |
|---|---:|---:|---|
| fixed | 0 | 0 | — |
| Hebbian | 713 | 0 | no (potentiation only) |
| STDP | 0 | 713 | no (one sign under this timing) |
| three-factor (FLY16) | 0 | 713 | **no (depression only)** |
| **magnitude-dependent** | **619** | **94** | **YES** |

→ **Only the magnitude-dependent rule produces BOTH signs.** The FLY16 unidirectional
three-factor rule depresses all 713 and can never potentiate; Hebbian only potentiates.

**Sign-split vs presynaptic response** (magnitude-dependent, paired; `θ=0.1875`,
`width=0.20`): binning the 713 reachable synapses by their local Ca proxy, the **8 weakest
bins potentiate** (mean Δg > 0, up to ~100% potentiating) and the **strongest bin
depresses** (mean Δg = −0.19, 100% depressing). The sign crosses zero monotonically with
presynaptic magnitude — exactly the Davidson strong-depress / weak-potentiate dissociation.

**Activity levels** (magnitude-dependent, paired): raising the odor drive moves more
boutons above the "strong" crossover, so the depressing fraction grows —
×0.3 → 0.6% depress, ×1.0 → 13%, ×2.0 → 42%. A single local rule gives a graded,
activity-dependent balance of LTP/LTD, not a fixed sign.

**Temporal structure.** Odor→DA produces plasticity (the presynaptic eligibility trace
bridges to the later DA); **DA→odor produces none** (no coincidence at DA time) — the
eligibility-trace asymmetry, emergent, not hand-set. DA-alone and odor-alone produce **no
weight change** for the DA-gated rules (three-factor, magnitude-dependent).

**DA compartments.** Reinforcing a different DAN channel writes the change into that
channel's MBON compartment; compartmental DA from the real wiring is **graded**, so weakly
DA-innervated compartments change slightly too (graded, not all-or-none — consistent with
compartment-graded plasticity, Stahl 2022).

## 4. Verification (all PASS)
- **Locality / no backprop** — silencing one KC leaves its *entire* synapse row unchanged
  for every rule; DA-gated rules change *only* dopamine-bathed compartments. The update is
  outer products of local vectors; there is no global error signal.
- **DA-gating** — odor-alone leaves DA-gated weights exactly unchanged.
- **Numerical stability** — 200 paired steps at `η=1.0` (5× default) stay finite and
  within `[g_min, g_max]` for all rules (soft bounds).
- **Reproducibility** — deterministic; identical weight changes across seeds (inputs are
  deterministic) and bit-identical on repeat.
- **Weight bounds** — `g` stays in `[0, 2]` throughout.
- **Ca ≠ weight (§4.4)** — odor-alone raises the observed Ca fluorescence (mean dF/F ≈
  0.12) with **zero** efficacy change — a Ca signal is not a synaptic-strength change.

## 5. §16 status report
1. **Biological experiment** — DAN-gated KC→MBON plasticity in the Drosophila MB
   (Davidson 2023 / Stahl 2022 / Handler 2019 motivate the rule forms). 2. **Raw vs
   summaries** — neither; **nothing is fit to biological data here** (that is PL03). 3.
   **Neurons/synapses** — KC/MBON/DAN/PN identified in FlyWire/Shiu 630; plastic sites =
   51,172 KC→MBON contacts. 4. **Local rule** — five interchangeable forms of
   `Δg=η·e·M`; the candidate is magnitude-dependent three-factor. 5. **↑/↓/unchanged** —
   see §3 (bidirectional: weak boutons ↑, strong ↓, DA-free synapses unchanged). 6.
   **Unseen conditions** — not tested here (PL03). 7. **Retention** — PL04. 8. **Necessary
   vs uncertain mechanisms** — PL05 (ablations). 9. **vs simpler algorithms** — fixed /
   Hebbian / STDP / unidirectional three-factor are run as explicit baselines; only the
   magnitude-dependent rule is bidirectional. 10. **Falsification next** — PL03: predict
   Davidson bouton-level sign changes on **held-out** conditions; if strong-depress/
   weak-potentiate does **not** hold in withheld data, the candidate rule is falsified.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL02/run_pl02.py
.venv/bin/python -m pytest tests/test_plastic_synapse.py -q
```
Module: `projectv/circuits/plastic_synapse.py` · runner: `experiments/EXP-PL02/run_pl02.py`
· results: `experiments/EXP-PL02/results_pl02.json` · tests: `tests/test_plastic_synapse.py`.
