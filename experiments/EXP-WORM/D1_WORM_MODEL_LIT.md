# D1 — Whole-Worm Neural + Behavioral Models and Quantitative Validation Benchmarks (EXP-WORM, Track D1)

**Date:** 2026-11-23 · **Author:** OBRI Scientific-Intelligence agent (Track D1, Digital Worm campaign) ·
**Scope:** FOCUSED literature + engineering intelligence that **directly serves building + validating a digital worm now** (Tracks A/B). This **adds to**, and does not restate, the completed broad review in `docs/ri/` — `D1_STATE_OF_WBE.md`, `CELEGANS_ATLAS.md`, `D4_REQUIREMENTS_MATRIX.md`, `D5_RECONSTRUCTION_ARCHITECTURE.md`. Where a topic is already covered there, this doc **cites it** and only adds the locomotion-model and quantitative-benchmark material those docs lack.
**Status:** research/verification synthesis. **DO NOT COMMIT** (director commits). No experiments, no code, no data downloaded, no outreach/purchase/publication.

**Evidence tiers:** **[PR]** peer-reviewed · **[PP]** preprint (not peer-reviewed) · **[SW]** software repo · **[MEASURED]** experimental value · **[MODEL]** value produced by a simulation, not a measurement.
**Access date for all web verification this pass:** 2026-11-23 (Crossref/PubMed/PMC/eLife/Frontiers/Royal Society/bioRxiv). Paywalled primary PDFs (PNAS Fang-Yen, Gray) were cross-read via open secondary sources that quote their numbers; such values are flagged *(quoted via secondary)* and the primary DOI is given for director verification.

---

## What `docs/ri/` already covers (NOT repeated here)

Connectome-constrained functional models (Creamer–Leifer–Pillow LDS **[PP]**, Yan 2017 control-theory, Kato 2015 global dynamics), the Randi 2023 signal-propagation atlas, the neuropeptidergic connectome (Ripoll-Sánchez 2023), the OpenWorm/c302/Sibernetic/BAAIWorm software inventory, and the 6-layer reconstruction architecture + M0–M6 ladder are all established in `CELEGANS_ATLAS.md` and `D5_RECONSTRUCTION_ARCHITECTURE.md`. **This doc adds the one family those miss — the experimentally-grounded neuromechanical / closed-loop *locomotion* models — and the quantitative behavioral + neural reference values (M4/M5 benchmarks) that are absent from all four.**

---

# Section 1 — Validated whole-worm neural + behavioral models (incl. failed / incomplete reconstructions)

Each entry: what it is → **what biological data it was validated against** → **where it failed / was incomplete** → **how it improves Track A/B** → **methods we can reuse**.

### 1.1 Boyle, Berri & Cohen 2012 — integrated neuromechanical model (the proprioceptive-drive foundation) **[PR]**
- **Cite:** Boyle JH, Berri S, Cohen N. "Gait modulation in *C. elegans*: an integrated neuromechanical model." *Front. Comput. Neurosci.* **6:10 (2012)**, DOI **10.3389/fncom.2012.00010**, PMID **22408616**. [verified: Frontiers / PubMed]
- **What:** 2-D rod-and-spring body (48 segments) + a repeating ventral-cord motor-circuit unit driven by **proprioceptive feedback** (stretch-receptor coupling), closed through environmental drag. No central pattern generator is assumed — undulation **emerges** from proprioception + body mechanics + drag.
- **Validated against [MEASURED behavioral kinematics]:** reproduces the empirically-observed **gait-modulation curve** — undulation frequency and wavelength shift smoothly as external viscosity/drag rises from water-like to agar-like (matches Berri 2009 / Fang-Yen 2010 ranges, §2 table). This is a genuine behavioral-kinematics validation, not just "looks lifelike."
- **Failed / incomplete:** (i) **demonstration, not per-animal prediction** — tuned to reproduce population kinematics, never validated against held-out *neural* responses; (ii) proposes a role for GABAergic D-class neurons in forward locomotion that is a **model prediction, not confirmed measurement**; (iii) later work (Denham/Cohen; Izquierdo & Beer) showed the single-coupling scheme does **not** produce the full posture repertoire without modification; (iv) symmetry-breaking dorsal/ventral assumptions are hand-set.
- **How it improves Track A/B:** this is the **reference neuromechanical closed loop** for Track A's body/locomotion layer (D5 L5) — the proprioception→muscle→drag→curvature→proprioception loop is exactly what an A4 crawling-speed/undulation benchmark must contain. For Track B it supplies a **mechanistically-interpretable baseline** that a learned neural model must at least match on the §2 kinematics before any fidelity claim.
- **Methods we can reuse:** (1) proprioception-as-the-oscillator-source design (no hand-coded CPG needed); (2) the viscosity-sweep validation protocol (vary drag, plot freq+λ vs drag, compare to §2 reference curve) — a ready-made A4 acceptance test; (3) segmental rod-spring body discretization.

### 1.2 Izquierdo & Beer 2018 — connectome-grounded head-to-tail forward-locomotion model **[PR]**
- **Cite:** Izquierdo EJ, Beer RD. "From head to tail: a neuromechanical model of forward locomotion in *Caenorhabditis elegans*." *Phil. Trans. R. Soc. B* **373(1758):20170374 (2018)**, DOI **10.1098/rstb.2017.0374**. Companion VNC-CPG analysis: Olivares, Izquierdo & Beer, *Network Neuroscience* **2(3):323–343 (2018)**, DOI **10.1162/netn_a_00036**. Code: `github.com/edizquierdo/RoyalSociety2018` (also fork `mivanit/Celegans-locomotion`). [verified: Royal Society / GitHub]
- **What:** integrates the **actual reconstructed motor connectome** (head + VNC motor circuit, identified neuron classes AS/DA/DB/VA/VB/DD/VD + interneurons) into a physical body/environment, and **evolutionarily optimizes** the unknown physiological parameters (conductances, synaptic signs/weights) so forward crawling emerges. Resolves the long-standing "is there a CPG or is it proprioception?" question computationally: finds **both** solution classes exist, and that **gap junctions between motoneuron classes** are key to coordinating oscillations.
- **Validated against [MEASURED]:** solutions are selected to match **real forward-crawling kinematics** (wavelength ≈ 2/3 body length, posterior-propagating wave, speed in the agar range). Uses the connectome as a hard structural constraint.
- **Failed / incomplete:** (i) parameters are **fit/evolved to reproduce behavior**, not **measured** — same `[INFERRED]` boundary OBRI enforces on c302 (`D5 §L2`); multiple parameter sets reproduce the same gait (**unidentifiability**, directly parallel to OBRI NI02/03); (ii) forward locomotion only — no reversals, turns, sensory integration; (iii) not validated against held-out neural (calcium) responses.
- **How it improves Track A/B:** the **single most directly reusable method for Track A** (see Report). It shows how to go from **connectome → working locomotion** by treating unknown physiology as an evolutionary-search problem under a behavioral-kinematics objective — a concrete, published, open-source recipe for Track A's "wire the connectome, make it crawl" milestone. For Track B it defines the **identifiability caveat** quantitatively (carry the solution *ensemble*, not one fit — matches OBRI's preserve-uncertainty rule).
- **Methods we can reuse:** (1) connectome-constrained parameter **search under a behavioral objective** (open code); (2) the AS/DA/DB/VA/VB/DD/VD motor-unit parameterization keyed to identified classes; (3) explicit treatment of **gap-junction coupling** as the inter-unit coordinator; (4) their gait metrics (wave number, frequency, speed) as scorers.

### 1.3 Olivares/Izquierdo/Gjorgjieva-lineage proprioception & oscillator models **[PR]/[PP]**
- **Cite (VNC CPG):** Olivares EO, Izquierdo EJ, Beer RD. "Potential role of a ventral nerve cord central pattern generator in forward and backward locomotion in *C. elegans*." *Network Neuroscience* 2018 (as above); extended multi-oscillator analysis bioRxiv **10.1101/710566** **[PP]**. Proprioception foundations trace to **Wen et al. 2012, *Neuron* 76:750–761**, DOI **10.1016/j.neuron.2012.08.039** (direct measurement that B-type motoneurons are proprioceptive — the empirical anchor under 1.1/1.2).
- **What / validated:** dissects whether coordinated undulation needs network oscillators (CPG) vs chain-reflex proprioception; Wen 2012 is the **measured** evidence (bending one body region drives downstream activity) that validates the proprioceptive-coupling assumption all these models rest on.
- **Failed / incomplete:** the CPG-vs-reflex question is **not fully resolved experimentally**; models show both are *sufficient* in silico (sufficiency ≠ which one biology uses — the same logic as OBRI's necessity≠sufficiency rule).
- **How it improves Track A/B:** Wen 2012 is the **measured parameter anchor** (proprioceptive range/gain) that lets Track A tag the B-class stretch-receptor coupling `[MEASURED]` rather than `[INFERRED]`. The CPG/reflex duality is a built-in **interchangeable-variant** test for Track A's L2/L5 (swap oscillator source, re-score on §2 kinematics).
- **Methods we can reuse:** proprioceptive-gain parameterization from Wen 2012; the sufficiency-of-two-mechanisms contrast as a model-comparison harness.

### 1.4 OpenWorm / **c302** — validation status, stated precisely **[SW]/[PR]**
- **Cite:** c302 `github.com/openworm/c302` (MIT, active, last push 2026-10-23 per `CELEGANS_ATLAS.md §3`); Gleeson et al. "c302: a multiscale framework for modelling the nervous system of *C. elegans*." *Phil. Trans. R. Soc. B* **373:20170379 (2018)**, DOI **10.1098/rstb.2017.0379**. [verified: Royal Society]
- **What c302 HAS been validated against:** it is a **framework-validation**, not a biological-fidelity validation. Published checks are: NeuroML/parameter round-trip correctness across its parameter sets (A–D), **qualitative** reproduction of plausible graded/rhythmic activity in defined subcircuits, and integration with Sibernetic to drive a body. It reproduces *the form* of expected dynamics.
- **What c302 has NOT been validated against (critical for OBRI honesty):** (i) **NOT fit or validated against the Randi 2023 functional atlas** or any held-out whole-brain calcium dataset — parameters are **hand-tuned / literature-priored `[INFERRED]`** (`D5 §L2`, `CELEGANS_ATLAS.md §3`); (ii) **NOT validated against quantitative behavioral kinematics** (the §2 speed/frequency/wavelength numbers) — it is a connectivity+dynamics scaffold, not a tuned locomotor model; (iii) no per-neuron response-prediction claim. It is a **mechanistic demonstration engine, not a validated predictor** — exactly the boundary `D1_STATE_OF_WBE.md §6.4` guards.
- **How it improves Track A/B:** c302 remains the **recommended L1+L2 scaffold** (identity-keyed NeuroML graded-membrane network generator) — Track A should **reuse, not rebuild** it, but must **not inherit a fidelity claim** from it. Its value is engineering substrate; its parameters must be re-tagged `[INFERRED]` and, where Track B fits them, carried as ensembles.
- **Methods we can reuse:** NeuroML network generation keyed to the Cook-2019 connectome; parameter-set A–D structure as the swappable L2 variant mechanism; c302↔Sibernetic coupling interface.

### 1.5 BAAIWorm (eworm) 2024 — biophysically-detailed brain + body + environment **[PR]**
- **Cite:** Zhao et al. "An integrative data-driven model simulating *C. elegans* brain, body and environment interactions." *Nat. Comput. Sci.* **4:978–990 (2024)**, DOI **10.1038/s43588-024-00738-w**; neural engine "**eworm**" (`github.com/openworm/eworm` / `Jessie940611/BAAIWorm`, Apache-2.0), NEURON 8.0 multicompartment (compartments <2 µm). [verified: `CELEGANS_ATLAS.md §3`, Crossref]
- **Validated against [MEASURED]:** multi-scale — single-neuron I–V curves vs ephys; **network-level correlation matrix vs calcium imaging (reported MSE ≈ 0.076)**; behavioral reproduction of **chemotaxis / realistic zigzag approach to attractant**.
- **Failed / incomplete:** (i) network run on a **reduced subset**, not the full 300-neuron system (authors list completing the network as open); (ii) correlation-matrix match is a **statistical/aggregate** fit, **not held-out per-neuron causal-response prediction** (does not run the Randi-style stim→response held-out test — the gap OBRI SNSR targets); (iii) parameters literature-priored `[INFERRED]`; chemotaxis is a demonstration, not a per-animal predictor.
- **How it improves Track A/B:** closest published **full-stack** integration — the **architecture reference** for how Track A should wire L2 (multicompartment NEURON) ↔ L5 (body/fluid) ↔ L6 (calcium observation) in a closed loop. The **correlation-matrix-vs-calcium** check (MSE) is a reusable aggregate Track-B fidelity metric; its known insufficiency (aggregate ≠ causal) tells Track B to go **beyond** it to held-out stim-response.
- **Methods we can reuse:** multicompartment-NEURON neuron construction from morphology+channels; the Vm→Ca→fluorescence observation path (Track A L6); correlation-matrix-vs-calcium scorer; zigzag-chemotaxis behavioral demo as an environment-loop test.

### 1.6 MetaWorm 2024 — integrative brain+body+environment closed loop **[PP] PREPRINT**
- **Cite:** "MetaWorm: an integrative data-driven model simulating *C. elegans* brain, body and environment interactions." **bioRxiv 10.1101/2024.02.22.581686 [PP — not peer-reviewed]**; code `github.com/openworm/MetaWorm`; Zenodo 13943857. [verified: bioRxiv / GitHub] — **flag preprint.**
- **What / validated:** couples a detailed brain model (multicompartment, connectome, population dynamics) to a lifelike body + 3-D fluid environment; **reproduces realistic zigzag movement toward attractors** (closed-loop chemotaxis). Overlaps BAAIWorm/eworm substantially (same OpenWorm lineage).
- **Failed / incomplete:** **preprint**; behavioral demonstration (zigzag attraction) only — **no held-out neural-response validation**, parameters `[INFERRED]`. Same demonstration-not-predictor ceiling.
- **How it improves Track A/B:** a second, independent **full closed-loop reference implementation** (OpenWorm-hosted, reusable) confirming the brain↔body↔environment interface design; useful as an integration template, not a fidelity source. Cite as preprint.
- **Methods we can reuse:** the real-time brain↔body↔environment coupling engine; the attractor-approach (zigzag) behavioral task as an environment-in-the-loop acceptance test.

### 1.7 Cross-cutting limitation shared by ALL Section-1 models (the honest frame)
Every model above is a **mechanistic demonstration validated against *population* behavioral kinematics and/or *aggregate* neural statistics — none is validated as a held-out *per-animal* neural-response predictor.** Parameters are fit/evolved/hand-tuned (`[INFERRED]`), never measured; wiring is a **reference connectome, not the imaged animal**. This is the same boundary `D1_STATE_OF_WBE.md` and `D4` hold: **worm-like behavior ≠ faithful reconstruction; prediction ≠ reconstruction.** The locomotion models' real contribution to OBRI is **method + a validated *behavioral* benchmark bar** (Section 2), not a solved reconstruction.

---

# Section 2 — Quantitative biological validation benchmarks (the M4/M5 reference values)

## 2.1 Real-worm locomotion reference values (behavioral benchmark for Track A4)

Adult hermaphrodite, 20–22 °C. **Gait depends strongly on external viscosity** (agar/crawling ↔ liquid/swimming is a continuum, not two gaits — Berri 2009; Fang-Yen 2010), so benchmark **at a stated drag** and compare the **modulation curve**, not a single point.

| Metric | Crawling (agar / high drag) | Swimming (liquid / low drag) | Primary source (DOI) | Tier |
|---|---|---|---|---|
| **Forward speed** | **0.137 ± 0.014 mm/s** (≈ **0.14 body-lengths/s**); models matching ≈0.16 mm/s | higher stroke, lower net translocation per cycle | Fang-Yen 2010 **10.1073/pnas.1003016107**; value also in Yemini 2013 | [MEASURED] |
| **Undulation / body-bend frequency** | **≈ 0.30 Hz** (Fang-Yen); fast-crawl mode **0.47 Hz**, slow mode **0.17 Hz** (Deng 2021) | **≈ 1.76 Hz** (Fang-Yen, low-visc buffer); **0.74 ± 0.26 Hz** at 0.5% methylcellulose, **0.28 ± 0.14 Hz** at 3% MC (Deng 2021) | Fang-Yen 2010; Deng 2021 **10.1523/ENEURO.0241-20.2020** | [MEASURED] |
| **Body wavelength λ** | **≈ 0.65 mm ≈ 0.65 body-lengths** (⅔ BL) | **≈ 1.5 body-lengths** (1.54 mm) | Fang-Yen 2010; Berri 2009 *HFSP J.* 3(3):186–193 **10.2976/1.3082260** | [MEASURED] |
| **Body length L** | **≈ 1 mm** (0.9–1.2 mm young adult) | same | Corsi 2015 WormBook; Fang-Yen 2010 | [MEASURED] |
| **Body radius** | **≈ 40 µm** mid-body | same | Corsi 2015 WormBook | [MEASURED] |
| **Reversal rate** | context-dependent; **~2–3 reversals/min** (off-food local search; much lower on food) | — | Gray, Hill & Bargmann 2005 **10.1073/pnas.0409009101**; Zhao/Croll lineage | [MEASURED] *(context-sensitive)* |
| **Omega-turn rate** | **~0.8/min** local search; **~35 % of reversals terminate in an omega turn** | — | Gray 2005 **10.1073/pnas.0409009101** | [MEASURED] *(context-sensitive)* |
| **Reorientation taxonomy** | shallow turns most frequent off-food; omega turns are deep (>135° in one head swing, head-near-tail) | — | Broekmans et al. 2016 *eLife* **5:e17227**, **10.7554/eLife.17227**; Gray 2005 | [MEASURED] |

**Benchmark usage notes (A4 acceptance test):**
- **Primary A4 metric = the viscosity-modulation curve** (frequency ↓ and wavelength ↓ as drag ↑), the Boyle 2012 / Fang-Yen 2010 target — a single speed number is weak; the *drag-dependence shape* is the discriminating test.
- **Speed in body-lengths/s (≈0.14 BL/s crawl)** normalizes away body-length variation — use it as the headline A4 scalar.
- **Reversal/omega rates are feeding-state- and assay-dependent** (on-food ≪ off-food local search ≪ decays over ~15–30 min to dispersal; Gray 2005). Benchmark them **only against a stated condition**; do not cite a single universal rate. They are a **Track-A behavioral-repertoire** check beyond pure forward crawling (none of the Section-1 forward-only models reach them — an explicit gap to flag).
- **Honest spread:** crawl frequency is reported 0.30 Hz (Fang-Yen, high-viscosity agar) up to ~0.45–0.47 Hz (partially-hydrated agar; Deng fast mode). The spread is real (hydration/viscosity + mode), not error — benchmark against the matched condition.

## 2.2 Held-out NEURAL-response benchmarks for M5 (which datasets, which metrics, what the model must beat)

All three whole-brain sets named in the brief are catalogued in `CELEGANS_ATLAS.md` / `DATASET_REGISTRY.json`; here is their **M5-readiness** for a held-out neural-reconstruction test.

| Dataset | Content | Identity | Behavior | M5 metric it supports | Readiness |
|---|---|---|---|---|---|
| **Randi 2023** = **DANDI:001075** (Leifer) — *Nature* 623:406, **10.1038/s41586-023-06683-4** | **single-neuron optogenetic stim → whole-brain GCaMP response** (causal); ~23,433 stim→responding pairs | NeuroPAL ✓ | immobilized, **no behavior covariates** | **Causal held-out stim→response** (amp-Spearman vs stimulus-only baseline; STAM); the Creamer-LDS / SNSR metric | **MOST M5-READY** — see Report |
| **Kato 2015** (Zimmer) — *Cell* 163:656, **10.1016/j.cell.2015.09.034** | whole-brain GCaMP, immobilized; global low-dim motor-command cycle | partial | motor-command state (derived) | **Brain-state-manifold reproduction** (does the model recover the AVA/RIM-led command cycle / low-dim trajectory?) | Ready for dynamics/manifold validation, **not** causal (observational) |
| **Nguyen 2016** (Leifer/Shaevitz) — *PNAS* 113:E1074, **10.1073/pnas.1507110112** | **freely-moving** whole-brain GCaMP + behavior | partial (tracked) | ✓ locomotion/turn correlates | **Neural↔behavior encoding/decoding** held-out | Ready for neural→behavior validation; motion-artifact-heavy, smaller identity coverage |
| **Flavell 2023** = **DANDI:000776** | freely-moving whole-brain + behavior, NeuroPAL | ✓ | ✓ CePNEM | neural→behavior (A2); same-animal cross-modal | In registry; **N=38, minutes-scale, underpowered** (`D4 #15`, D7 A2) |

**M5 neural metrics (name + the bar the model must beat):**
1. **Held-out single-neuron causal response** (Randi/001075): predict a withheld neuron's stim-evoked amplitude; metric = **amplitude-Spearman vs the stimulus-only baseline** (OBRI SNSR-01 bar: +0.0225, first-hop-concentrated; SNSR-02: no beyond-first-hop) — **in calcium/observation space via a mandatory L6 model** (`D5 §L6`).
2. **Masked held-neuron reconstruction** (Creamer-LDS regime): infer a masked neuron from the rest — reference **AVER corr ≈ 0.92** (reproduced exactly, `CREAMER_LDS_REPRO.md`).
3. **Connectome-constrained STAM** relative corr — reference **≈0.81 reproduced (paper ≈0.92)**; shuffled-connectome **0.23** (the wiring-specificity control the model must beat).
4. **Brain-state manifold** (Kato): recover the low-dimensional cyclic motor-command trajectory (qualitative/geometry match).

**Honest M5 boundary (carried from `D1_STATE_OF_WBE` / `D4`):** a win on any of these is **prediction in one measurement space under an L6 observation model — not reconstruction.** Anatomy under-predicts function (Randi 2023; Yan 2017; OBRI CELEGANS01/03-H5 + SNSR-02): the connectome-constrained advantage is **first-hop only** on open data, and the binding gap is a **missing measurement** (measured functional/extrasynaptic weight), not a missing model.

---

## 3. Provenance / honesty footer
Research/verification only. No experiment, no code, no data downloaded, no outreach/purchase/publication, no git commit (director commits). DOIs/PMIDs verified this pass from primary indexes (Crossref/PubMed/PMC/eLife/Frontiers/Royal Society/bioRxiv) except paywalled PNAS primaries (Fang-Yen 2010, Gray 2005), whose **numbers are quoted via open secondary sources that cite them** and are flagged *(quoted via secondary)* — the director should confirm the exact Fang-Yen 2010 table and Gray 2005 rates against the primary PDFs before any publication use. Preprints flagged **[PP]**: MetaWorm (10.1101/2024.02.22.581686), the Olivares multi-oscillator bioRxiv (710566). All Section-1 models carry the shared boundary: **mechanistic demonstrations validated against population kinematics / aggregate neural statistics, not held-out per-animal neural predictors; parameters `[INFERRED]`, wiring = reference connectome.** Reversal/omega rates are **feeding-state/assay-dependent** and must be benchmarked against a stated condition. Prediction ≠ reconstruction; worm-like behavior ≠ faithful reconstruction.
