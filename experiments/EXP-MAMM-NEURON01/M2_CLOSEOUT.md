# EXP-MAMM-NEURON01 — M2 CLOSE-OUT (feature-level / junction-corrected reconciliation)

**Date:** 2026-11-22 · **Agent role:** OBRI reproduction agent (Milestone-5 discipline).
**Scope:** the ONE bounded close-out flagged in `REPRODUCE.md` §6.1 — reconcile the sim-vs-recorded
comparison at **Allen's REPORTED fit-quality level** (per-feature z-score, junction-potential corrected,
in Allen's **optimization regime**) rather than raw trace RMSE at 2.5× rheobase. **CPU-only. Reused the
existing gitignored venv/model/traces; 2 new near-rheobase NEURON sims only. No M3 build, no held-out
run. No git commit (director commits the .md). External venv/model/traces remain gitignored.**

This document supersedes the "next gate item #1" in `REPRODUCE.md` §6 and sets the quantitative M2 verdict.

> **⚠ UPDATE 2026-11-23 — see `M2_VERSIONFIX.md`.** The NaV/NEURON-version hypothesis asserted in §0 and
> §4 below ("most plausibly a NaV current-magnitude change between NEURON ~7.x and 9.0.2") was **tested
> and FALSIFIED.** The model gives **bit-identical** output under NEURON **7.8.2 (last 7.x), 8.0.2, and
> 9.0.2** (spike peak −9.402 mV, baseline −81.761 mV, in all three). A cross-cell control
> (cell 486239338 / model 496538888) run through the identical pipeline **rests at −90 mV and overshoots
> 0 mV**, proving the pipeline is sound. The amplitude collapse is **specific to cell 483101699's
> published model artifact** (an outlier fit), **not** a NEURON version change and **not** a generic
> driver bug. Read §4's version attribution below as **superseded**; M2 remains BLOCKED on this cell for
> the narrower, documented reason. Full tests and the M2 freeze/blocked verdict: `M2_VERSIONFIX.md`.

---

## 0. Headline verdict

**Does the reproduction match Allen's reported fit quality at the feature/z-score level? → NO (PARTIAL).**
A subset of features (spike **timing / adaptation / f–I rate**) reproduces within or near Allen's reported
bar, but the **voltage-amplitude features (resting Vm, spike-peak amplitude, spike threshold, spike
width)** miss by **9–78 experimental SD** — far outside Allen's reported "**typically < 2 SD**" training
error. **The junction-potential correction does NOT close the gap** (it was already applied consistently;
see §2). The residual is a genuine **voltage-amplitude reproduction defect** whose signature (timing
preserved, amplitude grossly wrong) points to a **NEURON 9.0.2 vs ~7.x mechanism/mod-file discrepancy**,
not a pipeline/stimulus/junction error.

**→ M2 is NOT frozen as the quantitative baseline. It needs a version-matched re-run (NEURON 7.x — the
version the Allen all-active models were produced on) before it can serve as the quantitative reference
M3 is scored against.** The toolchain/pipeline reproduction and the *qualitative* f–I/timing structure
stand (as in `REPRODUCE.md`); the *quantitative* fit does not reproduce under NEURON 9.0.2. This is a
**documented partial-with-caveat / needs-version-matched-re-run** outcome — an acceptable honest result.

---

## 1. Allen's REPORTED fit-quality metric (what we must match), with source

**Metric (verified from primary source, access 2026-11-22):** Allen/Nandi quantify an all-active model's
fit as a **per-feature z-score**, NOT raw trace RMSE:

> "z-Score = |f_i − μ_i| / σ_i, where the feature value f_i is measured from the output traces of the
> models while μ_i and σ_i are the experimentally measured mean and standard deviation."

The optimization is a **BluePyOpt multi-objective evolutionary algorithm** (DEAP + NEURON) whose objectives
are these per-feature z-scores across multiple current-injection protocols. Reported fit quality:

> "the error for the entire training set across models being typically **less than 2 standard deviations**
> from the experimental values"

and specifically "resting potential, spike amplitude, time-to-first spike, and spike frequency were
captured particularly well." The training z-score is capped at 250 to prevent divergence on non-spiking
models.
**Source:** Nandi et al. 2022, *Cell Reports* 39(13):111176, DOI 10.1016/j.celrep.2022.111176 (PMC9793758,
full text read this pass). Consistent with Gouwens et al. 2018 (*Nat Commun* 10.1038/s41467-017-02718-3)
feature-based GA fitting.

**Bar for M2:** a faithfully reproduced model, run on the training sweeps, should show per-feature
z-scores **typically < 2 SD**, and in particular should capture **resting potential and spike amplitude**
well.

The pipeline implements exactly this convention: `allensdk.internal.model.biophysical.fit_stage_1`
extracts experimental target features (mean **and** stdev) per feature from the Core-2 repeat sweeps
(our `.../fit_stage_1.py` lines 220–270), so the z-score denominators are the measured biological
trial-to-trial SDs.

---

## 2. Junction-potential correction — applied, and it does NOT close the gap

**Code-verified convention (two consistent frames, same model-vs-data offset):**
- **Optimization frame (true Vm):** `fit_stage_1.py` line 219–226 does `jxn = -14.0; v += jxn` on the
  **recorded** trace → experimental features are extracted from `recorded_raw − 14 mV`.
- **Simulate/output frame (raw pipette):** `model/biophysical/utils.py:get_recorded_data` line 326 does
  `v = v − junction_potential` = `model_raw + 14 mV` → the **model** is shifted up to match raw recorded.

Both frames yield the **same** model−recorded voltage difference: `model_raw − (recorded_raw − 14)` =
`(model_raw + 14) − recorded_raw`. The prior `REPRODUCE.md` driver compared `get_recorded_data` output
(`model_raw + 14`) against **raw** recorded — i.e. it was **already internally consistent in the raw
frame**, so the −14 mV correction was effectively already in place. This close-out re-did the comparison
explicitly in Allen's **true-Vm (junction-corrected) optimization frame** (`sim_true = model_raw`,
`rec_true = recorded_raw − 14`) and confirms:

| Quantity (true-Vm frame) | Model | Recorded (exp) | Gap |
|---|---|---|---|
| Resting/baseline Vm | **−81.76 mV** | **−92.04 mV** (σ 0.31) | **+10.3 mV** (persists) |

The ~10 mV baseline offset flagged in `REPRODUCE.md` §4 is **real after junction correction**, not a
framing artifact. The model's own `v_init = −90 mV` and fitted `e_pas` (−73…−83 mV) target a resting near
−90/−92; under NEURON 9.0.2 the model instead settles to −81.8 mV over the 1 s pre-step window.

---

## 3. Feature-level z-score comparison, in Allen's optimization regime

**Regime fix:** `REPRODUCE.md` compared at **+250 pA ≈ 1.7× rheobase** (recorded rheobase ≈ **150 pA**,
newly measured — cell non-spiking ≤140 pA, spiking from 150 pA). Feature-optimized models are expected to
diverge at high drive, so this close-out compares at the **actual fit.json training sweep 51 = 190 pA**
and at **150 pA (rheobase / Core-2 repeats)** — the sweeps in Allen's optimization band.

**Experimental μ, σ** from the **150 pA Core-2 repeat sweeps {49,58,59,60}** (junction-corrected),
following Allen's extraction. **Model features** from the two new NEURON 9.0.2 sims, true-Vm frame.

### Sweep 51 — 190 pA (the fit.json training sweep)

| Feature | Model | Exp μ | Exp σ | **z-score** | vs Allen <2 SD |
|---|---|---|---|---|---|
| resting/baseline Vm | −81.76 mV | −92.04 | 0.31 | **33.2** | ✗ gross |
| spike-peak amplitude | **−9.40 mV** | +32.39 | 0.54 | **77.7** | ✗ gross |
| spike threshold | −58.82 mV | −49.01 | 0.42 | **23.6** | ✗ gross |
| spike width | 0.869 ms | 0.763 | 0.012 | **8.9** | ✗ |
| first-spike latency | 35.5 ms | 129.8 | 20.6 | 4.6 | ~ (moderate) |
| f–I rate | 7.0 Hz | 4.5 | 1.29 | 1.9 | ✓ |
| mean ISI | 153.1 ms | 215.9 | 43.7 | 1.4 | ✓ |
| adaptation ratio | 1.275 | 1.179 | 0.23 | 0.4 | ✓ |

**Mean spike-shape + baseline z ≈ 36 SD** (vs Allen's reported < 2 SD).

### Sweep 49 — 150 pA (rheobase / Core-2)

- Model: **0 spikes**; recorded: 6 spikes (repeat mean 4.5 ± 1.3). The model is **subthreshold where the
  cell fires** → resting-Vm z = 33.2 as above; spike features undefined (no model spikes). Combined with
  the over-firing seen at +250 pA (29 vs 18 in `REPRODUCE.md`), the model's **f–I curve is distorted**:
  higher apparent rheobase near threshold, over-firing at high drive.

**What reproduces (within/near Allen's bar):** spike **timing** (ISI z 1.4), **adaptation** (z 0.4),
**f–I rate** at 190 pA (z 1.9), latency (z 4.6, moderate). **What fails (gross):** every **voltage-
amplitude** feature — resting Vm (z 33), spike-peak amplitude (z 78), threshold (z 24), width (z 9).

---

## 4. Diagnosis — most likely cause

The **spike peaks do not cross 0 mV** (−9.4 mV at 190 pA; +3.9 mV at 250 pA in the prior pass — two
independent sims agree), yet **spike timing, ISI and adaptation are approximately correct**. A pipeline,
stimulus, electrode or junction error would corrupt **timing** too; it does not. A defect that leaves
timing intact but collapses **spike amplitude and resting Vm** (both voltage-amplitude quantities) is the
classic signature of a **mechanism/mod-file current-magnitude discrepancy** — most plausibly the **NaV /
sodium mechanisms behaving differently when compiled/run under NEURON 9.0.2 (HEAD 2026-08) vs the
NEURON ~7.x (2018) the Allen all-active models were fit and validated on** (a changed global default,
a units/API shift across the NEURON major, or integrator behavior). This is the caveat already flagged in
`REPRODUCE.md` §1/§4, now **quantified**: it is large enough to **block** a quantitative M2 freeze, not a
documentable-and-proceed rounding gap.

Ruled out as the primary cause: junction potential (§2, already applied); high-drive extrapolation regime
(§3, the gap holds at the 190/150 pA training sweeps); feature-extractor fairness (same Allen extractor
for sim and recorded); subsampling peak loss (sim runs at the 200 kHz stimulus rate — no subsampling in
`get_recorded_data`).

---

## 5. M2 status and what proceeds

- **Toolchain + pipeline reproduction: FROZEN / runnable** (unchanged from `REPRODUCE.md` §5 — pinned
  versions, SHA-pinned model+stimulus, compiled mechanisms, saved driver + traces, all gitignored).
- **Quantitative M2 baseline: NOT FROZEN.** Under NEURON 9.0.2 the model does not reproduce Allen's
  published < 2 SD feature fit (voltage-amplitude features z = 9–78). **Freezing M2 as the quantitative
  reference requires a version-matched re-run on NEURON 7.x** (and re-check of the per-feature z-scores
  against < 2 SD). If a 7.x re-run still shows the amplitude collapse, escalate to a mod-file audit.
- **Pre-registration of the 2 endpoints** (leave-out-protocol-class × leave-out-cell generalization curve;
  calibrated identifiability) is a **design** activity and may proceed **in parallel**, but it must record
  that **M3 cannot yet be scored against a quantitative M2** until the version-matched M2 freeze lands.
  No M3 build / held-out run (unchanged gate: pre-registration + independent review + owner approval).

**Honesty footer.** Reproduction of published Allen work only (Gouwens 2018; Nandi 2022; Gouwens 2019).
CPU-only; reused gitignored venv/model/traces + 2 new near-rheobase sims; external artifacts remain
gitignored and uncommitted (director commits this .md). No result reframed to look positive: the
qualitative/timing match is real, the quantitative voltage-amplitude fit under NEURON 9.0.2 is not, and
M2 is held open pending a version-matched re-run.

**Repro artifacts (gitignored):** `external/run_515175354/model_sim_rheo.py` (driver),
`compare_rheo.json` (model features, sweeps 51/49, true-Vm frame), `traces_rheo.npz` (raw traces);
experimental μ/σ from Core-2 repeats {49,58,59,60}. fit.json: `junction_potential = −14.0`,
training `sweeps:[51]` (190 pA).
