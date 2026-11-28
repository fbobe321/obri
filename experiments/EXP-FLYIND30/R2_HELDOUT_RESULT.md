# EXP-FLYIND30 · R2 HELD-OUT RESULT (frozen, single run) — individual-specificity NOT DEMONSTRATED (underpowered, specification-sensitive near-miss)

> ## ⚠️ CORRECTION BANNER (post independent result-review, 2026-11-22) — read first; supersedes wording below
> Result review (`R2_RESULT_REVIEW.md`) = **NEGATIVE-STANDS-WITH-MODIFICATIONS.** The reviewer reproduced
> every number from the per-fly npz (freeze adherence clean) and confirmed the **frozen pre-registered GO
> rule is genuinely NOT met** — so **no positive individual-specificity claim is licensed** and the frozen
> *decision* stands. BUT my original interpretation below was **overstated/unsafe** and is corrected here:
> 1. **Number fix (F1):** the individual increment is **matched_partnered(0.301) − within-date-mismatched
>    (0.217) = +0.085** (like-for-like, m1-compliant), CI **[−0.011, +0.186]** (the quoted CI is centered
>    on +0.085, not the mixed-N "+0.046" I wrote). One-sided p≈0.042; 95.85% of bootstrap mass > 0.
> 2. **Specification-sensitive (F2, decisive):** the pre-registered within-date null **averages** the
>    model's predictions over same-date partners, which denoises the baseline (single-fly ≈0.10–0.16 →
>    averaged 0.217) and biases the contrast **negative under the null** (good for guarding a *positive*,
>    backwards for a realized *negative*). Under the SAME frozen date-cluster bootstrap, a **single-swap**
>    version of the same control gives **Δ=+0.147, CI [+0.018, +0.299] — EXCLUDES 0**, i.e. GO contrast
>    (ii) would **PASS**. The decision hinges on the averaging choice. **This single-swap result is reported
>    as a SENSITIVITY finding only — it is NOT promoted as a positive (that would be post-hoc after freeze);
>    the frozen decision of record used the averaging null and is "not met."**
> 3. **Retracted wording (F3):** "a wrong same-day fly predicts almost as well (0.217)" is **struck**
>    (0.217 is the denoised average; a single wrong fly ≈0.10–0.16). **"consistent with learning which day
>    a fly was imaged" is RETRACTED** — too strong: within-date LOO-centered r=0.33 (n=111, one-sided
>    p≈0.04) is a *positive* individual signal.
> 4. **Under-power (F4):** 35 dates, median 3 flies/date → **MDE≈0.10**, so the observed +0.085 is a
>    **near-miss**, not a null; nested-CV picked **α=100 for all 117 folds** (heavy shrinkage that
>    preferentially attenuates the within-date individual component) → the design **under-detects**.
> 5. **Soften (F7):** the "convergence with BIOREC" framing oversells a clean double-negative; both arms
>    are better described as *underpowered / confound-limited non-detections*, not decisive nulls.
>
> **CORRECTED VERDICT:** individual-specific neural→behavior prediction is **NOT DEMONSTRATED under the
> frozen pre-registered rule**, but it is **NOT ruled out** — this is an **underpowered, specification-
> sensitive near-miss** (one-sided p≈0.04; a reasonable alternative control flips it to significant), **NOT
> a "date-only / which-day-imaged" null.** Forward: a confirmatory study must **pre-register the single-swap
> null** and **power flies/date to MDE ≤ 0.05.** Interpret every "NEGATIVE"/"batch" phrase below through
> this banner.


**Run once** under `r2_run_heldout.py --frozen-run` on **2026-11-22**, against the frozen pre-registration
(`R2_PREREGISTRATION.md`, 🔒 FROZEN; code pinned commit `39fd09a`, freeze commit `ac042dc`). Re-confirmed
PASS (`R2_RECONFIRM.md`) before the run. Results: `results/r2_heldout/heldout_summary.json`
(+ per-fly npz). Data never committed (`.research_data/` gitignored). **No method changed after freeze.**

## The question
Can an individual fly's neural measurements predict **that fly's held-out odor preference** *after*
removing information attributable to **imaging-date batch** — i.e. a genuine individual-specific neural
signal, not "which day the fly was imaged"? Primary split = **leave-one-DATE-out** (batch-controlled).

## Result (leave-one-date-out, pooled R², 10k date-cluster bootstrap)

| metric | PN (primary, n=117) | ORN (secondary, n=53) |
|---|---|---|
| **matched neural R²** | **0.263** [0.155, 0.355] | −0.026 [−0.086, 0.042] |
| within-date (same-batch) mismatched R² | **0.217** | 0.001 |
| population-mean baseline R² | 0.000 | 0.000 |
| date-mean baseline R² | 0.000 | 0.000 |
| signal-quality baseline R² | −0.042 | −0.018 |
| Pearson r (matched) | 0.484 | −0.289 |
| **matched − within-date-mismatched Δ** | **CI [−0.011, +0.186] — INCLUDES 0** | CI [−0.056, +0.037] — includes 0 |

## Pre-registered decision (PN primary) — applied exactly
GO requires ALL of: (i) matched R² CI excludes 0 **and** ≥0.03; (ii) **matched − within-date-mismatched
CI excludes 0**; (iii) matched beats population/date/signal-quality baselines.
- (i) **PASS** — matched 0.263, CI [0.155, 0.355].
- (ii) **FAIL** — the individual-specificity increment is +0.046 with **CI including 0**.
- (iii) beats population/date/signal-quality, but (ii) is the decisive individuality test.

**VERDICT: NEGATIVE — no individual-specific neural→behavior prediction is demonstrated after
controlling for imaging-date batch.** ORN shows no prediction even at population level (non-decisive, N4).

## Honest interpretation (the distinction the owner asked for)
There **is** a real cross-date neural→preference relationship (PN matched R²=0.263, r=0.48, CI excludes
0). **But it is not individual-specific:** a *wrong, same-day* fly's neural features predict a held-out
fly's preference almost as well (0.217), and the matched-minus-same-batch-mismatched increment is **not
significant**. So the predictive signal is carried by **date/batch-shared neural structure** that
correlates with preference across days — **consistent with "learning which day a fly was imaged," not a
demonstrated individual-specific neural signal.** This is exactly the failure mode the batch-controlled
design was built to expose, and it matches the pre-registered honest prior (behavior η²_date=0.55, neural
η²_date=0.39; a pure date-mean predictor scored LOFO R²≈0.16). Under the honest leave-one-date-out test,
the individual claim does not survive.

**Caveats (preserved, not excuses):** small N with thin flies/date (PN 35 dates) → the individual
increment is *under-powered*, so this is "not demonstrated," not "proven absent" — the point estimate
(+0.046) is positive but its CI is wide. A larger same-individual dataset could resolve it. The behavioral
reliability ceiling is UNKNOWN (no within-protocol retest), so absolute R² is reported without a ceiling.
This is **prediction of behavior**, not neural reconstruction, not causation.

## Relation to the companion neural-reconstruction arm (EXP-BIOREC-DESIGN)
The held-out-*odor* neural-reconstruction arm independently reached a convergent negative: its
batch-robust individual "fingerprint" was ≥85% explained by per-(fly,glomerulus) **expression/measurement
proxies** (ROI size, baseline-F), with genuinely-neural odor-pattern individuality ≈0. **Both arms of the
30-day prototype converge: we can measure stable individual *differences*, but have not demonstrated that
they are individual-specific *neural* signals (vs batch/measurement) at this data scale.**

## What a positive would have required / the forward ask
A same-individual dataset with (a) more flies per imaging batch (to power the within-date contrast), and
ideally (b) within-protocol behavioral test–retest (a real reliability ceiling), and (c) per-individual
measured synaptic/physiological variables co-registered with behavior. None exists in verified open data —
this is the sharpened sponsored-study ask. **Independent adversarial review of this result is REQUIRED
before it is promoted to a conclusion.**

## Freeze provenance
Frozen-code commit `39fd09a`; freeze commit `ac042dc`; re-confirm verdict PASS; N_PN(post-QC)=117,
N_ORN(post-QC)=53; reliability-ceiling=UNKNOWN; held-out run date 2026-11-22; run executed exactly once.
