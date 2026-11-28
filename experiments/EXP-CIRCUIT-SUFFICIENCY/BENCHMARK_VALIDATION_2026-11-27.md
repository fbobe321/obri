> # ⛔ RETRACTED by independent review + null test (2026-11-27, same day)
> **The "VALIDATED" conclusion below is WRONG.** An independent adversarial review returned
> **NO-GO**, and a 3-seed null test confirms it: the functional-accuracy metric is
> **non-discriminative**, and the mismatched arm does **not** reconstruct per-circuit function.
>
> | seed | matched | **mismatched f=100** | wrong-circuit null | shuffled-phase null | mismatch beats null? |
> |---|---|---|---|---|---|
> | 0 | 1.000 | 0.637 | 0.835 | 0.887 | **NO** |
> | 1 | 0.956 | 0.681 | 0.772 | 0.832 | **NO** |
> | 2 | 1.000 | 0.740 | 0.824 | 0.911 | **NO** |
>
> A "wrong-circuit null" (score each oscillating GT circuit vs a *different* random real
> oscillator — zero shared parameters) scores **0.77–0.91**, ABOVE both the 0.50 floor AND the
> mismatched reconstruction (0.64–0.74). Root cause (review, verified in code): `score_functional`
> gives a **+0.20 osc freebie** for merely oscillating and a **cell-0 phase self-reference
> freebie** (phase_rel_cell0≡0 for cell 0 → always contributes 1.0), plus lenient period/duty —
> so any plausible oscillator scores ~0.7–0.9. The 0.50 "capacity floor" is meaningless.
> **Deeper finding:** the mismatched arm scores BELOW the null → the reduced-conductance model
> produces generic oscillation but NOT this circuit's specific period/phase/duty even with all
> g_chem revealed → it is **not capacity-adequate for per-circuit function**. A metric fix would
> not rescue this (the arm's null-corrected effect size is negative).
> **What STANDS:** the firewall (review: SOUND — structural, no θ*/TEST leak, no global-RNG path)
> and the matched ceiling (A=1.0 is a genuine inverse-crime recovery; true-vs-true=1.0).
> **Consequence:** H3 ("does smart selection survive model mismatch?") is NOT answerable with this
> synthetic CPG harness as scored. NO pilot launched. Escalated to owner. Scripts: `_null_check.py`.
> The analysis below is kept for history (its gate-numbers are real but the floor is invalid).

# EXP-CIRCUIT-SUFFICIENCY (F2) — mismatch-benchmark VALIDATION (2026-11-27)  [RETRACTED — see banner]

**SYNTHETIC — not biological.** Supersedes the leakage/inexpressibility verdicts in
`MINI_PILOT_V2_RESULT.md` (both were artifacts of a broken partial-data run; see below).
This is the owner-requested bounded redesign: *fix the leakage concerns, establish a valid
model-mismatch benchmark, verify, then independently review before any GPU pilot.*

## What the owner asked to verify (three gates) — ALL PASS, replicated ×3 seeds

Valid cfg = default `FitConfig` (n_fit_steps=10, T_fit=400, **T_score=2500**), 16 circuits/seed,
A scored **over OSCILLATING GT circuits only** (the capacity-floor metric; a both-silent
trivial match is excluded). Scripts: `_bench_f2.py` (gates), `_osc_probe.py` (osc calibration),
`_verify_f2.py` (leak/est_in bit-check). Fully deterministic (fixed generators).

| seed | gt_test_osc | **matched** S1 f=100 A(oscGT) | **clean mismatched** S1 f=100 A(oscGT) | floor 0.50 |
|---|---|---|---|---|
| 0 | 14/16 | 1.000 | 0.637 | PASS |
| 1 |  9/16 | 0.956 | 0.681 | PASS |
| 2 | 14/16 | 1.000 | 0.740 | PASS |

1. **Matched f=100 ≈ 1.0** (inverse-crime UPPER BOUND): the reconstruction genuinely recovers
   the rhythm on oscillating GT, not via silent-matching. ✓
2. **No state-leakage.** mismatched **S0 f=0 and S4 f=0 produce BIT-IDENTICAL `est_in`**
   (`max|diff| = 0.00e+00`) and S4's 7 finite-difference selection sims leave priors / θ* /
   g_chem checksums unchanged. The firewall selection path does not mutate shared state, and
   `reconstruct()` uses only fixed per-call generators (sim_cpg `seed+12345`, rc `seed+31`) with
   deterministic Adam — so the two paths are mathematically forced to be identical, and are. ✓
3. **Clean mismatch reaches the floor.** `S1` (random, NO probing) f=100 gives A(oscGT) =
   0.64–0.74 ≥ T_FLOOR 0.50 across all three seeds. The reduced-conductance model is
   **capacity-ADEQUATE** → H3 is interpretable (advantage-collapse, if any, would be real, not
   an expressiveness confound). ✓

## Correcting the inherited "FINAL diagnosis" (it was wrong)

`MINI_PILOT_V2_RESULT.md` concluded (a) a selection→fit **state-leakage bug** (mismatched
S0 f0 = 0.08 vs S4 f0 = 0.66) and (b) the clean mismatch model **fails capacity** (S1 f100 =
0.08). **Both are refuted here.** Root cause of the earlier numbers: that diagnosis was read
off a run that (i) was interrupted at 22/24 cells when a runaway agent was stopped, mixing
circuit subsets, and (ii) used too-short scoring so almost no GT circuit registered as
oscillating (`gt_test_osc≈0`), collapsing A onto the trivial both-silent branch. With a valid
T_score and complete deterministic cells, the "leak" and the "inexpressibility" both vanish.
Methodological lesson (4th time in this experiment's history): **do not read a verdict off a
single interrupted run** — replicate on independent seeds with a validated scoring window.

## Oscillation calibration (why T_score matters)

`_osc_probe.py`: median network burst period ≈ 350–560 ms, so valid oscillation detection
needs ≥ ~4 cycles. test_osc at T=1500 is marginal (0.19–0.69); at **T=2500 it is 0.56–0.88**.
The pilot/sweep must therefore use T_score ≥ 2500 (PILOT_CFG already does, T_score=3000).

## Status / next (owner gate)

- Gates 1–3 PASS (replicated). The mismatch benchmark is **valid and ready for H3**.
- **NOT yet measured:** the H3 result itself — does smart selection (S4/S5/S6) beat random (S1)
  at *intermediate* budgets **under mismatch**? Only the f=100 endpoints are measured here.
- **Next per owner directive:** (4) INDEPENDENT review of this benchmark + firewall + scoring,
  then (5) the small GPU pilot (sufficiency curve f∈{0,20,40,60,80,100} × {S0,S1,S4} under
  mismatch, multi-seed) **only if review clears**, then (6) the 200–400 GPU-h sweep decision.
- No ORKB promotion (synthetic, methodological). No sweep launched.
