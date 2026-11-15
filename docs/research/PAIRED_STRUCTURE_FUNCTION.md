# Paired human structure+function datasets — discovery & ranked inventory (EXP-HUM05)

**Date:** 2026-11-12 · **Track:** human cortical (Functional-Data+Discovery) ·
**Priority:** HIGH (project lead) · **Method:** inspect/metadata-only probe (urllib; no bulk download)
**Artifacts:** `experiments/EXP-HUM05/search_paired.py`, `.../ranked_inventory.json`, `.../probe_results.json`

## The question
The *only* route to human **internal-mechanism** validation is a **PAIRED** dataset: the
**same human neuronal specimen** (same cell / culture / organoid / cortical sample) with **BOTH**
functional activity (calcium or ephys) **AND** structural characterization (morphology /
connectivity / imaging). Without pairing, structure (H01) and function (organoid MEA, Patch-seq)
are **different specimens** → population priors only, no same-circuit validation (PRD §5; mirrors
the fly R-grade problem recorded in `HUMAN_CORTICAL_INVENTORY.md` §5).

## Headline result
- **Realistic best option (single-cell):** the **Allen Cell Types Database** has **164 human
  neurons** with a **reconstructed morphology (SWC)** *and* ephys of the **SAME cell** (413 human
  cells have ephys; 164 of those also have a reconstruction). Both the SWC and the ephys NWB are
  openly downloadable via the Allen RMA API. **This is a genuine same-specimen human
  structure+function pairing — the one that is actually in reach.**
- **The local DANDI 000023 "Patch-seq" is EPHYS-ONLY and is *not* a pairing.** Its NWBs carry only
  `intracellular_ephys` (+ a `spikes` processing module); **no morphology is bundled**, and the
  000023 specimen_ids have **0 reconstructions** in the Allen DB (checked 674562997, 685740095,
  567704703). There is **zero overlap** between the 000023 cells OBRI already uses and the 164
  reconstructed cells. So despite the "Patch-seq" name, 000023 supplies **no structure**.
- **Best circuit-scale candidate:** **DANDI 001850** (human cortical organoid, `sub-hCO-MEA-…`)
  is a real **same-organoid multimodal** set — `ecephys+ophys.nwb` (MEA electrical + GCaMP8s
  calcium, co-registered in one session) plus TIF imaging stacks. "Structure" here = spatial
  fluorescence imaging + electrode geometry, **not** a connectome.
- **No public HUMAN EM-connectomics with co-registered function exists.** H01 has no function;
  the EM+calcium gold standard (MICrONS) is **mouse**. Explicit gap.

## Ranked inventory

| # | Candidate | Structure | Function | Same specimen? | Resolution | Access |
|---|---|---|---|---|---|---|
| **1** | **Allen Cell Types human** (164 cells) | SWC morphology (per cell) | patch-clamp ephys (same cell) | **YES** | **single cell** | Allen ToU, open API |
| **2** | **DANDI 001850** human cortical organoid | TIF imaging (positions/geometry) | MEA + calcium (ophys), same organoid | **YES** | circuit/organoid | DANDI, open; ~19.7 GB |
| 3 | DANDI 000023 Patch-seq (LOCAL) | **none** | human ephys | **no** | — | CC-BY-4.0 (local) |
| 4 | H01 + human functional sets | EM morphology+graph | separate ephys/MEA/STP | no (diff. donors) | population | H01 public (GCP) |
| 5 | Human EM + co-registered function | — | — | **does not exist** | — | — |

Full per-candidate detail (sizes, identifiers, concrete OBRI use, limits) is in
`experiments/EXP-HUM05/ranked_inventory.json`.

## Rank 1 in detail — Allen same-cell morphology + ephys
- **What it is:** Allen IVSCC human neurons (donor specimens `H16.*` / `H17.*`). A subset carries a
  full dendritic/axonal **SWC reconstruction** *and* the intracellular ephys of the **same recorded
  neuron**. Bounded probe (specimen `531526539`, H16.06.007.01.07.04): reconstruction `582653938`
  with 3 SWC well_known_files, and `ephys_result 531526519` with 3 ephys well_known_files — both
  retrievable at `http://api.brain-map.org/api/v2/well_known_file_download/<id>`.
- **Size/access:** tiny per cell (SWC ~0.1–1 MB; ephys NWB ~10–60 MB). Allen Institute Terms of Use
  — free for research with attribution; open API, no auth for metadata or file downloads.
- **How OBRI uses it (concrete spec):**
  1. Pick a handful of the 164 cells; download SWC + ephys for each (a few hundred MB total).
  2. Build a **compartmental** neuron model (the N4 rung) whose **morphology is set directly from
     the cell's own SWC** — soma/dendrite geometry is now a *measured structural constraint*, not a
     free parameter.
  3. Fit/validate active conductances against that **same cell's** ephys (f–I curve, subthreshold
     impedance, spike shape), with a **held-out** sweep split as in EXP-N01/N02.
  4. Score: does a **morphology-constrained** model predict the cell's own held-out recordings
     better than a morphology-free point model (AdEx baseline from EXP-N01/N02)? That delta is a
     **same-specimen internal-mechanism** result — structure constrains the model and function
     validates it **on the identical neuron**, at single-cell scale (not circuit scale).
- **Why it matters:** OBRI's current human result (EXP-N01/N02) fits ephys with **no structural
  constraint**. Rank 1 is the first chance to make *structure* load-bearing on the *same* human
  cell — the directive's "only route to internal-mechanism validation," realized at the scale where
  it is actually achievable.

## Rank 2 in detail — DANDI 001850 organoid (circuit-scale cross-modal)
- `ecephys+ophys.nwb` co-registers **MEA electrical** with **GCaMP8s calcium** on one hCO, under
  microstimulation (e.g. 50 µA/10 ms/20 Hz) and glutamate dosing; TIF stacks image the same mesh.
- **OBRI use:** same-circuit **cross-modal** validation — a model reproducing the organoid's MEA
  spiking must *also* reproduce its calcium dynamics. Directly engages **NI04** (Ca/SK
  identifiability: "τ_Ca needs optical calcium"). The imaging gives electrode→cell registration, so
  a small-circuit model has spatial structure validated against **two** functional readouts of the
  **same specimen**.
- **Caveat:** "structure" is imaging (positions/geometry), not connectivity; organoid ≠ native
  cortex; DANDI species tag is absent (hCO inferred human from subject naming).

## Honest limits
- Paired **same-specimen** human structure+function is genuinely rare. It is **solved at single-cell
  scale** (Rank 1, in reach now) and **absent at connectome scale** (Rank 5 does not exist for
  human). Rank 2 is the only circuit-scale same-specimen option and trades connectivity for imaging.
- 000023's "Patch-seq" name must **not** be read as a pairing: no morphology/transcriptomics is
  co-deposited, and none is retrievable for its exact specimen_ids.
- H01 pairing stays population-level (different donors) — no mechanistic-reconstruction credit
  (PRD §5).

## Recommendation
Adopt **Rank 1 (Allen same-cell morphology+ephys)** as the concrete paired-structure+function
experiment for the human track — small download, open access, a true single-cell pairing, and a
clean extension of EXP-N01/N02. Keep **Rank 2 (001850)** as the circuit-scale follow-up tied to the
NI04 calcium question. Reproduce the probe any time with
`experiments/EXP-HUM05/search_paired.py`.
