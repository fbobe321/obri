# EXP-MAMM-NEURON01 — DESIGN (single-neuron reconstruction-methodology transfer, mammalian)

**Date:** 2026-11-22 · **Author:** OBRI Design & Dataset-Verification agent ·
**Governing PRD:** `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` (RI-7 mammalian generalization).
**Tier/Priority:** D7 **Tier A1 — TIER-A TOP** (methodology-level, secondary to the primary mission).
**Inputs (verified, cited inline):** `docs/ri/D6_MAMMALIAN_VALIDATION.md` (§4.1 defines this experiment;
rows 4–5 data/model), `docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md` (L2/L6 + preserve-uncertainty),
`docs/ri/D7_PROJECT_V_ROADMAP.md` (A1), `docs/MEASUREMENT_REQUIREMENTS.md` (EXP-NI02/03/04 identifiability
d′ machinery), and this experiment's `PRIOR_ART.md` (gate = **REPRODUCE-FIRST / MODIFY**).
**Status:** design + verification document. **DO NOT COMMIT** (director commits). **No NEURON run, no
model fit, no bulk download, no build.** **Owner-gated to launch.**

---

## 0. What this experiment is, and the honesty boundaries it holds

**It is a test of METHOD TRANSFER, not a biology claim and not a reconstruction.** The question is
whether OBRI's reconstruction *methodology* — the conductance-based L2 fitting target, the explicit L6
observation model, the EXP-NI02/03/04 identifiability / preserve-uncertainty discipline, and the held-out
ladder — produces an **honest, calibrated** single-neuron result on **mammalian** data, where the biology
(spiking, active conductances, active dendrites, receptor diversity) differs from the worm's graded
default. Four boundaries (inherited from D5 §0 and D6 §0) are held throughout:

1. **Methodology transfer ≠ biology transfer.** A positive result is evidence the *scaffold + discipline*
   carry to a mammalian spiking neuron — **not** that a worm equation fits a mouse neuron, and **not** a
   universal neuron equation.
2. **Prediction ≠ reconstruction** (D5 §0.1). A held-out voltage/spike win is a statement about **one
   layer (somatic L2) under one observation model (L6)** — not a reconstructed neuron, emphatically not a
   reconstructed brain.
3. **Mammalian relevance ≠ human-brain generalization.** Single mouse (± human-slice) somatic units only;
   no circuit, no in-vivo, no longitudinal, no human. Uploading stays *motivation*, not claim.
4. **`[MEASURED]` vs `[INFERRED]`; preserve uncertainty over hiding it.** Fitted conductances are
   `[INFERRED]`; unidentified conductances are carried as an observationally-equivalent set with
   **calibrated** coverage, never collapsed to one best-fit value.

**Honest prior (stated to be tested, not assumed):** the method is expected to transfer in the
**interface / measurement-specification / identifiability** layers (L2 as a *fitting target*, L6
observation model, the d′ identifiability discipline) but **NOT** in the biology-specific content —
mammalian **spiking** inverts the worm's graded L2 default; **active dendrites** (NMDA/Ca²⁺ spikes,
back-propagation) are a new nonlinearity with no worm analogue and are **mostly data-blocked from somatic
patch**; **receptor/channel diversity** breaks the worm channel-family priors. The experiment's job is to
find **where** the method breaks, cheaply, on open data.

---

## 1. Hypothesis (methodology-level — NOT a biology claim)

**H1 (transfer-of-method).** Applying OBRI's reconstruction methodology to a **single mammalian neuron**
from Allen Cell Types — a conductance-based somatic L2 model fit through an explicit L6 observation model
— **(a)** predicts the cell's **held-out** voltage/spiking response to **unseen current-injection protocol
classes and unseen cells** better than a passive/linear and a reduced-LIF baseline, **and (b)** returns
**calibrated** uncertainty naming which conductances the standard somatic current-clamp protocol **cannot
identify** — i.e. the method's interface/identifiability layer transfers even though the mammalian L2
biology differs from the worm.

**H0 (the honest-prior null, equally valuable).** Either (i) the method **matches the reproduced Allen
model but adds nothing** on held-out protocol classes (no transfer beyond reproduction), or (ii) it
produces a **tight-but-wrong** fit that **hides an unidentified spiking/active-dendritic conductance**
behind one value (the confidently-wrong failure mode) → a **documented species-specific break** of the
method. A **bounded negative is a valid, pre-registered outcome.**

*This hypothesis makes no claim about mammalian biology, conductance degeneracy (settled prior art —
`PRIOR_ART.md` §1B), or human brains. It claims only something about OBRI's method on a unit.*

---

## 2. Model ladder (baseline → single-compartment conductance → Allen all-active REPRODUCE-FIRST reference)

Per the gate (`PRIOR_ART.md`): the Allen shipped model is the reproduce-first reference, **not** a
straw baseline. Rungs (L2 variants swapped behind the fixed L1/L6 interface, D5 §1):

| Rung | Model | Role | Note |
|---|---|---|---|
| **B0** | **Passive / linear** (RC membrane, no spike) | floor baseline | the "does anything beat trivial" bar |
| **B1** | **Reduced LIF / AdEx** | simple-spiking baseline | EXP-NI01 showed LIF-vs-AdEx are CC-distinguishable (d′ 8–18) — a *fair*, not straw, simple baseline |
| **M2 (REPRODUCE-FIRST)** | **Allen all-active model** for the chosen cell (Gouwens 2018 / Nandi 2022, run in NEURON via AllenSDK) | **published reference** | reproduce its shipped behavior first; record model id, AllenSDK + NEURON versions, commit/hash. Do NOT claim the fit as novel. |
| **M3 (the OBRI leg)** | **Single-compartment conductance-based model** fit by OBRI through the explicit **L6** observation model, with the **NI02/03/04 identifiability analysis** attached | **the contribution** | scored on leave-out-protocol-class + leave-out-cell held-out; returns calibrated per-conductance identifiability |

**L6 (observation model) is mandatory and explicit** (D5 rule 4): the comparison passes through a
declared somatic patch-clamp observation model (amplifier/series-resistance, sampling rate, spike-
detection, current-clamp noise floor CV≈0.014 per EXP-NI02) — the mammalian analogue of the worm
Vm→Ca→GCaMP chain. Simulated Vm is never compared to data without L6.

**Scope guard:** **single-compartment / somatic only.** Active-dendritic integration is **out of reach**
from somatic patch (D6 §2.1) and is **explicitly excluded** and flagged, not silently absorbed — any
dendritic conductance that the somatic protocol cannot see is carried as unidentified (preserve-
uncertainty), which is itself a reportable finding.

---

## 3. Data (Allen Cell Types — verified-accessible; NO bulk download now)

- **Resource:** Allen Cell Types Database — somatic whole-cell **current-clamp** sweeps (step / ramp /
  noise protocol classes) + reconstructed morphology (D6 row 4; Gouwens 2019, DOI 10.1038/s41593-019-0417-0),
  with the **matched Allen biophysical model** (D6 row 5; Gouwens 2018 / Nandi 2022) as the reproduce-
  first reference. Optional patch-seq subset (D6 row 6) if a transcriptomic cell-type split is wanted.
- **Access route (verified this pass, 2026-11-22):** Allen Brain Map API `ApiCellTypesSpecimenDetail`
  with `[m__biophys_all_active$gt0]` returned **HTTP 200, 3 rows**, specimen ids **483101699 /
  486239338 / 486262299** (V1, Cux2-CreERT2) — cells that ship all-active models are enumerable **today**.
  AllenSDK `CellTypesCache` (ephys NWB) + `biophysical_models` (model + NEURON) is the documented path.
- **Size / cost:** per-cell NWB current-clamp sweeps are **small** (tens of MB/cell; carried from D6 §5);
  **stream per-cell only — NO bulk download.** CPU-tractable.
- **License:** Allen Institute ToU — open, citation-required.
- **Cell selection (pre-commit before any fetch):** a small set (e.g. 3–8 cells) of a **single
  well-sampled excitatory cell type** that (a) ships an all-active model (enumerated via the verified API
  filter) and (b) has **≥3 distinct current-injection protocol classes** (steps + ramp + noise) so the
  leave-out-protocol-class design is possible. Freeze the cell/sweep manifest **before** fitting.

**Data verdict: VERIFIED-ACCESSIBLE for a bounded CPU run.** (API route live this pass; per-cell NWB
small; model + NEURON route documented. No endpoint beyond the specimen-detail query was exercised — a
single per-cell NWB HEAD/size check is the one remaining verification to do at launch, not now.)

---

## 4. Held-out protocol (leave-out stimulus-protocol classes + leave-out cells; leakage-safe)

Two orthogonal held-out axes — **the design feature that distinguishes this from Allen's within-cell
held-out-noise test** (`PRIOR_ART.md` §2 Q3):

1. **Leave-out-PROTOCOL-CLASS:** fit on one class (e.g. steps), predict a **held-out class** (ramp, then
   noise). Report held-out **voltage-trace error** (e.g. RMSE / explained variance through L6) **and**
   **spike-train/feature error** (spike-count, first-spike latency, ISI, adaptation index; Victor–Purpura
   or van Rossum spike-distance).
2. **Leave-out-CELL (within a cell type):** fit on a subset of cells, predict a **held-out cell's**
   responses — tests whether the *method/cell-type priors* generalize to an unseen individual, not just
   unseen trials of the same cell.

**Leakage discipline (pre-registered, mirrors the SNSR leakage rule):** the held-out protocol class / cell
**never** enters fitting, feature-selection, normalization, hyperparameter choice, or uncertainty
calibration. All per-sweep normalization constants and the identifiability calibration set are computed on
the fit split only. Report a **generalization curve** across held-out classes, not a single aggregate.

**Baselines on the *same* held-out splits:** B0 (passive), B1 (LIF/AdEx), and the reproduced Allen model
(M2). The OBRI leg (M3) must be scored against all three on identical held-out data.

**Uncertainty / identifiability (the second contribution):** run the EXP-NI02/03/04 d′ machinery on the
mammalian cell — for each conductance, report whether the standard somatic CC protocol **can resolve it**
(d′ vs the biological noise floor) and carry unidentified conductances as an **observationally-equivalent
set with calibrated coverage** (e.g. split-conformal / coverage-validated interval over the held-out
responses the degenerate set produces), naming which measurement (e.g. voltage clamp) **would** resolve it.
**Degeneracy is cited as prior art** (Prinz 2004 / Achard & De Schutter 2006 / Marder & Taylor 2011 /
Nandi-2022 HOF), **never claimed as a discovery.**

---

## 5. Success + failure criteria (a bounded-negative is valid)

**SUCCESS (both required):**
- **(S1) Beats the simple baselines on held-out** voltage/spike prediction: the OBRI conductance leg (M3)
  improves on B0 (passive) **and** B1 (LIF/AdEx) on **leave-out-protocol-class and leave-out-cell** splits,
  CI-separated, and is **competitive with the reproduced Allen model (M2)** (the method adds value beyond
  trivial, and is honestly positioned against the published reference — not beating a straw baseline).
- **(S2) Returns CALIBRATED uncertainty on unidentifiable conductances:** the identifiability analysis
  produces **coverage-validated** intervals (nominal vs empirical coverage within tolerance on held-out
  data) and a per-conductance resolvable/unresolvable verdict — i.e. preserve-uncertainty works on
  mammalian cells, not just worm/in-silico.

**FAILURE (preserved, equally valuable — pre-registered):**
- **(F1) Reproduction-only:** matches the Allen model but adds nothing on held-out protocol classes → *no
  transfer beyond reproduction* (an honest ceiling result).
- **(F2) Confidently-wrong:** a tight somatic fit that **hides an unidentified spiking/active-dendritic
  conductance** behind a single value (uncertainty mis-calibrated — empirical coverage ≪ nominal) → a
  **documented species-specific break** of the method, the honest negative RI-7 wants.
- **(F3) Baseline-tie:** B1 (LIF/AdEx) is not beaten on held-out → the conductance machinery earns nothing
  on this cell type under this protocol (bounded, reportable).

All outcomes are written up; **negatives are findings** (D7 C2). No result is reframed to look positive.

---

## 6. Compute (CPU-only NEURON / AllenSDK)

- **CPU-tractable; no GPU; no bulk download.** AllenSDK (`CellTypesCache`, `biophysical_models`) + **NEURON**
  (single-compartment / perisomatic simulation; per-cell sweeps small). Genetic-algorithm / multi-objective
  fitting (as Allen uses) is the heaviest step — **bound it**: few cells, capped generations/population,
  single cell type. The identifiability d′ analysis reuses the EXP-NI02/03/04 code wholesale (cheap).
- **No new infrastructure, no environment change required** for the design/verification stage. (At launch,
  confirm the NEURON + AllenSDK versions and pin them in the M2 reproduction record.)

---

## 7. The 9 PRD roadmap fields (D7 schema)

1. **Hypothesis.** §1 — method transfers at the interface/identifiability level (held-out beats simple
   baselines + calibrated unidentifiable-conductance uncertainty), despite mammalian spiking/active L2
   biology differing from the worm. Methodology-level, not a biology claim.
2. **Relevant prior art (with citation).** Allen ephys/morph **Gouwens 2019** (Nat Neurosci,
   10.1038/s41593-019-0417-0, peer-reviewed); Allen biophysical models **Gouwens 2018** (Nat Commun,
   10.1038/s41467-017-02718-3) + **Nandi 2022** (Cell Reports, 10.1016/j.celrep.2022.111176) = the
   reproduce-first reference and the closest prior art (9,200 all-active models, HOF ensemble, partial
   held-out-noise, degeneracy acknowledged, **no calibrated identifiability**); degeneracy settled by
   **Prinz 2004** (10.1038/nn1352), **Achard & De Schutter 2006** (10.1371/journal.pcbi.0020094),
   **Marder & Taylor 2011** (10.1038/nn.2735). **Companion leg already done:** EXP-SYNPHYS01 (Allen
   SynPhys, Campagnola 2022, 10.1126/science.abj5861). Full verification in `PRIOR_ART.md`.
3. **Biological data requirements.** Allen Cell Types somatic CC sweeps (≥3 protocol classes) + morphology
   + matched all-active model, for a small set of one excitatory cell type. **Open, Allen ToU, route
   verified this pass (§3).** No dendritic-patch / uncaging data (that endpoint is data-blocked, excluded).
4. **Existing reusable resources.** AllenSDK (`CellTypesCache`, `biophysical_models`) + NEURON; the
   **EXP-NI02/03/04 identifiability d′ machinery** (`docs/MEASUREMENT_REQUIREMENTS.md`) reused wholesale;
   the D5 L2/L6 interface contracts; SNSR leakage-harness discipline as the template.
5. **Proposed experiment.** §2–§4: reproduce the Allen all-active model (M2); fit the OBRI conductance leg
   (M3) through an explicit L6 observation model; score on **leave-out-protocol-class + leave-out-cell**
   held-out vs B0/B1/M2; run the NI02/03 identifiability analysis for calibrated per-conductance
   uncertainty. **Somatic only; dendritic flagged out-of-reach.**
6. **Success / failure criteria.** §5: success = beat B0+B1 and be competitive with M2 on held-out **AND**
   calibrated unidentifiable-conductance uncertainty; failure (valid) = reproduction-only / confidently-
   wrong / baseline-tie — a bounded negative is pre-registered as a legitimate outcome.
7. **Estimated compute.** §6: CPU-only NEURON + AllenSDK; per-cell streaming; bounded GA; no GPU, no bulk
   download.
8. **Scientific risks.** §8 below.
9. **Next decision gate.** §9 below.

---

## 8. Scientific risks (ranked)

- **R1 — Reproduction-only / interpretability (the single biggest risk).** The outcome collapses to
  "reproduces Allen, adds nothing," OR the two contributions blur so the result is not cleanly
  interpretable as *method transfer*. **Mitigation:** pre-commit the **two** novel endpoints
  (leave-out-protocol-class/cell generalization curve **and** calibrated identifiability) as the *only*
  claims; make M2 (reproduced Allen model) the explicit reference so the held-out comparison is honest,
  not a straw-baseline win; freeze the cell/sweep/split manifest before fitting. (See §10.)
- **R2 — Confidently-wrong uncertainty (F2).** A tight somatic fit hides an unidentified spiking/active-
  dendritic conductance. **Mitigation:** this is a *pre-registered valid outcome*, not a failure to avoid —
  report mis-calibration (empirical vs nominal coverage) as the finding; keep dendritic conductances
  explicitly in the unidentified set.
- **R3 — Degeneracy over-claim.** Presenting "many conductance sets fit the same voltage" as a result.
  **Mitigation:** cite Prinz/Achard/Marder-Taylor/Nandi-HOF as prior; OBRI claims only *calibrated,
  leakage-controlled, protocol-specific* identifiability, not the existence of degeneracy.
- **R4 — Species-overgeneralization.** Reading a single-neuron somatic transfer as evidence about
  circuits / human brains. **Mitigation:** boundaries §0; single mouse/human-slice somatic units only.
- **R5 — Compute blow-up from GA fitting.** **Mitigation:** cap cells/generations/population, one cell
  type, reuse Allen's optimization settings as the bounded reference.

---

## 9. Next decision gate

**REPRODUCE-FIRST / MODIFY** (prior-art gate cleared in `PRIOR_ART.md`): (1) **reproduce** the Allen
all-active model for the chosen cell(s) as the M2 reference (record ids + versions + hash); (2) **modify**
/ pre-register the design to the two non-duplicative endpoints (leave-out-protocol-class/cell
generalization + calibrated identifiability); then **independent design review** → **owner-gated to
launch** (design-only here; no run authorized by this document). A single per-cell NWB HEAD/size check at
launch completes data verification. Keeps C3 (mammalian validation as a persistent small track) live.

---

## 10. Provenance / honesty footer

Design + verification only. **No NEURON run, no model fit, no held-out accuracy computed, no bulk download,
no git commit (director commits).** Primary-source verifications performed **2026-11-22** and recorded in
`PRIOR_ART.md` (Crossref DOI records for Gouwens 2018/2019, Nandi 2022, Prinz 2004, Achard & De Schutter
2006, Marder & Taylor 2011; PMC9793758 full text for the Nandi held-out/HOF/degeneracy findings; Allen
Brain Map API `ApiCellTypesSpecimenDetail` all-active filter → 200, 3 specimen rows). Peer-reviewed vs
preprint distinguished per source (all six cited papers are peer-reviewed). The companion functional-weight
leg (**EXP-SYNPHYS01**) is already done + reviewed on Allen SynPhys; this is the complementary **single-
neuron** leg. **Boundaries held:** methodology transfer ≠ biology transfer; prediction ≠ reconstruction;
mammalian relevance ≠ human-brain generalization; `[MEASURED]` vs `[INFERRED]`; preserve-uncertainty over
hiding unidentified conductances. A **bounded negative is a valid result.**
