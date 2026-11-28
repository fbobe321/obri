# B1 — Minimum Biological Measurements & Data Specification (WP-A)

**Date:** 2026-11-25 · **Companion to:** `B1_SCIENTIFIC_VERIFICATION.md`, `docs/OBRI_B1_COLLABORATION_PROPOSAL.md`.
**Scope:** what a collaborating lab must actually deliver to (G1) obtain the measurements, (G3) run the held-out twin-falsification, and (G2, secondary) begin to test weight-identifiability. Derived from the verified artifacts; no new science. DO-NOT-SEND — internal spec, not outreach, no recipient.

---

## 1. The minimum measurements to DISTINGUISH the competing models

The decision is a **two-class existence test**: first-hop-only functional **twin** (predicts silencing B leaves C's A-evoked response intact, **f≈0**) vs **connectome-propagation class** (predicts B carries the signal, **\|f\|≈1**). What is minimally required to separate f≈0 from f≈1 (verified against `PROPOSAL_v4.md`, `causal2hop_power.py`, `B1_PERTURBATION_FEASIBILITY.md`):

| # | Measurement | Why minimal (what breaks without it) |
|---|---|---|
| M1 | **Targeted single-neuron silencing of the wired intermediate B** (soma-targeted, 2P single-cell precision) | This is the entire missing axis. The open DANDI:001075 atlas has A-stimulation but **no B-silencing**, so a measured A→C response cannot be decomposed into direct/diffuse vs A→B→C routing. Without M1 there is no contrast. |
| M2 | **Same-animal readout of C's A-evoked response in two conditions (B intact / B silenced)** | `f = ΔC/R` is a **within-animal** contrast; it is what cancels the across-animal idiosyncrasy term. Across-animal comparison does not identify f. |
| M3 | **A-stimulation held fixed across conditions** (2P single-cell on A) | f is defined relative to the *same* A drive; drift in A's drive confounds ΔC. |
| M4 | **Cell identity for A, B, C and B's physical neighbours** (NeuroPAL-style) | The motifs are identity-specific (24 unique A, 22 unique B, 19 unique C). Mis-ID collapses the motif. Neighbour ID is needed for the off-target control. |
| M5 | **Silencing-efficacy readout: B's own GCaMP must drop under opsin light** | Efficacy η directly scales the propagation signal (stress-test §4: η is the binding variable). Without measuring η you cannot interpret f≈0 (true twin vs failed silencing). |
| M6 | **An independent sign cross-check on the silencing direction** | A K⁺/Cl⁻ sign error can **invert every f**; the pilot must confirm hyperpolarization, not depolarization (Mahn 2016 Cl⁻-reversal risk). |
| M7 | **Off-path degree-matched control neuron D silenced** (expect f_D≈0) | Separates pathway-specific ΔC from a generic perturbation artifact. Recomputed f_D≈−0.001 in simulation; the biological control must reproduce f_D≈0. |

**M1–M7 together are the minimum.** M1–M4 deliver the model-separating contrast; M5–M6 are the HARD pre-condition gate; M7 is the identifiability control. To additionally **begin** G2 (weight-identifiability, secondary), the motif set must **over-sample parallel-path motifs where f is bounded away from 1** (partial routing share) and reach **N≈15–20** — but G2 is not decidable from the MVE and is not required to clear the milestone.

---

## 2. Which components are technically hardest for a lab (Task 7)

Ranked by integration risk (hardest first), grounded in the artifacts:

1. **Single-neuron silencing + whole-brain readout as an INTEGRATED rig (M1+M2) — HARDEST.** This exact combination is **not demonstrated in the C. elegans literature**: only single-neuron *stimulation* + whole-brain GCaMP has been shown (Randi 2023). The silencing arm is a genuine integration of two separately-demonstrated capabilities. This is an **engineering-integration** risk, not unsolved biophysics — and it is why §4 makes the efficacy+sign pilot a hard gate.
2. **Verified silencing efficacy η in a graded, non-spiking neuron (M5).** C. elegans neurons are largely graded; a K⁺-selective opsin must produce a *functionally meaningful* reduction in B's output, and η must be *measured*, not assumed. The stress-test shows η≲0.4 is where the MVE loses power.
3. **Single-cell optical isolation in the packed nerve ring (M1 specificity).** B's immediate neighbours sit within microns; 2P light can co-recruit a neighbour's opsin. Mitigations exist (soma-targeting, sparse/cell-specific driver, holographic targeting) but residual off-target silencing produces a spurious f>0. Requires the NeuroPAL neighbour check (M4) to bound it.
4. **Cell-type-specific opsin expression restricted to B (M1 driver).** A sparse driver that makes *only* B opsin-positive in the local neighbourhood collapses the proximity risk — but building/validating such drivers per target B is non-trivial and target-dependent.
5. **Sustained A-stim stability and ≥8 interleaved trials/condition/animal (M3).** Photobleaching, motion, and state drift over a 4-condition interleaved protocol; demanding but within demonstrated practice.
6. **NeuroPAL identity at scale (M4).** Demonstrated and comparatively mature; lowest integration risk of the set.

---

## 3. Fallback designs for partial coverage / imperfect silencing (Task 8)

The design should degrade gracefully. Fallbacks, each tied to a verified failure mode:

- **Imperfect silencing (η<1):** report **η-normalized f** (f/η) using the measured B-GCaMP drop as η; pre-register that the **GO test is on f/η vs f_D**, so a partial-but-real effect still falsifies the twin. Escalate N per the §4 contingency (η∈[0.4,0.5)→N≈15; η<0.4→N≈20 or defer). Do **not** interpret a raw f≈0 as "twin favored" unless η is confirmed high.
- **Partial recording coverage (C not always resolvable):** the pooled endpoint is a **mixed-effects mean over (animal,motif)** with motifs missing-at-random; the design effect already books clustering. Fallback = accept unbalanced panels and **widen the motif pool** (27 PRIMARY ≫ the ~6 needed for G3 power), swapping in any motif that clears meas \|ΔF/F\|≥0.05 and NeuroPAL-resolvable C. A dropped motif costs little because G3 power has large margin (SE 0.073 at N10·M5).
- **Sign ambiguity unresolved by the pilot:** fall back to the **sign-agnostic mean\|f\| endpoint** (already the pre-registered primary estimator) with excitatory-drop / disinhibition strata reported separately; a large mean\|f\| in either stratum falsifies the twin.
- **Off-target silencing suspected (f_D>0):** subtract the measured f_D as the control floor; GO requires the CI on mean\|f\| to **exclude f_D**, not merely exclude 0.
- **G2 unreachable (prior too tight / coverage too low):** cleanly **downgrade to the G3-only milestone** (B1-A), which is self-contained and de-bundled from B1-B per the overnight de-risk report. G2 remains a flagged future add-on, not a failure.

---

## 4. Biological experiment DATA SPECIFICATION (what the lab must deliver)

The deliverable is a structured dataset, not a conclusion. Minimum fields (so OBRI's committed pipeline can run the pre-registered analysis the moment data exist):

**Per experiment (one dataset):**
- Strain / opsin construct ID, opsin class (K⁺-selective WiChR/KCR specified), driver + its expression-specificity validation; GCaMP variant; NeuroPAL line; rig (2P targeting spec, imaging rate).

**Per animal (N≈8–10 for G3 MVE; N≈15–20 if G2 or if efficacy-contingent escalation triggers):**
- Animal ID; NeuroPAL identity map (neuron name ↔ ROI) with confidence; motifs assayed in this animal.

**Per motif × condition × trial (the 4-condition interleaved assay):**
- A, B, C identities (standard C. elegans neuron names, matching the Cook connectome namespace used in `relay_motifs_v4.json`); D (off-path control) identity.
- Condition ∈ {1: stim A / B intact; 2: stim A / B silenced; 3: silence B / no A-stim; 4: sham / no-opsin}.
- Trial-level C response (ΔF/F time series or settled amplitude), ≥8 trials/condition.
- **B's own GCaMP** per condition (for η / efficacy, M5).
- Neighbour-of-B activity per condition (for off-target check, M4).
- Stim parameters (A-stim power/duration; B-silencing light power/duration/wavelength); timestamps for interleaving.

**Derived endpoints the lab should also report (or let OBRI compute):**
- Per-motif R = resp_C(stim A, B intact); R_silenced; ΔC; f = ΔC/R; measured η (B-drop); f_D.
- Per-animal and pooled mean\|f\| with CI; excitatory-drop vs disinhibition strata.

**Format:** per-trial tidy table (CSV/Parquet) keyed by (animal, motif, condition, trial) + a per-animal NeuroPAL identity table + a machine-readable metadata/manifest (strain, constructs, rig, dates). ΔF/F convention and baseline window stated explicitly (the overnight work flags readout-reliability convention as the binding variable — it must be unambiguous). No proprietary-only formats; raw traces retained for re-analysis.

**Pre-registration anchor:** the 27 PRIMARY motifs, the GO/BOUNDED-NEGATIVE rule, and the sign-aware mean\|f\| estimator are **frozen** (`relay_motifs_v4.json`, byte-reproducible) before any measurement — so motif selection cannot be tuned to the result.

---

## 5. One-line sufficiency statement

The **minimum** to decide twin-f≈0 vs propagation-f≈1 is **M1–M7 at N≈8–10 × 5–6 PRIMARY motifs** (G3, >0.99 power, verified) **gated on a measured silencing efficacy η≳0.5**; weight-**identifiability** (G2) is a *separate, harder, prior-dependent* question needing partial-routing-share motifs at N≈15–20 and is explicitly NOT delivered by the MVE.
