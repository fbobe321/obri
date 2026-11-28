# RECON-CONFIRM — INDEPENDENT ADVERSARIAL REVIEW

**Reviewer:** independent adversarial review (OBRI). **Date:** 2026-11-27.
**Target:** promotion of `CLM-NEURON-ALLACTIVE-RECON-DESCRIPTIVE` to STRONG/ORKB, per
`CONFIRM_RESULT.md` / `results_confirm.json` (commit `9001986`), pre-registered in
`CONFIRM_PREREG.md` / `confirm_manifest.json` (commit `67fd348`).

## VERDICT: **GO-WITH-QUALIFICATION**

The result is real and survives every kill attempt I made. All headline numbers reproduce
to the last digit, the pre-registration is verifiably frozen before scoring, the cell sets
are disjoint, there is no test leakage, and the control is fair (not a sabotaged baseline).
The single qualification is **wording**: the pre-registered PRIMARY is the **11 non-Htr3a
cells**; the Htr3a arm is a **secondary / exploratory overturn** (its frozen directional
expectation — "no advantage" — was *refuted*, not confirmed) and must be labelled as such,
not presented as a co-equal confirmed prediction. With that fix the claim is registerable.

---

## What I actually ran (not a paper read)

**1. Pre-registration integrity — PASS.**
- Freeze commit `67fd348` @ **2026-11-27 21:35:06**; result commit `9001986` @ **23:00:22**.
- All-active model scores (`ckpt/*.json`) and Option-A LS fits (`ckpt_ls_control/*_lsfit.json`)
  for the 19 confirm cells have on-disk mtimes **21:40–22:44** (after freeze); the 9 discovery
  cells' scores are **20:23–21:14** (before freeze). Only the model-free reliability ceiling
  existed at freeze — exactly as the prereg states. The model comparison genuinely did not
  exist when the split + rule were frozen.
- `confirm_score.py` applies the frozen rule with **non-Htr3a as the sole primary subgroup**
  (lines 133, 158–177). The Htr3a "overturn" is NOT wired into the pass condition — goalposts
  were **not** moved. The result doc reports Htr3a honestly as "NOT confirmed (and overturned)."

**2. Re-derived the primary numbers myself (from committed per-cell Γ) — EXACT MATCH.**
- non-Htr3a (n=11): mean ΔΓ_A = **+0.1524**, sorted deltas
  `[-0.007, 0.017, 0.019, 0.052, 0.063, 0.077, 0.112, 0.177, 0.252, 0.315, 0.599]`, **10/11 positive**.
- Reproduced the bootstrap by replaying the exact module-`rng` call order (drop-dom → non-Htr3a
  → … ): non-Htr3a optA CI = **[0.0611, 0.2631]**, drop-dominant (Pvalb 330080937) = **+0.1077
  CI [0.0487, 0.1749]**, Htr3a = **+0.1024 CI [0.05, 0.1593]**, all-19 = +0.1313 CI [0.0744, 0.2013].
  Every value matches `CONFIRM_RESULT.md` to the digit.
- Sign test as an rng-free backstop: P(≥10/11 positive | p=0.5) ≈ **0.006** — the subgroup
  direction is not a bootstrap artifact.

**3. Leakage / confound — NONE found.**
- `discovery(9) ∩ confirm(19) = ∅`; `held30 ∩ confirm = ∅` (verified in code).
- Per-cell `splitA.fit_LS` (long-square) ∩ `splitC.predict_Noise2` (held-out noise) = ∅ for all
  19 cells (different protocols, disjoint sweep numbers).
- All-active = Allen **shipped** `*_allactive_fit.json` built + simulated by `run_cell`
  (`run_allactive.py`); no `minimize`/`differential_evolution`/refit on the path — it is **not**
  fit to the test noise.
- AdEx Option A is fit on **long-square only** (`fit_ls_adex`), scored on held-out Noise-2.
  Both models fit on long-square, neither sees noise → genuine model-class comparison.

**4. The control that could have killed it — it is fair, not sabotaged.**
- The AdEx reaches Γ up to **1.0 / 0.94 / 0.67** on its *own* long-square fit target
  (`lsfit_gamma`), then transfers to **0.02–0.42** on noise. That is a real generalization gap
  for the reduced class, not a broken optimizer. Removing the AdEx's B1b noise home-field
  (Option A) *strengthened* the gap (parent REFIT_CONTROL all-9 +0.067→+0.172), i.e. the
  home-field was masking, not creating, the effect. Baseline is not crippled.

**5. MDE / power honesty — legitimate.**
- 11/19 per-cell deltas are below individual MDE; the claim correctly rests on the **cell-grouped
  bootstrap** subgroup CI (resampling cells, the right replication unit — no pulse-level
  pseudoreplication), backed by the 10/11 sign test and drop-dominant robustness. n=11 is small
  but the CI and the sign structure are honestly separated and robust.

**6. Scope honesty — clean.** "Model-class / morphology fidelity, NOT individual specificity
(0%)," timing-Γ only, single-cell somatic, mouse cortical, NEURON-9. No individual-reconstruction,
identity, or consciousness overclaim anywhere.

**7. Reproducibility — PASS.** `confirm_score.py` implements the frozen rule; I recomputed all
aggregates from the committed per-cell Γ without re-running NEURON.

---

## Qualifications to fix before registering (wording only)

1. **Primary vs secondary.** Register the **11 non-Htr3a** cells as the pre-registered PRIMARY
   confirmation. The **Htr3a (n=8, +0.102 CI[0.050,0.159])** result is a **secondary, out-of-sample
   OVERTURN** of the earlier *post-hoc n=2* exception — its frozen directional expectation was
   "no advantage" and was refuted. State it as "broadens the effect across cre lines (exploratory)",
   not as a second confirmed prediction. Do **not** headline "19 cells confirmed a prediction."
2. **Template control scope.** The population-template (Option B) control for non-Htr3a is **n=8/11**
   (3 Scnn1a/Rorb cells have no same-cre-line held donor). Say "secondary population-template
   control (n=8 of 11 donor-available, CI-separated)", not a blanket "survives on all 19."
3. **Standing assumption to carry.** Fairness of Option A assumes Allen's all-active was
   feature-fit on current-step (long-square) protocols and **not** on the noise sweeps (standard
   Allen fit-on-steps / test-on-noise paradigm; the Noise-2 waveform is in any case genuinely
   held out from both models). Keep this as an explicit caveat.

## Exact wording I would register

> On 11 NEW non-Htr3a Allen mouse-cortical cells (disjoint from the 9 discovery and 30 held
> cells), the shipped biophysical multi-compartment all-active **model class** out-reconstructs a
> reduced single-compartment AdEx on held-out frozen-noise spike timing (gamma coincidence,
> Δ=3 ms): **pre-registered primary mean ΔΓ = +0.152, cell-bootstrap 95% CI [+0.061, +0.263],
> 10/11 positive, robust to dropping the dominant cell (+0.108 [+0.049, +0.175])**, surviving a
> long-square-refit-matched AdEx control (both models fit on long-square, neither sees noise) and
> a secondary population-template control (n=8/11, CI-separated). An exploratory Htr3a subgroup
> (n=8) shows the same direction (+0.102 [+0.050, +0.159]), **overturning** the earlier post-hoc
> n=2 Htr3a exception. This is **model-class / morphology fidelity, NOT individual specificity
> (0%)**; timing-Γ only; single-cell somatic; mouse cortical; NEURON-9. Not a circuit, in-vivo,
> longitudinal, identity, or consciousness claim.

## Single most important reason for the verdict
Every pre-registered primary number reproduces exactly from the committed data, the freeze is
provable from commit + file timestamps, and the controls/cell-splits are clean — so the result
is sound; it is **GO-WITH-QUALIFICATION only** because the Htr3a arm must be registered as a
secondary *overturn* (refuted frozen expectation), not folded into the headline as a confirmed
19-cell prediction.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
