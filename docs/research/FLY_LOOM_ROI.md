# EXP-FLY10 — ROI-segmented loom unblock attempt (DANDI 001869)

**Date:** 2026-11-13 · **PRD:** v2.0 · **Status after independent verification:**
**CONFIRMED honest NULL — matched test correctly stays GATED (not run).** ·
**Evidence:** `held_out_biological_prediction` line, blocked by **public-data availability/SNR**, not
by the OBRI method. No manufactured positive.

> **Why this experiment.** EXP-FLY08d recovered 198 real photodiode loom onsets from 001869 but found
> **no** reproducible loom-evoked response in the raw ~1.88 Hz **voxel** stream (global p=0.47,
> per-voxel split-half r=−0.002) and **gated** the pre-committed loom-matched test, diagnosing that
> "the authors' ROI-segmented pipeline, not the raw voxel stream, is likely required." FLY10 tries to
> **unblock** that gate by building an ROI-level representation and re-testing — and runs the matched
> test **only if** a reproducible ROI-level evoked map exists.

## 1. Design (anti-circularity is paramount)

**Step 1 — is there a public ROI product?** `scan_all_sessions.py` streams all **10** sessions of
DANDI 001869 and recursively (`h5py.visititems`) censuses every `RoiResponseSeries`, `Fluorescence`,
`DfOverF`, `ImageSegmentation`, `PlaneSegmentation`, `OnePhotonSeries`.

**Step 2 — fairest non-circular ROI surrogate.** Because no author ROI product exists, `roi_loom_anchor.py`
approximates the ROI level by **anatomical spatial pooling** of the public voxels into fixed
`fly_atlas` grids (27/64/216 regions) — response-independent, so non-circular — averaging many
voxels/ROI for a ~√N SNR boost. It then runs the **same connectome-free split-half anchor** FLY08d
used (does a reproducible, onset-locked evoked **map** exist at all?) against a **time-shuffle null**,
at all three granularities, plus a stride-12 **cache cross-check** that pools FLY08d's per-voxel
evoked matrix independently. A pooled whole-brain peri-onset transient is also tested.

**Anti-circularity guarantees:** onsets come **only** from the physical photodiode (reused from
FLY08d, never from calcium); ROIs are **anatomy-fixed** (independent of the response); the anchor uses
**no connectome**; the null is a time-shuffle; streaming only (nothing downloaded). The pre-committed
LPLC2/LC4/LC6 loom drive is **fixed**; nothing is fit.

**Gate:** the matched test runs **iff** some grid validates (split-half ROI evoked-map Spearman r >
shuffle p95 **AND** empirical p < 0.05). Otherwise → honest null, matched test not run.

## 2. Compute

```bash
.venv/bin/python experiments/EXP-FLY10/explore_nwb_structure.py   # single-session structure dump
.venv/bin/python experiments/EXP-FLY10/scan_all_sessions.py        # all 10 sessions ROI census
.venv/bin/python experiments/EXP-FLY10/roi_loom_anchor.py          # ROI anchor + gated matched test
# -> results/fly/exp_fly10_roi_loom_anchor.json (gitignored); experiments/EXP-FLY10/*.json
```

## 3. Results

**Step 1 — no public ROI product (all 10 sessions).** Every session: `processing` empty (only
`sub-fly-228` has a `behavior_0` module — not ophys), `analysis` empty, **zero** ROI/segmentation
neurodata types anywhere. The sole functional representation is the raw voxel `TwoPhotonSeries`
(256×128×49×3384, GCaMP + TdTomato) that FLY08d already found null. The authors' ROI pipeline is
**not publicly available**.

**Onsets (reused, anti-circular).** 198 photodiode onsets; median IEI 7.58 s (CV 0.080); waveform
stereotypy median corr 0.907 — real, periodic looms.

**Step 2 — ROI anchor does not validate at any granularity.** Split-half ROI evoked-map Spearman r
never beats its time-shuffle null; all empirical p ≫ 0.05:

| grid | streamed s6 split-half r | null p95 | emp. p | cache s12 split-half r | emp. p | validates |
|------|--------------------------|----------|--------|------------------------|--------|-----------|
| 27   | −0.056 | 0.122 | 0.288 | 0.206 | 0.268 | no |
| 64   | −0.004 | 0.192 | 0.642 | 0.035 | 0.414 | no |
| 216  | 0.049  | 0.119 | 0.382 | 0.068 | 0.158 | no |

Pooled whole-brain peri-onset transient is also null (e.g. grid-27 amp 0.00064 dF/F vs null p95
0.00257, p=0.462). Both the stride-6 streamed traces and the independent stride-12 cache cross-check
agree: **no reproducible loom-onset-locked evoked map survives the null.**

**Matched test: NOT RUN (gated).** Because the anchor did not validate, `loom_matched_test.status =
not_run` — running it would risk a manufactured positive.

## 4. Independent verification

- **No-ROI-product scan is correct.** Re-inspected `all_sessions_scan.json`: 10/10 sessions, empty
  `processing`/`analysis`, `roi_type_hits = []` everywhere; the census uses a recursive
  `visititems` walk over all five ROI/segmentation types (+ `OnePhotonSeries`), so it is not a
  shallow top-level check. Confirmed.
- **Anti-circularity holds.** Onsets are taken from FLY08d's photodiode recovery (`h8.detect_onsets`
  on the VR photodiode channel), never from calcium; ROIs are fixed `fly_atlas` anatomical grids
  built before any response is read. The anchor imports the FLY08d harness read-only and uses no
  connectome. Confirmed.
- **Gate decision is right.** The validation criterion (r > null p95 AND p < 0.05) is sound; no grid
  meets it, so the matched test is correctly withheld. The `run_matched` path exists and is wired
  but is reached only behind the gate — no positive was manufactured. Confirmed.
- **Not a broken-pipeline null.** The onset recovery is a genuine positive control (stereotypy 0.91,
  tight periodic IEI), so the pipeline detects the loom stimulus; what fails is the *calcium* evoked
  map in the public voxel data — a data blocker, not a code artifact.

**VERDICT: CONFIRMED honest null.** Even spatial pooling to ROI level (at higher streaming resolution
than FLY08d) recovers no loom-evoked signal in the public 001869 data. The binding blocker is the
**public data** (no author segmentation + whole-brain voxel SNR too low for a localized loom
response), **not** the OBRI method: the ready FLY08d harness would accept a genuine ROI product or a
higher-SNR evoked recording unchanged, with these photodiode onsets.

## 5. Honest limitations

- The ROI surrogate is **anatomical spatial pooling**, not the authors' functional segmentation; a
  real ROI product could still carry signal this pooling cannot recover (stated as the robust-null
  caveat in the code).
- The matched test, if ever licensed, carries FLY08d's **soma-registration** caveat (LC/LPLC VPNs
  register to the optic-lobe rim, not their central optic-glomeruli output) and the different-
  individual caveat. It remains **gated** here.
- Evidence = `held_out_biological_prediction` line, currently **blocked** at the data-availability
  step; no claim of a positive or a method-level negative.
</content>
