# EXP-MEASREQ — One Measurement Requirement to Distinguish FUNCTIONAL from ADAPTIVE Synaptic State

**OBRI Overnight Campaign 2026-11-21, Track 4 (biological measurement requirements). Analysis/design — NO heavy
compute.** Owner-authorized. This is a *measurement-specification* derivation grounded entirely in already-reviewed
OBRI findings; it launches no new simulation and claims no biological reconstruction.

**Grounded in (all adversarially reviewed):** SYNPHYS01 (`8d503ea`/rev `f57ccb1`), SYNSNN01–05
(`docs/research/SYNSNN0*_RESULTS.md`), CKPT-MIN01 (`b266978`/rev `1d78398`), DURST01 (`ed1d20f`/rev `fcfcf63`,
REAL optical), MMCOMBO01 (`docs/research/MMCOMBO01_RESULTS.md`, REAL optical+electrical), BIORECON01
(`docs/research/BIORECON01_RESULTS.md`, REAL), the measurement-design feasibility/evidence assessments
(`docs/bio_reconstruction_gap/MEASUREMENT_DESIGN_FEASIBILITY.md`), and the gap synthesis
(`docs/bio_reconstruction_gap/BIO_RECONSTRUCTION_GAP.md` §7–§11; `docs/OVERNIGHT_REPORT_2026-11-20.md`).

Throughout, **[MEASURED]** = real biology, **[IN-SILICO]** = modeled assumption, **[UNMEASURED]** = named gap.

---

## 1. The observability gap — what cannot currently be distinguished

**FUNCTIONAL state** = what a synapse computes now (its input→output map: mean strength + short-term plasticity).
**ADAPTIVE state** = the stored/latent difference that governs how it will *change* under future learning.

Three reviewed results pin the gap precisely:

1. **The functional state is fully specified by mean + STP (C1), and is provably BLIND to the release-statistics
   factorization.** [IN-SILICO] CKPT-MIN01 (RESULT 1) + SYNSNN01: the STP fingerprint is recovered at **C1**
   (mean + `{U, τ_rec, τ_fac}`); **adding release statistics (C2 = `n, Pr`) gives ZERO functional-mean gain** —
   `n×Pr` is degenerate for the mean response (a *preserved negative*, nRMSE unchanged below the noise floor).
   DURST01 (RESULT 3a) reproduces this degeneracy on **REAL** optical data: a single-condition `{M,V}` fits
   *every* `n` (N=1→p0.20, N=12→p0.020 reproduce `{M,V}` identically). So two synapses can be matched in
   mean+STP — functionally equivalent, divergence ≤ Monte-Carlo noise (SYNSNN05 verified across-config mean
   spread 0.0044 < MC SE 0.0116) — while differing in hidden per-trial **release variance**.

2. **That functionally-invisible release-variance channel is exactly what drives ADAPTIVE divergence — but only
   CONDITIONALLY.** [IN-SILICO] SYNSNN04/05 + CKPT-MIN01 (RESULT 2, the adaptive centerpiece): functionally
   equivalent synapses with different hidden `n×Pr` **diverge under learning** (held-out LTD, C2 recovery 1.01
   CI[0.93,1.10] PASS vs C1 FAIL; efficacy ∝ per-trial release variance r=0.88–0.98; collapses to **exactly 0**
   under deterministic content). This **survives config-blind multiplicative homeostasis + 20× prolonged
   learning** (SYNSNN05, held-out z 7.4→14.0). **But the C2 requirement is REGIME-conditional** (CKPT-MIN01
   review MAJOR): divergence exists *only when plasticity reads per-trial release variance NONLINEARLY*
   (supralinear-Ca / release-dependent). In a near-linear/saturating regime, or under amplitude-blind timing
   (STDP) rules, **C1 suffices for adaptive fidelity too** — functional equivalence *does* imply adaptive
   equivalence there.

3. **The release-variance channel is only PARTIALLY observable, and combining measurements helps but does not
   resolve it.** [MEASURED] DURST01: direct optical + within-synapse Ca-sweep *reduces but does not eliminate*
   the `n×Pr` degeneracy (physical `n` recovered for only 7/27 boutons; `n` leans on orthogonal spatial
   super-resolution). MMCOMBO01: a within-synapse Pr-lever lifts held-out coverage (Dürst 0.19→0.81; Allen
   0.58→0.75) but **stays sub-nominal** (0.95), with `n` finite-but-poorly-pinned (median CI width 43.5).
   BIORECON01: marginal calibration is achievable at a ~3× width cost, but **conditional per-synapse calibration
   still fails for a minority** (Allen ~16% of synapses <0.80 coverage).

**The gap, stated exactly.** From any set of measurements that pin only the FUNCTIONAL state (mean + STP —
electrical multi-pulse or optical amplitude), you **cannot** determine the ADAPTIVE state, for two coupled
reasons: *(i)* the discriminating latent variable (per-trial release variance / the `n×Pr` factorization) is
**degenerate for the functional readout** — invisible by construction — and only partially recoverable even with
the best accessible release channel; and *(ii)* **whether that variable matters** for the adaptive state is
conditional on the **plasticity operating regime** — whether real plasticity reads release variance nonlinearly —
and *that regime has never been measured in situ in any preparation* [UNMEASURED]. Consequently you cannot tell
apart "pure activity/computation" (a synapse whose observable output fully determines its future trajectory) from
"a stored/latent adaptive difference" (a synapse whose *identical* output hides a divergent learning trajectory).
**Critically, measuring release variance alone does NOT close the gap** — without the regime you cannot tell
whether a measured release-variance difference is adaptively load-bearing or inert.

---

## 2. The measurement requirement

**REQUIREMENT (the one unresolved channel):** To distinguish FUNCTIONAL from ADAPTIVE state you must obtain an
**in-situ localization of the plasticity operating regime** — a *causal* measurement, at a single synapse, of how
an induced long-term plastic change (Δefficacy) **depends on that synapse's per-trial release variance** — i.e.
the **sign and curvature of Δefficacy vs release-variance** — **co-registered with a resolved release-variance
measurement on the same synapse.**

Concretely, on the *same* identified synapse/bouton, within one preparation:
- **(A) Release-variance channel** [accessible, already validated]: per-trial release amplitude → noise-corrected
  trial-to-trial variance, with a **within-synapse Pr-lever** (Ca-sweep optically, or multi-frequency/STP
  electrically) to move along the binomial variance–mean parabola, plus — for `n` — an **orthogonal spatial
  super-resolution** channel (release-site localization). *Resolution:* single-synapse, per-trial (≥~100 trials
  per Pr state; ≥2 Pr states), SNR high enough to noise-correct variance (DURST01: SNR<2 at low Ca corrupts the
  low-Pr point).
- **(B) Regime channel** [the UNMEASURED requirement]: a standardized **plasticity-induction protocol** (LTP/LTD)
  at that same synapse with a **pre/post quantal readout**, across synapses (or Ca conditions) that **span a
  range of release variance at matched mean+STP**, yielding the measured function **Δefficacy = f(release
  variance)**. *Resolution:* the slope/curvature of `f` must be resolvable above biological efficacy noise
  (CKPT-MIN01 adaptive noise floor ≈ 0.0013 [IN-SILICO]; the real floor sets the needed synapse count).

**Why NECESSARY.** *(A) alone is insufficient* — it is degenerate for function (step 1) and, even perfectly
resolved, says nothing about whether the variance is read (step 2). *(B) is the missing determinant* — CKPT-MIN01's
MAJOR correction proves the entire functional≠adaptive distinction is *regime-conditional*; without directly
measuring the regime you cannot decide whether a given synapse's checkpoint minimum is C1 (functional=adaptive) or
C2 (functional≠adaptive). No OBRI experiment, and no accessible dataset, has measured this channel.

**Why SUFFICIENT (bounded, in-silico-grounded — NOT a biological-sufficiency claim).** [IN-SILICO] The pair
{resolved release statistics, regime} is exactly C2 *plus its conditioning variable*. CKPT-MIN01 shows C2 recovers
adaptive fidelity (recovery ~1.0, CI-separated) **in the nonlinear-variance regime**, and C1 suffices otherwise;
so knowing *which regime a synapse is in* converts a functional observation into an adaptive-state prediction
within the tested model families. This is *model-internal* sufficiency under the assumed binomial-release /
published-plasticity-rule families — **not** established biological sufficiency (see §6).

---

## 3. Orthogonality — why (B) adds information no existing channel carries

- **Orthogonal to mean+STP (the functional channel).** By the §1-step-1 degeneracy, the functional readout is
  *invariant* to the `n×Pr` factorization; the regime readout is the *derivative of plasticity w.r.t.* that
  factorization. One carries zero information about the other — mean+STP cannot predict `f`, and `f` cannot be
  inferred from mean+STP. This is the orthogonality the measurement-design matrix demands
  (`MEASUREMENT_DESIGN_FEASIBILITY.md`: "each orthogonal measurement pins different physics").
- **Orthogonal to the release-variance channel itself.** Release variance gives the *magnitude* of the hidden
  signal; the regime gives whether plasticity *reads* it — independent axes. SYNSNN05 makes this concrete and
  non-trivial: at *identical* release statistics, efficacy∝variance (r=0.88–0.98) in the nonlinear regime but
  **collapses to exactly 0** under deterministic/near-linear content. Same release statistics, opposite adaptive
  consequence → the regime is a genuinely separate measurement axis, not a re-packaging of (A).
- **Causal, not correlational → model-mismatch robust.** (B) *induces* plasticity and *varies* release variance,
  reading the input→plasticity map directly, rather than *inferring* it through a release model. This is the
  explicit antidote to the SYNSNN03 failure mode (binomial-variance inference is fragile and *confidently wrong*
  under non-binomial/correlated release) and to MMCOMBO01/BIORECON01's residual model-mismatch: a measured
  `Δefficacy = f(variance)` does not assume the release model the degeneracy analysis depends on.

---

## 4. A concrete falsification test

The requirement asserts (a) functionally-equivalent synapses with different measured release variance **diverge
adaptively** in real biology, and (b) the regime channel `f` **determines** that divergence. It is falsified by a
decisive real-data negative:

> Take real synapses **matched in mean + STP** (functionally equivalent, verified as in SYNSNN05) but spanning a
> **measured range of per-trial release variance**. Apply a standardized LTP/LTD induction with a per-synapse
> quantal readout. **If measured Δefficacy is independent of measured release variance** — slope of
> `f = Δefficacy vs release-variance ≈ 0, CI includes 0, across the synapse population — THEN** functional
> equivalence implies adaptive equivalence for that synapse class: the nonlinear-variance regime is absent, the
> checkpoint minimum reverts to **C1**, and the regime measurement is **NOT necessary** (the functional/adaptive
> distinction collapses there). Conversely, a slope CI-separated from 0 confirms the regime is load-bearing and
> the requirement stands.

This is the **real-data instantiation of SYNSNN05's deterministic-content control** ("spread collapses to exactly
0 when the variance channel is removed") — flipped into a biological falsifier. A **pre-registrable in-silico
harness is runnable now** (reuse the SYNSNN04/05 degenerate configs + all four plasticity rules + the
matched-state noise floor; no new machinery) to fix the protocol, the slope estimator, and bootstrap-CI decision
rule *before* any biological run — but the harness **validates the test design, not biology**.

---

## 5. Which accessible real dataset could test it

Honest split — one half is accessible and already anchored, the other is a named data blocker:

- **(A) release-variance half — ACCESSIBLE and validated.** **Dürst 2022** (optical iGluSnFR + within-synapse
  Ca-sweep, 27 Schaffer-collateral boutons, Zenodo `10.5281/zenodo.6997651`, **CC-BY-4.0**) supplies per-synapse
  release variance + the Pr-lever (DURST01, MMCOMBO01). **Allen SynPhys** (`synphys_r2.1_small.sqlite`,
  Campagnola 2022) supplies electrical variance + STP on 745 pairs. These are the measured-biology anchors for
  the mean+STP and release-variance channels.
- **(B) regime half — NO confirmed open dataset (the blocker).** No accessible archive co-registers a
  **plasticity-induction (LTP/LTD) quantal readout** with **single-synapse release variance on the same
  synapse**. This is the direct parallel to MMCOMBO01's STEP-0 result that the ideal combination *"does not exist
  in open data."* Neither Dürst (no induction arm) nor Allen SynPhys (no LTP/LTD + quantal) provides it.
  - **Nearest candidate class** (needs verification, not asserted): **optical-quantal (iGluSnFR) presynaptic-LTP**
    datasets — the one technique that reads release-variance *and* plastic change on the same imaged bouton. The
    **Costa & Froemke 2015** release-dependent-plasticity line (the published rule reused in CKPT-MIN01/SYNSNN04)
    is the mechanistic precedent, but its **open-data availability and per-synapse pairing are UNVERIFIED here.**
  - **FLAG — owner data-access / ORI evidence search needed.** Confirming a license-clean, per-synapse
    optical-quantal + plasticity-induction dataset requires a verified ORI evidence search (the discipline used in
    the gap doc §4). **Absent that, (B) is a PROPOSED experiment with a named, honest data blocker**, exactly like
    the gap doc's "explicit missing measurement" entries — not a ready-to-run open re-analysis.

---

## 6. Honest limits — what this requirement still cannot resolve

- **In-silico ≠ biological.** The entire C1/C2, regime-conditionality, and sufficiency chain is modeled
  (SYNSNN04/05, CKPT-MIN01); C2 recovery ~1.0 is model-internal under the assumed binomial-release + published
  rule families. The regime channel's *existence* in real synapses is precisely what is UNMEASURED — the test
  could return the collapse-to-C1 negative.
- **`n`-vs-`Pr` stays under-identified.** Even with (A)+(B), absolute `n` is weakly pinned without spatial
  super-resolution (DURST01 7/27 physical `n`; MMCOMBO01 median `n`-CI width 43.5). The requirement localizes the
  *regime*, not the microscopic release machinery — **no parameter-recovery claim**.
- **Conditional calibration + heterogeneity unaddressed.** BIORECON01: a minority of synapses mis-calibrate badly
  (heavy-tailed, Allen std(z)≈10); the regime measurement does not fix per-synapse heterogeneity.
- **Presynaptic-axis only.** This resolves the *presynaptic release-variance* axis of functional/adaptive. The
  postsynaptic/intrinsic adaptive state (gap-doc H3) and neuromodulatory state (H2) are separate, unresolved gaps
  — a variance/second-moment-sensitive *homeostasis* controller (SYNSNN05's explicit UNTESTED gap) could also
  move the adaptive state through a channel this requirement does not probe.
- **Reduced prep, single synapse, not behavior-paired.** Dürst/Allen are mammalian slice; no whole-nervous-system,
  no behavior pairing, no human same-neuron chronic data (the standing OBRI human data blocker). Decoding/behavior
  ≠ memory; this is a synaptic-mechanism measurement spec, not a brain-reconstruction claim.

---

## The requirement, crisply

> **Functional measurements (mean + STP) are provably blind to the synaptic variable that governs future learning,
> and measuring that variable (release variance) is not enough — its adaptive relevance is conditional on the
> plasticity operating regime, which has never been measured in situ. Therefore the one necessary, orthogonal,
> currently-missing measurement to distinguish FUNCTIONAL (activity/computation) from ADAPTIVE (stored plastic)
> state is a causal, single-synapse readout of how induced long-term plasticity depends on per-trial release
> variance (the sign/curvature of Δefficacy vs release-variance), co-registered with a resolved release-variance
> measurement on the same synapse. The release-variance half is accessible today (Dürst CC-BY; Allen SynPhys); the
> regime half is a named open-data blocker (no dataset pairs plasticity induction with single-synapse release
> variance) — flag owner/ORI data-access. Falsifier: if measured Δefficacy is independent of measured release
> variance across mean+STP-matched synapses (slope CI includes 0), functional equivalence implies adaptive
> equivalence and the requirement collapses to C1.**
