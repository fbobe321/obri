# ALLEN01 — Independent Review (PRD v2.3 §9)

**Date:** 2026-11-17 · **Reviewer:** OBRI Independent Reviewer (did NOT implement EXP-ALLEN01) ·
**Targets:** `experiments/EXP-ALLEN01/exp_allen01.py`, `result_allen01.json`, `tests/test_allen01.py`,
`docs/research/ALLEN01_RESULTS.md`, `data-manifests/allen_dandi000021.yaml` ·
**Evidence class under review:** `held_out_biological_prediction`.

## Bottom line

**The positive claim STANDS, WITH QUALIFICATION.** No BLOCKER. 1 MAJOR (framing of the "92% of ceiling"
headline), 4 MINOR, 3 OK. The core result is real and leakage-safe: a linear ridge decoder predicts a
**withheld** unit's per-trial spike count on **novel (held-out) natural-scene images** from the
co-recorded population, clearly beating per-neuron-mean and a (crippled) stimulus-only baseline and
modestly beating a PCA shared-latent baseline; it adds **+0.146 cross-validated ΔR²** beyond a *competent*
stimulus baseline on held-out trials; the effect grows monotonically with observed population fraction and
survives bit-exact frozen reload. The one load-bearing qualification is that the **"recovers 92% of the
explainable-variance ceiling" headline is a misleading frame** — see Check 2.

The two highest-risk checks:
- **Leakage verdict: CLEAN (no predictor/fit leak found).** The only residual is target-selection-on-test,
  which is *conservative* for the headline metric (MINOR).
- **Ceiling-methodology verdict: computation is correct, but the headline framing needs reworking.** The
  stimulus-locked EV is not an upper bound for a trial-level population decoder, which is why **6 of 12
  units have recovery > 1**. Report the raw R² (median **0.190**) as primary.

## Per-check findings

### 1. Leakage — **OK** (target-selection sub-issue: MINOR)
Traced every fit path:
- Target excluded from predictors at runtime (`exp_allen01.py:247` `assert t not in pred_idx`) and on
  frozen reload (`:359`).
- Predictor z-scoring fit on **train presentations of observed units only** (`:250-251`,
  `mu,sd = zscore_fit(C[tr][:, pred_idx])`); PCA components fit on train predictors and **projected** onto
  test (`:138-142`) — no test refit.
- Held-out **STIMULUS** split is disjoint by **image id** (not merely by trial): `:224-228`, with
  `assert train_imgs.isdisjoint(test_imgs)`. Test-image population activity is used only as the decoder's
  *input* at test time (legitimate decoding), never in training the weights.
- Analysis B residualizes both target and predictors with **train-trial** per-image means (`:290-302`);
  coupling weights come from train trials only.

Residual (MINOR): the 12 target units and the ceiling denominator are **selected using explainable
variance measured on the TEST presentations** (`:236-238`). This is selection-on-test for the target
*set*, but it inflates the denominator and is therefore *conservative* for the reported recovery, and it
never enters the ridge fit. Correction: pick targets / estimate the ceiling on a split independent of the
evaluation presentations.

### 2. Ceiling methodology / "92% of ceiling" — **MAJOR (qualification)**
The explainable-variance fraction (`:147-163`, `EV = (Vtot − mean_within_image_var)/Vtot`) is a **correct
stimulus-locked** signal/noise variance split from repeats. The problem is the **denominator role**: the
population decoder is *not* a stimulus-locked predictor — it reads the population on the *same trial* and
so also captures shared **trial-by-trial** (noise-correlation) variance. The stimulus-locked EV therefore
does **not** upper-bound its R². Direct evidence: **6/12 targets have recovery > 1**
(units 1771, 1929, 2033, 2096, 2143, 2167; recomputed `r2_pop/ceiling_ev`). The median lands at **0.9245**
only because the per-unit ratio distribution *straddles 1*.

Consequently "recovers a median ~92% of the explainable-variance ceiling" reads as *near-saturation of a
hard limit*, whereas the raw decoder R² is a **modest 0.190** (median) and half the units blow past the
"ceiling." The behavior **is honestly explained** in the JSON note (`result...json` analysis_A note) and in
`ALLEN01_RESULTS.md` §A — so this is a **framing** defect, not a hidden one.

**Exact correction for the director:** make the raw cross-validated R² the primary headline (median 0.190,
up to 0.445 for u1929), and state the ratio as: *"the population decoder's per-trial R² is ≈0.92× the
neuron's stimulus-locked signal-variance fraction, and exceeds it for half the units because the population
also carries shared trial-by-trial variability."* Do not present 92% as an unreached ceiling.

### 3. Baselines — **MINOR**
- `per-neuron mean`: fair; median R² −0.006 (correctly slightly negative on test).
- `stimulus-only` in Analysis A is set **equal to the grand mean** on held-out images (`:257-260`), because
  no pixel/encoding features are computed — verified bit-for-bit (`r2_stim_only == r2_mean` for all 12).
  So "beats stimulus-only" in the headline analysis == "beats a constant." This is disclosed, but the
  *competent* stimulus-vs-population contrast is Analysis **B** (per-image tuning encoder, +0.146 ΔR²),
  which is the one that should carry the "beyond stimulus" claim.
- `shared-latent PCA (k=10)` is a fair reduced-rank baseline and is **beaten** on median (0.190 vs 0.144);
  full ridge ≥ PCA for 11/12 units (only u2169 flips). Not a strawman.
Correction: label Analysis A's stimulus baseline as "grand-mean (no pixel features)"; optionally add a
Gabor/pixel encoding baseline to make Analysis A's stimulus comparison competent.

### 4. Recovery-vs-fraction curve — **MINOR**
Random observed subsets, `N_DRAWS=4`, averaged over 12 targets (`:318-338`). Recomputed curve
0.221 → 0.443 → 0.481 → 0.696 → 0.816 → 0.919, **monotonic**; last step +0.103, so "NO plateau ⇒ lower
bound" is honest. Two small issues: (a) at `f_obs=1.0`, `choice(54,54,replace=False)` is a permutation, so
the 4 draws are **identical** — the top point's CI (0.74–1.10) rests on 12 unique values ×4 ties, modestly
understating its width; (b) the curve reports **mean** recovery while Analysis A reports **median**, and it
uses fixed `alpha=100` vs `pick_alpha`. Correction: use `n_draws=1` at `f_obs=1.0` (or report effective
n=12) and label the statistic.

### 5. Held-out-trial ΔR² (+0.146, Okun) — **OK**
Leakage-safe (per-image means from train trials only, `:290-302`). Recomputed incremental **median 0.14582**
(matches), CI **[0.106, 0.239]** excludes 0, and **all 12** increments are positive (min 0.00114 at u2145 —
a preserved near-null). This is the experiment's **strongest and cleanest** positive: genuine population
information beyond a competent stimulus model.

### 6. Frozen reload — **OK**
`:343-366`: compact ridge ckpt saved, reloaded in a fresh namespace with **no refit**, target-exclusion
asserted on reload; `live_r2 == frozen_r2 == 0.24497202265059326` (= u1771 Analysis-A `r2_pop`). Genuine
no-refit transfer, not a re-fit. Ckpt is deleted (`os.remove`), not committed.

### 7. Statistics / power — **MINOR**
Percentile bootstrap (2000, `:166-174`) over units. The headline recovery CI is over only **12** target
units: **[0.58, 1.27]** — it spans both <1 and >1, which is the honest statement (the point estimate 0.92
is fragile). n = **1 session, 55 units, 2 areas** (VISrl/VISpm only, per `population.areas`). Limits are
disclosed in RESULTS. Correction: foreground n=12 / 1-session next to the CI and lead with the interval.

### 8. Evidence-ceiling honesty / scope creep — **OK**
`evidence_class = held_out_biological_prediction`; **SAME-SESSION only**; cross-session explicitly
**DATA-BLOCKED** and not claimed; `not_claimed` lists synaptic-weight inference, memory/identity, latent≠
neurons, mind-upload, causal validation. No synaptic-weight/memory/upload creep anywhere in code, JSON, or
RESULTS. Preserved negatives present and correct: **u1949** (ceiling 0.558 but recovery **0.049** —
reliable ≠ recoverable) and **PCA < ridge**. No committed NWB/raw blobs (verified by `test_no_bulk_data`
and by directory listing).

## What I verified myself (log)
1. `pytest tests/test_allen01.py -q` → **12/12 pass**.
2. Recomputed per-unit `recovery = r2_pop / ceiling_ev` for all 12 targets → matches `recov_pop` to <1e-9.
3. Recomputed **median recovery 0.9245282725247186** (= committed).
4. Recomputed **r2_pop median 0.19024**, **ceiling_ev median 0.20705**.
5. Confirmed **6/12 recovery > 1** (units 1771, 1929, 2033, 2096, 2143, 2167).
6. Confirmed Analysis-A `stimulus-only R² == per-neuron-mean R²` bit-for-bit (crippled baseline).
7. Confirmed full ridge ≥ PCA latent except u2169.
8. Recomputed **Analysis-B incremental median 0.14582**; all 12 positive (min 0.00114).
9. Confirmed recovery-vs-fraction monotonic (0.221→0.919), last step +0.103 (not plateaued).
10. Confirmed frozen `live == frozen == 0.24497202265059326` (= u1771 `r2_pop`).
11. Traced z-score / PCA / ridge fit paths: all fit on train-image, observed-unit data only.
12. `git status` of `.` clean; no experiment-dir drift; no committed ckpt/NWB blob.

## Verdict
**ACCEPT WITH QUALIFICATION.** The held-out-stimulus population-reconstruction positive is leakage-safe,
reproducible, and honestly scoped. Before publication the director should (a) demote the "92% of ceiling"
headline in favour of the raw cross-validated R² (median 0.190) and reword the ceiling ratio to reflect
that half the units exceed the stimulus-locked ceiling (Check 2, MAJOR); (b) label Analysis A's
stimulus-only baseline as a grand-mean and route the "beyond stimulus" claim through Analysis B (Check 3);
(c) foreground the n=12 / 1-session CI [0.58, 1.27] (Check 7). None of these overturn the result; the
population-beyond-stimulus ΔR² (+0.146, CI excludes 0) is the cleanest load-bearing positive and stands as
is.
