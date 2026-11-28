# EXP-FLYIND30 · R2 HELD-OUT RESULT — Independent Adversarial Review (for a NEGATIVE)

**Reviewer mandate:** adversarial review of the frozen held-out RESULT before it is promoted to a
conclusion. The verdict under review is a **NEGATIVE** ("no individual-specific neural→behavior
prediction after controlling for imaging-date batch"). For a negative, the burden is reversed: I try to
show the null is **false or unsafe** — that the design/analysis would have **missed** a real
individual-specific signal (under-power, an over-strong/leaky within-date control, a mis-specified metric,
a freeze deviation, or a defensible alternative that flips it), and that the negative is not overstated.

**Method (read-only).** I recomputed every headline number from the committed per-fly predictions
(`results/r2_heldout/heldout_{PN,ORN}_per_fly.npz`) and re-ran the committed bootstrap
(`r2_pipeline.cluster_bootstrap_r2`, seed 0, 10 000) read-only. I did **not** alter the frozen pipeline
or re-run `--frozen-run` with changed methods. All alternative analyses below are diagnostic reads of the
committed predictions, clearly labelled as non-pre-registered.

---

## FINAL VERDICT: **NEGATIVE-STANDS-WITH-MODIFICATIONS**

The frozen GO rule is genuinely not met, so **no positive individual-specificity claim is licensed** —
that much is correct and safe. **But the result as *interpreted* in `R2_HELDOUT_RESULT.md` is overstated
and, on one load-bearing point, unsafe.** The data are an **underpowered near-miss**, not evidence that
the signal is date-only. Three required modifications (F1–F3) must be made before promotion; without them
the written conclusion ("not individual-specific," "consistent with learning which day a fly was imaged")
is **UNSAFE**.

**Safe vs unsafe, explicitly:**
- The **decision** "individual specificity is NOT DEMONSTRATED under the frozen GO rule" → **SAFE.**
- The **interpretation** "the signal is carried by date/batch-shared structure, not individuals /
  consistent with learning which day" → **UNSAFE (overstated).** A within-date individual increment is
  present at borderline significance and flips to significant under a defensible alternative reading of
  the *same* pre-registered control.

---

## Freeze adherence (item 3) — CLEAN, with one reporting defect

- Config matches the frozen pre-reg exactly: `fold=lodo, alphas=(1e-3..1e3), nested_cv, standardize,
  pca=None, impute=train_column_mean, stats_fit=train, n_boot=10000, seed=0, min_effect=0.03`.
- QC counts reproduce (PN 117, dropped 5; ORN 53, dropped 12); partnered subsets 111 / 51.
- The committed bootstrap **reproduces the reported CIs to all printed digits** from the per-fly npz:
  matched R² CI `[0.15531, 0.35470]`; matched−mismatched CI `[−0.01071, +0.18637]`. `heldout_summary.json`
  is internally consistent with the per-fly arrays (matched 0.2627, matched_partnered 0.3014, mismatched
  0.2167, pearson 0.4839). `date_mean` and `population_mean` = 0.000 exactly — correct and expected under
  LODO (a held-out date has no training date-mates, so both collapse to the fold mean). PN signal-quality
  = −0.042 (the result is **not** a missingness artifact for PN). The **run faithfully executed the
  freeze.**
- **Reporting defect (not a code deviation):** see F1 — the prose headline increment "+0.046" is not the
  pre-registered like-for-like (m1) quantity the code computed.

---

## Prioritized findings

### F1 — The headline individual increment is reported as +0.046; the pre-registered like-for-like value is **+0.085**. CHANGES THE NUMBERS (not the GO decision).
`R2_HELDOUT_RESULT.md` prints the increment as **"+0.046"** = matched(0.2627, **N=117**) −
within-date-mismatched(0.2167, **N=111**). This is a **mixed-N difference** — exactly the apples-to-oranges
comparison that pre-reg fix **m1** was written to prevent. The m1-compliant like-for-like is
**matched_partnered(0.3014) − mismatched(0.2167) = +0.085** (both N=111), and this is what the quoted
bootstrap CI actually describes: the paired-Δ bootstrap is computed on partnered flies only, its
**median is +0.085**, mean +0.085 — *not* +0.046. The report thus pairs a point estimate (+0.046) with a
CI centred on a different value (+0.085). The 6 unpartnered singleton-date flies (which score matched
R²=−0.61 and drag the full-sample matched from 0.301 down to 0.263) are the entire source of the gap, and
they are irrelevant to the specificity contrast. **Fix:** report the increment as **+0.085**
(matched_partnered vs mismatched), per m1. This is ~2.8× the 0.03 bar and nearly double the quoted
headline — materially changes the tone, not the GO decision.

### F2 — The within-date null is biased CONSERVATIVE by averaging predictions; under a defensible single-swap reading of the *same* control the GO contrast PASSES. **This is the decisive finding — makes the negative's *interpretation* UNSAFE.**
The frozen mismatched prediction for fly *f* is the **mean of the model's predictions over all same-date
partners** (verified: `yhat_mismatch[f] == LOO-mean of same-date matched preds`, exact). Averaging
**denoises** the baseline into a date-level neural predictor:

| within-date "wrong-fly" baseline (partnered, R²) | value |
|---|---|
| matched (fly's own features) | **0.301** |
| mismatched — **averaged over all same-date swaps (frozen)** | **0.217** |
| mismatched — single same-date partner (deterministic) | 0.155 |
| mismatched — pooled over all 364 ordered same-date pairs | **0.102** |
| mismatched — single random partner (5 seeds) | 0.007–0.166 (mean ≈0.11) |

Averaging roughly **doubles** the baseline (0.10→0.22). Statistically this is a genuine asymmetry: matched
and a *single* swap are exchangeable single-fly predictions under the null (unbiased Δ≈0), but averaging
the mismatched — and **not** the matched (impossible; *f* has one measurement) — removes individual neural
noise from only one side, biasing Δ **negative under the null**. The prior re-review **noticed this**
(`R2_REREVIEW.md` L80-83, L183: "averages… biases Δ negative under the null") and accepted it as desirable
*anti-false-positive* conservatism. That trade was reasonable when guarding a possible **positive**. For a
realized **negative it is exactly backwards**: a control deliberately biased toward the null makes "not
demonstrated" a **floor**, not evidence of absence. It also contradicts the control's own stated intent in
the pre-reg ("varies only individual identity → the correct individual-specificity null"): averaging over
*all* partners replaces identity with the date mean, which is a different, stricter question than an
identity swap.

Re-running the **pre-registered date-cluster bootstrap** (seed 0, 10k) on the single-partner version of
the same control:

| mismatched variant | paired Δ (median) | 95% date-cluster CI | one-sided p | GO contrast (ii) |
|---|---|---|---|---|
| **averaged (frozen)** | +0.085 | **[−0.011, +0.186]** | 0.042 | **FAIL** (incl. 0) |
| single-partner | **+0.147** | **[+0.018, +0.299]** | 0.012 | **PASS** (excl. 0) |

Under the single-swap operationalization — which better matches the pre-reg's *stated* "vary individual
identity" intent — contrast (ii) **excludes 0**, and with (i) matched CI excludes 0 & ≥0.03 (PASS) and
(iii) beats all baselines (PASS), the **overall decision would be GO/positive**. The negative therefore
**hinges entirely on the averaging-of-predictions choice**, which is biased conservative. **The verdict is
not robust to a defensible alternative specification of its own decisive control.** I do not claim the
single-swap result *is* the answer (it is post-hoc, wide, and barely excludes 0), but its existence
disqualifies the strong interpretive claim that the signal is date-only.

### F3 — "Consistent with learning which day a fly was imaged" and "a wrong same-day fly predicts almost as well (0.217)" are OVERSTATED. Required modification.
A direct within-date individual read: correlating LOO-date-centred behaviour with LOO-date-centred model
prediction gives **r = 0.33 (n=111)** — a positive individual-specific neural→behaviour signal after
date removal (descriptive only; the naive t-p≈0.0003 is *not* trustworthy because it ignores
date-clustering — the honest, clustered inference is the F2 one-sided p≈0.04). Combined with F2, the data
are **consistent with a modest, underpowered genuine individual signal** at least as much as with
"date-only." Two specific sentences must change:
- "a *wrong, same-day* fly's neural features predict… almost as well (0.217)" — **0.217 is not a wrong
  fly; it is the *denoised average of all wrong same-day flies*.** A single wrong same-day fly predicts at
  **~0.10–0.16**, not 0.22; matched beats it by ~0.15–0.20. "Almost as well" is an artifact of averaging.
- "consistent with learning which day a fly was imaged, not a demonstrated individual-specific neural
  signal" — too strong. Honest wording: *"an individual-specific increment of +0.085 (like-for-like;
  within-date r≈0.33) that falls just short of the pre-registered two-sided bar — underpowered and
  equivocal, not absent."*

### F4 — Under-power is real and compounded by heavy shrinkage. Supports "not demonstrated," not "absent."
35 PN dates, median **3 flies/date** (sizes 1–7; six singleton dates). The paired-Δ 95% CI half-width is
~0.10, so the design's MDE for contrast (ii) is roughly **Δ≳0.10**; the observed +0.085 sits just under
it, with **95.85% of bootstrap mass positive** (one-sided p≈0.042) — a textbook **underpowered
near-miss**, not a clean null. Compounding it: nested-CV selected **α=100 for all 117 folds** (second-
highest grid value) — heavy ridge shrinkage on standardized 65-dim features pulls predictions toward the
mean and **preferentially attenuates the smaller, noisier within-date (individual) component**, biasing
the increment downward further. Both effects push the *same* direction: the design **under-detects**
individual signal. The report's "under-powered → not demonstrated, not proven absent" caveat is therefore
**correct and must be the headline framing**, not a footnote.

### F5 — ORN negative is clean and correctly non-decisive (no change).
ORN matched R²=−0.026 (CI [−0.086,+0.042]); no prediction even at population level; signal-quality −0.018
despite the known corr(frac_imputed,pref)=+0.30 missingness gradient. Correctly labelled N4
(non-decisive, cannot trigger or block a PN claim). No issue. Note only that invoking ORN as
"convergent" evidence (below) is unjustified — ORN simply has no signal to be specific about.

### F6 — The matched R²=0.263 attribution to between-date structure is fair (no change).
Independent check: behaviour η²_date=0.574 (matches the pre-reg prior ~0.55); between-date r(date-mean y,
date-mean ŷ)=0.59 carries most of matched R². Attributing the bulk of 0.263 to cross-date-generalizable
date-level neural→behaviour structure is **correct**. The caveat (F2/F3) is only that the *residual*
within-date component is non-trivial and borderline-significant, which the report under-weights.

### F7 — The "convergence with EXP-BIOREC" claim inherits the overstatement (soften).
The result section asserts "both arms converge: stable individual *differences* but no individual-specific
*neural* signal." Given F2–F4 show the FLYIND30 arm actually exhibits a borderline within-date individual
signal, presenting a clean "double negative" oversells it. I did not review BIOREC here; the convergence
sentence should be softened to "both arms are underpowered/equivocal on individual-specific neural signal
at this scale," not "converge on a negative."

---

## Does any pre-registered secondary flip the story?
- **LOFO (optimistic bound), per-fly r:** not re-derived here (optimistic by construction, cannot upgrade
  a negative). The *within*-date reads above are the relevant ones and they soften, not flip, the GO
  decision.
- **matched beats population/date/signal-quality:** confirmed (0.263 vs 0.000/0.000/−0.042). Contrast (i)
  and (iii) genuinely PASS; only (ii) fails, and only under the averaged null (F2).
- **Net:** no pre-registered secondary overturns the GO *decision*; the single-swap diagnostic (F2)
  overturns the *interpretation*.

## Required modifications before promotion
1. **F1:** replace the headline increment "+0.046" with the m1 like-for-like **+0.085** (matched_partnered
   0.301 vs mismatched 0.217); state N=111 for the contrast.
2. **F3:** strike/soften "almost as well (0.217)" (it is a denoised average, not a wrong fly) and
   "consistent with learning which day a fly was imaged"; replace with the equivocal-near-miss framing.
3. **F2 disclosure:** state explicitly that the within-date null averages predictions and is therefore
   biased conservative, that a single-swap version of the same control yields Δ=+0.147, 95% CI
   [+0.018,+0.299] (contrast ii would PASS), and that the negative is **specification-sensitive**.
4. **F4:** promote the under-power caveat (35 dates, 3 flies/date, α=100 all folds) to the headline framing.
5. **Forward ask:** a confirmatory study must pre-register the **single-swap (exchangeable, unbiased)**
   individual-specificity null — not only the averaged one — and power the within-date contrast (more
   flies/date) to a target MDE ≤0.05.

With 1–5 applied, **NEGATIVE-STANDS-WITH-MODIFICATIONS** (an honest, correctly-caveated underpowered
null). Without them, the written "date-only / not individual-specific" conclusion is **UNSAFE**.

---

*Review is read-only; no frozen artifact altered; committed bootstrap reproduced exactly (seed 0, 10k).
Diagnostic reads (single-swap, within-date r, α inspection) are non-pre-registered and labelled as such.
Do NOT git commit.*

Stage with:

    git add experiments/EXP-FLYIND30/R2_RESULT_REVIEW.md
