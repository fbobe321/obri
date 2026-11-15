# DANDI 001850 — human cortical organoid MEA + calcium, bounded inventory & pairing grade (EXP-HUM07)

**Date:** 2026-11-12 · **Track:** human cortical (Functional-Data) · **Method:** inspect/metadata-only
(HTTPRangeFile streaming; **NO bulk download**) · **Follows:** HUM05 ranked inventory (001850 = rank-2,
best *circuit-scale* same-specimen human structure+function candidate) · mirrors EXP-FLY05's calcium
characterization. **Artifacts:** `experiments/EXP-HUM07/inventory_001850.py`, `.../inventory_001850.json`.

## Dandiset identity (confirmed)
- **DANDI:001850** — "3D µEFPocket for Multimodal Communications with Brain Organoids",
  Stein Lab, **University of North Carolina at Chapel Hill** (experimenters Wang, Yihang; Cuevas, Miguel).
- **Version: `draft` is the ONLY version** (no published release). asset_count 23, size **19.68 GB**,
  embargo **OPEN**, dandiset status **"Invalid"** (draft never passed DANDI metadata validation — expected
  for a working deposit; assets stream fine). NWB **core schema 2.9.0**.
- **Subject (all BIDS sessions):** `hCO_MEA-Fluidpocket-3`, **species `Homo sapiens`**, sex `U`,
  age `P0D/` (ISO-8601 duration placeholder — organoid age *not* meaningfully encoded). Description:
  "Human cerebral organoid (hCO) plated on MEA-Fluidpocket-3. 18 active MEA electrodes (~100–200 kΩ @ 1 kHz)."
  So species is now **explicit** (HUM05 had only inferred "human" from the subject name).

## Contents — 23 assets = 14 NWB + 9 TIF, two families
**(A) BIDS, same organoid, 5 consecutive sessions on 2026-02-16 (15:14 → 16:03), `sub-hCO-MEA-Fluidpocket-3/`:**

| session | id | MB | calcium | ElectricalSeries | stim epochs |
|---|---|---|---|---|---|
| T151413 Exp6 | eed01461 | 636 | OnePhotonSeries (2000,512,512) | **absent** | 3 × 50µA/20Hz, all-electrode |
| T153020 Exp8 | 5e3ecfc7 | 637 | " | **absent** | blue-group, 20 Hz |
| **T154348 Exp11** | **63e89686** | **757** | " | **PRESENT (3750656, 18)** | 4 × 50µA/20Hz, blue-group |
| T155933 Exp14 | f2850e3e | 634 | " | **absent** | purple-group, 5 Hz |
| T160324 Exp15 | a3206482 | 634 | " | **absent** | purple-group, 100 Hz |

**(B) Loose root-level `*.nwb` + same-basename `*.tif` (pre-BIDS, calcium-only):** 9 NWBs
(`Gcamp8s_mea_mesh_50uA_10ms_20_hz…`, `Mesh_4.15.26_3_pulses…`, `…contnius_delivery…`,
`…multisite_2/3/4_stim200…`, `…multisite_baseline…`, `…multisite_glutamate_40ul…`, `…3simulation…`)
each a bare `OnePhotonSeries` (1000–2000 × 512 × 512, 1-frame for the `simulation` stub) with **no
electrode table and no `stimulation_epochs`** — the protocol is encoded only in the filename. The
paired `*.tif` (9 stacks, 1.0–2.1 GB) is the **raw microscope export of the same calcium movie**.
**The `glutamate_40ul` protocol lives only here (loose family) and has no MEA/ecephys counterpart.**

## The streams (shapes / rates)
- **CALCIUM (ophys).** `acquisition/OnePhotonSeries`, **raw & UNSEGMENTED** (no `PlaneSegmentation`,
  no ROI table, no `processing/ophys`). **(2000, 512, 512) uint16**, unit `a.u.`. **GCaMP8s**,
  excitation 488 nm / emission 525 nm, location "organoid", "XYT confocal imaging plane over hCO surface
  on mesh MEA" (Olympus LSM confocal). Stated `imaging_rate` attr = **1.0 Hz is a placeholder**; the real
  cadence from timestamps is **~15.2 Hz** (dt 0.0658 s, 2000 frames over ~132.8 s). **No `grid_spacing`
  / `origin_coords`** → **physical FOV / voxel size in µm is NOT in the metadata** (512×512 *pixels* only).
- **MEA ELECTRICAL (ecephys).** **18 active electrodes** (named `A-0xx`/`B-0xx`), grouped blue/orange/purple
  (6 each); device "18-channel mesh MEA, 30 kHz sampling, 60 Hz hardware notch, refs A-016/A-029/B-024."
  Electrodes table columns = `channel_name, group, group_color, group_name, id, location` — **NO x/y/z
  coordinate columns** (`has_xyz_coords = false`); geometry is **logical/named only**, not metric positions.
  **Raw `ElectricalSeries` exists in exactly ONE session (Exp11): (3,750,656, 18) float32 @ 30,000 Hz,
  unit "volts" (values ~10²–10³ ⇒ almost certainly µV mislabelled), 125.0 s.** The other 4 BIDS sessions
  carry the electrode table + stim metadata but **no recorded electrical trace** (there MEA = stimulator only).
- **STIMULATION (fully parameterized, BIDS family).** `intervals/stimulation_epochs` TimeIntervals:
  columns `amplitude_uA, frequency_Hz, n_pulses, pulse_width_ms, start_time, stop_time, stim_channels`.
  Biphasic **±50 µA, 5 ms/phase, 5 pulses, 20 Hz** (varies 5/20/100 Hz by session), 3–4 trains at fixed
  times (e.g. Exp11: t = 25/55/85/115 s on the blue group). **Glutamate dosing (40 µL)** is a *separate
  loose-family session* (`…multisite_glutamate_40ul…`), calcium-only, no structured dosing-time metadata.
- **STRUCTURAL / imaging.** The 9 `*.tif` stacks (raw calcium movies / mesh-electrode images) carry the
  organoid morphology & mesh layout for *manual* electrode↔image registration. **No NWB field encodes an
  electrode→pixel map, and no electrode coordinates exist** — so cross-modal spatial registration is **not
  provided in the data**, only implied by the shared field of view.

## Pairing grade (honest)
- **Same specimen, same time, cross-modal? — YES, but only for ONE session.** **Exp11
  (ses-20260216T154348)** is the single asset with **simultaneous MEA electrical recording (30 kHz × 18 ch)
  AND GCaMP8s calcium (~15 Hz, 512²) of the SAME organoid on one shared clock** (ES `starting_time` 0 and
  calcium timestamps 0…132.8 s both anchored to `session_start_time`). Its description confirms the two
  readouts co-register in time: "synchronized spiking on blue group at ~55 s and ~86 s" shows up in both.
  The other 4 BIDS sessions are same-organoid **calcium + stim only** (electrical not recorded); the loose
  family is **calcium only**. So the genuine electrical+calcium pairing is **n = 1 session** (+ 4 same-organoid
  calcium/stim sessions as related context), not 14.
- **Resolution — electrode / imaging-field, NOT single-neuron.** 18 mesh electrodes (field potentials /
  multi-unit, not sorted single units) against a 512² confocal field over the organoid *surface*. Calcium is
  **raw and unsegmented** — any cell-scale ROI must be produced by us; it is not a per-neuron readout as
  delivered. This is **circuit/organoid scale**, matching the FLY05 caveat (voxels/sites, not neurons).
- **"Structure" — WEAKER than the HUM05 summary implied; it is imaging + electrode *identity*, not geometry,
  and certainly not connectivity.** There is **no connectome, no synapse graph, and not even metric electrode
  coordinates** in the NWB. "Structure" = (i) the raw TIF/confocal images (organoid morphology, mesh layout)
  and (ii) logical electrode grouping (blue/orange/purple + channel names). Spatial co-registration of
  electrode→calcium-pixel is **not encoded** and would have to be reconstructed from the TIFs by hand.
  **Verdict: a real same-specimen cross-modal *functional* pairing (electrical ⊕ calcium), with only
  imaging-level "structure" and no connectivity — exactly the rank-2 limit HUM05 flagged, and n=1 on the
  electrical side.**

## Tie to OBRI — NI04 at real human-organoid scale (bounded SPEC; do NOT run the big experiment now)
**NI04 finding:** the calcium time-constant **τ_Ca** (SK / Ca-dynamics) is **unidentifiable from electrical
activity alone** but **recoverable once optical calcium is added**. Exp11 is the first *human* dataset where
both channels exist for the same circuit simultaneously — the natural real-data test of NI04.

**Proposed experiment EXP-HUM08 (spec only):**
1. **Inputs (bounded stream, Exp11 only):** (a) MEA `ElectricalSeries` — stream per-channel windows around
   the 4 stim trains (t≈25/55/85/115 s) plus inter-train baseline, at 30 kHz × 18 ch (range-read slices,
   not the whole 3.75 M samples); derive per-electrode multi-unit envelope / event rate. (b) Calcium —
   stream a stride-subsampled `OnePhotonSeries` (e.g. every 4th frame, spatial ::8) and extract a handful
   of field/region ΔF/F traces over the mesh footprint. Both already share the session clock.
2. **Model:** fit a low-D latent-rate model (or small-circuit rate model) to the **MEA electrical event
   rate** alone; let an SK/Ca compartment with a free **τ_Ca** generate a predicted calcium signal via a
   forward GCaMP8s kernel. **Hold out the calcium entirely** for the electrical-only fit.
3. **The NI04 test:** (A) fit electrical-only → confirm τ_Ca is **flat along the likelihood** (unidentifiable,
   as NI04 predicts) and calcium prediction is poor/degenerate. (B) refit adding the observed calcium as an
   extra observation channel → check τ_Ca becomes **identified** (posterior/curvature tightens) and the
   stim-locked calcium transients (the "~55 s / ~86 s" synchronized events) are predicted on held-out trains.
   The **Δ(identifiability of τ_Ca)** between (A) and (B) is the same-specimen, human-organoid replication of NI04.
4. **Scale:** light. One session, streamed slices only (the EXP-HUM07 probe used **35 HTTP range requests,
   0 bulk bytes** across all 14 NWBs). A first pass needs only Exp11's stim-windowed electrical slices + the
   subsampled calcium movie.

**Honest limits to carry forward:** electrode/voxel resolution, **not neurons**; organoid, **not native
cortex**; "volts"-labelled MEA values are really µV; the calcium `imaging_rate` attr (1.0) is wrong — use the
~15.2 Hz timestamps; **no physical FOV/voxel size and no electrode coordinates**, so electrode↔pixel
registration is manual via the TIFs; and the electrical+calcium pairing is **n = 1 session**. The 4 other
same-organoid sessions (calcium + stim at 5/20/100 Hz, different electrode groups) and the glutamate-dosing
session are valuable **perturbation context** but do not add electrical recordings.

Reproduce: `.venv/bin/python experiments/EXP-HUM07/inventory_001850.py`.
