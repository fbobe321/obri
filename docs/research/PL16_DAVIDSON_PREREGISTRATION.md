# EXP-PL16 — PREREGISTRATION: the per-bouton prediction that adjudicates the contacts→weight ≡ contacts→sign conflation (Davidson 2023)

**Date:** 2026-11-14 · **PRD:** v2.2 supplemental P0 · **Track:** B · **Milestone:** EXP-PL16
(discriminating, preregistered biological prediction) · **Evidence level:**
`synthetic_validation` — the prediction is a **modeling** claim; the biological test **awaits the
paired per-bouton datum**. e3_biological = **not_evaluable**. **No human→fly transfer.**
`torch.set_num_threads(1)`.

> **What this is.** A **preregistration**, committed **before any Davidson data**, of the exact,
> quantitative, falsifiable prediction that the two competing hypotheses (PL13's frozen
> *conflation* vs PL14's *decoupling*) make for **Davidson 2023's paired per-bouton measurement**
> (γ5/β′2, N≈263 paired boutons; strong-depress/weak-potentiate; Ca ≠ ACh-release). It fixes the
> **discriminating statistic**, the **decision rule**, and the **data request** so that if the
> Davidson/Hige data arrive it is a **clean, pre-committed adjudication** — **not** a post-hoc fit
> to published summaries. **This file does NOT fit the model to Davidson.**

## Why this datum is the adjudicator (PL13 + PL14)

- **PL13** localized the valence-readout failure: the raw EM contact count sets **BOTH** the
  readout/synaptic **weight** `w0 = col_normalise(contacts)` **AND** the plasticity-sign-setting Ca
  magnitude `bouton = contacts/max` (`s = tanh((θ−ca)/width)`). The two are **CONFLATED** — the
  readout-dominant (strong) boutons are exactly the ones whose sign is magnitude-set, and
  anticorrelated with the valence-correct weak bulk.
- **PL14** showed that **no** contact-/connectivity-derived sign-source removes the Stahl gradient
  mismatch zero-shot; **only** a **decoupled** sign with an **independent monotone axial field**
  (candidate *e*, α>0) can even **represent** Stahl's negative gradient — a **capacity** result, at
  an added-DOF cost, **not** biological support.
- Both agree on the **single datum that separates them**: Davidson's **paired, same-bouton**
  measurement of (i) the presynaptic release/Ca magnitude that sets the LTD/LTP **sign** and (ii)
  the KC→MBON **efficacy/weight**. Is the sign-magnitude the **same** contact-derived quantity as
  the weight (conflation), or does it carry **independent axial structure** (decoupling)?

## The two hypotheses, as generative models of the per-bouton (w, s) joint

Each real bouton *i* has a raw EM contact count `c_i` and an axial/compartment position
`a_i ∈ {1..5}` (proximal γ1 → distal γ5). The **weight** is `w_i = u_i = c_i/max(c)` (the frozen
contact-derived efficacy proxy; Spearman statistics make the monotone transform immaterial). The
sign-setting Ca **magnitude** `b_i` drives the sign **exactly as the frozen rule does**:
`ca_i = ca_gain·τ_ca·ca_ref·b_i`, `s_i = tanh((θ − ca_i)/width)` (θ, width from the pooled `ca` by
the **frozen** median/IQR formula — read-only, **not** fit). `s<0` = depress (strong), `s>0` =
potentiate (weak) — Davidson's signature.

| | **H_conflate** (frozen; PL13) | **H_decouple** (PL14 candidate *e*) |
|---|---|---|
| generative | `b = u·exp(ε)` | `b = u·exp(α·(a−3) + field + ε)` |
| claim | sign-magnitude **IS** the weight (one contact quantity) + unstructured noise | sign-magnitude has an **INDEPENDENT axial component** (graded Ca_V2.1/DA-receptor field) **beyond** the weight |
| (w, s) joint | **collapses onto one deterministic monotone curve**; **no residual structure once w is controlled** | **residual, axially-modulated structure** after controlling for w |
| α reference | α = 0 | α = +0.25 = PL14's **Stahl-representing** value (capacity reference, **not** fit to Davidson) |

The ACh **release** readout is `r = u·exp(ε′)` under **both** (contact-driven, **no** axial term),
for the Ca≠release test below.

## PREREGISTERED discriminating statistic + decision rule (committed BEFORE data)

- **Primary — partial Spearman correlation** `ρ = corr(sign s, axis a | weight w)`, pooled across
  boutons (controlling the weight within bouton).
  - **H_conflate predicts ρ = 0** (no residual axial structure once w is controlled).
  - **H_decouple predicts ρ ≠ 0**, **negative** for α>0 (distal boutons depress more at fixed
    weight).
  - **DECISION:** on Davidson's **N≈263** paired boutons, **reject conflation (favor decoupling)
    iff |ρ̂| > τ**, where **τ = the two-sided 0.05 upper quantile of the H_conflate null sampling
    distribution of ρ at N** (simulated here: τ ≈ **0.14**, null SD ≈ **0.061**). If `|ρ̂| ≤ τ` →
    consistent with the **frozen conflation** (sign *is* the weight) and decoupling with effect
    above the minimal-detectable size is rejected.
- **Secondary — shape of sign-vs-w:** `R²` of a monotone (rank-linear) fit of sign on weight.
  **H_conflate: R² ≈ 1** (tight deterministic curve); **H_decouple: R² < 1** with the residual
  tracking the axis.
- **Tertiary — Ca ≠ ACh-release:** rank corr of the sign-setting Ca magnitude `b` with ACh release
  `r`. **H_conflate: HIGH** (both track contacts); **H_decouple: LOWER** (Ca carries an axial
  component release lacks → they **diverge**). Davidson's **already-published** qualitative Ca≠ACh
  divergence is **consistent with H_decouple** but is **NOT credited** as confirmation (summary-
  crediting trap); the quantitative **per-bouton rank corr on the paired data** is the clean test.

**Falsifiability.** H_conflate is falsified by `|ρ̂| > τ`; H_decouple is falsified by ρ̂ inside the
conflate null band. The adjudication does **not** depend on α's value — only on whether the
measured partial ρ is distinguishable from 0.

## Simulated separation on the REAL connectome bouton population

Pooled **N = 14,767** real KC→MBON boutons across γ1pedc…γ5 (per-compartment contact medians
`[4,2,4,8,4]` — the non-monotone anatomy), real (w, a); only the sign generation is
hypothesis-dependent. Full-population statistic:

| statistic | **H_conflate** | **H_decouple** (α=0.25) | separates? |
|---|---:|---:|:--:|
| **partial ρ(sign, axis \| weight)** | **−0.030** | **−0.694** | **yes** |
| monotone sign-vs-weight R² | 0.942 | 0.758 | yes |
| Ca-vs-release rank corr | +0.955 | +0.859 | yes |
| *raw* (non-partial) sign-weight corr | −0.971 | −0.871 | — (both strongly negative) |

The **raw** sign-weight correlation is strongly negative under **both** (strong→depress) — it does
**not** separate them. The **partial** correlation on axis is what adjudicates: ≈0 under conflation,
strongly negative under decoupling.

## Power analysis — is Davidson's N≈263 adequate? (honest)

Subsampling N boutons (B = 3000) under each hypothesis; τ = two-sided 0.05 upper quantile of the
conflate null; power = P(|ρ̂_decouple| > τ).

- **At the PL14/Stahl reference** (α=0.25, realistic per-bouton axial-field heterogeneity
  σ_axial=1.0): partial ρ ≈ **−0.68**, **power = 1.00** at N=263 → **ADEQUATE**.
- **Resolution floor (honest MDE).** The closed-form minimal detectable partial |ρ| at N=263 /
  80% power is **tanh((1.96+0.84)/√(263−3)) = 0.172** (= 2.80 × null SD 0.061, Fisher-z, df=N−3).
  The simulated power curve crosses 0.8 right at this floor:

  | axial-field scatter σ_axial | realized |ρ| | power @ N=263 |
  |---:|---:|---:|
  | 0.0 (coherent shift) | 0.82 | 1.000 |
  | 1.0 | 0.68 | 1.000 |
  | 2.0 | 0.50 | 1.000 |
  | 4.0 | 0.29 | 0.994 |
  | **8.0** | **0.16** | **0.623** |
  | 16.0 | 0.07 | 0.132 |
  | 32.0 | 0.04 | 0.050 (= α, null) |

- **Verdict:** **N≈263 is adequate** for **any** axial effect producing a partial **|ρ| ≳ 0.17**.
  The reference decoupling effect (|ρ| ≈ 0.5–0.8) is **far above** this floor, so Davidson's N
  **amply resolves** the biologically-relevant regime. The **only** regime N≈263 cannot resolve is
  a **very weak / heavily-scattered** axial field (|ρ| below ~0.17 — an axial component that
  explains almost no weight-independent sign variance); that would need a larger N or finer axial
  sampling. (The 222 odor-only boutons provide an independent control at the same resolution.)

## The EXACT per-bouton data request (feeds the Davidson/Hige correspondence)

One row **per γ5/β′2 KC presynaptic bouton**, N≈263 paired (N=10 flies) + 222 odor-only control:

| column | content | role |
|---|---|---|
| `bouton_id` | unique per-bouton id | key |
| `fly_id` | animal id | per-animal clustering / mixed-effects |
| `compartment` | γ1pedc…γ5 / β′2 | **axial position a** |
| `axial_coordinate` | distance along γ axis (if finer than compartment) | strengthens the axial-field test (optional) |
| `kc_mbon_weight` | per-bouton KC→MBON efficacy: EM contacts **or** EPSC amp **or** baseline response amp | **weight w** (control) |
| `ca_sign_magnitude` | initial (pre-pairing) presynaptic Ca response magnitude that sets the LTD/LTP sign | **sign driver** |
| `plasticity_sign` | post-pairing per-bouton change: sign (+pot/−dep) and magnitude (paired vs odor-only) | **measured s** |
| `ach_release_change` | presynaptic ACh3.0 release change at the **same** bouton | **Ca≠release** test |
| `dan_condition` | PAM (VT-006202) vs PPL1 (VT-45661); paired / odor-only / reversal | condition |

**Why paired:** the discriminating statistic is a **partial** correlation across (weight, sign,
axis) **at the same bouton**; unpaired marginals cannot control weight within bouton and so cannot
adjudicate. **Minimum viable:** the three columns `{compartment, kc_mbon_weight, plasticity_sign}`
on ≥263 paired boutons compute the **primary** statistic; `ca_sign_magnitude` and
`ach_release_change` add the secondary (shape) and tertiary (Ca≠release) tests.

## Honesty / strictness

- **Preregistration, not fitting.** The statistic, decision rule and predictions are committed here
  **before** any Davidson data; **no** Davidson summary is fit. Davidson's published Ca≠ACh
  divergence is **not** counted as confirmation.
- **Frozen baseline untouched.** `plastic_synapse.py` / `unified_rule.py` / `baseline.py` /
  EXP-BV01 / EXP-PL13 / EXP-PL14 are reused **READ-ONLY**; the PL14 frozen conflated map
  (`map_contact_count`) reproduces `baseline_gain_weights` (asserted in code and tests).
- **α is not fit.** The reference α=0.25 is PL14's Stahl-representing **capacity** value; the
  adjudication does not depend on it.
- **Synthetic validation.** The separation + power are **modeling** claims about what the datum
  would show under each hypothesis; the **biological adjudication awaits the paired per-bouton
  data**. e3_biological = not_evaluable; no human→fly transfer.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL16/run_pl16.py        # ~12 s, CPU, torch.set_num_threads(1)
.venv/bin/python -m pytest tests/test_pl16.py -q
```

Runner/sim/power: `experiments/EXP-PL16/run_pl16.py` · results:
`experiments/EXP-PL16/results_pl16.json` · tests: `tests/test_pl16.py`. Reused **READ-ONLY**:
`experiments/EXP-PL07/run_pl07.py` (real bouton extraction), `experiments/EXP-PL14/mappings.py`
(the frozen conflated map), `projectv/circuits/{mushroom_body,plastic_synapse}.py`. No
frozen/other-agent file is edited.
