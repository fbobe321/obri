# ALLEN00 — Allen Brain Observatory Neuropixels: access verification, licensing, suitability & feasible-experiment design

**Date:** 2026-11-17 · **PRD:** v2.3 Program B (open neural recording data) · **Milestone:** M1 (dataset access verified) ·
**Agent:** OBRI Agent (recon) — Workstream B Neuropixels · **Evidence class:** `data_characterization` — **NO modeling
result, no held-out prediction, no biological fit claimed.** · **Method:** DANDI REST metadata + bounded NWB streaming
(remfile+h5py partial reads, metadata + ≤5-element slices only — **NO bulk download**).
**Artifacts:** `experiments/EXP-ALLEN00/allen_access.json`, `.../dandi_meta_probe.py`, `.../stream_units_probe.py`,
`.../stream_stim_probe.py`, `.../stream_000022_probe.py`.

## The question (PRD §Program B, M1)
What Allen Visual Coding Neuropixels data is **accessible to OBRI + licensed**, and what is the **strongest feasible
held-out-stimulus neural-response-reconstruction experiment** it supports? This is **access verification + suitability
+ design**, NOT modeling and NOT bulk acquisition.

## Headline findings
- **Both dandisets are OPEN, anonymous, and CC-BY-4.0 — license VERIFIED in DANDI metadata** (`spdx:CC-BY-4.0`, not
  null — unlike MICrONS 000402). No token, no registration, no access restriction. **No access blockers.**
- **Access PROVEN by streaming** one session NWB from each dandiset (anonymous S3 range reads; no credentials; no full
  download). Spike times, per-unit QC, stimulus tables, electrode brain-area labels, and behavioral covariates all read
  successfully from partial reads.
- **000021 "Brain Observatory 1.1"** = **32 mice, 214 files, 477.6 GB**. Rich, diverse stimuli → **best for held-out
  STIMULUS generalization** (118 distinct natural scenes, drifting gratings over an 8-direction × 5-temporal-frequency
  grid, static gratings, 2 natural movies, gabors, flashes).
- **000022 "Functional Connectivity"** = **26 mice, 169 files, 375.0 GB**. High-repeat design (75× drifting gratings,
  contrast series, dot motion, many-repeat natural movie; **no natural scenes / no static gratings**) → **best for
  estimating the shared-vs-private variance ceiling** (repeat-reliability + noise correlations), the complement to 000021.
- **Longitudinal is DATA-BLOCKED:** **one session per subject** in both. Cross-session generalization (NL03) is **not
  claimable** here; **do not fabricate sessions by splitting one recording** (PRD §11 safeguard).

## Access verification (PROVEN)
| Dandiset | Name | License | N mice | Files / size | Access | Proof |
|---|---|---|---|---|---|---|
| **000021** | Visual Coding Neuropixels — Brain Observatory 1.1 | **CC-BY-4.0 (verified)** | 32 | 214 / 477.6 GB | anonymous | streamed `sub-699733573_ses-715093703.nwb` (2.86 GB) partial |
| **000022** | Visual Coding Neuropixels — Functional Connectivity | **CC-BY-4.0 (verified)** | 26 | 169 / 375.0 GB | anonymous | streamed `sub-744912845_ses-766640955.nwb` (2.88 GB) partial |

**Streamed from 000021 session `ses-715093703` (one bounded read):**
- **Units:** 2,779 sorted units; 131,242,535 total spikes; full QC columns (`snr`, `quality` [`good`/…],
  `presence_ratio`, `isolation_distance`, `firing_rate`, `isi_violations`, `amplitude_cutoff`, `d_prime`,
  `waveform_duration`, `peak_channel_id`, `spike_times`, `spike_amplitudes`, `waveform_mean`). First-unit spike times
  read directly (e.g. 31.49, 32.92, 35.51 s).
- **Electrodes:** 2,304 sites, CCF-registered. Areas: visual cortex **VISp (93), VISl (83), VISrl (174), VISam (82),
  VISpm (65)**; thalamus **LGd (122), LP (138), PO (57)**; hippocampus **CA1 (383), CA3 (67), DG (169)**; midbrain
  **APN (112), MB (10)**.
- **Stimulus interval tables:** `drifting_gratings` (628 presentations; orientation × temporal_frequency [1,2,4,8,15 Hz]
  × spatial_frequency × contrast), `static_gratings`, `natural_scenes` (5,950 presentations of **118 distinct images**),
  `natural_movie_one`, `natural_movie_three` (36,000 frame-indexed rows), `gabors` (RF mapping), `flashes`, `spontaneous`.
- **Behavioral/state modules:** `running` (running_speed, running_wheel_rotation), `eye_tracking_rig_metadata`,
  `optotagging` (Cre-line inhibitory-type ID), `stimulus`.

**Streamed from 000022 session `ses-766640955`:** 2,890 units; stimulus set =
`drifting_gratings_75_repeats`, `drifting_gratings_contrast`, `dot_motion`, `gabors`, `flashes`,
`natural_movie_one_more_repeats`, `natural_movie_one_shuffled`, `spontaneous` — **confirmed distinct** from 000021.

## Provenance (PRD §9)
- **Source:** Allen Institute for Brain Science — Visual Coding Neuropixels. **Publication:** Siegle et al., *Survey of
  spiking in the mouse visual system reveals functional hierarchy*, **Nature 592:86–92 (2021)**,
  **doi:10.1038/s41586-020-03171-x**. **Accession:** DANDI 000021 / 000022 (record `doi` field null → cite the paper DOI
  + accession). **Modality:** extracellular Neuropixels 1.0 (≤6 probes/session, ~384 sites/probe; AP 30 kHz → spike-sorted
  spike times + QC; LFP downsampled in per-probe `_ecephys.nwb`). **Processed, not raw** (no AP continuous in NWB).
  **Behavioral labels:** running, eye/pupil, optotagging. **Anatomy:** CCF-registered electrode locations.
  **Checksums:** per-asset sha2-256 + etag via DANDI API (e.g. 000021 session file sha2-256
  `8bf172c5…429406a`). **Access restrictions:** none. **License:** CC-BY-4.0 (reuse with attribution; no PII — mouse data).
- **Limitations:** single session/subject (no longitudinal); spike-sorting/QC noise (filter on `quality='good'`,
  `isi_violations`, `presence_ratio`); unit yield varies by probe/area; a neuron's private variability is physically
  unrecoverable from co-recorded neurons; no EM/structural coregistration (that is Program C / MICrONS).

## Competent published baseline (to reproduce first)
- **Stimulus-only encoder** = Siegle-2021 / AllenSDK ecephys per-unit tuning metrics (orientation/direction/temporal-
  frequency tuning, natural-scene selectivity, running modulation). This is the "information free of the population"
  anchor baseline — reproduce it on a bounded subject subset before any reconstruction model.
- **Missing-neuron reconstruction baseline family:** population-coupling model (**Okun et al., Nature 2015**, *Diverse
  coupling of neurons to populations in visual cortex*) and GLM coupling filters (**Pillow et al., Nature 2008**). These
  define "predict a held-out neuron from the co-recorded population."

## Proposed strongest feasible experiment — EXP-ALLEN-RECON (design only; NOT run)
**Primary question:** how much individual-neuron response information can be recovered from **incomplete population
measurements**, and how much is physically **private** to the neuron?

**Falsifiable hypothesis — H1:** a held-out neuron's trial-resolved response to **held-out stimuli** is predicted from
the co-recorded population significantly better than from stimulus identity alone (population coupling carries extra,
cross-validated information). **Null H0:** given the stimulus, co-recorded activity adds no held-out-stimulus predictive
power. **Falsified** if population-conditioned models do not beat the stimulus-only encoder at equal budget.

**Held-out-STIMULUS scheme (the load-bearing design choice):**
- *Natural scenes (000021):* split the **118 images into disjoint train/test image sets** (e.g. 94/24); test-image
  responses never used to fit. **Held-out stimuli, not held-out trials.**
- *Drifting gratings (000021):* **leave-out orientation × temporal-frequency conditions** (train on part of the 40-cell
  grid, test on untrained conditions) → tuning interpolation/generalization.
- *Frozen-checkpoint test:* fit on train stimuli, **freeze**, evaluate on test stimuli **without refit** → new-stimuli-
  without-refit generalization (the PRD held_out ceiling). Held-out-trial scores reported separately and labeled weaker.

**Models at equal fitting budget:**
1. **stimulus-only encoder** (tuning curve / per-image mean) — population-free baseline.
2. **statistical / population-mean** (Okun population-coupling scalar) — shared-gain baseline.
3. **shared-latent** (factor analysis / GPFA on the recorded population, target excluded; linear readout) — *latent dims
   are NOT neurons (PRD guardrail).*
4. **neural-state (population-conditioned)** (ridge / reduced-rank / GLM coupling on co-recorded binned counts) — the
   full incomplete-population model.
5. **biologically-motivated** (add area label + cortical-hierarchy position + cell-type from optotag/waveform as
   structured coupling priors) — does anatomy-structured coupling beat unstructured?

**Measurement channels the design can test (per-channel contribution):** stimulus features · **co-recorded population
spike counts** · **population size N ablation (2,4,8,…,all) → recovery-vs-N curve = how much each added measurement
neuron contributes** · running speed · eye/pupil arousal · held-out neuron's anatomical area (within- vs cross-area) ·
cell type.

**Information barrier:** a neuron's **private (non-shared) variability** is in no other neuron and is provably
unrecoverable from the population. **Ceiling = fraction of the target neuron's reliable (signal) variance shared with the
recorded subset**, estimated from repeat trials (use 000022's 75-repeat gratings / many-repeat movie for a high-precision
signal-vs-noise variance split). **Report recovery as a fraction of this ceiling, not of total variance.**

**Uncertainty:** cross-validated R² / fraction-of-explainable-variance with per-neuron bootstrap CIs over neurons and
over held-out stimuli; recovery-vs-N curve with CIs; explainable-variance ceiling reported with its own CI, separate from
achieved recovery.

**Evidence ceiling:** `held_out_biological_prediction` (reconstruction of **withheld neural responses to withheld
stimuli** from real recordings). **EXPLICITLY NOT** `cross_session_biological_generalization` (single session — data-
blocked), **NOT** `causal_biological_validation` (no perturbation), **NOT** `individual_specific_memory_state_preservation`.
This is **missing-UNIT reconstruction, not memory**; latent dims are **not** neurons; a reconstructed unit is **not** a
recovered synapse; **no mind-upload claim**.

**Stopping conditions:**
- Population-conditioned models fail to beat the stimulus-only encoder on **held-out stimuli** at equal budget → **H1
  falsified**, record as a negative (shared population info adds nothing beyond stimulus).
- Recovery-vs-N curve plateaus → report plateau fraction + effective population dimensionality; stop scaling N.
- Any cross-session or memory claim → **mark DATA-BLOCKED** (no longitudinal data).
- Near-zero explainable-variance ceiling for a neuron class → exclude + report (don't inflate the denominator).
- Keep compute/disk bounded: stream bounded unit/stimulus slices for a few subjects on demand; **do not download the full
  477 GB / 375 GB**.

## Blockers
- **Access:** none — both open, anonymous, CC-BY-4.0, streamable (proven).
- **Longitudinal:** one session per subject → cross-session generalization not possible; do not fabricate sessions.
- **DOI:** DANDI record `doi` is null in both; cite Nature 2021 (10.1038/s41586-020-03171-x) + accession.
- **Raw AP continuous** absent from these NWB (spike-sorted + LFP only) — fine for response reconstruction, not re-sorting.
