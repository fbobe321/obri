# EXP-PL03 — Held-out biological-plasticity prediction (Yamada 2024), SUMMARY-QUALIFIED

**Date:** 2026-11-13 · **PRD:** v2.1 §7 (PL03, the PIVOTAL milestone M3) · **Target:**
Yamada et al. 2024, *J Physiol* (JP285745; PMC11068490), KC → MBON-γ1pedc, whole-cell
voltage clamp, **N = 5–7/condition** ·
**Evidence level:** `held_out_biological_prediction (SUMMARY-LEVEL, qualified)`

> **THE QUALIFIER (on every claim):** this is a **summary-level, not raw-trace-validated**
> test. Per the data audit (commit 12b151c, `docs/research/FLY_PLASTICITY_DATA.md`), **no
> raw/source data is public** for any v2.1 reference paper. Yamada's effect sizes are
> **published summary scalars** (mean ± SEM, N = 5–7) — precise enough to use as scalar
> targets without figure digitization, but **not** raw traces. **No human→fly transfer.**

## 1. The test and why it is non-circular

Yamada show **bidirectional, cyclic-nucleotide-gated** presynaptic plasticity at the same
KC→MBON output synapse:

| arm | condition | EPSC | PPR | locus / messenger |
|---|---|---:|---:|---|
| **cAMP / LTD** (FIT) | DA + KC-activation | **≈ −55%** | **+91%** | presynaptic, cAMP/PKA |
| **cAMP / LTD** (FIT) | forskolin + KC | **≈ −61%** | **+72%** | presynaptic, cAMP/PKA |
| **cGMP / LTP** (**HELD OUT**) | BAY 41-2272 + KC (×3) | **≈ +78%** | **−25%** | presynaptic, cGMP |
| coincidence | cyclase activation **without** KC | ~0 | ~0 | built-in falsifier |

**PPR (paired-pulse ratio) indexes presynaptic release probability `p`.** Vesicle-depletion
physics make PPR a **monotonically decreasing** function of `p`: **depression (`p`↓) couples
to PPR↑, potentiation (`p`↑) to PPR↓**. So a presynaptic release-probability model, once its
EPSC↔PPR coupling is calibrated on the **LTD arm**, must — when handed a potentiation —
**predict PPR DECREASE on the held-out LTP arm without ever being fit to it.** That cross-arm
PPR direction is the genuine, non-circular prediction.

## 2. Model (observation kept separate from plasticity, §4.4)

- **Plasticity rule — reused READ-ONLY** from `projectv/circuits/plastic_synapse.py` (PL02),
  not edited. A single KC→MBON synapse is driven through the rule to produce a per-synapse
  **gain `g`** (g = 1 naive). The candidate is the **magnitude-dependent / receptor-aware
  three-factor** rule; the receptor sign hook (`set_receptor_mod`, the module's documented
  "distinct DA receptors → opposing plasticity" mechanism) represents which cyclic nucleotide
  (cAMP vs cGMP) is engaged.
- **EPSC/PPR readout — a NEW, separate release model** (`experiments/EXP-PL03/synapse_ppr.py`;
  PL02's `ObservationModel` has no EPSC/PPR, so a new one was written, not an edit). One
  presynaptic variable `p` drives both observables:
  `EPSC1 = A·p`, `EPSC2 = A·p·(1−p·c)`, `PPR = 1 − p·c`, with `p(g) = clip(p0·g, ε, p_cap)`.
  The PPR *ratio* depends on `p0, c` only through the single product **`x = p0·c`** (until the
  `p ≤ 1` ceiling bites), so `x` is the lone coupling parameter.

## 3. Fit / predict split (rigorous, non-circular)

**FIT — cAMP/LTD arm only.** (a) The gain **drive** of each depression condition is fit to its
EPSC (for `g<1`, EPSC-ratio ≡ `g`): DA+KC → `g = 0.450` (−55.0%), forskolin+KC → `g = 0.390`
(−61.0%). (b) The **single coupling `x`** is calibrated on the two LTD PPR increases:
**`x = 0.582`** (RMSE 0.137 in PPR ratio; predicted ×1.77 vs ×1.91, ×1.85 vs ×1.72 — one
parameter cannot hit both points exactly, residual preserved).

**PREDICT — cGMP/LTP arm, held out (its PPR never enters any fit):**

- **(a) EPSC sign.** The candidate drives `g = 1.78` → it **can represent** the +78%
  potentiation. **Honesty:** the *sign* of each arm (cAMP→LTD, cGMP→LTP) is **Yamada's own
  mechanistic finding, supplied as an encoded input** via the receptor sign hook — **not**
  predicted de novo. The *testable* content is **representability**: a bidirectional rule can
  represent `g>1`; a unidirectional (depression-only) rule **cannot**.
- **(b) PPR direction — the pivotal prediction.** The LTD-calibrated coupling **forces PPR
  DECREASE for any genuine potentiation**. Over the admissible baseline-`p0` range (excluding
  the degenerate near-saturated corner `p0>0.90`, which has no potentiation headroom) the
  predicted PPR change is **−87% … −12%**; the observed **−25% lies INSIDE** that band.
- **(c) Internal consistency (depends only on `x`, no `p0`/ceiling).** Inverting the coupling,
  the observed **−25% PPR implies only a +18% release-probability-mediated EPSC** — i.e. only
  **~23%** of the observed +78% EPSC is release-probability-mediated. The remainder would
  require **added release sites / a postsynaptic component**. This is a falsifiable,
  summary-qualified mechanistic statement, not a fitted result.

## 4. Coincidence falsifier (Yamada: cyclase alone insufficient)

| rule | cyclase alone (KC absent) | KC alone (no cyclase) | coincidence-gated? |
|---|---:|---:|---|
| magnitude_dependent (candidate) | g = 1.000 | g = 1.000 | **PASS** |
| three_factor (FLY16) | 1.000 | 1.000 | **PASS** |
| fixed | 1.000 | 1.000 | pass (but reproduces nothing) |
| **Hebbian** | 1.000 | **2.000** | **FAIL** (potentiates without cyclase) |
| **STDP** | 1.000 | **0.958** | **FAIL** (changes without cyclase) |

The DA-gated rules reproduce the coincidence requirement (both single factors leave the
synapse flat). Hebbian and STDP are **not** coincidence-gated — a preserved negative.

## 5. Baselines — who reproduces LTD AND the held-out LTP?

| rule | reproduces LTD (depress)? | LTP sign (potentiation)? | LTP PPR decrease? | coincidence? |
|---|:--:|:--:|:--:|:--:|
| fixed | ✗ | ✗ | ✗ | (trivial) |
| Hebbian | ✗ | ✓* | ✓* | ✗ |
| STDP | ✓ (by timing) | ✗ | ✗ | ✗ |
| **three_factor (FLY16, unidirectional)** | ✓ | **✗** | **✗** | ✓ |
| **magnitude_dependent (candidate)** | **✓** | **✓** | **✓** | **✓** |

\* Hebbian potentiates *always*, so it "gets the LTP sign" only trivially while **failing the
LTD arm and coincidence** — not a contender. **The discriminator holds:** only the
bidirectional / release-probability-aware rule reproduces the LTD arm **and** is consistent
with the held-out LTP sign **and** predicts its PPR decrease. The **unidirectional FLY16 rule
depresses under the same coincident drive → WRONG sign (and wrong PPR direction) on the LTP
arm** — the intended depression-only failure.

## 6. Genuinely predicted vs encoded by prior (§13 honesty)

- **Genuinely predicted (non-circular):** the held-out cGMP/LTP arm's **PPR DIRECTION
  (decrease)**, from a coupling calibrated **only** on the cAMP/LTD arm; the magnitude lies
  inside the admissible band; and the consistency statement that pure release-probability
  **under-explains** the +78% EPSC (predicting a partial, not pure, presynaptic-`p` locus).
- **Encoded biological input (NOT predicted):** the **sign** of each arm (which messenger →
  which direction) is Yamada's finding, fed in via the receptor sign hook. The model is **not**
  credited for "predicting" potentiation; it is credited only for being **able to represent**
  it where a unidirectional rule cannot.
- **Justified prior, not a smuggled answer:** the PPR↔release-probability coupling (PPR falls
  as `p` rises) is standard presynaptic physiology — the very reason Yamada's PPR changes
  localize the plasticity presynaptically. **Nothing was fit to the LTP PPR**, and the **same
  single LTD-calibrated parameter `x`** carries over to the held-out side.

## 7. §16 status report

1. **Experiment** — Yamada 2024 cAMP/cGMP bidirectional LTP/LTD at KC→MBON-γ1pedc.
2. **Raw vs summary** — **SUMMARY scalars only** (N = 5–7); raw traces not public (audit 12b151c).
3. **Neurons/synapses** — KC (pre) → MBON-γ1pedc (post) output synapse.
4. **Local rule** — magnitude-dependent / receptor-aware three-factor (reused read-only, PL02).
5. **↑/↓/unchanged** — cAMP+KC → ↓ (LTD); cGMP+KC → ↑ (LTP); cyclase alone → unchanged.
6. **Predicts unseen?** — **YES, summary-level:** held-out LTP PPR **direction** from an LTD-only fit.
7. **Retains?** — not tested (PL04).
8. **Necessary vs uncertain** — necessary: bidirectionality + presynaptic release-probability
   coupling + coincidence gating; uncertain: baseline `p0` and the non-release component of LTP.
9. **Vs simpler** — fixed/Hebbian/STDP/unidirectional all fail the held-out LTP (table §5).
10. **Next falsifier** — raw-trace per-cell PPR (on a data request to the author) or the
    Davidson bouton-level strong-depress/weak-potentiate arm; and: does cyclase-alone truly
    leave EPSC + PPR flat in raw recordings?

**E3-biological:** credited **only** for the independently-stated Yamada mechanism
(presynaptic cAMP/cGMP bidirectionality + PPR locus), **qualified by N = 5–7 and summary-level
fidelity**; **not** a raw-trace validation.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL03/run_pl03.py
.venv/bin/python -m pytest tests/test_pl03.py -q
```

Release model: `experiments/EXP-PL03/synapse_ppr.py` · runner:
`experiments/EXP-PL03/run_pl03.py` · results: `experiments/EXP-PL03/results_pl03.json` ·
tests: `tests/test_pl03.py`. Plasticity rules reused **read-only** from
`projectv/circuits/plastic_synapse.py`.
