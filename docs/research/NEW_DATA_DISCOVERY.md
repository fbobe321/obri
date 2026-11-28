# NEW_DATA_DISCOVERY — independently-verified inventory of NEW public biological data for OBRI

**Date:** 2026-11-14 · **PRD:** v2.2 Program F (P0) · **Owner:** data-discovery agent
**Mandate:** find NEW publicly-accessible biological observations that can independently test OBRI's
models WITHOUT waiting for correspondence; verify **actual file retrievability** (not availability
statements, PRD §8.4); do **not** re-audit the known-blocked four (Stahl / Davidson / Handler /
Yamada — confirmed request-only) or the already-known DANDI sets (000727, 001869, 000023, 001336,
001850, 001603). Tie each candidate to a specific **open** OBRI question.

**Method:** DANDI REST API sweep (`search`, assets, versions) + bounded NWB **header streaming** via
HTTP range requests (the `projectv/living/fly_nwb.py` pattern; nothing downloaded in bulk) + WebSearch
across Zenodo/figshare/GEO/OSF/BioStudies/Dryad. Reproducible verification:
`experiments/EXP-NEWDATA01/verify_000289.py`.

---

## HEADLINE (highest-priority finding)

> **DANDI 000289 is a NEW, publicly-retrievable, SENSORY-EVOKED fly calcium recording with USABLE
> stimulus timing and SEGMENTED identified cells — and it falsifies the premise that blocked the
> FLY11/FLY12 program.** EXP-FLY12 / EXP-FLY08c concluded *"no publicly streamable fly sensory-evoked
> whole-brain calcium with usable stimulus timing exists"*, limiting FLY12 to a held-out **anatomical**
> target. 000289 provides exactly that missing thing for the **visual-cue → central-complex (EPG ring
> attractor)** pathway, enabling a held-out biological **ACTIVITY** prediction. **This is the one NEW
> public dataset that genuinely enables an independent OBRI evaluation** → scoped as EXP-NEWDATA01.**

---

## Prioritized verified inventory

### P1 — DANDI 000289 · EPG ring-attractor, visual cue · **accessible-raw + accessible-processed** ✅ ENABLES AN EVAL
| field | value (VERIFIED by streaming) |
|---|---|
| Source / pub | Wilson Lab (Harvard/HHMI); Basnak et al., *"Uncertainty and learning in a biological ring attractor"* (in prep) |
| Access class (§8.4) | **accessible-raw AND accessible-processed** — streamed NWB header + ROI/cue series in 3 range requests; OPEN, no embargo |
| License | **CC-BY-4.0** (permits reuse with attribution) |
| Retrievability proof | `verify_000289.py`: streams `sub-30` (0.11 GB) header → indicator GCaMP7f, 9.18 Hz, PB, session *"fly presented with a bright visual cue rotating in open loop"* |
| Measurement | 2-photon calcium (GCaMP7f) of **EPG compass neurons** (identified cell class, in FlyWire/hemibrain) |
| Raw vs processed | **both**: raw `TwoPhotonSeries` (int16 movie) **and** processed `RoiResponseSeries` (~31 segmented ROIs) + ROI masks |
| N | **66 flies / 221 sessions**; 23 flies multi-session (cue-reliability **learning** / longitudinal) |
| Stimulus | **rotating bright visual cue**; cue azimuth **co-recorded at the imaging rate** (`behavior/Position/SpatialSeries`, rad, "0 = cue in front"); reliability varied |
| Anatomy | EPG tiling of the PB; wedge↔glomerulus topography known → **R2-R3** cell-class/columnar (better than 000727's R1-R2 voxel) |
| Temporal res | **9.18 Hz** (≈5× faster than 000727 at 1.88 Hz, 001869 at 1.0 Hz) |
| Evoked signal | **CONFIRMED**: held-out circular decode of cue azimuth from the 31 EPG ROIs — **MAE 57° vs 85° shuffled-cue null** (chance ~90°), ordering-independent. This is the signal 000727/001869 voxel data lacked (FLY08d/FLY10 nulls). |
| OBRI question | **FLY12** (sensory-entry stimulus-locked evoked) + **FLY11** (why connectome→activity fails) — on a *measured activity* target, not only anatomy |
| Enables eval? | **YES** — held-out activity prediction from a connectome-grounded ring-attractor forward model (ER/ring → EPG), driven by the labeled cue, held out across flies. **Scoped: `experiments/EXP-NEWDATA01/SPEC.md`.** |
| Caveats | Different individual than connectome (never R4); **visual→central-complex, not taste→SEZ** (different channel, same test class); **does NOT** address mushroom-body plasticity (BV01/PL10/valence/DopR); pilot SNR from the shortest session. |

### P3 — DANDI 000296 / 001205 · optic-lobe (Mi1) visual · accessible-raw-only (no in-file segmentation/stim)
- 000296 "Drosophila visual neural responses to stochastic stimuli" (745 GB, Mi1, GCaMP6f, 13 Hz) and
  001205 "Adaptation to visual sparsity…" (139 GB, Mi1, 13 Hz). CC-BY-4.0, OPEN. **Verified:** raw
  `TwoPhotonSeries` only — **no `RoiResponseSeries` and no in-NWB stimulus presentation**. Identified
  cell type (Mi1) but segmentation + stimulus alignment would have to be rebuilt externally.
- OBRI tie: 001205 touches the **adaptation** theme (cf. AdEx HUM02/FLY21), but the optic-lobe loop is
  far from the MB/sensory-entry focus and the in-file product is thin. **Access class: accessible-raw,
  not analysis-ready.** Low priority vs 000289.

### P4 — DANDI 000247 · oviposition descending neurons (oviDN) · accessible (identified, behavior-linked)
- Drosophila oviDN 2-photon calcium during head-fixed walking/egg-laying (194 files, 30 GB, CC-BY).
  Identified cell type but **action/behavior**-linked, **not sensory-evoked** → does not fit FLY12's
  sensory-entry need. Noted for completeness.

### Secondary note — DANDI 000289's visual sibling datasets confirm the pattern
The Wilson/CX ecosystem (ring-attractor, visual cue) is where public **segmented + stimulus-labeled**
fly calcium actually lives; the olfactory/MB side does not (see Gap below).

---

## Independently-verified NEGATIVES (important — prevent re-searching these)

| dataset | title | VERIFIED status |
|---|---|---|
| **DANDI 000560** | "Calcium imaging of odor responses in the fruit fly **mushroom body**" | **EMPTY** — draft status `Invalid`, **0 assets**. An on-target title with **no retrievable data**. (Exactly the §8.4 trap: appears in search, delivers nothing.) |
| **DANDI 001369** | "Circuit dynamics of the **olfactory pathway during olfactory learning**" | **EMPTY** — 0 files; description is just "DANDI repository for the paper." |
| **DANDI 000227** | "Electrophysiological recordings in protein hunger neurons" | **EMPTY** — 0 files. |
| DANDI 001565 | "Preliminary … compass-input pathway (GLNO)" | Retrievable but **tdTomato reference channel, noduli, no ROI, no stimulus** in file; "preliminary". Low value. |
| DANDI 000555 | "Conserved neural dynamics across species in olfaction" | **Mouse** olfactory bulb (not fly). |

---

## Honest EVIDENCE GAP (mushroom-body plasticity — the BV01 / PL10 / PL13 / DopR questions)

**No NEW public raw or processed dataset exists to test the open mushroom-body plasticity questions.**
Verified across DANDI (the only on-target MB/olfactory-learning dandisets — 000560, 001369 — are
**empty placeholders**) and WebSearch (Zenodo/figshare/GEO/OSF/Dryad): the MB-plasticity literature
(Davidson 2023, Yamada 2024, Handler 2019, Cohn 2015, trace/delay conditioning Grover 2022, etc.)
deposits **code (Zenodo) but not raw calcium/ephys**. The four decisive papers remain **request-only**
(unchanged; not re-audited here). Therefore:
- **BV01** (MB plasticity gradient), **PL10** (STDP-vs-two-pathway; the DopR1/DopR2-KO decider),
  **PL13** (valence readout) remain **public-data-blocked**. No new public data manufactures these.
- This is a **valid, required deliverable** per §8/§10.1: the gap is reported honestly rather than
  papered over with a manufactured experiment.

---

## What was produced
1. **This inventory** (verified, prioritized, honest access classes).
2. **`data-manifests/dandi_000289_epg_ringattractor.yaml`** — provenance manifest for the one
   genuinely-accessible NEW dataset (stream-only; nothing downloaded).
3. **`experiments/EXP-NEWDATA01/`** — `verify_000289.py` (reproducible retrievability + evoked-signal
   proof) + `SPEC.md` (pre-committed, biologically-justified held-out activity-prediction evaluation
   for a follow-up agent). The eval is **scoped, not fitted** — no positive manufactured.

## Bottom line
- **One NEW public dataset genuinely enables an independent OBRI evaluation: DANDI 000289** (EPG ring
  attractor, visual cue). It upgrades FLY11/FLY12 from a held-out *anatomical* target to a held-out
  *activity* target, in precisely the stimulus-locked sensory-entry regime FLY11 recommended.
- **The mushroom-body plasticity questions (BV01/PL10/PL13/DopR) stay data-blocked** — the on-target
  public datasets are empty and the key recordings are request-only. Reported as an honest gap.
