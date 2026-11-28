# D6 — Mammalian Validation Plan (PRD v1.0 · RI-7)

**Date:** 2026-11-22 · **Author:** OBRI Discovery & Dataset-Verification agent ·
**Governing PRD:** `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` (RI-7 mammalian generalization — "persistent, smaller; single neurons → small circuits; shared interfaces not one universal neuron equation").
**Inputs (verified, cited inline):** `docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md` (6-layer architecture + M0–M6 ladder + the `[MEASURED]` functional-weight note), `docs/ri/D9_DIRECTOR_EXECUTIVE_REPORT.md` ("the mission is now data-limited, not model-limited"), `docs/bio_reconstruction_gap/EVIDENCE_functional_weights.md`, `docs/bio_reconstruction_gap/EVIDENCE_longitudinal_tracking.md`, and the OBRI memories `project_obri_v23` (MICrONS/Allen/BrainGate) and `project_obri_bio_reconstruction_gap` (Allen SynPhys measured weights; SYNPHYS01 done+reviewed).
**Status:** design + verification document. **DO NOT COMMIT** (director commits). **No experiments, no bulk download, no new data.**

---

## 0. Purpose, scope, and what this document is NOT

RI-7 exists to **prevent worm-specific overgeneralization**: the whole D2–D5–D9 pass established the
reconstruction architecture and ladder *on C. elegans*. The RI-7 question is narrow and specific:

> Does OBRI's reconstruction **METHODOLOGY** — the 6-layer interfaces, the M0–M6 ladder, the
> `[MEASURED]`/`[INFERRED]` discipline, the explicit L6 observation model, and the preserve-uncertainty /
> identifiability framework (EXP-NI02/03/04) — **generalize to mammalian neurons and small circuits**, on
> **open data, today**?

**This is a question about method transfer, not about worm biology and not about human-brain emulation.**
Four honesty boundaries are held throughout (inherited from D5 §0 and the D9 conclusion):

1. **Methodology transfer ≠ biology transfer.** The *interfaces* (identity-keyed connectivity, a
   conductance-based membrane module, an explicit observation model, a ladder of held-out tests) are
   species-general by construction. The *mechanisms inside each layer are not* — mammalian neurons spike,
   integrate dendritically, express a far larger receptor/channel repertoire, and are embedded in active
   glia (§3). **There is no single universal neuron equation to carry across.** A method that transfers is
   a claim about the *scaffold*, explicitly not about the *parameters*.
2. **Prediction ≠ reconstruction** (D5 §0.1). A held-out mammalian voltage-trace or PSP prediction that
   beats a baseline is evidence about *one layer under one measurement model* — not a reconstructed neuron
   and emphatically not a reconstructed brain.
3. **Mammalian relevance ≠ demonstrated human-brain generalization.** Every executable-today route below is
   **mouse (and in two cases human-cortical-slice) single neurons or sampled pairs**. None is a whole
   circuit, none is in-vivo human, none is longitudinal human. Mind-uploading remains *motivation*, not
   claim (`project_obri_v23` hard-honesty rule).
4. **Described vs downloadable vs verified** are kept distinct, with the single biggest data block named
   honestly (§4), consistent with D9's "data-limited" conclusion.

**Honest prior (stated up front, to be tested not assumed):** the methodology likely transfers in the
**interface/scaffold and measurement-specification layers** (L1 identity, L2 as a *fitting target*, L6
observation model, the identifiability discipline) but **NOT in the biology-specific layers** (L2 default
primitive flips graded→spiking; L3b wireless differs; dendritic L2 compartmentalization is new; L4
plasticity rules differ). The mammalian track's job is to find *where* the method breaks, cheaply, on open
data — not to declare it generalizes.

---

## 1. Verified-accessibility inventory of mammalian functional-reconstruction resources

Every row re-verified from a **primary source** on **2026-11-22** (HTTP status / archive API / Crossref
DOI). `described` = publicly described only; `downloadable` = a verified public fetch route exists;
`verified` = an endpoint returned a live response this pass (HEAD / range / metadata / DOI resolve — **no
bulk download**). Sizes are archive-reported, not downloaded.

| # | Resource | Identifier / DOI | What is **MEASURED** | Same-cell cross-modal registration | Access route + license | Size / format | Status (2026-11-22) |
|---|---|---|---|---|---|---|---|
| **1** | **Allen Synaptic Physiology** (`aisynphys`); Campagnola et al. 2022 | **DOI 10.1126/science.abj5861**, *Science* — "Local connectivity and synaptic dynamics in **mouse and human** neocortex" (Crossref-verified) | **Measured functional synaptic weight** (multipatch PSP/PSC amplitude), short-term plasticity, CV, latency, connection probability between identified cortical pairs | **YES — weight ↔ cell type** (transcriptomic/morphological) in the same recorded pair; **NOT** paired with in-vivo circuit/behavior | Public S3 `allen-synphys.s3-us-west-2.amazonaws.com/synphys_r2.1_{small,medium,full}.sqlite`; `aisynphys` code (Allen). **Allen ToU, open, citation-required** | **small = 176,771,072 B (176 MB)**, SQLite3 (HEAD 200, `Content-Type: application/vnd.sqlite3`, this pass); medium/full larger | **verified** |
| **2** | **MICrONS functional** (two-photon) | DANDI **000402** "MICrONS Two Photon Functional Imaging"; MICrONS 2025 **DOI 10.1038/s41586-025-08790-w** *Nature* (Crossref-verified) | **Measured in-vivo calcium** of the same neurons later reconstructed by EM (visual-cortex responses) | **YES — the premier same-animal structure+function pairing** (function here; structure = row 3) | DANDI API, **CC-BY-4.0, embargo_status OPEN** (metadata 200 this pass) | **19 assets, 1,347,665,448,061 B (~1.35 TB)**, NWB — **stream a subset only, NO bulk download** | **verified** |
| **3** | **MICrONS structure** (EM connectome) | microns-explorer.org/cortical-mm3; BossDB `microns-minnie`; CAVE datastack `minnie65_public`; CAVE = Dorkenwald et al. 2024 Nat Methods **10.1038/s41592-024-02426-z** | **EM morphology + synapse table** — note the weight is **`[PREDICTED]` (EM contact/size), not a measured functional weight** | **YES** to the row-2 function (same animals) | microns-explorer.org (200 this pass); BossDB; **CAVEclient — synapse/annotation tables require free CAVE registration/token** (confirms the `project_obri_v23` ANAT02 CAVE-token block) | very large; static repos for meshes/skeletons; synapse CSV via CAVE query | **verified portal; synapse table token-gated** |
| **4** | **Allen Cell Types Database — electrophysiology + morphology** | celltypes.brain-map.org; Gouwens et al. 2019 Nat Neurosci **10.1038/s41593-019-0417-0** (Crossref-verified) | **Measured single-neuron voltage responses** (somatic whole-cell **current-clamp** sweeps: current-injection step/ramp/noise), spike features, reconstructed morphology | Per-cell ephys ↔ morphology (and, via patch-seq, ↔ transcriptomics — row 6) | brain-map.org web + **AllenSDK** (`CellTypesCache`); Allen ToU, open | per-cell NWB sweeps (small per cell); human + mouse cortex | **verified portal/route** |
| **5** | **Allen Cell Types Database — biophysical single-neuron models** | celltypes.brain-map.org "Models → Biophysical (perisomatic / all-active)"; AllenSDK `biophysical_models` | Model **fit to** measured ephys (GLIF; perisomatic = passive dendrite/active soma; all-active = active conductances) — i.e. a published **reconstruction target already exists** | model ↔ the same cell's measured ephys (row 4) | AllenSDK download + **NEURON** to run; Allen ToU, open | per-model (small); NEURON/`.hoc`/NeuroML-ish | **verified route** |
| **6** | **Patch-seq** (same-cell ephys + morphology + transcriptomics) | Gouwens et al. 2020 Cell **10.1016/j.cell.2020.09.057** (GABAergic cortex, Crossref-verified); Scala et al. 2020 Nature **10.1038/s41586-020-2907-3** (mouse motor cortex, Crossref-verified) | **Same-cell** measured voltage response **+** morphology **+** gene expression | **YES — the strongest same-cell cross-modal link** (three modalities, one neuron) | Allen Cell Types (patch-seq subset) via brain-map/AllenSDK; Scala data via lab/GIN archive | moderate per-cell; NWB + transcript matrices | **downloadable (Allen route verified)** |
| **7** | **Detailed circuit models — Blue Brain** | Reimann/Isbister et al. 2024, "A Model of Rodent Neocortical Micro- and Mesocircuitry"; **Zenodo record 11113043** (metadata 200 this pass); eLife 99688/99693; Markram et al. 2015 Cell **10.1016/j.cell.2015.09.029** | Biophysically-detailed **SONATA** reconstruction (channels, morphologies, connectivity) — **simulated**, literature-/data-constrained, **not per-individual measured** | n/a (reference circuit, not one recorded animal) | **Zenodo (SONATA)** — note old `bbp.epfl.ch/nmc-portal` is **404 this pass**; current route is Zenodo/Dataverse | **7 files, 51,629,529,311 B (~51.6 GB)**; **license CC-BY-NC-4.0 (non-commercial)** | **verified (Zenodo)** |
| **8** | **Longitudinal same-neuron function** (for the L4/plasticity leg) | Allen Visual Behavior 2P (`s3://visual-behavior-ophys-data`, 200 this pass); Allen Visual Coding 2P (`s3://allen-brain-observatory`, 200 this pass); Marks & Goard 2021 Nat Commun **10.1038/s41467-021-25436-3**, Dryad **10.25349/D9M606 CC0**; UnitMatch, van Beest 2024 **10.1038/s41592-024-02440-1** | **Same cells re-identified across days** (optical ROI containers / probabilistic spike-unit matching) + representational **drift**; Visual Behavior adds a **learned task** | same-neuron across days (optical or ephys) — **but it is activity drift, NOT before→after synaptic-weight change** | AllenSDK + anon S3 (open, Allen ToU); Dryad CC0; Zenodo/figshare CC-BY | Marks&Goard ~14.5 GB; Allen buckets large (stream per-experiment) | **verified (carried from `EVIDENCE_longitudinal_tracking.md`, re-checked buckets)** |

**Cross-cutting MEASURED-vs-PREDICTED note (the load-bearing distinction):**
- **Functional weight is *measured* only in row 1 (Allen SynPhys)** — slice, sampled pairs.
- **Structure+function in the *same animal* is *measured* only in rows 2–3 (MICrONS)** — but there the
  weight is **EM-predicted**, the exact quantity D5 §6 and the gap analysis rule insufficient.
- **No mammalian open archive pairs a *measured* functional weight with whole-circuit in-vivo function in
  one preparation** — identical to the worm block (D5 §6; `EVIDENCE_functional_weights.md` §"Does anything
  pair…"). This species-generality is itself a finding (§4).

---

## 2. The smallest credible mammalian test of the methodology — and what is testable TODAY

RI-7 mandates "single neurons → small circuits." The **smallest credible unit** is therefore a **single
mammalian neuron**, scaling to a **small measured circuit** (a sampled synaptic pair), using the *same
ladder machinery* OBRI already built and reviewed on worm/in-silico work — **not new biology**.

### 2.1 Which reconstruction endpoints are open-data-testable today vs data-blocked

| Endpoint (RI-7 set) | Open-data testable TODAY? | Resource | Mammalian caveat |
|---|---|---|---|
| **Measured voltage response** | **YES** | Allen Cell Types CC sweeps (row 4) | somatic whole-cell; held-out across current-injection protocols |
| **Spike generation** | **YES** | Allen Cell Types spiking features (row 4) | mammalian neurons **spike** — opposite of worm L2 default (§3) |
| **Dendritic integration** | **MOSTLY BLOCKED** | — | somatic patch does **not** resolve dendritic compartments; needs dendritic patch / glutamate-uncaging / high-res imaging (sparse, not a clean open archive). Blue Brain (row 7) **simulates** it but that is not a per-individual measurement |
| **Synaptic physiology (functional weight)** | **YES** | Allen SynPhys (row 1) | **already executed cross-species — EXP-SYNPHYS01** (see 2.3) |
| **Plasticity (before→after weight change)** | **DATA-BLOCKED** | drift data (row 8) exists but is *activity* drift, not synaptic-weight before/after | no open archive pairs pre/post-learning *functional synaptic weight* on an identified mammalian synapse |
| **Held-out response prediction** | **YES (single-neuron & population)** | rows 4 (neuron), 1 (pair), 2 (visual-cortex population) | held-out sweeps / held-out pairs / held-out stimuli |

### 2.2 Mapping to the M0–M6 ladder (D5 §3)

The methodology-transfer test rides the *same rungs*, re-anchored to mammalian data:

| Rung | Mammalian single-neuron / small-circuit instantiation | Status today |
|---|---|---|
| **M0** | conductance-based single-neuron scaffold specified (NEURON / AllenSDK biophysical template) | **reachable** (row 5 ships the scaffold) |
| **M1** | a real, licensed, accessible mammalian dataset verified (≥1 inspected) | **reached this pass** (Allen SynPhys SQLite 176 MB verified; Allen Cell Types route verified) |
| **M2** | published mammalian baseline reproduced | **reachable** — **but Allen already ships fitted biophysical models (row 5), so a naive fit REPRODUCES Allen's own work** → the honest framing is **REPRODUCE-FIRST, then test what Allen's models do *not* report** (identifiability / held-out generalization) |
| **M3** | held-out mammalian reconstruction beats a simpler baseline | **reachable** (held-out CC sweeps for a neuron; held-out pairs for SynPhys) — **the target rung for a new experiment** |
| **M4** | longitudinal checkpoint — only if genuine multi-session data | **PARTIAL/contested** (row 8 gives same-neuron across-day *activity*, not synaptic-weight before/after) |
| **M5** | anatomy-to-function benchmark (does structure beat simpler baselines?) | **PARTIAL** (MICrONS rows 2–3; but weight is EM-predicted → tests the gap, cannot close it — mirrors the worm M5 result) |
| **M6** | integrated checkpoint (reconstruct + continue) | **BLOCKED** (same measurement gap as worm) |

### 2.3 One leg is already executed — EXP-SYNPHYS01 (do not re-run)

The **measured-functional-weight leg of mammalian methodology transfer is already DONE and reviewed**
(`project_obri_bio_reconstruction_gap`; `docs/bio_reconstruction_gap/BIO_RECONSTRUCTION_GAP.md` §9):
EXP-SYNPHYS01 applied OBRI's measured-vs-proxy framework to **Allen SynPhys (mouse+human cortex)** and
found a clean **structure/function dissociation** — cell-type/anatomy proxies predict *who-connects*
(connection-prob AUC **0.709**) far better than *how-strong* (strongest proxy ~7.5% of held-out log|PSP|
variance); measured STP/latency adds **rank** info (Spearman 0.32→0.57, CI-separated) but **not magnitude**.
Leakage-controlled (grouped by `experiment_id`). **This is a validated mammalian methodology-transfer
result for the synaptic-weight layer** — so the *new* work must be the **single-neuron (L2+L6) leg**, which
has not been run on mammalian data.

### 2.4 The emphasis RI-7 demands — interfaces transfer, biology does not

What transfers (and is what the test actually validates): the **shared computational interfaces** —
identity-keyed connectivity (L1), a conductance-based membrane module as a *fitting target* (L2), an
explicit **observation model** (L6: here the patch-clamp amplifier/sampling + spike-detection, the
mammalian analogue of worm Vm→Ca→GCaMP), and the **preserve-uncertainty / identifiability** discipline
(EXP-NI02/03/04: which hidden conductances are unrecoverable from a standard CC protocol). The test is
whether *that scaffold and that discipline* produce an honest, calibrated mammalian reconstruction — **not**
whether a worm equation fits a mouse neuron.

---

## 3. Mammalian differences that break naive worm→mammal transfer (why this is a real test)

These are the biology-specific layers the honest prior says will **not** transfer; they must be
re-specified per species and are the predicted failure points:

1. **Spiking vs graded.** C. elegans is **largely graded / non-spiking** (D5 L2 flag); mammalian cortical
   neurons generate **action potentials**. The L2 *default primitive inverts* (graded-default → spiking +
   active somatic conductances). A worm-tuned L2 is the wrong starting model.
2. **Dendritic computation.** Mammalian pyramidal neurons have **active dendrites** (NMDA spikes, Ca²⁺
   spikes, back-propagation, compartmentalized nonlinear integration). Worm neurons are compact and
   near-isopotential. This is a *new layer of nonlinearity* with no worm analogue — and it is the endpoint
   §2.1 marks **mostly data-blocked** (somatic patch can't see it).
3. **Receptor / channel diversity + cell-type taxonomy.** Mammalian cortex has a far larger ion-channel and
   receptor repertoire and a rich transcriptomic cell-type taxonomy (patch-seq, row 6); the worm's
   channel-family priors do not carry.
4. **Neuromodulation + glia.** Active astrocytic signaling and dense neuromodulatory control shape
   mammalian dynamics; the worm L3b "wireless" layer is a *different* object (neuropeptide draft network),
   not a drop-in.
5. **Scale.** ~10⁸ neurons (mouse) vs 302 (worm). **Whole-brain reconstruction is not on the table** — the
   mammalian track is *forced* to single-neuron / small-circuit, exactly as RI-7 scopes it. The transfer
   claim is about the *method on a unit*, never the organism.

**Consequence:** a mammalian methodology-transfer test is genuinely informative precisely because these
layers differ. If the *scaffold + identifiability discipline* still yields a calibrated, honest
single-neuron reconstruction under mammalian spiking/dendritic biology, that is real evidence the
**method** generalizes. If it silently mis-reconstructs (e.g. collapses an unidentified dendritic
conductance to one fitted value), that is the method's species-specific failure — which is itself the
deliverable.

---

## 4. Verdict

### 4.1 Is there an executable-today bounded mammalian methodology-transfer experiment on open data? **YES.**

**Named experiment — EXP-MAMM-NEURON01 (single-neuron reconstruction-methodology transfer).**

- **Hypothesis.** OBRI's reconstruction methodology (conductance-based L2 fit + explicit L6 observation
  model + EXP-NI02/03/04 identifiability/preserve-uncertainty discipline + held-out ladder) recovers a
  **mammalian single neuron's measured voltage/spiking response to held-out current-injection protocols**
  better than a simpler baseline **and** honestly flags which conductances are *unidentifiable* from the
  standard somatic current-clamp protocol — i.e. the method transfers at the **interface/identifiability**
  level even though the mammalian **L2 biology (spiking, active conductances) differs from the worm**.
- **Dataset.** **Allen Cell Types Database** somatic whole-cell **current-clamp** sweeps + reconstructed
  morphology (row 4), with the matching **Allen biophysical model** (row 5) as the published baseline.
  Patch-seq subset (row 6) available if a transcriptomic cell-type split is wanted. **All open, Allen ToU,
  AllenSDK route verified.**
- **Held-out.** Leave-out **entire current-injection protocol classes** (e.g. fit on steps, predict on
  ramp/noise) and **leave-out cells within a cell type** — not just trials. Report held-out voltage-trace
  error + spike-timing/feature error.
- **Success.** Held-out prediction beats a passive/linear and a reduced-LIF baseline (methodology adds
  value) **AND** the identifiability analysis returns *calibrated* uncertainty on hidden conductances
  (the EXP-NI02/03 d′ framework, now on mammalian cells).
- **Failure (preserved, equally valuable).** Method matches Allen's shipped model but adds nothing on
  held-out protocols (no transfer beyond reproduction); **or** it produces a tight-but-wrong fit that hides
  an unidentified active-dendritic/spiking conductance (the confidently-wrong failure mode SYNSNN03 named)
  → **a documented species-specific break of the method**, which is the honest negative RI-7 wants.
- **Compute.** CPU-tractable: AllenSDK + **NEURON**; per-cell SQLite/NWB sweeps are small; Allen SynPhys
  small DB is 176 MB. **No GPU, no bulk download** (per-cell streaming).
- **Prior-art GATE (mandatory, PRD §5).** **REPRODUCE-FIRST / MODIFY.** Allen *already ships fitted
  biophysical models* (Gouwens-era perisomatic/all-active, row 5) — a naive fit **duplicates** them. The
  non-duplicative contribution is the **identifiability + held-out-generalization + preserve-uncertainty**
  angle (which hidden params the standard CC protocol cannot resolve; how the fit generalizes across
  stimulus classes), which Allen's catalog does not report. Clear the gate as REPRODUCE-the-Allen-model-
  first, then test the uncharted identifiability/generalization question. **Owner-gated to launch**
  (design-only here).

**Plus the already-executed leg:** EXP-SYNPHYS01 (§2.3) is the **small-circuit / functional-weight**
instantiation, **done and reviewed on mammalian cortex** — so the mammalian track already has one validated
methodology-transfer result (measured weight > proxies for rank, not magnitude; structure/function
dissociation). EXP-MAMM-NEURON01 is the complementary **single-neuron** leg.

**Bounded scope reminder:** both legs are **mouse (± human slice), single units / sampled pairs**. They
test the **method**, not a worm equation, and they are **not** a human-brain generalization claim (boundary
§0.3).

### 4.2 The single biggest mammalian data block

**Co-registered MEASURED functional connection strength (synaptic *and* extrasynaptic/neuromodulatory,
release × receptor) paired with whole-circuit in-vivo function in ONE mammalian preparation.** The open
resources split it cleanly and never join it:
- **Allen SynPhys** *measures* the functional weight — but in **slice**, sampled pairs, **not** paired with
  in-vivo circuit function.
- **MICrONS** pairs structure+function in the **same animal** — but the weight is **EM-predicted**, not
  measured.
- Add the **plasticity sub-block**: no open archive pairs **before→after synaptic-weight change** on an
  identified mammalian synapse (row 8 gives *activity* drift, not weight change) → L4 stays blocked in
  mammal as in worm.

**This is the SAME block D5 §6 and D9 §7 named for the worm.** Its species-generality is the key RI-7
finding: the limiting constraint is a **measurement-specification gap, not a worm-specific artifact** —
which *strengthens* the methodology-transfer conclusion (the interfaces are what transfer; the missing
measured functional weight is what blocks *both* species) and is fully consistent with D9's "the mission is
data-limited, not model-limited."

### 4.3 Honest bottom line (the three required answers)

1. **Verified-accessible mammalian resources (today, open):** Allen Synaptic Physiology (measured weights,
   176 MB SQLite verified), MICrONS functional 2P (DANDI 000402, OPEN, ~1.35 TB), MICrONS structure
   (microns-explorer/BossDB/CAVE — synapse table token-gated), Allen Cell Types ephys+morphology+biophysical
   models (AllenSDK/NEURON), Patch-seq (same-cell tri-modal), Blue Brain rodent circuit model (Zenodo
   11113043, ~51.6 GB, **CC-BY-NC**), and same-neuron across-day function (Allen Visual Behavior/Coding,
   Marks&Goard CC0, UnitMatch).
2. **Executable bounded transfer test today? YES** — **EXP-MAMM-NEURON01** (single-neuron Allen Cell Types,
   held-out protocols + identifiability, REPRODUCE-FIRST gate, CPU-only, owner-gated to launch); and the
   small-circuit/functional-weight leg (**EXP-SYNPHYS01**) is **already done + reviewed** on Allen SynPhys.
3. **Single biggest mammalian data block:** co-registered **measured** functional connection strength paired
   with whole-circuit in-vivo function in one preparation (MICrONS has structure+function but EM-*predicted*
   weight; SynPhys has measured weight but no in-vivo circuit) — the **same species-general measurement-spec
   gap** as the worm.

**Methodology verdict (honest prior, upheld):** the method is positioned to transfer in the **interfaces,
measurement-specification, and identifiability discipline** (one leg already demonstrated cross-species in
SYNPHYS01; the single-neuron leg is executable today) but is **expected NOT to transfer in the
biology-specific layers** — mammalian spiking, active-dendritic integration, receptor diversity, and glia
must each be re-specified, and the very same measured-functional-weight block that limits the worm limits
the mammal.

---

## 5. Provenance / honesty footer

Design + verification only. **No experiment run, no model fit, no bulk download, no git commit (director
commits).** Primary-source verifications performed **2026-11-22**: Allen SynPhys S3 `synphys_r2.1_small.sqlite`
HEAD **HTTP 200**, 176,771,072 B, `application/vnd.sqlite3`; DANDI **000402** API — `embargo_status: OPEN`,
19 assets, 1,347,665,448,061 B; Crossref DOI resolves for **10.1126/science.abj5861** (Campagnola 2022),
**10.1038/s41586-025-08790-w** (MICrONS 2025), **10.1016/j.cell.2020.09.057** (Gouwens 2020 patch-seq),
**10.1038/s41586-020-2907-3** (Scala 2020 patch-seq), **10.1038/s41593-019-0417-0** (Gouwens 2019 Allen
ephys/morph), **10.1016/j.cell.2015.09.029** (Markram 2015); Zenodo record **11113043** metadata — "A Model
of Rodent Neocortical Micro- and Mesocircuitry", **CC-BY-NC-4.0**, 7 files, 51,629,529,311 B; microns-explorer.org
**200**; Allen S3 buckets `visual-behavior-ophys-data` / `allen-brain-observatory` **200**. **Flagged
honestly:** old Blue Brain `bbp.epfl.ch/nmc-portal` is **404** (use Zenodo); MICrONS synapse/annotation
tables require **free CAVE registration/token** (consistent with the `project_obri_v23` ANAT02 token block);
Blue Brain model is **non-commercial (CC-BY-NC)**; Scala 2020 data route noted but not endpoint-verified
this pass (`downloadable` only via Allen for the patch-seq subset). Measured-vs-predicted and
described-vs-downloadable-vs-verified distinctions are enforced per row (§1). Carried (not re-derived) from
prior verified OBRI docs: the EXP-SYNPHYS01 result and the longitudinal-tracking table
(`docs/bio_reconstruction_gap/`). This is a **research/validation framework**: the mammalian track tests the
reconstruction **methodology on single neurons / small circuits**, explicitly **not** worm biology and
**not** a human-brain generalization claim.
