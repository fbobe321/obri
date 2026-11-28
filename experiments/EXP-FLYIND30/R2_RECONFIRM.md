# EXP-FLYIND30 · R2 FINAL FREEZE RE-CONFIRMATION (3rd pass, independent)

**Reviewer role:** independent re-confirmer. **Narrow mandate:** verify that the SECOND re-review's
blocking items (`R2_REREVIEW.md`: MAJORs M1, M2 + minors m1–m6) are now genuinely closed **in the
committed code** (commit `39fd09a`), that the repair introduced **no new leakage/defect**, and give a
freeze verdict. I did **not** re-litigate already-accepted v2 design choices, did **not** run the real
held-out evaluation, and did **not** pass any real behavioural label to any model.

**What I ran (read-only + safe):** `git` provenance checks; synthetic pytest (**9 passed**); the driver
**default dry-run** (synthetic labels only); `verify_canonical_gloms()`; an independent NaN-fraction probe
of the gitignored npz (no labels read); and a line-level diff audit of the repair commit. All 7 reviewed
files are **tracked and committed with zero uncommitted diff** (verified) — this review is against frozen
committed code, not a dirty tree.

---

## Per-item verdict

### M1 — committed run driver + frozen QC — **CLOSED**
`r2_run_heldout.py` is committed and fully determines the single run:
- Loads `recording_features.npz` (the leakage-safe blank=False source) via `load_arm_features`, which
  returns **only** features / fly_index / imaging_date — **no label field is read in the QC/fold-wiring
  path**.
- Applies the **FROZEN QC** (`apply_qc`): per-fly own-missingness, label-free (`rp._nanmean` over the
  fly's own recordings); drop if ≥32/65 missing. Exact counts are **hard-asserted** against frozen
  constants (`EXPECTED_POST_QC`, `EXPECTED_QC_DROP`, `EXPECTED_PARTNERED`) — the run self-checks.
- Wires the frozen config (`frozen_config` + `assert_frozen_config`: fold=lodo, ridge grid 1e-3..1e3,
  nested_cv, impute=train_column_mean, stats_fit=train, n_boot=10000, seed=0, min_effect=0.03) and calls
  `run_evaluation` for PN (primary) then ORN (secondary).
- **Guarded:** default = synthetic dry-run; the real `*_behavioral_preference` array is read at **exactly
  one place** (line 215, inside `frozen_run`), reachable **only** under `--frozen-run`. Grep confirms that
  is the sole `behavioral_preference` reference in the driver.

**Dry-run executed (default):** QC = **PN 117 / ORN 53**; dropped **5 / 12**; all dropped flies have
39 or 52 missing (none near the 32 boundary); partnered **111 / 51**; glue PASS; `real held-out run NOT
executed`. No real labels touched.

### M2 — failed-solenoid resolution — **CLOSED (acceptable, leakage-safe, conservative, fully determined)**
- **Empirical claim independently reproduced:** failed-solenoid odor columns (1-based odors 2,6,9,10,12)
  have **the same NaN fraction as all other columns** — PN 0.239 / 0.239, ORN 0.289 / 0.289. Missingness
  is driven by whether a glomerulus was segmented (whole-glom NaN), **not** by solenoid failure. So the
  failed-solenoid entries are **present-but-corrupt, not NaN** — exactly the pre-reg §3 claim.
- **Judgement on the resolution:** "held-out path does NO blanking; raw present values pass through
  unchanged; only genuinely-missing (unsegmented-glomerulus) entries are train-fold-mean imputed" is an
  **acceptable** resolution — and I consider it *preferable* to requiring train-fold-only blanking. The
  loader's `_blank_failed_odors` is an irreducibly **global, cross-fly, cross-recording, data-ordering-
  dependent** operation (per-odor p75 over all flies; recording-index 0:88 split); it cannot be made
  train-fold-local without redefining it. Passing the raw present value instead is **strictly more
  conservative** (a non-delivered odor → near-baseline value that, standardized + ridge-regularized,
  carries no label info; every control sees the identical feature) and **fully determined** (no
  thresholds, no blank-index list the pre-reg never enumerated). Leakage-safe: no cross-fly statistic
  enters the held-out feature.
- **Dead code removed:** `grep` finds **no** `_blank` / `blank_feats` in `r2_pipeline.py`; the repair diff
  deletes the `_blank` method, both its call sites (`fit`, `transform_fly`), and the `blank_feats` config
  key. Because `blank_feats` defaulted to `()`, `_blank` was already a no-op in the primary path, so the
  removal is **behavior-preserving** (no numeric change) — it only eliminates the doc⇔code divergence.
- **test_e now validates the actual blank=False path:** `test_e_preproc_reproduces_loader_flyaverage_on_all_flies`
  builds its reference from `recording_features_65(arm, blank=False)` and asserts FoldPreprocessor
  reproduces it <1e-9 (both arms), with an ORN external anchor to the published loader fly-average
  (blanking is a no-op for ORN). Passes.
- Pre-reg §3/B3 and the pipeline-report §4 now state the no-blanking decision explicitly → **doc ⇔ code
  agree.**

### m1 — per-metric N + matched_partnered — **CLOSED**
`run_evaluation` returns `n_per_metric` and `R2["matched_partnered"]` (matched R² restricted to the
partnered subset the within-date-mismatched metric is defined on). Dry-run asserts
matched=117 / matched_partnered=within_date_mismatched=111 (PN) and 53 / 51 (ORN). The paired-bootstrap Δ
decision is unchanged. Pre-reg §4 documents like-for-like reporting + per-metric N.

### m2 — hard-coded canonical gloms + verify — **CLOSED**
`CANONICAL_GLOMS = (DC2, DL5, DM1, DM2, DM3)`; `canonical_feature_names` selects by name (no per-fold
coverage fit). `verify_canonical_gloms()` → **match=True for both arms** (identical set + order),
reproduced here. The npz on disk was regenerated under this selection.

### m3 — covariate set + ORN missingness channel — **CLOSED**
`QUALITY_COLS = (n_recordings, frac_features_missing, mean_rec_finite_count)`; pre-reg S3/§5 names the same
implemented set (`mean_rec_finite_count` supersedes `n_gloms_matched`) and documents
corr(frac_imputed, preference) = **+0.30 (ORN)** vs **+0.04 (PN)**.

### m4 — near-0.03 boundary fixture — **CLOSED**
`test_f_near_threshold_boundary_behaves` (weak effect, matched R²≈+0.038): point clears 0.03 while the
date-cluster-bootstrap CI still includes 0, so GO contrast (i) correctly does **not** fire at ~14-date
power. Part of the 9 passing tests.

### m6 — `_fly_to_date` wired — **CLOSED**
`rp._fly_to_date([...], date_keep)` is invoked in the driver's `prepare_arm` (cross-date consistency
safeguard now live, not dead).

*(m5 was advisory — keep but don't rely on the near-tautological test; no action required. Not blocking.)*

---

## New-defect check — **NONE FOUND**
Full line-level audit of the repair commit (`39fd09a`):
- **`r2_pipeline.py`** changes = (a) doc comment, (b) dead-code removal of `_blank`/`blank_feats`
  (behavior-preserving no-op, shown above), (c) the m1 **post-fold reporting** block (`matched_partnered`
  + `n_per_metric`), computed on already-produced `per_fly` arrays with no effect on training or
  predictions. **No change** to `leave_one_date_out`, `leave_one_fly_out`, `_choose_alpha` (nested-CV),
  `cluster_bootstrap_r2`, the within-date-mismatched (`same_date`) logic, or the `fit_idx`/`train_idx`
  fold split. The leave-one-date-out / within-date-mismatched / bootstrap logic the 2nd review validated
  is **untouched**.
- **`data_loader.py`** changes = m2 only (hard-coded `CANONICAL_GLOMS`, `verify_canonical_gloms`,
  `_coverage_feature_names` legacy reference). The eval source remains `blank=False` (raw, NaN preserved).
- **`r2_run_heldout.py`** is new glue that wraps the unchanged `run_evaluation`. Its QC is **label-free,
  per-fly, applied before folding** — a pre-registered fixed filter, not leakage. The real-label read is
  firewalled behind `--frozen-run`.
- Fold logic + nested-CV remain **train-only** (`stats_fit="train"` → `fit_idx=train_idx`; nested alpha
  search operates on train dates only). Spot-check + synthetic leakage-trap (correct −0.243 vs leaky
  +0.984) and 1e6-corruption invariance all still pass. **pytest: 9 passed.**

---

## FINAL VERDICT: **PASS — freeze-ready**

No unresolved BLOCKER or MAJOR. Both 2nd-review MAJORs (M1 run driver + QC; M2 solenoid doc⇔code) are
genuinely closed in committed code, all minors m1–m4 and m6 are closed, and the repair introduced no new
leakage or defect — the validated leave-one-date-out / within-date-mismatched / date-cluster-bootstrap /
nested-CV machinery is unchanged and remains train-only. The single post-freeze held-out run is now fully
determined by frozen committed code and is firewalled from real labels until `--frozen-run`.

The director may freeze and execute the single irreversible held-out evaluation
(`r2_run_heldout.py --frozen-run`). **No held-out outcome was accessed in this re-confirmation; no real
behavioural label was passed to any model.** Derived data (`recording_features.npz`) remains gitignored.

```
git add experiments/EXP-FLYIND30/R2_RECONFIRM.md
```
