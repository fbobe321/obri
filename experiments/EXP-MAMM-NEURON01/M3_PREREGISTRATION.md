# EXP-MAMM-NEURON01 — M3 PRE-REGISTRATION (the OBRI leg), TIMING-SCOPED

**Date:** 2026-11-23 · **Agent role:** OBRI experimental-design agent (DESIGN / PRE-REGISTRATION ONLY).
**Gate:** REPRODUCE-FIRST / MODIFY (`PRIOR_ART.md`). **Governing design:** `DESIGN.md` (M3 = single-compartment
conductance model fit by OBRI through the explicit L6 observation model + NI02/03/04 identifiability, scored
on leave-out-protocol-class + leave-out-cell held-out, returning calibrated per-conductance identifiability).
**Binding scope:** `M2_REANCHOR.md` — M2 is **FROZEN WITH A DOCUMENTED SOMATIC-AMPLITUDE/SHAPE CEILING**;
only the **spike-TIMING** feature class reproduces to Allen's < 2 SD bar.

> **⚠ STATUS — DESIGN ONLY. NOTHING BUILT, FITTED, RUN, OR SCORED.** No M3 model built, no fit, no held-out
> run, no real-data scoring, no new model-complexity search. CPU. **No git commit** (director commits this
> .md). This pre-registration must itself pass **independent design review**, and the **M3 build + held-out
> run remain OWNER-GATED** (see §5). This document is the concrete artifact the owner needs to decide whether
> to authorize that run — it does not pre-judge that decision.

---

## 0. Why this pre-registration is TIMING-SCOPED (the binding constraint from M2)

`M2_REANCHOR.md` froze the Allen all-active reference (cell **486239338** / model **496538888** /
NEURON **9.0.2** / AllenSDK **2.16.2** / eFEL **5.7.10**, true-Vm frame) and established, on the *sound*
cell with the *correct* eFEL feature definition (`AP_amplitude` = peak − threshold), that:

| feature class | M2 z vs Allen Core-2 repeat σ | M3-scorable? |
|---|---|---|
| **spike TIMING** (`time_to_first_spike`) | **z ≈ 0.9** — clears < 2 SD | **YES (primary)** |
| f–I / `Spikecount` **ORDINAL** structure | z ≈ 1.7 (high drive) – 2.0–2.4 (near rheobase); model under-fires ~40% | **caveated SECONDARY only** |
| `AP_amplitude` (peak − threshold) | z ≈ 3.0–4.3 | **NO — under the ceiling** |
| threshold `AP_begin_voltage` | z ≈ 5–14 | **NO** |
| spike width `AP_width` | z ≈ 54 | **NO** |
| absolute peak `peak_voltage` | z ≈ 11–16 | **NO** |
| resting `voltage_base` | z ≈ 8 | **NO** |

**Consequence (non-negotiable for M3 scoring):** M3 may be scored to < 2 SD **only** on spike timing
(primary) and — with an explicit borderline caveat and as a non-decisive secondary — on f–I *ordinal*
structure. **Absolute/relative spike amplitude, threshold, spike width, and resting Vm are OUT OF SCOPE for
M3 scoring** and must not be reported as M3 pass/fail features. Scoring M3 against a feature M2 itself does
not reproduce to < 2 SD would compare the OBRI leg to a reference that is *known wrong* on that feature — an
invalid test. This is the honest, documented consequence of the M2 freeze, and it narrows (does not void)
the MODIFY novelty angle (§6).

---

## 1. The two pre-registered primary endpoints (both TIMING-scoped)

Exactly two endpoints are claimed; nothing else. Both are frozen before any fit.

### E1 — GENERALIZATION of held-out spike TIMING

**Claim.** OBRI's M3 single-compartment conductance model, fit through the explicit L6 somatic
patch-clamp observation model, predicts **held-out spike-TIMING** responses on two orthogonal held-out axes
better than a simpler stated control and **competitively with** the Allen all-active served model (M2,
timing-scored), with the advantage CI-separated and uncertainty-gated.

**Pre-committed timing observables (frozen):**
1. **`time_to_first_spike`** (first-spike latency), the single M2-reproducing feature (z ≈ 0.9), scored as
   **|z| = |f_M3 − μ_rec| / σ_rec**, with **μ_rec, σ_rec the Allen Core-2 repeat mean/SD on the FIT split
   only** (the `M2_REANCHOR.md` §1 convention: σ from identical-stimulus repeat groups), extracted with the
   pinned eFEL 5.7.10 on the junction-corrected (−14.0 mV) true-Vm trace through L6.
2. **Spike-train timing distance — van Rossum distance, τ = 10 ms (FROZEN)** between the M3 predicted and
   recorded spike trains on each held sweep (lower = better). τ is **pre-committed and never tuned on the
   held split**. **Robustness (pre-registered, parameter-free):** the **SPIKE-distance** (Kreuz) is reported
   alongside as a τ-free confirmation; the GO decision rests on van Rossum, SPIKE-distance must agree in sign.

**Secondary, CAVEATED, NON-DECISIVE:** **f–I ORDINAL structure** — Spearman rank correlation between spike
count and injected current across the held protocol (does rate rise monotonically with drive, in the right
order?). Reported **only** as ordinal/rank agreement; the **absolute `Spikecount` z is NOT scored** (M2 is
borderline and the model under-fires ~40% — `M2_REANCHOR.md` §3). This endpoint cannot by itself trigger GO.

**Explicitly OUT OF SCOPE for E1 (do not score, do not report as M3 pass/fail):** `AP_amplitude`,
`peak_voltage`, `AP_begin_voltage`/threshold, `AP_width`, `voltage_base`/resting Vm (the M2 ceiling, §0).

**Comparison (frozen).** On each held-out axis, M3's timing metrics are compared against:
- **B0 — passive/linear** (RC, no spike): the floor. Produces no spikes → worst-case (saturated) van Rossum
  distance and undefined latency; the "does anything non-trivial beat an RC membrane" bar.
- **B1 — reduced LIF / AdEx**: the **stated simpler control** and a *fair* spiking competitor (EXP-NI01
  showed LIF-vs-AdEx are current-clamp-distinguishable at d′ 8–18 — not a straw baseline).
- **M2 — Allen all-active served model**, **timing-scored only** (its reproducing feature class).

**Pre-committed GO threshold for E1 (sign-aware, uncertainty-gated):**
> E1 is a **POSITIVE** result iff, on the **primary van Rossum timing distance AND `time_to_first_spike`
> |z|**, M3 **(a)** beats **B1 (LIF/AdEx)** with a **paired bootstrap CI (over held units) that excludes 0
> on the positive/correct-sign side**, on the **leave-out-protocol-class** axis (the decisively-powered
> axis, §4), **AND (b)** is **not worse than M2** (the M3−M2 paired-difference CI overlaps 0 or favours M3 —
> i.e. OBRI is *competitive with* the published reference on the feature M2 actually reproduces, not merely
> beating a trivial baseline). B0 is expected to be beaten trivially; failing to beat B0 aborts. The
> **leave-out-cell** axis is reported on the same rule but is **power-permitting / likely exploratory** (§4)
> — it can corroborate but, pre-registered, cannot alone carry or sink E1.

**Honest prior (stated, not assumed).** M2 reaches only z ≈ 0.9 on timing, and `σ_rec` for latency is wide
(≈ 28 ms, inflated by near-rheobase jitter). The expected, fully valid outcomes include **F1 (reproduction-
only):** M3 matches M2 timing but adds nothing over the simple baselines on held-out protocol classes; and
**F3 (baseline-tie):** LIF/AdEx is not beaten on held-out timing. Both are pre-registered honest negatives
(`DESIGN.md` §5), reported straight.

### E2 — CALIBRATED per-conductance IDENTIFIABILITY (from the TIMING observables)

**Claim.** M3 returns, **with preserved uncertainty**, a per-conductance verdict of which conductances are
**identifiable** vs **degenerate** *from the timing observables of the available current-clamp protocols*,
with a **calibrated** uncertainty statement — reusing the EXP-NI02/03/04 d′ / OED machinery wholesale.

**Method (reused verbatim — cite exact modules):**
- **OED / discriminating-protocol d′ search:** `experiments/EXP-NI02/exp_ni02_measurement_requirements.py`
  (`dprime()`, biological noise floor `BIO_COUNT_CV = 0.014`). For each conductance, search the available CC
  <!-- ⛔ DIRECTOR/REVIEW FLAG (M3_PREREG_REVIEW.md, MAJOR-4, verified): BIO_COUNT_CV=0.014 is a spike-COUNT CV and is the WRONG noise floor for a TIMING d′ search — it would inflate d′ and spuriously declare conductances identifiable. Must be replaced with the measured FIT-split TIMING σ (≈28 ms) before any freeze/run. CHANGES-REQUIRED; NOT run-ready. -->
  (** see DIRECTOR/REVIEW FLAG above — noise-floor bug, must fix before freeze **)
  protocol classes for the one that maximises predicted timing divergence when that conductance is perturbed.
- **Conductance-level identifiability with a nuisance refit:**
  `experiments/EXP-NI04/exp_ni04_calcium_identifiability.py` + `ca_sk_neuron.py` — the pattern of *refit the
  nuisance conductance(s) at each candidate value of the target, then score residual forward-divergence d′
  against the biological noise floor* (NI04 declared a parameter **unidentifiable** at residual d′ ≈ 1.1 vs
  a **threshold of 3**). **A conductance is scored IDENTIFIABLE iff residual timing d′ ≥ 3** (after refitting
  all other conductances), **DEGENERATE/UNIDENTIFIABLE otherwise** — the exact, pre-committed NI04 rule.
- **The measurement-that-would-resolve-it:** `experiments/EXP-NI03/exp_ni03_conductance_vc.py` +
  `conductance_neuron.py` (`vc_slow_relaxation`, `_dprime_counts`) — for each unidentifiable conductance,
  name the measurement (e.g. voltage-clamp isolation) that *would* resolve it, with its d′ advantage.
- **Preserve-uncertainty:** unidentified conductances are carried as an **observationally-equivalent set**
  (conductance vectors whose predicted FIT-split timing lies within the biological noise floor), **never
  collapsed to one best-fit value** (D5 rule; Marder & Taylor 2011 precedent).

**Pre-committed CALIBRATION check (frozen).** The observationally-equivalent set defines, per held sweep, a
**predicted timing interval** (e.g. a 90% band on `time_to_first_spike` / van Rossum distance from the
equivalent-set members). The calibration check is **coverage of that stated interval on HELD-OUT timing
responses**, computed via **split-conformal on the FIT split only** (the held split never enters interval
construction, §2):
> **E2 is an HONEST, VALID result iff** the equivalent-set interval is **calibrated** — empirical held-out
> coverage within tolerance of nominal (pre-commit **nominal 0.90, PASS band empirical ∈ [0.85, 0.95]**) —
> **regardless of whether any given conductance comes back identifiable or degenerate.** A verdict of
> "conductance X is **degenerate / unidentifiable** from the available CC-timing protocols, carried as a
> calibrated observationally-equivalent set" is a **VALID, pre-registered OUTCOME — NOT a failure.**
> The only E2 **negative** is **F2 — confidently-wrong:** a *tight* interval whose **empirical coverage ≪
> nominal** (the fit hides an unidentified timing-relevant conductance behind one value). F2 is itself a
> pre-registered, reportable finding (a documented mis-calibration of the method on mammalian cells).

**Degeneracy is cited as prior art, never claimed as discovery:** Prinz 2004; Achard & De Schutter 2006;
Marder & Taylor 2011; Nandi 2022 HOF (`PRIOR_ART.md` §1B). OBRI claims only a *calibrated, leakage-
controlled, protocol-and-timing-specific* identifiability verdict.

---

## 2. Leakage-safe held-out protocol (mirrors the SNSR leakage harness)

**Two orthogonal held-out axes** (`DESIGN.md` §4 — the design feature that distinguishes this from Allen's
within-cell held-out-noise test):
1. **Leave-out-PROTOCOL-CLASS:** fit on one CC protocol class (e.g. long-square steps), predict a **held-out
   class** (ramp, then noise). **This is the decisively-powered axis (§4).**
2. **Leave-out-CELL (within one excitatory cell type):** fit on a subset of cells, predict a **held-out
   cell's** timing responses. **Power-permitting / likely exploratory (§4).**

**Freeze discipline (what is frozen BEFORE the run — no test peeking):**
- The **cell / sweep / protocol-class / split manifest** is frozen before any fit (`DESIGN.md` §3).
- The **held-out protocol class and the held-out cell NEVER enter** fitting, feature-selection, per-sweep
  normalization, hyperparameter choice, the van Rossum τ, **or the E2 uncertainty calibration**. All
  per-sweep normalization constants, `μ_rec`/`σ_rec` for `time_to_first_spike`, and the split-conformal
  calibration set are computed on the **FIT split only**.
- **Freeze → serialize → reload with NO refit** before any held-out prediction (the SNSR §2(iii) rule).
- Report a **generalization curve** across held-out classes/cells, **not a single aggregate**.

**Leakage fixtures that MUST pass (synthetic/fixture only — executed before the real run; pattern reused
from `experiments/EXP-SNSR/snsr01_twin.py` + `tests/test_snsr01_leakage.py`):**
- **STRUCTURAL guard** (`assert_frozen_independent_of_held` analogue): corrupting every held sweep's recorded
  response (×1e6 / sign-flip / permutation / zeroing) must leave the frozen fitted conductance model and all
  fit-split-derived constants (`μ_rec`, `σ_rec`, τ, normalization, calibration intervals) **bit-identical**.
- **AUDIT guard** (`assert_no_held_in_audit` analogue): every model-internal read of a recorded sweep is
  logged by (cell, protocol-class); the fit/selection/calibration audit must be **disjoint from the held
  set**. Final scoring uses a **separate, explicitly-labelled unaudited channel** (held responses enter
  FINAL SCORING and nothing else).
- **GATED real run** (`run_eval` analogue): the evaluation **refuses `source="real"`** unless **both** an
  owner-gate token **and** `allow_real_eval=True` are supplied. All synthetic/leakage fixtures run first.

**Fit-on / predict-on split with no contamination:** B0, B1, M2, and M3 are all fit (where applicable) on the
**identical fit split** and scored on the **identical held split**; the complete decision procedure (all
baselines, the paired bootstraps, the GO rule) is frozen **inside** the evaluation harness before the run —
no evaluation, baseline, metric, or selection code is written after the freeze (SNSR §9 discipline).

---

## 3. Baselines + decision rules (summary)

| Rung | Model | Role | Scoring |
|---|---|---|---|
| **B0** | passive / linear RC | floor | timing (expected: no spikes → worst van Rossum, undefined latency) |
| **B1** | reduced LIF / AdEx | **stated simpler control** / fair spiking baseline | timing (van Rossum, latency \|z\|, f–I ordinal) |
| **M2** | Allen all-active served model (486239338 / 496538888) | published REPRODUCE-FIRST reference | **timing-scored only** (its reproducing class) |
| **M3** | OBRI single-compartment conductance model (L6 + NI02/03/04 identifiability) | **the contribution** | timing (E1) + calibrated per-conductance identifiability (E2) |

**Decision rule (one line):** **GO iff E1 positive** (M3 beats B1 CI-separated AND is not-worse-than M2, on
van Rossum + latency |z|, on leave-out-protocol-class, sign-aware and CI-gated) **AND E2 calibrated**
(held-out coverage ∈ [0.85, 0.95], with each conductance returned identifiable-or-degenerate honestly).
**Honest priors:** F1 (reproduction-only), F2 (confidently-wrong identifiability), F3 (baseline-tie) are all
pre-registered valid outcomes; negatives are reported straight, never reframed (`DESIGN.md` §5).

---

## 4. Power / feasibility — IS THE TIMING ENDPOINT DECISIVELY TESTABLE?

**Verdict: leave-out-PROTOCOL-CLASS timing is DECISIVELY testable; leave-out-CELL is UNDERPOWERED
(exploratory) with the currently-verified cell pool.**

- **Leave-out-protocol-class (decisive).** Within a single cell there are many suprathreshold sweeps across
  ≥3 protocol classes (steps / ramp / noise), each yielding a full spike train — so the van Rossum distance
  and `time_to_first_spike` have many scored units and good resolution. M2 confirms timing is a *non-
  degenerate, reproducing* feature (z ≈ 0.9), and B1 (LIF/AdEx) is a genuinely separable timing competitor
  (EXP-NI01 d′ 8–18). The M3-vs-B1 and M3-vs-M2 paired bootstraps over held sweeps are adequately powered on
  this axis. **This is the axis the GO rule rests on.**
- **Leave-out-cell (underpowered → exploratory).** The verified Allen API filter `[m__biophys_all_active$gt0]`
  returned **only 3 V1 Cux2-CreERT2 cells** (483101699 / 486239338 / 486262299; `PRIOR_ART.md` §1C); the full
  all-active catalogue is ~107 cells but spread across cell types. A single well-sampled excitatory type is
  unlikely to yield enough all-active cells with ≥3 protocol classes for a CI-separated leave-out-cell result.
  **Pre-committed minimum-cell gate:** if the frozen single-type manifest contains **< 5** eligible cells,
  leave-out-cell is reported as **exploratory / power-limited** and cannot carry or sink E1 (it corroborates
  only). The cell/sweep manifest is frozen before fitting and the realized n is reported with the result.
- **CPU cost.** CPU-only; reuse the gitignored **`external/venv310`** toolchain (AllenSDK 2.16.2 + NEURON
  9.0.2 + eFEL 5.7.10, compiled mechanisms). M3 is **single-compartment** (DESIGN scope guard) — far cheaper
  than M2's full-dendritic-morphology run (~108 s/sweep in `REPRODUCE.md` §3). Bound the GA fit: few cells,
  capped generations/population, one cell type (`DESIGN.md` §6). The NI02/03/04 identifiability analysis is
  cheap (reused wholesale). Per-cell NWB streaming only; **no bulk download**. A single per-cell NWB
  HEAD/size check at launch completes data verification (not now).

---

## 5. ⚠️ OWNER-GATE + the honest question to surface

**The M3 build + held-out run remain OWNER-GATED.** This pre-registration authorizes nothing to run; it is
the artifact the owner needs to decide. Independent design review of this document (and, at build time, the
harness + leakage fixtures) precedes any owner-gated run.

**Stated plainly for the owner:**
> M2 — the published Allen all-active reference this whole experiment reproduces-first — was reproduced
> **only on the spike-TIMING feature class** (`time_to_first_spike` z ≈ 0.9). Every amplitude/shape/resting
> feature sits **under a documented somatic ceiling** (z ≈ 3–54) even on the *sound* cell with the correct
> eFEL definition, and f–I is only borderline. So the M3 contribution, honestly scoped, can be claimed on a
> **timing-only** reference: a calibrated **held-out TIMING generalization curve** + **per-conductance
> identifiability of the conductances that set timing**. **The single honest question for the owner:**

> **Is a TIMING-ONLY-validated baseline worth authorizing the full M3 build + held-out run against — or
> should P1 pause here, given that the amplitude/shape dimension (where the all-active model's biophysical
> richness most matters) is out of scope and cannot be part of the M3 claim?**

This pre-registration does **not** pre-judge that answer. It makes both the opportunity (a genuinely
non-duplicative, calibrated timing + identifiability result, §6) and the cost (a narrowed, timing-only claim
on an underpowered leave-out-cell axis, §4) explicit so the owner can decide.

---

## 6. Honest-novelty statement vs Nandi 2022 / Gouwens 2018 (TIMING-scoped)

**What is prior art (must NOT be claimed):** fitting a biophysical single-neuron model to Allen data
(Gouwens 2018: 170 models; Nandi 2022: 9,200 all-active, 40-model HOF/cell); the existence of conductance
**degeneracy** (Prinz 2004 / Achard & De Schutter 2006 / Marder & Taylor 2011 / Nandi HOF); within-cell
held-out generalization to **one novel stimulus type** (Nandi's noise-stimulus test). Nandi even reports that
`time_to_first_spike` is "captured particularly well" — so a bare timing fit is **not** novel.

**What remains genuinely non-duplicative, now TIMING-scoped:**
1. A **leakage-safe held-out TIMING generalization CURVE across leave-out-PROTOCOL-CLASS × leave-out-CELL** —
   Nandi tests within-cell to one novel stimulus type and reports **no calibrated curve**; nobody reports a
   systematic cross-protocol-class × cross-cell *timing* generalization curve under explicit leakage control.
2. **CALIBRATED per-conductance identifiability from the timing observables** (coverage-validated
   observationally-equivalent set + a resolvable/unresolvable verdict per conductance, naming the measurement
   that would resolve the degenerate ones) — Nandi's 40-model HOF is an **uncalibrated** empirical ensemble
   with **no coverage validation and no per-conductance identifiability verdict**. This is exactly the
   EXP-NI02/03/04 machinery, not yet applied to mammalian cells.

**Honest caveat on the narrowing.** Scoping to timing **shrinks** the novelty surface: the amplitude/shape
features — where the all-active model's multi-compartment biophysical detail is most expressed — are
explicitly excluded from the M3 claim (the M2 ceiling, §0). The remaining angle is specifically *"can OBRI
predict held-out spike TIMING across protocol classes/cells, and return a calibrated identifiability verdict
on the conductances that set timing?"* — narrow, but **not** published by Gouwens 2018 / Nandi 2022, and a
**bounded negative is a valid pre-registered outcome.**

---

## 7. Provenance / honesty footer

Design + pre-registration ONLY. **No M3 model built, no fit, no held-out run, no real-data scoring, no new
model-complexity search, no bulk download, no git commit** (director commits this .md). Reuses the published
Allen reproduction (Gouwens 2018 Nat Commun 10.1038/s41467-017-02718-3; Nandi 2022 Cell Reports
10.1016/j.celrep.2022.111176; Gouwens 2019 Nat Neurosci 10.1038/s41593-019-0417-0) as REPRODUCE-FIRST, and
the EXP-NI02/03/04 identifiability/OED machinery (`experiments/EXP-NI02..04/`, `docs/MEASUREMENT_REQUIREMENTS.md`)
and the EXP-SNSR leakage-harness discipline (`experiments/EXP-SNSR/snsr01_twin.py`,
`tests/test_snsr01_leakage.py`) as the templates. **Boundaries held** (`DESIGN.md` §0): methodology transfer
≠ biology transfer; prediction ≠ reconstruction; mammalian relevance ≠ human-brain generalization;
`[MEASURED]` vs `[INFERRED]`; preserve-uncertainty over hiding unidentified conductances. **No result
reframed to look positive:** the scope is timing because that is the only feature class M2 reproduces, and the
pre-registration says so plainly. **The M3 build + held-out run remain owner-gated; this pre-registration must
pass independent design review first.**
