# EXP-FLY05/06 — Fly calcium-imaging functional data: inventory & streaming loader

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream B · **Milestone:** M2 · **Evidence:**
`held-out biological prediction` *target* (data characterized; no fitting yet)

> DANDI **000727** "Mapping the Neural Dynamics of Locomotion across the Drosophila Brain" —
> whole-brain two-photon GCaMP6f imaging during walking. We **inspected before downloading**
> (PRD §15.1): the archive is **609.6 GB** (9 flies, ~67 GB NWB each), so we read HDF5
> metadata and bounded slices directly over S3 via HTTP range requests — **nothing large is
> downloaded**. Loader: `projectv/living/fly_nwb.py`.

## 1. Archive (metadata only)
9 flies, each a `sub-fly-NNN_..._behavior+image+ophys.nwb` (66.6–69.0 GB) + a small (~0.15–0.23
GB) behavior AVI. License CC-BY (DANDI). We did not download any NWB in full.

## 2. One fly (sub-fly-089) — contents
| stream | shape | notes |
|---|---|---|
| `acquisition/TwoPhotonSeriesFunctionalGreen/data` | **(3384, 256, 128, 49)** uint16 | GCaMP6f activity, volumetric |
| `.../FunctionalRed/data` | (3384, 256, 128, 49) | reference channel |
| `.../AnatomicalGreen`,`AnatomicalRed` | (100, 1024, 512, 241) | high-res anatomy (GCaMP6f / tdTomato) |
| `processing/behavior/FicTrac/SpatialSeriesIntegratedMotion/data` | (90000, 2) | ball-tracking (walking) |
| `.../AnimalHeading`,`MovementDirection` | (90000, 1) | behavior |

- **Indicator:** GCaMP6f (calcium; indirect, temporally-filtered proxy for spiking — PRD §4.4).
- **Functional imaging rate:** **1.88 Hz volumetric** (~0.53 s/whole-brain volume); 3384 volumes
  ≈ **30 min**. Anatomical rate 0.124 Hz. Excitation 920 nm.
- **Voxel size (grid_spacing):** ~**2.55 × 2.67 × 5.0 µm** (functional); FOV ≈ 654 × 342 × 245 µm,
  whole brain. Fly somata are ~2–5 µm → **a voxel spans sub-cellular to ~one cell; this is NOT
  a per-neuron segmentation.**

## 3. Registration-fidelity grade (PRD §7, AC-06) — **R1–R2, never R4**
The imaging is **volumetric voxel data with no neuron segmentation**, from a **different fly**
than the FlyWire connectome. Therefore:
- **R0–R1** out of the box (no correspondence / approximate anatomical regions).
- **R2** achievable with atlas registration (neuropils / cell classes) — future work.
- **R3/R4 are NOT available** (no identified single neurons; not the same individual).
Consequently the valid comparisons are **population/regional**, with explicit inter-individual
uncertainty. Any claim of single-neuron or same-individual correspondence would be false.

## 4. Streaming loader (EXP-FLY06) — `projectv/living/fly_nwb.py`
- `list_assets` / `s3_url` — DANDI API metadata.
- `HTTPRangeFile` — seekable, block-cached HTTP range-request file (no aiohttp/s3fs). Reads
  HDF5 metadata in ~15 requests.
- `open_nwb`, `inventory` (metadata summary), `read_functional_slice` (bounded volume slice).
- **Proven:** inventoried the 66.6 GB NWB and read an 8-volume downsampled slice without
  downloading the file. Raw data stays outside version control (PRD §15.3).

## 5. What this enables / what it does not
Enables EXP-FLY08 (spike→GCaMP6f forward model with the measured 1.88 Hz sampling + indicator
kinetics) and the first **regional** connectome-vs-function comparison (the decisive demo,
PRD §22). It does **not** enable per-neuron or same-individual validation — that limitation is
intrinsic to the data and is carried forward explicitly.

## Reproduce
```bash
.venv/bin/python -m projectv.living.fly_nwb   # streams + inventories the smallest NWB
```
