# EXP-CL-B2B4 — Does STP (B2) + firing-rate homeostasis (B4) NET-OUTPERFORM both individually on continual learning? [FLAGSHIP — owner-want #1]

**Date:** 2026-11-22 · **Node:** .20 RTX 8000 (forge-train env) · **Runtime:** 140 min · **Runner:** `benchmark/run_cl_b2b4.py` · **Result JSON:** `benchmark/result_cl_b2b4.json` (status COMPLETE) · **Finalized by director** from the detached-job JSON (the launching agent died on the rate-limit event; the setsid job survived and completed).

> **Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠ biological.** Leakage-safe class-incremental SHD (shared class→task mask across all samples, same split every arm). Capacity-matched (all arms 108,544 trainable params; B2/B4 are zero-parameter regimes). RELATIVE paired effects at a compute-limited operating point; SHD class-IL is small and high-variance.

## Headline verdict — **NEGATIVE: the B2+B4 pair does NOT net-outperform both individually (owner-want #1 NOT met on this CL benchmark).**

**`B2B4_dominates_all_three: false` on ALL SIX metrics at BOTH replay budgets.** Under the pre-registered decision rule — *B2B4 clears a metric only if its paired-bootstrap CI excludes 0 in the beneficial direction vs ALL THREE of {B0, B2-alone, B4-alone}* — B2B4 clears **nothing**. **B4 homeostasis ALONE is the standout arm**; adding B2 to B4 does not create synergy and usually *hurts*. The B2B4 interaction term (B2B4−B2−B4+B0) on final accuracy is **negative (sub-additive)** at both budgets — consistent with the SHD B4×B2 n=16 finding (additive, not super-additive) and the standing "B4 is the one win" theme.

## Design
Capacity-matched 2×2 factorial (CTRL/B0, B2, B4, B2B4), leakage-safe class-IL on SHD: **5 tasks × 4 classes**, **5 seeds × 2 task-orderings = 10 points/budget**, **15 epochs/task**, replay budgets **{0, 20}**, n_hidden=128, all arms 108,544 params. B2/B4 pure-arithmetic (no RNG) → same-device bit-for-bit paired per (seed, ordering, replay). GPU ≠ CPU bit-identical → same-device paired stats only. Six metrics reported SEPARATELY (no collapsed score): final_accuracy, forgetting, backward_transfer, forward_transfer, sample_efficiency, + inference cost (SynOps/spike-rate) & memory (params).

## Final accuracy (mean over 10 points)
| arm | replay=0 | replay=20 | spike-rate (r0/r20) | SynOps/sample (r0/r20) |
|---|---|---|---|---|
| B0 (CTRL) | 0.1124 | 0.2439 | 0.154 / 0.150 | 253k / 245k |
| B2 (STP) | 0.1239 | 0.2237 | 0.093 / 0.116 | 153k / 191k |
| **B4 (homeostasis)** | **0.1443** | **0.3027** | 0.117 / 0.125 | 192k / 204k |
| B2B4 | 0.1257 | 0.2237 | **0.093 / 0.097** | **152k / 159k** |

**B4 alone wins final accuracy at both budgets** (and the replay=20 gap is large: 0.303 vs 0.224). **B2B4 ≈ B2** and sits **below B0** at replay=20.

## Milestone matrix (B2B4 vs each of B0/B2/B4; ✓ = B2B4 beneficial & CI-excludes-0)
| metric | replay=0 (B0/B2/B4) | replay=20 (B0/B2/B4) |
|---|---|---|
| final_accuracy | ✗ ✗ ✗ (Δvs B4 **−0.019**) | ✗ ✗ ✗ (Δvs B4 **−0.079**) |
| forgetting | ✗ ✗ ✓ | ✗ ✗ ✗ |
| backward_transfer | ✗ ✗ ✓ | ✗ ✗ ✗ |
| sample_efficiency | ✗ ✗ ✗ | ✓ ✗ ✗ |
| forward_transfer | ✗ ✗ ✗ | ✗ ✗ ✗ |
| **dominates all three** | **NONE** | **NONE** |

(The scattered single ✓'s are B2B4 beating *one* comparator on *one* metric — never all three, so the milestone is unmet everywhere.)

## Interpretation (honest)
1. **No synergy.** The decisive flagship test of owner-want #1 is negative: B2 short-term plasticity + B4 adaptive homeostasis do **not** jointly beat both single mechanisms (nor B0) on continual learning. The pair's final-accuracy interaction is **sub-additive** (negative) — combining them yields *less* than the sum of parts, the opposite of the hoped-for net-outperformance.
2. **B4 homeostasis alone is the real win** and it **widens with replay** (replay=20: B4 0.303 ≫ B0 0.244). This reinforces, across a second task family (CL, not just SHD single-task), that B4 is the one mechanism that helps — and that B2 does not help it.
3. **The one thing B2B4 is best at is efficiency, not learning.** B2B4 is the **cheapest arm** (lowest spike-rate 0.093–0.097, lowest SynOps ~152–159k — ~37–40% below B0) because both B2 (depression) and B4 (low-rate target) push firing down. But that efficiency comes **at an accuracy cost**, and the milestone is about net-outperformance on the CL/accuracy metrics, which it fails. (If the owner's goal were *accuracy-per-SynOp at a fixed low budget*, B2B4 would merit a separate efficiency-framed look — flagged, not claimed here.)

## Limitations / honesty
- SHD class-IL is **small and high-variance** (10 points/budget; chance ≈ 0.05 over 20 classes; absolute accuracies 0.11–0.30). This is a screening-scale benchmark — a clean negative here is informative but SSC-scale would be the confirmatory check (deferred; not a positive to chase).
- Engineering-utility only; implementation-specific B2/B4 regimes; same-device paired GPU stats. Not biological values, not universal verdicts.
- **Negative reported straight** (per the pre-registered honesty clause). No adversarial review required — that gate is for consequential *positives*; this is a null/negative and is preserved as-is.
- Supersedes nothing: the earlier **CL v1** result (B4 vs B0 → B4 helps CL) is a *different* question (single mechanism) and stands; THIS result answers the *pair* question (owner-want #1) and is negative.

## Reproduce
```
# on .20 (forge-train env), SHD cached under .research_data/shd
python -m benchmark.run_cl_b2b4 --seeds 0 1 2 3 4 --orderings 2 --replay 0 20 --device cuda --threads 2
```
