# EXP-CL-METAPLAST — Does metaplasticity (self-regulating plasticity rate) beat the B4 homeostasis winner on continual learning? — VALID-BOUNDED (reviewed): a real but small replay=0-only edge over B4; NOT "metaplasticity beats homeostasis"

## Review outcome (independent adversarial, `METAPLAST_REVIEW.md`): VALID-BOUNDED (FRAGILE defensible)
- **Integrity ALL PASS:** kappa=0 ≡ B4 **bit-for-bit** (max|Δθ|=0 over 300 steps; kappa=2.0 genuinely differs), regime inherited from `near_mod` (not CL-tuned), capacity-matched (108,544 all arms), leakage-safe class-IL. Not an artifact.
- **Borderline CI resolved by a confirmatory doubling:** the as-run n=10 headline was **bootstrap-only** — the stricter Student-t CI INCLUDED 0 (t-p=0.075, Wilcoxon p=0.086 all failed). Reviewer ran **+seeds 5–9 → combined n=20: MP−B4 final-acc@r0 = +0.0092, Student-t CI [+0.0006,+0.0178] EXCLUDES 0, t-p=0.038, Wilcoxon p=0.044.** So NOT a small-sample fluke — it passes the stricter tests it originally failed. *Caveat: significance comes from POOLING; the fresh seeds alone did not independently separate.*
- **Multiple comparisons UNRESOLVED (why bounded, near-fragile):** the milestone family = 5 metrics × 2 budgets (~7 effective); only final_accuracy@r0 fires, and t-p=0.038 does **NOT** survive Holm/Bonferroni across the family (≈0.27–0.38); survives only if final_accuracy is treated as the single pre-specified primary endpoint (×2 budgets → ≈0.076, borderline). The n=10 counter-signal (METAPLAST WORSE on sample-efficiency@r0) **dissolved to neutral at n=20**.
- **Single-budget:** edge exists only at replay=0; ties B4 at replay=20.
- **Honest record:** a **bounded low-replay improvement over B4** (+0.009 final-acc@r0, replay=0 only), NOT "metaplasticity beats homeostasis." B4 alone already met owner-want-#1 over B0; this is a marginal add over B4 that doesn't survive conservative correction. Engineering-side, owner-deprioritized; preserved honestly, not promoted.

---
### (original preliminary writeup, superseded by the review outcome above)
# (preliminary) Does metaplasticity beat the B4 homeostasis winner on continual learning? — PENDING REVIEW

**Date:** 2026-11-22 · **Node:** .20 RTX 8000 · **Runner:** `benchmark/run_cl_metaplast.py` · **Result JSON:** `benchmark/result_cl_metaplast.json` (status COMPLETE) · **Finalized by director** from the detached-job JSON (the launching agent died on a rate limit; the setsid job survived + completed). **NOT PROMOTED — consequential positive under independent adversarial review.**

> **Engineering-utility benchmark ONLY; leakage-safe class-IL SHD.** Capacity-matched 3-arm B0/B4/METAPLAST (all 108,544 trainable params; METAPLAST = `kappa=0` → bit-for-bit B4, one-knob ablation). Pre-registered regime inherited from the B4 CL winner (`near_mod`) + FIXED metaplastic constants (not tuned on CL TEST). Decision rule: METAPLAST clears a metric only if paired-bootstrap CI excludes 0 beneficially vs BOTH {B0, B4}.

## Preliminary headline — METAPLAST marginally beats B4 at replay=0 (first mechanism to do so), but NOT at replay=20
| | replay=0 | replay=20 |
|---|---|---|
| final acc B0 / B4 / METAPLAST | 0.112 / 0.144 / **0.156** | 0.244 / 0.303 / **0.309** |
| METAPLAST − B4 | **+0.0116, CI [0.0012, 0.0227]** (excludes 0, **barely**) | +0.0060, CI [−0.020, +0.032] (**includes 0**) |
| METAPLAST − B0 | +0.0436, CI [0.029, 0.057] | +0.0649, CI [0.032, 0.098] |
| dominates BOTH {B0,B4}? | **YES (final_accuracy)** | no (ties B4) |
| efficiency (spike-rate / SynOps) | **cheapest: 0.107 / 174,790** (vs B4 0.117/192,048, B0 0.154/253,056) | — |

**At replay=0, METAPLAST dominates both B0 and B4 on final accuracy (CI-separated) and is the most efficient arm** — the first mechanism in this program to beat the B4 homeostasis CL winner. **At replay=20 it ties B4** (margin +0.006, not separated).

## ⚠️ Why PENDING (not promoted)
- **Borderline:** the replay=0 METAPLAST−B4 CI lower bound is **+0.0012** — barely excludes 0 (SHD class-IL is small/high-variance, n=5 seeds × 2 orderings = 10 points). A single-budget, small-margin positive.
- **Replay-dependent:** it holds only at replay=0, not replay=20 — so "beats B4 on CL" is not uniform.
- Consequential (first to beat the incumbent CL winner, owner's "explore other biologically-justified mechanisms") → **independent adversarial review** before promotion: verify the CI-separation is robust (not a 1-budget small-sample fluke), the kappa=0≡B4 ablation holds, no leakage, and characterize honestly.

## Bio-grounded vs speculative (owner requirement, from the build)
- GROUNDED (form): metaplasticity exists (Abraham & Bear 1996); BCM sliding threshold (BCM 1982); two-timescale homeostatic regulation (Turrigiano 2008, Zenke 2017).
- SPECULATIVE (engineering): the specific gain-gating form, |r_est−r*| trace, per-unit-threshold application, and all numeric constants. Do NOT claim biological transfer.

## Honest framing
Even if the replay=0 edge survives review, it is small and single-budget — "a bounded improvement over B4 at low replay," not a decisive CL advance. Preserve as bounded. (Owner-want-#1 net-outperformance over B0 was already met by B4 alone; the question here is whether metaplasticity adds over B4 — marginally, at replay=0 only.)
