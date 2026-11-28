# EXP-WORM-H1 — Decisive Run-Once: RESULT + VERDICT

**Date:** 2026-11-25 · **Step:** post-freeze decisive run-once (the first real Δ_mm) · **Resource:** CPU-only, ~71 s.
**Code:** `experiments/EXP-WORM-H1/run_once.py` · **Result data:** `RESULT.json` (gitignored).
**Pre-registration:** `DESIGN.md` **v2-frozen** (commit 3661d62) · cleared by `DESIGN_REVIEW.md` + `DESIGN_REVIEW_v2.md`
(**CLEAR-TO-BUILD**) + the τ-swept confirmatory power-sim `POWER_SIM_RESULT.md` (**GO-TO-FREEZE**, commit 981e0e7).
**Discipline:** the frozen design was executed exactly, run **once**, with no post-hoc changes, no metric swaps, and no
re-running to chase a result. The outcome is preserved straight.

---

## VERDICT: **INCONCLUSIVE → retire (training-limited)**

**Pre-registered trigger (frozen §3 / §6):** *"If GATE A excludes >21 of 61 → INCONCLUSIVE (power lost), retire."*
**GATE A excluded 36 of 61 animals** (only **25 pass** the per-animal trainability filter; N_c = 25). 36 > 21, so the
decisive primary statistic is **underpowered by the design's own pre-registered criterion** — the thin per-animal,
single-trial training (≈11–18 stimulated identities/animal, 81% single-trial, own-model median within-animal skill ≈
0.056) bounded the test, **not the biology**. This is the dominant-risk branch the frozen honest prior anticipated
(~35% INCONCLUSIVE from thin training or an upper-τ MDE above δ_equiv). **Do not over-read** (SNSR-03): the central fork
stays **open**.

This is **not** a GO. No independent-adversarial-review-before-promotion flag is triggered, and nothing is promoted.

---

## The numbers (reported in full; NOT decisive — the gates failed)

| Quantity | Value | Note |
|---|---|---|
| **GATE A (own-model trainability)** | **25 / 61 pass · 36 excluded** | BH-FDR q=0.05 over 61 per-animal within-animal shuffles (n=1000). **36 > 21 → power lost → INCONCLUSIVE.** |
| GATE A raw per-animal pass (α=0.05, pre-BH) | 30 / 61 | own-model skill median 0.056 (min −0.066, max 0.179); raw p median 0.056 |
| **GATE B-N1 (null-adequacy, generic-anatomy null)** | **48 / 61 pass** | BH-FDR within N1 family |
| **GATE B-N2 (null-adequacy, foreign-animal null)** | **43 / 61 pass** | BH-FDR within N2-foreign family; 11,346 A→B swaps |
| **PRIMARY Δ_mm** (own − foreign, GATE-A ∩ GATE-B-N2 gated, n=24) | **+0.0035 · CI [−0.0020, +0.0096]** | animal-clustered cluster-bootstrap (swaps nested); **CI straddles 0** |
| Δ_mm (all 61, ungated) | +0.0010 · CI [−0.0031, +0.0052] | robustness |
| Δ_mm (GATE-A-only, n=25) | +0.0037 · CI [−0.0017, +0.0096] | subset-vs-all-61 **agree** (both sign 0, CI straddles 0) |
| **Covariate-adjusted Δ_mm** (§5f train-size) | +0.0034 · CI [−0.0023, +0.0094] | partial-corr(advantage, own−foreign train-size) = **−0.022** (train-size is **not** driving Δ_mm) |
| **Δ_pop** (own − N1, **max-over-k strongest null**, primary reading) | **−0.0275 · CI [−0.0496, −0.0058]** | own does **NOT** beat the strongest generic-anatomy null |
| Δ_pop (own − N1, **train-CV-k** secondary reading) | +0.0468 · CI [+0.0177, +0.0786] | own beats the CV-selected null — the N1 conjunction is **reading-dependent** |
| δ_equiv | 0.0225 | SNSR-01 first-hop +0.0225 (frozen) |

**Two-null conjunction result (moot under power loss, but reported straight):**
- **N2 (primary):** Δ_mm ≈ 0 (point +0.0035); the animal-clustered CI **straddles 0** and its upper bound (+0.0096) sits
  below δ_equiv — i.e. the own-calibrated model does **not** detectably out-predict a foreign animal's model on the same
  within-animal held-out responses, within this design's 3-scalar (α, w_gj, sign-threshold) individual DOF on a generic
  connectome.
- **N1 (supporting):** the conjunction does **not** hold under the pre-registered **strongest-null (max-over-k)** reading
  (Δ_pop = −0.0275, CI excludes 0 from below — the max-over-k null beats own); it *does* hold under the leakage-safe
  **train-CV-k** reading (+0.0468). Because the two mandatory nulls are **not** both cleared under the primary reading,
  a GO would be unsupported on the null conjunction **even if** the power gate had held.

Because **GATE A fails the power criterion (36 > 21 excluded)**, the pre-registered decision rule routes to
**INCONCLUSIVE** regardless of the Δ_mm point estimate; the near-zero Δ_mm is therefore **reported, not interpreted** as a
bounded-negative.

---

## Why this is INCONCLUSIVE and not BOUNDED-NEGATIVE-DECISIVE

The point estimate Δ_mm ≈ 0 with a CI upper bound (+0.0096, gated; +0.0052, all-61) **below δ_equiv** *looks* like a
bounded-negative. The frozen design deliberately forbids reading it that way here: a BOUNDED-NEGATIVE-DECISIVE requires
the own model to have **cleared GATE A** (so that a Δ≈0 means "individual re-splitting recovered no individual signal"
rather than "the model couldn't be trained"). With 36/61 animals floored, a pooled Δ≈0 is **confounded with training
failure** — exactly the false-BOUNDED-NEGATIVE (floor-dilution) path GATE A was built to block (frozen §3, MAJOR-3). The
honest verdict is INCONCLUSIVE (training-limited), and the design's SNSR-03 discipline is to **report the bound and
retire the endpoint**, not to over-read it.

---

## What the verdict licenses (per the frozen rule)

- **It does NOT license** any positive claim of individual-specificity, nor any reconstruction claim. The generic
  connectome stays generic; S1 (across-animal pooling) is **neither** excluded as the binding constraint **nor** confirmed.
- **It does NOT route** to H3/A2 calcium re-scoring (that is the BOUNDED-NEGATIVE route) **nor** to MMB/B1.
- **It licenses only:** the within-animal held-out test, executed on the open DANDI:001075 calcium data with a 3-scalar
  individual DOF on a generic connectome, is **underpowered** by its own pre-registered trainability criterion. The
  central fork (across-animal-channel-exhausted vs structure-insufficient) **remains open**. The endpoint is **retired**.
  Re-opening it would require materially richer per-animal training (multi-trial / more stimulated identities per animal,
  **data-blocked** in the open corpus) or a different, more powerful individual DOF — not a re-run of this design.

---

## What was computed (and leakage discipline)

- **Coverage (read-only `trials.npz`):** the frozen grain — **61 qualifying animals, 1,165 eligible instances**; 1,073
  scorable held-stim instances (≥3 Cook responders with amplitude variance); **11,346 A→B mismatched-animal swaps**.
- **Own model:** the frozen CELEGANS01 twin — generic Cook connectome + inferred sign, **3 per-animal scalars** (α, w_gj,
  sign-threshold) grid-fit on that animal's **leave-one-stimulated-identity-out** TRAIN stims only; no per-edge free
  parameters. Metric: amp-Spearman of |predicted| vs |measured ΔF/F| on the held stim's responders.
- **N2 (primary):** for each held stim in B and each foreign animal A sharing ≥3 (stim,resp) identities, Δ = (B-model-on-B)
  − (A-model-on-B) on the **shared** responder set, difference taken **inside each swap** (never own − mean-of-foreign);
  own = B\s fit, foreign = A\s fit; disjoint animals. Animal-clustered over the 61, swaps nested.
- **N1 (supporting):** reduced-rank generic-anatomy-feature → amplitude regression, train-fit, k ∈ {1,2,3,5,8},
  **max-over-k reported as the strongest null** (primary); train-CV-k reported as a transparency secondary.
- **GATE A/B:** within-animal label-shuffle, **n=1000**, one-sided α=0.05 (observed > 95th shuffle percentile),
  **BH-FDR q=0.05** across the 61 (GATE A) and within each null family (GATE B); seeds 20261125 + animal_index.
- **§5f covariate:** partial-correlation / OLS covariate-regression of the per-swap advantage on (own−foreign train-size);
  partial-corr −0.022, covariate-adjusted Δ_mm +0.0034 — the near-zero Δ_mm is **not** a train-size artifact.
- **Discipline:** CPU-only; read-only on `trials.npz` and the frozen generic Cook connectome `frozen_twin.pkl`; no
  protected artifact touched; no ORKB self-promotion; negatives/inconclusives preserved straight; run **once**.

---

## Path

GATE A power criterion failed (36 > 21 excluded) → **INCONCLUSIVE (training-limited) → endpoint RETIRED** (SNSR-03
discipline). The central fork stays open; no promotion, no adversarial-review flag (this is not a GO). The run computed
the real decisive Δ_mm exactly once and preserved the result.

*Reproduce: `python3 experiments/EXP-WORM-H1/run_once.py` (seed 20261125; CPU-only; read-only on
`experiments/EXP-CELEGANS01/cache/trials.npz` and `frozen_twin.pkl`).*
