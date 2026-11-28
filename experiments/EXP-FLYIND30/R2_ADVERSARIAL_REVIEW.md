# EXP-FLYIND30 · R2 Independent Adversarial Review (pre-freeze)

**Reviewer role:** independent adversary. Mandate: try to BREAK the held-out design before freeze —
find every route to a falsely-positive / leaky / inflated / uninterpretable individual-prediction
result, and every place the L1-prediction vs L2-mechanism boundary could be overstepped.
**No held-out prediction or modeling was run.** Read-only sanity checks on the gitignored derived
table (`fly_table.csv`, 187 flies) only.

**Headline:** the design is careful about fly-level folds, imputation leakage, the reliability ceiling,
and the claim boundary — but it has a **first-order, quantitatively-demonstrated confound in the
PRIMARY arm (PN): imaging-date batch structure is strong enough to manufacture a false positive under
leave-one-fly-out (LOFO), and the proposed random mismatched-fly control does not neutralize it.**
That single issue is disqualifying as written. Several supporting issues compound it.

---

## Evidence from the derived table (read-only, no modeling)

| quantity | PN (primary, n=122) | ORN (secondary, n=65) |
|---|---|---|
| preference between-imaging-date η² | **0.553** (null-exp 0.281) | 0.284 (null-exp 0.234) |
| neural-feature mean between-date η² | **0.392** | 0.390 |
| **LOO R² of a pure DATE-MEAN predictor vs grand mean** | **+0.164** | −0.179 |
| corr(fraction-imputed, preference) | +0.037 | **+0.296** |
| corr(fraction-imputed, \|pref−mean\|) | −0.012 | −0.118 |
| flies ≥32/65 cross-fly-imputed (QC drop) | 5 → post-QC **117** | 12 → post-QC **53** |

**Read:** For the PN primary, behavior is strongly clustered by imaging date (η²=0.55, ~2× the null),
neural features are also date-clustered (η²=0.39), and **knowing only the imaging day already predicts
held-out preference at LOO R²≈0.16 — with zero neural modeling.** The pre-registered minimum
meaningful effect is R²≥0.03. A ridge model under plain LOFO can therefore clear the bar and beat the
population mean almost entirely by inheriting the date-batch signal carried in the neural features. The
only gate against this is matched>mismatched — and the proposed mismatched permutation does not close
it (see BLOCKER-1). (ORN is, interestingly, robust to this — its date-mean predictor is worse than the
grand mean — but ORN is only the secondary arm.)

---

## Findings (prioritized)

### BLOCKER

**B1 — The random mismatched-fly control does not neutralize the imaging-date batch confound; the
primary GO can fire without any genuine individual neural information.**
Concrete failure: same-day flies share rig/solenoid/staining batch (neural η²_date=0.39) AND share
similar preference (behavior η²_date=0.55). A random feature↔fly permutation almost always swaps a fly
to a *different* date, destroying the date signal, so "matched" beats "mismatched" **because of date
batch, not individual identity.** Both primary contrasts (R²≥0.03 vs population mean; matched−mismatched
>0) can pass on batch alone → false positive L1 claim. This is the single most likely way the test
produces a falsely-positive individual result.
Remedy (all required): (i) make the **mismatched permutation WITHIN imaging-date** (swap the held-out
fly only with another fly imaged the same day) — this is the correct individual-specificity null;
(ii) add a **DATE-MEAN baseline** (predict the held-out fly's leave-it-out date mean) alongside the
population-mean baseline, and require the matched neural model to beat the date-mean baseline too;
(iii) see B2.

**B2 — Leave-one-DATE-out must be the PRIMARY split, not a sensitivity analysis.**
Concrete failure: as written, LOFO is primary and leave-one-DATE-out is a "sensitivity." Given the
measured date confound, the primary endpoint is the one most exposed to batch leakage. Demoting the
date-grouped test means the headline number is the inflated one. Remedy: **promote leave-one-DATE-out
(grouped, `imaging_date` as group key) to the PRIMARY held-out split for the PN arm.** Report plain
LOFO only as a secondary/optimistic bound. The individual claim stands only if it survives date-grouped
validation. (The pre-reg already says the effect "must survive date-grouped validation to be called
individual" in §1 — then contradicts itself by making LOFO the primary metric in §4. Resolve in favor
of date-grouped-primary.)

**B3 — The stored `fly_table.csv` feature columns are cross-fly-contaminated and MUST NOT be used for
modeling; no leakage-safe modeling entry point exists yet.**
Concrete failure: loader step 5 fills every NaN with the **cross-fly mean over all 122/65 flies**, and
`_blank_failed_odors` fills blanked solenoid entries with `nanmean` across other recordings
(`R[ridx,88:]`) — both are global (test→train) operations baked into the shipped table. Any analyst who
reads `feat_00..feat_64` from `fly_table.csv` and runs LOFO leaks the held-out fly into its own
features. PN imputation is non-trivial (mean 8.3/65, max 52/65). The pre-reg *asserts* per-fold
imputation/blanking (§1 ii) but **the loader provides no train-fold-restricted code path**, and
`recording_table.csv` deliberately omits the 507-vectors, so per-fold recomputation requires new,
unwritten, unverified code. Remedy: (a) explicitly **forbid** using `fly_table.csv` feature columns for
the held-out test in the pre-reg; (b) specify and commit a modeling-layer function that recomputes
blanking + fracIn filtering + imputation + standardization + any PCA **using training-fold recordings
only**, re-aggregating the held-out fly from its raw recordings; (c) add a verification gate that the
per-fold pipeline reproduces the loader's numbers **only when fit on all flies** (sanity) and differs
when a fly is held out (proves folds are real). Freeze cannot be meaningful until this path exists.

**B4 — PRD R5 (reduced-recording-budget sweep) is absent from the pre-registration.**
Concrete failure: PRD R5 is a mandatory acceptance requirement (freeze a measurable budget axis;
evaluate full + ≥2 reduced budgets with fixed masks and repeated draws; report per-fly outcomes,
uncertainty, runtime). The R2 pre-reg contains **no frozen budget axis** — §8 is the exploratory
held-out-odor arm, not a budget sweep. Freezing without R5 fails PRD compliance and forfeits the
"does the model reach target with materially fewer measurements" evidence the sponsored-study ask is
built on. Remedy: freeze a budget axis now (e.g. the 5 glomeruli → {5, 3, 1} fixed masks, or
odor-panel subsets), with fixed masks, repeated draws, per-fly outcomes, uncertainty, and runtime —
*before* the single held-out run, or explicitly descope R5 with owner sign-off.

### SHOULD-FIX

**S1 — Primary R² aggregation under singleton LOFO folds is under-specified.**
Under LOFO each test fold is one fly, so per-fold R² is undefined; R² must be **pooled** across all
held-out predictions. The pre-reg says "referenced to the training-mean" without stating pooled vs
per-fold or *which* training mean (each LOO fold has its own). Remedy: specify
`R² = 1 − Σ_f (y_f−ŷ_f)² / Σ_f (y_f − ȳ_train(f))²`, with `ȳ_train(f)` the fold-specific training mean,
pooled over flies. State it explicitly so it cannot be chosen after seeing results.

**S2 — Bootstrap-over-flies ignores the date-cluster structure and the LOO self-membership problem.**
(i) Resampling individual flies with replacement when flies are clustered by date **underestimates CI
width** (pseudoreplication); use a **cluster bootstrap resampling imaging-dates** (or report both and
treat the clustered CI as primary). (ii) When a fly is drawn twice into a bootstrap resample and LOFO
is recomputed, one copy can sit in train while its duplicate is the held-out test → within-bootstrap
leakage; specify that **all copies of a held-out fly are removed from its training fold.** Remedy:
pre-register date-cluster bootstrap + the LOO-dedup rule, fixed seed.

**S3 — Signal-quality / imputation covariates are an uncontrolled nuisance, and in ORN they correlate
with preference (r=0.30).** Flies differ in n_recordings, hemispheres (27 PN single-lobe),
n_gloms_matched, and fraction-imputed; the degree of imputation pulls a fly's vector toward the
population mean, and `corr(frac_imputed, preference)=+0.30` in ORN means imputation level itself is a
(leaky, non-neural) predictor. Remedy: pre-register **n_recordings, n_gloms_matched, frac_features_
missing** (and baseline fluorescence/scale if extractable) as nuisance covariates, and require the
neural model to beat a **signal-quality-only baseline** (these covariates alone). Report whether the
neural advantage survives.

**S4 — The two primary baselines are incomplete without a date-mean baseline.** Population-mean is the
right floor, but given B1/B2 the decisive floor is the **date-mean baseline** (S1 math, with date mean
substituted). Pre-register it as a required second baseline the matched model must beat. (Folds into
B1 remedy; listed separately so it is not lost.)

**S5 — ORN secondary N is internally inconsistent.** §1 states "ORN calcium set = 65 flies" but the
pre-registered ≥32/65 QC rule drops 12 ORN flies → **post-QC N=53** (verified). Fix the stated ORN N to
53 and note the coincidence with the paper's 53-fly figure is spurious (paper's 53 = Brp-Short IHC, a
different modality). Freeze the exact post-QC N for both arms in the freeze block.

**S6 — QC threshold label vs value mismatch (a latent researcher degree of freedom).** "≥50% (≥32/65)"
is inconsistent: 32/65 = 49.2%. State the operative rule as **"drop flies with ≥32/65 features
cross-fly-imputed"** and fix the percentage label, so the cutoff is unambiguous and cannot be nudged
post-hoc. (Confound check is reassuring for PN: corr(frac_imputed, preference)=+0.04; the concern is
ORN, see S3.)

### NICE-TO-HAVE

**N1 — Tighten the L2 secondary boundary language.** §8's held-out-odor neural generalization is
correctly labeled exploratory and "not circuit recovery," but "an individual neural *fingerprint* that
generalizes across odors" can be misread as mechanism identification. Add one sentence: this is
correlational neural-feature structure, cannot distinguish a stable *measurement* fingerprint from an
identified circuit, and the AL-model anchor is illustrative only. Also apply the within-date mismatched
null (B1) to the §8 matched-vs-mismatched test.

**N2 — Reliability-ceiling handling is correct; guard one residual.** Reporting R² in absolute terms
with ceiling UNKNOWN is right. Residual risk: the demo / narrative (PRD "two virtual flies") must not
imply the model captures most of the *reliable* signal, since no ceiling exists. Add a stand-alone
caveat to any figure/demo text.

**N3 — Declare the uncontrollable covariates.** Sex (de Bivort flies are typically isogenic females —
confirm and state), age/cohort, movement, and absolute GCaMP brightness are not in the tables; name
them as declared-but-uncontrolled so a reader knows they were considered, not missed. Genotype is fixed
within arm (no within-arm confound).

**N4 — Multiple-comparisons hygiene.** The conjunction GO (both PN contrasts pass) is an
intersection-union test and is self-conservative — good. State explicitly that **only the PN primary
arm can trigger a positive claim**; ORN, leave-one-date-out, OLS/PCR comparators, and the §8 exploratory
arm are secondary and cannot by themselves upgrade the headline, to prevent "some arm passed → GO"
creep after unblinding.

---

## What the design already gets right (not softening — for the director's ledger)
- Fly-level folds correctly kill hemisphere/run pseudoreplication (verified within-fly preference
  variance = 0; aggregation by nanmean).
- Choosing the 122-fly raw set over the paper's 69 is **sound**: the 69-subset is recoverable only from
  the paper's all-data precomputed PC scores (leakage); 122 is the only ID-bearing, raw-re-derivable,
  leakage-safe population. Framing it as a genuinely-new test (not the reproduction) is correct.
- Reproduction (r=0.45) is clearly fenced off from the held-out test (§6).
- Reliability ceiling honestly reported UNKNOWN; no "fraction of reliable variance" claim; persistence
  correctly rejected as non-comparable.
- Claim boundary (L1 prediction vs L2 mechanism) is explicit and owner-aligned; §8 bounded as
  exploratory. "Preserve negatives" is in place.
- No post-hoc tuning: model family, ridge grid, metric, min-effect, bootstrap fixed in advance.

---

## VERDICT: **BLOCK** (do not freeze as written)

The pre-reg cannot be frozen in its current form: the PRIMARY (PN) arm has a demonstrated imaging-date
batch confound (date alone gives LOO R²≈0.16 > the 0.03 bar) that the random mismatched control does not
neutralize, so a positive individual-prediction result could be manufactured by batch structure with no
genuine individual neural information. This is a design defect, not a tuning detail.

**Convert to APPROVE-WITH-CHANGES once ALL of the following (the must-fix set) are adopted and the
revised document is re-reviewed:**
1. **B1** — within-imaging-date mismatched permutation as the individual-specificity null.
2. **B2** — leave-one-DATE-out promoted to the PRIMARY split; plain LOFO demoted to an optimistic bound.
3. **B3** — explicit ban on `fly_table.csv` feature columns for the held-out test + a committed,
   verified train-fold-only recompute path (blanking + imputation + standardization + PCA).
4. **B4** — a frozen R5 reduced-budget sweep added, or R5 explicitly descoped with owner sign-off.
5. **S4** — a date-mean baseline the matched model must beat (alongside population-mean).

Recommended before freeze (not strictly blocking, but cheap and material): S1, S2, S3, S5. N1–N4 are
documentation hardening.

The director decides what to adopt; this reviewer's position is that items 1–3 are non-negotiable for an
honest individual-prediction claim on this dataset.

---
*Reviewer did not run any held-out prediction or modeling. Read-only checks: `fly_table.csv` (derived,
gitignored). No held-out outcome accessed.*
