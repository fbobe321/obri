# EXP-PL07 — Compartment/receptor GENERALIZATION of the v2.1 plasticity rule

**Date:** 2026-11-13 · **PRD:** v2.1 (P0) · **Milestone:** circuit-generalization ·
**Evidence level:** `synthetic_validation`. The geometry/sign match to the literature is
**summary-qualified**: Stahl 2022, Handler 2019, Davidson 2023 are **PLOT-ONLY / on-request**
(data audit 12b151c; Davidson γ5 plot-only). e3_biological = **not_evaluable**. **No
human→fly transfer.** `torch.set_num_threads(1)`.

> **The question (the biggest limitation of PL01-PL06):** all PL01-PL06 results live at ONE
> aversive compartment (γ1pedc, PPL1) + the Yamada receptor hook. PL05 found the
> compartment/receptor sign hook NECESSARY but exercised it only there. Does the SAME
> machinery GENERALIZE — reproduce the APPETITIVE↔AVERSIVE sign/geometry reversal the
> literature emphasises (Davidson γ5 PAM; Stahl γ1→γ5 gradient; Handler DopR1→depression /
> DopR2→potentiation) — WITHOUT per-compartment refitting? Or does it fail (equally
> informative)?

## Encoded vs predicted (anti-circularity — read before crediting anything)

| layer | content | credit |
|---|---|---|
| **REAL (connectome)** | which MBON = which γ compartment (Aso-2014 MBON## ids); KC→MBON & DAN→MBON wiring + EM contact counts; **DAN identity PAM(appetitive) vs PPL1(aversive)** read from the Shiu-630 `cell_type` field | genuine structure |
| **ENCODED (biological INPUT)** | the receptor/compartment **SIGN** per valence (appetitive→+1, aversive→−1) via `set_receptor_mod`, exactly as PL03 supplied the Yamada cAMP/cGMP sign (Handler DopR1/DopR2). It multiplies straight into Δw, so the **net sign is largely encoded** | **NOT credited** |
| **PREDICTED (testable)** | **(a)** does ONE global param set (η, τ, g-bounds, θ/width) + the sign hook suffice across ALL compartments, or must each be re-tuned? **(b)** does the compartment-graded GEOMETRY match Stahl qualitatively **without** refit, emerging from each compartment's REAL bouton heterogeneity? | the actual result |

Reused **READ-ONLY**: `projectv/circuits/mushroom_body.py` (`extract_circuit`),
`projectv/circuits/plastic_synapse.py` (`MagnitudeDependentSynapse` + `set_receptor_mod`),
`experiments/EXP-PL01/baseline.py` (selection logic). `baseline.build_compartment` only knows
γ1pedc, so the other compartments are built by replicating its selection logic in the runner
(nothing in those modules is edited).

## 1 — Can an appetitive (PAM) compartment be resolved in the Shiu-630 connectome? **YES.**

DAN identity read from the real `cell_type` field (PAM01-15 = appetitive cluster; PPL101-107 /
PPL201-204 = aversive). The determined valence agrees with the literature for **all five**
compartments — it is *determined*, not assumed:

| compartment | MBON (Aso) | KC fan-in | bouton median | PAM contacts | PPL contacts | → valence |
|---|---|---:|---:|---:|---:|---|
| γ1pedc | MBON11 (MBON-γ1pedc>α/β) | 4032 | 4 | 6 | **894** | aversive |
| γ2 | MBON12 (MBON-γ2α′1) | 2478 | 2 | 0 | **332** | aversive |
| γ3 | MBON09 (MBON-γ3/γ3β′1) | 1705 | 4 | **413** | 0 | appetitive |
| γ4 | MBON05 (MBON-γ4>γ1γ2) | 2572 | 8 | **1296** | 11 | appetitive |
| **γ5** | **MBON01 (MBON-γ5β′2a)** | 1416 | 4 | **143** | 0 | **appetitive** |

**Davidson's γ5 (MBON-γ5β′2a = MBON01) is resolvable and PAM-innervated (appetitive)** — the
appetitive counterpart to the aversive γ1pedc. (Caveat: γ5's PAM innervation is distributed
across several weak DANs — only PAM01 clears a 20-contact floor, 143 PAM contacts at a
5-contact floor — so γ5 is the *thinnest* appetitive compartment; γ4/β′2 are far better
resolved. γ3 clears no single-DAN 20-contact floor either but is unambiguously PAM in
identity.)

## 2 — Does the SAME rule + sign hook produce opposite-sign appetitive-vs-aversive plasticity? **YES, but the sign is ENCODED.**

ONE global parameter set (η, τ, g-bounds, **one** global crossover θ=0.800 / width=0.674 from
the pooled bouton distribution — identical for every compartment) + the encoded valence sign.
Matched odor+DA pairing (same odor KC code, same DA, N=8) in every compartment:

| compartment | valence | rec sign | mean Δg | net sign | up / down |
|---|---|---:|---:|---|---:|
| γ1pedc | aversive | −1 | −0.974 | **depression** | 1 / 204 |
| γ2 | aversive | −1 | −0.742 | **depression** | 29 / 222 |
| γ3 | appetitive | +1 | +0.698 | **potentiation** | 240 / 18 |
| γ4 | appetitive | +1 | +0.887 | **potentiation** | 155 / 0 |
| γ5 | appetitive | +1 | +0.870 | **potentiation** | 28 / 0 |

Appetitive mean Δg **+0.819** vs aversive **−0.858** → opposite sign. **This reversal is an
ENCODED biological input** (the receptor sign multiplies into Δw) and is **not credited as a
prediction** — just as PL03 did not credit the Yamada sign it supplied. It is consistent with
PL05's finding that the γ1pedc LTD rides the negative receptor sign.

**What IS a (modest) positive:** a *single* global rule needed **no per-compartment refitting**
to place every compartment on the correct side. Deriving the crossover θ from each
compartment's own boutons instead (discriminator (a)) leaves every net sign unchanged
(γ1pedc −0.975, γ2 −0.784, γ3 +0.830, γ4 +0.911, γ5 +0.864) — the result is robust to θ
derivation, so no per-compartment tuning is required.

## 3 — Does a Stahl-like proximal→distal GRADIENT emerge without refitting? **NO — honest negative.**

The confounded γ1→γ5 sweep in §2 looks like a clean depression→potentiation step, but that
step is just the **encoded valence sign** (γ1,γ2 aversive; γ3-γ5 appetitive) — **not** a
magnitude gradient, so it is **not** a test of Stahl.

The **non-circular** test forces ONE valence (appetitive, +1) on **all** γ compartments, so the
per-compartment sign does not vary; any proximal→distal gradient must then come from the
magnitude machinery interacting with each compartment's REAL bouton distribution. Stahl
(summary-qualified): appetitive conditioning → potentiation proximal (γ1-γ3) grading to
**depression distal (γ5)**, ~linear.

Result (N=8; identical in the unsaturated N=1/2/3 regime):

| γ-axis | bouton median | mean Δg (uniform appetitive) |
|---|---:|---:|
| γ1 | 4 | +0.798 |
| γ2 | 2 | +0.578 |
| γ3 | 4 | +0.698 |
| γ4 | 8 | +0.887 |
| γ5 | 4 | +0.870 |

Linear slope proximal→distal **+0.045** (Stahl expects a *negative* slope); monotone-decreasing
= **False**. The pattern is **potentiation everywhere, non-monotone, and if anything slightly
INCREASING distally** — the opposite of Stahl. **The Stahl γ1→γ5 gradient does NOT emerge from
the real connectome without per-compartment refitting.** Root cause: the Shiu-630 KC→MBON
bouton-strength distribution is **non-monotonic along the γ axis** (median 4, 2, 4, 8, 4; γ4 is
the strongest, not γ5), and column-normalised KC drive further flattens cross-compartment
magnitude differences. The within-compartment strong-depress/weak-potentiate split (Davidson,
PL02/PL05) is reproduced, but it does **not** organise into Stahl's cross-compartment geometry.

## Honest bottom line

- **Appetitive compartment resolvable:** YES — Davidson's γ5 (MBON01, PAM) and better-resolved
  γ4/γ3; DAN identity (PAM vs PPL1) read from the real connectome agrees with the literature
  valence for all five compartments.
- **Opposite-sign appetitive↔aversive plasticity from ONE global rule:** YES **but ENCODED** via
  the receptor sign hook (not a prediction). The only non-circular positive is that a single
  global parameter set + the sign hook generalises across compartments with **no
  per-compartment refitting** and is robust to θ derivation.
- **Stahl proximal→distal gradient without refitting:** **NO (negative).** The connectome's
  non-monotonic bouton geometry does not reproduce Stahl's linear potentiation-proximal →
  depression-distal shape; reproducing it would require per-compartment retuning, which would
  itself be the negative (the machinery does not generalise to the *geometry*, only to the
  *sign*, and the sign is supplied).
- **Summary-qualifier:** carried throughout — Stahl/Handler/Davidson are plot-only/on-request;
  this is a summary-level qualitative comparison, not raw-trace-validated. e3 not_evaluable.

## §16 status report

1. **Experiment** — generalize the compartment/receptor sign hook beyond γ1pedc to appetitive
   (PAM) compartments; appetitive↔aversive reversal + Stahl γ1→γ5 gradient. 2. **Raw vs
   summary** — summary-qualified (Stahl/Handler/Davidson plot-only, audit 12b151c); structure
   is real connectome. 3. **Neurons/synapses** — MBON01/05/09/11/12 compartments of the
   FlyWire/Shiu-630 MB and their KC fan-in + PAM/PPL1 DAN innervation. 4. **Rule** —
   `magnitude_dependent` receptor-aware three-factor, reused read-only; ONE global param set.
   5. **↑/↓/unchanged** — appetitive compartments potentiate, aversive depress (ENCODED sign);
   within-compartment bidirectional split preserved. 6. **Predicts unseen** — a single global
   rule + sign hook generalises the SIGN across compartments without refit (predicted); the
   Stahl GEOMETRY does NOT (negative). 7. **Retention** — PL04/PL06. 8. **Necessary vs
   uncertain** — the receptor sign hook is necessary (PL05) and here is the *encoded* carrier of
   valence; the magnitude machinery reproduces the within-compartment split but not the
   cross-compartment gradient. 9. **Vs simpler** — the sign generalization is trivially a single
   flipped scalar; no elaborate per-compartment machinery is justified for it, and the extra
   machinery does NOT buy the Stahl geometry. 10. **Falsifier next** — raw (not plot-only) Stahl
   γ1→γ5 ACh-release ratios (Dryad doi:10.5061/dryad.dfn2z353h, currently inaccessible) or a
   compartment-resolved DopR1/DopR2 map, to test whether the real gradient is bouton-magnitude
   driven (as modelled) or set by a compartment-graded receptor/DA signal the model lacks.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL07/run_pl07.py
.venv/bin/python -m pytest tests/test_pl07.py -q
```
Runner: `experiments/EXP-PL07/run_pl07.py` · results: `experiments/EXP-PL07/results_pl07.json`
· tests: `tests/test_pl07.py`. Candidate rule + connectome reused **read-only** from
`projectv/circuits/`.
