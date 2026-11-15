# EXP-FLY11 — Root-cause diagnosis: WHERE the fly connectome→activity prediction breaks

**Date:** 2026-11-13 · **PRD:** v2.0 (PRIMARY objective, P1) · **Nature:** DIAGNOSTIC —
explains the honest negatives (FLY08b/08c/09/10), does **not** attempt a new positive prediction,
fits nothing, manufactures no positive. · **Evidence:** analysis/diagnostic, anchored by the
independently-validated **sugar→SEZ** positive control (EXP-FLY07/FLY02).

> **Why this experiment.** OBRI's biggest unresolved objective is predicting **real** fly neural
> activity from anatomical connectivity. Every attempt is an honest negative/null: FLY08b (sugar
> sim vs walking, ρ=−0.34, null not beaten), FLY09 (behaviour-matched walk−rest differential,
> ρ=−0.19, nulls not beaten), FLY08d/10 (loom — no reproducible evoked signal in public voxel
> data). The question here is **not** "can we get a positive" but "**where** does the pipeline
> break, and how much of the gap is each cause": (a) anatomical correspondence/registration,
> (b) sensory input / drive specification, (c) missing physiology. Each hypothesis gets a control
> that **isolates** it, with the sugar→SEZ case — where registration demonstrably works — as the
> anchor. All analyses reuse **existing committed artifacts** (drive spike parquets, the FLY09
> per-region observed differential, the FLY08d loom evoked matrix) and the **same** pipeline
> (`calcium_obs`, `fly_atlas`). Nothing new streamed; nothing fit.

## 0. The anchor — what "registration works" actually means (sugar→SEZ)

The sugar positive control is a **forward-localization** test: drive the EXP-FLY02 sugar GRNs
(a biologically-correct **sensory entry** point), propagate through the Shiu LIF, register by soma
position → the activity must land in the ventral **SEZ**. It does, sharply:

| sugar control | value |
|---|---|
| active neurons with soma | 316 |
| median normalized DV (active) vs population | **0.878** vs 0.627 |
| fraction ventral half | **0.968** |
| predicted DV marginal [dorsal, mid, ventral] | **[0.002, 0.024, 0.974]** |
| predicted-region participation ratio (of 27) | **5.6** (concentrated) |

So registration **works when the drive is a validated sensory entry and the signal is
circuit-concentrated.** This is the regime the walk/loom cases depart from — and the diagnosis
below is essentially a map of *those departures*.

## 1. Anatomical correspondence / registration (hypothesis a) — **SMALL contributor**

**Control: soma-jitter robustness.** Perturb every driven neuron's normalized soma coordinate by
Gaussian noise of σ (voxel-scale ≈ 0.004, inter-individual ≈ 0.03–0.1 of axis extent) and watch
two quantities degrade — the **sugar ventral fraction** (the positive control) and the **walk ρ**:

| σ (norm.) | sugar ventral frac | walk ρ (DN∪CX) |
|---|---|---|
| 0.0 | 0.974 | −0.186 |
| 0.004 (voxel) | 0.974 | −0.181 |
| 0.03 (inter-indiv.) | 0.974 | −0.162 |
| 0.06 | 0.970 | −0.106 |
| 0.1 | 0.950 | +0.003 |
| 0.2 | 0.844 | +0.127 |

The sugar control is **robust** to realistic registration error; the walk ρ sits at the noise
floor **regardless** of jitter, and in fact drifts *toward zero / positive* as jitter grows —
meaning the walk prediction is an **actively mis-structured** map, not a registration-blurred one.
Registration precision is therefore **not** the binding constraint: the walk prediction fails even
at the coarse DV level where registration demonstrably works. Registration contributes only
through (i) **soma ≠ signal location** (descending neurons and VPNs, whose output is nowhere near
their somata) and (ii) **unresolved fine within-region ML/AP structure** — the latter already
measured in FLY08c (inside the SEZ slab the sim's fine ML/AP pattern is anti-correlated with
observed, ρ=−0.37, while coarse support-region ρ=+0.34). **Attribution ≈ 20%.**

## 2. Sensory input / drive specification (hypothesis b) — **LARGE and the most ACTIONABLE**

The pre-committed FLY09 primary drive was **DN ∪ CX** (descending + central complex). Decomposing
it against the fly0 walk−rest differential is decisive:

| drive | ρ vs observed walk−rest | beats nulls? | predicted DV marginal [D,M,V] |
|---|---|---|---|
| **CX_only** (steering/integration, intra-brain) | **+0.203** | **YES** (anat p=0.0, degree p=0.005) | [0.608, 0.308, 0.084] |
| **DN_only** (descending command OUTPUT) | **−0.482** | no (worse than null) | [0.158, 0.205, 0.637] |
| **DN ∪ CX** (pre-committed primary) | −0.186 | no | [0.452, 0.268, 0.280] |

The mechanism is now explicit in the DV marginals. The **observed** walk−rest increase is
**dorsal/mid** (DV means dorsal 0.011, mid 0.019, ventral ≈ 0.000). **CX predicts dorsal/mid**
(61% dorsal) → it matches, and beats both nulls. **DN predicts ventral** (64%) → it mismatches,
and is strongly anti-correlated. Their union **dilutes** the good CX signal with the bad DN signal
and lands at null. So the connectome **does** carry real intra-brain signal — the FLY09 primary
just **drove it through the wrong population.** Descending neurons carry locomotor **commands out
to the VNC**, which the brain volume does not image; they are a command **output**, not the
sensory/integration **entry** that sugar GRNs were. The model is driven through the wrong door for
walking. (This is honest: CX was *not* the pre-committed primary, and promoting it post-hoc would
be a free parameter — FLY09 correctly keeps it as an exploratory hint. The diagnostic value is
that it localizes the fault to the **drive**.) **Attribution ≈ 40%.**

## 3. Missing physiology (hypothesis c) — **LARGE; dominates the walk−rest DIFFERENTIAL**

What class of signal can a **silent-baseline feedforward LIF** not produce? Characterize the
observed walk−rest differential directly:

| observed walk−rest (fly0) | value |
|---|---|
| fraction of regions **positive** | **0.815** (walk raises activity almost everywhere) |
| global mean dF/F | +0.0099 |
| global offset as fraction of total 2nd moment | **0.38** |
| region participation ratio (spread) | **16.1 / 27** (broad) |
| predicted (DN∪CX) participation ratio | 9.1; **1 region exactly 0** |

The observed signal is a **broad, near-global positive increase** — the signature of a brain-wide
**arousal / neuromodulatory gain** rise with locomotion (documented in flies, e.g. Aimon et al.
2019: brain-wide activity scales with movement). A feedforward LIF driven at specific neurons from
a **silent** baseline produces a **peaked** map with exact zeros in undriven regions; it
**structurally cannot** produce a diffuse global gain change, slow behavioural-state covariation,
adaptation, or neuromodulatory state. ~38% of the observed differential's second moment is a
near-uniform offset the connectome has no mechanism to generate. This is the single largest reason
the walk−rest *differential* — specifically — is the wrong target for this model. **Attribution ≈ 40%.**

**Loom (001869) is a distinct, non-model blocker.** The per-voxel evoked map has split-half
reproducibility r ≈ 0 (−0.002 over 11,858 voxels, 198 photodiode onsets): **no reproducible
evoked signal exists** in the public ~1.88 Hz voxel stream, so FLY08d/10 correctly **gate** the
matched test. That is a **data/SNR-availability** blocker (needs the authors' ROI segmentation),
not a connectome-model failure — and must be kept separate in the accounting.

## 4. Decomposition — where the gap comes from

| cause | share | basis | fixable here? |
|---|---|---|---|
| (a) anatomical registration | **~20%** | sugar control robust to jitter; walk fails at the coarse level that works; only fine ML/AP + soma≠signal remain | partially (finer grade needs same-individual/segmented data) |
| (b) drive specification | **~40%** | CX beats null, DN anti-correlates, union null; wrong entry point (command output vs sensory entry) | **YES — measurable, immediate** |
| (c) missing physiology | **~40%** | observed = diffuse global-gain/arousal signal a silent feedforward LIF cannot produce; dominates the differential | yes, but needs a model change or a changed target |

(Shares are qualitative, read off the isolation controls, not a fitted variance partition — stated
honestly as such. The point is the **ordering and mechanism**, not three significant figures.)

## 5. The single most promising fix

**Test the connectome on the component it CAN produce, driven through a VALIDATED entry point —
i.e. return to the sugar→SEZ regime that works, on a stimulus-locked recording.**

1. **Change the target.** Drop the free-behaviour **walk−rest differential** (dominated by the
   missing global-gain physiology) in favour of a **stimulus-locked, circuit-specific evoked**
   response, where feedforward connectome propagation is the appropriate model. The sugar→SEZ
   localization and the CX-beats-null hint both show the connectome carries real signal in exactly
   this regime.
2. **Change the drive.** Drive the matching **sensory entry** neurons (as sugar GRNs; or ORNs/PNs
   for odor; or looming VPNs for loom), **not** command outputs (DN). CX-type integration centres
   are acceptable; descending output populations are not.

**What it needs:**
- **Data:** a publicly streamable whole-brain (or **ROI-segmented**) GCaMP recording with **logged
  stimulus onsets** and **detectable evoked SNR** — sugar/odor ideal; or the authors' ROI traces
  for 001869 loom (onsets are already recovered, FLY08d). FLY08c/08d/10 already establish that this
  **data availability** is the binding external gap.
- **Model:** *either* (preferred, cheap) restrict the comparison target to the **stimulus-locked
  evoked component** so the existing feedforward LIF is appropriate; *or* (larger) add a
  **behavioural-state / neuromodulatory global-gain term** so the model can express the diffuse
  arousal component of free-behaviour recordings. The cheap option is the next concrete step and
  needs **no new model**, only a matched stimulus-evoked dataset in the ready FLY08c harness.

## 6. Honest limitations & evidence level

- **Diagnostic, not a positive test.** Nothing here overturns a negative; the negatives are
  **explained**. No parameter is fit; the forward model and registration are the fixed, documented
  ones; the CX hint is **not** promoted to a primary result.
- **Anchored on fly0** (sub-fly-089) — the same individual the FLY09 nulls were built against. The
  per-fly ρ spread is wide (FLY09); the diagnosis concerns *mechanism*, which is consistent across
  the FLY08b/08c/09 observations (dorsal observed vs ventral sugar/DN prediction).
- **R2 regional; different individuals; unsegmented voxel calcium** — the standing caveats apply.
  The gap shares are qualitative isolation read-outs, not a fitted partition.
- The registration remains **independently validated** (sugar→ventral SEZ); this diagnosis
  *depends* on that and does not weaken it.

## Reproduce
```bash
.venv/bin/python experiments/EXP-FLY11/diagnose.py
# -> experiments/EXP-FLY11/results.json
# reuses: results/fly/{sugarR_bounded_n2,locomotor_*_r150_n2}.parquet,
#         results/fly/exp_fly09_behavior_matched.json, results/fly/exp_fly08d_obs226.npz
```
