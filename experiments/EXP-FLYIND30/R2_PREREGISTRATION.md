# EXP-FLYIND30 · R2 Pre-registration v2 (held-out individual-fly behavioral prediction)

**Status:** 🟠 REVISED post-adversarial-review (v1 = BLOCK); **2nd re-review CHANGES-REQUIRED items now
closed** (M1 run driver, M2 solenoid doc⇔code, m1–m3). Adopts ALL must-fixes (B1–B4, S4) and should/nice
items (S1–S6, N1–N4) from `R2_ADVERSARIAL_REVIEW.md`, plus the 2nd re-review (`R2_REREVIEW.md`): the
leakage-safe train-fold recompute path (B3) is implemented + verified, the committed driver
`r2_run_heldout.py` fully determines the single run (M1), and the failed-solenoid doc⇔code mismatch is
resolved (M2, no blanking in the held-out path). **🔒 FROZEN 2026-11-22.** Final independent
re-confirmation = **PASS** (`R2_RECONFIRM.md`): M1/M2/m1–m6 closed in committed code, no new defect, 9/9
synthetic fixtures pass, no held-out accessed. Owner conditional authorization (OBRI Director Decision,
2026-11-21: "if the 2nd review returns PASS … freeze … execute once") is **satisfied**. Frozen code pinned
at commit **39fd09a**; this freeze seals it. The held-out evaluation runs **exactly once** via
`r2_run_heldout.py --frozen-run`. No method may change after this line.

**Why v2 exists:** the adversarial review demonstrated a first-order **imaging-date batch confound** in
the PN primary arm — behavior between-date η²=0.55, neural η²=0.39, and a pure **date-mean predictor
scores LOO R²=+0.164** (≫ the 0.03 bar) with zero neural modeling. Under plain leave-one-fly-out (LOFO)
a model can "win" on batch alone, and a random mismatched control does not catch it. v2 makes the
**batch-controlled** test primary.

---

## 1. Experimental unit, population, repeated measures (owner step 1) — from verified DATA_AUDIT
- **Unit = individual fly.** The two arms are **disjoint genotypes** (PN=GH146, ORN=Orco) — separate
  analyses, never combined per animal.
- **Primary population = PN calcium, full raw set = 122 flies**, built from raw with the verified
  loader (ORN corr=1.0, PN 0.9998). **QC rule (frozen): drop flies with ≥32/65 features cross-fly-
  imputed** (5 PN) → **primary N=117 PN** (S6: rule stated as the 32/65 count, not a % label).
  Rejecting the paper's n=69 subset stands (only in the anonymized reduced CSV → would force leaky
  precomputed PC scores).
- **Secondary population = ORN calcium = 65 flies; post-QC (≥32/65 rule drops 12) → N=53** (S5). The
  coincidence with the paper's 53-fly figure is **spurious** (paper's 53 = Brp-Short IHC, different
  modality). ORN is a replication arm and **cannot by itself trigger a positive claim** (N4).
- **Repeated measures:** multiple hemisphere/run recordings per fly → **fly is the atomic fold unit**;
  behavior = one scalar/fly (within-fly variance 0).

## 2. Reliability ceiling (owner step 2) — UNKNOWN
No within-protocol behavioral retest exists → ceiling **UNKNOWN**; report **absolute R² only**, never a
"fraction of reliable variance." Persistence (0h–3h) not substituted (non-comparable). (N2: any demo/
figure must not imply the model captures most of the reliable signal.)

## 3. PRIMARY split, features, controls (B2, B1, B3, S4)
**PRIMARY held-out split = leave-one-DATE-out (grouped by `imaging_date`)** for the PN arm. Train on all
other imaging dates; predict every fly of the held-out date. This removes the batch cheat (a held-out
date's flies have **no** date-mates in training). **Plain LOFO is reported only as a SECONDARY,
optimistic upper bound**, explicitly labeled batch-inflated.

**Features (B3 — leakage-safe, MANDATORY):** the held-out test **must NOT** use the `fly_table.csv`
`feat_*` columns (they carry global cross-fly mean imputation + cross-recording solenoid-blank fill =
test→train leakage). A committed, verified **train-fold-only recompute** path is required: for each
fold, re-aggregate every fly from its raw per-recording 507-vectors, select the **frozen 65 columns by
name** (5 glomeruli **DC2, DL5, DM1, DM2, DM3** × 13 odors — identical for PN and ORN; hard-coded, NOT
re-derived by coverage per fold, `data_loader.canonical_feature_names`; equivalence to the paper's
coverage selection is asserted once in `verify_canonical_gloms()`), and fit **fracIn filtering,
per-feature missing-value imputation, standardization, and any PCA on the TRAINING-fold recordings
only**, then apply to the held-out fly.

**Failed-solenoid handling (M2, resolved by empirical check):** the held-out path performs **NO separate
failed-solenoid blanking.** Empirically, failed-solenoid odor entries in the leakage-safe source
(`recording_features.npz`, blank=False) are **present-but-corrupt values, NOT NaN** — their NaN fraction
equals that of non-failed features (PN 0.239, ORN 0.289), i.e. missingness is driven by whether the
glomerulus was segmented, not by solenoid failure. The paper's `_blank_failed_odors` heuristic (used only
inside the loader for the published fly-average reproduction) is a **global, cross-fly, cross-recording,
data-ordering-dependent** operation (per-odor p75 over ALL flies; recording-index 0:88 split) that is
**incompatible with the train-fold-only mandate** and is cosmetic denoising (a non-delivered odor yields
a near-baseline value that, standardized and ridge-regularized, carries no label information; all controls
see the identical feature). The held-out path therefore uses the **raw present per-recording values**
(strictly more conservative; fully determined — no thresholds, no blank-index list), and genuinely missing
(unsegmented-glomerulus) entries are **train-fold-mean imputed**. For **ORN** the paper applies no blanking
at all (`ARM_BLANK[ORN]=False`), so there is nothing to reconcile. The previous `FoldPreprocessor._blank`
dead code and the `blank_feats` config key have been **removed**.

**Verification gate (blank=False — the ACTUAL eval path):** the per-fold pipeline must (i) reproduce a
direct un-blanked fly-average (per-fly nanmean + cross-fly mean imputation of the same blank=False source)
when fit on ALL flies (sanity, both arms, max|diff|<1e-9), **(i-ext)** for ORN — where blanking is a no-op
— ALSO equal the published-verified loader fly-average (external anchor), and (ii) differ for a held-out
fly when that fly is excluded (proves folds are real). Freeze is invalid until this exists.

**Primary model:** ridge (L2) on the ~65-dim features; `alpha ∈ {1e-3,1e-2,1e-1,1,1e1,1e2,1e3}` chosen
by **nested leave-one-date-out CV on training dates only**. Secondary comparators (cannot upgrade the
headline): OLS, per-fold PC-regression.

**Controls, scored on the SAME held-out flies (all REQUIRED):**
1. **Population-mean baseline** — fold-specific training mean. Neural model must beat it.
2. **Within-date MISMATCHED control (B1)** — predict held-out fly *f*'s preference from a **different
   same-(held-out-)date fly's** features (averaged over same-date swaps). Holds date constant, varies
   only individual identity → the **correct individual-specificity null**. Matched must beat it.
3. **Date-mean baseline (S4)** — predict *f* as its leave-it-out **date mean**. Reported mainly under
   the secondary LOFO to quantify batch inflation; under leave-one-date-out it collapses to the
   population mean (no held-out-date info), which is the point. Matched must beat it wherever defined.
4. **Signal-quality-only baseline (S3)** — predict from nuisance covariates alone (ridge on the
   standardized covariates). **Implemented covariate set (m3, frozen):** `n_recordings,
   frac_features_missing, mean_rec_finite_count` (the per-recording finite-feature count averaged over a
   fly's recordings; a continuous signal-quality proxy that supersedes the earlier `n_gloms_matched`,
   which it subsumes — finite-feature count ≈ gloms_matched × odors). Neural model must beat it. This is
   especially load-bearing for **ORN**, where a within-date missingness gradient exists:
   **corr(frac_imputed, preference) = +0.30** (ORN) vs **+0.04** (PN, negligible) — see §5 and the ORN
   result note. ORN cannot by itself trigger a positive claim (N4) and contrast (iii) must clear this
   baseline.

## 4. Primary metric, effect, uncertainty (owner step 3; S1, S2)
- **Metric = pooled leave-one-date-out R²** (S1):
  `R² = 1 − Σ_f (y_f − ŷ_f)² / Σ_f (y_f − ȳ_train(f))²`, `ȳ_train(f)` = fold-specific training mean,
  pooled over all held-out flies. Secondary descriptor: Pearson r(predicted, measured).
- **Primary contrasts — ALL required for a positive (intersection-union, N4):**
  (i) matched neural R² (leave-one-date-out) CI excludes 0 **and** point estimate **≥ 0.03**;
  (ii) matched − **within-date-mismatched** paired Δ CI excludes 0;
  (iii) matched beats the **population-mean, date-mean, and signal-quality-only** baselines.
- **Uncertainty (S2):** **cluster bootstrap resampling imaging-DATES** (primary; per-fly bootstrap
  reported as an optimistic secondary), ≥10,000 resamples, fixed seed. **LOO-dedup rule:** all copies
  of a held-out fly are removed from its training fold within each resample.
- **Reporting (m1, like-for-like):** the within-date-mismatched metric is only defined for flies with a
  same-held-out-date partner (**PN 111 of 117; ORN 51 of 53**). The report MUST print the **N for each
  metric** and ALSO report **matched R² restricted to that partnered subset** (`R2["matched_partnered"]`)
  so the headline matched-vs-mismatched POINT estimates are apples-to-apples. The GO contrast (ii) uses
  the **paired bootstrap Δ** (already matched-pair-restricted), which is unchanged.
- **Execution (M1):** the held-out run is fully determined by the committed driver
  `r2_run_heldout.py`, which loads `recording_features.npz`, applies the frozen QC exclusion, wires the
  frozen config, and calls `run_evaluation` for PN (primary) then ORN (secondary). Default invocation is
  a synthetic-label **dry-run** asserting the glue (QC counts, config, shapes); the real labels enter a
  model ONLY under the director's `--frozen-run` flag, post-freeze.
- **Decision:** GO only if all primary contrasts pass **on the PN arm under leave-one-date-out**.
  Otherwise EXPLORATORY/NEGATIVE with the full table preserved. **Only the PN primary arm can trigger a
  positive claim** (N4); ORN, LOFO, comparators, §8 are secondary and cannot upgrade the headline.

## 5. Confound controls (owner step 4; S3, N3)
- Imaging-date/batch is the primary confound — handled by leave-one-date-out + within-date mismatched +
  date-mean baseline (above). Hemisphere/run removed by fly-level aggregation.
- Nuisance covariates (implemented, m3): `n_recordings, frac_features_missing, mean_rec_finite_count`
  (S3; `mean_rec_finite_count` supersedes `n_gloms_matched`). **ORN missingness channel:**
  corr(frac_imputed, preference) = **+0.30** (ORN) — a non-neural within-date gradient that could lift
  matched>mismatch; mitigated by contrast (iii) (beat signal-quality) and by ORN being non-decisive (N4).
  PN is **+0.04** (negligible). Report the ORN gradient alongside the ORN result.
- **Declared-but-uncontrolled (N3):** sex (de Bivort flies typically isogenic females — state/confirm),
  age/cohort, movement, absolute GCaMP brightness (not in tables). Genotype fixed within arm.

## 6. Reproduction vs new held-out result (owner step 5)
The full-sample reproduction (PN r=+0.45; `REPRODUCTION_NOTE.md`) is **NOT** the held-out result and
**not** evidence of reconstruction capability. The leave-one-date-out test here is the only basis for an
individual-prediction claim.

## 7. No post-hoc tuning (owner step 6)
All choices above fixed by this document; ridge grid via nested leave-one-date-out CV on train dates
only; held-out test computed **once** after freeze + re-review. No method altered after seeing held-out
performance; post-hoc ideas become separately-labeled exploratory follow-ups.

## 8. R5 — reduced-recording-budget sweep (B4; owner step / PRD R5) — FROZEN
Budget axis = **number of glomeruli** used: full **5 → {3, 1}** via **fixed, pre-registered glomerulus
masks** (enumerate all C(5,3)=10 and C(5,1)=5 masks; report mean ± spread over masks = the "repeated
draws"). Secondary budget axis = odor-panel subset (13 → {7, 3} fixed odor masks). For each budget:
per-fly held-out predictions, pooled R², date-cluster-bootstrap CI, and runtime/compute. Goal: does the
individual signal (if any) degrade gracefully, and can a target be reached with fewer measurements.

## 9. Secondary, EXPLORATORY (partial L2 — do not overclaim; N1)
Held-out-**odor** neural-fingerprint generalization: fit an individual model of glomerular responses on
a subset of odors, predict that individual's responses to **held-out odors**; individual-specificity via
the **within-date mismatched** null (B1 applied here too). **This is correlational neural-feature
structure; it cannot distinguish a stable measurement fingerprint from an identified circuit, and the
AL-model anchor is illustrative only. No claim of circuit recovery, causal mechanism, or hidden
biological state** (N1).

## 10. Integrity, preservation, review
Data never committed (`.research_data` gitignored); only code + derived stats + figures. Deterministic;
pinned commit + env recorded at run. **Preserve all results incl. negatives.** **Second independent
adversarial re-review required** on this v2 + the B3 recompute code before freeze, AND an independent
adversarial review of the RESULT before any conclusion is promoted. No public release/outreach w/o owner.

**Scientific note (honest expectation):** because much of the apparent individual signal is carried by
imaging-date batch (date-mean LOFO R²≈0.16), the batch-controlled primary test may show a **much smaller
or null** individual-neural effect. That is a legitimate, informative outcome — it would indicate the
available measurements do not cleanly predict individual preference once batch is controlled, and would
sharpen exactly what a reconstructive study needs. Preserve and report it either way.

---
*Freeze block (SIGNED 2026-11-22): frozen-code-commit=39fd09a, freeze-commit=ac042dc,
re-review-verdict=PASS (R2_RECONFIRM.md), N_PN(post-QC)=117, N_ORN(post-QC)=53,
reliability-ceiling=UNKNOWN, held-out run date=2026-11-22 (executed ONCE). **RESULT: NEGATIVE** on
individual-specificity — matched−within-date-mismatched CI includes 0 (see R2_HELDOUT_RESULT.md).
Independent adversarial review of the result REQUIRED before promotion.*
