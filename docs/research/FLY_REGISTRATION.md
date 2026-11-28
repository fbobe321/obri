# EXP-FLY07/08b — Anatomically-justified connectome↔recording registration (R2)

**Date:** 2026-11-12 · **PRD:** v2.0 (PRIMARY v2.0 objective) · **Milestone:** M2/M3 ·
**Evidence:** registration = structural (FlyWire annotations, R2); comparison =
`held-out biological prediction` at **regional (R2)** resolution — honest **negative/weak**
result, reported with baselines + uncertainty.

> The prior EXP-FLY08 compared a connectome spiking sim to real whole-brain calcium using
> **arbitrary image super-pixels** (an 8×8 pixel grid on 3 raw z-planes) with **no
> correspondence** between a connectome neuron and an image region — so it could only compare
> *global distributional* statistics, never region-by-region. This work builds an
> **anatomically-justified regional correspondence (grade R2)**: every connectome neuron and
> every calcium voxel is placed in the **same canonical anatomical grid**, so region *k* on each
> side names the same normalized anatomical location. We then re-run the comparison at **fixed
> neural + observation parameters (no fitting, no added free parameters)** and ask the key
> question: **does anatomy improve agreement over an anatomy-scrambled baseline?**

## 1. Connectome side — neuron → region (`projectv/living/fly_atlas.py`)
The Shiu model's files (`external/shiu/*completeness*.csv`, `*connectivity*.parquet`) carry
**only FlyWire root IDs + edges + a sign** — no region, neuropil, or coordinate. We attach the
**public FlyWire neuron-annotation table** (Schlegel et al., *Nature* 2024; extended Berg et al.
2025), which gives per root ID: **soma_x/y/z** (FAFB 4×4×40 nm voxel space), **super_class /
cell_class**, **side**, **top_nt**.

- **Provenance (bounded fetch, raw gitignored — PRD §15.3):**
  `github.com/flyconnectome/flywire_annotations` →
  `supplemental_files/Supplemental_file1_neuron_annotations.tsv` (31.7 MB, **FlyWire release
  783**, CC-BY 4.0). SHA-256 `b214970b…683cd`; manifest `data-manifests/flywire_annotations.yaml`;
  raw under `data/raw/flywire/` (gitignored) + a 2.1 MB column-subset parquet the module reads.
- **ID coverage (honest):** 139,248 annotated neurons. **83.4%** of the Shiu **630**-release IDs
  resolve (630→783 edits change some root IDs), **100%** of the 783 IDs. Of the EXP-FLY02 sugarR
  **active** neurons, **87.8% map** (316/394 with a brain soma). **75.2%** of all 127,400 Shiu
  neurons receive a grid region (unmapped = absent from 783, or no brain soma, e.g. peripheral
  sensory GRNs).
- **Scheme (`anat_grid`):** soma coords → canonical anatomical axes **ML/DV/AP**, each
  normalized to [0,1] by robust percentiles of the (non-optic) annotation population, binned
  into an `n_ml × n_dv × n_ap` grid. `AnatFrame.unit` + `AnatFrame.region` are the **shared
  primitives the recording side reuses**, so region indices correspond across modalities.
  A complementary `superclass` scheme (optic/central/sensory/…) is provided for context (it is
  cell-class, not spatial, so not used for the voxel comparison).

## 2. Recording side — voxel → the SAME region
DANDI 000727 functional volume: **(T=3384, X=256, Y=128, Z=49)**, grid_spacing
**2.55 × 2.67 × 5.0 µm**, FOV **654 × 342 × 245 µm**, location *whole brain*. Each voxel's
**physical coordinate** is normalized to [0,1] by the FOV and binned with the **same frame grid**
(`fly_atlas.calcium_voxel_regions`). **Axis correspondence (documented, not fit):** calcium
`X→ML` (widest, 654 µm), `Y→DV` (342 µm), `Z→AP` (245 µm) — matched to the connectome
ML/DV/AP by anatomical convention **and** by comparable physical extent (connectome non-optic
soma spans ≈ 778 × 303 × 277 µm). 26/27 grid regions are populated on **both** sides.

## 3. Registration grade — **R2 (honest; never R4)**
Coarse regional correspondence by **anatomical soma/voxel position** on canonical axes. It is
**not** R3/R4: the connectome fly and the recording fly are **different individuals**, the
calcium is **unsegmented voxel data**, and the two frames are aligned only by **axis identity +
normalized extent** (not a warped template). Cross-individual **orientation (L/R, D/V, A/P)
carries a flip ambiguity**, handled as a pre-committed canonical orientation + a reported
**sensitivity analysis over all 8 flips** — **never fit** to the recording.

## 4. The registration is anatomically correct (independent control, EXP-FLY07)
Validated **without the recording**: the EXP-FLY02 sugar-activation pathway must localize to the
ventral **subesophageal zone (SEZ)**, where gustatory/feeding circuits live. The 316 firing
neurons with somata have **median normalized DV = 0.88 (96.8% in the ventral half)** vs the
population **0.63 (61.5%)** — a clean ventral/SEZ localization. The registration places predicted
activity where it anatomically belongs. ✓

## 5. Improved comparison (EXP-FLY08b) — does anatomy improve agreement?
**Predicted** regional activity = EXP-FLY02 sugarR spikes → each neuron's forward-modelled peak
dF/F0 (`calcium_obs`, **fixed GCaMP6f params, never fit**) summed per region. **Observed** =
bounded **streamed** DANDI slice (13 z-planes × 120 volumes, xy-stride 4, **91 HTTP range
requests, 26,624 voxels, nothing downloaded**) → per-region mean voxel activity (temporal std of
dF/F). **Agreement** = Spearman ρ across the 27 regions. **Null** = permute which region each
active neuron lands in (**destroys the anatomy the registration adds** — the "arbitrary
parcellation" control), 1000×. Same predicted function for test and null, so only anatomy changes.

| test (fixed params) | Spearman ρ | baseline / null | verdict |
|---|---|---|---|
| **anatomical, 3×3×3 (canonical)** | **−0.336** [boot95 −0.65, +0.03] | anatomy-scrambled null **−0.312** [−0.35, −0.27], **p=0.89** | **anatomy does NOT beat null** |
| orientation-flip sensitivity (8 flips) | range **[−0.336, +0.052]** | — | no orientation gives meaningful positive agreement |
| robustness, 2×2×2 | −0.714 | null −0.778, p=0.26 | null/negative |

**Honest result: a NEGATIVE/null result.** At fixed parameters, anatomically-justified
registration does **not** improve held-out calcium agreement over the anatomy-scrambled baseline.

**Why — and why it is informative (not a failure of the registration):** the comparison is now
sensitive enough to reveal an **interpretable anatomical dissociation**. Predicted activity
concentrates in **ventral/SEZ** regions (grid regions 7/15/16/24/25), exactly where observed
**walking** activity is *low*; observed activity is highest in **dorsal** regions (central-complex
/ locomotor / optic), where the sugar sim predicts ≈0 — hence the mild **anti-correlation**. This
is the **expected** consequence of the **unmatched condition** (**sim = sugar/feeding
activation** vs **recording = spontaneous walking**) in **different individuals** — not a defect
of the registration (which Section 4 validates independently). The arbitrary-super-pixel approach
could not even express this comparison; the anatomical registration can.

## 6. Honest limitations
- **Condition mismatch dominates.** DANDI 000727 is walking-only; the matched test (a
  taste/sugar-stimulus 2P recording vs the activation sim) is not available in this dataset. A
  negative result under mismatch was expected (PRD §22) and is **not** evidence about
  reconstruction fidelity.
- **R2, not finer.** Coarse grid; soma-position (not arbor/neuropil) placement; cross-individual
  axis alignment by extent, with a real orientation flip ambiguity (reported, not fit).
- **630→783 ID drift** loses ~17% of neurons; 25% of all Shiu neurons are unplaced (no 783 match
  / no brain soma). The active-pathway coverage (88%) is the figure that matters here.
- **No free parameters were added** to improve the fit — by design. The null is honest.

## 7. What was built toward the objective
A reusable, provenance-tracked **neuron→region atlas** (`fly_atlas.py`, 8/8 unit tests) with an
**independently-validated anatomical registration (R2)**, applied identically to the connectome
and the recording, and a **registered, baseline-controlled, uncertainty-quantified** comparison
(EXP-FLY08b). The infrastructure is condition-agnostic: pointed at a **matched-condition**
recording it would be the proper test of whether anatomy improves prediction. On the available
walking data the honest answer is **no improvement**, for a clearly interpretable anatomical
reason.

## Reproduce
```bash
.venv/bin/python -m pytest tests/test_fly_atlas.py -q                       # 8/8 atlas tests
.venv/bin/python experiments/EXP-FLY07/build_registration.py                # registration + SEZ control
.venv/bin/python experiments/EXP-FLY08b/compare_registered_calcium.py       # streams DANDI, compares
# raw FlyWire annotations (gitignored): see data-manifests/flywire_annotations.yaml
# -> results/fly/exp_fly07_registration.json, results/fly/exp_fly08b_registered.json
```
