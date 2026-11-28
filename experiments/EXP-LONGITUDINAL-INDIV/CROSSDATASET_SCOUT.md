# CROSS-DATASET generality scout — R2 individual-specificity

**Date:** 2026-11-28 · **Type:** bounded feasibility scout (network-I/O; no heavy CPU/NEURON) · **Scout:** OBRI data-acquisition

## Question
The CONFIRMED result `CLM-INDIV-SPECIFICITY-R2-CONFIRMED` shows that individual cells are
re-identifiable across weeks by their graded tuning FINGERPRINT, replicated across 5 subjects
**WITHIN DANDI:001676** (chronic 1P calcium, anterodorsal-thalamus HEAD-DIRECTION cells, CellReg
tracking). Open frontier = does the same identity-persistence hold in a **DIFFERENT dataset /
region / modality / tuning variable** on open data? That moves the claim from within-dataset to
general.

## What a suitable cross-dataset substrate needs (all four)
1. Cross-session SAME-CELL tracking (CellReg / cell-registration / unit-matching across sessions, days–weeks).
2. GRADED per-cell responses (ΔF/F or firing rate over time — not a binary flag).
3. A scorable continuous/structured TUNING variable to build a per-cell fingerprint (HD, place, orientation, speed, time-in-trial…), with the stimulus/behavior variable co-recorded.
4. Enough session depth per subject for multi-session cohorts (001676 used ≥8-session CellReg cohorts; a different-but-adequate depth is fine, report it).
IDEALLY a **different region/modality/animal** than 001676, so it tests genuine generality.

---

## TOP-LINE VERDICT
**cross-dataset R2 is FEASIBLE on DANDI:001431** (recommend the experiment).

`DANDI:001431` supplies all four requirements in a genuinely **different modality (extracellular
ephys), region (visual cortex) and tuning variable (orientation/direction)** than 001676 — the
strongest possible generality test short of a new species. Secondary open substrates exist
(PPC-2P `000016`, hippocampus-CA1-1P `002047`) but were not the pick: both are calcium (less
modality-generality) and their in-file cross-session registration is unverified. The two
originally-flagged candidates (`001188`, `000718`) are **NOT** clean substrates — both ship
per-session independent segmentation with **no in-file cross-session cell registration**.

---

## Per-candidate 4-requirement verdict

### ✅ DANDI:001431 — stimulus-evoked spiking from SAME neurons across 15 days (chronic advanced-electrode ephys, mouse visual cortex) — **BEST SUBSTRATE**
Publication: *"Temporal coding carries more stable cortical visual representations than firing rate
over time."* 5 assets / 12.6 GB, CC-BY-4.0. Verified by h5py on acquired `tuning.nwb` + `tsdg.nwb`.

| Req | Verdict | Evidence (verified 2026-11-28) |
|---|---|---|
| 1. Cross-session same-cell tracking | ✅ **YES, explicit** | `tuning.nwb` `acquisition/attendance` = **(15 days × 1204 units) bool** present/absent matrix. `acquisition/myMatrix` (14,448,000 × 4) decodes every spike row → **[neuron 1-1204, day 1-15, condition, trial]**. Tracking method = chronic "advanced electrodes" + cross-day spike-sorting stability (dataset's central claim). **880 units present ≥8 days, 820 ≥10, 594 all 15.** |
| 2. Graded per-cell response | ✅ **YES** | `units/spike_times` (35.4 M timestamps) → per-unit/day/condition firing-rate (and temporal-code) tuning curves. Built unit-1 DG tuning curve: day1 range [0.06,1.69], day15 range [0.25,4.31], non-degenerate (std>0). Firing (not binary). |
| 3. Tuning variable | ✅ **YES** | Drifting gratings **direction 0:22.5:337.5°** + static gratings (orientation × SF) + RF gratings + natural images; 50 DG conditions in `myMatrix`. Continuous **orientation/direction tuning** — a rich per-cell fingerprint. Co-recorded via the fixed protocol decoded by `myMatrix`. |
| 4. Session depth | ✅ **YES (strong)** | **15 days.** ≥ the ≥8-session depth 001676 used. Tracked cohort (880 at ≥8d) is far larger than 001676's (180 cells at ≥5 sessions). |

**Different-from-001676 axes:** modality **ephys** (vs 1P calcium), region **visual cortex** (vs ADn
thalamus), variable **orientation/direction** (vs head-direction), species same (mouse). This is the
ideal multi-axis generality test.

**Honest caveats:**
- Non-standard flat storage — spikes stored as 14.4 M (neuron×day×condition×trial) rows; the per-trial
  orientation label is **not** in an NWB `presentation` table but is recoverable from the fixed protocol
  (`myMatrix` cols + "DG 0:22.5:337.5°"). An adaptation cost, not a wall.
- **Overall firing-rate drift day1→day15** was observed directly (unit-1 mean 0.71 → 1.77). The dataset's
  own thesis is that rate representations drift while temporal codes are stable. ⇒ a **rate-normalized
  SHAPE control is mandatory**, exactly analogous to 001676's PD-removed SHAPE control; and the
  rate-vs-temporal-code contrast is a built-in rich sub-question.
- "Same neurons across days" is the authors' published tracking claim; the R2 re-identification test
  partially tests that tracking — frame as co-dependent, report both.

### ⚠️ DANDI:001188 — combinatorial neural code for long-term motor memory (2P, motor cortex) — NOT a clean substrate
| Req | Verdict |
|---|---|
| 1. Tracking | ❌ **NOT in-file.** `scratch` empty; no CellReg table. Same FOV re-imaged across dates ⇒ registration **derivable** (suite2p ROI/FOV matching) but not shipped. |
| 2. Graded | ✅ YES — `processing/ophys/Fluorescence/ROI Response Series` (12690 × 688) float64, + `iscell`. |
| 3. Tuning variable | ✅ YES — directional **lick/choice motor task** (`intervals/trials`: HitL/HitR, ErrL/ErrR, NoLickL/R, CueTime, PoleIn/Out, delay; PhotostimulationType). Motor cortex choice/epoch selectivity — a good *different* variable. |
| 4. Depth | ⚠️ 5–7 same-FOV sessions over 2–3 months (max 7: BAYLORJH122 FOV1/2); **0 FOV-units reach 8**. Adequate-ish, below 001676. |
**Verdict:** fails Req 1 as-shipped. Viable *second* graded substrate only if one builds a cross-session
ROI-registration pipeline. Not the pick.

### ⚠️ DANDI:000718 — offline ensemble co-reactivation links memories across days (1P ophys + EEG, hippocampus) — NOT a clean substrate
| Req | Verdict |
|---|---|
| 1. Tracking | ❌ **NOT in-file.** Per-session independent segmentation: FC = **783 ROIs**, Recall1 = **758 ROIs**, ids 0…N per session, centroids differ. No scratch/registration group. Derivable offline (image_masks shipped) but not provided — ironic for a "co-reactivation across days" dataset. |
| 2. Graded | ✅ YES — `Fluorescence/{Baseline,Deconvolved,Denoised}` (4076 × 783) float64. |
| 3. Tuning variable | ⚠️ PARTIAL — **discrete** context/shock paradigm (`stimulus/ShockStimuli` ×3; aversive/neutral/novel contexts) + freezing (`behavior/FreezingIntervals`, `MotionSeries`). A context-response fingerprint, **not a continuous tuning curve**; and the paradigm is about memory-linking *change*, somewhat opposite to stable identity. |
| 4. Depth | ⚠️ ~6 sessions (FC/Recall1-3/NeutralExposure/Week), **only 2 subjects** with full NWB. Thin. |
**Verdict:** fails Req 1 (no in-file tracking) and weak on Req 3/4. Hippocampus region is a plus, but not usable as-shipped.

### Secondary open calcium candidates (surfaced, not fully probed — verify next if ephys route stalls)
- **DANDI:000016** — Najafi/Churchland PPC 2P, *"E/I subnetworks … emerge during learning"*; longitudinal across-learning sessions per mouse (dates span months), choice/decision tuning + E/I identity. **Region: PPC; variable: choice.** In-file cross-session registration **unverified** (next probe target). ~62 GB.
- **DANDI:002047** — Hippocampal CA1 1P, pose-tracked, 4 paradigms, WT + 5xFAD. **Region: hippocampus; variable: place/spatial.** Registration unverified; 123 GB (large).
- **DANDI:000579** — PPC 2P navigation decisions (Tseng 2022). Choice/position tuning; 245 GB (large).
- **Allen Visual Coding** (DANDI 000039 contrast, 000049 TF×SF, 000050 run tuning; + Allen Brain Observatory API) — orientation/SF/TF tuning with cells matched across sessions, but typically only ~3 sessions depth (shallow for a persistence test). Different tuning variable; shallow depth.

### Rejected earlier (prior cycle, re-confirmed): 001201 (ephys, no graded ΔF/F), 001535 (human BCI, plasticity-not-stability).

---

## What the R2 fingerprint method needs adapted for 001431 (HD → orientation, calcium → ephys)
1. **Fingerprint variable:** HD tuning curve (120 bins of continuous head-direction) → **orientation/direction
   tuning curve** (DG: 16 directions 0:22.5:337.5°, optionally × SF; SG for cross-check).
2. **Response measure:** binned ΔF/F → **per-condition firing rate** from `spike_times` (and, as the dataset's
   own thesis invites, a **temporal-code** fingerprint — PSTH/spike-timing — as a second, likely-more-stable
   fingerprint to contrast against rate).
3. **Identity ground-truth:** CellReg global-ROI table → **`attendance` + `myMatrix` day index** (neuron id is
   explicit; no local-ROID lookup needed).
4. **Controls (unchanged logic):** predict-later-from-earlier, tie-fair top-1 re-identification, **mismatched-unit
   shuffled-identity null**, cell bootstrap, permutation p. **SHAPE control is mandatory here** (rate drift
   observed) — rate-normalize / peak-align the orientation curve, exactly as 001676 removed preferred-direction;
   the rate-vs-temporal contrast is the natural extension.
5. **Cohort:** use the 880 units present ≥8 days (or 594 across all 15) — larger and deeper than 001676's cohort.

## Acquisition provenance (this scout)
- Verified via DANDI API + streaming h5py (remfile): 001188, 000718 (flagged); 001431, 000016, 002047, 000579 (search).
- Acquired representative-first to `${OBRI_DATA_DIR}/dandi/001431/` (GITIGNORED, never committed):
  `tuning.nwb` (0.49 MB) + `tsdg.nwb` (977 MB). Large grating/NI files (tssg 2.8 GB, tsrfg 2.5 GB, tsni 6.3 GB) NOT pulled.
- Registered `DANDI:001431` in `experiments/data_acquisition/datasets_to_register.json` (14 datasets).
- No accounts, no outreach, no access-control bypass. Raw data outside the repo tree; committed artifacts = json/md only.
