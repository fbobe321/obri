# EXP-FLYIND30 · R2 SECOND Independent Adversarial Re-Review (pre-freeze, v2 + B3 code)

**Reviewer role:** second, independent adversary. Mandate: try to BREAK the v2 frozen-candidate
design AND its code (`r2_pipeline.py`, `data_loader.py`, synthetic tests). Assume defects until proven
otherwise. **No real primary held-out evaluation was run; the real matched-model held-out R² was never
computed or viewed.** Read-only checks + the synthetic pytest only.

**What I did:** line-by-line read of `r2_pipeline.py` / `data_loader.py` / the synthetic tests; ran the
synthetic suite (**8 passed**, bootstrap n=10k, seed=0); re-ran a fixture twice to confirm bit-identical
determinism; probed the real **feature/date STRUCTURE only** (flies-per-date, singleton dates, per-fly
missingness, QC interaction) from the gitignored npz — **no labels passed to any model**.

---

## Headline

The v1 BLOCKER (imaging-date batch confound + ineffective random mismatched control) is **genuinely
fixed in code**, not just in prose. Leave-one-DATE-out is the primary iterator, the mismatched null is
within-date, all preprocessing is fit on train recordings only, the held-out fly is re-aggregated from
its own raw recordings, and `fly_table.csv` `feat_*` is never read by the pipeline. I found **no
residual neural→behaviour leakage** in the core pipeline and the synthetic fixtures are **real, not
vacuous**. However, the *runnable artifact that actually produces the held-out result does not exist in
committed code* (no driver; QC not implemented), and the eval path's preprocessing **disagrees with the
pre-registration** (solenoid blanking is silently omitted). Those are freeze-blocking in the sense that
the single post-freeze run is **not fully determined by frozen code** today. Verdict: **CHANGES-REQUIRED**
— no BLOCKER, but two MAJORs must close before the director freezes.

---

## Attack item verdicts (the 5 required)

**1. Were the first review's must-fixes actually implemented in CODE?** — **YES, all verified.**

| fix | implemented? | where / evidence |
|---|---|---|
| **B1** within-date mismatched null | ✅ | `run_evaluation` L431–440: `same_date = [g in test_flies, g!=f, fly_date[g]==fly_date[f]]`; predicts `y_f` from other **same-held-out-date** flies via the train model. Correctly LODO-scoped (under LOFO `test_flies={f}` → undefined, intended). |
| **B2** LODO = PRIMARY fold iterator | ✅ | `default_config fold="lodo"`; `leave_one_date_out` groups by `imaging_date`, held-out date has NO date-mates in train. LOFO is the secondary bound only. |
| **B3** train-fold-only recompute; fly re-aggregated from raw; `feat_*` unused | ✅ | `FoldPreprocessor.fit` uses `train_features_rec` only; `transform_fly` re-aggregates ONE fly from its own recordings; pipeline consumes the raw npz (`recording_features.npz`), never `fly_table.csv`. Confirmed: pipeline has zero references to the `feat_*` columns; grep shows `run_evaluation` is only ever called on synthetic labels. |
| **S1** pooled R², fold-specific train mean | ✅ | `pooled_r2(y, yhat, ybar_train)`; `ybar_train=mean(train-fold labels)`. Empirically pop-mean baseline R²=**exactly 0** (num=den), as it must. |
| **S2** date-cluster bootstrap + LOO-dedup | ✅ | `cluster_bootstrap_r2` resamples **dates**; predictions are precomputed from whole-date-held-out folds, so a date drawn twice never enters its own training fold (dedup is structural, correct). |
| **S4** date-mean baseline | ✅ | Implemented; under LODO `dmates` is empty (no train fly shares the held-out date) → collapses to pop-mean → R²=0. Confirmed empirically. This is the correct, intended behaviour. |
| **S3** signal-quality baseline | ⚠️ mostly | Implemented (ridge on nuisance covariates), but covariate set drifts from pre-reg (see MINOR-3). |

**2. Residual leakage in the code?** — **None found in the core pipeline.**
- `FoldPreprocessor.fit` fits `keep_`, `impute_mean_`, `mu_/sd_`, PCA on TRAIN recordings only.
  `run_evaluation` default `stats_fit="train"` → `fit_idx = train_idx` (the `"all"` branch is a
  tests-only leak demo). The held-out fly is never in any fit set.
- Nested alpha selection (`_choose_alpha`) operates only on train recordings/dates; its inner
  preprocessor is refit per inner fold; the outer test fold is never seen.
- Quality covariates: `Qtr`/`qmu`/`qsd` from train only; the test fly's `Qf` uses its own recordings +
  train standardization. No leak.
- Held-out fly re-aggregated from its own raw recordings; no cross-fly fill (`impute` uses the TRAIN
  column mean, `self_oracle` path is tests-only). Imputation of an all-NaN kept feature falls back to 0.
- No global statistic is fit on the full set before folding **inside the pipeline** (one label-free
  column-selection caveat lives in the loader — MINOR-2).
- Empirically: corrupting the held-out fly by 1e6 leaves every train-fit stat unchanged
  (`test_train_fit_independent_of_heldout_fly`); determinism is bit-identical across two runs.

**3. Are the synthetic fixtures real or vacuous?** — **Real; they exercise the true code paths.**
- (a) BATCH-ONLY is genuinely batch-structured (`date_lab`/`date_pat` per date; label carries date
  only, features carry date + per-fly). Under LODO the pipeline correctly reports no individual effect
  (matched −0.07, CI incl 0, matched≈mismatch) AND a sanity sub-check confirms the batch is really there
  (secondary LOFO date-mean R² > LODO date-mean R²=0). This directly reproduces and catches the v1 break.
- (b) TRUE-INDIVIDUAL plants a within-date individual→label link and it is recovered with the full
  conjunction (CI excl 0, matched≫mismatch, beats all baselines).
- (c) NULL → no false positive.
- (d) LEAKAGE-TRAP has **teeth**: the self-referential imputation recovers the planted label (+0.98)
  while the correct train-fold path stays null (−0.24), Δ>0.4 — a potent, non-vacuous trap.
- (e) VERIF GATE (real features, no labels): per-fold preproc fit on ALL flies reproduces the loader
  fly-average to <1e-9, and differs when a fly is held out. Both arms pass.
- Thresholds are not loose enough to pass trivially on a broken pipeline (the (a)/(c) point estimates
  sit well inside the bars; (b)/(d) are large separations).

**4. Could the pipeline STILL manufacture a misleading individual-positive on real data?** — **Low risk
for the PRIMARY PN arm; the design is conservative.** Analysis:
- The decisive defense is the **conjunction** (matched R²≥0.03 AND matched−within-date-mismatch Δ CI
  excl 0 AND matched beats pop/date/quality). A date-level neural→behaviour map that generalises across
  dates would lift matched R² but gives model(f)≈model(g) for same-date flies → Δ≈0 → contrast (ii)
  fails. So date-level signal alone cannot trigger GO. Correctly implemented.
- The within-date mismatched control is **conservative, not anti-conservative**: because it averages the
  model's predictions over the OTHER same-date flies, under the null its prediction is *less* noisy than
  the matched one (variance σ²/(k−1) vs σ²), so Δ is biased **negative** under no individual signal. It
  does not fabricate matched>mismatch from feature noise.
- Small-N / few-flies-per-date regime (verified structure): PN 35 dates, flies/date
  {1:5, 2:6, 3:6, 4:10, 5:3, 6:3, 7:2}; ORN 16 dates. This is genuinely thin for the date-cluster
  bootstrap and the Δ test (MINOR-1, MINOR-4) — the honest risk is **under-power / a wide CI**, i.e. a
  false *negative* or an indeterminate result, not a false positive. The pre-reg already warns the
  primary may be null; that is the correct expectation.
- Residual false-positive channel: **ORN** `corr(frac_imputed, preference)=+0.30` — a within-date
  missingness gradient could drive matched>mismatch via a non-neural artifact. Mitigated by contrast
  (iii) (beat the signal-quality baseline) and by ORN being unable to trigger a positive (N4). For **PN**
  the same corr is ≈+0.04 → negligible. See MINOR-3.

**5. New issues the first review missed.** — See MAJOR-1/2 and MINOR-1/2/3/5/6 below (run driver + QC
absent; blanking omitted vs pre-reg; matched-vs-mismatch metric computed over different fly subsets;
global label-free column selection; near-tautological unit test; unused `_fly_to_date` safeguard).

---

## Findings (prioritized)

### BLOCKER
None. No residual leakage, no vacuous fixture, no route to a batch-manufactured false individual positive
in the PN primary arm.

### MAJOR

**M1 — The held-out run is NOT fully determined by frozen code: no committed run driver, and the QC
exclusion (≥32/65) is unimplemented.**
Concrete: `run_evaluation` is called **only** on synthetic labels (grep-confirmed). There is no committed
code that (a) loads `recording_features.npz`, (b) applies the pre-registered QC drop (flies with ≥32/65
features missing → PN 122→117, ORN 65→53), (c) selects the arm, (d) maps `fly_index`→fold unit and
`imaging_date`→group key, and (e) calls `run_evaluation` with the frozen config. Today a director
"running once" would have to **improvise** this glue post-freeze — reintroducing exactly the researcher
degrees-of-freedom (which flies, which blank/fracin, which arm first) the pre-registration exists to
remove. The QC statistic is itself fine (per-fly own-missingness, label-free, verified: 5 PN / 12 ORN
dropped), but it lives only in prose.
Remedy: commit the exact runner (arm loop + QC filter + config + npz→args wiring) so the single run is
reproducible from frozen code; re-confirm it is leakage-safe. No freeze until this exists.

**M2 — Pre-registration/implementation MISMATCH on failed-solenoid blanking; the eval path performs NO
blanking, and `FoldPreprocessor._blank` is dead code in the primary path.**
Concrete: pre-reg §3/B3 lists "failed-solenoid **blanking**, fracIn filtering, imputation,
standardization, PCA" as the train-fold recompute. But the leakage-safe source is written `blank=False`
(raw, no blanking) and `default_config` sets `blank_feats=()`, so `_blank` is a no-op and **no solenoid
blanking is applied in the held-out path**. The verification gate (test_e) feeds `blank=True` features —
so it validates a DIFFERENT feature construction than the eval path will use. The pre-reg also never
enumerates which 65-space indices are the failed solenoids, so `blank_feats` could not be set
reproducibly even if desired.
This is leakage-safe and more conservative (raw NaN → train-mean imputed), so it is not a correctness
leak — but code and the frozen-candidate doc disagree about what preprocessing runs, which is
unacceptable at freeze.
Remedy: pick one and freeze it: either (a) amend the pre-reg to state "no solenoid blanking in the
held-out path (raw NaN imputed from train mean; leakage-safe, conservative)" and note `_blank` is unused,
or (b) enumerate the blank feature indices and wire them into the frozen config. Make doc ⇔ code agree.

### MINOR

**m1 — Matched R² and within-date-mismatched R² point estimates are pooled over DIFFERENT fly subsets.**
`R2["matched"]` pools over all post-QC flies (PN 117); `R2["within_date_mismatched"]` pools only over
flies with a same-date partner (PN **111** — 6 orphans: 5 pre-existing singleton dates + **1 newly
orphaned by QC**, verified; ORN 2 orphans). The GO contrast (ii) uses the **bootstrap paired Δ**, which
is correctly restricted to the partnered subset (`mok`), so the *decision* is safe — but the headline
matched-vs-mismatch comparison in the report table is apples-to-oranges.
Remedy: additionally report matched R² restricted to the partnered subset, and print N for each metric,
so the matched>mismatch comparison is like-for-like.

**m2 — The 507→65 column identity is selected by coverage over ALL flies (global, label-free).**
`canonical_feature_names`/`fly_average` pick the kept 65 via fracIn coverage computed on all recordings,
then freeze them once into the npz (constant across folds, not refit per fold, unsupervised). Defensible
as a structural/anatomical choice and the leakage is negligible, but it is a global op whose appearance
is avoidable.
Remedy: hard-code the frozen 5 glomerulus names (PN: DC2, DL5, DM1, DM2, DM3) + 13 odors rather than
re-deriving by coverage, removing even the appearance of data-dependent selection.

**m3 — Signal-quality covariate drift + ORN missingness channel.** The quality baseline uses
`(n_recordings, frac_features_missing, mean_rec_finite_count)`; pre-reg S3 named `n_gloms_matched` (now
replaced by `mean_rec_finite_count`). Align, or amend the pre-reg. Separately, ORN
`corr(frac_imputed, preference)=+0.30` is a non-neural within-date channel that could lift
matched>mismatch; mitigated by contrast (iii) and by ORN being non-decisive (N4), negligible for PN
(+0.04). Report the ORN missingness↔preference gradient alongside the ORN result.

**m4 — Fixtures validate only the EXTREMES (null≈0, strong≈0.9), not the near-threshold regime where the
real PN decision will be made.** No fixture tunes the true effect to R²≈0.03–0.06 to confirm the CI /
`min_effect` machinery behaves at the decision boundary with ~35 dates. Add a borderline-effect fixture.
Non-blocking (correctness is fine; this is coverage).

**m5 — `test_train_fit_independent_of_heldout_fly` is near-tautological.** It fits only on `train_idx`,
so it cannot by construction see `test_idx`; it does not exercise `run_evaluation`'s `fit_idx` branch.
The real leak-safety is better evidenced by test_e(ii) and the 1e6-corruption invariance. Keep, but do
not rely on it as the primary leak proof.

**m6 — `_fly_to_date` cross-date consistency check is defined but never invoked** (`run_evaluation` takes
`fly_date` from the first recording). Harmless because `fly_id` embeds the date, but it is a dead
safeguard; either invoke it or drop it. Also note LODO silently `continue`s on empty folds and singleton
dates yield NaN mismatch (handled) — fine, just document.

---

## What the implementation gets right (for the director's ledger)
- LODO genuinely removes the batch cheat: fixture (a) confirms matched≈0 under pure batch, while LOFO
  date-mean inflates — the v1 defect is reproduced and caught.
- The within-date mismatched control is conservative (averaging biases Δ negative under the null); the
  intersection-union conjunction correctly requires individual-level, not date-level, signal.
- Train-fold recompute is real: pop-mean baseline R²=0 by construction, held-out fly cannot influence its
  own fold's fit (1e6 invariance), leakage-trap fires (+0.98 leaky vs −0.24 correct), `feat_*` unused.
- Deterministic (bit-identical across runs); bootstrap resamples dates with structural LOO-dedup;
  date-mean collapses to pop-mean under LODO exactly as intended.
- Claim boundary, reliability-ceiling UNKNOWN, ORN-non-decisive, preserve-negatives all carried into v2.

---

## FINAL VERDICT: **CHANGES-REQUIRED**

No BLOCKER and no residual leakage; the fixtures are genuine and the v1 confound is correctly neutralised.
But the design+implementation may **not** be frozen yet, because the single post-freeze run is not fully
determined by committed code:
1. **M1** — commit the exact held-out run driver incl. the QC filter, arm loop, fold-unit/group-key
   wiring, and frozen config (currently `run_evaluation` is only ever run on synthetic labels).
2. **M2** — resolve the pre-reg ⇔ code mismatch on solenoid blanking (eval path omits it); make the doc
   and the frozen config agree, and (if blanking is kept) enumerate the blank indices.
Recommended before freeze: **m1** (like-for-like matched/mismatch subset + per-metric N), **m2** (hard-code
the 5 glom names), **m3** (align quality covariates / disclose ORN missingness). m4–m6 are hardening.

Close M1 and M2 (and ideally m1–m3) and re-confirm, and this converts to PASS. The director should freeze
only on PASS.

---
*Reviewer ran the synthetic pytest and read-only structural probes only. No real held-out prediction,
no real matched-model held-out R², and no behavioural labels were passed to any model. Derived data
(`recording_features.npz`) remains gitignored.*

```
git add experiments/EXP-FLYIND30/R2_REREVIEW.md
```
