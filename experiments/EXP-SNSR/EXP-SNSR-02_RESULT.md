# EXP-SNSR-02 — RESULT: does the connectome-constrained twin capture BEYOND-first-hop (polysynaptic) C. elegans responses? — **BOUNDED-NEGATIVE**

**Date:** 2026-11-22 · **Frozen:** commit 1bb77ab (run-once; all pre-run gates cleared — build 34/34, adversarial review PASS-after-MAJOR-1-fix, GO-true guard, prior-art MODIFY resolved, LDS reproduced) · **Independent review:** NOT required (bounded-negative; the consequential-positive gate is for positives) · **Director-finalized** from the gitignored `cache/result_snsr02_real.json`.

> **Scope (unchanged):** engineering/predictive test on real DANDI-001075 data. **Prediction, not reconstruction.** [MEASURED] connectome/identity/ΔF/F/stim/hop-distance; [INFERRED] functional weights, the polysynaptic contribution. calcium ≠ spikes; across-animal pooling by identity ≠ same individual.

## Headline — the milestone answer: the advantage does NOT extend beyond first-hop
**PRIMARY_GO_beyond_first_hop = False.** On the ≥2-hop (DEEP) stratum the biologically-constrained functional-connectivity twin is **essentially tied with the stimulus-only baseline** (twin 0.1381 vs stim 0.1285, **Δ_DEEP = +0.0095, held-id CI [−0.0074, +0.0279] — includes 0**; cluster-bootstrap over 104 animals +0.0102, CI [−0.0014, +0.0234] — includes 0). The twin *does* beat M1 first-hop-only (+0.115, CI excl 0) and the fan-out-preserving deep-scramble null (0/60, +0.004) — but only because those collapse on deep; the twin's deep skill is almost entirely the stimulus-only grand mean. Explicit-2-hop term β selected **0.0** (LOO-on-train), and the twin's DEEP uncertainty (Winkler) is *worse* than stim-only. No polysynaptic advantage over the real bar.

## Hop decomposition of EXP-SNSR-01's aggregate +0.0225 (twin − stim-only, isolated per stratum, n=29 held)
| stratum | n_scored | twin | stim-only | Δ | paired CI | CI-separated? |
|---|---|---|---|---|---|---|
| **aggregate** (all) | 29 | 0.1515 | 0.1291 | **+0.0225** | [+0.0053, +0.0398] | **yes** (= SNSR-01, bit-for-bit) |
| FIRST (d=1) | 26 | 0.1429 | 0.1236 | +0.0193 | [−0.0937, +0.1176] | no (sparse: 346 inst) |
| DEEP (d≥2) | 29 | 0.1381 | 0.1285 | +0.0095 | [−0.0074, +0.0279] | no |
| D3+ (d≥3) | 29 | 0.1549 | 0.1632 | **−0.0083** | — | (flips slightly negative) |

**Reading (straight):** the first-hop point estimate (+0.019) is ~2× the deep (+0.0095), and the deep advantage flips slightly negative by d≥3. **Critically, NEITHER stratum alone is CI-separated from 0** — the aggregate's significance comes from pooling all responses into one per-identity Spearman, where the high-ranked ~9% first-hop targets carry disproportionate rank weight. So SNSR-01's positive is a **first-hop structure→function correction** that does not extend to polysynaptic responses.

## Significance / honesty
- **Converges** with OBRI's three CAUSAL-TWIN negatives and Randi 2023 ("anatomy predicts function poorly"); **sharpens, not overturns** SNSR-01 — the aggregate positive is real and reproducible (8/8 fresh splits) but is first-hop-localized and does not survive hop-stratification into either stratum.
- **MINOR-2 (review):** the primary deep contrast is M2-vs-M1 = +1 fitted DOF (α) PLUS M2's use of the measured functional TRAIN interior graph M1 cannot use (the substrate under test, controlled by the deep-scramble null) — stated, not undersold.
- **MINOR-3 (review):** the Creamer LDS was never run in this held-out-identity regime → **no claim of superiority over the LDS** is made; it is cited only as the reproduced strongest *published* baseline in its own held-out-animal regime.
- Prior-art positioning honored: SNSR-02 claimed only the held-out-identity + hop-stratified test Creamer does not perform; the honest beyond-first-hop prior (likely no deep extension) is confirmed.

## Disposition
A clean, informative **negative** on the primary-mission milestone: the connectome-constrained twin's held-out advantage is first-hop only. It precisely localizes the SNSR-01 signal and, with D5, reinforces that the binding constraint is **better-controlled measured data** (deeper functional/extrasynaptic weights), not a richer model class on existing data. Preserved as a bounded negative; not a failure — the properly-controlled answer to the milestone question.
