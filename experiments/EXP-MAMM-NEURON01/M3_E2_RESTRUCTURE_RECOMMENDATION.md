# EXP-MAMM-NEURON01 — M3 PAUSED; E2 Restructuring Recommendation

**Owner decision (2026-11-23):** PAUSE M3 as pre-registered. This doc is the concise E2 restructuring recommendation requested: scientific advantages, remaining uncertainties, required data. **Design/recommendation only — no build, no run; any run remains owner-gated.**

## 1. What is being paused vs restructured
- **PAUSED — the M3 experiment as framed (E1-led):** "OBRI's single-compartment conductance model beats a LIF/AdEx baseline on held-out spike TIMING." The independent design review (`M3_PREREG_REVIEW.md`, director-verified) found this is **not worth a run**: the LIF baseline is weak (timing is LIF's home turf; the cited NI01 d′ is a spike-*count* model-vs-model divergence, not a timing fit — a category error), the cross-cell generalization axis is **data-blocked** (only 3 all-active V1 Cux2 cells, one is the M2 anchor), and the gold-standard all-active model itself reaches only z≈0.9 on timing. Most likely outcome: a pre-registered tie.
- **RESTRUCTURE AROUND E2 — the calibrated per-conductance identifiability question.** Reframe the OBRI contribution away from a performance claim and toward a **measurement-sufficiency** claim: *given the open Allen current-clamp timing observables, which conductances of a biophysically-detailed model of this cell are identifiable vs degenerate — returned with calibrated uncertainty and, for each degenerate conductance, the specific measurement that would resolve it.*

## 2. Scientific advantages of the E2 restructuring
1. **Genuinely non-duplicative** vs Nandi 2022 / Gouwens 2018. Their Hall-of-Fame ensembles are *uncalibrated*, within-cell, and return no per-conductance identifiable/degenerate verdict. E2 produces exactly that verdict plus a **resolving-measurement map** — a deliverable neither the Allen pipeline nor Nandi provides.
2. **Mission-aligned.** E2 answers the crux question OBRI actually cares about — *what measurement is needed to pin the model* — rather than "does our model beat a weak baseline." It is the single-neuron instantiation of the project-wide "data-limited, not model-limited" (working) hypothesis.
3. **Honest-negative-friendly.** An **all-degenerate** outcome is a fully valid, informative result: it quantifies the measurement gap for a real, well-characterized mammalian neuron. There is no incentive to manufacture a positive.
4. **Cheap + leakage-safe.** Reuses the already-built, independently-reviewed NI02/03/04 identifiability + OED machinery (`dprime()`, `vc_slow_relaxation`, `_dprime_counts`, the preserve-uncertainty equivalent-set discipline); CPU-only; the single-compartment model is far cheaper than M2's full-morphology (~108 s/sweep).
5. **Drops the weak E1 claim entirely** — the identifiability verdict does not depend on beating LIF.

## 3. Remaining uncertainties (must be resolved before any E2 run)
1. **Noise-floor bug (BLOCKER for validity).** The prereg's E2 uses `BIO_COUNT_CV = 0.014` (a spike-*count* CV) as the noise floor for a *timing* d′ search. This is wrong and would inflate every timing d′ → spuriously declare conductances **identifiable**. **Fix: use the measured FIT-split TIMING σ (≈28 ms from the Core-2 repeats) as the floor.** This likely shifts the verdict toward *more* degenerate conductances (the honest direction).
2. **"Mostly-foregone" risk.** EXP-NI03 already established that conductance voltage-clamp (d′≈199) resolves what current-clamp cannot. E2 must demonstrate it adds a **per-conductance, per-cell** resolution not already implied by NI03 — otherwise it re-derives a known conclusion in a new wrapper. Pre-commit what counts as a non-trivial E2 result.
3. **Single-cell scope.** With the cross-cell axis data-blocked, the identifiability verdict is specific to the one cell (486239338) and its conductance set; it does not generalize across cell types without more verified all-active cells.
4. **Calibration overstatement.** "Split-conformal" overstates the guarantee under protocol-class distribution shift → relabel as **empirical coverage**; the per-conductance verdict + resolving-measurement map (not the coverage number) is the actual deliverable.

## 4. Required data
- **To RESOLVE the degenerate conductances E2 identifies:** **conductance voltage-clamp recordings** (the NI03 d′≈199 measurement) — **not present in the open Allen current-clamp data; owner-gated new data.** This is the mammalian analogue of the worm's owner-gated measurement bottleneck and reinforces the project-wide data-limited finding.
- **To generalize across cell types:** additional verified all-active models/cells beyond the 3 V1 Cux2 cells (data-blocked on the open Allen all-active set).

## 5. Recommendation
Hold M3 paused. If/when the owner wants the mammalian single-neuron leg to continue, authorize a **bounded E2-only** run after the noise-floor fix and the pre-committed non-triviality check (§3.1–3.2). Otherwise, record **M2-ceiling + M3 prereg + prereg review + this recommendation** as the honest closure of the mammalian single-neuron leg, whose delivered value is the **cross-species confirmation that the binding constraint is a measurement (conductance VC), not model complexity.** Either way, the decisive evidence lives behind the same owner-gated measurement wall as the flagship worm track.
