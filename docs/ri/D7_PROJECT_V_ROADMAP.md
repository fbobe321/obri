# D7 — Revised Project V Research Roadmap (PRD v1.0 · D7, capstone)

**Date:** 2026-11-22 · **Author:** OBRI Strategy & Synthesis agent ·
**Governing PRD:** `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` (D7 — the revised research roadmap).
**Status:** synthesis deliverable draft. **DO NOT COMMIT** (director commits). **No experiments run, no data downloaded, no outreach drafted-to-send, no re-runs.** This document operationalizes **already-reviewed evidence** into prioritized, falsifiable next steps. It fabricates nothing and re-runs nothing.

**Inputs (every milestone grounded in these; cited inline):**
`docs/ri/D9_DIRECTOR_EXECUTIVE_REPORT.md` (the 8 answers + the data-limited conclusion + scorecard),
`docs/ri/D4_REQUIREMENTS_MATRIX.md` (15 mechanisms → 4 SUPPORTED / 11 UNKNOWN = measurement-blocked; the top-3 unblock-leverage measurements),
`docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md` (6 layers; stack at M2 reaching contested M3/M5),
`docs/ri/D6_MAMMALIAN_VALIDATION.md` (species-general data-block; EXP-MAMM-NEURON01 ready+gated; EXP-SYNPHYS01 done),
`docs/ri/D3_PRIOR_ART_AUDIT.md` (dispositions), `docs/ri/CELEGANS_ATLAS.md`,
`experiments/EXP-SNSR/EXP-SNSR-01_RESULT.md` + `EXP-SNSR-02_RESULT.md`.

---

## 0. The one sentence this roadmap exists to operationalize

**The mission is data-limited, not model-limited** (D9 §8.1; earned by the CELEGANS03-H5 "models-too-simple" refutation and the SNSR-02 β=0 beyond-first-hop negative). Of 15 reconstruction-required mechanisms, **4 are measured only at the structural/identity/demonstration level and 11 are UNKNOWN — every one of the 11 blocked by a missing *measurement*, not a missing model, and zero mechanisms are established SUFFICIENT for function** (D4 §2). Therefore:

- **Tier A (autonomous, open data) is necessarily modest** — it can test the reconstruction *methodology* and localize what is/isn't known, but it **cannot resolve the primary mission's binding uncertainty** (anatomy under-predicts function), because that uncertainty is a measurement gap and SNSR-02 already showed a richer model does not close it.
- **Tier B (owner-gated measurement acquisition) is where decisive progress lives** — and OBRI **cannot** execute it autonomously (no wet-lab, no private-data purchase, no outreach without approval).
- **Prediction ≠ reconstruction** is held in every milestone: a held-out win (even SNSR-01) is evidence about *one layer under one measurement model*, never a reconstructed circuit.

Prioritization below is by **scientific value × feasibility**, **not** by calendar date. Each milestone carries the PRD-required fields: *hypothesis · relevant prior art (with citation) · biological data requirements · existing reusable resources · proposed experiment · success+failure criteria · estimated compute · scientific risks · next decision gate.*

---

## TIER A — Executable autonomously NOW on open data (bounded, methodology-level)

> **Honest scope banner for all of Tier A:** these test the reconstruction **methodology / localization**, not a doomed open-data reconstruction of the primary mission. Each is gated **design → prior-art → review → run**; none may run without the director/owner clearing its gate. The best possible Tier-A outcome is *better scientific decisions and honest localization* — which is exactly the PRD acceptance criterion (D9 bottom line) — **not** closing the anatomy-function gap.

### A1 — EXP-MAMM-NEURON01: single-neuron reconstruction-methodology transfer (mammalian) — **TIER-A TOP**

- **Hypothesis.** OBRI's reconstruction methodology (conductance-based L2 fit + explicit L6 observation model + the EXP-NI02/03/04 identifiability / preserve-uncertainty discipline + the held-out ladder) recovers a **mammalian single neuron's measured voltage/spiking response to held-out current-injection protocols** better than a simpler baseline **AND** honestly flags which conductances are *unidentifiable* from the standard somatic current-clamp protocol — i.e. the method transfers at the **interface/identifiability** level even though mammalian L2 biology (spiking, active conductances) differs from the worm's graded default (D6 §4.1, §3).
- **Relevant prior art (citation).** Allen Cell Types ephys+morphology, Gouwens et al. 2019 *Nat Neurosci* **10.1038/s41593-019-0417-0**; Allen biophysical models (perisomatic/all-active) as the published baseline; patch-seq Gouwens 2020 *Cell* **10.1016/j.cell.2020.09.057** / Scala 2020 *Nature* **10.1038/s41586-020-2907-3**. **Duplication caveat:** Allen *already ships fitted biophysical models*, so a naive fit duplicates them — hence the gate is **REPRODUCE-FIRST / MODIFY** (D6 §4.1). The complementary small-circuit leg is **already done + reviewed** (EXP-SYNPHYS01, Allen SynPhys / Campagnola 2022 *Science* **10.1126/science.abj5861**; D6 §2.3).
- **Biological data requirements.** Allen Cell Types somatic whole-cell current-clamp sweeps + reconstructed morphology (D6 row 4), matched Allen biophysical model (row 5); optional patch-seq subset (row 6) for a transcriptomic cell-type split. **All open, Allen ToU, AllenSDK route verified this pass; M1 reached** (D6 §2.2).
- **Existing reusable resources.** AllenSDK (`CellTypesCache`, `biophysical_models`) + **NEURON**; EXP-NI02/03/04 identifiability framework (`docs/MEASUREMENT_REQUIREMENTS.md`) reused wholesale as the hidden-conductance d′ machinery.
- **Proposed experiment.** Fit the conductance-based single-neuron model via the Allen scaffold; **hold out entire current-injection protocol classes** (fit on steps → predict on ramp/noise) **and** leave out cells within a cell type (not just trials); report held-out voltage-trace error + spike-timing/feature error; run the NI02/03 identifiability analysis to return calibrated uncertainty on hidden conductances.
- **Success / failure criteria.** **Success:** held-out prediction beats a passive/linear and a reduced-LIF baseline **AND** identifiability returns *calibrated* uncertainty on hidden conductances. **Failure (preserved, equally valuable):** method matches Allen's shipped model but adds nothing on held-out protocols (no transfer beyond reproduction); **or** it produces a tight-but-wrong fit hiding an unidentified active-dendritic/spiking conductance (the confidently-wrong SYNSNN03 failure mode) → a **documented species-specific break of the method**, the honest negative RI-7 wants.
- **Estimated compute.** **CPU-tractable; no GPU, no bulk download.** AllenSDK + NEURON; per-cell SQLite/NWB sweeps small; Allen SynPhys small DB = 176 MB (already verified).
- **Scientific risks.** (i) Reproduction-only outcome (adds nothing beyond Allen) — mitigated by pre-committing the held-out-generalization + identifiability angle as the novel contribution. (ii) Dendritic integration is **mostly data-blocked** from somatic patch (D6 §2.1) — scope to somatic, flag dendritic as out-of-reach. (iii) Methodology-transfer ≠ biology-transfer ≠ human-brain generalization (D6 §0): single mouse/human-slice units only.
- **Next decision gate.** **REPRODUCE-FIRST / MODIFY** (prior-art, mandatory, PRD §5): reproduce the Allen biophysical model first, then test the uncharted identifiability/generalization question → independent review → **owner-gated to launch** (design-only here).

> **Why A1 is the Tier-A top:** it is the only Tier-A milestone with a *verified-ready* dataset (M1 reached this pass), a *resolved* prior-art gate, a *decisive* outcome in both directions (clean transfer **or** a documented species-specific break), a validated companion leg (SYNPHYS01), and CPU-only cost. It does not touch the primary mission's binding uncertainty — nothing autonomous does — but it is the highest *feasibility × decisiveness* autonomous experiment available.

### A2 — Flavell D#4b: geometry-matched-surrogate-null individual neural→behavior prediction (worm, redesign)

- **Hypothesis.** In freely-moving *C. elegans* (DANDI 000776), an individual's neural measurements predict its held-out behavior **individual-specifically** — tested against a **geometry-matched shared-map surrogate null**, not against 0 — closing the design flaw that sank EXP-INDIV-FUNC.
- **Relevant prior art (citation).** Atanas/Flavell 2023 *Cell* **10.1016/j.cell.2023.07.035** (DANDI 000776; CePNEM behavior encoding). No method duplication — independent reanalysis (D3 INDIV-FUNC row).
- **Biological data requirements.** DANDI 000776 — NeuroPAL identity + simultaneous behavior, **streamable <1 GB** (D9 §4). **Known limit: N=38, observational, minutes-scale** — underpowered and geometry-confounded.
- **Existing reusable resources.** The EXP-INDIV-FUNC leakage harness (4/4 fixtures pass) and its **null-fixture "neural-geometry floor"** diagnostic — both reused directly; `cect` `Randi_2023`/NeuroPAL readers for identity alignment.
- **Proposed experiment.** Replace the "Δ_mismatch vs 0" endpoint with **Δ_mismatch vs a geometry-matched shared-map surrogate null** (a worm's own decoder matches its own stable neural geometry even under a shared map — the floor that produced the spurious Δ=0.061 CI-excl-0); re-estimate realized MDE; **re-power first**.
- **Success / failure criteria.** **Success:** Δ_mismatch CI-separated from the *geometry-matched surrogate* (not from 0), at adequate power. **Failure (valid, expected-possible):** remains underpowered at N=38 (realized MDE > the 0.05 bar) → **a legitimate "feasibility NO-GO on open data" outcome**, explicitly a valid result, motivating a higher-N / multi-session dataset request (owner-gated).
- **Estimated compute.** CPU-only; small streamed dataset; comparable to the original INDIV-FUNC run.
- **Scientific risks.** (i) High prior probability it **remains underpowered** even after redesign (N=38 is the hard ceiling of the open data) — this is why A2 ranks below A1 on feasibility×decisiveness, though it sits closer to the primary mission. (ii) Individual FUNCTION vs individual GEOMETRY may not be cleanly separable with minutes-scale observational data regardless of null choice.
- **Next decision gate.** design amendment (geometry-matched surrogate null) → re-power estimate → review → run; if underpowered, escalate the higher-N worm-dataset need to the owner (Tier B-adjacent).

### A3 — Apply the hop-stratified held-out framework to a second organism/dataset

- **Hypothesis.** The SNSR-02 **hop-stratified held-out-identity** framework (first-hop vs ≥2-hop localization, fan-out-preserving deep-scramble null, conformal per-stratum uncertainty) generalizes as a *diagnostic*: it will localize where structure→function prediction lives (first-hop vs polysynaptic) in a **second** connectome+function dataset, testing whether the C. elegans "first-hop-only advantage" is organism-specific or general.
- **Relevant prior art (citation).** OBRI SNSR-01/02 (`EXP-SNSR-01/02_RESULT.md`): aggregate +0.0225 is first-hop-localized; ≥2-hop Δ=+0.0095 CI incl 0; explicit-2-hop β selected 0.0. Field anchors: Randi 2023 **10.1038/s41586-023-06683-4**; Creamer–Leifer–Pillow LDS (**bioRxiv 10.1101/2024.09.22.614271, PREPRINT — not peer-reviewed**, cite as such) reproduced as the strongest published baseline (`CREAMER_LDS_REPRO.md`). **The hop-stratified held-out-identity test is confirmed novel — no published work, including Creamer, runs it** (D3 novelty #1).
- **Biological data requirements.** A second dataset pairing a connectome with identified single-neuron-resolved functional responses. **Honest gap:** no *verified open* second dataset of the SNSR-01 class is in hand — candidate routes (MICrONS 2P function DANDI 000402 + EM structure; a second worm prep) are either EM-predicted-weight (not measured, D6 rows 2–3) or token-gated (CAVE). **This milestone may be data-blocked on entry** and is listed as a *framework-reuse* opportunity to be confirmed, not a ready run.
- **Existing reusable resources.** The frozen SNSR-02 hop-stratification + deep-scramble-null + conformal code; `cect` readers.
- **Proposed experiment.** Port the hop-stratified ladder to the second dataset's identity-keyed structure↔function matrices; run the same first/deep stratification and fan-out null.
- **Success / failure criteria.** **Success:** the framework runs and returns an interpretable first-vs-deep localization on a second organism (generalizes as a diagnostic). **Failure:** no qualifying open dataset exists → confirms the data-block is organism-general (itself informative, mirrors D6's species-general finding); or the second dataset's weight is EM-predicted and cannot test *measured* structure→function (expected).
- **Estimated compute.** CPU-only if a qualifying dataset exists; otherwise a dataset-verification pass only.
- **Scientific risks.** Most likely resolves to "no qualifying open second dataset" — in which case it converts into evidence for Tier B, not a Tier-A result. Do **not** over-invest.
- **Next decision gate.** dataset-verification first (is there a measured-weight second organism on open data?) → if yes, design→review→run; if no, fold into the Tier-B measurement case.

**Tier-A honest ceiling.** Even executed perfectly, Tier A yields: a methodology-transfer verdict (A1), a localization/power verdict on individual worm behavior prediction (A2), and a generalization-diagnostic or a data-block confirmation (A3). **None closes the anatomy-function gap** — SNSR-02 already settled that a richer model on current open data does not. Tier A's value is decision-quality and honest localization, per the PRD acceptance criterion.

---

## TIER B — OWNER-GATED measurement acquisition (the binding constraint; where decisive progress lives)

> **Why this whole tier is owner-gated and non-autonomous (stated once, applies to all of B):** OBRI has **no wet-lab, cannot purchase private data, and cannot send outreach/collaboration messages without owner approval** (PRD §constraints; D5 §6; D9 §8.2). Every candidate source/collaboration below is **flagged, not contacted** — nothing is drafted-to-send. These are the three measurements D4 §3 ranked by downstream-unblock leverage; acquiring any one is the mission's rate-limiting step and the only path that attacks the **primary** uncertainty rather than internal-identifiability breadth.

### B1 — Co-registered MEASURED synaptic + extrasynaptic connection strengths (release × receptor), cross-registered to a Randi-style stim→whole-brain-response assay — **TIER-B #1**

- **Hypothesis.** Replacing the *inferred* L3b wireless edge set with a **measured** functional connection-strength map, co-registered to the functional atlas, closes a materially larger share of the anatomy-function gap than anatomy + inferred-extrasynaptic structure — i.e. the gap is attributable to a *measured* wireless/synaptic-weight layer, not an inferred one.
- **Relevant prior art (citation).** Ripoll-Sánchez 2023 *Neuron* **10.1016/j.neuron.2023.09.043** (neuropeptide connectome — edges INFERRED, weights DATA-BLOCKED); Randi 2023 **10.1038/s41586-023-06683-4** (≥53 candidate purely-extrasynaptic pairs via `unc-31` — measured anchor that the wireless layer carries real signal); cross-species measurement anchor Campagnola 2022 *Science* **10.1126/science.abj5861** (Allen SynPhys — the *only* open MEASURED functional-weight source, slice/sampled-pairs, no in-vivo circuit). OBRI convergence: CELEGANS02 inferred-edge linear augmentation **RETIRED** (collapsed to w=0); BWSI-08 release-factor gap; the three CAUSAL-TWIN negatives.
- **Biological data requirements.** *Measured* (not expression-predicted) per-connection synaptic **and** extrasynaptic/neuropeptidergic connection strengths (release × receptor), obtained in — or cross-registered to — the Randi-style single-neuron-stimulation + whole-brain-response assay, in the same preparation. **No open dataset pairs them** (D4 row 9; D5 §6).
- **Existing reusable resources.** The reconstruction stack is *ready to consume* this measurement the moment it exists: D5 L3b is a first-class swappable layer (inferred-edges ↔ measured-edges variant); `cect`/c302 scaffold; the SNSR hop-stratified held-out harness to test it; Allen SynPhys as the measurement-*specification* template (SYNPHYS01: proxies predict who-connects AUC 0.709 but not how-strong).
- **Candidate sources / collaborations (ALL owner-gated — flag only, nothing to send).** Leifer/Randi (worm stim→whole-brain functional-atlas co-registration); Deng/Boyden (release-resolved / molecular-tools alignment noted in D9 §8.2); Allen (cross-species measured-weight anchor). **OBRI drafts no message to any of these.**
- **What it unblocks (cite D4 row-counts).** **Directly unblocks 4 rows** — #2 chemical synapse functional weight, #8 neurotransmitter/release dynamics, #9 neuropeptide edge weights, #7 receptor functional consequence — **and de-risks 2** (#1 anatomy: supplies the measured structure→function target; #6 ion-channel conductance: a measured functional-weight target) (D4 §3 #1).
- **Success / failure criteria (for the eventual, owner-authorized experiment).** **Success:** structure + *measured* wireless/synaptic weights beats stimulus-only **and** the inferred-edge variant on held-out ≥2-hop responses (a genuine M3/M5 test the open data cannot support). **Failure:** even *measured* weights do not extend beyond first-hop → would push the gap onto L2 biophysics / state (#10) or L4 plasticity (#12).
- **Estimated compute.** Negligible on OBRI's side (the model stack is CPU-tractable); **the cost is entirely acquisition**, which is owner-side/experimental, not compute.
- **Scientific risks.** (i) Acquisition is the deepest external dependency — no autonomous fallback. (ii) Even measured edges might not suffice (the gap could be dominated by state/plasticity) — but this is the single measurement three independent OBRI lines converge on, so it is the highest-expected-value owner ask. (iii) Honest refinement (D4 §4): on *raw row-count* alone, B2 (voltage/conductance) is a near-tie; B1 wins decisively only when weighted by **proximity to the primary mission's binding uncertainty** — state the justification as *mission-leverage-weighted*, not raw-row-count.
- **Next decision gate.** **OWNER DECISION (the mission's rate-limiting fork):** authorize owner-side pursuit of this acquisition/collaboration — or not. Until authorized, OBRI stays capped at Tier-A methodology work. This is the single decision put in front of the owner (§ below).

### B2 — Cell-type-resolved MEASURED membrane-voltage / conductance recordings (voltage, not calcium) in identified neurons

- **Hypothesis.** Voltage-clamp/voltage-imaging in identified neuron classes resolves the L2 biophysical hidden states that calcium at ~1.7 s cannot, and calibrates the L6 Vm→Ca→fluorescence forward model so the dominant open modality (calcium) becomes interpretable at all.
- **Relevant prior art (citation).** EXP-NI02/03/04 (`docs/MEASUREMENT_REQUIREMENTS.md`): a hidden slow-Na inactivation state is **CC-unidentifiable (d′≈2)** but **VC-resolvable (d′≈199, ≈68–190× contrast)**; τ_Ca trades off with g_SK but is recoverable non-destructively by Ca imaging. Cross-species scaffold: Allen Cell Types CC sweeps (Gouwens 2019 **10.1038/s41593-019-0417-0**).
- **Biological data requirements.** Cell-type-resolved membrane-voltage / conductance recordings (voltage-clamp where a hidden state demands it, per NI03) for identified worm neuron classes — **invasive, no non-destructive analog for membrane-electrical hidden states (NI02); not open** (D4 rows 3/4/5/6; D5 L2).
- **Existing reusable resources.** c302 conductance-based NeuroML scaffold; the EXP-NI01/02 LIF-vs-AdEx-vs-HH distinguishability framework as the template for which variant a measurement can resolve; the L6 forward-model module.
- **What it unblocks (cite D4 row-counts).** **The entire L2 block — 4 rows:** #4 graded membrane potentials, #5 action potentials, #6 ion-channel conductances, #3 gap-junction conductances; plus **calibrates L6** (makes the calcium→voltage inverse well-posed enough to use) (D4 §3 #2).
- **Candidate sources / collaborations (owner-gated — flag only).** Worm electrophysiology labs; voltage-imaging groups — **owner-gated; no message drafted.**
- **Success / failure criteria.** **Success:** measured conductances collapse the NI02/03 identifiability sets and a validated L6 forward model lets calcium data be interpreted as voltage. **Failure:** hidden states remain unidentifiable even under VC (preserve the observationally-equivalent set per the preserve-uncertainty rule).
- **Estimated compute.** OBRI-side negligible; cost is acquisition (invasive ephys), owner/experimental.
- **Scientific risks.** High row-count but **one step removed** from the primary "does structure predict function" question (D4 §3 #2) — unblocks *internal biophysical identifiability*, not the causal-response gap directly. Ranks below B1 on mission-leverage despite comparable raw row-count.
- **Next decision gate.** owner decision on acquisition; lower priority than B1 unless the program's goal is re-weighted toward faithful internal biophysics over causal-response prediction.

### B3 — Same-animal, same-synapse before→after-conditioning functional weights (longitudinal plasticity)

- **Hypothesis.** Memory/learning is stored in persistent synaptic weight change (shown *causally in-silico* by BWSI-01/02/03: ablate learned g → abolish behavior; restore → recover); a same-synapse before→after-conditioning functional-weight recording would test whether this holds in the real worm.
- **Relevant prior art (citation).** BWSI-01/02/03 (`project_obri_bwsi`; in-silico, NECESSARY-under-test): memory lives in silent-persistent weight; causal perturb-and-measure defeats correlated non-causal decoys. The worm analogue of the fly-plasticity wall (Davidson 2023 ENEURO.0275-23; raw data mostly non-public, D3 Fly-plasticity row). SYNSNN04: hidden params diverge after learning if plasticity reads release variance.
- **Biological data requirements.** Same-animal, same-synapse **before→after conditioning** functional-weight recordings. **No open worm dataset of any kind exists** — 001075 is immobilized with no learning covariates; 000776 is observational/minutes-scale (D4 row 12; D5 L4).
- **Existing reusable resources.** The D5 L4 parameterized plasticity-rule module (off by default, ready to be enabled + scored); the CHKPT01–05 / BWSI in-silico checkpoint schema as the specification the data would validate.
- **What it unblocks (cite D4 row-counts).** **2 rows directly** — #12 long-term plasticity, #13 homeostatic regulation — **plus 2 partial** (#10 neuromodulatory state, #14 metabolic state) (D4 §3 #3).
- **Candidate sources / collaborations (owner-gated — flag only).** Longitudinal worm learning/ephys groups — **owner-gated; no message drafted.**
- **Success / failure criteria.** **Success:** measured before→after weight change matches the in-silico persistent-weight necessity prediction (validates "where memory lives" for the worm). **Failure:** the in-silico decomposition does not hold biologically → a decisive correction.
- **Estimated compute.** OBRI-side negligible; acquisition cost enormous (longitudinal + perturbational + same-synapse).
- **Scientific risks.** Ranks **third** despite being the mission's ultimate target: it is the deepest biological ask, has **no open dataset of any kind**, and the in-silico necessity is *already specified* — so marginal row-unblock per unit of (enormous) acquisition cost is lowest of the three (D4 §3 #3).
- **Next decision gate.** owner decision; sequenced after B1 (and B2) unless a longitudinal-learning collaboration is independently available.

---

## TIER C — Standing capability (persistent, low-cost, always-on)

> These are not experiments; they are **capabilities to keep live** regardless of Tier-A/B sequencing. Each caught a real error this session and must not be stood down.

### C1 — Keep the prior-art gate + provenance-backed evidence registry (D8) live
- **Why.** The gate **caught a real duplication before compute was spent** (SNSR-02 vs the Creamer LDS) **and** a director data-integrity error (the V3 Allen status-vs-result contradiction, D3 data-integrity flag) this session (D9 §8.7). The evidence registry (provenance-backed; `DATASET_REGISTRY.json` + the per-result `RESULT.md`/`REVIEW.md` trees) is the source of truth; GraphRAG/synthesis is a *traceable layer over* evidence, never a replacement.
- **Standing rule.** Every consequential experiment clears the prior-art gate (REPRODUCE-FIRST where a published baseline exists) before freeze; every result carries `[MEASURED]`/`[IN-SILICO]`/`[INFERRED]` + `[verified-PR]`/`[verified-PP]` tags and a verified persistent ID.
- **Compute.** Negligible (synthesis/verification only). **Gate:** standing; no owner action needed.

### C2 — Preserve all negatives and review history (do not rewrite to fit the roadmap)
- **Why.** OBRI's disciplined negatives (CELEGANS01/02/03-H5, SNSR-02 beyond-first-hop, INDIV-FUNC under-power, the SNN fidelity-vs-utility split) are the internal controls that justified every pivot and repeatedly overturned OBRI's own preliminary positives (SNN-INTERACT n=8→n=16; B2B4 selection-artifact). **Negatives are findings.** Retire only tested-model dead-ends (CELEGANS02 expression-predicted linear augmentation), with the finding preserved (D3).
- **Compute.** Negligible. **Gate:** standing.

### C3 — Mammalian validation as a persistent small track (RI-7)
- **Why.** The mammalian track already has **one validated methodology-transfer leg** (EXP-SYNPHYS01, D6 §2.3) and a ready complementary leg (A1 / EXP-MAMM-NEURON01). Keeping it small and persistent de-risks the Tier-B #1 measurement by confirming the data-block is **species-general, not a worm artifact** (D6 §4.2) — which *strengthens* the owner ask.
- **Compute.** CPU-only, intermittent. **Gate:** A1's gate when a leg is run; otherwise dormant-but-live.

---

## What we are NOT doing, and why (explicit anti-scope)

1. **NOT chasing richer models on open data for the beyond-first-hop question.** SNSR-02 settled it: deep Δ=+0.0095 (CI incl 0), explicit-2-hop β selected 0.0, and CELEGANS03-H5 refuted "models-too-simple." A richer model cannot extract intervention information absent from the static wiring (D4 §2). Spending compute here is settled-negative territory.
2. **NOT building a virtual worm / embodied simulator.** It would duplicate mature, permissively-licensed tools — **INTEGRATE OpenWorm / c302 / cect / BAAIWorm (Zhao 2024 10.1038/s43588-024-00738-w) / Sibernetic**, build nothing (D3 duplication risk #3; D5 L5).
3. **NOT over-investing in widening SNSR-01 on open data.** Keep it as the bounded first-hop positive (+0.0225, CI [0.005,0.041], n=29); do not inflate it — it is explicitly **not** "the connectome predicts interventions" (D9 §8.3).
4. **NOT re-running closed negatives/controls.** CELEGANS01/02/03-H5, SNN-INTERACT, CL-B2B4, BIOREC-DESIGN are INTEGRATE/closed — their value is as controls, not as re-runnable experiments (D3).
5. **NOT drafting or sending any outreach/collaboration message.** All Tier-B sources (Leifer/Randi, Deng/Boyden, Allen) are **flagged, owner-gated**; OBRI contacts no one autonomously (PRD §constraints).
6. **NOT claiming reconstruction from prediction, or human-brain generalization from mammalian single-neuron tests.** Prediction ≠ reconstruction (held in every milestone); the mammalian track is single mouse/human-slice units, explicitly not a human-brain claim (D6 §0).

---

## Roadmap at a glance (priority = scientific value × feasibility, NOT date)

| Tier | Milestone | Mission-leverage | Autonomous? | Cost | Gate |
|---|---|---|---|---|---|
| **A1** | EXP-MAMM-NEURON01 (method transfer, single neuron) | methodology (secondary) | **YES** | CPU-only | REPRODUCE-FIRST → review → owner-launch |
| **A2** | Flavell D#4b (geometry-null individual behavior) | primary-adjacent, underpowered-risk | **YES** | CPU-only | redesign → re-power → review → run |
| **A3** | hop-stratified framework → 2nd organism | diagnostic / data-block probe | YES *if* data exists | CPU-only | dataset-verify first |
| **B1** | **co-registered measured synaptic+extrasynaptic weights** | **PRIMARY (binding)** | **NO — owner-gated** | acquisition | **OWNER DECISION** |
| **B2** | cell-type voltage/conductance recordings | internal biophysics (L2) | NO — owner-gated | acquisition | owner decision |
| **B3** | same-synapse before→after plasticity weights | ultimate target (L4) | NO — owner-gated | acquisition | owner decision |
| **C1** | prior-art gate + evidence registry (D8) | decision-quality | YES | negligible | standing |
| **C2** | preserve negatives + review history | integrity | YES | negligible | standing |
| **C3** | mammalian validation (persistent small track) | de-risks B1 | YES | CPU-only | per-leg |

---

## Provenance / honesty footer

Synthesis only. **No code written, no experiment run, no data downloaded, no outreach drafted-to-send, no git commit (director commits).** Every DOI/PMID/DANDI-id/result-file is carried from the verified inputs (D3/D4/D5/D6/D9, CELEGANS_ATLAS, EXP-SNSR-01/02) and is **not re-verified from primary source in this pass**; input flags are preserved (Creamer LDS = **preprint, not peer-reviewed**, bioRxiv 10.1101/2024.09.22.614271; exact peptide–GPCR pair count **not re-verified**; in-silico BWSI/CHKPT/SYNSNN/NI results are **sufficiency for *modelled* circuits**, not statements about where real memories live; SNN B1/B2 are **engineering-utility** on a separate scorecard). **The mission is data-limited, not model-limited:** Tier A is modest and methodology-level by necessity; the decisive progress is Tier B, which is owner-gated and non-autonomous. Prediction ≠ reconstruction throughout.
