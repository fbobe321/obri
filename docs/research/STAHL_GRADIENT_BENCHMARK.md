# OBRI-RC-STAHL-GRADIENT — a reproduce-the-negative benchmark (the confirmed BV01 model failure)

**Date:** 2026-11-14 · **PRD:** v2.2 Track E / §9.2 Challenge 5 · **Tier:** 5 (biological) ·
**Task version:** `task-stahl-gradient-0.1.0` · **Evidence:** `held_out_biological_prediction
(SUMMARY-LEVEL)`; e3_biological = **not_evaluable**.

> A public, scored OBRI-RC task whose headline result is a **REAL MODEL FAILURE**, honestly
> reproduced. The **FROZEN OBRI unified plasticity rule FAILS** to reproduce Stahl et al. 2022's
> appetitive γ1→γ5 ACh-release gradient zero-shot — slope **+0.0347** (positive, non-monotone)
> where Stahl requires a **negative, monotone-decreasing** gradient. **That failure is the
> reproducible target of the challenge. It is NOT turned into a pass.** This is OBRI's
> integrity-first identity made into a benchmark.

## Why this task exists

BV01 (`docs/research/BV01_STAHL_VALIDATION.md`) established, and an independent adversarial review
(`docs/research/BV01_REVIEW.md`) **CONFIRMED**, that the frozen rule genuinely fails Stahl's
gradient zero-shot at summary level: slope **+0.0347**, non-monotone, bootstrap over 12 odor draws
**P(slope<0)=0.00**; reproduces byte-for-byte; corroborated by PL07's independent code path. The
root cause (BV01/PL13) is the **contacts→w0 ≡ contacts→Ca conflation**: `baseline_gain_weights`
derives BOTH the readout weight `w0 = col_normalise(contacts)` AND the plasticity-sign Ca scale
`bouton = contacts/max` from the SAME raw EM contact count, so the sign variable inherits the
**non-monotone** Shiu-630 bouton medians `[4,2,4,8,4]` (γ4 strongest) and the gradient cannot come
out negative-monotone for any θ.

`OBRI-RC-STAHL-GRADIENT` packages that validated negative as a **reproducible, versioned, scored**
challenge so that "reproduces a biological finding" can never be sold without the honest
counterpart: here the OBRI reference **stays broken**, and the scorecard says so plainly.

## The task

Predict the Stahl **appetitive** per-compartment ACh-release plasticity gradient across the MB γ
lobe (γ1 proximal → γ5 distal). A candidate submits a length-5 gradient vector aligned to
`axis_pos = [1,2,3,4,5]`. The target is **SUMMARY-LEVEL** (the Stahl Dryad deposit
`doi:10.5061/dryad.dfn2z353h` is verified **NON-PUBLIC**), so every claim carries the
summary-qualifier; the **sign pattern / geometry** is load-bearing, magnitudes carry wide
uncertainty.

## Scoring — three levels, never collapsed

| level | what it measures | the frozen OBRI rule |
|---|---|---|
| **E1 Output** | the scored quantity: gradient **slope sign + monotonicity** vs the Stahl target (negative, monotone-decreasing). `reproduces ⇔ slope_sign==−1 AND monotone_decreasing`. | **FAILS** — slope **+0.0347**, positive/non-monotone; P(slope<0)=0.00 (BV01 bootstrap). |
| **E2 Functional** | held-out **aversive** conditioning (a novel valence, not used to derive the rule): the localized **γ2–γ3** sign reversal. | **FAILS** — a **global** sign flip, not a localized mid-axis reversal (BV01 Q4, reproduced). |
| **E3 Mechanistic** | — | **`not_evaluable`** — summary-level target; no biological mechanism recovered; the appetitive↔aversive **sign is an ENCODED input**, not a recovered mechanism. Not scored 0. |

**Reference baselines (E1):** `null` (flat gradient, the floor); the **FROZEN OBRI rule** (FAILS —
the reproducible negative, reproducing BV01 exactly); and the **PL14 decoupled-sign** map.

## The PL14 contrast — capacity, NOT biological support

`docs/research/PL14_STRUCTURAL_FUNCTIONAL.md` showed that decoupling contacts→Ca from contacts→w0
and adding an **independent axial ramp** (slope α) **can represent** the negative monotone gradient:
at **α=+0.25** the gradient is `[0.541, 0.514, 0.458, 0.389, 0.245]`, slope **−0.0717**,
monotone-decreasing. The benchmark carries this as a **labeled contrast**: `slope_sign==−1 AND
monotone_decreasing` → it "represents" the gradient, **but**:

- `capacity_not_biological_support = true`, `credited_as_validation = false`;
- α is a **free added DOF**, **NOT fit** to Stahl (PL14 swept it; no α is selected);
- per PL14 §7.1, representing the gradient this way is a **hypothesis** that still needs the
  Davidson per-bouton datum to adjudicate — it is **not** biological validation.

So "representable" can never be mis-sold as a biological pass.

## Integrity

- **Immutability (PRD §11.2).** The frozen baseline is **immutable** and reused **READ-ONLY**. The
  reference gradient/slope are carried **verbatim** from the committed
  `experiments/EXP-BV01/results_bv01.json`. The runner recomputes the frozen path **LIVE** and
  asserts `slope == +0.03471` and the gradient matches BV01 exactly; the test asserts this module's
  constants equal the committed BV01 JSON. **BV01's outcome does not change**; no frozen-rule /
  BV01 / PL14 file is edited.
- **Leakage (zero-shot, no fitting).** The published **qualitative** target (negative,
  monotone-decreasing) legitimately *is* the scoring rule and is stated publicly, but the
  **encoded per-compartment target vector** (the digitized answer) is **never** handed to the
  candidate, and **no reference baseline is fit to Stahl** (frozen params frozen — `assert_frozen`;
  PL14 α swept, not selected). Verified by `leakage_check`.
- **Version manifest** ships (`task-stahl-gradient-0.1.0` + `obri_rc.VERSION` + dataset version),
  emitted by the runner alongside the machine-readable scorecard.

## Honest scope

This is a **MODEL-FAILURE challenge**. The headline is the **reproducible negative**, not a pass.
Summary-qualified (Stahl Dryad NON-PUBLIC); summary ≠ raw biological reconstruction; **no human→fly
transfer**. The frozen OBRI rule reproduces the independently-confirmed BV01 negative exactly, and
the benchmark keeps it that way.

## Files & reproduce

```bash
.venv/bin/python experiments/EXP-BM-STAHL-GRADIENT/run_stahl_gradient.py   # live BV01-reproduction bridge + scorecard/manifest
.venv/bin/python -m pytest tests/test_obri_rc_stahl_gradient.py -q
```

- Task: `obri_rc/tasks_stahl_gradient.py` (`StahlGradientTask`, tier 5; reference Reconstructors:
  `NullGradientReconstructor`, `FrozenOBRIReconstructor`, `PL14DecoupledReconstructor`).
- Runner + outputs: `experiments/EXP-BM-STAHL-GRADIENT/{run_stahl_gradient.py,
  scorecard_stahl_gradient.json, version_manifest.json}`.
- Tests: `tests/test_obri_rc_stahl_gradient.py`.
- Reused **READ-ONLY** (no edits): `experiments/EXP-BV01/{run_bv01, stahl_target,
  stahl_summary_target, results_bv01}`, `experiments/EXP-PL14/{run_pl14, mappings}`,
  `experiments/EXP-PL07/run_pl07`, `experiments/EXP-PL09/unified_rule`,
  `projectv/circuits/{mushroom_body, plastic_synapse}`.
