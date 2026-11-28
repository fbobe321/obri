# DANDI:001075 worm NWB processing — QC summary (INFRA job)

**Date:** 2026-11-27 · **Processor:** `process_worm_nwb.py` (fixed protocol) ·
**Env:** `${ENV_PREFIX}/bin/python` (h5py 3.16, numpy) ·
**Source:** `${OBRI_DATA_DIR}/dandi/001075/` (110 `desc-segmentation_ophys+ogen` NWBs, verified 110/110)

## Result: 110 / 110 processed, 0 failures (~98 s total, CPU)

Each file → compact `<stem>.npz` (gitignored bulk) + `<stem>.qc.json`. Derived data per animal:
- **Neural activity traces** — the two pump-probe optical channels
  (`InterpolatedGreen/RedSignal`, plus `Base*`), shape `T×N`, with per-trace timestamps
  and ROI table_region. Ratiometric green/red stored as a convenience (raw channels are
  source of truth — **no silent modality conversion**).
- **Stimulus / perturbation events** — `intervals/OptogeneticStimulusTable`
  (start/stop time, power, stimulus_site, pattern, targets, target_pumpprobe_id).
- **Neuron identities** — PumpProbe `neuropal_ids` (per trace column) + centroids;
  NeuroPAL labels + confidences where present.
- **Provenance** — source path, sha256 (head), dandiset, NWB identifier embedded in npz + QC.

## Key numbers (across 110 animals)

| metric | min | median | max |
|---|---|---|---|
| n_neurons (recorded ROIs) | 80 | 125 | 281 |
| n_timepoints | 393 | 3800 | 5848 |
| sampling (Hz) | 1.996 | 1.996 | 1.996 |
| n_stim_events (optogenetic) | 3 | 54.5 | 92 |
| NaN fraction (primary trace) | 0.000 | 0.015 | 0.364 |
| duration (s) | 196 | 1902 | 2925 |
| n_identified_neurons (NeuroPAL) | 59 | 98 | 191 |

**Notes / caveats.** Sampling is uniform ~2 Hz across the cohort. NaN fraction is low
(median 1.5%) but one animal reaches 36% on its primary (green) channel — downstream
reconstruction must mask NaNs per-neuron, not assume dense traces. "n_identified_neurons"
counts the NeuroPAL whole-volume segmentation labels (can exceed the n_neurons of the
pump-probe functional traces; the two segmentations are distinct ROI sets). This is
engineering-grade derived data for benchmark input only — **not a biological
reconstruction claim**.
