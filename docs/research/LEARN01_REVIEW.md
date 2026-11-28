# LEARN01 — INDEPENDENT REVIEW (OBRI PRD v2.3 §7/§11)

**Reviewer:** OBRI Independent Reviewer (did NOT implement EXP-LEARN01) · **Date:** 2026-11-17 ·
**Target:** EXP-LEARN01 biological learned-state checkpoint recovery (DANDI 001425 BraiDyn-BC) ·
**Verdict reviewed:** "NEGATIVE / DATA-LIMITED — no persistent learned-state checkpoint recoverable
at this mesoscale/N-limited design." · **Director status:** PENDING REVIEW.

## Bottom line
**The NEGATIVE STANDS as an honest, non-overclaimed result, but it needs a small REFRAMING.**
The headline is best stated as **an uninformative-null on the held-out *prediction* arm (the target —
day-level success rate — is near-unpredictable; every absolute R²≤0) layered on top of genuine
*structural* evidence that the resting latent is drift-dominated (it tracks day-index, and a UV
isosbestic surrogate matches it).** Both are true; the write-up leans too hard on the two
discriminators (b session-index decoy, c subject-specificity) that are *weakened* precisely by the
weak target, and under-weights the two that survive it (a curve-shape, d UV-drift). One real
implementation defect (discriminator **a** uses an unfair signed-vs-absolute correlation reduction)
biases that discriminator toward FAIL, but does **not** flip the overall verdict, which rests
independently on `beats_base = False` (bootstrap CI entirely below 0). No BLOCKER. **Two MAJOR**
(reframing of b/c as near-vacuous; discriminator-a asymmetry). No mind-upload / engram / synaptic
creep — evidence-ceiling honesty is **OK**.

---

## Check 1 — Is the NEGATIVE real, or an artifact? **MAJOR (reframe), not a defect**
- **Verified myself:** all absolute R² in both schemes are ≤0 — later-in-time BASE −0.317 / WITH −0.404;
  LOSO BASE −0.0099 / WITH −0.0215 / DECOY +0.0139 / UV −0.0389 / STATE-only −0.0562
  (`result_learn01.json` lines 427–496, recomputed). **No model beats the mean.** The day-level
  success-rate target is essentially unpredictable from these features.
- **Consequence for the discriminator battery:** when nothing predicts the target, the comparison
  "decoy (+0.014) out-predicts learned-state (−0.022)" (discriminator **b**) and "own-latent no better
  than permuted, p=0.86" (discriminator **c**) are **largely vacuous** — they compare near-zero
  predictors separated by ~0.02–0.04 R², inside the noise floor. The RESULTS doc's line
  *"most decisively, a pure session-index decoy out-predicts it"* (`LEARN01_RESULTS.md:77`) **overstates**:
  that margin (0.014 vs −0.022, both ≈0) is not decisive of anything. **MAJOR — reframe.**
- **What *does* survive the weak target:** discriminator **a** (latent↔day-index r=0.547 ≫ latent↔behavior
  r=0.147) and **d** (blue-WITH −0.022 ≈ UV −0.039, CI spans 0) are claims about the *latent's structure*,
  not about predicting the weak target — they genuinely show the resting latent is a monotone across-day
  (drift/bleaching-aligned) component that the isosbestic control cannot be separated from. This part of
  the negative is **informative and real.**
- **Honesty of scope — OK:** the verdict says "not recoverable **at this (mesoscale, N-limited)
  resolution with this design**" and the "What would change the verdict" section
  (`LEARN01_RESULTS.md:82–87`) correctly scopes it to design/target, **not** "learning does not persist
  biologically." No biological-non-persistence over-reading. The doc also flags the weak target itself
  (`LEARN01_RESULTS.md:57`, "near-impossible here"). Good — but it then pivots to "the comparative
  verdict is what matters," which is exactly the part (b/c) the weak target undermines.
- **Adjudication (the director's key question): BOTH, honestly stated.** (i) *uninformative weak-target
  null* on the prediction arm; (ii) *genuine drift-aligned latent structure* on discriminators a/d. The
  cleanest one-line framing: **"Day-level success-rate is an uninformative target here (all R²≤0), so the
  prediction-based discriminators are near-vacuous; independently, the resting latent is drift-dominated
  (tracks day-index; indistinguishable from UV isosbestic). No persistent learned-state is recoverable by
  this target/design — and this design cannot be pushed to a positive without a stronger neural target."**

## Check 2 — Are the 4 confound discriminators correctly implemented?
**(a) curve-shape — MAJOR defect (unfair reduction), FAIL likely still correct.**
`exp_learn01.py:502` averages the latent↔behavior correlation **with sign** (`np.nanmean(shape_r)` → 0.147,
cancels across subjects) while `:503` averages latent↔day-index **as absolute values**
(`np.nanmean(np.abs(index_r))` → 0.547, no cancellation). The verdict (`:568–569`) then compares
`abs(0.147)` vs `abs(0.547)`. This is **apples-to-oranges and structurally biases the discriminator toward
FAIL** (signed cancellation deflates the behavior term; abs inflates the day-index term). *Exact
correction for the director:* use the same reduction on both — either mean of per-subject `abs(r)` for
both, or (better) mean of per-subject **signed** r for both (day-index should also be signed, since the
PC sign is fixed to behavior not day), or report the per-subject paired difference `|r_beh|−|r_day|`
with a sign test. The per-subject arrays are not in the JSON so I cannot recompute whether it flips; given
behavior r=0.147 is low in absolute terms it **probably still FAILs**, but as written the discriminator is
not sound.

**(b) session-index decoy — implementation OK, interpretation MAJOR.** Decoy = `[early, day]`
(`:404`, `:437`) is a legitimate pure day-index(+history) regressor; it has *fewer* parameters than WITH
(so beating WITH is a parsimony point, not an unfair-budget artifact). The FAIL verdict follows the numbers
(`:571–572`). **But** as noted in Check 1, decoy(+0.014) vs WITH(−0.022) is within the noise floor
(both ≈0); the FAIL is technically true yet near-vacuous. Keep the discriminator, **downgrade its
rhetorical weight.**

**(c) subject-specific permutation — OK (minor caveat).** `:520–551` permutes subjects, fits PC1 on the
*true* train blue, projects *permuted* test features — a fair break of the subject-latent↔subject-behavior
link. p=0.86, true(−0.0215) below permuted mean(−0.0129) and below base(−0.0099) → FAIL on both required
conditions (`:574`). Correct. *Caveat:* `rng.permutation(uniq)` admits fixed points (~1 expected per
draw), slightly contaminating the null toward the true value — this only makes the test *more
conservative* (never manufactures a FAIL), so immaterial here. Minor.

**(d) UV isosbestic drift control — OK.** UV surrogate is built by the **same pipeline**: same covariate +
drift regression `_regress_out(uv, C)` and same log-power/PC1-in-fold (`:128`,`:141`,`:438`). blue-WITH
−0.022 vs UV −0.039, CI95 [−0.075, +0.189] spans 0 → cannot separate blue from drift → FAIL (`:576`).
Correct. Label nit: verdict says "UV matches/**exceeds**" but UV is numerically slightly worse than blue;
precise wording is "cannot be separated from UV drift." Cosmetic.

**Severity: MAJOR** (driven by a).

## Check 3 — Leakage / held-out integrity. **OK**
- **PCA fit inside folds:** later-in-time fits PC1 on train rows `pca1(tr=day≤7, RB)` (`:390–393`); LOSO
  fits `pca1(trI, RB)` per held-out subject (`:427–428`). Sign-fix uses **train** y only (`:385`). No
  all-data PCA. **Verified.**
- **Covariate/drift regression is per-session, on that session's own timeseries** (`:139–141`), so no
  test-data covariate leakage and no cross-session contamination. **Verified.**
- **Ridge standardization** uses train mu/sd only (`:177–183`, applied in `ridge_pred`). **Verified.**
- **Later-in-time split** trains day≤7, tests day≥8; the resting probe feeding a test-day latent is the
  nearest *preceding* probe (`:343–348`, ≤ day), i.e. a checkpoint read *before* the prediction window —
  no future leakage. **Verified.**
- **LOSO** holds the whole subject out of train (`:426`). **Verified.**
- **No fake-session splitting:** resting and task are separate NWB assets; splits are by day and by
  subject, never within one recording (PRD §11 honored; test `test_no_fake_session_splitting`). **Verified.**
- **Minor:** `early_arr` (a subject's own day1–4 success rate) is used as a predictor and, in LOSO, is the
  test subject's own early behavior; for test rows that are themselves early days this is quasi-circular.
  It is applied **identically** to BASE/WITH/DECOY, so the *comparison* (WITH−BASE) is unbiased; it only
  mildly inflates absolute R². Not a leak that affects the verdict. **Minor.**
- **Minor:** `boot_ci` (`:453–466`) resamples subjects over *fixed* LOSO predictions and uses a global
  mean instead of per-fold train means (self-admitted approximation). Applied identically to both arms, so
  the WITH−BASE difference CI is valid enough; the CI entirely below 0 is credible. **Minor.**

## Check 4 — Gate soundness. **OK (lenient but honest; cannot manufacture a positive)**
- 19/25 by **union** of three criteria (SR gain>0.05 OR RT improvement>10% OR rank-slope>0.3);
  recomputed independently from `per_subject`: sr=11, rt=13, slope=9, any=19 — **matches JSON exactly.**
  Mean SR gain only +0.027, mean RT gain +0.035 s. The union is **lenient** (several "learners" qualify on
  RT alone while SR drops, e.g. #99, #87, #61), but the RESULTS doc is candid about this ("modest/
  heterogeneous," "RT improvement is the more common signature," `LEARN01_RESULTS.md:33–44`).
- **Critically, gate leniency cannot bias toward a false positive:** a *stricter* gate would only STOP the
  experiment earlier; passing it merely let the (negative) experiment run. No cherry-picking toward a
  result.
- **Modeling subset (12 of 25):** chosen deterministically = eligible-by-coverage ({resting 1,7,15} &
  ≥12 task days) then `sorted()[:12]` (lexicographic) — **not performance-ranked**, mixes strong learners
  (#52,#124,#51,#127) with non-learners (#105,#116,#130). No cherry-picking. **Verified.** *Suggestion
  (not a defect):* a strong-learners-only sensitivity run would pre-empt the "you diluted the signal with
  non-learners" critique.

## Check 5 — Provenance / data safety. **OK**
- Only 4 files tracked under the experiment (`git ls-files`): `exp_learn01.py`, `result_learn01.json`,
  `tests/test_learn01.py`, `data-manifests/dandi001425_braidyn.yaml`. **No `.nwb/.h5/.hdf5` committed
  anywhere** (verified by repo-wide grep). Streamed 609 MB ≪ 8.06 TB raw; raw ~18 GB stacks never
  materialized (test `test_no_bulk_data`, `test_source_never_reads_raw_stacks` pass). CC-BY-4.0 recorded
  in JSON, manifest, and RESULTS. Subject = mouse → no PII. **Verified.**

## Check 6 — Evidence-ceiling honesty. **OK**
- `not_claimed` = {causal_biological_validation, individual_specific_memory_state_preservation,
  single_neuron_or_synaptic, memory_engram, mind_upload} (JSON `:7–13`). Verdict and RESULTS repeatedly
  state mesoscale≠single-neuron, latent≠synaptic weights/engram, motor-skill≠declarative memory,
  decoding≠memory, no mind-upload. Test `test_verdict_is_honest_about_drift` asserts absence of "proved"/
  "mind upload". **No decode→memory/identity/weights creep. Verified.**

## Minor honesty nit (worth a one-line fix, not blocking)
`verdict_detail.latent_reproducible = true` is derived from **within-session** split-half power reliability
(r=0.975, `:601`), but the *across-probe* reproducibility that actually tests checkpoint stability is
**uncomputed** (`across_probe_day7_vs_day8_r = null`, `n_adjacent_pairs = 0` — no model subject had both a
day-7 and day-8 resting probe, because selection required days {1,7,15} not 8). The JSON field name
overstates: log-variance split-half is trivially high and is *not* checkpoint reproducibility. The RESULTS
doc IS honest about this (`LEARN01_RESULTS.md:67–71`), so the fix is only to rename/qualify the JSON flag
(e.g. `within_session_reliable` vs `across_probe_reproducible: untested`). Does not affect the verdict.

## Verdict-label precision (for the director)
The code emits **"NEGATIVE / DATA-LIMITED"** (JSON `:551`); the RESULTS headers alternate with
**"NEGATIVE / DRIFT-CONFOUNDED"** (`LEARN01_RESULTS.md:46,59,73`). Strictly, "drift-confounded" is the
label for *a latent that predicts yet is matched by drift*; here the latent does **not** beat base
(`beats_base=False`), so the prediction arm is an **uninformative/data-limited null**, while the *latent
structure* is drift-aligned. Recommend standardizing on: **"NEGATIVE — uninformative-target null on
prediction; drift-dominated latent structure; not recoverable by this design."** This keeps both true
components without implying the latent was a strong-but-drifty predictor.

---

## What I verified myself (log)
1. `pytest tests/test_learn01.py -q` → **12 passed, 0 failed** (`.venv/bin/python`).
2. Recomputed from committed JSON: gate learners (sr=11, rt=13, slope=9, any=19/25) **match**; later
   WITH−BASE = −0.08693, WITH−DECOY = −0.09429 **match**; LOSO WITH−BASE = −0.011620 **match**; LOSO
   decoy +0.013894 > WITH −0.021538 **confirmed**; disc-a 0.147 vs 0.547 **confirmed**; disc-c p=0.8557,
   true −0.0215 < base −0.0099 **confirmed**; **all absolute R²≤0 confirmed.**
3. Read `exp_learn01.py` end-to-end; confirmed PCA-in-fold, per-session covariate regression, train-only
   standardization, later-in-time & LOSO splits, no raw-stack reads, deterministic subset selection.
4. Found & confirmed the discriminator-(a) signed-vs-absolute asymmetry at `exp_learn01.py:502–503` +
   verdict at `:568–569`.
5. `git ls-files` + repo-wide `*.nwb/*.h5/*.hdf5` grep → no large/data files committed; targets clean vs
   HEAD; **I did not re-run the experiment** (no result drift to restore).

## Corrections handed to the director (I did NOT edit the experiment — independence)
- **MAJOR (a-asymmetry):** make discriminator (a) use the *same* correlation reduction for behavior and
  day-index (both per-subject `|r|`, or both signed), or a per-subject paired `|r_beh|−|r_day|` sign test.
- **MAJOR (reframe):** downweight discriminators (b) and (c) as near-vacuous under the all-R²≤0 target;
  revise `LEARN01_RESULTS.md:77` ("most decisively … decoy out-predicts") — that margin is within noise.
  Lead the negative with (a)+(d) [drift-aligned latent] + the weak-target caveat.
- **MINOR:** qualify `verdict_detail.latent_reproducible` (within-session reliability ≠ across-probe
  checkpoint reproducibility, which is untested).
- **MINOR:** standardize the verdict label on "uninformative-target null + drift-dominated latent."
- **SUGGESTION:** add a strong-learners-only sensitivity run and (if feasible) a stronger neural target
  (task-evoked maps/kinematics) before any future positive attempt.
