# EXP-DURST01 — Does a DIRECT optical-release channel (Dürst 2022 iGluSnFR + [Ca²⁺] sweep) constrain release statistics (Pr, release-site number n, trial-to-trial variance) beyond the electrical variance channel that was fragile/overconfident in SYNSNN03?

**OBRI overnight campaign (P1), owner-authorized. Date: 2026-11-19. Seed=0 (deterministic). RE-ANALYSIS, not reconstruction from raw.**
Code: `experiments/EXP-DURST01/exp_durst01.py` · Result: `experiments/EXP-DURST01/result_durst01.json`
Tests: `tests/test_durst01.py` (**9 passed**) · Manifest: `data-manifests/durst2022_optical_release.yaml`
Data (NOT committed): Dürst et al. 2022 *Nat Commun* `10.1038/s41467-022-33565-6`; Zenodo `10.5281/zenodo.6997651` (CC-BY-4.0) → `.research_data/durst/` (gitignored). Runtime ~36 s.

> **Adversarial independent review (`fcfcf63`): RE-ANALYSIS STANDS, HONESTLY SCOPED — 0 BLOCKER, 0 MAJOR, 2 MINOR.**
> The reviewer independently reloaded both xlsx files with its own code and reproduced **every** headline number
> exactly (Ca-sweep mean/var rise 26/27, median ratio 4.554×; SNR median 1.077 @1 mM, 23/27 <2; degeneracy family
> for bouton B19; 7/27 physical MPFA; population q 0.874 vs published 0.84; ML deconvolution underestimates N on
> 5/5). Measured-vs-inferred boundary MAINTAINED (only mean/variance/SNR/Ca-direction MEASURED; n/pves/q — ours
> AND the authors' — model-inferred; authors' fit as cross-reference only; data not committed). MINORs (neither
> changes a conclusion): STEP2's "the lever that separates n from Pr" reads slightly strong in isolation — it only
> *weakly* constrains n (STEP3 is the scoping); the saturation check is a distribution-shape proxy, honestly
> flagged as "not characterized away." Conclusion unchanged: the optical+Ca-sweep channel is **more-independent**
> and adds a measured 2nd Pr state + quantal size, **reducing but not eliminating** the n×Pr degeneracy, with its
> own SNR/threshold/saturation/model limits.

---

## What the open Dürst data actually contains (inspected, honest)
The HONEST EXPECTATION was verified: the open Zenodo files are **figure-level Source Data (xlsx/pdf), NOT raw imaging**. But one file is richer than a rendered figure:

| file | content | usable? |
|---|---|---|
| **`Fig 6 Data 1 and 4 mM Ca2+.xlsx`** | per-**TRIAL** iGluSnFR dF/F amplitudes, **27 Schaffer-collateral boutons × 243–273 trials**, 4 columns each: {1 mM Ca response, matched noise(1 mM), 4 mM Ca response, matched noise(4 mM)} | **YES — genuine per-trial quantal/Ca-sweep arrays** |
| `Source Data.xlsx` → sheet **`Figure 6`** (fig6d) | authors' **published** per-bouton binomial fit: release-site number **N**, **pves@1 mM**, **pves@4 mM**, quantal size **q** (27 boutons) | cross-reference only (authors' model inference, **not** ground truth) |
| `Source Data.xlsx` → `Figure 2` (fig2d) | per-bouton release-site **ellipse spread** (super-resolution); pooled localizations (fig2b) are **not bouton-labeled** | per-bouton spatial re-clustering of sites **not possible** at figure level (documented limitation) |
| `Histograms 1-4 mM Calcium.pdf` | rendered per-bouton histograms | superseded by the per-trial arrays |

Because per-trial amplitude ARRAYS are present, this is a **real re-analysis**, not a data-access STOP. The per-trial values are the authors' extracted dF/F (their iGluSnFR spot-detection / ROI / baseline pipeline), so every quantity is **re-analysis-grade**. Cross-check: the `Fig 6 Data` bouton-14 column reproduces `Source Data` fig6b exactly, and the 27 boutons map 1:1 to the published N/pves/q table.

---

## RESULT 1 — DIRECTLY MEASURED per-synapse release statistics (re-analysis of real arrays)
Per bouton, at 1 and 4 mM Ca: mean amplitude M, noise-corrected variance V = Var(signal) − Var(matched noise), SNR, amplitude histograms. These are the **observed** quantities (no release model). 27 boutons, both conditions. (Full per-bouton table in `result_durst01.json → STEP1`.)

## RESULT 2 — The within-synapse [Ca²⁺] sweep IS the orthogonal lever, and it is present in the real data (MEASURED)
Raising [Ca²⁺] 1→4 mM raises per-vesicle release probability while release-site number n and quantal size q are biophysically Ca-invariant — so a within-synapse Ca sweep moves (mean, variance) along the **same** binomial parabola at **fixed (n, q)**. In the data:
- **mean rises 1→4 mM in 26/27 boutons; noise-corrected variance rises in 26/27** (median mean ratio **4.55×**).
- The authors' published pves rises with Ca in **all 27** (median pves **0.08 → 0.79**), N range **1–9**, median q **0.84**.

This is exactly the lever `MEASUREMENT_DESIGN_FEASIBILITY.md` flagged as **missing from the Allen electrical tier** (there [Ca²⁺] varies only *between* synapses, 1.3 vs 2 mM). The Dürst dataset supplies the within-synapse 2nd Pr state on the **same imaged bouton**.

## RESULT 3 — n×Pr degeneracy: electrical-only vs optical (the core comparison)
**(a) Electrical single-condition {M, V} is degenerate — n is NOT identified.** Binomial gives V/M² = (1−p)/(N·p): one equation, two unknowns. On the highest-SNR bouton (V/M² = 4.08), **every** N admits a fitting (p, q) — e.g. N=1→(p 0.20, q 3.56), N=3→(p 0.075, q 3.09), N=12→(p 0.020, q 2.92) — all reproduce {M,V} identically. This is the SYNSNN01/03 degeneracy, reproduced on real optical data.

**(b) Optical reduces the degeneracy — but does NOT eliminate it.** Two sub-channels:
- **Quantal size q is recovered at population scale.** The 2-point variance-mean slope gives median q = **0.87** vs published **0.84**. Electrical mean+variance alone needs q *externally assumed* (SYNSNN03's explicit requirement); the optical distribution supplies it.
- **Release-site number n is only weakly identified from optical AMPLITUDE statistics.** The 2-point Ca-sweep MPFA returns a *physical* N for just **7/27** boutons (per-bouton N-vs-published corr ≈ 0.52); the 1 mM point sits near the origin at low SNR, so curvature (n) is under-determined. A full ML **histogram deconvolution** (noise-convolved binomial, measured σ_noise) **collapses toward small N / large q** — it underestimates the published N on **5/5** tested boutons (e.g. B9 fit N=1 vs published 8; B21 N=1 vs 6). **The n×Pr×q degeneracy reappears in the optical amplitude domain.** The authors' published N leans on **orthogonal super-resolution SPATIAL localization of release sites** (Fig 2) — the genuinely model-light n channel, which is NOT available per-bouton at figure level.

**Headline:** the direct optical + Ca-sweep channel **REDUCES but does not ELIMINATE** the n×Pr degeneracy — it supplies per-synapse variance, quantal size q, and a within-synapse Pr-vs-Ca lever that electrical mean+variance alone cannot, yet recovering n still needs spatial super-resolution or strong model assumptions.

## RESULT 4 — Optical is NOT immune (characterized, not assumed away — owner correction)
- **Detection threshold:** the failure fraction (hence any threshold-based Pr) moves with the chosen noise threshold (median 1 mM fail-fraction 0.886 → 0.914 across 2.0–3.0 σ). Not a model-free quantity.
- **SNR:** median SNR is **1.08 at 1 mM** (min 0.04) vs 7.3 at 4 mM; **23/27 boutons have SNR < 2 at 1 mM** — single-vesicle successes are buried in iGluSnFR noise at low Ca, so naïve failure counts over-estimate failures there (e.g. a 2.5 σ threshold gives bouton-1 Pr 0.10 vs the authors' implied 0.29).
- **Saturation:** iGluSnFR can saturate for large multi-vesicular events at 4 mM (median max amplitude ≈ 3.0 dF/F); the upper tail (and hence q / high-Ca pves) carries a saturation-dependent ceiling, not characterized away.
- **Model dependence:** every n/pves/q estimator assumes binomial independent release + a quantal CV + a detection threshold — the **same assumption classes SYNSNN03 showed can fail**. Optical reduces dependence on the *electrical* binomial-variance inference; it does not remove modeling assumptions.

---

## MEASURED vs INFERRED (hard owner constraint)
| Quantity | Status |
|---|---|
| per-bouton mean, noise-corrected variance, SNR, amplitude histograms, matched-noise, failure counts, Ca-sweep direction | **DIRECTLY MEASURED** (re-analysis of real per-trial arrays; carries the authors' iGluSnFR extraction pipeline) |
| release-site number n, per-vesicle pves, quantal size q (mine *and* the authors') | **MODEL-INFERRED** (binomial / quantal-deconvolution assumptions) — not measured biology |
| SYNSNN03 electrical calibration-failure numbers | **SIMULATED** elsewhere (synthetic ground truth) — referenced, not re-derived here |

- **No biological parameter recovery is claimed.** There is no biological ground truth for these real boutons; the authors' published fit is itself a model inference, used only as a cross-reference. We do **not** infer real parameter recovery from model-generated observations.
- **Re-analysis of figure-level data ≠ independent reconstruction; in-silico ≠ biological.**

## Comparison to SYNSNN03 (the question answered)
SYNSNN03: the **electrical** variance channel (MPFA) is fragile/**overconfident** under correlated release, low SNR, Pr heterogeneity, and single-condition {M,V} cannot identify n at all. EXP-DURST01 on **real optical data**: the direct optical + within-synapse Ca-sweep channel is **more independent** and genuinely constrains per-synapse **variance**, **quantal size q**, and **Pr-vs-Ca** beyond electrical mean+variance — **reducing** the degeneracy — **but it is not immune** (threshold/SNR/saturation/model dependence) and does **not** by itself cleanly separate n from Pr (amplitude-only n-recovery stays degenerate; n leans on orthogonal spatial super-resolution). This is fully consistent with the owner correction and with `MEASUREMENT_DESIGN_FEASIBILITY.md`'s nomination of a more-independent release channel (not just more electrical statistics), *with* its stated caveats.

## What this does and does NOT establish
**Does:** on a real CC-BY optical dataset, (1) the within-synapse Ca-sweep lever and per-synapse variance are directly observable; (2) quantal size q is recoverable at population scale where electrical mean+variance needs it assumed; (3) electrical single-condition {M,V} is explicitly non-identifying for n; (4) optical amplitude statistics alone still cannot pin n (degeneracy persists), and optical carries its own non-negligible measurement assumptions.
**Does NOT:** claim biological parameter recovery, treat the authors' fit as truth, reconstruct from raw imaging, or re-cluster release sites spatially per bouton (figure-level limitation). Negatives (weak optical n-recovery; low 1 mM SNR; threshold/saturation dependence) are preserved as first-class.

## Reproduce
```
.venv/bin/python experiments/EXP-DURST01/exp_durst01.py      # ~36 s, deterministic (SEED=0); needs .research_data/durst/
.venv/bin/python -m pytest tests/test_durst01.py -q           # 9 passed
```
Data is fetched once from Zenodo 6997651 into `.research_data/durst/` (gitignored) and is **never committed**.
