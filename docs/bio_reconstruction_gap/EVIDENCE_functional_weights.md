# EVIDENCE — Accessible routes to MEASURED functional synaptic weights & neuromodulatory state

**Flagship C · Biological Reconstruction Gap Analysis** · ORI evidence-search · **Date:** 2026-11-19
**Verification:** every row checked by real HTTP against OpenAlex/Crossref (papers) and the dataset's own
archive API (DANDI / S3 / BossDB). Range-reads were bounded (≤16-byte proofs). Nothing below is cited
unless it returned a live, verifiable response on 2026-11-19. Machine-readable log: `evidence_weights.jsonl`.

## Why this search
Three independently-reviewed CAUSAL-TWIN negatives converge: **a synaptic wiring diagram does not predict
responses to unseen interventions.**
- **CELEGANS01** — linear connectome-constrained propagation twin FALSIFIED (loses to stimulus-only on
  held-out optogenetic interventions; connectome carries only weak amplitude-rank info over a 60-draw null).
- **CELEGANS02** — the Bentley-2016 **expression-predicted** extrasynaptic connectome earns **exactly zero**
  fitted weight (w=0 is the strict global training optimum).
- **FISH01** — single-cell same-animal structure→function is under-identified; EM synapse size ≠ functional weight.

OBRI's checkpoint/BWSI work named the two missing *measured* quantities:
**(a) functional synaptic weight** (not EM contact count, not gene-expression prediction) and
**(b) extrasynaptic / neuromodulatory state**. This document asks which **accessible open datasets and
established measurement techniques** could actually supply (a) and (b) in circuits OBRI could test.

---

## Verified evidence table

| # | Dataset / method | What it measures | MEASURED vs PREDICTED connectivity | Access + license | Pairs structure + function in ONE prep? | Relevance to OBRI's gap |
|---|---|---|---|---|---|---|
| 1 | **Allen Institute Synaptic Physiology** (`aisynphys`); Campagnola 2022 *Science* `10.1126/science.abj5861` (OA green, 418 cites), Seeman 2018 *eLife* `10.7554/elife.37349` (OA gold) | Multipatch (up to 8 cells) **measured PSP/PSC amplitudes**, short-term plasticity, CV, latency, connection probability between identified cortical neuron pairs | **MEASURED functional weight** (the postsynaptic response amplitude IS the weight) | Public S3 `allen-synphys.s3-us-west-2.amazonaws.com/synphys_r2.1_{small,medium,full}.sqlite` — verified HTTP 206 range-read, `SQLite format 3` magic, small DB = 176 MB. Code `aisynphys` (NOASSERTION/Allen); data = Allen Institute Terms of Use (open, citation-required) | **Yes** — weight paired with cell type (transcriptomic/morphological) in the same recorded pair; **not** paired with in-vivo circuit/behaviour | **TOP route for (a).** The one open archive that directly measures functional synaptic weight + STP, the exact quantity CELEGANS01/FISH01 lacked. Limit: mouse/human cortical **slice**, sampled pairs, not a whole small nervous system |
| 2 | **Jiang 2015 *Science*** `10.1126/science.aac9462` (Tolias multipatch) | Measured connectivity + physiology among morphologically-defined interneuron types, L1/L2/3 mouse V1 | **MEASURED functional connectivity** | Paper OA-checkable; primary data via supplements / lab (no single clean open archive endpoint found) | Partial (connectivity ↔ morphology type) | Supporting measured-weight corpus for (a); weaker open-data handle than #1 |
| 3 | **MICrONS functional connectomics**; MICrONS 2025 *Nature* `10.1038/s41586-025-08790-w` (CC-BY) | Same-animal **EM reconstruction** + **in-vivo 2-photon calcium** of the same neurons | **PREDICTED weight** (EM synapse count/size) co-registered with measured function | Function: **DANDI:000402** "MICrONS Two Photon Functional Imaging" (CC-BY-4.0, verified). Structure: **BossDB `microns`** collection (public, verified HTTP 200) | **Yes** — the premier same-animal structure+function pairing | Lets OBRI test whether EM-derived weights predict measured function — but it supplies **anatomical, not functional, weight** (exactly the EM-contact quantity the gap analysis rules insufficient). Extends, does not close, the gap |
| 4 | **GRAB-DA / dLight dopamine biosensor imaging** — Jeong 2022 *Science* `10.1126/science.abq6740` | **Measured dopamine release dynamics** (fiber photometry / 2P of genetically-encoded sensor) in behaving mice | **MEASURED neuromodulator state** (regional, bulk) | **DANDI:000351** (CC-BY-4.0, 428 assets, verified) | No (neuromodulator signal, no co-registered wiring) | **TOP route for (b).** Directly measures extrasynaptic/neuromodulatory STATE. Limit: regional/bulk photometry — not synapse- or cell-pair-resolved modulatory *weight* |
| 5 | **Dopamine ramps biosensor** — Floeder 2025 | Measured mesolimbic dopamine (biosensor) during behaviour | MEASURED neuromodulator state | **DANDI:001552** (CC-BY-4.0, 502 assets, verified) | No | Route for (b); same resolution caveat as #4 |
| 6 | **Targeted micro-fiber arrays for localized neuromodulators** | Measured, spatially-resolved neuromodulator signals | MEASURED neuromodulator state (multi-site) | **DANDI:001084** (CC-BY-4.0, 180 assets, verified) | No | Route for (b) with better spatial resolution than single-fiber photometry |
| 7 | **Genetic-subtype neuromodulator responses** | Measured neuromodulator-cell functional responses by genetic subtype | MEASURED (functional, by cell subtype) | **DANDI:001038** (CC-BY-4.0, 1238 assets, verified) | Partial (function ↔ genetic subtype) | Route for (b); links modulatory function to identified cell classes |
| 8 | **Dopamine signalling, dorsomedial striatum** | Measured striatal dopamine (biosensor) in behaviour | MEASURED neuromodulator state | **DANDI:000971** (CC-BY-4.0, 4139 assets, verified) | No | Large-volume route for (b) |
| 9 | **Biosensor toolbox (method, not a single dataset)** — dLight Patriarchi 2018 `10.1126/science.aat4422`; GRAB-DA Sun 2018 `10.1016/j.cell.2018.06.042`; GRAB-DA2 Sun 2020 `10.1038/s41592-020-00981-9`; GRAB-5HT Wan 2021 `10.1038/s41593-021-00823-7` | The established techniques underlying rows 4–8 (dopamine, serotonin sensors) | Method for MEASURED neuromodulator state | Papers all verified HTTP 200 | n/a (technique) | Confirms (b) is a **mature, deployable measurement**, not aspirational — multiple sensors, many open DANDI deposits |
| 10 | **Stomatogastric ganglion (STG)** — Marder & Bucher 2007 *Annu Rev Physiol* `10.1146/annurev.physiol.69.031905.161516` | Classic **measured synaptic weights + neuromodulation** in a ~30-neuron circuit with known connectome | MEASURED functional weight **and** measured neuromodulatory action | Review verified HTTP 200; **no single packaged open archive** of per-synapse weights found (values live in individual papers) | **Yes, in principle** — the canonical small circuit where measured weights, modulation, and output are all characterised | The best *conceptual* match (small nervous system; measured weights + modulation + function together) but the **weakest open-data handle** — would require digitisation from the literature |

---

## Synthesis — the 3–5 most promising + accessible routes

**Ranked by (measured, not predicted) × (open, immediately accessible) × (relevance to the identified gap):**

1. **Allen Synaptic Physiology (`aisynphys`, rows 1).** The single best answer for quantity **(a)**. It is the
   only fully-open archive that *directly measures* functional synaptic weight (PSP amplitude), short-term
   plasticity and CV between identified pairs, and it is immediately accessible (verified live SQLite on public
   S3). It is the natural substrate to ask the question CELEGANS01/FISH01 could not: *given MEASURED weights,
   does a weighted circuit model predict held-out responses better than EM-contact-count weights?* **Caveat:**
   mammalian cortical slice, sampled pairs — not a whole small nervous system, and not paired with behaviour.

2. **GRAB-DA / dLight biosensor DANDI datasets (rows 4–8, technique row 9).** The best answer for quantity
   **(b)**. Multiple open CC-BY-4.0 DANDI deposits measure dopamine (and serotonin) dynamics in behaving
   animals with a mature, well-validated sensor family. This directly supplies the *extrasynaptic/neuromodulatory
   state* variable that CELEGANS02 could only approximate with an expression-prediction (which earned zero
   weight). **Caveat:** regional/bulk photometry — it measures neuromodulator *state*, not the modulatory
   *weight* on a specific synapse; micro-fiber arrays (row 6) and subtype-resolved responses (row 7) are the
   highest-resolution open options.

3. **MICrONS same-animal EM + 2P (row 3).** The most valuable *structure↔function* testbed: open EM (BossDB)
   co-registered with open functional 2P (DANDI:000402) in the same animal. It cannot supply a *measured*
   weight — the weight is still EM-derived — but it is the ideal arena to **quantify how far EM-contact weight
   falls short of measured function at scale**, directly extending the FISH01 under-identification result to a
   large mammalian circuit.

4. **STG / small-circuit electrophysiology (row 10).** The only route where measured functional weights,
   measured neuromodulation, and circuit output coexist in a genuinely *small* nervous system with a known
   connectome. Conceptually the closest match to OBRI's reconstruction question, but the **weakest on
   accessibility** — no packaged open dataset; values must be digitised from the primary literature.

5. **(Bridge) OBRI's own C. elegans optogenetics (DANDI:001075).** The held-out stim→response amplitude
   already *is* a measured functional-coupling signal (used in CELEGANS01). Re-casting it as a per-pair
   *functional weight* measurement — rather than a propagation-model target — is the cheapest in-house step
   toward measured weights in a small nervous system, though it is coupling-at-a-distance, not single-synapse.

### Does anything pair MEASURED weights WITH function in one preparation?
- **Allen Synaptic Physiology (row 1):** yes for *weight ↔ cell identity/type* — the measured PSP is the weight,
  tied to the identified pair. **No** for weight ↔ in-vivo circuit/behavioural function.
- **MICrONS (row 3):** yes for *structure ↔ function* in the same animal — but the structure side is a
  **predicted (EM) weight**, not a measured functional weight.
- **STG (row 10):** yes in principle (measured weights + modulation + output in one small circuit) — but not in
  any single open archive.
- **Honest conclusion:** **no open archive pairs MEASURED functional synaptic weights with whole-circuit
  function in one small-nervous-system preparation.** That absence is itself the structural gap OBRI identified.

### Honest blockers
- **Scale/species mismatch.** Measured-weight gold standard (Allen SynPhys) is mammalian cortical *slice*; it
  cannot by itself close a *whole-circuit* reconstruction, which is the OBRI question.
- **Resolution mismatch for (b).** Open neuromodulator data is regional photometry — it measures
  neuromodulator STATE, not synapse-resolved modulatory WEIGHT. The variable CELEGANS02 needs
  (per-synapse signed modulatory gain) is **not** in any verified open dataset.
- **Predicted weights persist in "functional connectomics."** MICrONS and similar still weight edges by EM
  contact — the exact quantity the gap analysis ruled insufficient — so they *test* the gap rather than fill it.
- **The ideal prep has no open archive.** The one small nervous system with measured weights + modulation +
  output (STG) is not packaged as reusable open data.

### Recommended next experiment (research-only framing)
Use **Allen Synaptic Physiology** as the first MEASURED-weight testbed: ask whether a model carrying the
*measured* PSP weights + STP predicts held-out paired responses better than the same model with EM-contact
or connection-probability weights — the direct measured-vs-predicted weight test CELEGANS01/FISH01 could not
run. In parallel, treat the **GRAB-DA DANDI deposits** as the measured-(b) reference for how large a
neuromodulatory-state signal a wiring-only model omits.

*No modelling or simulation performed here — research/verification only.*
