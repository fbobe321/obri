# EXP-PL14 — Alternative structural→functional mappings: can decoupling contacts→Ca from contacts→w0 recover Stahl's gradient?

**Date:** 2026-11-14 · **PRD:** v2.2 Program E (P0) · **Milestone:** EXP-PL14 (modeling-assumption test) ·
**Evidence level:** `synthetic_validation`; **claim level:** `retrospective-summary-comparison` at best.
e3_biological = **not_evaluable**. **No human→fly transfer.** `torch.set_num_threads(1)`.

> **The assumption under test (BV01/PL13 root cause).** The FROZEN v2.1 rule derives TWO functional
> quantities from ONE raw EM contact count via `baseline_gain_weights`: the readout **weight**
> `w0 = col_normalise(contacts)` AND the presynaptic **Ca/plasticity-sign** scale
> `bouton = contacts/max` (→ `ca`, → `s = tanh((θ−ca)/width)`). BV01 (confirmed negative) and PL13
> (conflation diagnosis) localized this conflation as the reason the frozen appetitive
> proximal→distal gradient comes out **+0.035 / non-monotone** where Stahl 2022 requires a
> **negative, monotone-decreasing** gradient: the per-compartment contact medians are **non-monotone**
> along the γ axis (`[4,2,4,8,4]`, γ4 strongest), and the sign variable **is** that non-monotone count.
> EXP-PL14 asks: does any **alternative** structural→functional mapping **reduce** the mismatch
> **zero-shot**, and at what cost in assumptions?

## Immutability (§11.2) — the frozen baseline is untouched

PL14 writes **only new files** (`experiments/EXP-PL14/`, `tests/test_pl14.py`, this doc). It reuses
`plastic_synapse.py`, `unified_rule.py`, `baseline.py`, the EXP-BV01 scorer and EXP-PL07 compartment
builder **READ-ONLY**. Candidate **(a)** *is* the frozen `baseline_gain_weights` path; the runner
**asserts** it reproduces the committed BV01 gradient `[0.454, 0.321, 0.391, 0.531, 0.523]` / slope
**+0.03471** (and `assert_frozen()` passes), and `tests/test_bv01.py` still passes unchanged. **The
BV01 negative is preserved and its result is unchanged.**

## What is varied — and why the SIGN-SOURCE, not w0

Each candidate is a map `W_km → (w0, sign_source)` where `sign_source` is fed to the frozen rule in
the slot it fills with `bouton`. The frozen rule's Δg is **DA-instructed and post-independent**, and
`w0` enters the gradient **only** through the reachability mask (`w0>0`) — it does **not** scale Δg.
So the cross-compartment **gradient is governed by the sign-source** (the contacts→Ca half of the
conflation). We therefore keep `w0 = col_normalise(contacts)` anatomical in **every** candidate and
vary only the sign-source. (Pure readout-**weight** reweightings were already swept in **PL13 Probe
B**.) θ/width are re-derived from **each mapping's own pooled sign-source** by the frozen rule's own
median/IQR formula — the frozen principled derivation applied to each scale, **not a fit to Stahl**.

## Preregistration (decided before running; `no_fit_to_stahl = true`)

- **H0 (null, expected):** no contact-/connectivity-derived sign-source removes the mismatch
  zero-shot — every contact-derived sign inherits the non-monotone `[4,2,4,8,4]` anatomy, so the
  gradient stays non-monotone/non-negative; decoupling-only (uniform) merely **flattens** (slope≈0),
  which is still **not** a negative gradient.
- **H1 (capacity):** only a mapping that **decouples** the sign from contacts **and** supplies an
  **independent monotone axial** structure can **represent** the negative monotone gradient — at an
  added-DOF/assumption cost that is **NOT** biological validation.
- **Scoring (per candidate, zero-shot):** gradient = `mean_dg` along axis under **uniform appetitive
  (+1)** conditioning; `reduces_mismatch := slope_sign==−1 AND monotone_decreasing`;
  `representability := per-compartment Ca driver monotone-increasing AND strictly rising prox→distal`.

## The candidates (each evaluated SEPARATELY)

| # | mapping | sign-source | decoupled from w0? | added DOF |
|---|---|---|:--:|---|
| (a) | `contact_count` (FROZEN REF) | raw per-synapse contact (= w0 source) | no | 0 |
| (b) | `cell_type` | per-KC-cell-type mean contact | no | ~#KC types |
| (c) | `compartment` | per-compartment median contact (common scale) | no | 1 scalar/compartment (anatomical) |
| (d) | `normalized_anat` | compressed contacts (log1p / sqrt / per-target) | no | 0 |
| (e) | `decoupled_sign` | **independent axial field** (not contacts), ramp α | **yes** | 1 free axial-slope α (swept, NOT fit) |
| (f) | `fewer_dof_binary` | binary connectivity (present/absent) | yes | −1 (fewest) |

## Results (zero-shot; slope vs Stahl's required negative monotone)

| mapping | slope | monotone-dec? | Ca-driver strictly ↑ prox→distal? | reduces mismatch? | neg. gradient representable? |
|---|---:|:--:|:--:|:--:|:--:|
| **(a) contact_count (frozen)** | **+0.0347** | no | no | **no** | **no** |
| (b) cell_type | +0.0629 | no | no | no | no |
| (c) compartment | −0.0086 | **no** | no | no | no |
| (d) normalized · log1p | +0.0101 | no | no | no | no |
| (d) normalized · sqrt | +0.0160 | no | no | no | no |
| (d) normalized · per_target | +0.0373 | no | no | no | no |
| (f) fewer_dof_binary | +0.0063 (≈flat) | no | no (flat) | no | no |
| **(e) decoupled · α=+0.25** | **−0.0717** | **yes** | **yes** | **yes\*** | **yes** |
| (e) decoupled · α=+0.50 | −0.1234 | yes | yes | yes\* | yes |
| (e) decoupled · α=0 (uniform) | +0.0063 (≈flat) | no | no (flat) | no | no |
| (e) decoupled · α<0 | +0.018 … +0.038 | no | no | no | no |

\* *α is an added DOF and is **NOT** fit to Stahl; "reduces mismatch" here means the regime is
**representable**, not validated — see Honesty.*

**Headline:** **no** contact- or connectivity-derived sign-source removes the mismatch **zero-shot**
(H0 confirmed). Compressing the tail (d) or coarsening to cell-type (b) / compartment (c) **cannot**
flip a non-monotone anatomy into a monotone-decreasing gradient — the per-compartment Ca **driver**
follows the non-monotone `[4,2,4,8,4]`, so **no θ** makes it monotone. The fewest-assumption model
(f binary; e at α=0) is **flat**, not negative. **Only** the **decoupled** sign with an **independent
monotone axial ramp** (e, α>0) can **represent** Stahl's negative monotone gradient (H1).

## Honest interpretation (§7.1, §11.2) — read before crediting anything

- **Removing the mismatch is NOT biological support.** (e) recovers the negative gradient by
  **adding** an independent axial DOF, not by being biologically correct. It is a **hypothesis** that
  still needs the per-bouton datum to adjudicate. The α-sweep is a **capacity** demonstration;
  selecting α to match Stahl would be **calibration, explicitly not validation** — no α is selected.
- **(i) which mappings can even REPRESENT a negative gradient?** Only those whose per-compartment Ca
  **driver** is **strictly monotone-increasing** prox→distal — i.e. the decoupled axial model (e,
  α>0) (and its 1-scalar form). Contact-derived maps (a,b,c,d) inherit the non-monotone anatomy and
  **cannot** (for any θ); binary/uniform (f, α=0) are **flat**, not negative.
- **(ii) which with FEWER assumptions?** There is **no free lunch**: the fewest-DOF models (f binary;
  e α=0 uniform) are exactly the ones that **cannot** represent the negative gradient. The negative
  gradient **costs** the added independent axial assumption. The minimal sufficient model is **one
  scalar axial-slope DOF** (the 1-parameter form of e) — still an added, non-contact assumption.
- **(iii) what biological measurement adjudicates each?**
  - **a,b,c,d:** Davidson-style **per-bouton** measurement of whether the real release-sign scale
    **tracks EM contacts** (if release-sign ∝ contacts, the conflation is defensible; if not, it is
    refuted). a,b,c,d differ only in the **grain** at which release-sign is assumed to equal contacts.
  - **e:** whether an **independent axial** Ca/release-sign gradient exists that is **not** the
    contact count (e.g. a graded Ca_V2.1 / DA-receptor field along the axon) — a **paired,
    same-compartment, same-conditioning** measurement of (i) the presynaptic release/Ca magnitude
    that sets the LTD/LTP **sign** and (ii) the KC→MBON **efficacy/weight**.
  - **f:** refuted by **any** contact-magnitude dependence of the release-sign scale.

## Does the decoupled-sign mapping (e) recover the gradient, and at what cost? (the Davidson question)

**Yes — but only with an added independent axial structure, and only as a representable regime, not
a zero-shot prediction.** Decoupling **alone** (α=0, uniform) does **not** recover the gradient; it
flattens it. The negative gradient appears **only** when the decoupled sign is given a monotone axial
field (α>0), which is an **ADDED biological hypothesis** (an axial Ca_V2.1/DA-receptor gradient), at a
cost of **≥1 independent axial DOF**. This directly tells the fleet the **Davidson per-bouton request
is worth it**: it is the single datum that separates (a–d) "release-sign = contact count (conflated)"
from (e) "release-sign is an independent axial variable" — i.e. whether weight and sign-magnitude are
truly the **same** quantity. Until that datum lands, PL14 adjudicates nothing biological; it only maps
**what each hypothesis can represent and at what assumption cost**, with the negative preserved.

## Reproduce

```bash
.venv/bin/python experiments/EXP-PL14/run_pl14.py
.venv/bin/python -m pytest tests/test_pl14.py -q
```

Mappings: `experiments/EXP-PL14/mappings.py` · runner/scorer: `experiments/EXP-PL14/run_pl14.py` ·
results: `experiments/EXP-PL14/results_pl14.json` · tests: `tests/test_pl14.py`. Reused **READ-ONLY**:
`experiments/EXP-BV01/{run_bv01,stahl_target}.py`, `experiments/EXP-PL07/run_pl07.py`,
`experiments/EXP-PL09/unified_rule.py`, `projectv/circuits/{mushroom_body,plastic_synapse}.py`. No
frozen/other-agent file is edited; the BV01 baseline outcome is unchanged.
