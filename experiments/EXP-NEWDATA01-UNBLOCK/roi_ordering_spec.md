# EXP-NEWDATA01-UNBLOCK — verified 000289 ROI-ordering spec + the honest across-fly verdict

**Date:** 2026-11-14 · **Owner:** Track-C discovery agent · **Status:** verified spec captured; **across-fly
test NOT unblocked (resolved as not unblockable)**. No model built here — this file only records the precise,
read-verified spec and the biological caveat, for any follow-up. See `docs/research/CX_DATA_DISCOVERY.md`.

## Source (read-only, no code copied; repo has NO license)
`github.com/mbasnak/analysis_code` → `cue_brightness_experiment/` == DANDI:000289. Files read:
`ROI_selector.m`, `convert_to_nwb.m`, `continuous_PB_data_analysis.m`, `open_loop_analysis.m`.

## The exact ROI → phase mapping in the public NWB (VERIFIED)
1. **ROI axis** = a PB midline **drawn by hand** (`drawpolyline`/`imfreehand` in `ROI_selector.m`). A
   `glomerulus_number` field exists in the GUI but is **commented out / unused** → no per-glomerulus label.
2. **`RoiResponseSeries` ROI _i_** = the _i_-th **segment of that polyline**, built in `convert_to_nwb.m`
   as `midline_segment_mask{i}` along the clicked points `roi(roi_mid).xi/.yi`. So **ROI index = ordered
   arc-length position along the hand-drawn midline, in click order** (origin = first click, direction =
   click direction). There are ~31–37 segments.
3. **Bump phase** (`continuous_PB_data_analysis.m`) = `wrapToPi(fitVonMises(midline_distances, dff))` — a
   von Mises fit over that same arc-length axis. This is the SAME object as NEWDATA01's k-harmonic phase.
4. **The behavior `SpatialSeries`** = heading/cue azimuth `fly_pos_rad_ds` ("0 = cue in front").

## Why this does NOT unblock the across-fly absolute test (two independent gauges)
- **Gauge 1 — ROI origin + L/R direction (data processing):** NOT standardized. The midline is hand-drawn;
  the authors stored no canonical glomerulus labeling and never align the axis across flies.
- **Gauge 2 — bump↔cue offset (biology):** set **anew each session** by plastic ER→EPG synapses, so it is
  **not a fixed anatomical constant** (Fisher, Lu, D'Alessandro & Wilson 2019, *Nature*, "Sensorimotor
  experience **remaps** visual input to a heading-direction network"; Kim et al. 2019). A **fixed
  feedforward connectome** predictor (NEWDATA01's topographic ER anchor) therefore cannot predict absolute
  cue-azimuth→bump-phase across flies **even with perfect ROI registration.**

**Consequence:** NEWDATA01's across-fly NEGATIVE is **biology, not a missing file**; its within-fly test
(its §3b) is the correct ceiling. This matches NEWDATA01's own diagnostics (per-fly offset resultant
length ≈0.155; handedness ~2:1; raw cue not beaten). **Do not force the across-fly test positive.**

## The MOST a follow-up could honestly do (NOT an across-fly absolute test)
Only a **handedness/offset-marginalized** statement: within each fly, fix (origin, L/R, offset) by a
2-way handedness choice × continuous offset calibrated on held-out *timepoints* (not flies), then ask
whether the connectome routing beats nulls — which is exactly the within-fly test NEWDATA01 already ran.
There is **no public artifact** that converts this into an across-fly *absolute* comparison. `roi_spec.py`
records the mapping as data; it deliberately contains **no model and no across-fly claim**.
