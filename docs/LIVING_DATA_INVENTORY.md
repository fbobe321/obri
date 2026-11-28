# Track D — Living Neural Data Inventory (G-D0)

**Date:** 2026-11-05 · **Gate:** G-D0 (Acquisition & Environment)
**Parent directive:** PRD V1.1 — Living Neural Data Acquisition & Functional Reconstruction

> Honesty rule (PRD V1.1 §7): reconstructing a *measurement* (voltage trace,
> fMRI beta) is improved signal estimation / functional prediction — NOT
> recovery of underlying neurons, chemistry, or memories. Track D scorecard
> metrics use `validated_against=biological_recording`.

## 1. Storage preflight (measured, not assumed)

| Item | Value |
|---|---|
| Filesystem | local data volume (repo working tree) |
| Capacity | 9.1 TB total, **4.0 TB free** (55% used) |
| Inodes | 305 M total, <1% used |
| Reserve policy | keep ≥20% free (≥1.82 TB) — satisfied with large margin |
| Download budget this phase | 100 GB discretionary; **~0.38 GB used** (DANDI subset) |
| Raw-data location | `data/raw/` (git-ignored); provenance in `data-manifests/` |

Tooling: no `aws`/`dandi`/`s3cmd` CLIs present; used the DANDI REST API and S3
HTTPS listing directly via urllib. NWB read stack installed into the project
venv: `pynwb` 4.2.0, `h5py` 3.16.0 (pinned addition; base install unchanged).

## 2. Dataset inventory & access status

| Dataset | Priority | Size | License / access | Status |
|---|---|---|---|---|
| **DANDI 000023** Patch-seq human cortex (icephys) | P0 | 318 NWB, **12.40 GB** | CC-BY-4.0, open | ✅ **subset acquired** (9 cells, 381 MB); full release downloadable within budget |
| **NSD** Natural Scenes Dataset (7T human fMRI) | P0 | **subset 3.7 GB** on disk (full subj ~65 GB) | Data Access Agreement **completed by owner (2026-11-05)** | ✅ **subset acquired** — subj01, 8 sessions betas + nsdgeneral ROI + expdesign; used by EXP-D01, **EXP-TB01** |
| **OpenNeuro ds000117** multimodal (MEG+EEG, fMRI) | P1 | **90.14 GB**, 16 subj (~5.6 GB/subj) | CC0, open | 📋 inventoried (not downloaded) |
| **Allen Brain Observatory** (mouse Neuropixels + 2P) | P1 | Neuropixels ~15.7 GB/session (58); 2P ~0.2–0.3 GB (~1000) | AWS Open Data | 📋 inventoried (not downloaded) |

Manifests: `data-manifests/{dandi_000023,nsd,openneuro_ds000117,allen_observatory}.yaml`.

### 2.1 DANDI 000023 (acquired)

"Patch-seq recordings from human cortex (June 2020)", version `0.210914.1900`,
CC-BY-4.0, species Human, intracellular electrophysiology. 318 NWB files
(11–107 MB each). Downloaded a representative 9-cell subset (~381 MB) for
EXP-D05; files verified by size. Each cell is current-clamp sweeps at 50 kHz
(membrane voltage vs injected current), with subthreshold and long-square
suprathreshold steps. Loader: `projectv/living/nwb_loader.py`.

### 2.2 NSD — acquired (bounded subset), agreement completed

The **NSD Data Access Agreement was completed by the owner (2026-11-05)**; a
bounded subset was then downloaded (`data-manifests/nsd.yaml`): **subj01, 8
sessions** of single-trial betas (`func1pt8mm`, `fithrf_GLMdenoise_RR`, ~490 MB
each), the **nsdgeneral** visual ROI mask, and `nsd_expdesign.mat` (trial→image
ordering) — **3.7 GB total** on disk. Loader: `projectv/living/nsd.py`. Used by
**EXP-D01** (repeated-recording signal recovery) and **EXP-TB01** (Track-B
top-down prediction, `docs/TOPDOWN_FMRI.md`). The full single-subject betas
(~65 GB) are **not** mirrored (storage budget).

**Track-B acquisition requirements (what more would unlock, and its cost):**
- **NSD stimulus images** (`nsddata_stimuli`, ~37 GB HDF5) — needed for image-
  *conditioned* encoding/decoding and "conditioning on controlled visual
  experiences." **Large download — NOT authorised** (PRD v1.5 §5). Until then,
  Track B uses non-image-conditioned prediction (repeat/longitudinal/identity).
- **≥2 NSD subjects** — needed for a true *personalised-vs-population* contrast
  (currently approximated by the non-personalised grand-mean baseline). Each ~65 GB
  full / a bounded per-subject subset ~4 GB. Bounded multi-subject subsets would be
  the minimal useful addition; **authorisation + budget check required** before download.
- **EEG/other modalities / longitudinal** (ds000117, §2.3) — inventoried, not
  downloaded; relevant to Track-B temporal/longitudinal modelling later.

No new human-subject data collection is authorised by the v1.5 directive; this is
about *reusing / bounded-downloading* existing public datasets only.

### 2.3 ds000117 & Allen Observatory (inventoried)

- **ds000117** (CC0, v2.0.0): 16 subjects, 90.14 GB. MEG (306ch) with 70ch EEG
  recorded **simultaneously** in the same `.fif` files; fMRI in a **separate
  session** (no tri-modal simultaneous acquisition — important for EXP-D04's
  session-effect controls). One subject ≈ 5.6 GB.
- **Allen Brain Observatory** (MOUSE, not human): Neuropixels (electrical) ~15.7
  GB/session; two-photon (calcium) ~0.2–0.3 GB/experiment. Electrical and
  calcium signals must not be treated as equivalent.

## 3. G-D0 exit criteria

| Criterion | Status |
|---|---|
| ≥1 real human neuronal recording loadable with metadata | ✅ DANDI 000023 (human icephys; loader + features + tests) |
| ≥1 repeated human functional recording loadable | ✅ NSD subj01 betas (8 sessions, repeated images); EXP-D01/EXP-TB01 |
| Data-loading dependencies functional | ✅ pynwb/h5py; NWB adapter tested |
| Tests for parsing / alignment / integrity | ✅ `tests/test_living.py` |
| Verified dataset manifests | ✅ 4 manifests |
| Actual storage inventory | ✅ (§1) |

**G-D0 is met for both halves:** the open human-neuron recordings (DANDI 000023)
and the repeated human functional recordings (NSD subj01, agreement completed,
bounded subset on disk). Track B (top-down fMRI) is live on this data (EXP-TB01).
Further Track-B scope (stimulus images, more subjects) is bounded by storage/
authorisation, not by access agreements — see §2.2.
