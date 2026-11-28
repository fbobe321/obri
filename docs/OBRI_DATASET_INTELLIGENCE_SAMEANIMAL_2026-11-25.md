# OBRI Dataset Intelligence — Same-Animal / Causal / Measured-Weight Sweep (2026-11-25)

**Lens (owner pivot, 2026-11-25):** prioritize (a) MEASURED biological function, (b) INDIVIDUAL-SPECIFIC
(same-animal, not across-animal pooling) reconstruction, (c) CAUSAL prediction (held-out intervention
responses). Directive #4: keep exploring independent open datasets under this lens, ideally one runnable
on open data (no owner gate) to replenish the idle GPU queue.

**Scope of this sweep:** metadata-only, lawful-access-only, bounded (≤8 candidates). No bulk data fetched
(0 bytes). Report doc only; no data committed.

---

## 1. Ranked candidate table

| # | Dataset | System | Same-animal? | Causal? | Measured weights? | Access | License | Rough size | Held-out experiment it would enable |
|---|---------|--------|:---:|:---:|:---:|--------|---------|-----------|-------------------------------------|
| 1 | **Lovas & Yuste 2021 Hydra whole-body Ca²⁺** (Dryad `doi:10.5061/dryad.k6djh9w6k`) | *Hydra vulgaris* AEP, GCaMP6s; whole nervous system | **YES** (same neurons tracked in same animal over time) | No (spontaneous) | No | **READY** (verified open) | **CC0** | **~98.8 GB** (Intact_Animals.zip 19.9 GB; + aggregates/dissociated/neurite); raw .tiff/.avi + spike rasters, adjacency matrices, community labels, MATLAB code | Within-animal held-out-neuron functional prediction: predict a withheld neuron's spiking from the rest of the SAME animal's population; key control = mismatched-animal model (the pivot's within-vs-across signature) |
| 2 | **Hildebrand 2017 larval zebrafish whole-brain ssEM** (`zebrafish.link/hildebrand16`) | Larval zebrafish (5.5 dpf), serial-section EM + in-vivo 2P Ca²⁺ from SAME specimen | Partial (EM + 2P from same fish, but only *proof-of-concept* nucleus matching) | No | No (EM synapse-count = inferred, not measured functional weight) | **PARTIAL** (EM open; same-animal functional set NOT quantified/released as usable) | Open-access resource (no formal license string stated) | ~2.7 TB EM (PNG pyramid) | Would need same-animal structure↔function matching built out; as-is it is an EM volume, not a functional-prediction dataset. Predecessor lineage to Fish1.5 (already in ORKB) |
| 3 | **Two-photon all-optical effective connectivity, zebrafish** (Commun Biol 2024, PMC11452506) | Larval zebrafish, GCaMP6s + ReaChR; light-sheet whole-brain | YES (within-animal Granger/effective connectivity) | Partial — **region-level** habenula stimulation (50 µm³), NOT single-cell | No | **PARTIAL / ACCESS-BLOCKED** (only Supplementary Data = Granger/partial-corr summaries; **no raw-data deposition statement**) | CC-BY-NC-ND | ~10 min whole-brain/fish × N=6 fish (41 planes @ 2.5 Hz) | Coarser than DANDI:001075 (single-cell). No held-out single-neuron intervention; raw not confirmed open |
| 4 | **TraSE-IN Hydra tracking** (Sci Reports 2024 / biorxiv PMC10542483) | *Hydra*, GCaMP7s + nuclear tdTomato | YES (single-neuron tracking) | No | No | **PARTIAL** (code on GitHub; movies "will be available on Dryad" — DOI unconfirmed; validation only N=3, 100 s each) | code open | small validation set | Same as #1 but much smaller; use the method, not the data |
| 5 | **Fish-X** (biorxiv 2025.06.12.659365) | Larval zebrafish (6 dpf) whole-brain synaptic-resolution EM + molecular annotations | No (EM only; no co-registered function) | No | No (EM-inferred) | PARTIAL (new preprint; EM resource) | not asserted | whole-brain EM | Structural only — same class as MICrONS/Fish1.5; no functional-prediction endpoint |
| 6 | **WARP whole-brain function→gene atlas** | Larval zebrafish, hundreds of fish registered to a common atlas | **No — across-animal pooling** | No | No | (open resource) | open | large | Low fit: this is exactly the across-animal ceiling the pivot warns against (r≈0.11 across) |
| 7 | **Vladimirov/Mu 2018 online brain-wide perturbation** (Nat Methods s41592-018-0221-x) | Larval zebrafish, online-guided optical perturbation in same fictively-behaving fish | YES (in-animal perturbation) | Yes (closed-loop perturbation) | No | **ACCESS-BLOCKED / unconfirmed** (methods paper; no confirmed open structured perturbation atlas; publisher auth-gated — not circumvented) | n/a | n/a | Would be ideal if a released atlas existed; none found openly |

---

## 2. Dedup result (vs ORKB `orkb.dataset` + prior OBRI reports)

ORKB already holds all the obvious same-animal / causal / measured-weight anchors, so none of these were re-surfaced as "new":

- **DANDI:001075** (Randi/Leifer C. elegans single-cell optogenetic stim atlas) — primary causal testbed, **across-animal**. Still the best open *causal* resource OBRI has.
- **DANDI:000776** (Flavell C. elegans whole-brain + behavior) — individual-function line already found **NO signal / underpowered** (geometry-vs-function confound).
- **Zenodo:19231045 / Zenodo:583331** (Fish1.5 larval-zebrafish CLEM, same-animal EM + calcium) — already in ORKB; **owner gate-blocked** (CELEGANS/FISH line).
- **RESOURCE:allen_synaptic_physiology** — the canonical MEASURED functional-weight resource (already in ORKB).
- **RESOURCE:microns_functional_connectomics / marks_goard_v1_drift** — same-tissue structure+function / longitudinal drift (already in ORKB; mouse, across-animal weight = EM-inferred).
- MICrONS / FlyWire / Cook2019 / CeNGEN / neuropeptide connectome — all present.

**Genuinely NEW to OBRI from this sweep:** candidates #1 (Hydra Lovas&Yuste Dryad), #3 (zebrafish all-optical effective connectivity), #4 (TraSE-IN), #5 (Fish-X), #6 (WARP). Of these only **#1 is both open-verified and pivot-aligned on the individual-specific axis.**

---

## 3. ONE recommended next experiment

**Recommended runnable-on-open-data item (with an explicit caveat):**
**EXP-HYDRA-INDIV — within-animal held-out-neuron prediction on the Lovas & Yuste 2021 Hydra Dryad deposit (CC0, ~99 GB).**
Design: for each intact animal, fit a population model on a subset of tracked neurons and predict a **held-out** neuron's spike train; the decisive test is whether a **within-animal** model beats a **mismatched-animal** model (the pivot's r=0.61-within vs r=0.11-across signature). Open data, no owner gate, CPU-tractable preprocessing + GPU for the sequence model → **this can replenish the idle queue.**

**Honest power/identifiability caveat — do NOT run this blind.** Hydra activity is dominated by a few massively-synchronized ensembles (CB / RP / sub-tentacle). Predicting a held-out neuron from the population mean is near-trivial **because of ensemble redundancy, not identified individual wiring** — i.e. this risks reproducing exactly the low-rank **geometry-vs-function confound that killed the Flavell individual-function line.** So the experiment is only justified if it is **pre-committed** to beat two nulls: (i) a low-rank population-mean / shared-latent baseline, and (ii) the mismatched-animal control. If it cannot be designed to clear both, it is a known-underpowered design and should NOT consume GPU. Treat it as a weak-positive lead, not a clean win.

**If a CLEAN same-animal CAUSAL / measured-weight result is wanted (the pivot's #1 prize): the forward path remains owner-gated.** This sweep found **no new open dataset** that improves on what OBRI already holds for single-cell causal (DANDI:001075 is across-animal; the zebrafish all-optical #3 is region-level and raw data not confirmed deposited). **Highest-value owner-gated unlock = Fish1.5 larval-zebrafish CLEM (same-animal EM + calcium, Zenodo:19231045), already in ORKB and gate-blocked** — the only same-animal co-registered structure+function at single-cell resolution in reach.

---

## 4. Bottom line

- **Replenish the GPU queue on open data?** Partially YES — exactly **one** open, verified-accessible, pivot-relevant dataset (Hydra, #1, CC0 ~99 GB) can seed a within-animal held-out-neuron prediction job. But it is a weak-positive carrying a **high prior of hitting a known confound** (ensemble redundancy = the Flavell trap); it is only worth GPU if pre-committed to beat a low-rank null + mismatched-animal control.
- **Clean same-animal causal / measured-weight reconstruction?** Forward path **remains owner-gated**; single highest-value unlock = **Fish1.5 CLEM (Zenodo:19231045)**, already identified and gate-blocked. No new open dataset beats DANDI:001075 for single-cell causal.
- No access controls were bypassed; publisher auth-gates (#3, #7 via nature.com/europepmc) were respected and marked ACCESS-BLOCKED rather than circumvented.

---

## Targeted 2nd pass — Drosophila + recent C. elegans, 2026-11-25

**Why:** the first sweep (above) was zebrafish/Hydra-focused. This bounded 2nd pass (hard cap ≤5
candidates) closes the open-data question for two niches it did not deeply cover: **(1) Drosophila (larva
+ adult)** and **(2) C. elegans 2024–2025 beyond DANDI:001075 / DANDI:000776**. Lens unchanged: a
*replenishment find* must give same-animal co-registered **structure+function** OR a **causal single-neuron
perturbation + functional readout** atlas that could support a decisively-powered held-out test with the
required nulls (mismatched-animal for individual-specificity; held-out-INTERVENTION for causal; a non-trivial
null beyond a low-rank/shared code). Anatomy-only, behavior-only, across-animal-pooled-only, or
N=1-for-individual-specificity do **not** qualify. Metadata-only, 0 bytes bulk download.

### Ranked candidate table (5 assessed; cap reached, none viable)

| # | Dataset | System | Same-animal? | Causal? | Measured function? | Structure co-reg? | Access | Held-out experiment it would enable / why it fails |
|---|---------|--------|:---:|:---:|:---:|:---:|--------|----------------------------------------------------|
| F1 | **Brezovec et al. 2024, DANDI:000727** — adult whole-brain 2P Ca²⁺ during locomotion | Adult *Drosophila* | Partial (within-fly possible) | No | Yes (Ca²⁺) | **No** | **OPEN / READY** (9 flies, NWB, CC-BY-4.0; verified on DANDI) | Function-only, across-animal, behavior-dominated (a **global rest→walk signal in ~40% of brain**). Within-animal held-out would reproduce exactly the low-rank **Flavell trap** (ensemble/global-signal redundancy, not identified wiring). No structure, no causal. **NOT a find.** |
| F2 | **Winding et al. 2023 larval connectome** (Science add9330) | *Drosophila* larva | — (N=1 EM) | No | No | EM-anatomy only | OPEN (connectome public) | **Anatomy-only** EM (3016 neurons / 548k synapses); no co-registered activity in the same animal. Same dedup class as FlyWire/hemibrain. **NOT a find** (anatomy-only is disqualified by design). |
| W1 | **Whole-brain chemosensory responses of both C. elegans sexes** (2025, PMID 40475671) | *C. elegans* | Unconfirmed | No (sensory stim, not single-neuron) | Yes (Ca²⁺) | No | **ACCESS-UNCONFIRMED** (PubMed cookie-walled; deposit not verified — unblock = fetch data-availability stmt / NWB-WormID link) | **Chemosensory (sensory) drive**, not a single-neuron causal perturbation. This is the *stimulus-only* class OBRI already probes (SNSR); it cannot beat DANDI:001075's single-cell optogenetic causal resolution. **NOT pivot-aligned.** |
| W2 | **ASCENT device-restricted whole-brain recording** (Zenodo:17561700, Nov 2025) | *C. elegans* | Per-recording | No | Yes (Ca²⁺) | No | OPEN (Zenodo) | Purpose = **annotation-free neuron-tracking benchmark**; chemical (not single-neuron) stimulation. A tracking benchmark, not a causal/structure-function atlas. **NOT pivot-aligned.** |
| W3 | **"Bridging the gap between connectome and whole-brain activity in C. elegans"** (bioRxiv 2024.09.22.614271 / PMC12485687) | *C. elegans* | n/a | n/a | n/a | n/a | n/a (modeling paper) | A **modeling paper on existing (Randi/Kato) data**, not a new deposit. Already logged in OBRI memory as the 2025 bridging-model gating SNSR-02. **NOT a new dataset.** |

### Dedup notes (vs OBRI holdings)
- **Worm:** DANDI:001075 (Randi/Leifer, single-cell optogenetic causal — primary, across-animal) and DANDI:000776 (Flavell, individual-function = no signal) remain the frontier; W1/W2 are sensory-stim / tracking, W3 is a model, none exceed them. Fish1.5 CLEM (owner-gated, N=1) unchanged.
- **Fly:** F1 (Brezovec) is new-to-this-report but function-only/across-animal (FLY16 = MB plasticity; de Bivort Zenodo 14252278 = behavior-only; FlyWire/hemibrain = anatomy; 30-day odor prototype — none pair structure+function or causal+function in the same animal). F2 = anatomy class.
- Checked and rejected without consuming a candidate slot: Aimon/Mann all-optical and the oup *Genetics* 2025 optogenetic-FC-control paper (methods/controls, no released co-registered atlas); BIFROST (a registration *method* / across-brain atlas, not same-animal causal+function).

### Verdict (one line)
**EXHAUSTION CONFIRMED for fly + recent worm.** No open dataset in either niche provides same-animal
co-registered structure+function OR a causal single-neuron perturbation atlas that beats DANDI:001075 and
clears the required nulls. The best fly open data (Brezovec DANDI:000727) is function-only + across-animal +
global-signal-dominated — a textbook low-rank/Flavell trap, not a replenishment find. **The forward path
remains owner-gated B1 (C. elegans targeted perturbation); no new open-data GPU job is justified from these
two niches.**
