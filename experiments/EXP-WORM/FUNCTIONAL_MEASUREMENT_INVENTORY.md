# EXP-WORM — Targeted Functional-Measurement Inventory for Constraining C. elegans Connection Properties

**Campaign:** P0 Digital Worm · targeted intelligence pass (CPU, research/verification only — does NOT touch C-GPU or A-track runs).
**Date:** 2026-11-23 · **Author:** OBRI Scientific-Intelligence agent.
**Question (owner-directed):** Can EXISTING public data constrain the FUNCTIONAL properties — sign / gain / conductance / neurotransmitter identity / receptor-mediated effect — of even a SUBSET of C. elegans connections, BEFORE assuming all such measurements must be newly collected? And is there a **well-measured small circuit** usable as an independent validation target for the digital worm?
**Payoff sought:** a verdict on existing-vs-new, and ideally a "CeNGEN/expression can constrain sign for a subset" finding.

**Relation to prior work (NOT duplicated — read, then extended):** the broad review (`docs/ri/CELEGANS_ATLAS.md`, `D1/D4/D5`, `experiments/EXP-WORM/D2_MISSING_MECHANISMS.md`) established the convergent "anatomy under-predicts function" conclusion and the P/M/D classification. It catalogs CeNGEN and the neuropeptide connectome as *expression substrates* and lists count-based weights / per-cell ephys as **D (measurement-blocked)**. This doc does the thing those docs did NOT: a **source-by-source inventory of datasets that directly measure or directly constrain functional connection properties**, ranked by how much of the gap they actually close, with the explicit small-circuit-validation-target test.

**Evidence tiers:** **[PR]** peer-reviewed · **[PP]** preprint · **[DS]** dataset/portal · **[SW]** software/model repo. **[MEASURED]** = an experimental value; **[INFERRED]** = derived from expression+rule, not directly measured.
**Access date for web checks:** 2026-11-23. **DO NOT COMMIT** (director commits). No outreach / purchase / bulk download / publication.

---

## 0. The functional-property ladder (what each class of connection parameter needs)

The worm model's missing functional parameters, ordered from cheapest-to-constrain to genuinely-blocked:

| Param the model needs | What measurement constrains it | Directly measured? |
|---|---|---|
| **Synapse SIGN** (excit/inhib) | presyn NT identity × postsyn ionotropic-receptor identity | **Partially — inferable now** (this doc's key finding) |
| **Per-cell / per-class conductances** (`C, Gl, Vth`, channel set) | patch-clamp / voltage-clamp of identified neurons | **Yes, for ~a dozen named classes** (small subset) |
| **Graded release / I–O nonlinearity** | voltage-clamp I–V + synaptic current recordings | Partially, same small subset |
| **Pairwise functional GAIN / strength** | optogenetic stim→response, or paired recordings | **Only the Randi atlas (first-hop), already used** |
| **Per-edge measured conductance (3709 edges)** | per-synapse physiology that does not exist at scale | **No — genuinely new-measurement** |

---

## 1. Ranked inventory — source → property → coverage → accessibility → can it constrain the model?

Ranked by **how much of the functional gap it closes for how much of the circuit, using data that already exists.**

| Rank | Source (ID) | Functional property measured/constrained | Neurons/connections covered | Access / license | Constrains which model param? | Small-circuit validation target? |
|---|---|---|---|---|---|---|
| **1** | **Fenyves et al. 2020** [PR] `10.1371/journal.pcbi.1007974`, PMID 33347479, PMC7785220 | **Synaptic SIGN (excit/inhib) inferred from presyn-NT × postsyn-ionotropic-receptor expression** | **~3,638 ionotropic chemical connections / ~20,589 synapses** (Glu, ACh, GABA systems) across the hermaphrodite connectome | Open (PLoS CC-BY); tool `EleganSign.linkgroup.hu`; method + tables public | **SIGN of a large connection subset** — replaces the current crude GABA-only sign-split with a receptor-grounded, per-edge sign prediction for the three fast-transmitter systems | Partially — provides the sign layer *for* any small circuit below |
| **2** | **CeNGEN — Taylor et al. 2021** [PR] `10.1016/j.cell.2021.06.023`; portal cengen.org (CengenApp), GEO **GSE136049** | **Per-neuron-class expression of NT-synthesis genes AND ionotropic/metabotropic receptor genes** (the substrate under rank 1) | **All 118 neuron classes**, thresholded (levels 1–4); receptor families incl. GluCl (`avr-14/15`, `glc-*`), GABA-A (`unc-49`), nAChR, and metabotropic GPCRs | Open portal + downloadable thresholded matrices; peer-reviewed | **SIGN (via rank-1 rule) + a qualitative GAIN prior** (receptor presence/absence; metabotropic → slow/modulatory flag). Metabotropic expression also flags which "chemical" edges are NOT fast ionotropic | Enables per-circuit sign/receptor assignment |
| **3** | **Hobert-lab complete NT atlas — Wang/Hobert et al. 2024** [PR] eLife `10.7554/eLife.95402`, PMID 39422452, PMC11488851 (+ trilogy: GABA Gendrel 2016 `10.7554/eLife.17686`; ACh Pereira 2015; Glu Serrano-Saiz) | **Neurotransmitter IDENTITY per neuron** (Glu, ACh, GABA + monoamines 5-HT/TA/OA), knock-in reporters — the presyn half of sign | **>90% of all neurons**, both sexes; the most complete NT map of any animal | Open (eLife CC-BY); hobertlab.org/neurotransmitter-map; wormatlas table | **SIGN (presyn determinant)** — upgrades the model's GABA(−)/else(+) hack to a measured transmitter per cell, incl. which cells are monoaminergic (modulatory, not fast) | Provides presyn NT for any circuit |
| **4** | **Nicoletti et al. 2019** [PR] `10.1371/journal.pone.0218738`, PMC6602206 + **Nicoletti et al. 2024 models** [SW] ModelDB 2017403 (16 ion channels, ~175 params) | **Per-cell CONDUCTANCES / channel kinetics** (Hodgkin-Huxley-style, built from recorded C. elegans currents + channel expression) | **Identified classes: AWCon, RMD, RIM, AFD, AIY, AWB, URX, RIS** (+ motor VA/VB/VD, AVA in 2024 extensions) — a **small named subset** | Open papers; ModelDB code downloadable | **Per-class `{C, Gl, channel set, I–V nonlinearity}`** for exactly these cells — the coarse per-class electrophysiology split that D2 called P-but-mostly-blocked is **partially already built** for a handful of cells | **Yes — strong**: ready-made conductance models for specific named neurons |
| **5** | **Goodman/Lockery & lineage patch-clamp** [PR] (Goodman 1998 ASER `10.1016/S0896-6273(00)81014-4`; Lockery-Goodman whole-cell method; Mellem/Maricq AVA/AVD glutamate-receptor currents; Liu/Lindsay RMD/AWA bistability) | **Measured membrane properties / active currents / synaptic receptor currents** of identified neurons | **~15–20 identified classes** recorded across the literature (sensory ASER/AWA/ASH, command AVA/AVD, motor RMD, muscle NMJ) | Open papers; values in text/figures, not a single unified dataset | **Conductances + the "C. elegans neurons are largely non-spiking, graded, near-isopotential" constraint** that validates the model's graded form; AVA/AVD glutamate-receptor currents give measured sign+gain for those edges | Feeds ranks 4 and the circuits below |
| **6** | **Randi/Leifer signal-propagation atlas 2023** [PR] `10.1038/s41586-023-06683-4` = DANDI 001075 (ALREADY USED by OBRI) | **Pairwise FUNCTIONAL strength/sign** (optogenetic single-neuron stim → whole-brain Ca response) | ~23,433 stim→response identified pairs, but **first-hop-concentrated**; immobilized, Ca (not spikes) | CC-BY, locally-verified (SNSR-01/02) | **GAIN/sign of directly-driven edges** — but OBRI already found it beats stimulus-only only at first hop (SNSR-02 bounded-negative). The *unique* measured pairwise functional dataset; no larger-scale optogenetic-connectivity alternative exists | Itself the closest thing to a functional-connectivity benchmark |
| **7** | **Neuropeptide connectome — Ripoll-Sánchez 2023** [PR] `10.1016/j.neuron.2023.09.043` | Biochemically-grounded ligand→receptor pairs; edges INFERRED from co-expression | 31,417 draft wireless edges | Open | Modulatory layer; D2 ruled it premature for locomotion. **Not a fast-sign/gain source** | No |

**Beyond-Randi optogenetic functional connectivity (owner item 4): essentially none at scale.** The Randi atlas is the *only* systematic measured pairwise-functional dataset. Other functional-connection measurements are **targeted single-pair/small-circuit** studies (AFD→AIY, ASH escape, AWC→AIB/AIY), not a competing whole-brain functional atlas. This is an honest negative: the pairwise-gain layer beyond Randi is genuinely new-measurement territory.

---

## 2. The high-value finding — CeNGEN receptor expression CAN constrain sign for a subset (confirmed)

The owner flagged "a CeNGEN receptor-expression-can-constrain-sign-for-a-subset finding would be high-value." **It exists and is already peer-reviewed as a connectome-scale method:**

- **Fenyves et al. 2020 (PLoS Comput Biol)** [PR] takes (presyn NT identity from the Hobert maps) × (postsyn ionotropic receptor expression from CeNGEN-class data) and predicts **synaptic polarity for ~3,638 ionotropic connections / ~20,589 synapses** across the chemical connectome, for the glutamatergic, cholinergic and GABAergic systems — demonstrating a balanced E:I ratio and shipping an open tool (EleganSign). This is **not** OBRI's current crude "GABA = −1, else +1" per-neuron hack (`closedloop/connectome_ns.py:77-81`); it is a **per-edge, receptor-grounded sign assignment**.
- **Mechanism of constraint:** sign is set by the *postsynaptic receptor*, not just the transmitter — e.g. ACh onto a nicotinic receptor (`acr-*`, `unc-29`) is excitatory, but ACh onto an inhibitory ACh-gated chloride channel is inhibitory; glutamate onto GluCl (`avr-14/15`, `glc-*`) is **inhibitory** while glutamate onto a cation receptor is excitatory. CeNGEN's per-class receptor expression therefore disambiguates sign per connection where the transmitter alone cannot.
- **Honest limits:** (i) sign only, **not gain/conductance** — it does not set synaptic weight magnitude; (ii) covers **ionotropic fast transmission**; metabotropic/monoaminergic edges are flagged, not signed; (iii) a **predicted** sign from co-expression + a rule, **[INFERRED]** not **[MEASURED]** — it inherits any CeNGEN threshold and receptor-functional-annotation error, and assumes the receptor's chloride-vs-cation selectivity is correctly annotated. But it is a **testable, published, open, connectome-scale sign layer** — a genuine upgrade over the current model and far cheaper than new measurement.

---

## 3. Is there a well-measured small circuit usable as an independent validation target?

Two real candidates, with an honest read on each:

**(A) AFD → AIY thermotaxis dyad — best-measured, but sign is state-dependent (hard target).**
- Measured: AFD thermosensory Ca dynamics, AIY Ca responses, and the finding that **AFD→AIY signalling switches excitatory↔inhibitory as a function of AFD intracellular Ca** (Luo et al. PNAS 2014 `10.1073/pnas.1315205111`; eNeuro 2020). Optogenetic AIY manipulation ties AIY activity to forward-run bias — i.e. there is a **measured behavioral readout** closing the loop.
- As a validation target: **functionally rich and independently measured** (sign, calcium dynamics, behavioral output all exist), which is exactly what a validation target needs. BUT the **sign is not static** — it is a calcium-gated switch — so a constrained forward model must reproduce a *nonlinearity*, not just a fixed sign. High-value but non-trivial.

**(B) Nicoletti conductance-model neurons (AWCon, RMD, RIM, AFD, AIY, AWB, URX, RIS) — best for the conductance layer.**
- These already have **ephys-constrained Hodgkin-Huxley models** (rank 4) — i.e. the per-cell biophysics the whole-worm model lacks is **already built and open** for these specific cells. A small circuit assembled from AFD+AIY (overlap with A) with Nicoletti conductances + Fenyves/Hobert sign + CeNGEN receptors would be constrained on **all four** functional axes (NT identity, receptor/sign, conductance, and — for AFD→AIY — a measured functional response) from existing data alone.

**Verdict on a validation target:** **Yes — the AFD/AIY thermotaxis microcircuit is a viable, well-measured independent validation target**, uniquely because it is the one small circuit where NT identity (Hobert), receptor/sign (CeNGEN+Fenyves), per-cell conductances (Nicoletti), measured neural responses (Ca imaging), AND a behavioral readout (optogenetic AIY→run-bias) all exist in open literature. Its one complication — the Ca-gated sign switch — is itself a measured, falsifiable prediction the forward model must reproduce, which strengthens rather than weakens it as a discriminating test.

---

## 4. Answers to the five owner questions (concise)

1. **NT identity (sign, presyn half):** **Hobert complete NT atlas (eLife 2024, >90% of neurons, both sexes)** — far beyond cect's GABA-vs-non-GABA; gives measured transmitter per cell incl. monoamines. **Accessible, open.**
2. **Receptor expression (sign + gain of specific connections):** **CeNGEN (Taylor 2021), all 118 classes, thresholded, incl. ionotropic + metabotropic receptors.** Open, downloadable (GSE136049) + CengenApp. **Yes — it lets one infer functional sign for a subset** via Fenyves' published rule; gain only qualitatively (receptor presence/metabotropic flag).
3. **Electrophysiology (conductances):** **Nicoletti 2019/2024 ephys-constrained HH models for ~8 named classes** + the Goodman/Lockery/Maricq patch-clamp literature (~15–20 classes). A **small named subset**, but real and open — the per-cell biophysics is *not* entirely blocked for these cells.
4. **Optogenetic functional connectivity beyond Randi:** **essentially none at scale** — Randi is the unique measured pairwise-functional atlas; other data are targeted single-pair studies. Honest negative.
5. **A measured small circuit:** **Yes — AFD/AIY thermotaxis** (sign+dynamics+behavior all measured), optionally extended with Nicoletti conductances; the strongest existing independent validation target.

---

## 5. Single most promising existing source + honest existing-vs-new verdict

**Single most promising existing source for constraining a SUBSET of connections:**
> **Fenyves et al. 2020 (PLoS Comput Biol, `10.1371/journal.pcbi.1007974`) built on CeNGEN receptor expression (Taylor 2021) + the Hobert NT atlas (eLife 2024).** Together they constrain **synaptic SIGN for ~3,638 ionotropic connections (~20,589 synapses)** — the single largest subset of functional connection properties recoverable from *existing, open, peer-reviewed* data, and a direct, testable upgrade to the model's current GABA-only sign hack. It is the concrete realization of the "CeNGEN receptor expression can constrain sign for a subset" high-value outcome.

**Honest existing-vs-new verdict (the property ladder, decided):**
- **SIGN — mostly EXISTING.** Receptor-grounded sign for the three fast-transmitter systems (~3,638 edges) is available *now* from Fenyves+CeNGEN+Hobert. This is more than D2 credited (D2 treated sign as only the coarse GABA split). **This is the real win of this pass.** Caveat: it is **[INFERRED]** (expression+rule), not per-edge **[MEASURED]**, and excludes metabotropic/peptidergic edges.
- **CONDUCTANCES — PARTIALLY EXISTING.** Per-cell biophysics exists for ~8–20 named classes (Nicoletti, Goodman/Lockery lineage) — enough for a small validation circuit, **not** for all 302 cells.
- **GAIN / per-edge functional WEIGHT — genuinely NEW-MEASUREMENT.** No existing dataset gives measured synaptic *strength* per edge beyond Randi's first-hop optogenetic responses (which OBRI already found insufficient, SNSR-02 bounded-negative). The 3709-edge conductance map remains the binding constraint and is new-measurement territory.

**Net:** the earlier "it's all new measurement" default is **too pessimistic for sign and for a small-circuit conductance target, but correct for per-edge gain.** Existing data can **(a) replace the crude sign layer with a receptor-grounded one for thousands of edges**, and **(b) fully constrain a small validation circuit (AFD/AIY) on NT, receptor/sign, and conductance**. It **cannot** supply measured per-edge functional weights at connectome scale — that genuinely requires new measurement, confirming the new-measurement case *specifically for gain*, while materially softening it for sign. A valid, evidence-grounded "some is available (sign + a small circuit), the rest confirms the new-measurement case (gain)" verdict.

---

## 6. Provenance / honesty footer
Research/verification only; no code changed, no sim run, no bulk data downloaded, no commit (director commits this md). All consequential IDs verified this pass from primary sources: Fenyves PMID 33347479 / DOI `10.1371/journal.pcbi.1007974` (Crossref + NCBI eutils); Hobert NT atlas eLife 2024 PMID 39422452 / PMC11488851 / DOI `10.7554/eLife.95402` (NCBI esummary); Nicoletti 2019 DOI `10.1371/journal.pone.0218738` / PMC6602206 (Crossref); CeNGEN Taylor 2021 `10.1016/j.cell.2021.06.023` (cengen.org checked). Does NOT duplicate `CELEGANS_ATLAS.md` / `D2_MISSING_MECHANISMS.md` — it adds the targeted functional-measurement inventory those docs lacked. Honesty boundaries held: an **[INFERRED]** sign from expression+rule is not a **[MEASURED]** synaptic weight; a conductance model fit to ephys of one cell is not a validated whole-circuit reconstruction; "constrains a subset" ≠ "reconstructs the worm."
