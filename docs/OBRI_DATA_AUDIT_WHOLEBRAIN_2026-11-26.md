# OBRI Data Audit — Worm Whole-Brain / Connectome Priority Sources (2026-11-26)

**Campaign:** Data Expansion (`docs/OBRI_DATA_EXPANSION_CAMPAIGN_2026-11-26.md`), Wave-1 item (1).
**Scope:** owner-named worm whole-brain + connectome sources; ORKB-reconciled; lawful/metadata-first;
0 bytes bulk download (DANDI API metadata + subject-ID listings only; NWBs here are 2.6-8 GB each → NOT
sampled). Report doc only; no data committed.

**ORKB access used:** `orkb.dataset` (44 rows) + `orkb.publication` (worm subset), read-only.

---

## 0. Headline

- **WormWideWeb** and the **OpenWorm Connectome Toolbox** are **already held** in ORKB (as `PORTAL:wormwideweb`
  and `RESOURCE:connectome_toolbox`). WormWideWeb is a Flavell-lab **portal/visualization layer** whose
  downloadable bulk routes through DANDI — not independent new biological evidence.
- Of the three DANDI accessions, **all three are genuinely NEW to ORKB** (none in `orkb.dataset`), from
  **three different labs**, with **disjoint subject identities** from the held Flavell(000776)/Randi(001075)
  deposits → **no same-animal double-counting**.
- **The standout is DANDI:001623 (Dunn et al. 2025, *Current Biology*)**: whole-brain GCaMP in
  **freely-behaving** worms with **closed-loop, targeted optogenetic perturbation** + a short-term-memory
  behavioral readout. This is a **within-animal CAUSAL-perturbation + behavior** endpoint that OBRI does
  **not** already hold — complementary to Randi/001075 (immobilized, single-neuron pairwise, no behavior)
  and Flavell/000776 (behaving, but spontaneous — no perturbation).
- **NeuroPAL in all three = neuron identity + 3-D position, NOT EM synaptic wiring.** None is a same-animal
  structural connectome. Calcium ΔF/F ≠ voltage. Optogenetic series in 001623 is asserted by the paper but
  **not exposed in DANDI summary metadata** → NWB-level confirmation is a required verification-pilot step,
  not an established fact.

---

## 1. Classified source table

| Source | Class | Organism (sex) | Modality | Same-animal? | Repeated within-animal? | Neuron ID (NeuroPAL)? | Behavior-paired? | Causal / optogenetic? | Measured physiology? | N | Access / license / size | Accession / DOI |
|---|---|---|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|---|---|
| **WormWideWeb** (wormwideweb.org) | **DUPLICATE** (portal already held; access layer, not new evidence) | *C. elegans* (herm) | aggregates freely-moving whole-brain GCaMP ΔF/F; CePNEM encoding model | per-recording | yes (freely-moving) | yes | yes (freely-behaving) | no (viz of imaging) | no (calcium) | "dozens" of recordings (= DANDI deposits) | open web portal; bulk via DANDI | `PORTAL:wormwideweb` (held) |
| **DANDI:001623** (Dunn 2025 Curr Biol) | **NEW** (causal-perturbation + behavior) | *C. elegans* (herm, pan-neuronal nuc-GCaMP6s) | freely-behaving whole-brain GCaMP + **closed-loop targeted optogenetic perturbation** + behavior/memory | **YES** (within-animal, behaving) | yes | yes | **yes** | **YES (closed-loop optogenetic, targeted)** — *NWB-level unconfirmed* | no (calcium; opto = causal drive) | **95** recordings | open DANDI; **CC-BY-4.0**; **~774 GB** | `DANDI:001623`; Curr Biol 35(22):5582-5593, PII S0960-9822(25)01326-0 (exact DOI not re-verified this pass) |
| **DANDI:000692** (Kimura lab) | **NEW / COMPLEMENTARY** (within-animal spontaneous + ID) | *C. elegans* (herm) | **spontaneous** whole-brain GCaMP + tagRFP, semi-restricted microfluidic | **YES** (within-animal) | yes | yes (NeuroPAL Auto-ID + manual) | no | no | no (calcium) | **7** | open DANDI; **CC-BY-4.0**; **~62 GB** | `DANDI:000692` |
| **DANDI:000981** (Venkatachalam lab) | **NEW / COMPLEMENTARY** (sensory-evoked, both sexes) | *C. elegans* **(male + hermaphrodite)** | whole-brain **chemosensory-evoked** GCaMP + NeuroPAL ID | yes (per-recording) | stimulus repeats | yes | no (stimulus, not free behavior) | **stimulus-evoked only** (sensory drive, not single-neuron perturbation) | no (calcium) | **47** (`-m`/`-h` subjects) | open DANDI; **CC-BY-4.0**; **~82 GB** | `DANDI:000981`; doi 10.1016/j.cub.2026.08.040 |
| **OpenWorm Connectome Toolbox** (cect) | **DUPLICATE** (already held; modeled/curated structural) | *C. elegans* | chemical/electrical/functional/extrasynaptic connectivity **matrices** — curated/derived, **not new measured physiology** | n/a (across-animal canonical) | n/a | n/a | no | no | **no** (connectivity = inferred/modeled aggregation of Cook2019/Witvliet/Varshney/Randi) | — | open GitHub; **MIT** | `RESOURCE:connectome_toolbox` (held) |

---

## 2. Dedup evidence (vs ORKB holdings — no animal counted twice)

**Already held (owner sources) — confirmed in `orkb.dataset`:**
- `PORTAL:wormwideweb` — WormWideWeb. ORKB note already records: *"bulk via DANDI 000776"*. WWW is a
  Flavell-lab aggregation/visualization portal (CePNEM; the Sprague/Dunn 2024 "Unifying community-wide
  whole-brain imaging datasets" neuron-ID unification). It surfaces DANDI deposits — it is **not an
  independent dataset**.
- `PORTAL:wormid` — WormID.org, the sibling aggregator; it links the same DANDI deposits (000776, 001623, …).
- `RESOURCE:connectome_toolbox` — the OpenWorm Connectome Toolbox (MIT). Already held. Its "functional"
  matrices are **derived/modeled**, not newly-measured functional weights.
- `DANDI:000776` (Flavell, *Cell* 2023) — freely-moving whole-brain + behavior; **held**. Individual-function
  line previously found underpowered (geometry-vs-function confound).
- `DANDI:001075` (Randi/Leifer, *Nature* 2023) — immobilized single-neuron 2P optogenetic causal atlas;
  **held** (held-out truth; metadata-only, 4.07 TB never bulk-ingested).
- `RESOURCE:neuropal`, `RESOURCE:cengen`, `RESOURCE:connectome_cook2019`, `RESOURCE:connectome_witvliet2021`,
  `RESOURCE:neuropeptide_connectome`, `RESOURCE:openworm`, `RESOURCE:c302`, `RESOURCE:wormbase` — all held.

**Subject-identity dedup (the repackaging test):**
- **001623 vs 000776 (both freely-moving, both Flavell-adjacent):** subject-ID schemes are **disjoint** —
  000776 = `sub-2022-06-14-01-SWF702` (strain-tagged, 38 subjects); 001623 = `sub-20221106-21-00-09`
  (pure-timestamp, 95 subjects). Different study (memory-oscillator closed-loop opto, not the *Cell* 2023
  behavior-timescales paper). → **new animals, NOT a re-deposit.** No overlap counted.
- **000692 (Kimura) / 000981 (Venkatachalam):** different labs from Flavell/Randi; 000981 subjects carry
  explicit `-m` (male) / `-h` (herm) tags. → independent animals; no repackaging.

**Net NEW biological evidence from this audit:** `DANDI:001623`, `DANDI:000692`, `DANDI:000981`.
**DUPLICATE / already-held:** WormWideWeb portal, WormID portal, OpenWorm Connectome Toolbox.

---

## 3. Per-source value lens (reframed mission: constrain M1–M6 / new endpoints)

Lens keys: (a) new held-out activity benchmark [D3/D5]; (b) within-animal / individual-specific endpoint
[re-opens H1 fork]; (c) causal-perturbation endpoint [the prize, D4]; (d) mechanism constraint [D2/D6].

- **DANDI:001623 (Dunn 2025)** — **(c) + (b) + (a).** The only genuinely new **causal** item: closed-loop
  **targeted optogenetic perturbation** in a **freely-behaving** animal with a memory/behavior readout.
  Distinct from 001075 (immobilized, no behavior) and 000776 (behaving, no perturbation). Honest caveats:
  (i) the optogenetic stimulus series is **not exposed in DANDI summary metadata** — presence, targeting
  granularity (single-neuron vs group), and per-recording coverage must be confirmed at NWB level before any
  causal claim; (ii) NeuroPAL = identity, **not wiring**; (iii) calcium ≠ voltage.
- **DANDI:000692 (Kimura)** — **(b) + (a).** Within-animal **spontaneous** dynamics with identity →
  individual-specific held-out-neuron prediction. Caveats: N=7 (low power); spontaneous activity is
  **ensemble/low-rank-dominated** → carries the **Flavell/Hydra "geometry-vs-function" confound**; only
  worth compute if pre-committed to beat a low-rank/shared-latent null **and** a mismatched-animal control.
- **DANDI:000981 (Venkatachalam, both sexes)** — **(a) + (d).** New **sensory-evoked** benchmark and a
  **sex-generalization** (male-circuit) constraint. This is the **stimulus-drive (SNSR) class** OBRI already
  probes — it does **not** reach single-neuron causal resolution; it cannot beat 001075 on causality. Value
  = a fresh held-out benchmark + male/herm circuit-config generalization, not a new causal endpoint.
- **WormWideWeb / OpenWorm Connectome Toolbox** — **no new evidence.** WWW = access/viz over held DANDI
  deposits; the toolbox = curated/modeled structural matrices already represented by the held connectome
  resources. Useful as *tooling* (neuron-ID harmonization; connectivity priors for D2), not as new data.

---

## 4. Ranked "worth-downloading" shortlist (each → a small verified processing pilot, specific endpoint)

1. **DANDI:001623 (Dunn 2025) — HIGHEST PRIORITY.**
   **Pilot (no bulk):** stream/inspect **one** recording's NWB (remfile/h5py, per-file, not copied) to
   confirm: (i) an optogenetic/stimulus series exists, (ii) the stimulated-neuron identity + targeting
   granularity, (iii) simultaneous whole-brain GCaMP + behavior.
   **Endpoint if confirmed → D4 (perturbation) + D3:** held-out **causal-perturbation** prediction —
   predict the whole-brain (and/or behavioral) response to a **withheld targeted optogenetic perturbation**
   in the **same freely-behaving animal**; controls = unperturbed-baseline null + mismatched-animal.
   This is the first open within-animal causal-in-behavior worm endpoint OBRI would hold.
   **Gate:** if the NWBs turn out to lack a usable per-neuron optogenetic label (population-only or
   closed-loop-target-not-logged), **STOP** and record as a scoped negative — do not force a causal claim.

2. **DANDI:000692 (Kimura spontaneous + ID) — SECOND, conditional.**
   **Pilot:** within-animal held-out-neuron prediction from spontaneous dynamics (individual-specificity).
   **Only run if pre-committed** to beat (i) a low-rank/shared-latent population-mean null and (ii) a
   mismatched-animal control — otherwise it reproduces the known Flavell/Hydra confound. N=7 caps power →
   treat as a weak individual-specificity probe, not a decisive test.

3. **DANDI:000981 (both-sexes chemosensory) — THIRD, complementary.**
   **Endpoint → D3 + D6:** sensory-evoked held-out benchmark and a **male-vs-hermaphrodite** generalization
   constraint (does a herm-fit model transfer to male whole-brain responses?). SNSR-class (stimulus→response),
   not causal; value is a new benchmark + sex/circuit-config generalization, with the across-animal ceiling.

**Not worth a new download:** WormWideWeb portal (= already-held DANDI deposits) and the OpenWorm Connectome
Toolbox (already held; modeled/curated structural, no new measured physiology). Adopt the toolbox + WWW/WormID
neuron-ID harmonization as **tooling** for ingestion (E) and structural priors (F), not as data to ingest.

---

## 5. Honesty ledger (carry forward)

- **NeuroPAL = identity + position, NOT EM synaptic wiring** — applies to all three new DANDI sets; none is a
  same-animal structural connectome.
- **Spontaneous (000692) vs stimulus-evoked (000981) vs perturbation (001623)** kept distinct; only 001623 is
  a causal perturbation, and only pending NWB-level confirmation of its optogenetic series.
- **Calcium ΔF/F ≠ voltage**; across-animal pooling ceiling still applies to any multi-animal benchmark.
- All assessments metadata-only; **0 bytes** bulk downloaded; no access controls bypassed; CC-BY-4.0 on all
  three DANDI deposits permits a lawful small verified pilot.
