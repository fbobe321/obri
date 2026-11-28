# P2 — DANDI 000981 Chemosensory (both sexes) — Dataset-Intelligence Inspection

**Work package:** OBRI Dataset-Intelligence P2 (Director Directive 2026-11-25) · **Date:** 2026-11-25 · CPU-only, read-only, network-permitting.
**Scope:** INSPECTION ONLY — no experiment, no fit, no sweep, no bulk download, no data committed. Only DANDI REST metadata + a **bounded byte-range read** of ONE NWB file were fetched. The frozen receptor-sign run (`.22/.21`) and B1 were not touched.

**Target:** DANDI **000981** — "Whole-brain chemosensory responses of both C. elegans sexes" (Seyedolmohadesin, Fu, Torkashvand, …, Cook, Yemini). Current Biology 2026, DOI `10.1016/j.cub.2026.08.040`.

## VERDICT: **DUPLICATE** (dataset already inventoried) · cross-sex *mechanism* test **FOREGONE**; cross-sex *response-model-generalization* (decoding) task **PARTIAL** (feasible but batch≡sex-confounded)

---

## 1. Dedup FIRST — already inventoried (build on, don't redo)

000981 is **already surveyed** in three committed OBRI docs. This inspection **confirms and extends** them with first-hand NWB contents (prior passes read metadata/abstract only):

| Source | What it already said about 000981 |
|---|---|
| `EXP-WORM/OPEN_DATA_EXPERIMENT_SEARCH.md` (ON-3, 2026-11-24) | Candidate **N1 — sex-dimorphism vs sex-specific connectome: FOREGONE** on construct (sex confounds receptor/neuromodulator with wiring) + power (~47 assets split two sexes, first-hop-concentrated). Named "**single most novel** untouched topic," foregone on construct not merely power. Also N5: 000981 as cheap cross-lab first-hop replication, foregone-as-mechanism. |
| `EXP-SNSR/CELEGANS_ASSESSMENT.md` | "**Runner-up interventional set** … sensory/chemosensory stimulation (not targeted single-neuron optogenetics) … weaker as a *causal-circuit* test but a valid secondary perturbation set and a **sex-comparison axis**." `[VERIFIED]` |
| `EXP-SNSR/SNSR_ASSESSMENT.md` · `EXP-DATASCAN/DATASET_CATALOG.md` (row 13) | Listed OPEN / CC-BY / 47 assets, "sensory not named-neuron," second interventional axis. |

**New-vs-duplicate:** the **dataset is a DUPLICATE** of ON-3/SNSR inventory. What is **new in this pass** (not in any prior doc, which had only metadata): the NWB actually ships (a) a **defined 4-stimulus chemosensory panel with per-frame stimulus-delivery labels**, (b) **processed per-neuron ZephIR activity traces**, and (c) **full NeuroPAL named-neuron IDs** — so a stimulus→response *decoding* task is better-posed than ON-3's "sensory stim" prose implied. This does **not** overturn N1's mechanism verdict; it sharpens the distinction between a (foregone) wiring-mechanism claim and a (feasible-but-confounded) descriptive generalization claim.

---

## 2. Access verified + ACTUAL contents inspected

**Access: REACHABLE.** DANDI REST API live (`api.dandiarchive.org`). Published version `0.260910.1747` (2026-09-10, "First public release after publication"), `embargo_status: OPEN`, license **CC-BY-4.0**, **47 assets / 82,267,067,651 bytes (82.27 GB) / 47 subjects**, species *C. elegans*. Keywords: `NeuroPAL, whole-brain imaging, C. elegans, neural activity, sex, hermaphrodite, male`.

**NWB inspected (1 file, bounded range reads only):** `sub-20220327-h4_ses-20220327_ophys.nwb` (asset `17cad649-…`, 1.44 GB). Resolved the S3 signed URL and read the HDF5 header + file tail via HTTP `Range` (≈19 MB total, **not** the 1.44 GB file; raw image-volume chunks are binary and were skipped).

- **Magic `\x89HDF\r\n\x1a\n`** → valid HDF5/NWB.
- Structure strings recovered: `/general/optophysiology/NeuroPALImVol` (+ `/GCaMP`, `/RFP` channels, `BFP`), `NeuroPALImageRaw`, `CalciumImVol` / `CalciumImageSeries`, `imaging_volume`.
- **Processing/derived data:** `ActivityTraces` — *"Neuron activity over time as traces by ZephIR"*; *"Neuron centers as tracked throughout GCaMP video. Formatted as (x, y, z, t)"*; `nwb.epoch`; `session_description`, `session_start_time`.
- **Stimulus:** `StimulusInfo` — *"Denotes which stimulus was released on which frames."* ⇒ an explicit per-frame stimulus-delivery timeline aligned to the imaging.

## 3. STRUCTURE / PHYSIOLOGY / INTERVENTION / BEHAVIOR

- **STRUCTURE:** NeuroPAL multi-channel volume (GCaMP/RFP/… ) with **named-neuron identities**. Alphabetical ID run observed in-file: `ADAL, ADAR, ADEL, ADER, ADFL/R, ADLL/R, AFDL/R, AIA/AIB/AIM/AIN/AIY/AIZ (L/R), ALA, AQR, ASEL/R, ASGL/R, ASHL/R, ASIL/R, ASJL/R, ASKL/R, AUAL/R, AVA…AVL, AWAL/R, AWBL/R, AWCL/R, BAGL/R, …` → **whole-brain head single-cell coverage** (NeuroPAL-standard), i.e. the chemosensory sensory neurons (ASE/AWC/AWA/ASH/ADL/ASK/ASG/ASI/ASJ, AQR/BAG) **and** their downstream interneurons are individually identified.
- **PHYSIOLOGY:** whole-brain **GCaMP calcium** imaging, volumetric, ZephIR-tracked per-neuron traces. (Calcium wall W1 from ON-3 applies: ~1 Hz-class volume rate, sub-second kinetics blurred.)
- **INTERVENTION:** **chemosensory stimulus delivery** (environmental, microfluidic-style), **not** named-neuron optogenetics. Defined stimulus panel recovered from the file: **100 mM NaCl, 450 mM NaCl, 10 mM CuSO₄, 800 mM Sorbitol** (attractive/high salt, aversive copper, hyperosmotic) with a per-frame "which stimulus on which frames" vector. **Stim-response, NOT spontaneous.**
- **BEHAVIOR:** none (immobilized/tracked head imaging; no locomotion readout found — contrast 000776 Flavell).

## 4. Individual-identity + batch + male/herm split (animal-level)

Subject naming encodes sex: `-h#` = hermaphrodite, `-m#` = male, with recording date and animal index.

- **Split: 22 hermaphrodite + 25 male = 47** (confirmed from all 47 asset paths).
- **Batch ≡ sex confound (decisive):** each recording **day is single-sex** except **20220403 (2 h + 2 m)** — the *only* within-day mixed-sex batch. Days: `0327 h×2 · 0329 m×5 · 0403 h×2,m×2 · 0427 h×9 · 0428 m×6 · 0630 h×7 · 0701 m×6 · 1006 h×2 · 1014 m×6`. So **sex is near-perfectly confounded with recording day / imaging batch** — any herm↔male difference is entangled with day-level prep/age/laser effects. This is the single biggest threat to a cross-sex claim and it was not surfaced in ON-3's metadata-only pass.
- Individual identity: per-animal NWB + per-neuron IDs → animal-level and neuron-level identity both present.

## 5. New hypothesis — cross-sex / cross-configuration generalization (exact task + held split)

**Owner's framing (reframed honestly):** not "does the sex-specific *wiring* predict the sex difference" (that is N1, foregone — confounded by receptor/neuromodulator/sensory-complement differences), but **"does a neural-response model trained on one circuit configuration (hermaphrodite) generalize to a different configuration (male) on the neurons the two sexes share?"** — a **decoding/generalization** question, not a mechanism claim.

- **Prediction task:** fit a stimulus→response model `f(stimulus ∈ {100mM NaCl, 450mM NaCl, 10mM CuSO₄, 800mM Sorbitol}, neuron-ID) → response feature` (peak ΔF/F and/or on/off trace, read from `ActivityTraces` gated by `StimulusInfo` epochs), pooled over **training hermaphrodite animals**.
- **Held-out split (across-animal AND across-sex):**
  1. **Within-sex baseline:** held-out *hermaphrodite animals* (whole-animal disjoint) → across-animal generalization floor.
  2. **Cross-sex test:** held-out *male animals* → cross-configuration generalization. Symmetric male→herm direction too.
  3. **Restrict scoring to the sex-shared named-neuron core** (sensory ASE/AWC/ASH/ASK/ASG/ASI/ASJ/ADL + shared interneurons) so sex-specific cells (e.g. male-specific neurons) cannot trivially inflate the gap.
- **Quantity of interest:** does cross-sex transfer degrade *beyond* within-sex across-animal transfer, **on shared neurons**? A gap localized to shared sensory/interneuron responses is evidence that "adult-hermaphrodite config is **not** universal"; no gap beyond the animal-to-animal floor supports approximate universality for shared neurons.

## 6. Size / processing / feasibility

**FEASIBLE on streamed/subset data — the 82 GB is not needed.** The experiment consumes only the **processed** `ActivityTraces` + `StimulusInfo` per-frame labels + segmentation **ID labels** per animal. The 1.3–2.8 GB/file bulk is the raw NeuroPAL/GCaMP **image volumes**, which this task never reads. Streaming just the `/processing` + `/stimulus` groups via remote HDF5 (h5py+fsspec/remfile, lazy) pulls ~tens of MB total across 47 animals. CPU-only. Requires `h5py`/`pynwb`/`remfile` (**not installed in this read-only env** — owner-side setup; flagged, not performed here).

## 7. Small read-only samples only

Honored: DANDI REST metadata + one NWB header/tail via HTTP `Range` (~19 MB), no bulk download, nothing written to `.research_data`, no asset bytes beyond the bounded probe.

## 8. Held-out hygiene — overlap with OBRI held sets

- **No dataset/animal overlap with the SNSR-01 / CELEGANS01 held set**, which is built from **DANDI 001075** (Randi/Leifer optogenetic stim-atlas; 144 identities ≥2 animals, 29 held). 000981 is a different lab/dataset/modality → **no leakage of held-out answers**.
- **Shared element = the NeuroPAL named-neuron LABEL SPACE only** (`ASER`, `AWCL`, … are a universal anatomical vocabulary, not held values). This is not leakage, but **flag:** any future claim that *combines* 000981 with the 001075-based first-hop positive must keep them as **separate test sets** and must not reuse 000981 to tune anything scored on 001075's held identities.
- The cross-sex split above is **internally leakage-safe** iff splits are whole-animal disjoint and the batch≡sex confound is controlled (see §5/§9).

---

## Recommended executable experiment (ONE) — with protocol + leakage-safety

**EXP (decoding, not mechanism): Cross-sex generalization of a chemosensory whole-brain response model.**
Train `f(stimulus, shared-neuron-ID)→response` on hermaphrodite animals; evaluate held-out herm animals (within-sex floor) vs held-out male animals (cross-sex), scored on sex-shared neurons; symmetric both directions.

**Decisive control for the batch≡sex confound (mandatory):** sex is confounded with recording day, so a raw herm→male drop is uninterpretable. Calibrate it against an **across-day same-sex null** — hold out whole *days* within hermaphrodites and measure across-day (same-sex) degradation; the cross-sex drop must **exceed** this across-batch degradation to be attributed to sex/configuration. Use the one mixed-sex day **20220403 (2 h + 2 m)** as the single within-batch sex anchor. Report the cross-sex effect **net of** the across-day effect, with a bootstrap CI over held animals, and refuse any conclusion if the two are indistinguishable.

**Honest note on whether the stimulation metadata supports a clean prediction task.** The supervised task is **well-posed**: there is an explicit per-frame stimulus-delivery vector and a defined 4-stimulus panel, so stimulus→response fitting and across-animal/across-sex held-out splits are clean and powered-enough at the animal level (22 vs 25). **But** the *interpretation* is not clean in two ways ON-3 and this inspection together establish: (1) a cross-sex response difference confounds **receptor expression, sensory-neuron complement, and neuromodulatory tone** with any wiring/configuration story (N1 construct failure — so this must be framed as **descriptive generalization**, not a wiring-mechanism test); and (2) **sex ≡ recording batch** with only one mixed-sex day, so the control in the paragraph above is weak and the experiment can only *bound*, not cleanly resolve, the sex effect. Recommendation: run it **only** as a pre-registered descriptive generalization probe with the across-day null as the pass/fail gate; do **not** advance it as a connectome/mechanism claim. Consistent with ON-3's FOREGONE-for-mechanism and the convergent data-limited structure→function verdict.

### Provenance / honesty footer
Inspection/triage only; no code run, no fit, no sweep, no GPU, no bulk download, no outreach (director commits this md). Access + contents verified live 2026-11-25 via DANDI REST API (dandiset + version + asset list) and a bounded HTTP `Range` read of one NWB's HDF5 header/tail (~19 MB; raw image chunks skipped). Honesty boundaries: `[MEASURED]` calcium ≠ voltage/spikes; across-animal identity pooling ≠ a reconstructed individual; a cross-sex decoding-generalization result ≠ a wiring-mechanism claim. 000981 remains **FOREGONE as a connectome-mechanism test** (ON-3 N1) and is **DUPLICATE** at the inventory level; the only net-new executable item is the batch-confound-gated **descriptive** cross-sex generalization probe above.
