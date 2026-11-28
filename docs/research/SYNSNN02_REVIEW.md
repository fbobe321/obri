# EXP-SYNSNN02 — Independent Review

**Reviewer:** independent (did NOT run the experiment). Adversarial-but-fair.
**Date:** 2026-11-19 · **Target commit:** `ddf1daa` · **Review is read-only** (commits only this doc + `experiments/EXP-SYNSNN02_REVIEW/findings.json`).
**Subject:** `experiments/EXP-SYNSNN02/{exp_synsnn02.py,result_synsnn02.json}`, `tests/test_synsnn02.py`, `docs/research/SYNSNN02_RESULTS.md`.
**Data:** Allen SynPhys `.research_data/synphys/synphys_r2.1_small.sqlite` (local, gitignored; verified NOT tracked).

## Top-line verdict: RESULT STANDS

- **Does the result stand?** YES. 14/14 tests pass; the in-silico and real-data headlines reproduce byte-identically and deterministically from the local DB.
- **Is the MPFA-is-a-known-method framing honest?** YES. The doc names multiple-probability fluctuation analysis / variance-mean analysis (MPFA) as the technique and makes **no** novelty, discovery, "first", or "new method" claim. The in-silico separability is explicitly derived from quantal statistics (`CV²≈(1−Pr)/(n·Pr)`, `Var=n·p(1−p)q²`) in both code and doc — it is correctly presented as *applying a known relationship*, not discovering one. The genuine contribution (identifiability framing of the owner's output-vs-internal-state question + real-data grounding) is what is foregrounded. **One gap:** the foundational MPFA literature is not cited (MINOR-4).
- **Is the model-dependent novel-input negative sound?** YES, and it is reported straight. This is the scientifically important finding: probing with novel-frequency/novel-recovery MEAN responses does **not** robustly break the degeneracy; whether it separates the configs depends on the (unknown) depression mechanism. Reported as "the honest negative at the heart of the result."
- **Is the real-data gain honestly scoped?** YES. +0.08 ΔR² for both n and Pr, explicitly called "modest in absolute R²" and "reduced, not abolished." I independently confirmed it is **leakage-robust** (see MAJOR/MINOR).
- **Corrections required:** none that change the verdict. Five MINOR items below (one numeric doc error, one missing caveat, one scaler-leakage nit, one missing citation, one presentational elision).

No BLOCKER. No MAJOR.

## What I verified

### 1. Tests — actual result
`.venv/bin/python -m pytest tests/test_synsnn02.py -q` → **14 passed.** The tests are substantive (offline numeric safeguards on the binomial variance identity, shared-shape output-equivalence, MPFA recovery, Cohen-d/Spearman primitives, depletion-variant directionality) plus committed-result assertions and honesty-label checks. Not vacuous.

### 2. Reproduction (deterministic, SEED=0)
Re-ran `exp_synsnn02.py`; output is **byte-identical** to the committed `result_synsnn02.json` (git sees no change after re-run). Confirmed numbers:

| quantity | committed/doc | reproduced |
|---|---|---|
| family size / log10 span | 12 / 3.51 orders | ✓ |
| baseline mean pulse-1 separability R² (neg ctrl) | 0.006 | 0.00592 ✓ |
| resting-CV separability R² | 0.945 | 0.9448 ✓ |
| block-CV Cohen d (extremes) / single-trial AUC | 5.72 / 0.76 | ✓ |
| novel-freq MEAN, VARIANT_P (10/20/50/100 Hz) | ≤0.13 (null) | 0.008/0.022/0.031/0.132 ✓ |
| novel-freq MEAN, VARIANT_D | 0.78–1.0 | 0.889/0.889/0.784/1.000 ✓ |
| MPFA recover n: Spearman / log-R² | 0.99 / 0.94 | 0.993 / 0.937 ✓ |
| STEP4 log10_n_sites ΔR² (0.175→0.259) | +0.084 | ✓ |
| STEP4 Pr ΔR² (0.130→0.212) | +0.082 | ✓ |
| STEP4 n connections / experiments | 1082 / 656 | ✓ |

### 3. Is the in-silico result "trivially true by construction"?
**Essentially yes, and the doc is honest about it.** At fixed product n·Pr the binomial mean is pinned while `Var=n·p(1−p)q²` (hence `CV²=(1−Pr)/(n·Pr)`) varies with the factors separately — so variance *must* separate the fixed-product family. This is a mathematical identity of quantal release, not an empirical discovery, and MPFA/variance-mean analysis is a long-established quantal technique. The experiment does not oversell this: `STEP2` note and `why_it_works` both state the identity outright, and no novelty claim appears anywhere. The non-trivial, load-bearing results are (a) the **negative** — that novel-input MEAN responses do *not* robustly separate the configs (model-dependent) — and (b) the **real-data** ΔR². The contribution is correctly located in the framing + grounding, not the method. **No overstatement found.**

### 4. Is the honest NEGATIVE correct?
YES. VARIANT_P (depression as a separate phenomenological process) gives mean-separability R² ≤ 0.13 across all frequencies and all recovery intervals (null); VARIANT_D (release-dependent vesicle depletion) gives 0.78–1.0. The doc and verdict label this "MODEL-DEPENDENT" and present it as the central honest negative. This is the scientifically correct and important message: you cannot assume "probe with new inputs" breaks output-equivalence; it depends on the unknown mechanism. Reported straight, not buried.

### 5. STEP4 real-data: real, modest, leakage-free?
**Real and modest:** +0.084 (n_sites) and +0.082 (Pr) on 1082 real connections / 656 experiments; variance-only features already beat mean-STP-only (0.24/0.21 vs 0.17/0.13). Honestly scoped as "reduced, not abolished."

**Leakage:** The sample split is **correctly experiment-grouped** — `grouped_kfold` assigns each `experiment_id` to exactly one fold, so no experiment is in train and test (the real leakage risk is properly guarded). The **one defect** is that `standardize()` (centering/scaling + 1/99 winsorization) is computed on the *full* X before CV splitting, i.e. not strictly train-only (contra the "scalers train-only" requirement). I re-ran STEP4 with **train-only** standardization (stats fit on train fold, applied to test): ΔR² = **+0.083 / +0.082** — unchanged to three decimals. The scaler-leakage is therefore **immaterial**; the ΔR² claim holds. Logged as MINOR-3, not a MAJOR, because the delta is a within-same-pipeline comparison and the numeric effect is nil.

### 6. Honesty boundary
All boundary labels are present, tested (`test_honesty_labels_present`), and **not violated** in the claims: in-silico MODEL identifiability (not recovered biology / authentic weights / memory / identity); ml_* params are max-likelihood fits with uncertainty, variability_* are measured summary statistics; mouse+human cortical **slice**, aggregate paired-connection, not in-vivo, not single-bouton; Neuralink record-and-stimulate relevance stated explicitly as a **HYPOTHESIS requiring biological validation, not a deliverable**. No recovered-identity or recovered-memory overreach anywhere.

## Findings

### BLOCKER — none
### MAJOR — none

### MINOR
- **MINOR-1 (numeric doc error).** `SYNSNN02_RESULTS.md` line 58 states the baseline PPR negative-control separability R² = **0.064**; the committed JSON value is **0.117** (`baseline_ppr_separability_R2`). Both are small and below the 0.2 null threshold, so the negative-control conclusion is unaffected, but the doc number is wrong and should read 0.117.
- **MINOR-2 (missing caveat on VARIANT_D span).** The STEP-2 table reports VARIANT_D (depletion) mean-separability R² = 0.78–1.0, but these are computed over only the **6 configs** that survived tau_rec calibration, spanning sites_pr_ratio **1→64 (~1.8 orders)** — not the full 12-config, 3.5-order family used for VARIANT_P. The fact is disclosed in the JSON (`kept_configs:6`, `sites_pr_ratio_span:[1,64]`) but the doc table places the D and P R² side-by-side without the narrower-family caveat, which could read as if D separates as cleanly over the same 3.5-order span. Directional finding (depletion can make the mean diverge) is sound regardless.
- **MINOR-3 (scaler leakage, immaterial).** STEP4 `standardize()` is fit on the full dataset before CV, not train-only. Verified immaterial: train-only re-run gives identical ΔR² (+0.083/+0.082). The experiment-grouping — the substantive leakage guard — is correct.
- **MINOR-4 (missing method citation).** MPFA / variance-mean analysis is named as established but the foundational references (e.g. Silver 2003; Clements & Silver 2000; Saviane & Silver 2006) are not cited. No overstatement results (the method is never claimed as novel), but citing the method's origin would make the "applying a known result" framing airtight.
- **MINOR-5 (presentational elision, nit).** The doc's MPFA example list shows the clean low-n recoveries (1→1.0 … 8→8.5) and elides the noisier high-n cases present in the JSON (15→10.2, 21→15.8, 29→33.0). Spearman 0.99 / log-R² 0.94 are honestly reported and the full list is in the result, so this is cosmetic, but the shown examples are the most favorable subset.

## Bottom line
The result **stands**. The method (MPFA / variance-mean analysis) is **established and correctly credited as such** (named, never claimed novel), though not formally cited. The model-dependent novel-input MEAN **negative is sound and reported straight** — it is the most valuable part of the work. The real-data **+0.08 ΔR² gain is real, modest, honestly scoped, and leakage-robust** (confirmed under proper train-only scaling). Honesty boundaries are stated and not violated. Fix MINOR-1 (wrong PPR number) and add the MINOR-2 VARIANT_D span caveat; the rest are polish.
