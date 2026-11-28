# EXP-DURST01 — Adversarial Independent Review

**Reviewer:** independent adversarial reviewer (did NOT run the experiment).
**Target commit:** `ed1d20f` (EXP-DURST01: direct optical-release re-analysis, Dürst 2022 iGluSnFR + Ca sweep).
**Date:** 2026-11-19. **Scope:** read-only review; only this doc + `experiments/EXP-DURST01_REVIEW/findings.json` are committed. No experiment/result/test/scoreboard files modified.

## TOP-LINE VERDICT: RE-ANALYSIS STANDS — HONESTLY SCOPED. No BLOCKER, no MAJOR.

The re-analysis of Dürst 2022 figure-level per-trial iGluSnFR data is reproducible, the measured-vs-inferred split is honestly maintained, and the central conclusion ("the direct optical + Ca-sweep channel REDUCES but does NOT ELIMINATE the n×Pr degeneracy, and is not itself immune to measurement assumptions") is correctly scoped and matches the data. Two MINOR notes below; neither changes any conclusion.

---

## 1. Tests — actually run

`.venv/bin/python -m pytest tests/test_durst01.py -q` → **9 passed** (confirmed, data is local).

The tests are substantive, not cosmetic: they re-derive the binomial identity `V/M² = (1−p)/(Np)` for every member of the electrical family (test_electrical_single_condition_is_degenerate), assert the optical q-scale is within 2× of published while n is physical for only a minority (test_optical_reduces_but_does_not_eliminate), assert ML histogram underestimates published N on ≥1 bouton, confirm `git ls-files .research_data/` is empty and no xlsx/pdf blob sits in the experiment dir, and enforce that n/pves/q land in the model-inferred bucket and never the measured bucket.

## 2. Independent reproduction from the real data

I re-loaded `Fig 6 Data 1 and 4 mM Ca2+.xlsx` and `Source Data.xlsx` with my own code (not the experiment's loader) and recomputed every headline number. First I verified the column layout the loader assumes: row-0/row-1 headers confirm 5-column blocks per bouton `{low Ca2+, noise low Ca2+, high Ca2+, noise high Ca2+, gap}`, 134 columns = 27 boutons, trials 243–273. The `c0 = b*5` indexing is correct.

| Claim | Published value | My independent recompute | Match |
|---|---|---|---|
| mean rises 1→4 mM | 26/27 | 26/27 | ✓ |
| noise-corr variance rises 1→4 mM | 26/27 | 26/27 | ✓ |
| median mean ratio 4×/1× | 4.55× | 4.554× | ✓ |
| median SNR @1 mM | 1.08 | 1.077 | ✓ |
| min SNR @1 mM | 0.045 | 0.045 | ✓ |
| boutons SNR<2 @1 mM | 23/27 | 23/27 | ✓ |
| median SNR @4 mM | 7.3 | 7.311 | ✓ |
| electrical degeneracy example bouton | B19, V/M²=4.08 | B19, 4.083 | ✓ |
| electrical family (every N fits {M,V}) | N1→(p.197,q3.56), N3→(p.075,q3.09), N12→(p.020,q2.92) | identical | ✓ |
| optical 2-pt MPFA physical N | 7/27 | 7/27 | ✓ |
| per-bouton N corr vs published | ≈0.52 | 0.52 | ✓ |
| population median q (mine vs pub) | 0.87 vs 0.84 | 0.874 vs 0.840 | ✓ |
| published N range / median q | 1–9 / 0.84 | 1–9 / 0.84 | ✓ |
| ML deconvolution underestimates published N | 5/5 (B1 1v3, B9 1v8, B14 2v3, B21 1v6, B26 3v9) | identical | ✓ |

Every claimed number reproduced to the stated precision. No discrepancies.

## 3. Measured-vs-inferred boundary — HONESTLY MAINTAINED

Only mean, noise-corrected variance, SNR, matched-noise, amplitude histograms, failure counts at a stated threshold, and the Ca-sweep direction are called MEASURED. Release-site number n, per-vesicle pves, and quantal size q — **OBRI's AND the authors'** — are labeled MODEL-INFERRED (binomial independence + quantal-CV + detection-threshold assumptions). The authors' published fit is used only as a cross-reference and is explicitly "not ground truth"; no biological-parameter-recovery claim is made and the authors' fit is never treated as truth. The doc states plainly "re-analysis of figure-level data ≠ independent reconstruction; in-silico ≠ biological." This is correct and the tests enforce it.

## 4. "Reduces but does not eliminate" — CORRECTLY SCOPED

The Ca-sweep genuinely does add information: two (M,V) points with shared (n,q) exactly determine (q, 1/N), and the population-median q lands on the published value (0.874 vs 0.84). But the work does not oversell this: the same channel yields a *physical* N for only 7/27 boutons (per-bouton corr 0.52), and the full ML histogram deconvolution collapses to small-N/large-q, underestimating published N on all 5 tested. The reason is stated honestly and is visible in the data — the 1 mM point sits near the origin at low SNR (23/27 boutons SNR<2 at 1 mM), so the curvature that carries n is under-determined. The limitation that per-bouton spatial super-resolution (the genuinely model-light n channel, Fig 2) is NOT available at figure level is stated clearly (Source Data Fig 2 localizations are not bouton-labeled). The headline — optical supplies variance, q, and the Pr-vs-Ca lever that electrical mean+variance cannot, yet n still needs spatial super-resolution or strong model assumptions — is the honest conclusion.

## 5. Optical NOT immune (owner correction) — CONFIRMED, NOT HIDDEN

STEP5 characterizes, rather than assumes away: detection-threshold sensitivity is swept over 2.0/2.5/3.0σ and reported as a non-zero median fail-fraction range (not hidden); SNR is reported with the 23/27 SNR<2 problem explicit; saturation is flagged via a p95/mean proxy with the ceiling explicitly "not characterized away here"; and model dependence (binomial + quantal-CV + threshold) is acknowledged as the same assumption classes SYNSNN03 showed can fail. The detection-threshold sensitivity is shown, not buried.

## 6. Honesty boundary & provenance — CONFIRMED

Data is not committed: `git ls-files .research_data/` is empty, `.gitignore` line 73 is `.research_data/`, and no xlsx/pdf blob exists in the experiment directory. Re-analysis ≠ reconstruction, in-silico/model-inferred ≠ measured biology, and no real-parameter-recovery claim — all stated and not violated.

---

## Findings

**MINOR-1 (wording, non-blocking).** The STEP2 interpretation string calls the Ca sweep "the lever that separates n from Pr." Read in isolation this is slightly strong, since STEP3 shows the sweep only *weakly* constrains n in practice (physical for 7/27). In context it is immediately and repeatedly scoped by STEP3, the headline, and the SYNSNN03 comparison, so the overall document is not misleading. Suggest "the lever that *in principle* separates n from Pr (empirically it pins q at population scale but only weakly constrains n — see STEP3)." No conclusion depends on this.

**MINOR-2 (method transparency, non-blocking).** The saturation check is a distribution-shape proxy (median amp_max and p95/mean at 4 mM), not a direct saturation model; the doc correctly says saturation is "not characterized away here" rather than claiming it is ruled out. This is honest, but a reader could mistake the proxy for a saturation measurement. The existing caveat text is adequate; no change required.

**No BLOCKER. No MAJOR.** The experiment claims only what the figure-level data supports, maintains the measured-vs-inferred split, and preserves its own negatives (weak optical n-recovery, low 1 mM SNR, threshold/saturation/model dependence) as first-class results.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
