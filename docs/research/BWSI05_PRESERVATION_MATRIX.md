# BWSI-05 — Preservation & Information Loss: the preservation information matrix

**OBRI / BWSI Phase II experiment EXP-BWSI05 (P0).** Literature review + synthesis. 2026-11-17.
Evidence log: `experiments/EXP-BWSI05/preservation_sources.json` (27 sources, all DOIs verified via
Crossref on 2026-11-17). Addresses PRD §5 / directive Q3.

> **Honesty boundary (load-bearing, read first).** This is a synthesis of the **EXTERNAL literature**.
> It establishes what cited studies demonstrate, **NOT an OBRI biological result**. No OBRI claim of
> biological validity. **No mind-upload / "captured a memory" / "read a brain's weights" claim.**
> Governing rule, enforced in every cell: **do NOT infer memory preservation from preservation of
> visible synapses.** **Structural preservation is NOT functional-information preservation** — the two
> are kept in separate columns throughout. A lack of biological measurements is an explicit limitation,
> not a gap to paper over.

---

## 0. The one-sentence headline

Across every validated preservation method, the literature demonstrably recovers **connectivity,
synapse morphology, and (with the right chemistry) molecular IDENTITY/COUNT** of selected species — but
**no published method demonstrates recovery of the FUNCTIONAL synaptic weight, release probability, or
plasticity/learning state from preserved tissue**; the structure→function link exists only as a
*living-tissue correlation* (spine volume ↔ AMPA current; receptor count ↔ postsynaptic strength) that
has **never been shown to survive preservation and be read back out of the SAME synapse**.

---

## 1. How to read the matrix

- **State-variables (rows)** map to the BWSI candidate-checkpoint fields: connectivity; synapse
  morphology/size; release machinery (vesicles / active zone); postsynaptic density + receptors;
  dendritic morphology; molecular / plasticity state; intrinsic-excitability substrate; **and, called
  out separately, the FUNCTIONAL synaptic weight / release probability / plasticity state.**
- **Methods (columns):** chemical fixation + EM; resin embedding + molecular (array tomography / ExM /
  immunogold); cryo-fixation / HPF / vitrification; aldehyde-stabilized cryopreservation (ASC);
  correlative functional→structural (CLEM / functional connectomics).
- **Each cell:** *what is demonstrably measurable* · *resolution* · *evidence quality (A/B/C/D)* ·
  **UNKNOWN / not-demonstrated**. Evidence quality: **A** peer-reviewed primary on-topic; **B** primary
  but partial/older; **C** review/methods; **D** preprint (existence verified, not peer-reviewed).
- Source IDs (S01–S27) index `preservation_sources.json`.

---

## 2. Preservation information matrix (state-variable × method × capability × evidence)

### Row A — Connectivity (which neuron contacts which; synapse existence/location)

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| Chemical fixation + EM | Dense, saturated wiring + synapse locations (S22,S23); **human** fragment (S24) | ~4 nm | A | Fixation collapses ECS ~6× and distorts glial coverage/geometry (S02) — connectivity robust, surrounding geometry biased |
| Resin + molecular (AT/ExM) | Synapse location via synapsin puncta (S05); synapse counts at scale (S08) | ~60–200 nm | A | Molecular puncta ≠ functional connection weight |
| Cryo / HPF / vitrification | Near-native membrane geometry, true ECS (S02); native cleft complexes (S14) | nm / near-native | A | Not scaled to whole-brain connectomes; no molecular ID (S14) |
| ASC | Connectome structural continuity claimed across whole organ (S01; preprints S25,S26) | EM sampled | A/D | Whole-organ claim is sampled; functional continuity NOT shown |
| CLEM / functional-connectomics | Connectivity **co-registered with in-vivo cell function** at ~0.5 B synapses (S19,S20,S21) | EM + cell-level function | A | Function is CELL-level; per-synapse weight still inferred, not measured |

**Verdict: WELL-PRESERVED-AND-MEASURABLE (structure).** Connectivity is the most robust row. Caveat:
geometry around the wire is fixation-biased (S02).

### Row B — Synapse morphology / size (spine head/neck, PSD area, bouton)

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| Chemical fixation + EM | Spine/PSD volumetry; same-axon spine-pair precision (S13,S23) | nm | A | Spine neck/geometry differs cryo-vs-chem (S03); morphology is prep-dependent |
| Resin + molecular | Synapse-scale geometry of labeled structures (S08) | ~60 nm | A | Label geometry, not full morphology |
| Cryo / HPF / vitrification | Near-native spine morphology; chem-fix artifacts identified (S03) | nm | A | Not whole-brain scalable |
| ASC | Ultrastructure-level morphology in sampled regions (S01,S25) | EM | A/D | Quantitative morphometric fidelity vs antemortem not established |
| CLEM | Morphology of functionally-imaged cells' synapses (S19–S21) | nm | A | — |

**Verdict: STRUCTURALLY-PRESERVED-BUT-PREP-DEPENDENT.** Measurable, but the morphology *value* shifts
with method (S02,S03), and morphology is used as a *weight proxy* only via an unverified mapping (Row H).

### Row C — Release machinery (synaptic vesicles, docked pool, active zone)

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| Chemical fixation + EM | Vesicle clouds, AZ outline (S23) | nm | A | Chem fixation causes exocytotic artifacts; alters docked-pool counts (S02) |
| Cryo / HPF | Near-native AZ, **more docked vesicles** than chem fix (S02); AZ filaments | nm | A | A static snapshot only |
| HPF + time-resolved (flash-/zap-and-freeze) | Vesicle fusion/docking **dynamics** at ms resolution (S15,S16,S17) | nm, ms | A | **Requires LIVE optogenetic triggering** — impossible in a resting preserved brain |
| Vitrification | Native vesicle/cleft density (S14) | near-native | A | No molecular ID |
| ASC | Vesicles present in ultrastructure (S01) | EM | A/D | Functional releasability not shown |

**Verdict: STRUCTURALLY-PRESERVED, FUNCTIONALLY-TRANSIENT → NOT-DEMONSTRATED for weight.** Zap-and-freeze
shows docked-vesicle number is a **transient** state that refills on ms timescales (S17): the docked
count in any static preservation reflects *the instant of freezing*, not a stable stored release
probability. **Release probability is not recoverable from static preserved tissue** (S15–S17).

### Row D — Postsynaptic density + receptors

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| Chemical fixation + EM | PSD thickness/area | nm | A | PSD thickness changes with **fixation delay**: +70% CA1, +90% cortex, +23% Purkinje (S04) — a fixation/agonal artifact |
| SDS-FRL immunogold (cryo-replica) | **AMPA receptor NUMBER per synapse**, ~1 gold/receptor, ~90–100% efficiency (S11) | ~20–30 nm | A | Receptor COUNT ≠ efficacy: no phospho-state, TARP/auxiliary, open-prob, desensitization |
| Resin + molecular (AT / ExM / MAP) | Presence/location of PSD proteins, multiplexed (S05,S07,S09) | ~60 nm | A | Epitope- and antibody-dependent retention; amount ≠ function |
| Cryo-ET | Near-native PSD nanoblock sub-architecture (S18) | nm, near-native | A | No molecular identity assignment; no weight |
| ASC | PSD present in ultrastructure (S01) | EM | A/D | Functional/phospho state not shown |

**Verdict: receptor COUNT is the strongest structural proxy for the postsynaptic weight component
(STRUCTURALLY-PRESERVED-AND-MEASURABLE) — but it is ONE factor of the weight, and the PSD structural
state is itself corrupted by fixation delay / agonal interval (S04).** Functional efficacy
NOT-DEMONSTRATED from preserved tissue.

### Row E — Dendritic morphology

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| Chemical fixation + EM | Full dendritic arbor, branch geometry (S23,S24 incl. human) | nm | A | Membrane wrinkling/shrinkage artifacts vs cryo (S02) |
| Cryo / HPF | Near-native membrane curvature (S02) | nm | A | Not whole-arbor scalable |
| ASC | Arbor continuity (S01) | EM | A/D | — |

**Verdict: WELL-PRESERVED-AND-MEASURABLE (structure).** Dendritic *geometry* is reliably recoverable;
its *electrotonic/active-conductance* consequences are an intrinsic-excitability unknown (Row G).

### Row F — Molecular / plasticity state (protein identity, phosphorylation, learning tags)

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| Array tomography | Multiplexed protein IDENTITY/location on one section (S05) | ~sub-200 nm | A | Epitope loss; no phospho/conformational state; identity ≠ activity |
| ExM / proExM / MAP | Retained protein POSITION/IDENTITY; proteome-scale retention (S06,S07,S09); human (S09) | ~60 nm | A | Denaturation removes conformation; labels chosen a priori |
| SDS-FRL | Receptor molecular ID + count (S11) | 20–30 nm | A | Single-antigen; no functional state |
| Cryo-ET / vitreous | Native molecular DENSITY, no identity (S14,S18) | near-native | A | Cannot NAME molecules or read modification state |
| ASC | Aldehyde crosslinks proteins in place (S01) | — | A/D | Crosslinking/denaturation destroys native activity; **plasticity/phospho state retention NOT demonstrated** |

**Verdict: molecular IDENTITY/LOCATION = STRUCTURALLY-PRESERVED-AND-MEASURABLE (label-dependent);
molecular FUNCTIONAL/plasticity STATE (phosphorylation, CaMKII autophosphorylation, conformational
activity) = NOT-DEMONSTRATED by any preservation method reviewed.** Note S04: the dynamic PSD protein
complement (CaMKII etc.) reorganizes on the timescale of fixation itself.

### Row G — Intrinsic-excitability substrate (ion-channel density/distribution, operating points)

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| SDS-FRL / immunogold | Channel protein localization/number (method generalizes from S11) | 20–30 nm | A/B | Channel COUNT ≠ conductance/gating/modulation state |
| ExM / AT | Channel protein location if labeled (S05,S07) | ~60 nm | A | Functional conductance not readable |
| All structural methods | — | — | — | Membrane potential, resting operating point, phospho-modulation of channels: **irreversibly lost at death/fixation** |

**Verdict: NOT-DEMONSTRATED (function); at best channel protein IDENTITY/LOCATION is measurable.** The
cell's *operating point* (Vm, modulatory tone, channel gating state) is a dynamic variable with **no
static structural correlate shown to survive preservation.**

### Row H — FUNCTIONAL synaptic weight / release probability / plasticity state  *(the decisive row)*

| Method | Demonstrably measurable | Resolution | Ev. | UNKNOWN / not-demonstrated |
|---|---|---|---|---|
| ANY chemical fixation + EM | **Nothing functional directly.** Weight is *inferred* from spine/PSD volume via the Matsuzaki living-tissue correlation (S12), used by S13 to estimate ~4.7 bits of weight precision | — | A (for the structural measurement); inference is assumption-laden | The size↔strength mapping is a LIVING-tissue correlation (S12) **never shown to survive fixation**; S13 explicitly *assumes* it |
| SDS-FRL | Receptor count — one COMPONENT of postsynaptic weight (S11) | 20–30 nm | A | Not release prob, not net efficacy, not plasticity state |
| CLEM / functional-connectomics | Function measured **before** preservation at CELL level (S19,S20,S21) | — | A | **Per-synapse functional weight is NOT measured even here** — function is cell-level, structure is synapse-level; the gap is unclosed |
| Cryo / HPF / vitrification / ASC | Near-native structure (S02,S14,S18,S01) | nm | A/D | Zero functional-weight readout |

**Verdict: NOT-DEMONSTRATED by any method.** No reviewed study recovers a synapse's functional weight,
release probability, or plasticity/learning state from preserved tissue and validates it against that
synapse's prior living function. This is the central gap of the entire matrix. (The experiment that
*would* close it is BWSI-06's design task — measure alive, preserve the SAME synapse, re-identify, infer,
compare to withheld recordings; **no such study exists in this review.**)

---

## 3. Classification of state-variables (the requested headline)

**(i) Well-preserved-AND-measurable (structure, high confidence):**
- **Connectivity** (Row A) — S22,S23,S24 (incl. human).
- **Dendritic / synaptic / spine morphology** (Rows B,E) — robust, *but prep-dependent values* (S02,S03).
- **Molecular IDENTITY and location** of selected, label-anchored species (Row F) — S05,S07,S09.
- **Receptor NUMBER per synapse** (Row D) — S11, the single strongest structural proxy for a weight
  *component*.

**(ii) Structurally-preserved-BUT-functionally-unknown:**
- **Synapse size as a weight proxy** — measurable, but the size→weight mapping is a living-tissue
  correlation (S12) that is (a) scattered and (b) never validated to survive preservation (S13 assumes it).
- **PSD** — measurable, but its state is corrupted by fixation delay / agonal interval (S04).
- **Vesicle / active-zone structure** — measurable, but the functionally-relevant docked-pool state is
  **transient** (S17) and the structure is a frozen instant, not a stored release probability.
- **Molecular functional state** (phospho/conformation) — the *protein* is retained, its *activity state*
  is not demonstrated.

**(iii) Not-demonstrated (no method recovers it from preserved tissue):**
- **Functional synaptic weight / net efficacy** (Row H).
- **Release probability** (Rows C,H) — requires live triggering (S15–S17).
- **Plasticity / learning state** (eligibility traces, CaMKII autophosphorylation as a *functional* tag).
- **Intrinsic-excitability operating point** (Row G) — Vm, gating, neuromodulatory tone.

---

## 4. Cross-cutting findings (method-level)

1. **The most common method is the most distorting for geometry.** Aldehyde chemical fixation — the
   basis of nearly every connectome, including the human H01 fragment (S24) — collapses extracellular
   space ~6×, enlarges glia, and alters docked-vesicle counts relative to cryo-fixation (S02), and
   perturbs dendritic membrane geometry (S02,S03). Connectivity survives; fine geometry is biased.
2. **Peri-mortem / fixation-delay interval is a confound for weight proxies.** PSD thickness — a
   candidate weight proxy — increases 23–90% with fixation delay (S04). Any post-mortem human structural
   readout inherits an agonal-interval artifact on exactly the structures proposed as weights.
3. **The functionally decisive variables are transient, not stored.** Docked-vesicle number refills on
   ms timescales (S17); release/endocytosis intermediates are only visible via live-triggered
   flash/zap-and-freeze (S15,S16). A resting preserved brain exposes none of this.
4. **"Near-native" cryo methods trade molecular identity for geometry, and are not scalable.** Vitreous
   cryo-EM/cryo-ET give the least-artifact structure (S14,S18) but assign no molecular identity and do
   not scale to whole organs; even they carry mechanical artifacts (compression, crevasses — S27).
5. **Molecular retention is real but partial and identity-only.** Array tomography, proExM, and MAP
   retain protein *identity and position* (S05,S07,S09) — but for pre-selected, antibody-accessible,
   non-phospho-resolved species, and amount/location is not efficacy.
6. **Receptor count is the best structural→weight bridge that exists** (S11) — and it is still only one
   multiplicative factor of synaptic strength, with no release-side or modulatory-state information.
7. **Even state-of-the-art alive→preserved co-registration stops at the cell.** Bock 2011, Lee 2016, and
   MICrONS 2025 (S19–S21) measure function *before* preservation, but at cell resolution; **no study
   measures a single synapse's functional weight, preserves it, and reads that weight back.**
8. **ASC and whole-organ preservation** (S01; preprints S25,S26) are validated for *structural
   connectome continuity* only; functional-information or memory preservation is **not** among the
   demonstrated claims — the BPF prizes were explicitly for structure, in animals, not human, not memory.

---

## 5. Known unknowns (required section)

**The single biggest unknown — and the governing one:** *Does ANY preservation method retain the
FUNCTIONAL synaptic weight / release probability / plasticity state, as opposed to only structure?*
**Answer from the literature: not demonstrated for any method.** Everything downstream follows.

Specific open gaps for biological-weight recovery:

- **U1 — Size↔weight mapping survival.** The spine-volume↔AMPA-current correlation (S12) is the load-
  bearing assumption behind every "weights from structure" claim (S13), yet no study shows it survives
  fixation and reads back on the SAME synapse. Scatter in the living correlation alone bounds achievable
  precision; preservation can only degrade it.
- **U2 — Release-side weight.** Release probability / vesicle-pool functional state has **no demonstrated
  static structural correlate**; the relevant states are transient (S15–S17). Even a perfect static
  structure omits the presynaptic half of the weight.
- **U3 — Molecular FUNCTIONAL state vs identity.** Phosphorylation (e.g. CaMKII autophosphorylation as a
  memory tag), receptor conformational/open state, auxiliary-subunit modulation: retained-protein methods
  (S05,S07,S09) show *identity/location*, not *activity state*. Whether the plasticity STATE is chemically
  stabilized by any method is unknown; aldehyde crosslinking plausibly destroys native activity.
- **U4 — Agonal/peri-mortem corruption.** How much of the measured structural state (esp. PSD, vesicle
  docking, ECS) is antemortem signal vs death/fixation artifact (S02,S04) is unquantified for human tissue.
- **U5 — Intrinsic-excitability operating point.** Vm, channel gating, neuromodulatory tone (Row G) have
  no shown static correlate; whether they matter for reconstructing learned behavior is a BWSI-07 question,
  but their preservability is simply **not addressed** by any structural method.
- **U6 — Human validation.** The only human-scale data (S24) is structure-only, from surgical/agonal
  tissue, with no functional characterization. Animal CLEM (S19–S21) is cell-level. There is **no human
  alive→preserved synaptic-weight validation and none is logistically near.**
- **U7 — Same-synapse functional ground truth.** No study in this review performs the decisive test:
  measure function alive → preserve → re-identify the SAME synapse → infer weight → compare to withheld
  recording. This is exactly BWSI-06's design target; its absence is itself a finding.

---

## 6. Honest framing & limitations

- This review establishes **what the external literature demonstrates about preservation**, not any OBRI
  biological result. **Structural preservation ≠ functional-information preservation** is enforced in
  every cell; the two never share a column.
- The rule *"do not infer memory preservation from visible-synapse preservation"* is not a stylistic
  caution here — it is the matrix's empirical conclusion: visible synapses are robustly preserved, and
  their functional weights are **not demonstrably recoverable** by any reviewed method.
- **No mind-upload claim. No "a preserved brain's memories/weights have been read" claim.** The BPF/ASC
  results preserve *structure*; the connectome→memory inference is a hypothesis, not a demonstrated result.
- **Attribution note (S01), RESOLVED (director, 2026-11-17):** both authoritative indexes agree on the
  byline — **PubMed PMID 26408851 and Crossref both list "Song A, Fahy GM" (Cryobiology 71(3):448–458,
  2015)** — so this is *not* a Crossref-only metadata error. OBRI cites it by the primary-source byline
  **Song A & Fahy GM (2015)**; note only that some secondary/popular sources use the older
  "McIntyre & Fahy" attribution for the same ASC/Brain-Preservation-Prize work. (I did not override the
  indexed authorship toward the secondary attribution — doing so would contradict both primary sources.)
- **Preprints (S25,S26)** are quality **D**: existence/DOI verified, claims **not peer-reviewed**.
- Quantitative numbers quoted (ECS ~6× (S02); PSD +70/90/23% (S04); ~4.7 bits (S13); receptor labeling
  ~90–100% (S11)) are tagged VERIFIED-from-record where taken from the fetched abstract/record; any
  deeper in-text value should be re-checked against the full text before citation.

---

## 7. Source accounting

- **Total: 27 sources. VERIFIED (DOI confirmed via Crossref 2026-11-17): 27. PENDING: 0.**
- By evidence quality: **primary peer-reviewed (A): 23** (S01–S09, S11–S24) · **review/methods (C): 2**
  (S10 Wassie review, S27 Dubochet methods) · **preprint, not peer-reviewed (D): 2** (S25, S26). B: 0.
- Two sources are **living-tissue** (S12 calibration) or **CLEM** (S19–S21, function-before-preservation):
  they are the closest the field comes to structure↔function linkage, and they stop at cell level.
- No DOIs, numbers, or sources were invented. Where a value could not be confirmed beyond the record, it
  is marked VERIFIED-from-record or flagged for re-check. Full 10-field schema per source in
  `experiments/EXP-BWSI05/preservation_sources.json`.
