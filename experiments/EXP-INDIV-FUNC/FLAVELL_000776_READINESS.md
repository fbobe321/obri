# Flavell/Atanas DANDI 000776 — Same-Individual Neural↔Behavior Readiness

**Date:** 2026-11-22 · **Track:** A#3 (deep-verify) → unblocks D#4/D#5 · **Type:** metadata/structure
verification only (DANDI API + **byte-range HDF5 streaming of the processed arrays** — NO bulk download of
the 27 GB raw image stacks). **Dandiset:** 000776 v`0.241009.1509` (published 2024-10-09), DOI
`10.48324/dandi.000776/0.241009.1509`.
**Paper:** Atanas, Kim, Wang, … Flavell (2023) *Cell* — "Brain-wide representations of behavior spanning
multiple timescales and states in C. elegans."

**Headline verdict: Y (MODIFY-scoped).** 000776 is a **cleaner AND far more feasible** same-individual
neural↔behavior testbed than Allen Visual-Behavior-2P for the Track-D question. It has the one thing Allen
structurally lacks — **deterministic cross-animal neuron identity (NeuroPAL)** — and its usable data subset
is **< 1 GB via streaming** (vs Allen's 779×GB wall that stalled V3 at 5/779). MODIFY, not plain Y, because
it is **observational (no interventions)** and the frozen V3 held-out design does not transplant as-written
(different organism, no multi-session "held-out-day" structure) → a new scoped design + freeze/review is the
gated follow-up. **It unblocks the data-logistics blocker that killed the Allen V3 run; it does not
auto-validate the frozen-V3-as-written.**

All numbers below were read **live this run** by streaming the HDF5 B-tree + small processed datasets of
3 of the 38 worms (worm indices 0, 1, 10) from `dandiarchive.s3.amazonaws.com` — proving both the structure
and that streaming access works in THIS environment.

---

## 1. License & access — **Y (clean, open, no gate)**
- **License:** `spdx:CC-BY-4.0`. **Access:** `dandi:OpenAccess`, `embargo_status: OPEN`. No credential,
  no owner gate, no DUA. Published + Valid.
- **Structure:** 38 assets = 38 NWB files (one per worm), `sub-<date-idx>-SWF702/..._behavior+image+ophys.nwb`.
- **Total size:** **1,011,743,300,552 bytes ≈ 1.01 TB**; per-file **~26.3–27.0 GB** (dominated by raw image
  stacks, not the analysis data — see §5).
- Species *C. elegans*; approaches = cell-population imaging + behavioral; `variableMeasured` =
  ProcessingModule / BehavioralTimeSeries / PlaneSegmentation / BehavioralEvents (neural **and** behavior
  co-registered in each file).

## 2. Per-individual identity continuity — **Y (NeuroPAL; the decisive advantage over Allen)**
- Each worm = whole-brain single-neuron GCaMP with **NeuroPAL structural image → named-neuron identities**.
  Labels are canonical C. elegans names (AVAL, AVAR, AVEL/AVER, ASEL, AIBL/R, RIM, ASH, …), **the same name
  space across worms** → an individual's identified-neuron signature is directly trackable and cross-animal
  comparable.
- Per-worm (observed): **~126–142 segmented ROIs, ~67–97 with NeuroPAL identity.** Cross-worm **shared
  identified neurons**: worm0∩worm1 = **62**; 3-worm intersection = **45**; 3-worm union = **119**. So a
  robust common identified set (~45–62) exists across individuals.
- **Caveat (handle, not blocker):** a fraction of labels carry a confidence qualifier (`"AIY?"`); NeuroPAL
  IDs are deterministic but not error-free. Identity-confidence is a required covariate/filter (analogous to
  — but far stronger than — Allen's missing-identity problem that sank R2/BIOREC).
- **Within-individual repeated structure:** ONE ~16-min recording per worm that **spans multiple behavioral
  states/timescales** (the paper's thesis) — NOT multiple sessions/days per worm. So Allen's "held-out-DAY"
  anti-overfit axis is **not** available; held-out must be held-out-worm or held-out-time-segment (§6).

## 3. Shared stimulus / behavior basis — **Y (rich, simultaneous, common basis)**
- Behavior is recorded **simultaneously** with neural activity (NIR brightfield video at 20,049 frames +
  derived series on the common neural clock). Verified processed `processing/Behavior/*` series, all
  co-sampled with the 1600-frame neural trace, 0% NaN on the ones checked:
  **velocity (signed fwd/rev), angular velocity, body curvature, head curvature, pumping (pharyngeal/feeding
  rate), reversal events, forwardness, feedingness, dorsalness.**
- This is a **common behavioral basis across all worms** (same pipeline/series names) → neural↔behavior can
  be related per-individual AND pooled by identified neuron across individuals. This is NOT a shared external
  *stimulus* (worms freely behave); the shared basis is the **behavioral readout + neuron identity**, which
  is exactly what the Track-D "does identified individual neural function predict that individual's behavior"
  question needs.

## 4. N / sample sizes — **Y at unit-level; marginal at pure between-individual**
- **38 worms** (all strain SWF702 → genetically identical: individual variation is developmental/state, not
  genotype — a *plus* for isolating functional individuality, a *limit* for "genetic individuality").
- **~67–97 identified neurons/worm**; recording **1600 volumes @ 1.667 Hz ≈ 16.0 min** per worm.
- Behavioral states richly sampled within each 16-min run (forward/reverse/turn/feeding) — many behavior
  transitions per worm.
- **Power:** at the **unit level** (identified-neuron observations: ~45 common identities × up to 38 worms,
  plus ~100 neurons/worm) it **clears the V3 MDE≤0.05 bar with headroom** — the same unit-level argument V3
  used. At the **pure between-individual** level, **N=38 worms is marginally below the N≥40** re-id
  threshold; but the Track-D target here is **continuous behavior regression** (richer than binary re-id), so
  38 individuals is adequate for a per-individual neural→behavior decode with cluster-robust inference over
  worms. Honest: do NOT claim a between-individual re-identification at the V3 N≥40 standard on 38 worms;
  frame as unit-level + continuous-decode.

## 5. Feasibility vs Allen — **Y (decisively; streaming proven this run)**
- The 27 GB/file is **raw image data** bundled in: `CalciumImageSeries` (1599×322×212×80×2 uint16 ≈ 35 GB
  raw) + `BF_NIR` brightfield video (20049×968×732 uint8 ≈ 14 GB) + NeuroPAL raw. **You never need these.**
- The **analysis-ready** per-worm payload is tiny: `SignalCalciumImResponseSeries/data` (1600×134 f64 ≈
  **1.7 MB**) + `SignalRawFluor` (~1.7 MB) + ~9 behavior series (1600 f64 ≈ **0.12 MB**) + neuron IDs/labels/
  coords (~KB). **≈ 3–4 MB of real data per worm.**
- **Download estimate for the usable 38-worm subset: well under ~1 GB** (realistically ~0.2–0.5 GB including
  HDF5 chunk/b-tree overhead on byte-range reads). **I read 3 worms' full structure + arrays in seconds**
  via `remfile`+`h5py` against `dandiarchive.s3.amazonaws.com` — the host is reachable and range reads work
  here. This is **not an estimate of feasibility; it is demonstrated.**
- **vs Allen:** Allen V3 = 779 experiments × GB, serial, ~26-day wall, stalled at 5/779 after 4 h. Flavell =
  38 files, stream only the processed MB. **The download wall that blocked Track-D does not exist here.**

## 6. Verdict — **Y / MODIFY. Cleaner and more feasible than Allen VB-2P for Track-D.**
**Why cleaner:** (a) **deterministic cross-animal neuron identity (NeuroPAL)** — directly solves the
individuality problem that sank R2/BIOREC and that Allen 2P cannot address (no cross-animal cell identity);
(b) whole-brain single-neuron resolution with **behavior co-registered on a common basis**; (c) single
strain removes genotype confound. **Why more feasible:** usable subset is **< 1 GB via proven streaming**,
not a 779×GB download wall.

**Why MODIFY (not plain Y):**
1. **Observational, no interventions** (confirmed; matches SNSR_ASSESSMENT §2). It is the right testbed for
   the Track-D **neural↔behavior prediction** question (D#4 unit-level replication; D#5 individual-behavior
   bridge) — it is **NOT** the causal-perturbation endpoint (that remains DANDI 001075 / EXP-SNSR-01).
2. **Frozen V3 does not transplant as-written:** different organism, continuous-behavior target (not binary
   visual re-id), and **no multi-session "held-out-day"** structure → held-out must be **held-out-worm**
   (cross-animal identified-neuron generalization) and/or **held-out-time-segment** within worm. New scoped
   design + power pre-registration + adversarial review (the standing gauntlet) is required — a **gated
   follow-up**, exactly backlog item **Track-D #4**.
3. Must handle **NeuroPAL ID confidence** (the `?` labels) as a covariate/filter, and keep inference
   **cluster-robust over the 38 worms** (N=38 is marginal at the between-individual level).

**Does it unblock Track-D?** **Yes — the data-logistics blocker that killed the Allen V3 run.** It provides a
runnable, open, identity-resolved same-individual neural↔behavior testbed at trivial download cost. It does
**not** auto-validate the frozen V3 design; it enables a new, better-scoped executable design. Recommend
promoting **Track-D #4** (apply the unit-level function method to Flavell) from GATED → ELIGIBLE, as a
design-first step (no run until freeze+review). **No bulk download, no experiment run, no commit performed
here** (verification only; director commits).

---
*Evidence captured live 2026-11-22 via DANDI REST API + remfile/h5py byte-range streaming of assets
e98c6a55… (worm0), worm1, worm10 from the published version. No raw image data downloaded.*
