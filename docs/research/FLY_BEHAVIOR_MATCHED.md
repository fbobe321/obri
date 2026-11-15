# EXP-FLY09 — Behaviour-matched held-out fly calcium prediction (walk − rest differential)

**Date:** 2026-11-13 · **PRD:** v2.0 (PRIMARY objective) · **Milestone:** M2/M3 ·
**Evidence:** `held_out_biological_prediction` (qualified: **R2 regional**, **different individuals**,
unsegmented **voxel** calcium — never R4 / per-neuron / same-individual). Negatives preserved.

> **Why this experiment, why now.** EXP-FLY07 built and *independently validated* an anatomically-
> justified **R2** registration (the EXP-FLY02 **sugar** activation localises to the ventral **SEZ**).
> EXP-FLY08b/c then found the prior calcium-prediction attempt was **null**, diagnosed as a
> **condition mismatch**: the recording (DANDI 000727) is **spontaneous walking**, while the only
> *validated, simulatable* Shiu activation was **sugar/feeding** — different behaviour, different fly.
> The fix here does **not** need new data: 000727 already carries **FicTrac walking behaviour**
> alongside whole-brain GCaMP6f. So instead of predicting absolute activity we predict the
> **walk-minus-rest DIFFERENTIAL** regional calcium pattern, driving the connectome with a
> **pre-committed locomotor drive**. This is the director's #1 wanted result restated as a runnable,
> behaviour-matched, no-free-parameter test: *does **anatomy** give a real, held-out increase in fly
> calcium prediction once the behavioural condition is matched — without adding free parameters?*
>
> (This stays on **000727**. It is **not** the loom/001869 line of EXP-FLY08d.)

## 1. Design (anti-circularity + no free-fitting are paramount)

**Observed walk − rest differential** (`o[r]`): stream 000727 (HTTP range requests, nothing
downloaded). Per calcium volume, mean **FicTrac MovementSpeed** in its window. **walk** frames =
**top tercile** of per-volume speed; **rest** frames = **bottom tercile** (pre-committed, unit-free).
The dataset is gzip-**chunked** `(152, 256, 128, 1)` (one z-plane × 152 frames), so we read
**chunk-aligned**: contiguous 152-frame time-blocks for strided z-planes, then classify loaded
frames. Per-voxel `dF/F` (F0 = per-voxel mean over loaded frames); differential =
`mean_walk − mean_rest`; register voxels to the `fly_atlas` **R2 anat_grid** → `o[r]`.

**Predicted walk − rest differential** (`p[r]`): drive the **pre-committed locomotor set** through
the **Shiu LIF connectome** ("walk"), forward-model each neuron's spikes → GCaMP6f with the
**FIXED** `calcium_obs` params (peak `dF/F0`, trial-averaged), sum per `anat_grid` region.
"**Rest**" = the **undriven** baseline network (no background drive → ~silent), so `p[r]` is the
propagated locomotor-drive map (documented asymmetry; the real differential removes a shared
baseline the silent model does not have).

**Pre-committed drive** (`experiments/EXP-FLY09/drive_spec.json`, committed **before** any scoring):
locomotion is commanded/controlled by two **cell-type-identifiable** populations —
**descending neurons** (`super_class=='descending'`, the brain's motor-command output) and the
**central complex** (`cell_class=='CX'`, the navigation/steering centre, densely intra-brain
connected). **Primary drive = DN ∪ CX** @ the published default **r_poi = 150 Hz**. Sensitivity:
DN-only, CX-only, and a magnitude sweep {50, 150, 300 Hz}. No neuron is chosen by fit; the **only**
free quantity is the single global drive rate, reported as a sweep. The **primary** is fixed to
DN ∪ CX @ 150 Hz **regardless of which variant scores best**.

**Scoring:** spatial **Spearman ρ**(`p`, `o`) across grid regions, vs two nulls —
(a) **anatomy-scrambled** (permute neuron→region among driven neurons) and
(b) **degree-preserving** (permute region labels **within weighted-degree strata**, controlling for
"hubs sit where activity is"). **Bootstrap CI** across flies and across walk/rest **epoch splits**.
Orientation-flip sensitivity reported (canonical `000` pre-committed; selecting the best flip would
be a free parameter, so it is **not** done).

**STRICT guarantees honored:** no fitting of calcium/registration params; R2 regional, different-fly
caveat (never per-neuron/same-individual); **stream only** (nothing downloaded); pre-committed
locomotor drive; anatomy-scrambled + degree nulls; bootstrap CIs.

## 2. Compute (reproducible)

```bash
# predicted side: pre-committed locomotor drive through the Shiu LIF (bounded Brian2)
.venv/bin/python experiments/EXP-FLY09/run_locomotor_drive.py DN_union_CX 150 2 1000
.venv/bin/python experiments/EXP-FLY09/run_locomotor_drive.py DN_only 150 2 1000
.venv/bin/python experiments/EXP-FLY09/run_locomotor_drive.py CX_only 150 2 1000
.venv/bin/python experiments/EXP-FLY09/run_locomotor_drive.py DN_union_CX 50 2 1000
.venv/bin/python experiments/EXP-FLY09/run_locomotor_drive.py DN_union_CX 300 2 1000
# observed side + scoring (streams 000727, nothing downloaded)
.venv/bin/python experiments/EXP-FLY09/compare_behavior_matched.py
# -> results/fly/exp_fly09_behavior_matched.json ; experiments/EXP-FLY09/results.json
```

The per-neuron `PoissonInput` of the EXP-FLY02 pattern does not scale to thousands of drivers, so
the drive is the **vectorised equivalent**: a `PoissonGroup` (one unit per target, rate `r_poi`)
one-to-one onto the drive set with weight `w_syn·f_poi` into `v` — **identical semantics** to
`model.poi()`. Drive runs: ~13–25 s each, peak RSS ~3.4 GB (bounded).

## 3. Results — honest NEGATIVE (anatomy does not beat the nulls, behaviour-matched)

`results.json` (3 flies streamed from 000727; 27-region R2 grid). **Primary, pre-committed drive
DN ∪ CX @ 150 Hz** (5,644 driven neurons mapped):

| quantity | value |
|----------|-------|
| ρ(predicted, observed walk−rest), fly0 | **−0.186** |
| per-fly ρ | [−0.186, +0.158, −0.166] |
| across-fly mean ρ | **−0.065** |
| anatomy-scrambled null mean [95% CI] | −0.164 [−0.203, −0.131] · **p = 0.87** · beats = **no** |
| degree-preserving null mean [95% CI] | −0.185 [−0.227, −0.152] · **p = 0.56** · beats = **no** |
| bootstrap ρ CI (flies × epoch-splits) | **[−0.263, +0.200]** (mean −0.045) — **spans zero** |
| flip sensitivity (8 orientations) | range −0.191 … +0.121; **canonical `000` = −0.186** (pre-committed) |

**The primary drive does not beat either null** (anatomy-scrambled p=0.87, degree-preserving p=0.56),
the across-fly signal is inconsistent (only 1 of 3 flies positive), and the bootstrap CI spans zero.
This is an **honest negative, even with behaviour matched** — likely limited by voxel resolution,
inter-individual variance, or drive mis-specification. The pre-committed `000` orientation is in fact
one of the **most negative** of the eight flips (the cherry-pick would have been `110` = +0.12), so
the canonical choice was **not** tuned to help.

**Sensitivity variants** (reported, not relabelled as primary): `DN_only` is strongly *anti*-correlated
and worse than its null; the magnitude sweep (50/300 Hz) is also null. `CX_only` @ 150 Hz **does** beat
both nulls (ρ=+0.142, anatomy p=0.0, degree p=0.005). This is reported honestly as an exploratory hint,
**not** a confirmed result — it was not the pre-committed drive, and promoting it post hoc would be a
free parameter. It does, however, serve as an **internal positive control**: the same pipeline *can*
surface an above-null signal when one is present, so the primary negative is **not** a broken-pipeline
artifact.

> **Independent-verification note.** Re-reviewed the code and re-ran the scoring harness. Method
> confirmed sound: pre-committed drive is cell-type-selected (not fit), both nulls are correctly
> constructed, the flip sweep is not cherry-picked, and the bootstrap CI spans zero. One reporting
> nuance for integration: the anatomy/degree nulls and their p-values are computed on **fly0 only**
> (the 1000-shuffle null is built against `obs_reg_flies[0]`), while the headline **−0.065** is the
> across-fly *mean* ρ. The negative verdict is robust either way — fly0 ρ (−0.186) sits inside/below
> the fly0 null, the per-fly ρ spread is wide and mostly negative, and the flies×epochs bootstrap CI
> spans zero. Verdict: **confirmed honest negative.**

## 4. Honest limitations & evidence level

- **R2 regional, not finer**; the connectome fly and each recording fly are **different
  individuals**; the calcium is **unsegmented voxel** data. This is never per-neuron / same-individual.
- The predicted **"rest"** is the **~silent undriven network** — a documented asymmetry vs the real
  differential (which subtracts a non-silent baseline).
- Cross-individual axis orientation carries a **flip ambiguity** (reported as sensitivity; canonical
  `000` pre-committed, never selected to maximise fit).
- **No free parameters are fit.** The drive set is fixed by cell type; the single drive magnitude is
  swept, not tuned; GCaMP6f and registration params are fixed. The result stands or falls on anatomy.
- Evidence = **`held_out_biological_prediction` (qualified)**. A null is preserved as the honest
  result; the drive was **not** tuned to manufacture a positive.
