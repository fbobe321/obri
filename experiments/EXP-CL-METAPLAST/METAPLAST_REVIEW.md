# EXP-CL-METAPLAST — Independent Adversarial Review

**Reviewer role:** independent adversarial reviewer (did NOT run the experiment).
**Date:** 2026-11-22 · **Node for checks + confirmatory re-run:** .20 (Quadro RTX 8000, free) · ≤2 threads.
**Artifacts reviewed:** `experiments/EXP-CL-METAPLAST/RESULT.md`, `benchmark/run_cl_metaplast.py`,
`benchmark/mechanisms.py` (`MetaplasticHomeostasis`), `benchmark/metrics.py`,
`benchmark/run_cl_b2b4.py`, `experiments/EXP-CL-B2B4/RESULT.md`, the result JSON on
`.20:~/obri_bench/benchmark/result_cl_metaplast.json` (status COMPLETE), and a **new confirmatory
run I launched** (seeds 5–9, replay=0, `result_cl_metaplast_confirm.json`, COMPLETE 30/30).

---

## VERDICT: **VALID-BOUNDED** (a real, small, replay=0-only edge over B4 — keep strictly bounded)

The replay=0 "METAPLAST beats B4 on final_accuracy" positive is **real but small and
single-budget**. It clears the pre-registered rule (percentile-bootstrap CI excludes 0), the
integrity checks are clean (ablation, capacity, regime-inheritance, leakage all verified), and —
decisively — a **confirmatory doubling of the sample (n=10 → n=20) upgraded it from "bootstrap-only"
to passing the stricter Student-t interval and the paired t-test / Wilcoxon** that it had originally
failed. The original worry (a small-sample fluke) does **not** hold up: with more seeds the effect
persisted and the counter-signal dissolved.

It is **not** a decisive CL advance and must stay **BOUNDED**: the effect is +0.009 absolute
final-accuracy, it exists **only at replay=0** (ties B4 at replay=20), and it **does not survive a
family-wise multiple-comparison correction** across the milestone's ~10 dominance tests. "Beats B4"
here means "a small low-replay edge on the primary endpoint," not "metaplasticity is better than
fixed-rate homeostasis in general."

(Had the confirmatory run not separated under the t-interval, this would have been FRAGILE; it did,
so the verdict is VALID-BOUNDED.)

---

## 1. Integrity checks — ALL PASS (not an artifact, not a bug, not a confound)

| Check | Result | Evidence |
|---|---|---|
| **kappa=0 → bit-for-bit B4** (claimed one-knob ablation) | **CONFIRMED (re-run by me)** | `MetaplasticHomeostasis(near_mod_meta, kappa=0)` vs `Homeostasis(near_mod)` over 300 random spike steps → **max\|Δθ_eff\| = 0.0**; `torch.equal(theta)` & `torch.equal(r_est)` both **True**. Matches the build's "max\|Δθ\|=0". |
| **Mechanism is non-trivial at kappa=2.0** | CONFIRMED | kappa=2.0 vs B4 → max\|Δθ\| = 2.47; the knob does real work (not a silent no-op). |
| **Regime inherited, not CL-tuned** | CONFIRMED | META base `(r*=0.18, β=0.10, τ=20)` == `HOMEO_REGIMES["near_mod"]` (B4 CL winner) exactly; metaplastic knobs `(κ=2.0, τ_meta=200, g_min=1, g_max=3)` pre-registered. |
| **Capacity-matched** | CONFIRMED | all three arms **108,544** params (`capacity_matched: True`); a_slow/theta/r_est are plain tensors. |
| **Leakage-safe class-IL** | CONFIRMED | logits masked to `sorted(classes-seen-through-current-task)` — shared across all test samples, function of training progress, never per-sample task id. Sample-eff uses held-out-from-TRAIN split; TEST frozen. Same orderings seed (20260) and protocol as parent. |
| **Determinism / pairing** | CONFIRMED | B4 & METAPLAST pure arithmetic (no RNG); same-device bit-for-bit paired per (seed, ordering). |

**Any weakness is statistical, not engineering.**

---

## 2. Central concern #1 — borderline CI / small sample: **RESOLVED by a confirmatory re-run**

**As-run (original n=10 points), METAPLAST − B4, final_accuracy @ replay=0:**

| statistic | value | verdict |
|---|---|---|
| mean diff | +0.0116 | small |
| percentile-bootstrap CI (pre-registered rule) | [+0.0012, +0.0227] | excludes 0 → PASS |
| **Student-t CI (n=10)** | **[−0.0014, +0.0247]** | **INCLUDES 0 → FAIL** |
| paired t-test / Wilcoxon / sign test | p = 0.075 / 0.086 / 0.51 | all **not sig.** |
| per-point | 6+ / 3− / 1 zero | mixed |

At n=10 the whole claim rested on the **percentile bootstrap being narrower than the Student-t
interval** — exactly the estimator `benchmark/metrics.py` warns against for small n (*"far too
NARROW … must NOT be used to claim CI separation (adversarial-review MAJOR). Use the t interval."*).
So I ran the right fix: **more seeds**.

**Confirmatory run (NEW seeds 5–9, replay=0, 3 arms, same frozen regimes, launched + completed on
.20; does not touch the original file):**

- **New seeds alone (n=10):** MP−B4 = **+0.0068**, bootstrap CI **[−0.0049, +0.0179] → includes 0**
  (did not independently separate; point estimate same positive direction).
- **Combined (n=20 points):** MP−B4 = **+0.0092**
  - percentile-bootstrap CI **[+0.0016, +0.0172]** (excludes 0)
  - **Student-t CI [+0.0006, +0.0178] → NOW EXCLUDES 0** (the stricter test the n=10 result failed)
  - **paired t-test p = 0.0379**, **Wilcoxon p = 0.0442** → both now significant (uncorrected)
  - **13 positive / 6 negative / 1 zero** of 20

Doubling n shrank the effect slightly (0.0116 → 0.0092) but **tightened the interval enough to
exclude 0 under the project's own small-n standard, and the parametric + nonparametric tests now
agree**. The small-sample-fluke hypothesis is not supported. (Caveat: the fresh batch did not
separate on its own; the significance comes from pooling 20 points — legitimate, but it means the
edge is at the detection threshold, not robust-and-obvious.)

---

## 3. Central concern #2 — multiple comparisons: still a real limitation → keep BOUNDED

- **Family size:** the milestone is **5 metrics × 2 budgets = 10 "dominates-both" tests**; the
  decisive leg is **10 METAPLAST-vs-B4 contrasts**. Only final_accuracy@r0 fires.
- **Redundancies** inflate the apparent evidence: `forgetting ≡ −backward_transfer` (exact mirror,
  Δ-sum = 0.000000 → one finding counted twice) and `forward_transfer` is pre-replay (identical at
  r0 and r20 → one finding counted twice). Effective distinct tests ≈ 7.
- **Correction:** the combined-n t-test p = 0.0379 for the headline does **not** survive Holm/
  Bonferroni across ~7–10 tests (×7–10 → ≈ 0.27–0.38). It survives only if `final_accuracy` is
  treated as the **single pre-specified primary endpoint** — which is defensible (it is the headline
  metric and the one on which B4 was crowned CL winner); then the penalty is ~×2 budgets →
  Bonferroni p ≈ 0.076 (borderline).
- **Counter-signal check:** at n=10, METAPLAST was *significantly worse* than B4 on
  sample_efficiency@r0 (+557 examples, CI excl 0, harmful). **At n=20 this dissolves** to +280,
  bootstrap CI **[−94, +654] → neutral**. So the within-budget counter-signal was itself a
  small-sample effect and is gone; the r0 picture is now cleaner (final_accuracy dominates both;
  forgetting beats B4 but not B0; sample-efficiency neutral vs B4).

**Bottom line:** not a multiple-comparison *artifact*, but it would not clear a conservative
family-wise bar — hence VALID-**BOUNDED**, not a general claim.

---

## 4. Central concern #3 — replay-dependence (characterized honestly)

| MP − B4 @ replay | final_accuracy | holds? |
|---|---|---|
| **replay=0** (combined n=20) | **+0.0092, t-CI [+0.0006, +0.0178], t-p=0.038** | **yes (bounded)** |
| replay=20 (n=10) | +0.0060, bootstrap CI [−0.020, +0.032] | no (ties B4) |

Final-accuracy means — r0: B0 0.112 / B4 0.140 / METAPLAST 0.149 (20-pt); r20: B0 0.244 / B4 0.303 /
METAPLAST 0.309. **The edge is low-replay-only.** Mechanistically coherent (metaplasticity
accelerates homeostatic re-stabilization at task switches, which matters most with no replay), but
it means "beats B4 on CL" is **not uniform** — it is a single-metric, replay=0-only effect. The
confirmatory run covered replay=0 only; the replay=20 tie is unchanged.

---

## 5. Summary of what changed under review

| | original (n=10) | after confirmatory re-run (n=20) |
|---|---|---|
| bootstrap CI (pre-reg rule) | [+0.0012, +0.0227] PASS | [+0.0016, +0.0172] PASS |
| **Student-t CI** | [−0.0014, +0.0247] **FAIL** | **[+0.0006, +0.0178] PASS** |
| paired t-test p | 0.075 (ns) | **0.038 (sig)** |
| Wilcoxon p | 0.086 (ns) | **0.044 (sig)** |
| sample_eff vs B4 @r0 | +557 **harmful (CI excl 0)** | +280 **neutral (CI incl 0)** |
| survives Holm across milestone family | no | no |
| replay=20 | ties B4 | ties B4 (unchanged) |

---

## 6. Bottom line for the owner

**One honest sentence:** B4 homeostasis alone already met owner-want-#1 (it beats B0 on CL,
replay=20 0.303 vs 0.244); metaplasticity's *additional* edge over B4 is **real but small and
replay=0-only** — a confirmatory doubling to 20 seeds moved it from bootstrap-only to passing the
stricter t-interval and t-test (+0.009 final-accuracy, t-p=0.038, and the earlier sample-efficiency
penalty disappeared), yet it is a single metric at a single (zero-replay) budget that does **not**
survive a conservative multiple-comparison correction, so it should be recorded as a **bounded
low-replay improvement over B4**, not promoted as "metaplasticity beats homeostasis."

**Recommendation:** promotable **only as a bounded, replay=0, single-metric result** (the
confirmatory 20-seed run supports that framing); do **not** state it as a general CL advance over
B4. No biological-transfer claim (the build's grounded-form / speculative-numerics split is correct).
Confirmatory artifact: `.20:~/obri_bench/benchmark/result_cl_metaplast_confirm.json` (seeds 5–9, r0).
