# EXP-INDIV-FUNC · FLAVELL_POWER_V2 — geometry-matched surrogate-null redesign + re-power

**Status:** ESTIMAND FIX + SURROGATE-NULL + RE-POWER complete. **Decision: UNDERPOWERED + CONFOUNDED → NO-GO (do not freeze, do not run).**
**Date:** 2026-11-22 · **Track:** D#4b · **Dataset:** DANDI 000776 v`0.241009.1509` (Flavell/Atanas 2023, SWF702).
Supersedes `FLAVELL_POWER.md` (V1). No real held-out eval run (`run_real_decision` still gated); no bulk download; no commit by this agent (director commits). Streaming only (6 worms, processed arrays, cached under gitignored `.research_data/flavell776/`).

---

## 0. Headline

V1 returned NO-GO for two reasons: realized MDE on `Δ_mismatch` = 0.058 > 0.05, **and** a ~0.06 neural-geometry floor (the own-vs-mismatch estimator reports individuality even under a *shared* behavior map — individuality in neural **geometry**, not **function**). V2 fixes the **estimand** exactly as V1's §3 fix named it: GO-rule-3 ("`Δ_mismatch` CI excludes 0") is replaced by a test of `Δ_mismatch` against a **geometry-matched shared-map surrogate null band** (`flavell_harness.surrogate_shared_map_refit`), i.e. the corrected per-worm estimand `δ_corr(w) = Δ_mismatch_real(w) − Δ_mismatch_surrogate(w)` — *is the own-vs-mismatch advantage larger than what a genuinely shared behavior map produces given the same neural geometry?*

Re-running the freeze-time power sim with the corrected estimand on the 6 streamed calibration worms gives an **even more decisive NO-GO**, now triple-confirmed:

1. **UNDERPOWERED:** realized MDE on `δ_corr` = **0.075 > 0.05** (direct SD of `δ_corr` across worms = 0.235; identical to the raw `Δ_real` SD 0.233 — **the correction does not reduce variance on real data**).
2. **CONFOUNDED (confound NOT resolved):** the geometry-matched surrogate reproduces only **4%** of the real geometry floor (`Δ_sur` 0.029 vs `Δ_real` 0.730), so `δ_corr` = 0.701 stays **geometry-dominated**. On real worms a single mismatched worm's decoder transfers catastrophically (R²_mismatch −0.19…−1.07, min −3.6), a pure calibration/geometry failure the smooth shared-map surrogate cannot recreate.
3. **No function signal to detect anyway:** the orthogonal, better-powered contrast `Δ_pop = R²_own − R²_pop` = **−0.029 ≤ 0** — a worm's **own** individual decoder does **not** beat the pooled population code. If individual **function** existed, own would beat pop; it does not. So the entire `Δ_mismatch` ≈ 0.73 is geometry/transfer-failure, 0% individual function.

All **5 leakage fixtures pass (5/5)** — the original 4 plus a new surrogate-null leakage fixture. This is the expected honest negative-on-feasibility, now pinned at the estimand level: convergent with V1, R2 (under-power near-miss), and BIOREC (individuality is expression/geometry, not relational function). It saves a doomed run.

---

## 1. The estimand fix (MINOR-2 of the review's spirit)

**V1 GO-rule-3 (removed):** `Δ_mismatch` CI excludes 0. — False-positives under a shared map because a worm's own decoder is better calibrated to its own stable neural geometry than any foreign decoder (own beats mismatched even when the behavior *function* is identical across worms).

**V2 GO-rule-3 (new):** `δ_corr = Δ_mismatch_real − Δ_mismatch_surrogate` CI excludes 0, where the surrogate is a **geometry-matched, shared-map** null run through the **identical** estimator. This subtracts the geometry floor and leaves only individual **function**. Analogous to the phase-shuffle null for `R²_own`, but matched in **neural geometry** rather than in behavioral autocorrelation.

### Surrogate design (`surrogate_shared_map_refit`, leakage-safe)
Per worm *w*, all steps TRAIN-only:
1. Fit the **pooled population decoder** `pop` on **all** worms' TRAIN in the shared reduced-rank frame → one map, **identical across worms** (zero individual function by construction).
2. Surrogate target `y_sur = pop(features) + ε`, where `ε` is a **moving-block bootstrap (block 50)** of *w*'s own `pop`-decoder **TRAIN** residual — matched per-worm noise SD + autocorrelation, so the surrogate's R² ceiling (and thus the geometry floor) is reproduced at realistic scale; the fresh block draw does not recreate any held-out TEST structure.
3. **REFIT** each worm's own + foreign decoders on `(features_TRAIN, y_sur_TRAIN)` in the same shared frame, then run the single-swap, difference-inside `Δ_mismatch` estimator on the surrogate. The ONLY individuality this surrogate retains is each worm's **neural geometry** (its per-worm rank-normalization + per-worm score standardization `zsd`) → exactly the geometry floor.

**Leakage invariant (enforced + fixture-tested):** the pooled decoder and the residual-noise source both use **TRAIN only**; the held-out TEST window (neural **and** behavior) never enters the surrogate null's construction. V1's no-refit `surrogate_shared_map_targets` is kept but documented as under-stating the floor (no refit, no matched noise); V2 uses the refit variant.

---

## 2. Re-powered calibration (6 streamed worms, shared basis 91)

Per-worm freeze-time diagnostics (held-out-TIME split, frozen TRAIN; **calibration only**, NOT the gated 38-worm H1 decision):

| worm | R²_own | R²_mis(mean) | R²_pop | Δ_real | Δ_pop | Δ_sur | δ_corr |
|---|---|---|---|---|---|---|---|
| 0 | −0.152 | −0.770 | 0.170 | 0.618 | −0.322 | 0.021 | 0.596 |
| 1 | 0.034 | −0.555 | 0.054 | 0.589 | −0.020 | 0.020 | 0.568 |
| 2 | 0.178 | −0.666 | 0.166 | 0.845 | 0.012 | 0.020 | 0.825 |
| 3 | 0.012 | −1.071 | 0.172 | 1.084 | −0.160 | 0.023 | 1.060 |
| 4 | 0.192 | −0.628 | 0.077 | 0.820 | 0.115 | 0.053 | 0.767 |
| 5 | 0.237 | −0.188 | 0.037 | 0.425 | 0.199 | 0.038 | 0.387 |

| Quantity | Value | Notes |
|---|---|---|
| mean `Δ_real` (real geometry floor) | **0.730** | own vs single-foreign, REAL target |
| mean `Δ_sur` (surrogate floor) | **0.029** | shared-map surrogate reproduces **4%** of the floor |
| mean `δ_corr` (corrected) | **0.701** | correction barely moves it → still geometry |
| mean `Δ_pop` (own vs **pooled** pop) | **−0.029** | own does NOT beat the shared code → **no individual function** |
| `σ_est` (within-worm, block=50, lower bound) | **0.115** | estimation noise of `δ_corr` |
| **`σ_δcorr` (direct SD across worms)** | **0.235** | ≈ raw `Δ_real` SD 0.233 → correction gives no variance reduction |
| **realized MDE on `δ_corr`** (`0.318·σ`) | **0.075** | **> 0.05 → UNDERPOWERED** |
| MDE from `σ_est` alone (estimation-only) | 0.037 | estimation noise is powered; **between-worm geometry heterogeneity is the binding limit** |

Why the surrogate fails on real data (but partly works on synthetic): the real geometry floor is driven by **severe per-worm neural-geometry heterogeneity** — each worm identifies only 69–95 of the 91-name shared basis, so the decoder operates over many **imputed (missing-neuron)** columns that differ per worm, and a single foreign worm's decoder lands catastrophically (R² down to −3.6). The smooth shared-map surrogate removes exactly that idiosyncrasy, so it cannot reproduce or cancel the floor. On the well-specified **synthetic** NULL fixture (mild, shared geometry) the same surrogate cancels ~55% of the floor (0.061 → 0.027); on real worms it cancels ~4%. **The correction's efficacy collapses precisely where the confound is worst.**

---

## 3. Verdict (pre-committed rule, applied)

> **Pre-committed:** POWERED-GO-to-freeze iff realized MDE(`δ_corr`) ≤ 0.05 **AND** the estimand is no longer geometry-confounded. Otherwise **UNDERPOWERED/CONFOUNDED → NO-GO** (preserve the finding).

- MDE(`δ_corr`) = **0.075 > 0.05** → underpowered.
- Surrogate reproduces **4%** of the floor; `Δ_pop` = **−0.029 ≤ 0** → the estimand is **still geometry-confounded** and there is **no individual-function signal** to detect.

→ **UNDERPOWERED + CONFOUNDED → NO-GO. Do NOT freeze, do NOT run the real held-out `Δ_mismatch`.** This is a valid, informative outcome that precisely confirms the data limit.

---

## 4. Fixtures (`flavell_fixtures.py`) — **5/5 pass** (TEETH)

| Fixture | Construction | TEETH | Result |
|---|---|---|---|
| **positive** | individual-specific map | raw `Δ`>0.05 & CI>0 **and** `δ_corr`>0.05 & CI>0 (survives geometry correction) | PASS — `δ_corr`=**1.709**, CI (1.456, 1.976) |
| **null** | population-only (shared) map | raw `Δ` bounded & CI<positive; `δ_corr` **strictly < raw `Δ`** (correction reduces floor) & CI<positive's `δ_corr` | PASS — raw `Δ`=0.061, `δ_corr`=**0.027** (−55% of floor), ≪ positive |
| **shuffle** | behavior phase-shuffled | `R²_own` ≤ shuffle 95% band | PASS — −0.000 ≤ 0.002 |
| **normalization-leak** | full-rec vs train-only norm | leaky `R²_own` strictly inflated **and** corrupting TEST leaves frozen TRAIN ECDF bit-identical | PASS — +0.0025; byte-identical |
| **surrogate-leak** *(NEW)* | corrupt held TEST (neural+behavior) | surrogate-null's entire TRAIN-only construction (pooled decoder params + per-worm surrogate TRAIN target + TRAIN residual) **byte-identical**, while TEST features verifiably changed | PASS — bit-identical, teeth bite |

The null fixture shows the corrected estimand works **when geometry is mild/well-specified** (synthetic) — it is the *real-worm severity* (§2), not an estimator bug, that defeats it. Both facts are load-bearing to the honest finding.

---

## 5. Disposition + forward path

**NO-GO to freeze.** The negative is on **feasibility/identifiability + power**, not biology:
1. The decisive `Δ_mismatch` contrast is dominated by **single-foreign-decoder transfer failure** = neural **geometry** (incomplete/mismatched per-worm neuron identification + imputation), not individual function.
2. The geometry-matched surrogate cannot reproduce this severe real floor (4%), so the corrected estimand `δ_corr` ≈ `Δ_real` stays confounded.
3. There is no individual-function signal to recover regardless: own decoders do **not** beat the pooled population code (`Δ_pop` ≤ 0) — convergent with the honest prior (shared whole-brain locomotor code in genetically identical worms) and with R2/BIOREC.

**Minimum additional data/worms to power it — and why more worms alone will NOT:**
- **Statistical-only** (ignoring the confound): MDE ≤ 0.05 on `δ_corr` at the observed `σ_δcorr` = 0.235 needs **N ≈ 85 worms** (vs 38 available). But `σ_δcorr` is dominated by **between-worm geometry heterogeneity**, which more worms do **not** shrink — so ~85 worms would still be **confounded**, not a real path.
- **The binding limit is geometry heterogeneity, not sample size.** The estimation-noise-only MDE is already 0.037 (powered); adding TEST volumes per worm will not help. A genuine path requires EITHER (a) a **geometry-invariant contrast** (e.g. the pooled-population `Δ_pop` is well-powered — MDE_lb ≈ 0.027 — but it is a population-generalization test, not individual specificity, and here shows no individual advantage), OR (b) **complete, matched per-worm neuron identification** (no imputed columns) so a single foreign decoder transfers coherently and the geometry floor shrinks to the surrogate-reproducible regime. Neither is available in DANDI 000776 as streamed. 
- Honest bottom line: with this dataset and the `Δ_mismatch` estimand, the individual-**function** question is **not answerable** — not for lack of worms but because per-worm neural **geometry** is confounded with function and no individual-function advantage over the shared code is present to begin with.

**Next gate:** none — this task was design + power-recheck only. The decisive real eval remains gated (`run_real_decision` blocked). If ever revisited, the forward asks are (a) the geometry-invariant / pooled-population contrast as the primary, and (b) identity-complete cohorts.

---
*Artifacts: `flavell_harness.py` (+ `surrogate_shared_map_refit`, `cohort_delta_real_surrogate`, `cluster_bootstrap_corrected`, `_block_resample`), `flavell_fixtures.py` (+ `fixture_surrogate_leak`; `flavell_fixtures_result.json`, 5/5), `flavell_power_sim_v2.py` (+ `flavell_power_v2_result.json`). V1 artifacts retained. Streamed worms cached under `.research_data/flavell776/` (gitignored).*

**Stage with (director):** `git add experiments/EXP-INDIV-FUNC/flavell_harness.py experiments/EXP-INDIV-FUNC/flavell_fixtures.py experiments/EXP-INDIV-FUNC/flavell_fixtures_result.json experiments/EXP-INDIV-FUNC/flavell_power_sim_v2.py experiments/EXP-INDIV-FUNC/flavell_power_v2_result.json experiments/EXP-INDIV-FUNC/FLAVELL_POWER_V2.md`
