# EXP-NEWDATA01 — Held-out biological ACTIVITY prediction from a NEW public fly dataset (DANDI 000289)

**Date:** 2026-11-14 · **PRD:** v2.2 Program F (P0, data discovery) · **Owner:** data-discovery agent
**Status:** data VERIFIED + evoked signal confirmed (pilot); evaluation **SCOPED** (precise spec for a follow-up agent).
**Evidence level target:** `held_out_biological_activity_prediction` (R2-R3 cell-class; different individual than connectome).

> **Why this experiment is now possible.** EXP-FLY12 / EXP-FLY08c concluded that *"no publicly
> streamable fly sensory-evoked whole-brain calcium with usable stimulus timing exists"*, so the
> FLY11/FLY12 sensory-entry program could only be tested against a **held-out anatomical** target
> (SEZ membership), not a held-out **activity recording**. **DANDI 000289 falsifies that premise**
> for the central-complex visual pathway: it is a publicly retrievable, CC-BY-4.0, sensory-evoked
> (rotating visual cue) fly calcium recording with the cue azimuth **co-recorded at the 9.18 Hz
> imaging rate** and the EPG response **segmented into ROIs**. Verified by bounded streaming
> (`verify_000289.py`): the cue is decodable from the EPG population on held-out timepoints
> (MAE 57° vs 85° shuffled null), so a real stimulus-locked evoked signal exists in the public data.

## 1. Dataset (verified — see `data-manifests/dandi_000289_epg_ringattractor.yaml`)
- 66 flies / 221 sessions; 23 flies multi-session (cue-reliability learning / longitudinal).
- EPG compass neurons (identified; in FlyWire/hemibrain), GCaMP7f, PB, 9.18 Hz.
- Processed `RoiResponseSeries` (~31 ROIs) + raw `TwoPhotonSeries` + continuous cue azimuth (rad).
- Per-session files 0.11–17 GB → **stream per session; never bulk-download** (761 GB total).

## 2. Open OBRI question tested
- **FLY12 (primary):** does an anatomically-correct **sensory-entry** drive, propagated through the
  **real connectome**, predict the **measured** stimulus-locked activity of the driven downstream
  population — beyond nulls and a drive-blind baseline? Here the channel is **visual cue → ER/ring
  neurons → EPG ring attractor** (the canonical, well-characterized sensory→identified-population
  transform), the central-complex analogue of FLY12's gustatory sugar→SEZ arm.
- **FLY11:** tests the drive-mis-specification hypothesis on a *measured activity* target (not only
  an anatomical one), in the one regime (labeled sensory stimulus) FLY11 recommended switching to.
- **NOT** BV01 / PL10 / PL13-valence / DopR (mushroom-body plasticity) — different circuit; those
  remain public-data-blocked (see `docs/research/NEW_DATA_DISCOVERY.md` §Gap).

## 3. Model (pre-commit BEFORE scoring; no fitting to the target)
- **Forward model:** connectome-grounded ring-attractor. Extract the EPG + ER/ring (ellipsoid-body
  input) subcircuit from FlyWire/hemibrain (already local, per EXP-FLY07/FLY11). Drive the ER/ring
  "visual cue" input at the recorded cue azimuth over time; propagate via the same bounded rectified
  connectivity surrogate used in EXP-FLY12 (or the Brian2 LIF), fixed params, **no parameter fit to
  000289**. Output = predicted EPG-wedge population activity time series.
- **Readout / registration:** map the author ROIs to EPG wedges using the dataset's PB-glomerulus
  segmentation metadata + the authors' linked analysis code (IsSupplementTo "Analysis code"). This
  wedge↔glomerulus ordering is the one non-trivial prerequisite; the pilot decode is deliberately
  ordering-independent so the signal claim does not depend on it.

## 4. Metrics, held-out structure, nulls
- **Primary metric:** held-out (across-fly) circular correlation / MAE between predicted and measured
  EPG bump azimuth, and predicted-vs-measured per-wedge tuning to cue azimuth.
- **Held-out:** fit nothing on the test fly; leave-one-fly-out. (The forward model uses only
  connectome edges + the labeled cue; it never sees the test fly's calcium.)
- **Nulls (pre-committed):** (i) scrambled-connectivity (edge-target-permuted graph, degree
  preserved) — tests that real topology routes the cue to the correct EPG phase; (ii) shuffled-cue —
  tests stimulus-locking; (iii) drive-blind baseline (population mean / degree prior).
- **Decision rule:** connectome-grounded prediction counts iff it beats (i), (ii), and (iii) with
  bootstrap CIs excluding the null. **A negative is an acceptable, reportable outcome** (preserve it).

## 5. Honest caveats (state in any result)
- Different individual than the connectome ⇒ R2-R3 (cell-class/columnar), never R4; inter-individual
  variability quantified.
- Visual→central-complex, not taste→SEZ: a *different sensory channel* than FLY12's arm, same test
  class. Does not resolve the mushroom-body plasticity questions.
- Pilot SNR (MAE 57° vs 85°) is from the shortest session; stronger per-session SNR expected but must
  be measured, not assumed. No raw data committed; stream-only; raw (if ever needed) → gitignored
  `data/raw/`.

## 6. Reproduce the verification
```bash
.venv/bin/python experiments/EXP-NEWDATA01/verify_000289.py
```
Prints the inventory, streamed NWB header (indicator/rate/region/session), segmented-ROI + cue
shapes, and the held-out cue-decode vs shuffled-null (the evoked-signal proof) — all via HTTP range
requests, nothing downloaded in bulk.
