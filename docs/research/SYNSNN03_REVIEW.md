# EXP-SYNSNN03 — Independent Adversarial Review

**Reviewer:** independent (did NOT run the experiment). Adversarial-but-fair, per owner mandate.
**Date:** 2026-11-19 · **Target commit:** `a012421` · **Review is read-only** (commits only this doc + `experiments/EXP-SYNSNN03_REVIEW/findings.json`).
**Subject:** `experiments/EXP-SYNSNN03/{exp_synsnn03.py,result_synsnn03.json}`, `tests/test_synsnn03.py`, `docs/research/SYNSNN03_RESULTS.md`.
**Owner's three adversarial foci:** model-assumption dependence · circularity · overconfidence.

## Top-line verdict: RESULT STANDS WITH SCOPE CORRECTIONS

- **Is the circularity genuinely dissolved? YES — unambiguously.** Ground truth is synthetic and known-by-construction: `(n, Pr, Q, cv_q)` are passed as arguments into the generative functions (`gen_binomial`, `gen_beta_binomial`, `gen_heterogeneous_pr`, `gen_nonstationary`, `gen_measurement_noise`) which draw from `numpy` RNGs. The inference (`recover_combined`, a binomial variance-mean least-squares fit) is a *different* function from the generator in every non-ideal regime. The module imports only `json, os, time, numpy`; it opens no DB, touches no Allen file, makes no network call (verified by reading every import and the single `open()`, which is the result write). Bias/coverage are therefore real estimator error against external truth, not model-internal consistency. The one place generator = inference (`binomial_ideal_MATCHED`) is explicitly labelled the *best-case control / ceiling*, not a validation — and even there coverage is only 0.93 and bias +26%, so no overclaim is smuggled in.
- **Are the calibration/overconfidence results correct? YES — the machinery is sound and reproduces.** I re-derived coverage with my own independent loop (fresh seed base, 120 experiments × 160 bootstraps). Coverage = fraction of synthetic repeats whose percentile-bootstrap CI contains the TRUE n at nominal 95% — computed correctly. The two dangerous regimes reproduce as *confidently wrong* (narrow CI + undercoverage) and the safe regime reproduces as *honestly uncertain* (wide CI + near-nominal coverage). See table below.
- **Is the self-correction of SYNSNN02 correct? YES — and it is the strongest part of the paper.** Under heterogeneous mismatch the combined MPFA keeps rank (Spearman ρ²=1.0) while absolute n̂ is badly biased (true 20 → ~45–50). I reproduced this independently. "Ordering ≠ calibrated recovery; the SYNSNN02 rank/Spearman-0.99 metric overstated recoverability" is a fair, correctly-scoped demotion.
- **Is the conclusion appropriately scoped for its OWN departure-model dependence? NO — this is where it overreaches (MAJOR-1).** The single most-emphasized "dangerous" conclusion — *non-binomial/correlated release collapses calibration → confidently wrong* — is **an artifact of the one correlated-release parameterization chosen (beta-binomial intra-class overdispersion).** I implemented an alternative, equally-biophysical correlated-release model (a trial-shared multiplicative lognormal presynaptic gain across sites) and the SAME conceptual departure ("correlated / non-binomial release") moves into the **opposite** failure bucket: coverage is *maintained* (0.86–0.91) with *huge honest CI widths* (57–139) and bias flips *upward* — i.e. "honestly uncertain," not "confidently wrong." A study whose thesis is model-assumption dependence tests exactly ONE form of the departure it calls most dangerous and generalizes it to the category. The hedge "conclusions are about the estimator under MODELED departures" is present but is contradicted by the categorical boundary-summary and minimum-requirements language ("release must be ~independent/binomial; overdispersion breaks recovery"; "ρ < ~0.1").
- **Second substantive issue (MAJOR-2): the predeclared break/safe threshold classification is Monte-Carlo-unstable at R=120.** The *same physical setting* (SNR=5, N=300, cv_q=0.3) appears twice in the one result file and is classified **both ways**: regime-table coverage 0.825 → `breaks_coverage=False` ("edge-safe"), boundary-map coverage 0.750 → `breaks_coverage=True` ("collapse"). The difference is seed alone. Coverage SE at R=120 is ≈0.04, so single-decimal coverage values (0.74) and a hard 0.80 cutoff cannot carry the weight placed on them; the stated numeric "minimum requirements" (ρ<0.1, SNR≳10, CV_p<0.4–0.6) inherit this ±1-swept-step fragility.
- **Corrections required:** none that overturn the *qualitative* framework (calibration-vs-accuracy split; confidently-wrong vs honestly-uncertain; mean-only non-identifiability; the self-correction). The two MAJORs are **scope/generality corrections** to the headline, not refutations. **No BLOCKER.**

## Tests — actual result
`.venv/bin/python -m pytest tests/test_synsnn03.py -q` → **14 passed.** Substantive: offline numeric safeguards on the primitives (matched binomial recovers n; mean-only non-identifiable with matching product; beta-binomial overdispersed vs binomial; additive noise shifts n̂; heterogeneous Pr lowers effective sites; bootstrap CI brackets the point) plus committed-result + honesty-label assertions. Not vacuous.

## Reproduction (deterministic + independent)
- **Determinism:** re-ran `exp_synsnn03.py` (SEED=0) → committed `result_synsnn03.json` is **byte-identical**. `git` sees no change after re-run.
- **Independent coverage (my own loop, fresh seed base 99000, R=120, B=160):**

| regime | committed coverage | my independent coverage | med CI width (mine) | finding |
|---|---|---|---|---|
| matched binomial | 0.93 | 0.96 | 11.2 | ceiling; slight undercoverage ✓ |
| non-binomial ρ=0.2 (beta-binom) | 0.74 | **0.62** | **4.6 (narrow)** | **confidently wrong ✓** (and coverage value is itself noisy) |
| measurement SNR=5 | 0.82 | 0.86 | 5.7 | near 0.80 edge ✓ (seed-sensitive) |
| quantal cv_q=0.9 | 0.99 | 0.97 | **51 (wide)** | **honestly uncertain ✓** |
| heterogeneous cv_p=0.4 | 0.94 | 0.92 | 6.3 | calibrated ✓ |

The *qualitative* confidently-wrong (narrow CI + low coverage) vs honestly-uncertain (wide CI + maintained coverage) distinction is **robust to fresh seeds**; the *precise* coverage numbers are not (ρ=0.2 moved 0.74→0.62).

- **Self-correction family (fixed product n·Pr=2.0, true n∈{3,5,8,12,20}), reproduced:** matched keeps rank ρ²=1.0; heterogeneous keeps rank ρ²=1.0 but true 20 → ~45–50 (committed 45.4). Confirms "ordering ≠ recovery."

- **Model-dependence probe (my alternative correlated-release model — trial-shared lognormal gain across sites):**

| shared-gain sd | coverage(n̂) | med CI width | mean n̂ (true 5) | bucket |
|---|---|---|---|---|
| 0.00 (binomial) | 0.93 | 11 | 6.4 | calibrated |
| 0.15 | 0.94 | 20 | 6.9 | **honestly uncertain** |
| 0.30 | 0.86 | **57** | 15.1 | **honestly uncertain** (wide CI) |
| 0.50 | 0.91 | **139** | 31.6 | **honestly uncertain** (very wide CI) |

Contrast with the paper's beta-binomial correlated release (narrow CI ~5, coverage 0.74, bias **down** to 3.3). **Same category of departure ("correlated / non-binomial release"), opposite calibration behavior and opposite bias sign.** This is the concrete evidence that the headline "correlated release → confidently wrong" does not generalize across correlation models.

## Findings

### MAJOR-1 — The central "correlated/non-binomial release → confidently wrong" conclusion is departure-model-dependent (meta-honesty).
The paper's most-emphasized danger axis is tested with exactly one correlated-release model (beta-binomial, intra-class correlation ρ). An alternative, equally-plausible correlation structure (shared presynaptic gain — common Ca²⁺/excitability fluctuations across sites, highly biophysical) produces the *opposite* failure mode (honestly-uncertain wide CIs, upward bias) rather than confidently-wrong narrow CIs. The direction "correlation degrades recovery" is general; the *dangerous-vs-safe classification of that degradation* — which is the paper's signature contribution — is not. The report should (a) explicitly state that the ρ threshold and the "confidently-wrong" label attach to the beta-binomial parameterization, and (b) either test ≥2 correlation structures or down-scope the claim to "at least one realistic correlated-release model collapses calibration." Recommendation: add this caveat to `minimum_measurement_requirements.binomiality`, the boundary summary, and the honest verdict.

### MAJOR-2 — Predeclared break/safe threshold classification is Monte-Carlo-unstable at R=120; coverage reported without uncertainty.
Same setting (SNR=5) is classified `breaks_coverage=False` (0.825) in the regime table and `breaks_coverage=True` (0.750) in the boundary map, within the one committed file — a seed-only artifact given coverage SE ≈ 0.04 at R=120. The hard 0.80 cutoff and single-decimal coverage values drive the stated "minimum requirements" (ρ<0.1, SNR≳10, CV_p<0.4–0.6), so those thresholds are good to ±1 swept step at best. Recommendation: report coverage with a binomial/Wilson interval (or raise R), and present break/safe as a shaded band, not a crisp boundary. Does not change which axes are dangerous vs safe; does undercut the quantitative thresholds.

### MINOR-1 — The best-case control itself fails the predeclared bias threshold (+26% at N=300) and this is a finite-sample property, not disclosed as a *caveat on the whole regime table's bias column*.
Matched binomial has rel_bias +0.26 (> 0.25) at the central N=300, so every regime's bias is read against a baseline that is itself "broken" by the predeclared rule. The doc notes N≥1000 is needed for <5% bias and the test file flags the upward finite-sample bias, so this is disclosed in pieces — but the regime table would mislead a skim-reader into attributing the +0.26 to the departure rather than to finite N. MINOR because it is disclosed elsewhere.

### MINOR-2 — "ρ < ~0.1" is extrapolated below the sweep's resolution.
The ρ sweep is {0, 0.1, 0.2, 0.3}; ρ=0.1 already shows coverage 0.88 and the binomial point (ρ=0) shows a +0.33 bias break from finite N. "ρ < ~0.1" is therefore an interpolation the data only loosely support. Low-severity; directionally fine.

### MINOR-3 — Only n-coverage is computed; Pr/Q calibration is bias-only.
Stated honestly ("approx Pr coverage omitted → report bias only"), and n is the declared headline, so acceptable — but the "calibration" claim is strictly about n̂, not the full parameter vector. Worth a one-line scope note.

### MINOR-4 — Citation verification claim (`verified_openalex: True`) taken on trust.
I confirmed by domain knowledge that all cited works are genuine published synaptic-physiology papers about release-site count / Pr / quantal CV (Silver 2003 *Science*; Loebel 2009 *Front. Comput. Neurosci.*; Hardingham 2010 *J. Neurosci.*; Branco & Staras 2009 *Nat. Rev. Neurosci.*; Holderith 2012 *Nat. Neurosci.*; Silver 2007 methods; van Huijstee & Kessels 2019) with valid-format DOIs, and that **none is an Allen fit** — the ranges are independent published biology, satisfying the honesty boundary. I did not re-hit the live OpenAlex API (not required to resolve the review). MINOR: the boolean flag is self-asserted in-code.

## Honesty boundary — checked and intact
- Estimator-behavior, NOT real-synapse biology: stated repeatedly and correctly; conclusions are about the MPFA estimator under modeled departures.
- Neuralink = HYPOTHESIS: present and labelled; "requires independent biological validation; not a deliverable."
- No memory / identity / authentic weight / recovered biology claimed; synthetic-only; slice physiology informs *ranges only*. All present. No violation.
- Allen DB not used as truth and not touched: verified at the import/IO level, not merely asserted.

## Bottom line
A genuinely rigorous, honestly-framed negative. **Circularity is genuinely dissolved; the calibration/coverage machinery is correct and reproduces; the SYNSNN02 self-correction ("rank ≠ calibrated recovery") is sound and important.** The one thing the study does *not* fully live up to is its own thesis: a paper about model-assumption dependence lets its headline "correlated release → confidently wrong" rest on a single departure parameterization that an alternative correlated-release model contradicts (MAJOR-1), and its crisp numeric thresholds exceed the Monte-Carlo precision of an R=120 coverage estimate (MAJOR-2). Both are **scope/generality corrections to the write-up**, not refutations of the framework. Verdict: **RESULT STANDS WITH SCOPE CORRECTIONS. No BLOCKER; 2 MAJOR; 4 MINOR.**
