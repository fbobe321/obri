# EXP-FLYIND30 · R2 Leakage-Safe Pipeline — Build & Synthetic-Validation Report

**Status:** 🟢 pipeline BUILT and VALIDATED on **synthetic fixtures only**. **The real
primary held-out evaluation was NOT run and the real matched-model held-out R² was
NOT accessed.** Per the owner's pre-registration gate (R2_PREREGISTRATION.md v2,
pending a 2nd independent review before freeze), the real held-out run is
director-only and executes **once** post-freeze. This task implements the B3
train-fold-only recompute path + its verification, which the pre-reg lists as a
freeze prerequisite, and (§4) **closes the 2nd adversarial re-review's
CHANGES-REQUIRED items** (M1 run driver, M2 solenoid doc⇔code, m1–m4).

Deterministic throughout (every RNG seeded). CPU-only, ≤2 threads
(`OMP/OPENBLAS/MKL_NUM_THREADS=2`). sklearn absent on this host → a numpy
closed-form ridge is used (documented in code).

---

## 1. What was built

### 1a. Data layer — leakage-safe per-recording feature source (pre-reg B3)
`data_loader.py` extended with:
- `canonical_feature_names(arm)` — the frozen 65 `glom|odor` columns kept by the
  paper's glom selection (PN gloms **DC2, DL5, DM1, DM2, DM3** × 13 odors; ORN its
  5 high-coverage gloms). Column identity is selected **by name** (a structural/
  anatomical choice fixed in the pre-reg), not by re-running coverage filtering.
- `recording_features_65(arm, blank=False)` — **per-RECORDING raw 65-vectors**,
  NaN preserved, **NO failed-solenoid blanking fill, NO cross-fly imputation**.
- `write_recording_features_npz()` → `.research_data/.../derived/recording_features.npz`
  (gitignored). Contents verified:

  | arm | recordings × feat | flies | dates | raw NaN frac |
  |-----|-------------------|-------|-------|--------------|
  | PN  | 409 × 65 | 122 | 35 | 0.239 |
  | ORN | 208 × 65 | 65  | 16 | 0.289 |

  This is the **only** leakage-safe feature source for the held-out test. The
  `fly_table.csv` `feat_*` columns remain **BANNED** (they bake in global cross-fly
  mean imputation + cross-recording solenoid-blank fill = test→train leakage).

### 1b. Pipeline — `experiments/EXP-FLYIND30/r2_pipeline.py` (functions only; no real-eval main)
- **Fold iterators:** `leave_one_date_out` (PRIMARY, groups by `imaging_date`),
  `leave_one_fly_out` (secondary optimistic/batch-inflated bound).
- **Per-fold preprocessing fit on TRAIN recordings only** (`FoldPreprocessor`):
  failed-solenoid blanking (leakage-safe: pre-registered features → NaN → filled by
  train imputation), fracIn filtering, per-feature **train-mean** imputation,
  standardization, optional PCA. The held-out fly is **re-aggregated from ITS raw
  recordings** and pushed through the frozen train transform.
- **Model:** ridge (numpy), `alpha ∈ {1e-3…1e3}` by **nested leave-one-date-out CV
  on TRAIN dates only** (preprocessing refit inside each nested fold).
- **Controls:** population-mean, within-date **mismatched** (swap held-out fly with
  another same-held-out-date fly, B1), date-mean (S4; collapses to population mean
  under LODO by construction), signal-quality-only (n_recordings,
  frac_features_missing, mean per-recording finite-count, S3).
- **Metrics:** pooled R² = `1 − Σ(y−ŷ)² / Σ(y−ȳ_train(f))²` (S1); Pearson r.
- **Uncertainty:** cluster bootstrap resampling imaging-**DATES**, **10,000**
  resamples, fixed seed, with LOO-dedup (per-fly predictions come from folds where
  the whole date was held out, so a date drawn twice never enters its own training
  fold).
- `run_evaluation(features, labels, dates, fly_ids, config)` returns the full result
  dict. **It was NOT called on the real labels.**

---

## 2. Synthetic-fixture results (the proof of leakage-safety, BEFORE real labels)

`tests/test_r2_pipeline_synthetic.py` — **9 passed** (pytest; was 8, +1 boundary
fixture per m4), bootstrap n=10,000, seed=0. Representative numbers (LODO, pooled
R², 95% date-cluster-bootstrap CI):

| fixture | matched R² [CI] | within-date mismatch R² | Δ(matched−mismatch) CI | verdict |
|---|---|---|---|---|
| **(a) BATCH-ONLY** | −0.068 [−0.395, +0.025] | −0.067 | [−0.014, +0.006] | ✅ no individual effect; CI incl 0 & <0.03; matched≈mismatch (Δ incl 0) |
| **(b) TRUE-INDIVIDUAL** | +0.907 [+0.860, +0.940] | +0.240 | [+0.411, +1.046] | ✅ matched R²>0 (CI excl 0); matched ≫ mismatch (Δ excl 0); beats date-mean & signal-quality |
| **(c) NULL** | −0.007 [−0.048, +0.032] | −0.057 | [−0.005, +0.103] | ✅ no false positive (CI incl 0) |
| **(f) NEAR-0.03 BOUNDARY (m4)** | +0.038 [−0.260, +0.214] | −0.010 | — | ✅ point clears 0.03 yet CI incl 0 → GO contrast (i) correctly does NOT fire at ~14-date power |
| **(d) LEAKAGE-TRAP** | correct **−0.243** | — | — | ✅ planted self-signal does NOT leak through train-fold recompute |
| (d) same, deliberately leaky self-imputation | **+0.984** | — | — | (trap has teeth: a self-referential recompute WOULD recover it) |

**Fixture details:**
- **(a) BATCH-ONLY** — `labels = f(imaging_date) + noise`; neural features =
  `g(date) + per-fly noise`, **no within-date individual→label link**. This is THE
  confound/leakage test that broke v1 (date-mean LOFO R²≈0.16). Under LODO the
  pipeline correctly reports **no** individual effect and matched≈within-date-
  mismatched. A sanity sub-check confirms the batch is really present (secondary
  LOFO date-mean R² > LODO date-mean R²=0).
- **(b) TRUE-INDIVIDUAL** — `labels = h(within-date individual neural component) +
  batch + noise`. Pipeline recovers it: matched R² CI excludes 0 and matched beats
  the within-date mismatched null and all required baselines.
- **(c) NULL** — random labels → CI includes 0, no false positive.
- **(d) LEAKAGE-TRAP** — a signal planted ONLY in each fly's own imputation channel
  (an always-missing feature that, if filled from the fly's own label-correlated
  statistic, would leak). The **train-fold-only recompute leaves matched R²
  unaffected** (≈ null); a deliberately self-referential recompute inflates it to
  +0.98, proving the trap is potent and the correct path neutralizes it.
- **Core unit property** (`test_train_fit_independent_of_heldout_fly`): corrupting
  the held-out fly's raw values by 1e6 changes **none** of the train-fit statistics
  (`impute_mean_`, `mu_`, `sd_`, `keep_`, train aggregate) — the held-out fly cannot
  influence its own fold's fit.

### Verification gate (e) — REAL FEATURES ONLY (no labels, no neural→behaviour)
`test_e_preproc_reproduces_loader_flyaverage_on_all_flies[PN|ORN]`:
- (i) Per-fold preprocessing fit on **ALL flies** reproduces the loader's fly-average
  **exactly** (max|diff| < 1e-9, both arms) — sanity that feature construction is
  faithful. (Confirmed independently: blanked 65-column selection → per-fly nanmean
  → cross-fly imputation == `data_loader.fly_average`, max|diff| = 0.)
- (ii) When a fly is **held out**, the train-fold imputation mean and standardization
  move and the held-out fly's transformed vector changes → **folds are real**. (Note
  a subtle, correct property surfaced here: a fly's *imputed* values are invariant to
  its own inclusion because `nanmean` ignores its own NaNs — i.e. imputation itself
  does not leak; fold-realness is therefore demonstrated through the train-dependent
  standardization.)

This gate touches only the feature pipeline; it never reads behavioural labels or
computes any neural→behaviour R². A guard test
(`test_z_no_real_label_evaluation_in_this_file`) statically asserts the real label
identifier never appears in the test file.

---

## 3. Scope / integrity statement

- **The real primary held-out evaluation was NOT run.** `run_evaluation` was executed
  on synthetic fixtures only. The real **matched-model held-out R² was never
  computed or viewed.**
- The design is **not frozen** (pending the 2nd independent adversarial re-review of
  v2 + this B3 recompute code). Running the real held-out test now would violate the
  owner's pre-registration gate.
- Derived data (`recording_features.npz`) stays **gitignored** and md5-upstream;
  only code + this report + tests are to be committed.

---

## 4. Second adversarial re-review (`R2_REREVIEW.md`) — CHANGES-REQUIRED closure

Verdict was CHANGES-REQUIRED (no BLOCKER, no leakage). All required items closed; design re-confirmable.

**M1 — committed run driver + QC.** Added `experiments/EXP-FLYIND30/r2_run_heldout.py`: the single
artifact that fully determines the "run once". It loads `recording_features.npz`, applies the **FROZEN QC
exclusion** (per-fly own-missingness, label-free: drop flies with ≥32/65 features missing in their own
recording aggregate), wires the frozen config (fold=lodo, ridge grid 1e-3..1e3, within-date mismatched +
population/date/signal-quality baselines, date-cluster bootstrap 10k seed 0), and calls `run_evaluation`
for PN (primary) + ORN (secondary). It is **guarded**: default invocation is a **dry-run on SYNTHETIC
labels only** that asserts the glue (QC counts, config wiring, output shapes, per-metric Ns) **without
reading the real behaviour**; the real labels enter a model ONLY under the director's `--frozen-run` flag.
Verified QC drops exactly **5 PN (122→117)** and **12 ORN (65→53)**; no fly sits near the 32 boundary
(all dropped flies have 39 or 52 missing). No improvised glue left to the director.

**M2 — failed-solenoid doc⇔code mismatch RESOLVED (decision + evidence).** *Empirical determination:*
failed-solenoid odor entries in `recording_features.npz` (blank=False) are **present-but-corrupt values,
NOT NaN** — their NaN fraction equals that of non-failed features (PN **0.239**, ORN **0.289**), i.e.
missingness tracks glomerulus segmentation, not solenoid failure. The paper's `_blank_failed_odors` (used
only inside the loader for the published reproduction) overwrites ~**1132** present PN values via a
**global cross-fly p75 threshold + complementary-panel mean** (recording-index 0:88 split) — for ORN it
changes **0** entries (`ARM_BLANK[ORN]=False`). *Decision:* the held-out path performs **NO separate
blanking**: it is a global cross-fly operation incompatible with the train-fold-only mandate (B3) and is
cosmetic denoising (a non-delivered odor gives a near-baseline value that, standardized + ridge-
regularized, carries no label info; all controls see the identical feature). Using the raw present value is
**strictly more conservative** and **fully determined** (no thresholds, no blank-index list). Accordingly:
`FoldPreprocessor._blank` and the `blank_feats` config key are **removed** (dead code), the pre-reg §3/B3
now states this explicitly, and the verification gate **test_e now validates the ACTUAL eval path
(blank=False)**: FoldPreprocessor on all flies reproduces a direct un-blanked fly-average (both arms,
max|diff|<1e-9) and — since ORN blanking is a no-op — ALSO equals the published-verified loader fly-average
for ORN (external anchor).

**m1 — like-for-like matched/mismatch + per-metric N.** `run_evaluation` now returns `n_per_metric` and
`R2["matched_partnered"]` (matched R² restricted to the partnered subset that the within-date-mismatched
metric is defined on: **PN 111/117, ORN 51/53**). The paired-bootstrap Δ decision still uses matched pairs.

**m2 — hard-coded canonical glomeruli.** `canonical_feature_names` now returns the **hard-coded** 5 gloms
**DC2, DL5, DM1, DM2, DM3 × 13 odors** (glom-major) instead of re-deriving by coverage, removing the
appearance of data-dependent selection. `verify_canonical_gloms()` confirms hard-coded == coverage for
**both** arms (identical set + order); the regenerated npz and the published verification are unchanged
(ORN max|diff|=4.9e-15, PN r=0.99980).

**m3 — signal-quality covariates + ORN channel.** The pre-reg S3/§5 now names the **implemented** covariate
set `n_recordings, frac_features_missing, mean_rec_finite_count` (the last supersedes `n_gloms_matched`),
and documents **corr(frac_imputed, preference) = +0.30 (ORN)** vs **+0.04 (PN)** explicitly.

**m4 — boundary fixture.** Added `test_f_near_threshold_boundary_behaves` (weak effect, matched R²≈+0.038):
the point estimate clears 0.03 while the CI still includes 0, so GO contrast (i) correctly does not fire —
the decision-boundary regime of the real ~14-date PN arm.

**m5/m6 (hardening):** `rp._fly_to_date` is now invoked by the driver's QC wiring (no longer a dead
safeguard); `test_train_fit_independent_of_heldout_fly` retained but not relied on as the primary leak
proof (test_e(ii) + the 1e6-corruption invariance carry that).

**Integrity:** the real primary held-out evaluation was **NOT** run; the real matched-model held-out R²
was **not** computed or viewed. No real behavioural labels were passed to any model (the driver's dry-run
uses synthetic labels; real labels are read only behind `--frozen-run`). Synthetic pytest: **9 passed**.

---

## 5. Files & exact `git add` list for the director (code + md + tests only)

```
git add experiments/EXP-FLYIND30/data_loader.py \
        experiments/EXP-FLYIND30/r2_pipeline.py \
        experiments/EXP-FLYIND30/r2_run_heldout.py \
        experiments/EXP-FLYIND30/tests/test_r2_pipeline_synthetic.py \
        experiments/EXP-FLYIND30/R2_PREREGISTRATION.md \
        experiments/EXP-FLYIND30/R2_PIPELINE_REPORT.md \
        experiments/EXP-FLYIND30/R2_REREVIEW.md
```

**Do NOT add** `.research_data/odor_individuality/derived/recording_features.npz`
(or any `.research_data/**`) — gitignored by design.
```
# regenerate the derived feature source locally (deterministic):
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 \
  .venv/bin/python experiments/EXP-FLYIND30/data_loader.py
# run the synthetic validation suite:
OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 \
  .venv/bin/python -m pytest -q \
  experiments/EXP-FLYIND30/tests/test_r2_pipeline_synthetic.py
```
