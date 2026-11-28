# EXP-IBL01 — Cross-individual reproducibility of a region-level neural representation, and the SHARED vs INDIVIDUAL-specific decomposition

**Date:** 2026-11-17 · **PRD:** v2.3 Workstream A (IBL Brain-Wide Map) · **Agent:** OBRI Agent (modeling) ·
**Evidence class:** `cross_session_biological_generalization` — a **DECODING / state-estimation** result.
**NOT** causal, **NOT** individual-memory-state preservation, **NOT** synaptic-weight recovery, **NOT** mind-upload.
**Data:** IBL Brain-Wide Map repeated-site insertions (CC-BY-4.0), streamed via ONE-api (public openalyx; documented public credentials, **not** a bypass). **No raw ap.cbin, no video, no bulk download, no large data committed.**
**Artifacts:** `experiments/EXP-IBL01/exp_ibl01.py`, `experiments/EXP-IBL01/result_ibl01.json`, `tests/test_ibl01.py`, `data-manifests/ibl_bwm_repeated_site.yaml`.
**Reproducibility:** deterministic (seed=0); a warm-cache re-run was **bit-identical**. Runtime ~3.5 min.

## The question (directive §3)
Which neural representations are reproducible across biological **individuals / sessions / regions**? And — the
critical distinction — **how much is SHARED cross-animal processing versus INDIVIDUAL-specific neural state?**
A representation that generalizes between animals reflects **shared** processing; it is **not** preservation of one
individual's state. We report (i) the shared/reproducible component and (ii) the individual-specific component (the
transfer gap) as **distinct** quantities and never conflate them.

## Design (bounded, leakage-safe)
- **Data unit.** 8 repeated-site insertions, **one per animal** (same canonical coordinate, different individuals).
  Per session, per region: spike counts of QC units (`clusters.metrics label≥0.5`, `firing_rate≥1 Hz`) in **[0,0.2] s
  post-stimulus**; region labels from the **Allen CCF atlas** (iblatlas Beryl), not from activity.
- **Target.** **Stimulus side (L/R)**, non-zero-contrast trials — externally defined (not confounded by the animal's
  own choice); the IBL BWM standard.
- **(1) Within-session ceiling.** Stratified 5-fold CV ridge decoder → AUC (held-out trials).
- **(2) Pseudo-session NULL (IBL standard).** Re-draw the stimulus-side sequence from the **per-trial block prior**
  (`probabilityLeft`), keep the neural data, decode. Real AUC is tested against this null. We **never split one
  recording into fake sessions** — only the labels are surrogate.
- **(3) Baselines.** Stimulus-only (prior → 0.50), **wheel/movement-only** (confound control),
  population-mean-rate-only (geometry control).
- **(4) Cross-animal repeated-site transfer (leave-ONE-animal-out).** A decoder is built in a **common, anatomically
  anchored feature space**: units binned by **normalized depth within the region** (depth bins are aligned across
  animals because every insertion targets the *same* coordinate on identical Neuropixels geometry; the feature is
  **label-free**). The decoder is trained on the pooled **train animals** and **FROZEN**; the held-out animal is
  decoded with **no refit** and **no held-out labels in the fit**. An animal is never in both train and test.
- **(5) Frozen checkpoint.** The shared-space decoder is serialized, reloaded in a fresh namespace, applied to a
  held-out animal with **no refit** (bit-identical result asserted).
- **(6) SHARED vs INDIVIDUAL decomposition.** `shared = cross_animal_transfer_AUC − 0.5`;
  `individual_specific = within_animal_ceiling_AUC − cross_animal_transfer_AUC` (the transfer gap). Reported separately.

## Headline results

| Region | animals | within-session median AUC | % animals beat pseudo-null | mean-rate / wheel baselines | **cross-animal frozen transfer (mean AUC)** | % held-out beat null | **SHARED** (AUC−0.5) | **INDIVIDUAL gap** (full units) |
|---|---|---|---|---|---|---|---|---|
| **LP** (visual thalamus) | 5 | **0.751** | **100%** | 0.497 / 0.553 | **0.485** | **0%** | **−0.015** | **+0.245** |
| **PO** (post. thalamus) | 3 | **0.662** | **100%** | 0.493 / 0.609 | **0.407** | **0%** | **−0.093** | **+0.297** |
| VISa (cortex) | 6 | 0.630 | 33% | 0.570 / 0.542 | 0.572 | 33% | +0.072 | +0.115 |
| CA1 | 7 | 0.577 | 14% | 0.516 / 0.529 | 0.519 | 14% | +0.019 | +0.066 |
| DG | 7 | 0.536 | 29% | 0.525 / 0.553 | 0.537 | 14% | +0.037 | +0.022 |

Primary pre-registered visual region (best within-session of {VISa, LP}): **LP**. Frozen reload was **bit-exact**
(`live_auc == frozen_auc`) in every region. Pseudo-null mean AUC runs ~0.50–0.61 (block-structure autocorrelation
inflates it) — which is exactly why the pseudo-session null, not a naive 0.5, is the correct significance floor.

## Interpretation — the critical distinction (reported SEPARATELY)

1. **Within-session, the representation is strongly REAL.** In visual thalamus (LP) stimulus side decodes at median
   AUC 0.751 with **100% of animals** beating their own pseudo-session null; mean-rate (0.50) and wheel-only (0.55)
   baselines are near chance, so this is genuine population **geometry**, not a movement confound or a rate offset.

2. **The EFFECT reproduces across INDIVIDUALS** — every LP and PO animal independently shows significant decoding.
   In the IBL reproducible-ephys sense, the representation is **reproducibly present** across animals at this
   coordinate. This is the **shared** fact: *this region encodes stimulus side* generalizes across individuals.

3. **But a FROZEN shared decoder does NOT transfer.** Cross-animal transfer in the common depth-anchored space is at
   or **below** chance (LP 0.485, PO 0.407; 0% of held-out animals beat null). The shared/reproducible component is
   ≈0 (even slightly negative — the depth→coding polarity is **not preserved** across animals).

4. **The individual-specific component DOMINATES the readout.** The within-animal ceiling exceeds cross-animal
   transfer by **+0.245 AUC** (LP) / **+0.297** (PO) with full units, and — importantly — the gap **persists at
   matched depth-bin resolution** (+0.105 LP, +0.197 PO). So the failure to transfer is **not merely** because the
   common space is coarse: the depth-organized population geometry is itself **individual-specific** (which neurons,
   with which tuning sign, at which depth) and is not read out by a decoder trained on other animals.

**Dissociation (the headline).** *Cross-animal reproducibility of the effect* ≠ *transferability of a frozen decoder*
≠ *preservation of an individual's state*. The stimulus-side representation is reproducibly **present** across
animals (shared processing), yet its **implementation** is individual-specific, so most of the decodable information
is lost when a shared, animal-agnostic decoder is used. **A decoder that generalized here would reflect shared
processing, not a recoverable individual neural state — and in fact it does not even generalize.**

## Preserved negatives
- **Frozen cross-animal transfer is a NEGATIVE result** in all five regions (≤ null). Reported, not swept away.
- VISa / CA1 / DG show weak within-session decoding in this bounded sample (33% / 14% / 29% beat null). Reported.
- The shared/reproducible transferable component for stimulus side at the repeated site is **essentially zero**.

## Honesty / ceiling
- Evidence ceiling = `cross_session_biological_generalization` (decoding). **Not** causal (no perturbation),
  **not** memory/identity, **not** synaptic weights. Depth-bin features are **not** neurons; a decoder is **not** an
  individual's state; cross-animal reproducibility is **not** preservation of one individual.
- **Same-neuron cross-day identity is DATA-BLOCKED** on IBL BWM (acute insertions; EXP-IBL00) — only cross-ANIMAL
  same-region reproducibility is testable here.
- **Bounds.** N=3–7 animals/region, one bounded window, one depth-binned common space. The negative transfer is
  established *for a frozen depth-anchored readout*; it does not prove no shared representation exists under any
  alignment — but the matched-resolution gap shows substantial individual-specificity regardless.

## Leakage safeguards
Pseudo-session null relabels only (no fake sessions); leave-one-animal-out with asserted disjoint animal IDs;
within-session held-out trials with train-only standardization; common space from anatomy (depth) with a label-free
feature; region labels from the atlas; frozen checkpoint reloaded with no refit. All encoded as real assertions in
`tests/test_ibl01.py` (15/15 passing).

## Sources
- IBL et al., *A brain-wide map of neural activity during complex behaviour*, **Nature** (2025), doi:10.1038/s41586-025-09235-0.
- IBL repeated-site / reproducible-ephys, **eLife** (2024); tag `2022_Q2_IBL_et_al_RepeatedSite`.
- Access + suitability audit: `docs/research/IBL00_ACCESS.md`, `experiments/EXP-IBL00/ibl_access.json`.

---

## Independent-review corrections (director, 2026-11-17; `IBL01_REVIEW.md` [fdc6835]; claims STAND, 0 blocker, no re-run)
Reviewer re-ran 15/15 tests + recomputed every number (matched). Verdicts: within-session positive STANDS (well-controlled; pseudo-null is correct + conservative, means >0.5); cross-animal frozen-transfer negative STANDS; individual-specificity STANDS at matched depth-bin resolution. Qualifications applied:
- **MAJOR#2 — CIs added + PO-power flag (director-computed animal-bootstrap, no re-stream, from committed per-animal AUCs):**
  - **LP (N=5, PRIMARY):** within AUC 0.73 [0.68, 0.76]; cross-animal transfer 0.485 [0.462, 0.51] (no transfer); **individual-specificity gap (matched depth-bin) 0.105 [0.067, 0.14] — CI EXCLUDES 0**, so the gap is statistically supported, not a bare point estimate.
  - **PO (N=3, EXPLORATORY — LOAO trains on only 2 animals):** within 0.705 [0.615, 0.836]; transfer 0.407 [0.367, 0.437]; gap 0.197 [0.111, 0.326]. Treat PO as exploratory; **LP is the primary quantitative claim.**
- **MAJOR#1 — language:** the cross-animal common space is **per-animal RELATIVE within-region depth (min–max normalized), NOT absolute-µm anatomically-anchored**; "anatomically anchored/aligned" is overstated. The matched-resolution gap is still apples-to-apples (within-ceiling and transfer use the held-out animal's *same* depth features; only the weight source differs), so the individual-specificity gap is real — but a shared **absolute-depth (µm) bin-edge** robustness run is a stated FUTURE check before the shared transferable component (~0) is treated as settled under all alignments.
- **MINOR — honesty:** the gap reflects **individual-AND-RECORDING-specificity** (it also absorbs recording/sampling idiosyncrasy — which units were isolated, probe placement, spike-sorting), NOT a pure "individual neural STATE"; corrected throughout. Also: wheel-only baseline is non-trivial for some animals (ZFM-02368 0.690) though within-session still exceeds it; matched within-animal ceiling z-score is fit over all trials (label-free, slight ceiling inflation) — a small effect; true runtime 63.9 s (not "~3.5 min").
