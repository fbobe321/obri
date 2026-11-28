# EXP-INDIV-FUNC · FLAVELL_DESIGN — does an individual worm's identified neural FUNCTION predict THAT worm's own held-out BEHAVIOR, beyond the population code and a mismatched individual?

**Status:** DESIGN ONLY (no run, no bulk download, no commit by this agent). CPU-only, streaming-scale data (<1 GB). One bounded, falsifiable, pre-registerable experiment. **Director commits → freeze → independent adversarial review → gated run** (same discipline as R2/V3/SNSR-01).
**Date:** 2026-11-22 · **Track:** D#4 (apply the individual-function method to a runnable, identity-resolved testbed).
**Dataset:** Flavell/Atanas **DANDI 000776** v`0.241009.1509` (CC-BY-4.0, OpenAccess), 38 NWB files, strain SWF702, whole-brain NeuroPAL-identified GCaMP + simultaneous behavior, ~16 min/worm @ 1.667 Hz (1600 volumes). Verified eligible + streamable in `FLAVELL_000776_READINESS.md`.

---

## 0. The scientific level — L1, not L2 (non-negotiable)

This experiment tests **L1: does an individual's identified neural FUNCTION predict THAT individual's BEHAVIOR on held-out data, beyond the population average + batch?** The object predicted is always **behavior** (a measured locomotor/feeding series), never neural state and never synaptic weights. This is **behavioral PREDICTION, not neural reconstruction.** No part of the design, metric, or writeup may claim to reconstruct, recover, infer, or checkpoint neural state/weights (that is L2, out of scope here). "Individual neural **function**" is operationalized concretely as **the worm-specific neural→behavior predictive mapping** (how that worm's identified neurons relate to its own behavior), estimated from the worm's own data — the mathematical function neural-state → behavior. The claim ceiling is: *an individual's own neural→behavior mapping predicts its own future behavior better than the shared population mapping and better than a mismatched individual's mapping.* Nothing more.

**Lineage / what this repairs:**
- **R2 BATCH confound** (`EXP-FLYIND30/R2_RESULT_REVIEW.md`): the fly individual-specificity increment was underpowered (35 dates, ~3 flies/date, MDE≈0.10) AND its decisive within-batch null was an **averaged** predictor biased conservative — the review's forward ask was *pre-register the single-swap (exchangeable, unbiased) individual-specificity null and power to MDE ≤ 0.05.* Applied in §3b/§4.
- **BIOREC EXPRESSION-SCALE confound** (`EXP-BIOREC-DESIGN/EXPRESSION_CONTROL.md`): the batch-robust "fingerprint" was 84.5–92.1% a per-(fly,ROI) GCaMP/segmentation **amplitude scale** (ROI-size alone 76.8%); genuine neural-pattern individuality ≈0. Applied in §3a (per-neuron-per-worm z-score/rank; held-out-time so an amplitude scale cannot transfer).
- **Genotype confound removed here for free:** all 38 worms are strain SWF702 → individual variation is developmental/state, not genotype (readiness §4).

---

## 1. The specific question (hypothesis as an L1-prediction)

> **H1 (individual-specific).** For a worm *w*, a neural→behavior predictive mapping **fit on *w*'s own early recording window** predicts ***w*'s own behavior in a held-out later window** (and/or on a held-out worm's own clock) **better than** (a) the **population-average mapping** fit on the other worms, and (b) the **same mapping personalized to a MISMATCHED individual** *w'≠w* — after per-neuron amplitude is removed, over the cross-worm shared NeuroPAL-identified neuron set.

> **H0 (honest prior = the expected outcome).** The individualized mapping does **not** beat the population mapping and the mismatched-individual mapping with CI separation: whole-brain→locomotion coding in *C. elegans* is strong but **largely shared** across these genetically identical worms (Kato 2015; the Flavell/Atanas 2023 thesis is population-level brain-wide state coding), so the "individual" gain is population structure + per-worm behavioral occupancy, not an individual-specific neural function. **A null here is a valid, publishable finding and is reported sign-agnostically**, converging with R2/BIOREC.

**Primary behavioral target (pre-registered, single):** instantaneous **signed velocity** (forward/reverse locomotion) — the most robustly whole-brain-encoded behavior in *C. elegans* (AVA/AVE/RIM reversal command circuit), giving the design its best-powered, least-ambiguous readout. **Secondary targets (pre-registered, reported, multiplicity-controlled, NOT GO-deciding):** angular velocity, body curvature, head curvature, reversal-event state, pumping/feeding rate. No post-hoc target selection.

---

## 2. Data (streaming only — no 27 GB raw stacks)

Per readiness §5: stream via **remfile + h5py byte-range** from `dandiarchive.s3.amazonaws.com`. Per-worm analysis payload ≈ 3–4 MB: `SignalCalciumImResponseSeries/data` (1600×~134 f64), neuron IDs/labels/confidence/coords, and the ~9 processed behavior series (1600 f64 each, 0% NaN on checked worms). **Never** touch `CalciumImageSeries`, `BF_NIR`, or NeuroPAL raw volumes. Full 38-worm usable subset ≈ 0.2–0.5 GB. All streamed arrays stay gitignored under `.research_data/`.

**Neuron set (shared basis — required for the mismatched control to be meaningful).** The decoder operates in the space of **cross-worm shared NeuroPAL-identified neurons**, so a weight on "AVAL" means the same cell across worms and `I_{w'}` can be applied to *w*. Readiness §2: shared identified set ≈ **62 (pairwise), 45 (3-worm intersection), 119 (3-worm union)**. The usable common set at the chosen cohort N must be **quantified at run time** (intersection of confidently-identified neurons present in ≥ a pre-registered fraction of included worms) and frozen before fitting — see §3c.

---

## 3. Design — held-out structure + the three confound kills

### 3a. Signal construction — kills the EXPRESSION / measurement-scale confound (BIOREC lesson)
For every (neuron, worm), build an **amplitude-free relational trace**, never raw GCaMP:
1. **Per-neuron, per-worm standardization computed on the TRAIN window only** (subtract that neuron's train-window mean, divide by its train-window SD), applied frozen to the held-out window. Removes any per-(neuron,worm) multiplicative + additive GCaMP/expression scale — the exact object BIOREC showed was the fly "fingerprint." **Primary variant = rank-normalize (per neuron, within worm, train-window ECDF applied to held-out)** → invariant to *any* monotonic per-neuron nonlinearity (GCaMP saturation), per the V3 rank-signature move. z-score is the pre-registered robustness variant.
2. The decoder predicts behavior from the **standardized population state vector** (shared identified neurons) at each volume (optionally with a short pre-registered causal lag/temporal-basis window, fixed before fit — see §3d). No raw amplitude ever enters as a feature.
3. **Why amplitude cannot fake the result:** the decisive split is held-out in **TIME and/or WORM** and behavior is standardized per worm-window (§3b). A static per-neuron amplitude scale carries no information about the *held-out* behavioral time-course, so any surviving individual-specific predictive gain is relational function, not expression scale. (This is the regime BIOREC lacked: BIOREC's amplitude transferred because it never tested held-out structure where scale is uninformative.)

### 3b. Held-out structure + identity split — kills the BATCH confound, tests individual-specificity

**There is NO held-out-DAY here** (one ~16-min recording/worm; readiness §2). Two axes are available; they test different things:

**PRIMARY axis = HELD-OUT-TIME (this is the axis that tests individual-specificity).**
Split each worm's 1600-volume recording into a **TRAIN window** (early) and a **TEST window** (late), with a **pre-registered temporal GAP** (drop the middle ~10% of volumes) so early/late are not continuous — this breaks the slow-autocorrelation leakage that would otherwise inflate any within-worm prediction. Both windows are required to contain ≥ a pre-registered number of behavioral-state transitions (forward↔reverse) so neither window is a single state (eligibility filter E-time below).
- **Why held-out-TIME is the individual-specificity axis:** testing whether *w*'s **own** neural→behavior mapping predicts *w*'s **own** behavior requires both training data (early) and unseen test data (late) **from the same individual** — only a within-worm time split provides that. Held-out-WORM structurally **cannot** fit an individual's own mapping and therefore cannot test individual-specificity (it tests population generalization — the secondary axis below).
- **Three mappings scored on *w*'s held-out TEST window** (all predict *w*'s own late behavior):
  1. **`I_w` (own, individualized):** mapping fit on *w*'s TRAIN window → `R²_own`.
  2. **`P_{-w}` (population baseline, generic decoder):** mapping fit on **all other worms' TRAIN windows** (leave-this-worm-out) → `R²_pop`. This is the strong conventional whole-brain population decoder (§5); the individual gain must beat it.
  3. **`I_{w'}` (mismatched individual — the decisive control):** mapping fit on a **mismatched worm *w'*'s** TRAIN window, applied to *w*'s TEST window → `R²_mismatch`.
- **The decisive individual-specificity test:** `Δ_mismatch = R²_own − R²_mismatch`. If *w*'s own mapping predicts *w*'s own late behavior better than a foreign individual's mapping does, the neural→behavior function is **individual-specific**. If not, the "gain" is the shared population code (any mapping transfers), not individuality. This is the direct Flavell analogue of R2's matched-vs-mismatched contrast.
- **SINGLE-SWAP, NOT averaged (the R2 F2 fix, pre-registered).** `R²_mismatch` is computed **per single swap** `w'→w` (one foreign mapping at a time), and the contrast is **`mean_{w'≠w}(R²_own − R²_mismatch(w'))`** — the difference is taken **inside** each swap, never `R²_own −` (mean-of-all-mismatched-predictions). Averaging mismatched *predictions* denoises only one side and biases Δ conservative (R2 review F2). The swap `w'` is a **nested resampling level** inside the worm cluster (§4).

**SECONDARY axis = HELD-OUT-WORM (population generalization, NOT individual-specificity).**
Fit `P_{-w}` on the other 37 worms, predict the held-out worm *w*'s behavior from its own neural on its own clock → sanity that the shared neural→behavior code exists and transfers to an unseen individual. A positive here is **necessary but not sufficient** for H1 (it is population structure). The held-out-worm mismatched control (feed worm *w''*s neural to predict *w*'s behavior) is a **temporal-mismatch null** (free behavior is not aligned across worms) and is reported as an auxiliary shuffle, **not** as the individual-specificity test — that role belongs to held-out-TIME. Reporting both axes guards against conflating population generalization with individuality.

### 3c. NeuroPAL identity CONFIDENCE — covariate + eligibility filter (readiness §2 `?`-labels)
- **Eligibility filter:** neurons whose NeuroPAL label carries the `?` low-confidence qualifier are **dropped from the primary shared set**. The primary analysis uses only confidently-identified neurons present in ≥ a pre-registered fraction (e.g. ≥ 50%) of included worms.
- **Robustness arm (pre-registered):** re-run including `?`-confidence neurons with a per-neuron **confidence covariate** (regularization weight scaled by label confidence); the primary verdict must not depend on them.
- **Usable-set reporting:** the realized shared identified-neuron count at the chosen cohort N is reported before any margin is seen (freeze-time), with the confidence breakdown.

### 3d. Pre-registered fixed knobs (no post-hoc DOF — the V3 "pin before freeze" discipline)
Fix verbatim at freeze, else they are researcher DOFs: (1) **early/late split fraction** and **gap size**; (2) **normalization** = per-neuron-per-worm **rank** (train-window ECDF), z-score as declared robustness arm; (3) **decoder family + regularization** = reduced-rank ridge regression / population GLM with nested-CV α grid selected **on train only** (§5); (4) **temporal lag/basis** (e.g. single causal lag, or a fixed short boxcar) fixed before fit; (5) **shared-neuron inclusion fraction + confidence filter**; (6) **behavioral target standardization** = per-worm-per-window z-score of behavior (so the decoder cannot "win" by learning a worm's marginal behavioral occupancy — see §5 nuisance baseline); (7) **bootstrap** = worm-cluster, swap-nested, 10k, seed `20261122`, two-sided.

---

## 4. Pre-registered primary metric, decision rule, MDE / power

**Primary metric.** Held-out-TIME, held-out-stimulus-free, rank-normalized predictive performance on **signed velocity**:
- `R²_own`, `R²_pop`, `R²_mismatch` = held-out coefficient of determination (report alongside Pearson/Spearman correlation and, for reversal-state, balanced accuracy/AUC — per MMCOMBO01's "report rank/coverage not only R²").
- **Individual-specificity margin `Δ_mismatch = mean_{w'≠w}(R²_own − R²_mismatch(w'))`** (single-swap, difference-inside).
- **Population-gain margin `Δ_pop = R²_own − R²_pop`.**

**GO rule (individual-specific neural function predicts own behavior — ALL required):**
1. `R²_own` CI excludes 0 **and** exceeds the **phase-shuffle null** (§5) — the individual mapping genuinely predicts held-out behavior;
2. `Δ_pop` CI excludes 0 — the individualized mapping beats the strong population decoder;
3. **`Δ_mismatch` CI excludes 0 at the pre-registered MDE** (worm-cluster, swap-nested bootstrap) — **the decisive individual-specificity test**;
4. the gain survives the **behavior-occupancy nuisance baseline** (§5): the neural individualized model beats a per-worm behavior-only baseline (predict *w*'s late behavior from *w*'s early-window behavioral marginals/autocorrelation, no neural). Guards against "individuality" being per-worm behavioral state-occupancy differences.

**NEGATIVE (falsifier, pre-committed, reachable — the expected outcome).** If `Δ_mismatch` CI does not exclude 0 (own mapping re-predicts own behavior no better than a mismatched individual's mapping), OR `R²_own` fails to beat population/shuffle/occupancy, then **individual-specific neural function is NOT demonstrated** — the surviving signal is the shared population locomotor code and/or per-worm behavioral occupancy, not an individual-specific neural→behavior function. Reported as the finding, sign-agnostically.

**Uncertainty.** Cluster bootstrap with the **worm as the resampling unit** (never the volume/timepoint — behavior is heavily autocorrelated; timepoints are not independent), swap as a nested level. 10k resamples, seed `20261122`, two-sided. This mirrors R2's date-cluster bootstrap, with worm (= session = animal here, since one recording per worm) as the cluster that absorbs session/animal-level nuisance (bleaching, motion, baseline drift) — the readiness §4(a) requirement.

**Power / MDE — the honest two-level verdict:**
- **UNIT / within-worm level — WELL POWERED.** Whole-brain ~67–97 identified neurons/worm predicting a strongly-encoded behavior, with ~700–800 TEST volumes/worm. Neural→velocity decode in *C. elegans* is a large, established effect; `R²_own`/`R²_pop` clearing 0 vs shuffle has ample power (this is the readiness §4 unit-level argument). The binding power question is **not** "does neural predict behavior" (it does) but the **individual-specificity margin** below.
- **BETWEEN-INDIVIDUAL level (`Δ_mismatch`, `Δ_pop`) — ADEQUATE-BUT-MARGINAL, honestly bounded.** These are **paired** per-worm quantities over **N=38** worms, so the relevant variance is the **SD of the paired difference** `σ_Δ` (within-worm own-vs-mismatched), typically much smaller than the between-worm variance — this is the design's power advantage over R2. Analytic MDE ≈ `1.96·σ_Δ/√38 ≈ 0.318·σ_Δ`: for `σ_Δ ≤ 0.12` → MDE ≤ 0.038 (clears a 0.05 bar); for `σ_Δ ≈ 0.16` → MDE ≈ 0.05 (borderline); larger `σ_Δ` → under-powered. **Pre-registration requires a CPU power simulation at freeze**, with `σ_Δ` calibrated from (i) the on-disk fly pilot test–retest and (ii) 2–3 streamed Flavell worms' within-worm split variance, fixing the N floor **before** any margin is seen. **If the realized MDE on `Δ_mismatch` exceeds 0.05, the experiment is declared UNDER-POWERED and NOT run** (no repeat of the R2 near-miss). Per readiness §4: **do NOT claim between-individual re-identification at the V3 N≥40 standard on 38 worms** — this is a continuous paired within-worm decode margin, a different and better-powered object than binary re-id, and it is framed as exactly that.
- Secondary targets carry a pre-registered **multiplicity correction** (Holm over the 5 secondaries); only the primary (velocity) `Δ_mismatch` triggers the GO/NO-GO.

---

## 5. Baselines / controls (all pre-registered)
1. **Population-average predictor `P_{-w}`** — leave-one-worm-out shared decoder (the generic decoder the individual model must beat; GO rule 2).
2. **Mismatched-individual `I_{w'}`** — single-swap, difference-inside, swap-nested (the decisive individual-specificity control; GO rule 3; R2 F2 fix).
3. **Strong conventional decoder baseline** — the population decoder is a reduced-rank ridge / population-GLM (not a toy); it is the SOTA generic whole-brain→behavior decoder for *C. elegans*. Any "individual function helps" claim must exceed it (GO rule 2), so the result cannot be a generic-decoder artifact.
4. **Phase-shuffle / circular-shift null** — circularly time-shift behavior vs neural within the TEST window (preserves per-worm behavioral marginals + autocorrelation, destroys neural↔behavior coupling) → the null band `R²_own` must clear (GO rule 1).
5. **Behavior-occupancy nuisance baseline** — per-worm behavior-only predictor from early-window marginals/autocorrelation; the neural individual model must beat it (GO rule 4). The Flavell analogue of R2's population/date-mean baselines and BIOREC's amplitude-scale null: it strips the "individuality = behavioral state-occupancy" escape.
6. **Expression/amplitude is defeated by construction** (§3a: rank/z per neuron per worm on train stats; held-out-time where a static scale is uninformative) — so no separate amplitude competitor is needed, but a **z-score vs rank robustness arm** is pre-registered to confirm the verdict is not normalization-dependent.

---

## 6. Leakage-safety (pre-registered fixtures; design them, don't build the full harness yet)
**Invariants (any violation = leakage, run invalid):**
- The **held-out TEST window never touches** fit, hyperparameter selection, per-neuron normalization stats, behavior-standardization stats, or shared-neuron selection — all computed on TRAIN only and applied frozen.
- Per-neuron rank/z stats use **train-window ECDF/moments only**; behavior z-score uses train-window moments only.
- `P_{-w}` is fit with worm *w* **fully excluded** (leave-one-worm-out) — no leakage of *w* into its own population baseline.
- The temporal **GAP** between TRAIN and TEST is dropped from both (no adjacency leakage through slow autocorrelation).
- Bootstrap resamples **worms, not timepoints**.

**Pre-registered synthetic leakage fixtures (cheap to specify now, run at freeze):**
- **Positive-control worm:** synthesize a worm whose behavior is a known linear function of its neural state with **individual-specific weights** → pipeline must return `Δ_mismatch > 0`.
- **Null worm:** synthesize behavior as a **population-only** function (identical weights across worms) → pipeline must return `Δ_mismatch ≈ 0` (no false individuality).
- **Shuffle worm:** behavior phase-shuffled vs neural → `R²_own ≈ shuffle band` (no false prediction).
- **Normalization-leak probe:** verify that using full-recording (not train-only) normalization stats *inflates* `R²_own`, confirming the leakage channel is real and that the frozen pipeline closes it.

---

## 7. Claim boundary (honest, narrow)
A positive establishes **an individual-specific neural→behavior predictive function** (the worm's own identified-neuron→behavior mapping predicts its own held-out behavior beyond the shared population code, a mismatched individual, behavioral occupancy, and measurement scale) — in genetically identical worms, within one ~16-min recording, on a continuous behavioral readout. It is **NOT**: neural-state or weight **reconstruction** (L2); between-animal **re-identification** at the V3 N≥40 standard; stimulus-generalizing functional identity (these are free-behaving worms, no shared external stimulus); a causal/perturbation result (observational — causal endpoint remains DANDI 001075 / EXP-SNSR-01). **Individual-specific behavioral prediction ≠ neural reconstruction ≠ animal re-identification ≠ causation.**

## 8. Honest prior & disposition
Prior = **NEGATIVE / modest**: the whole-brain→locomotion code in these genetically identical worms is strong but largely **shared**, so the individual-specific gain over population + occupancy is plausibly small and may not clear MDE at N=38 — convergent with R2 (underpowered near-miss) and BIOREC (expression/shared-structure dominance). A null is the expected, valid finding. **Next gate:** director commits this design → freeze (pin the §3d knobs + run the §4 power sim + §6 fixtures) → **independent adversarial review** → gated run. **No run, no bulk download, no commit performed by this agent** (verification/design only).

---
*Design reuses the R2/V3/BIOREC rigor (single-swap unbiased null; amplitude-free rank signature; cluster-robust-over-individuals inference; a-priori MDE with under-power NO-GO; pre-committed reachable falsifier; leakage fixtures) applied to the Flavell 000776 structure — NOT a transplant of the Allen V3 specifics (no held-out-day, no shared stimulus, continuous behavioral prediction target).*

**Stage with (director):** `git add experiments/EXP-INDIV-FUNC/FLAVELL_DESIGN.md`
