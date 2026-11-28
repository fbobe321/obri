# LEARN00 — DANDI 001425 BraiDyn-BC cued-lever-pull: access, across-learning-structure & suitability recon

**Date:** 2026-11-17 · **PRD:** v2.3 Program E (memory & learning preservation) / Continuation Workstream C ·
**Milestone:** M1 (dataset access verified) · **Agent:** OBRI Agent (recon) · **Evidence class:**
`data_characterization` — **NO modeling result, no biological fit claimed.** · **Method:** DANDI REST metadata
+ **ONE bounded streaming HDF5 read** (remfile byte-range); **no bulk download**.
**Artifacts:** `experiments/EXP-LEARN00/learn_access.json`, `.../nwb_bounded_probe.py`,
`.../nwb_structure_sample.json`.

## The question (owner's key insight)
Can DANDI 001425 support a genuine **biological learning-state checkpoint** experiment — recovering information
that **PERSISTS AFTER the activity associated with learning has stopped** (the biological analogue of stored
weights), not merely decoding a fixed behavior? This is an **access + suitability audit**, not the experiment.

## Headline verdict: **SUITABLE — genuine across-learning structure. Highest-priority to run next.**
- **License VERIFIED = CC-BY-4.0**, `dandi:OpenAccess`. Public, anonymous, **token-free**. Access blockers: **NONE**.
- **25 mice, same-subject longitudinal motor-skill learning over ~2 weeks.** Every one of **25/25 subjects** has a
  usable trajectory: **task-day1…day15** (13–15 task days each, median 15) **plus a naive `resting-state-day0`
  baseline** (25/25) **plus task-OFF resting-state probes at days 0, 1, 7, 8, 15** and 1–2 sensory-map sessions.
- **The persistent-state ("stored weights read while idle") probe EXISTS natively:** the resting-state sessions are
  spontaneous, task-OFF cortical recordings sampled PRE/EARLY/MID/LATE across learning — the direct biological
  analogue of reading a checkpoint while the circuit is silent (BWSI §5 "current activation vs stored memory").
- **Analysis-ready, confound-controlled, and streamable small:** processing/ophys `DfOverF/dFF` = **[T × 44]
  hemodynamic-corrected region ΔF/F** (~19 MB/session vs ~16 GB raw stacks), with **dual-wavelength** blue(GCaMP)
  + UV/violet(isosbestic) channels for self-checkable bleaching/hemodynamic correction.
- **Access PROVEN by one bounded read:** streamed only `DfOverF/dFF`, 44 ROI names, scalars and the trials table
  from a 16.07 GB task NWB; the raw widefield stacks (2 × [54000, 288, 288] uint16, ~17.9 GB) were **never
  materialized**.

## Dataset identity & provenance (VERIFIED)
| Field | Value |
|---|---|
| Accession / version | `DANDI:001425` v**0.250705.0947** (Valid, published) |
| DOI | 10.48324/dandi.001425/0.250705.0947 |
| License | **spdx:CC-BY-4.0** (verified in version metadata); access `dandi:OpenAccess` |
| Lab | Matsuzaki lab, University of Tokyo (Kondo, Sehara, Nakae et al., 2025) |
| Companion preprint | bioRxiv **10.1101/2025.02.03.631599** |
| Pipeline/explorer code | github.com/BraiDyn-BC/bdbc-data-pipeline · bdbc-nwb-explorer |
| Scale | **8.06 TB**, 1838 assets (**495 NWB**, 1343 mp4), **25 subjects** |
| Standard | NWB (RRID:SCR_015242); indicator **GCaMP6s** (VGluT1-Cre::Ai162, excitatory cortex) |

## Modalities (from the bounded read)
- **Neural:** wide-field **one-photon** calcium, **dorsal cortex, 30 Hz**, **dual-wavelength** (blue GCaMP + UV/violet
  isosbestic). Analysis-ready `processing/ophys/DfOverF/dFF` = **[54000 × 44]** region ΔF/F (hemodynamic-corrected),
  plus `dFF_B`/`dFF_V` per-wavelength. The **44 ROIs = Allen-CCF bilateral dorsal-cortex parcels** incl. **MOp, MOs,
  SSp (forelimb/barrel/limb/nose/trunk), SSs, VISp + higher visual, AUDp/s, RSP, OB** (L/R). Raw stacks also present.
  `analysis/atlas_to_data_transform` = affine to Allen atlas → cross-subject same-region comparison.
  **MESOSCALE / region-level — NOT single-neuron, NOT synaptic.**
- **Task/behavior:** operant **cued forelimb lever-pull for water** after a tone. `intervals/trials` =
  `trial_outcome {success, miss}`, `reaction_time`, `pull_onset`, `pull_duration_for_success`, `start/stop`
  (149 trials in the probed session). Continuous `lever, lick, reward, tone, state_task, motion`.
- **Confound covariates (all native):** body/face/eye **video keypoints** (pose) + `motion` + lever kinematics
  (movement); **`pupil_tracking/diameter`** + `eye_position` (arousal/eye); `CO2_level, air_pressure, humidity,
  room_temp` (environmental); trial index / time-in-session / `lick_rate` (fatigue).

## Across-learning-structure verdict — **GENUINE (25/25 subjects)**
| Element | Status |
|---|---|
| Same-subject before → during → after learning | **YES** — naive `resting-state-day0` + `task-day1…day15` + late probes, all per subject |
| Subjects with usable learning trajectory | **25 / 25** (13–15 task days each; median 15) |
| Naive pre-training baseline | `resting-state-day0` for **25/25** |
| Task-OFF persistent-state probes across learning | resting-state at **days 0,1,7,8,15** (PRE/EARLY/MID/LATE) |
| Defined conditioning event + later readout | tone-cued lever-pull reward; later-day task + late resting-state = readout |
| Behavioral learning curve | **directly computable** from `trial_outcome` success-rate + `reaction_time` (must be verified to actually rise) |

This is the biological checkpoint question in near-ideal form: a **persistent cortical change** laid down by
training should be readable from the **task-OFF resting-state** structure across days, independent of any single
behavior — much closer to "stored weights" than decoding a fixed movement.

## Confound assessment (make-or-break) — **separable, but separability is the test, not an assumption**
The dataset ships **every** covariate the audit demands plus an **optical isosbestic control**, so learning can be
dissociated from the usual wide-field confounds:
- **Fatigue:** trial index, time-in-session, inter-trial interval, `lick_rate`, within-session reaction_time.
- **Movement:** body/face/eye keypoints + `motion` + lever kinematics (regressors).
- **Arousal:** `pupil_tracking/diameter` + `eye_position`.
- **Recording drift / photobleaching:** **UV/violet isosbestic `dFF_V`** removes hemodynamics+bleaching; resting-state
  sessions give a within-modality drift baseline; environmental channels.
- **Central threat:** drift/bleaching runs along the **same across-day axis as learning**. Required discriminators:
  (a) learned-state must track the **behavioral-curve SHAPE** (plateau), not a linear session index; (b) be
  **subject-specific**, not a global monotone; (c) survive a **decoy test** (plant session-index as a
  correlated-but-non-causal decoy — BWSI Experiment C rigor); (d) a pure drift signal should appear identically in
  UV+blue and **not** predict trial-by-trial performance. **Correlation with session number is NOT learning.**

## Proposed experiment (EXP-LEARN01 — proposed, NOT run here)
- **Falsifiable H1:** a persistent per-subject latent `z_s(d)` inferred **only from task-OFF resting-state ΔF/F**
  around day `d` carries information about day-`d` task performance and task-evoked maps that (i) tracks the learning
  curve, (ii) is reproducible across resting probes, and (iii) predicts **genuinely withheld LATER** (day>`d`)
  behavior/neural **better than a checkpoint WITHOUT the persistent component** and better than
  movement+arousal+drift+session-index baselines.
- **Null H0:** after isosbestic correction + covariate regression, resting-state structure carries no across-day
  information beyond monotonic session index (indistinguishable from drift/bleaching).
- **Checkpoint WITH vs WITHOUT:** WITHOUT = {subject-generic region model + current-session arousal/movement};
  WITH adds a persistent per-subject learned-state latent updated only across training days. Compare on
  withheld-later prediction + latent stability.
- **Held-out scheme:** later-in-time (fit days 1..k → predict k+1..15, primary); leave-subject-out for the generic
  component; cross-resting-session stability (fit latent on resting-day7 → test on resting-day8). **Never split one
  session into fake sessions** (PRD §11 safeguard).
- **Information barrier:** mesoscale 44-region ΔF/F; no single-neuron/synaptic access; **observational only (no
  perturbation)**. The recovered latent is a **functional checkpoint of cortical learning-related dynamics — NOT
  synaptic weights, NOT an engram.**
- **Uncertainty:** per-subject CIs; mark identifiable vs degenerate latent dims (reuse HUM10/NI04).
- **Evidence ceiling:** `held_out_biological_prediction` + `cross_session_biological_generalization`. **NOT**
  `causal_biological_validation` (no perturbation in the data) and **NOT**
  `individual_specific_memory_state_preservation`.

## Stopping conditions (hard)
1. **STOP** if the behavioral learning curve is flat (no learning to recover) — **verify first** (M2).
2. **STOP** if the learned-state latent does not beat the movement+arousal+drift+session-index baseline on
   later-in-time held-out.
3. **STOP** if the latent is not reproducible across resting probes (not a stable checkpoint).
4. **STOP** if the learned-state is indistinguishable from monotonic session-index/drift (fails curve-shape /
   subject-specificity / decoy tests).
5. **STOP-scope:** do **not** escalate to memory/engram/upload claims regardless of result.

## Honesty boundary (carried)
This is **motor-skill learning**, not autobiographical/declarative memory. Recovering a learned-state latent **≠**
recovering synaptic weights or a memory engram; **decoding ≠ memory**; **no mind-upload claim**. The dataset is
**observational** — it can show a learned-state component is *present and predictive*, never that it is the *causal
store*.

## Known limitations
- Mesoscale wide-field (region-level), not single-neuron/synaptic.
- Observational; no causal perturbation → cannot causally localize the store.
- "After/retention" readout is **within the 2-week window** (late task days + resting-day15); no long-delay retention
  or extinction/reversal probe.
- Metadata quirk: `optophysiology` excitation_lambda labels appear **swapped** (blue group = 405 nm, UV group =
  470 nm); the dual-wavelength design is unambiguous regardless — flag to curator.
- `ethicsApproval` DANDI field empty (animal protocol presumably in the preprint).
- **8.06 TB total** — do **not** bulk-download. Flagship subset = stream `DfOverF/dFF` (~19 MB/session) + downsampled
  behavior/trials only; subset of subjects/sessions per approved design.
