# EXP-MAMM-NEURON01 — MANDATORY PRIOR-ART & CRITICAL-REVIEW CHECK (PRD v1.0 §5 gate)

**Date:** 2026-11-22 · **Access date for ALL web sources below:** 2026-11-22 · **Agent role:** OBRI
Scientific Prior-Art & Dataset-Verification (independent of the experiment builder/director).
**Status:** prior-art gate deliverable. **Design + verification ONLY — no NEURON run, no bulk download,
no build, no commit (director commits).**

This document gates EXP-MAMM-NEURON01 per `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` §5
(gate outcomes: GO · REPRODUCE-FIRST · MODIFY · BLOCK · DATA-REQUIRED). Every claim below is verified
against a **primary source** (Crossref DOI record / Allen Brain Map API / PMC full text) with the
identifier and access date recorded. **Peer-reviewed vs preprint is distinguished explicitly. Nothing
was fabricated.** It operationalizes the gate flagged in `docs/ri/D6_MAMMALIAN_VALIDATION.md` §4.1 and
`docs/ri/D7_PROJECT_V_ROADMAP.md` A1 (both pre-flagged **REPRODUCE-FIRST / MODIFY**).

---

## GATE DECISION (headline)

> **DECISION: REPRODUCE-FIRST / MODIFY.** EXP-MAMM-NEURON01 is **NOT duplicative and NOT blocked**, but a
> *naive* single-neuron conductance fit on Allen data **would duplicate published, peer-reviewed Allen
> work** (Gouwens 2018 perisomatic/all-active; Nandi 2022 9,200 all-active models). The experiment may
> proceed **only** as (1) **REPRODUCE-FIRST** — reproduce the shipped Allen biophysical model for the
> chosen cell(s) as the M2 reference baseline — then (2) **MODIFY** toward the *one* thing the Allen
> catalog does **not** publish: a **leakage-safe leave-out-protocol-CLASS + leave-out-CELL held-out
> generalization curve** paired with **calibrated** (coverage-validated) **uncertainty over the
> observationally-equivalent / unidentifiable conductance set** (the EXP-NI02/03/04 d′ machinery applied
> to mammalian cells). **Data verified accessible** for a bounded CPU run.

**One-paragraph reason.** Allen already ships *fitted biophysical single-neuron models* (perisomatic =
passive dendrite/active soma; all-active = active conductances everywhere), and the degeneracy /
"many conductance sets fit the same voltage" phenomenon is a **settled, decades-old result** (Prinz 2004;
Achard & De Schutter 2006; Marder & Taylor 2011). **OBRI must therefore NOT claim to (a) first-fit a
mammalian biophysical neuron, (b) discover conductance degeneracy, or (c) invent held-out
generalization** — Nandi 2022 explicitly does a *partial* version of all three (Hall-of-Fame ensemble of
40 models/cell; held-out *noise*-stimulus test; explicit "ill-posed / family of models" degeneracy
language). What remains genuinely uncharted, and is the **non-duplicative contribution**, is narrow and
decisive: Allen fits a **single best model** (catalog) or an **uncalibrated** 40-model Hall-of-Fame
(Nandi) and tests generalization **within-cell to one novel stimulus type** — it does **not** report
(i) a **systematic cross-protocol-class × cross-cell** held-out generalization curve under explicit
leakage control, nor (ii) **calibrated** uncertainty (coverage against the biological noise floor)
stating *which specific conductances the standard somatic current-clamp protocol cannot resolve*. That
is exactly OBRI's measurement-spec / identifiability framework (EXP-NI02/03/04), not yet run on mammalian
data. Hence **REPRODUCE-FIRST** (anchor against Allen's own model, don't pretend to beat a straw baseline)
**/ MODIFY** (pre-commit the calibrated-identifiability + leave-out-protocol-class/cell angle as the sole
novelty) — **not GO** (a bare fit duplicates), **not BLOCK** (the angle is new and the data is open),
**not DATA-REQUIRED** (route verified this pass).

---

## 1. VERIFIED SOURCE SUMMARIES (primary-source, access 2026-11-22)

### 1A. Allen biophysical models — the published reconstruction target OBRI must reproduce, not re-invent

**Gouwens et al. 2018 — "Systematic generation of biophysically detailed models for diverse cortical
neuron types."** *Nature Communications* (2018). **DOI 10.1038/s41467-017-02718-3.** **PEER-REVIEWED**
(Crossref type `journal-article`; Nat Commun; verified this pass). Authors: N.W. Gouwens, J. Berg,
D. Feng, S.A. Sorensen, H. Zeng, M.J. Hawrylycz, C. Koch, A. Arkhipov.
- **What it fits:** **170 individual neurons** from the Allen Cell Types Database, each from its **own
  3D morphology + somatic current-clamp electrophysiology** (same cell). Two model classes:
  **perisomatic** (passive dendrites, active soma) and **all-active** (active conductances throughout).
- **Fitting procedure:** densities of active somatic conductances + passive params optimized by a
  **genetic algorithm** to match extracted electrophysiological *feature* vectors (spike shape, rate,
  f–I, etc.) — **feature-based multi-objective optimization**, not direct trace-likelihood.
- **What it ships:** the fitted models are **public** via the Allen Cell Types Database + AllenSDK
  (`biophysical_models`), runnable in **NEURON**. *This is a published reconstruction target already in
  the public domain* — the duplication hazard this gate exists to catch.

**Nandi et al. 2022 — "Single-neuron models linking electrophysiology, morphology, and transcriptomics
across cortical cell types."** *Cell Reports* 39(13) (2022). **DOI 10.1016/j.celrep.2022.111176.**
**PEER-REVIEWED** (Crossref `journal-article`, 15 authors, first author **Nandi**; PMC9793758; verified
this pass). *This is the single most important item for the gate — it is the closest prior art.*
- **Scale/method:** **9,200 all-active models from 230 neurons** (~**40 Hall-of-Fame models per cell**),
  fit with **BluePyOpt** evolutionary **multi-objective** optimization (DEAP + NEURON Python), ~**600,000
  models evaluated per neuron** across a 3-stage workflow. Released as the **All-active Workflow** package.
- **Held-out generalization (verified from PMC full text):** YES but **limited** — models were evaluated
  on **novel noise stimuli not included in training** ("We evaluated it on novel … current stimuli
  (noise stimuli)"). This is **within-cell cross-stimulus-TYPE** generalization (DC/step-trained → noise
  predicted), **not** a systematic *leave-out-entire-protocol-class × leave-out-cell* cross-validation,
  and generalization is **not reported as a calibrated curve**.
- **Degeneracy (verified):** acknowledged **explicitly** — fitting conductances is called **"ill-posed"**;
  a cell is "reflected in a **family of models** with similar performance rather than a single, optimal
  one"; the 40-model **Hall-of-Fame (HOF)** members "generalize equally well" on held-out noise despite
  parameter variation; HOF conductance vectors show **smaller dispersion within a cell than across cell
  classes**. **⇒ OBRI must NOT present degeneracy as a discovery.**
- **Uncertainty treatment (the decisive gap):** the HOF is an **empirical ensemble**, **not a calibrated
  posterior** and **not a formal identifiability analysis**. The paper provides **no coverage-validated
  uncertainty** and **no per-conductance identifiability verdict** (which conductance the CC protocol
  can/cannot resolve, at the noise floor). *This is the opening EXP-MAMM-NEURON01 fills.*

**Gouwens et al. 2019 — "Classification of electrophysiological and morphological neuron types in the
mouse visual cortex."** *Nature Neuroscience* 22 (2019). **DOI 10.1038/s41593-019-0417-0.**
**PEER-REVIEWED** (Crossref `journal-article`; received 2018-05-15, accepted 2019-04-25; verified this
pass). Establishes the **Allen Cell Types ephys + morphology** characterization (somatic whole-cell
current-clamp: step/ramp/noise sweeps, spike features) — the **data layer** the experiment consumes.
(The companion GLIF-model paper Teeter et al. 2018, Nat Commun 10.1038/s41467-017-02717-4, is the
reduced-model catalog — context only; not re-verified this pass.)

### 1B. Conductance identifiability / degeneracy literature — "many conductance sets, same voltage" is SETTLED

OBRI's identifiability framing is a *re-use of established theory on mammalian data*, **not a new claim**:

- **Prinz, Bucher & Marder 2004 — "Similar network activity from disparate circuit parameters."**
  *Nature Neuroscience* 7(12):1345–1352. **DOI 10.1038/nn1352.** **PEER-REVIEWED** (Crossref, verified).
  The canonical **multiple-models-same-behavior** result — **network-level** (STG): disparate conductance/
  synaptic parameter sets yield indistinguishable activity.
- **Achard & De Schutter 2006 — "Complex Parameter Landscape for a Complex Neuron Model."** *PLoS
  Computational Biology* 2(7):e94. **DOI 10.1371/journal.pcbi.0020094.** **PEER-REVIEWED** (verified).
  The **single-neuron** anchor (the precise level EXP-MAMM-NEURON01 operates at, since Prinz is network-
  level): many combinations of conductance densities produce near-identical single-cell behavior.
- **Marder & Taylor 2011 — "Multiple models to capture the variability in biological neurons and
  networks."** *Nature Neuroscience* 14(2):133–138. **DOI 10.1038/nn.2735.** **PEER-REVIEWED** (verified).
  The review that makes "**carry an ensemble / family of models, do not collapse to one best fit**" the
  field-standard prescription — the mammalian-literature precedent for OBRI's **preserve-uncertainty** rule.

**Consequence for the gate:** the *existence* of conductance degeneracy is prior art (these three papers +
Nandi 2022's HOF). OBRI's contribution is **not** "degeneracy exists" but **"here is a *calibrated*,
leakage-controlled statement of *which* conductances are unidentifiable from the standard somatic CC
protocol, and how the fit generalizes across held-out protocol classes and cells"** — a measurement-spec
question these works pose qualitatively but do not answer with calibrated coverage.

### 1C. Data-access verification (primary source, this pass)

- **Allen Brain Map API** `ApiCellTypesSpecimenDetail` with `[m__biophys_all_active$gt0]` returned a
  **successful JSON response, 3 rows**, specimen ids **483101699 / 486239338 / 486262299** (V1,
  Cux2-CreERT2) — i.e. cells that ship **all-active biophysical models** are enumerable via the public
  API **today**. The AllenSDK `CellTypesCache` (ephys NWB) + `biophysical_models` (model + NEURON run)
  route is the documented access path (`allensdk.readthedocs.io/en/latest/biophysical_models.html`).
- Carried (verified in `docs/ri/D6_MAMMALIAN_VALIDATION.md` §5 this same date, not re-fetched here):
  per-cell NWB current-clamp sweeps are **small** (tens of MB/cell); Allen SynPhys small DB = 176 MB
  (HTTP 200, `application/vnd.sqlite3`). **CPU-tractable, per-cell streaming, no bulk download.**
- **License:** Allen Institute Terms of Use — open, citation-required.

---

## 2. THE DECISIVE GATE QUESTIONS — answered

**Q1. Has anyone already fitted a biophysical single-neuron model to Allen Cell Types data?**
**YES — twice, peer-reviewed** (Gouwens 2018: 170 models, perisomatic + all-active; Nandi 2022: 9,200
all-active, 40-model HOF/cell). A bare "fit a conductance model to an Allen cell" is **fully
duplicative**. ⇒ REPRODUCE-FIRST the shipped model; do not claim the fit as a contribution.

**Q2. Is "many conductance sets fit the same voltage" (degeneracy) already established?**
**YES — settled literature** (Prinz 2004 network; Achard & De Schutter 2006 single-neuron; Marder &
Taylor 2011 review; and empirically re-shown by Nandi 2022's HOF). ⇒ OBRI must **not** claim to discover
it, and must cite these as the prior for its preserve-uncertainty rule.

**Q3. Does Allen (or anyone) already publish what EXP-MAMM-NEURON01 proposes as novel?**
**NO — not the specific thing.** Verified gaps in the closest prior art (Nandi 2022):
- Held-out generalization is **within-cell to one novel stimulus type (noise)**, **not** a systematic
  **leave-out-entire-protocol-CLASS (e.g. fit on steps → predict ramp/noise) × leave-out-CELL** design
  with explicit leakage control, and **not** reported as a calibrated generalization curve.
- Degeneracy is handled by an **uncalibrated 40-model HOF ensemble** — there is **no calibrated
  (coverage-validated) posterior** and **no per-conductance identifiability verdict** ("which conductance
  can the CC protocol resolve, at the biological noise floor"). That is precisely the EXP-NI02/03/04 d′
  framework (`docs/MEASUREMENT_REQUIREMENTS.md`), **not yet applied to mammalian cells.**

**Q4. Is a published model a stronger baseline OBRI should reproduce/compare against?**
**YES.** The Allen all-active model for the chosen cell(s) is a materially stronger, principled,
publicly-runnable baseline than a from-scratch fit. It **must** be the M2 reproduce-first reference —
running only a hand-rolled passive/LIF ladder while ignoring Allen's own shipped model would be
prior-art-blind (the exact failure mode this gate catches, cf. SNSR-02 vs the Creamer LDS).

---

## 3. THE NON-DUPLICATIVE CONTRIBUTION (what EXP-MAMM-NEURON01 may claim)

Pre-committed, and the **only** claims the gate authorizes:

1. **A leakage-safe held-out *generalization* protocol Allen does not report:** leave out **entire
   current-injection protocol classes** (fit on steps → predict ramp/noise) **AND** leave out **cells
   within a cell type** (not just sweeps), with the held item never touching fit/feature-selection/
   normalization — reported as a **generalization curve + spike-timing/feature error**, benchmarked
   against both a simpler baseline (passive/linear, reduced-LIF/AdEx) **and the reproduced Allen model**.
2. **Calibrated identifiability / preserve-uncertainty on mammalian conductances:** apply the
   EXP-NI02/03/04 d′ machinery to return **coverage-validated** uncertainty naming **which conductances
   the standard somatic CC protocol cannot resolve** (and which measurement — e.g. voltage clamp — would),
   rather than a single best fit or an uncalibrated HOF. Degeneracy is **cited as prior** (Prinz/Achard/
   Marder-Taylor/Nandi-HOF), not claimed.

**Everything else is REPRODUCE (Allen's model) or settled prior art.** The methodology-transfer framing
(does the OBRI scaffold/discipline carry from worm to a mammalian spiking neuron) is the *scientific*
wrapper; the *contribution to the field* is items 1–2.

---

## 4. SOURCES (access date 2026-11-22)

- Gouwens NW, Berg J, Feng D, Sorensen SA, Zeng H, Hawrylycz MJ, Koch C, Arkhipov A. *Systematic
  generation of biophysically detailed models for diverse cortical neuron types.* **Nat Commun** (2018),
  **PEER-REVIEWED.** DOI **10.1038/s41467-017-02718-3** (Crossref, verified). PMC5818534.
- Nandi A, et al. (15 authors). *Single-neuron models linking electrophysiology, morphology, and
  transcriptomics across cortical cell types.* **Cell Reports** 39(13) (2022), **PEER-REVIEWED.** DOI
  **10.1016/j.celrep.2022.111176** (Crossref, verified). PMC9793758 (full text read this pass for the
  held-out-noise / HOF-ensemble / "ill-posed" degeneracy / no-calibrated-posterior findings).
- Gouwens NW, Sorensen SA, Berg J, Lee C, Jarsky T, Ting J, Sunkin SM, et al. *Classification of
  electrophysiological and morphological neuron types in the mouse visual cortex.* **Nat Neurosci** 22
  (2019), **PEER-REVIEWED.** DOI **10.1038/s41593-019-0417-0** (Crossref, verified).
- Prinz AA, Bucher D, Marder E. *Similar network activity from disparate circuit parameters.* **Nat
  Neurosci** 7(12):1345–1352 (2004), **PEER-REVIEWED.** DOI **10.1038/nn1352** (Crossref, verified).
- Achard P, De Schutter E. *Complex Parameter Landscape for a Complex Neuron Model.* **PLoS Comput Biol**
  2(7):e94 (2006), **PEER-REVIEWED.** DOI **10.1371/journal.pcbi.0020094** (Crossref, verified).
- Marder E, Taylor AL. *Multiple models to capture the variability in biological neurons and networks.*
  **Nat Neurosci** 14(2):133–138 (2011), **PEER-REVIEWED.** DOI **10.1038/nn.2735** (Crossref, verified).
- Allen Brain Map API: `ApiCellTypesSpecimenDetail` + `[m__biophys_all_active$gt0]` → 200, 3 rows,
  specimen ids 483101699 / 486239338 / 486262299 (verified this pass). AllenSDK `biophysical_models`
  docs (allensdk.readthedocs.io). Allen Cell Types ToU (open, citation-required).
- Teeter C, et al. *Generalized leaky integrate-and-fire models classify multiple neuron types.* Nat
  Commun (2018), DOI 10.1038/s41467-017-02717-4 — context (GLIF catalog), **not re-verified this pass.**

*Prior-art & critical-review only. No NEURON run, no model fit, no bulk download, no held-out accuracy
computed, no git commit (director commits). Peer-reviewed status verified per source via Crossref.
Measured-vs-predicted and reproduce-vs-novel distinctions enforced. Carried (not re-fetched) items are
flagged as such and trace to `docs/ri/D6_MAMMALIAN_VALIDATION.md` (same date).*
