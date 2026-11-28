# EXP-WORM-H1 — τ-swept Confirmatory Power-Sim: RESULT + GATE VERDICT

**Date:** 2026-11-25 · **Step:** first gated BUILD step (self-gating abort) · **Resource:** CPU-only, ~33 s.
**Code:** `experiments/EXP-WORM-H1/power_sim.py` · **Result data:** `POWER_SIM_RESULT.json` (gitignored).
**Pre-registration:** `DESIGN.md` **v2-frozen** (commit with the 3 pre-freeze NEW-MINOR fixes) · cleared by
`DESIGN_REVIEW_v2.md` (**CLEAR-TO-BUILD**, PROCEED to the power-sim).

---

## VERDICT: **GO-TO-FREEZE**

`MDE(τ_max) = 0.0179 < δ_equiv = 0.0225` on the primary own-vs-null **advantage**, animal-clustered over the real
qualifying coverage (**N_c = 61**). The powerability gate — the one open question independent verification left — is
**cleared**. The design-stage band (§4) genuinely bound (pass at τ≈0.05, fail at τ≈0.10); the **empirically-estimated**
τ lands far below the knee, so the honest result is a pass with margin, not a tuned one.

| Quantity | Value | Source |
|---|---|---|
| **τ̂** (bias-corrected train-only own−N1 advantage heterogeneity) | **0.0000** | train-fold, leakage-safe |
| raw between-animal SD of the train advantage | 0.0570 | — |
| mean within-animal sampling SD (the bias subtracted) | 0.0616 | — |
| **τ_max** (bootstrap upper-90% bound of τ̂) | **0.0184** | the gate anchor (hardened, upper-τ) |
| empirical predictor similarity ρ_pp (twin vs N1) | 0.173 | leakage-safe (predictor geometry only) |
| **s_a** (within-animal sampling SE of a per-animal advantage) | **0.0465** | synthetic two-level-noise sim, headline |
| s_a (conservative, independent predictors ρ_pp=0) | 0.0477 | sim |
| s_a (optimistic, ρ_pp=0.60) | 0.0397 | sim |
| σ_between(τ_max) = √(τ_max² + s_a²) | 0.0501 | — |
| **MDE(τ_max)** = 2.80·σ_between/√N_c (headline) | **0.0179** | **< δ_equiv** ✓ |
| MDE(τ_max) (conservative s_a) | 0.0183 | **< δ_equiv** ✓ |
| **δ_equiv** | **0.0225** | SNSR-01 first-hop +0.0225 (frozen) |

**Branch fired:** `GATE: MDE(τ_max) < δ_equiv` → **GO-TO-FREEZE** (headline **and** conservative s_a both pass).

---

## MDE(τ) sweep (headline s_a = 0.0465, N_c = 61)

| τ | σ_between = √(τ²+s_a²) | MDE = 0.3585·σ_between | < δ_equiv (0.0225)? |
|---|---|---|---|
| 0.0000 | 0.0465 | 0.0167 | **pass** |
| 0.0100 | 0.0476 | 0.0171 | **pass** |
| **0.0184 (τ_max)** | **0.0500** | **0.0179** | **PASS (gate)** |
| 0.0300 | 0.0554 | 0.0198 | pass |
| 0.0400 | 0.0614 | 0.0220 | pass |
| **0.0421 (fail threshold)** | 0.0628 | 0.0225 | knee |
| 0.0500 | 0.0683 | 0.0245 | fail |
| 0.1000 | 0.1103 | 0.0395 | fail |
| 0.1200 | 0.1287 | 0.0461 | fail |

**The gate genuinely binds.** It would flip to NO-GO if the true advantage-heterogeneity exceeded **τ ≈ 0.042**; the
empirically-estimated **τ_max = 0.0184** sits a factor **2.3×** below that failure threshold. This is the hardened,
upper-τ abort the v2 review required — not a self-fulfilling pass.

## N_c sensitivity (GATE A may shrink N_c below 61)

| N_c | MDE(τ_max) | pass |
|---|---|---|
| 61 | 0.0179 | ✓ |
| 55 | 0.0189 | ✓ |
| 50 | 0.0198 | ✓ |
| 45 | 0.0209 | ✓ |
| 40 | 0.0222 | ✓ |

The gate holds until GATE A would have to exclude **more than ~21 of the 61 animals** (N_c < 40). Given the pre-registered
per-animal trainability filter (§3), a drop that large is the INCONCLUSIVE-(training-limited) regime, not a GO; the
power-sim shows the GO is robust across the plausible qualifying-N_c range.

---

## What was computed (and what was NOT — leakage safety)

- **Coverage (read-only `trials.npz`):** reproduces the pre-registered grain exactly — **61 qualifying animals, 1,165
  within-animal held-out instances, responders/instance median 60** (median ~56 Cook-scored), median 18 instances/animal.
- **Noise calibration (read-only):** within-cell single-trial SD **σ_w median 0.0566 / mean 0.0889** (matches
  B1_FEASIBILITY_STUDY 0.057/0.089); **81.4%** of conditions single-trial; intra single-trial reliability pinned at the
  measured **ρ = 0.61**; signed-space readout σ_e calibrated from ρ to the empirical signal-magnitude pool.
- **τ̂ — leakage-safe, TRAIN-ONLY:** per-animal **own-train-skill** (3-scalar twin: α, w_gj, sign-threshold, grid-fit on
  that animal's own stims) **minus N1-null-train-skill** (generic-Cook-anatomy feature → amplitude regression), per-stim
  amp-Spearman; between-animal SD, **bias-corrected** by subtracting the within-animal per-stim sampling variance;
  **τ_max = bootstrap upper-90%**. The null is the **generic-anatomy N1**, never a foreign animal; no held-out responses
  are scored. (DESIGN §4 route 1.)
- **s_a — synthetic noise sim:** per-instance paired-difference SD of (skill_own − skill_null) under the measured
  two-level noise (ρ=0.61) on the **real per-animal responder-set sizes**, at H0 (own and null equal skill), swept over a
  skill grid and the empirical ρ_pp; s_a = σ_pair/√(n_instances) pooled across animals. Pure synthetic noise — **no real
  held-out response value is ever scored.** Headline and conservative (independent-predictor) s_a agree to within 3%, so
  the GO does not rest on the predictor-correlation assumption.
- **NOT computed / NOT peeked:** the real decisive **Δ_mm** (own-vs-mismatched-ANIMAL advantage on held-out responses) —
  the post-freeze run-once. No own-vs-foreign (N2) held-out contrast was evaluated anywhere. `leakage_safe.computed_real_delta_mm = false`.

## Honest caveats (carried to freeze)

1. **Train-proxy for τ.** τ̂ is the TRAIN-fold own-vs-**N1** advantage heterogeneity, a leakage-safe proxy for the
   held-out own-vs-**foreign** advantage heterogeneity that τ ultimately bounds; the two need not be identical. The gate
   hedges exactly as pre-registered by using the **upper-90%** bound (τ_max), and the 2.3× margin to the failure
   threshold absorbs a substantial proxy gap. This is the accepted residual the v2 review flagged (MAJOR-2 residual).
2. **s_a is realistic-to-conservative.** The empirical twin↔N1 predictor similarity is low (ρ_pp = 0.17), so the paired
   per-instance cancellation is weak and σ_pair ≈ 0.18–0.19 — i.e. s_a (≈0.047) is **larger** than the DESIGN §4
   illustrative band (0.018–0.030, which assumed strong cancellation). The gate passes anyway because τ is tiny; the
   result is therefore **not** riding an optimistic noise assumption.
3. **δ_equiv commensurability.** δ_equiv = +0.0225 is SNSR-01's across-animal skill difference, applied here to a
   within-animal **paired** advantage (lower variance → conservative on detection). MDE, τ and δ_equiv are all expressed
   in the same within-animal paired amp-Spearman-advantage units. The frozen run-once should still report whether
   δ_equiv needs re-expression in paired units (DESIGN §4 / MINOR-2), but nothing here depends on it.
4. **Still bounded by the honest ceilings of §7** (generic connectome; single-trial ρ≈0.61; calcium≠spikes; S2 held
   fixed). A GO here means the experiment is **powered**, not that the biology is positive.

---

## Path

GATE cleared → **H1 is ready for FREEZE → run-once** (the actual held-out own-vs-foreign experiment), **pending director
authorization**. This power-sim launched no decisive run, committed no data, and did not compute Δ_mm.

*Reproduce: `python3 experiments/EXP-WORM-H1/power_sim.py` (seed 20261125; CPU-only; read-only on
`experiments/EXP-CELEGANS01/cache/trials.npz` and the frozen generic Cook connectome in `frozen_twin.pkl`).*
