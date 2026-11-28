# P4 — Harmonized Neural+Connectome Collection & Developmental Connectomes: Dedup-First Inspection

**Work package:** OBRI Dataset-Intelligence P4 (owner Priority 4, Director Directive 2026-11-25).
**Type:** inspection / triage only — **CPU-only, read-only. No experiment, no fit, no bulk download, no commit of data.**
Only dataset cards, manifests, the source paper, and published descriptions were read (bounded web/API checks; the arXiv
PDF was auto-cached by WebFetch, not committed). The frozen receptor-sign run and the held-out splits were **not touched**.
**Access date:** 2026-11-25. **DEDUP is the primary job** — both targets are aggregations/re-presentations of data OBRI
likely already used.

**Headline verdict:** Target A is **mostly a re-packaging of data OBRI already knows**, and it **contains OBRI's held-out
evaluation set (Randi/Leifer DANDI:001075) in resampled form** — the single biggest contamination risk in this pass.
Target B is a **re-presentation of the Witvliet developmental connectomes OBRI already has**, adding a contactome +
morphology layer but no new function. One genuinely-new, non-contaminating experiment exists (a scoped cross-lab
robustness check), named in §4.

---

## TARGET A — Homogenized C. elegans Neural Activity & Connectivity Data (Simeon/Kashyap/Kording/Boyden 2025)

**Identity.** Quilee Simeon, Anshul Kashyap, Konrad P. Kording, Edward S. Boyden. *Homogenized C. elegans Neural Activity
and Connectivity Data.* **arXiv:2411.12091** (2024/2025; NeurIPS-workshop / Synthetic Neurobiology Group). Hugging Face:
- Neural: `https://huggingface.co/datasets/qsimeon/celegans_neural_data` — **REACHABLE** (loaded; parquet auto-convert, `worm_data_short` subset 42.8k rows, modalities tabular/time-series, **MIT**).
- Connectome: `https://huggingface.co/datasets/qsimeon/celegans_connectome_data` — **REACHABLE** (loaded; CSV + `.pt` graph tensors, **total 55.3 MB**, **MIT**).
- Preprocessing code: `https://github.com/qsimeon/worm-data-preprocess` — **REACHABLE** (12 neural + 10 connectome source classes).

**What it is (point 3 — STRUCTURE + PHYSIOLOGY; no new intervention/behavior).** Two homogenized meta-datasets:
(i) **physiology** — calcium fluorescence (ΔF/F₀) traces from **12 calcium-imaging studies**, normalized and **resampled to a
common Δt = 0.333 s**, labeled neurons consistently ordered; ~**900 worms**, ~**250 uniquely labeled neurons** (each worm
records a labeled *subset* of ~300). (ii) **connectome** — **9–10 annotations** from **3 EM wiring studies + 1 signal-propagation
study**, each a graph (`edge_index`, `edge_attr` = chemical + gap-junction weights, `pos` = 3D locations).
**Critical caveat confirmed:** this is a **harmonization of EXISTING experiments, NOT ~900 new nervous systems.** The "900 worms"
are the pooled animals of a dozen previously-published studies; there is **no new recording, no new perturbation, no new EM.**

**Point 4 — identity / batch metadata.** Per-dataset metadata (worms, mean/range of labeled neurons, duration, pre-resample
sampling interval, experimental protocol: freely-moving / immobilized / optogenetic). Neuron labels harmonized to a canonical
name order; `source_dataset` tag retained per worm (provenance preserved — this is what makes dedup/exclusion *possible*).

### DEDUP TABLE — the 12 homogenized imaging experiments vs OBRI registry

| # | Source (as named in paper) | Lab / canonical ref | Protocol | In OBRI registry? | OBRI status | **Verdict** |
|---|---|---|---|---|---|---|
| 1 | **Kato2015** | Zimmer | WT L4 immobilized, spontaneous | YES — `OPEN_DATA_EXPERIMENT_SEARCH` N2 (OSF osf.io/2395t) | Catalogued; FOREGONE (global-manifold confound) | **DUPLICATE** |
| 2 | **Nichols2017** | Zimmer | WT+npr-1, lethargus, immobilized | YES — same N2 (OSF) | Catalogued; FOREGONE | **DUPLICATE** |
| 3 | **Skora2018** | Zimmer | fasting/starvation, immobilized | Partial — inside WormID 108-worm corpus (cited in N2) | Not individually assessed/used | **PARTIAL (new-ish)** |
| 4 | **Kaplan2020** | Zimmer | WT L4, freely-moving + immobilized | Partial — WormID corpus | Not individually assessed | **PARTIAL** |
| 5 | **Nejatbakhsh2020** | Paninski/Varol (statistical atlas) | identity registration | Partial — WormID/NeuroPAL identity substrate | Identity only, not functional-used | **PARTIAL** |
| 6 | **Yemini2021** | Hobert/Shaham (NeuroPAL) | adult immobilized | YES — `DATASET_REGISTRY` `RESOURCE:neuropal` | Identity substrate, catalogued | **DUPLICATE (resource)** |
| 7 | **Uzel2022** | Zimmer | WT adult, well-fed immobilized | Partial — WormID corpus | Not individually assessed | **PARTIAL** |
| 8 | **Dag2023** | Flavell (serotonergic system) | WT adult, freely-moving + NeuroPAL | **NO** | Not in registry | **NEW** |
| 9 | **Leifer2023** = Randi 2023 = **DANDI:001075** | Leifer | single-neuron optogenetic stim → whole-brain | **YES — USED** (`FUNCTIONAL_MEASUREMENT_INVENTORY` rank 6; SNSR-01/02; CAUSAL-TWIN) | **Train + HELD-OUT eval; frozen `.22/.21` run** | **DUPLICATE — HELD-OUT (critical)** |
| 10 | **Lin2023** | Venkatachalam/olfactory | WT adult immobilized | **NO** | Not in registry | **NEW** |
| 11 | **Flavell2023** = Atanas 2023 = **DANDI:000776** | Flavell | freely-moving whole-brain + behavior | **YES** — `DATASET_REGISTRY` `DANDI:000776`; Track-D | Catalogued; Track-D readiness = **NO-GO/underpowered** | **DUPLICATE** |
| 12 | **Venkatachalam2024** | Venkatachalam | WT adult, microfluidic chips | **NO** | Not in registry | **NEW** |

**Connectome side (9–10 annotations) — essentially all DUPLICATE:** `Cook2019` [4] = `RESOURCE:connectome_cook2019` (**USED**,
locally verified); `White1986` whole/n2u/jsh/jse [37] = the original White reference connectome (known via `cect`);
`Witvliet2020 (7)/(8)` [38] = `RESOURCE:connectome_witvliet2021` (**described** — and **this is Target B's data**, see cross-ref);
`Randi2023` [15] = DANDI:001075 functional graph (**USED**); `Varshney2011` [20] referenced. **No new wiring data.**

### Dedup verdict for Target A
- **Already-used / held-out by OBRI (do not re-ingest as dev data): Leifer2023 (THE held-out), Flavell2023, Yemini2021, Kato2015, Nichols2017.**
- **Partially-known (in the WormID corpus OBRI catalogued but never individually assessed): Skora2018, Kaplan2020, Uzel2022, Nejatbakhsh2020.**
- **Genuinely NEW to OBRI (never catalogued): Dag2023, Lin2023, Venkatachalam2024 (3 of 12).**
- **Connectome: 100% duplicate** of OBRI's known structural + functional graphs.
- **Net:** ~3/12 imaging partitions are genuinely new functional data; the collection's value to OBRI is **harmonization/ingestion
  convenience and provenance tagging, not new biology.** It is *not* "900 new nervous systems."

### Point 8 — HELD-OUT HYGIENE (the headline risk) + mitigation
The homogenized bundle **repackages DANDI:001075 (Leifer2023) and DANDI:000776 (Flavell2023)** — OBRI's held-out SNSR/CAUSAL-TWIN
evaluation set and its claimed Track-D set — **resampled to Δt=0.333 s and relabeled.** Ingesting the HF bundle wholesale as
"new development data" would **(a)** move previously-held-out Randi data into a training/development split, destroying the validity
of the SNSR-01 first-hop positive and the CAUSAL-TWIN negatives; **(b)** silently substitute HF-resampled/normalized traces for
the exact raw traces used in the frozen `.22/.21` evaluation. **Mitigation (mandatory if ever ingested):** ingest *by
`source_dataset` tag*; **hard-exclude the `Leifer2023` and `Flavell2023` partitions from every development/training split**; keep the
**raw DANDI copies as the sole held-out source of truth** (never the HF-resampled version for any frozen eval); treat `Kato2015`,
`Nichols2017`, `Yemini2021` as known (not novel); and use only `Dag2023`/`Lin2023`/`Venkatachalam2024` as genuinely fresh data.

### Points 2, 6, 7 — access / feasibility / sample
Both HF datasets **reachable and small** (connectome 55.3 MB; neural auto-converted parquet, ~43k-row short subset) — trivially
CPU-feasible, **MIT-licensed**. A small read-only sample was limited to the dataset cards + paper tables this pass (no asset bytes
pulled, per constraints). No processing barrier; the barrier is **scientific (dedup/held-out), not technical.**

### Point 5 — hypothesis it fills (or doesn't)
Claimed payoff = cross-lab replication / robustness / reusable ingestion. It **does** provide a clean ingestion path and 3 fresh
labs for a *robustness* check of OBRI's one durable positive. It **does not** supply any missing *measurement*: every partition is
GCaMP calcium (no voltage/sub-second), mostly immobilized/observational, and the only perturbation is excitatory optogenetics
(Leifer) — i.e. it **breaks none of W1/W2/W3** (`OPEN_DATA_EXPERIMENT_SEARCH §0`). It cannot support a new mechanism/reconstruction
claim, only robustness.

**TARGET A STATUS: DUPLICATE (dominant) + PARTIAL (3–4 new partitions). READY as an ingestion convenience IF held-out
exclusion is enforced; otherwise a contamination hazard.**

---

## TARGET B — Developmental Connectomes / NeuroSC (eLife 103977)

**Identity.** *Exploring neurodevelopment via spatiotemporal collation of anatomical networks with NeuroSC* (eLife
**articles/103977**, reviewed-preprint 2025; Zhen/Mitchell-lineage). Platforms: `https://neurosc.net/` (**host REACHABLE**;
content JS-rendered, header "NeuroSC / PromoterDB" only), `https://neurosc.cytoshow.org/` (CytoSHOW viewer). eLife article/figures
pages are **JS-gated — BLOCKED to WebFetch** (characterized from the eLife abstract + search metadata, not the live article).

**What it is (point 3 — STRUCTURE ONLY).** An interactive tool collating **neuronal morphology, membrane contact (contactome),
and synaptic connectivity across post-embryonic developmental stages**. Underlying EM = **8 isogenic hermaphrodite individuals
fully reconstructed at ages from birth to adulthood** — i.e. the **Witvliet 2021 developmental series** (`Connectomes across
development`, Nature 596:257–261). NeuroSC **adds** C-PHATE hierarchical-fascicle graphs, a **contactome** (physical membrane
contact, not just synapses), and 3D morphology meshes, integrated with existing connectome/morphology data. Downloadables reported
as **.OBJ and .glTF** meshes via neurosc.net / CytoSHOW. **No physiology, no intervention, no behavior.**

**Critical caveat confirmed:** these are **different biological specimens at different stages, NOT longitudinal reconstructions of
one worm** — exactly as the directive warned. A 1-worm-per-stage developmental trajectory, not a time-lapse of a single animal.

### Dedup verdict for Target B
- The **connectivity graph is DUPLICATE** of `RESOURCE:connectome_witvliet2021` (already in `DATASET_REGISTRY`, "described"), and the
  Witvliet (7)/(8) annotations are **also inside Target A's connectome bundle** — triple overlap.
- **Genuinely new-to-OBRI layers:** the **contactome** (membrane-contact adjacency, not synapse count), **3D morphology meshes**
  (.OBJ/.glTF), and the **stage-resolved presentation**. OBRI holds only the Witvliet *synaptic adjacency* "described," not the
  meshes or the contactome.

### Point 5 — hypothesis it fills (or doesn't)
Fills the **"how does wiring change as the animal grows, vs a fixed connectome"** question at the **structural** level, and adds a
**contactome** channel OBRI lacks. But it supplies **no functional/developmental activity** to pair against the structural change —
so it **cannot** test developmental *reconstruction* or structure→function-over-development; it is a structural prior / robustness
resource. Given OBRI's convergent "wiring under-predicts function" negatives, a structure-only developmental set does **not** unblock
the binding constraint (measured functional weights).

### Points 2, 6, 7 — access / feasibility
Host reachable; **article + data-availability JS-gated (BLOCKED this pass)** — the download manifest (file count/total size of
.OBJ/.glTF, license) **could not be machine-verified**; characterization rests on the abstract + search metadata. Meshes are modest
and CPU-feasible if fetched, but the exact license/size is **unconfirmed**. No sample pulled.

**TARGET B STATUS: DUPLICATE (connectivity) + PARTIAL (contactome/morphology layer is new) + BLOCKED (live data-availability/manifest
unverifiable via WebFetch; needs a JS-capable fetch or the Witvliet primary source).**

---

## Point 4 (the directive's "ONE recommended experiment") — best genuinely-new, non-contaminating option

**Recommended (scoped, honest): cross-lab external ROBUSTNESS replication of OBRI's first-hop structure→function positive
(SNSR-01), using ONLY the three OBRI-never-seen partitions — `Dag2023`, `Lin2023`, `Venkatachalam2024` — ingested from their raw
sources, with `Leifer2023` and `Flavell2023` hard-excluded.**
- *Why it's the best available:* it is the one use of Target A that is **both genuinely new to OBRI and non-contaminating** — it adds
  3 independent labs to test whether the +0.0225 first-hop signal holds out-of-lab, directly serving the owner's "cross-lab
  replication / robustness" payoff, and it reuses the harmonized ingestion as intended.
- *Honest limits (not a GO for a mechanism claim):* these partitions are still **GCaMP calcium, mostly immobilized/observational,
  no silencing** — they break **none** of W1/W2/W3, so this is a **confirmatory robustness check, not a new mechanism and not a
  reconstruction.** It aligns exactly with `OPEN_DATA_EXPERIMENT_SEARCH` **N5**, which flagged cross-lab first-hop replication as
  "the one constructive thing the broadened dataset list enables" — P4 now supplies the **clean, held-out-safe source** for it.
- *For Target B:* **no new experiment recommended** — structure-only developmental data cannot test the binding (functional)
  constraint; use NeuroSC's contactome/meshes only as a **structural prior / individual-vs-reference robustness resource**, not an
  experiment.

**If a strictly novel direction is demanded instead of a robustness check: NONE qualifies on open data** — consistent with the
pre-registered `OPEN_DATA_EXPERIMENT_SEARCH` "none" verdict. P4 does not overturn it; it confirms it and localizes the only safe,
new-to-OBRI slice.

---

### Provenance / honesty footer
Inspection/triage only; no code run, no sim, no GPU, no bulk download, no asset bytes pulled, held-out splits and frozen `.22/.21`
receptor-sign run untouched, receptor signs unaltered, B1 not interfered with. Reachability verified live 2026-11-25: HF
`qsimeon/celegans_neural_data` + `qsimeon/celegans_connectome_data` (cards loaded, MIT, 55.3 MB connectome), `github.com/qsimeon/
worm-data-preprocess` (12 neural + 10 connectome source classes), arXiv:2411.12091 (PDF text extracted locally, not committed).
`neurosc.net` host reachable but content JS-rendered; eLife 103977 article/figures/reviewed-preprint **JS-gated BLOCKED** — Target B
data-availability/manifest/license **unverified this pass** (characterized from abstract + search metadata). Dedup mapped against
`docs/ri/DATASET_REGISTRY.json`, `experiments/EXP-WORM/FUNCTIONAL_MEASUREMENT_INVENTORY.md`,
`experiments/EXP-WORM/OPEN_DATA_EXPERIMENT_SEARCH.md`, `docs/ri/CELEGANS_ATLAS.md`. Honesty boundaries held: a harmonized
re-packaging of existing experiments is **not** new nervous systems; HF-resampled traces are **not** the raw held-out source of
truth; 8 one-per-stage specimens are **not** a longitudinal single worm; a robustness replication is **not** a mechanism or
reconstruction claim.
