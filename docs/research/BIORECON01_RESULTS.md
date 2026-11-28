# EXP-BIORECON01 — Is MMCOMBO01's residual release-statistic MISCALIBRATION a REPAIRABLE DISPERSION problem, or an IRREDUCIBLE STRUCTURAL BIAS?

**OBRI Track B (primary biological-reconstruction mission). REAL-DATA-ONLY, bounded, deterministic (SEED=0, ≤2 threads).**
Code: `experiments/EXP-BIORECON01/exp_biorecon01.py` · Result: `experiments/EXP-BIORECON01/result_biorecon01.json`
Tests: `tests/test_biorecon01.py` (**10 passed**) · Runtime ~40 s.
> **External adversarial review: STANDS-WITH-MODIFICATIONS (no BLOCKERs; reproduced bit-exact).** The numbers, data discipline (grouped split verified disjoint; no data leakage), and the **width-cost** finding are solid. But the original "REPAIRABLE DISPERSION, not structural bias / no orthogonal measurement needed for calibration" headline was **substantially a tautology of conformal** (marginal coverage is center- and heterogeneity-invariant by construction) and is **RETRACTED/REFRAMED below**. The `verdict:"REPAIRABLE_DISPERSION"` field in the committed result JSON is **superseded** by this corrected framing. Defensible claim: *marginal* calibration is achievable from the same measurements at a width cost; the misprediction is heavy-tailed/heterogeneous (conditional per-synapse coverage fails for Allen ~16% / Dürst ~11% of synapses); an orthogonal measurement remains valuable.
Data (NOT committed; `.research_data/` gitignored): Dürst et al. 2022 *Nat Commun* `10.1038/s41467-022-33565-6`, Zenodo `10.5281/zenodo.6997651` (CC-BY-4.0); Allen Institute Synaptic Physiology `synphys_r2.1_small.sqlite`, Campagnola et al. 2022 *Science* `10.1126/science.abj5861` (CC-BY). Reuses MMCOMBO01's exact loaders + multimodal held-out protocol (identical MEASURED observations); only the post-hoc calibration decomposition is new.

## Question
MMCOMBO01 showed that **combining** a within-synapse Pr-lever (Ca-sweep optically / STP electrically) with the trial-to-trial variance channel **reduces** release-statistic uncertainty (n: unbounded→finite CI) and **improves** held-out coverage on REAL data — but coverage stayed **SUB-NOMINAL** (Dürst optical+Ca **0.81**, Allen electrical+STP **0.75**, vs nominal 0.95). MMCOMBO01 attributed the residual to "model mismatch" and recommended (MODIFY) pairing the Pr-lever with an **orthogonal n channel** — but never decomposed the residual. The decision-relevant open question for the measurement spec:

> **Is that sub-nominal coverage (A) REPAIRABLE DISPERSION** — the binomial point predictions ~unbiased, intervals merely too narrow, so an overdispersion correction learned on held-out REAL residuals calibrates from the *same* measurements at a width cost — **or (B) STRUCTURAL BIAS** — the binomial parabola systematically mis-predicts the held-out state's measured variance, which no symmetric inflation can fix and which only a genuinely orthogonal measurement can address?

This is exactly the question that decides **whether an orthogonal real measurement is REQUIRED for calibration, or whether honest (wider) binomial intervals from the already-combined measurements suffice.**

## Method (split-conformal, grouped by synapse)
For each held-out observation `i` (Dürst: held-out trials at each Ca condition; Allen: leave-one-STP-state-out), from the binomial variance-mean parabola fit on the **other** states:
- `V_obs` = **MEASURED** noise-corrected release-variance (the calibration target);
- `mu = V_pred` = **INFERRED** binomial point prediction (the predictor being calibrated); `s` = bootstrap predictive SD.
- **Repair A (dispersion only):** symmetric conformal rescale centered on `mu` — interval `mu ± s*·s`, where the scalar `s*` is the finite-sample 0.95 conformal quantile of `|V_obs−mu|/s` learned on **TRAIN synapses**.
- **Repair B (recenter + rescale):** subtract a global learned bias `b = median(V_obs−mu)` (train), then the same rescale.
- Coverage is tested on **DISJOINT held-out synapses** (grouped 5-fold CV), with cluster-bootstrap CIs over synapses. **The calibration is learned ONLY from MEASURED residuals; no model parameter is treated as ground truth; no biological parameter recovery is claimed.**

> **⚠ CORRECTED PER EXTERNAL REVIEW (STANDS-WITH-MODIFICATIONS, no BLOCKERs).** Two inferences in the original draft were **retracted** as logically unsupported — split-conformal delivers nominal **MARGINAL** coverage on exchangeable held-out groups **by construction, for ANY center and regardless of per-synapse heterogeneity** (the reviewer confirmed: re-centering on a gross deliberate error gave *identical* coverage). Therefore: (1) "recentering B = rescaling A ⇒ no location bias" is a **non-sequitur** (coverage is center-invariant; bias must be read from the direct diagnostic or from *width*, not from marginal coverage); (2) "transfers across held-out synapses ⇒ rules out per-synapse heterogeneity" is **contradicted** by the **conditional** per-synapse coverage, which the marginal number masks: **Allen ~16% of synapses have <0.80 coverage (min 0.00); Dürst ~11% <0.80 (min 0.50)** — heterogeneity IS present. The genuinely non-trivial, defensible content is the **honest interval-width cost** of achieving *marginal* calibration (1.37× optical, 3.05× electrical) and the **heavy-tailed / heterogeneous** character of the misprediction — NOT a "dispersion-not-bias" biological decomposition.

## Result

| Dataset (REAL) | n obs / synapses | raw coverage (MMCOMBO01) | median std-resid (cluster CI) | dispersion of z | **Repair A** (dispersion only) coverage [CI] | width cost ×raw | Repair B coverage | verdict |
|---|---|---|---|---|---|---|---|---|
| **Dürst optical + Ca** | 54 / 27 | **0.815** | 0.149 [−0.11, 0.41] — **not sig.** | 0.86 | **0.963** [0.907, 1.00] | **1.37×** | 0.963 | REPAIRABLE_DISPERSION |
| **Allen electrical + STP** | 2611 / 745 | **0.745** | −0.044 [−0.064, −0.025] — **sig., tiny (−2.1%)** | 1.14 | **0.951** [0.942, 0.959] | **3.05×** | 0.951 | REPAIRABLE_DISPERSION |

**REFRAMED (post-review) — what actually stands:** a scalar overdispersion correction, learned on held-out REAL residuals and cross-validated across disjoint synapses, restores ~nominal **MARGINAL** held-out coverage (Dürst 0.815→0.963; Allen 0.745→0.951) **at a channel-dependent width cost (1.37× optical, 3.05× electrical).** This demonstrates that **marginally-calibrated predictive intervals are achievable from the same already-combined measurements** — but it does **NOT** establish "dispersion not bias": the restored *marginal* coverage is partly guaranteed by conformal construction, and the **conditional per-synapse coverage reveals real heterogeneity** (Allen ~16% / Dürst ~11% of synapses <0.80 coverage). The misprediction is **heavy-tailed and heterogeneous** (Allen: true std of standardized residuals ≈10, max|z|≈487, driven by parabola-extrapolation failures; Dürst: under-coverage driven by ~1–2 outlier boutons, and its own dispersion diagnostic 0.86<1 does **not** support a uniform "intervals-too-narrow" story) — conformal papers over this to hit the *marginal* number, which is exactly why the electrical channel pays a ~3× width cost.

**Honest nuances (preserved):**
- **Allen shows a statistically-significant but biologically tiny bias** (median standardized residual −0.044, CI excludes 0; relative bias **−2.1%**): the binomial slightly *over*-predicts electrical release-variance. It is small enough that symmetric rescale (A) alone already reaches nominal, so it does not change the dispersion verdict — but it is reported, not hidden.
- **The width cost is channel-dependent and is the real price.** Honest calibration costs only **1.37×** interval widening in the **optical** channel (Dürst) but **3.05×** in the **electrical amplitude** channel (Allen). This is the quantitative face of MMCOMBO01's finding that Allen's n is "finite but poorly pinned" (median n-CI width 43.5): the electrical amplitude domain can be *calibrated*, but only with intervals ~3× wider.
- **Dürst's 27 boutons give modest power** (A-coverage CI [0.907, 1.00]); the no-significant-bias finding there is bounded by n.

## What this establishes (and does NOT)
**Establishes (on REAL held-out observations), post-review:** **MARGINALLY-calibrated predictive intervals for a withheld release-variance observation ARE achievable from the same already-combined measurements, at a width cost (1.37× optical, 3.05× electrical).** That is the defensible deliverable — and it is scoped to *marginal* (population-average) coverage. It does **NOT** establish that the residual is benign repairable dispersion, and it does **NOT** show "no orthogonal measurement is needed."

**The mission implication, corrected — and it points the OTHER way:** because (i) the misprediction is heavy-tailed/heterogeneous, (ii) **conditional per-synapse coverage fails for a sizable minority of synapses** (Allen ~16%, Dürst ~11% <0.80), and (iii) honest *marginal* calibration already costs ~3× interval width electrically, an orthogonal real measurement (spatial super-resolution of release sites; co-registered optical+electrical) is **valuable for BOTH per-synapse/conditional calibration AND precision** — not merely "efficiency." This does not weaken MMCOMBO01's "pair with an orthogonal n channel (MODIFY)" recommendation; if anything it **strengthens** it (marginal conformal is a cheap honesty patch, not a substitute for the measurement).

**Does NOT:** claim biological parameter recovery; treat the binomial point prediction or any author/ML fit as ground truth; or escape the re-analysis grade (Dürst figure-level per-trial arrays; Allen small-tier summary mean/std/n). **Caveat on "REAL-only" (review MINOR):** the calibration *target* `V_obs` is MEASURED, but Allen's predictive SD `s` is built by a **parametric bootstrap** of summary-stat (mean/std/n) sampling noise — so the pipeline is not strictly "simulation-free," though it fabricates no synapse generator and treats no model parameter as ground truth. Circularity discipline (SYNSNN02/MMCOMBO01) holds: the conformal correction uses only MEASURED residuals, tested on disjoint synapses (grouped split verified disjoint).

## Measured vs inferred (no circularity)
MEASURED: per-state mean amplitude M, noise-corrected release-variance V, and each held-out `V_obs` (the calibration target). INFERRED: the binomial variance-mean point prediction `V_pred` (predictor being calibrated) and its bootstrap SD. The conformal correction is learned from **MEASURED** held-out residuals on TRAIN synapses and tested on DISJOINT held-out synapses; no model parameter enters any coverage/width metric. No biological parameter recovery is claimed.

## Reproduce
```
.venv/bin/python experiments/EXP-BIORECON01/exp_biorecon01.py   # ~40 s, deterministic (SEED=0)
.venv/bin/python -m pytest tests/test_biorecon01.py -q          # 10 passed
```
Data is read from `.research_data/durst/` and `.research_data/synphys/` (gitignored); **never committed**.
