# EXP-DANDI001623 — Readiness audit: Dunn et al. 2025 closed-loop opto + whole-brain C. elegans

**Date:** 2026-11-26 · **Agent:** OBRI VERIFIED-PILOT (Data Expansion campaign, CPU/web only)
**Evidence class:** data_characterization (metadata + minimal byte-range NWB streaming; NO bulk download; NO modeling; NO biological claim)
**Dataset:** `DANDI:001623` v`0.251015.0312` — "C. elegans whole-brain imaging datasets (NeuroPAL and timeseries)"
**Paper:** Dunn, Costello, Borchardt, Sprague, Chiu, Miller, L'Etoile, **Kato** (UCSF). *Current Biology* 35(22):5582-5593 (2025); preprint bioRxiv 10.1101/2024.08.11.607402 v2 ("Working memory by distributed neural oscillators in a simple nervous system").
**License/access (VERIFIED at API):** `spdx:CC-BY-4.0`, `dandi:OpenAccess`. 95 assets / 95 subjects / 774,224,141,637 bytes (~774 GB). Contact: Raymond Dunn.

---

## VERDICT: **NO-GO-to-download** (SCOPED NEGATIVE — readiness, not a biological result)

The optogenetic perturbation is **REAL and genuinely per-neuron-targeted in the publication**, but it is **NOT present, in any usable form, in the DANDI NWB files.** The archived NWBs contain **raw microscopy image volumes only** — no optogenetic stimulus series, no extracted ΔF/F traces, no neuron-identity labels, no behavioral readout, no trial/stimulation table. This is exactly the gate the data audit flagged ("if the NWBs lack a usable per-neuron optogenetic label → STOP, scoped negative"). **Do not download the 774 GB.**

---

## 1. What was actually done (method, lawful, minimal)

- DANDI REST API (metadata, license, asset listing) + **byte-range HDF5 streaming** of **3 NWBs** (one per acquisition-year cohort), via a minimal `requests` Range reader (`rangefile.py`) + `h5py` lazy open. `remfile`/`pynwb`/`dandi` are not installed in this env; the Range reader is the functional equivalent. **No NWB copied to disk; no data committed** (probe outputs written to `/tmp` only).
- Files streamed (group structure + tiny arrays only; raw image stacks never materialized):
  - 2024 cohort: `sub-20240426-23-12-40` (2.12 GB, smallest asset)
  - 2022 cohort: `sub-20221106-21-00-09` (2.65 GB; the audit-named example)
  - 2023 cohort: `sub-20230317-12-27-51` (2.70 GB)

## 2. Confirmed NWB structure — identical pattern across all 3 cohorts

```
root: [acquisition, analysis, file_create_date, general, identifier,
       processing, session_description, session_start_time, specifications,
       stimulus, timestamps_reference_time]

acquisition/
  CalciumImageSeries   data [1000,1000,240,12] uint16   (raw GCaMP volume)
  NeuroPALImageRaw     data [4,48,240,1000]   uint16   (raw NeuroPAL multichannel volume)
general/optophysiology: CalciumImVol, NeuroPALImVol   (imaging-volume metadata only)
general/optogenetics:   ABSENT
stimulus/presentation:  EMPTY
stimulus/templates:     EMPTY
processing:             EMPTY   (no ophys/DfOverF, no ImageSegmentation, no behavior)
analysis:               EMPTY
intervals:              ABSENT  (no trial / stimulation table)
specifications (ndx):   core 2.7.0, hdmf-common, hdmf-experimental,
                        ndx-multichannel-volume 0.1.12   (raw-volume converter ONLY;
                        NO ndx-optogenetics / no stimulus extension)
session_description:    placeholder ("Add a description for the experiment/session...")
```

**The NWBs are raw 4-D image volumes + imaging-device metadata. Nothing else.** `variableMeasured` and `measurementTechnique` are also empty in the DANDI summary metadata (confirms the audit's note). Keywords on the dandiset do include "optogenetics", "closed loop", "short-term memory" — but that is the only machine-readable trace of the perturbation anywhere in the archive.

## 3. The five requested characterizations

1. **Optogenetic perturbation series — ABSENT from the NWBs.** `stimulus/presentation` is empty; no `OptogeneticSeries`, no `OptogeneticStimulusSite` under `general`; no stimulation interval table. Timing / targeted-neuron / waveform / per-animal event count are **not recoverable from DANDI**. (Per the paper they exist: AWA via an AWA-specific promoter + DMD, and SMDD/SMDV via single-neuron promoters + DMD localized to ~5×5 µm; WOrMsChRmine opsin; closed-loop, phase-/posture-timed; ~4–8 s (and ~48 s) stimulations, repeated within each 16–24 min recording — but none of this is logged in the archived files.)
2. **Whole-brain GCaMP — PRESENT but RAW ONLY.** `acquisition/CalciumImageSeries` is a raw uint16 volume stack (e.g. [1000,1000,240,12]); there is **no extracted ΔF/F, no ROI/segmentation, no per-neuron trace, no sampling-rate-stamped time series.** Using it means re-running the lab's `eats-worm`/Napari registration+segmentation pipeline from scratch.
3. **Neuron identity (NeuroPAL) — RAW image only, NO labels.** `acquisition/NeuroPALImageRaw` is the multichannel volume; there is **no PlaneSegmentation, no name/identity annotation table.** The paper's identities (45–140 neurons/recording, assigned **by hand**) are not in the NWBs.
4. **Behavior readout — ABSENT from the NWBs.** No behavior processing module, no velocity/posture/head-curvature/turn series, no ethogram, no common-clock behavior variables.
5. **Across animals with the full opto+GCaMP+identity+behavior combination (in DANDI): 0 of 95.** Every usable derived layer is missing from every file. Subject-year split: 2024 = 50, 2023 = 37, 2022 = 8 (all raw-only).

## 4. Second, independent wall — the paper's own design (beyond the NWB gap)

Even if the derived layers were obtained from the lab, the reframed-mission **prize** ("within-animal + causal + behavior + whole-brain, together") is **not realized in a single recording class** in this study:
- **Whole-brain GCaMP + targeted opto** was done in **immobilized / paralyzed** worms (microfluidic chip, 5 mM tetramisole). Behavior there is **fictive** (neural command-state reversals), not free locomotion.
- **Opto + real behavior** (posture-timed AWA stim → turn decisions while crawling on agar) was done in **freely-moving** worms with **no whole-brain imaging / no identity**.

So the behaving-causal-whole-brain combination does not co-occur in one animal/recording. The imaging-opto arm is, in structure, close to the **immobilized stim→whole-brain class OBRI already probed** (Randi/001075) — materially upgraded by closed-loop single-neuron DMD targeting of specific command neurons (AWA/SMDD/SMDV) and an oscillator/memory framing, but **immobilized**, so it is a within-animal causal-whole-brain endpoint with **fictive** (not free) behavior.

## 5. Is a decisively-powered within-animal held-out-perturbation test plausible? — NO, from this data as archived

- **Causal stimulus variable (which neuron, when, how long): not in the data.** You cannot define held-out perturbation events, matched stimulus-only controls, or target-marginal controls without the stim log — which DANDI does not contain and WormID.org does not separately host (it links back to the same DANDI deposit; Kato entries "RLD"/"SK1" = "single cell optical stimulation").
- **The endpoint's inputs (traces, identities, behavior) all require the lab's full manual/semi-automated extraction pipeline** over 774 GB of raw volumes — not a data-analysis pilot but a data-reconstruction project, with the critical causal annotation still absent at the end.
- Therefore the "predict whole-brain / behavioral response to a withheld targeted opto perturbation in the same animal" endpoint is **not powerable from DANDI:001623 as it stands.** It hits a data-completeness wall (derived layers + stim log absent), on top of the design wall in §4.

## 6. Honesty ledger

- The perturbation **is real and per-neuron-targeted in the publication** (genetic single-neuron promoters + DMD spatial restriction) — the failure is **archive completeness**, not the underlying experiment. This is a *new endpoint class* (closed-loop within-animal single-neuron causal), **not** a re-run of a known negative; it simply is **not usable from the open archive**.
- Calcium ΔF/F ≠ voltage; NeuroPAL = identity/position, NOT wiring; immobilized imaging ⇒ fictive (not free) behavior; any across-animal pooling inherits the standard ceiling. A pilot ≠ a result.
- Lawful throughout: CC-BY-4.0, DANDI public API + presigned S3 byte-range GET; 0 bytes bulk-downloaded; ~7 MB total streamed across 3 files; no paywall/anti-bot bypass; no data committed.

## 7. Recommendation

- **Do NOT download** DANDI:001623 for a causal perturbation experiment. The archived NWBs are raw image volumes; the causal stimulus log, traces, identities, and behavior are not present and not openly hosted elsewhere.
- If this endpoint is still wanted, the **only** path is a **direct data request to the Kato lab** (Saul.Kato@UCSF.edu / R. Dunn) for the **derived** per-recording products: stim logs (neuron + timing + waveform), extracted identified ΔF/F traces, and behavior — on a common clock. That is an **owner-gated outreach decision (DO-NOT-SEND under current boundaries)**, not a pilot action.
- Log in ORKB as: `DANDI:001623` — **ACCESS-BLOCKED-FOR-ENDPOINT** (open raw images, but causal/derived layers absent from the open deposit); dedup-clean (new subjects, new lab vs held Flavell/Randi deposits); keep for a possible future *raw-imaging* reprocessing track only if the lab's pipeline + stim logs become available.

### Artifacts (code only; committed)
- `rangefile.py` — minimal HTTP byte-range file object for h5py (remfile substitute)
- `probe_stim.py` — targeted group/stimulus/processing probe (the decisive script)
- `probe_full.py`, `probe_lean.py` — earlier full/lean structure probes
