# EXP-CL-B2-STP — STP-as-CL-memory isolation (Track C#4) — RESULT

**Date:** 2026-11-23 · **Node:** .21 GPU1 (detached, checkpointed, 80/80 sequences COMPLETE) · **Status:** ❌ **NEGATIVE-ARTIFACT — review complete [REVIEW.md], DEMOTED, not promoted.** The apparent short-sequence "memory niche" below is a **learning-deficit artifact**; see the VERDICT CORRECTION. Data on .21 FS (`~/obri_bench/benchmark/result_cl_b2_stp.json`), **not committed**.

## ⛔ VERDICT CORRECTION (post-review, director-verified from the raw R matrices)
The preliminary "short-horizon retention niche" is **FALSE — a definitional artifact of `forgetting = peak − final`.** On the forgettable tasks at nt3_r0, **both arms retain exactly 0.0000 final accuracy** (director-extracted: B0 mean_peak 0.7192→final 0.0000; B2 mean_peak 0.6645→final 0.0000). B2 "forgets less" **only** because it **peaked 0.0547 lower** (−0.0547 = exactly the peak gap); it retains nothing more. In **no** cell does B2 have higher absolute final accuracy on the forgettable tasks. Under Holm/BH multiple-comparison correction across the family of 8, **only nt3_r20:forgetting survives — and that is this same artifact.** The effect is also **ordering-specific** at nt3_r0 (ord0 −0.106 vs ord1 −0.003, ~30×). **Isolated B2 STP gives NO continual-learning retention benefit on leakage-safe SHD class-IL** (B2 at best harmless, sometimes harmful: nt5_r20 accuracy −0.033). Converges with owner-want-#1 NEGATIVE — no SNN mechanism raised the CL ceiling. The table below is retained as the raw audit trail; read it through this correction.

## Question
Does within-sequence **short-term plasticity (B2)** aid continual-learning retention (forgetting / backward-transfer) **independent of homeostasis**? B2 vs B0 across task-sequence lengths {3,5} × replay budgets {0,20}, 5 seeds × 2 orderings = **n=10 per cell**.

## Isolation & capacity (audited)
- **Capacity-matched by construction AND empirically:** B0 and B2 both **108,544 trainable params** (Identity-vs-STP seam adds zero params). ✓
- **STP isolated from homeostasis:** `homeostasis_installed=false` for both arms (homeostasis installed only for B4/B2B4). ✓
- Frozen B2 regime (from EXP-CL-B2B4's speaker-disjoint VAL selection, not re-tuned here): U=0.25, τ_rec=0.15, τ_fac=0.10 ("mixed"). Reuses the EXP-CL-B2B4 leakage-safe class-IL harness verbatim.

## Audited effect sizes (director-recomputed paired bootstrap, 10k resamples, seed 0 — matches the harness flags)
| cell | metric | mean Δ (B2−B0) | 95% CI | CI excl 0 | reading |
|---|---|---|---|---|---|
| nt3_r0 | forgetting | **−0.0547** | [−0.094, −0.016] | ✅ | B2 **reduces forgetting** |
| nt3_r0 | final_accuracy | +0.0062 | [−0.034, +0.048] | — | neutral |
| nt3_r20 | forgetting | **−0.0460** | [−0.070, −0.024] | ✅ | B2 **reduces forgetting** |
| nt3_r20 | final_accuracy | −0.0227 | [−0.047, +0.004] | — | neutral |
| nt5_r0 | final_accuracy | **+0.0230** | [+0.005, +0.040] | ✅ | B2 helps accuracy |
| nt5_r0 | forgetting | +0.0287 | [−0.020, +0.088] | — | neutral (worse-leaning) |
| nt5_r20 | final_accuracy | **−0.0331** | [−0.057, −0.010] | ❌ | B2 **HARMS accuracy** |
| nt5_r20 | forgetting | −0.0073 | [−0.036, +0.024] | — | neutral |

## Honest verdict — a bounded, niche, MIXED result
1. **Real short-sequence retention benefit.** At nt3 (3 tasks), B2 STP **reduces forgetting by ~0.05 (CI-excl-0, both replay budgets), accuracy-neutral** — a genuine memory-retention niche. This **exceeds the pre-registered "B2 neutral/hurts" prior** on the retention metric.
2. **Does NOT translate to a CL win.** The forgetting benefit does not become an accuracy benefit at short sequences (final-accuracy CI includes 0 at both nt3 cells), and it **does not extend to longer sequences** (nt5 forgetting neutral-to-worse).
3. **Accuracy effect at long sequences is inconsistent / sign-flips by replay:** nt5_r0 accuracy +0.023 (helps) vs nt5_r20 accuracy −0.033 (harms) — contradictory, likely a replay-interaction or noise, not a clean benefit; **the one clearly harmful cell is nt5_r20 accuracy.**
4. **Metric-linkage caveat:** `forgetting` and `backward_transfer` are exact negatives in this harness → the "4 beneficial (cell:metric)" headline is really **2 distinct short-sequence forgetting effects** (nt3_r0, nt3_r20), not 4 independent wins. `retention` is largely degenerate.
5. **Multiple comparisons:** ~8 effectively-independent (cell × {forgetting, accuracy}) tests → 3 beneficial + 1 harmful CI-excl-0; the two nt3 forgetting effects are the most robust (coherent direction, tight CIs). Not multiple-comparison-corrected across the family.

**Framing:** STP gives a bounded **within-short-horizon retention** benefit (consistent with STP being a short-timescale memory) that **washes out and can reverse on accuracy over longer task-sequences** — a mechanism-honest niche, **NOT** a continual-learning accuracy win. Converges with the broader Track B/C finding (no SNN mechanism raised the CL accuracy ceiling; owner-want-#1 NEGATIVE).

## Status
**PENDING independent adversarial review** before any promotion (consequential-positive discipline). Review foci: (a) is the nt3 forgetting reduction meaningful or an artifact of how forgetting is defined when per-task accuracy is low; (b) the forgetting/BWT double-count; (c) the nt5 accuracy sign-flip (real replay-interaction vs noise); (d) multiple-comparison robustness. Honest prior: the niche is real but minor; **not** to be promoted as a CL benefit.
