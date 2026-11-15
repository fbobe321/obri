# EXP-FLY08c — Condition-matched comparison: search, honest gap, and region-restricted best-effort

**Date:** 2026-11-12 · **PRD:** v2.0 (PRIMARY objective) · **Milestone:** M2/M3 ·
**Evidence:** `held-out biological prediction` at **regional (R2)**; the matched test is **not
runnable on public data** (documented gap) — the best-effort comparison is on an **independent,
still-UNMATCHED** whole-brain fly, reported with baselines + uncertainty. Negatives preserved.

> **Why this experiment exists.** EXP-FLY07 built and *independently validated* an anatomically-
> justified R2 registration (the EXP-FLY02 **sugar** activation localizes to the ventral **SEZ**).
> EXP-FLY08b then found an honest **negative** on calcium prediction — but the diagnosis was a
> **condition mismatch**: the recording (DANDI 000727) is **spontaneous walking**, while the only
> *validated, simulatable* Shiu activation is **sugar/feeding**, in a **different fly**. The
> bottleneck is therefore **condition matching**. EXP-FLY08c asks: *is a condition-matched,
> publicly accessible recording available to pair with the validated sugar simulation?* — and if
> not, reports the gap honestly and extracts whatever region-restricted signal exists.

## 1. Search — is there a condition-matched, streamable fly dataset?

**Target:** a publicly **streamable** fly **whole-brain (or regional) calcium (GCaMP)** recording
with a **known sensory stimulus** that the Shiu connectome can simulate by driving the
corresponding sensory neurons (ideal: **sugar/taste-evoked whole-brain**, to pair with the
validated sugar sim; acceptable: **odor-evoked**, or another defined stimulus).

**Method.** Queried the DANDI Archive API (`api.dandiarchive.org`) for all *Drosophila* dandisets
(21 found) and keyword-searched taste / sugar / gustatory / feeding / odor / olfactory / whole-brain
/ pan-neuronal / GCaMP / calcium. Streamed NWB structure (HTTP range requests, metadata only) for
the live candidates. Full provenance: `data-manifests/dandi_001869_loom_wholebrain.yaml`.

**Findings (the 21 fly dandisets, condition-matched lens):**

| DANDI | What it is | Usable as a matched whole-brain sensory test? |
|---|---|---|
| **000727** | whole-brain pan-neuronal GCaMP6f, **walking** (EXP-FLY08b used this) | No — spontaneous walking (the original mismatch) |
| **001869** | **whole-brain** pan-neuronal GCaMP6f, **visual threat / loom** (Clandinin Lab) | **Nearly** — but public NWB has **NO stimulus timing** (see §2) |
| 000560 | "Calcium imaging of **odor** responses in the fruit fly **mushroom body**" | No — **0 assets** (metadata-only, empty) *and* MB-regional, not whole-brain |
| 000289 | EPG (compass) 2P calcium, **visual cues** | No — single central-complex structure (one grid region), not whole-brain |
| 000247 | oviDN 2P calcium, egg-laying (opto "stimulation if applicable") | No — regional descending neurons, no clean sensory drive |
| 000296 / 001063/64 / 001205 / 001542 / 000951 | **visual** 2P calcium (motion / sparsity / LC15 / LC social) | No — optic-lobe/visual-neuron-restricted, not whole-brain central pan-neuronal |
| 001565 | 2P calcium, central-complex/mechanosensory relay | No — regional, not an odor/taste whole-brain drive |
| 001609 | thermosensory PN **morphology** (dye fills) | No — anatomy, not functional stimulus-evoked activity |
| 001871 | olfactory-navigation **behavior** (+ opto) | No — behavior only, no calcium |
| taste/gustatory/feeding hits (002009, 001451, 001474, 001527, 001705, …) | **mammalian** | No — not *Drosophila* |

**Bottom line of the search:** **No** publicly streamable fly dataset provides a **sensory-evoked
whole-brain calcium** recording with **usable stimulus timing** that can be paired with a
connectome-simulatable activation. In particular, **no sugar/taste fly whole-brain calcium exists
on DANDI at all** — so the *ideal* pairing (a sugar-evoked recording vs the **validated** sugar
sim) is **not available**. This is a **real data-availability limitation**, confirming the
EXP-FLY08b diagnosis that condition matching (not the registration) is the binding constraint.

## 2. The near-miss: DANDI 001869 (whole-brain, loom) and why it still cannot match

001869 (Clandinin Lab, Stanford; "Unique neural activity states predict action selection in
response to **visual threat**") is the **strongest** candidate and a genuinely valuable resource:

- **Whole-brain pan-neuronal GCaMP6f**, `FunctionalSeries_GCaMP_0` shape **(X=256, Y=128, Z=49,
  T=3384)** — the **same imaging platform and spatial grid as 000727** (note the axis order is
  `XYZT`, transposed vs 000727's `TXYZ`). grid_spacing **2.611 × 2.611 × 5.0 µm**, FOV
  ≈ **668 × 334 × 245 µm**, imaging_rate **1.0 Hz**, 10 assets / 8 flies, CC-BY-4.0. The
  `fly_atlas` R2 registration applies **directly**.
- **But the public NWB contains NO labeled stimulus (loom) timing:** `stimulus/presentation`,
  `stimulus/templates`, `intervals`, and `analysis` are all **empty**. Only walking behavior
  (FicTrac velocity / heading / position) is present, for some sessions. A raw **4-channel
  `VoltageRecording_0`** (18,000,000 × 4 float64 DAQ trace) exists on *some* sessions and **likely
  carries the visual-stimulus signal on one channel**, but the channels are **unlabeled** (no
  electrodes/description table), so **loom onset times cannot be recovered as reliable ground
  truth**. ⇒ **stimulus-locked (loom-evoked) epochs cannot be isolated** from the public release.

So, for OBRI's purposes, 001869 is — like 000727 — effectively a **spontaneous / walking (+ 
unlogged loom)** whole-brain recording. A *matched* loom test would additionally require building
a **loom-driving activation** (e.g. LPLC2/LC4 looming-detector VPNs) that is **not** independently
validated the way sugar→SEZ is, risking a manufactured choice — so it is **not** done here.

## 3. Best-effort on 001869 — independent-fly replication + region-restricted SEZ test

Because 001869 is an **independent** whole-brain fly (different individual, lab, and imaging run
than 000727), it supports two honest, parameter-free analyses with the **validated sugar sim**
(EXP-FLY02 spikes → fixed GCaMP6f forward model → `fly_atlas` R2 grid; **no fitting**):

### 3a. Replication of the EXP-FLY08b unmatched negative (whole-brain, 3×3×3)
Streamed bounded slice of `sub-fly-228` (column-major, **394 HTTP range requests, 11,858 voxels,
90 volumes, xy-stride 12, nothing downloaded**; 209 s). 316 active sugar neurons mapped; 27 regions.

| test (fixed params) | Spearman ρ | anatomy-scrambled null | verdict |
|---|---|---|---|
| **anatomical, 3×3×3 (canonical)** | **+0.540** [boot95 +0.21, +0.75] | null **+0.549** [+0.49, +0.61], **p=0.628** | **anatomy does NOT beat null** |
| orientation-flip sensitivity (8) | range **[−0.100, +0.576]** | — | DV-flips go negative; no flip gives a null-beating positive |

**Honest result: null — anatomy does not improve agreement.** Note the *level* differs from
EXP-FLY08b (000727, where both test and null were ≈ −0.33): on this independent fly both the
anatomical and the anatomy-scrambled ρ are ≈ **+0.55**. That means the apparent whole-brain
agreement here is **occupancy/coverage-driven** (scrambling the anatomy leaves it unchanged), **not
anatomy-driven** — the same qualitative conclusion as EXP-FLY08b (anatomy adds no held-out signal),
reproduced on a different individual, lab, and imaging run.

### 3b. Region-restricted SEZ test (the lead's explicit ask)
Instead of whole-brain, restrict to **where the sugar sim actually predicts signal**: (i) the
sim's **support** regions, and (ii) a finer **ventral-slab** ML×AP sub-grid (DV unit ≥ 2/3, the
SEZ band), masking (not clipping) out-of-slab voxels/neurons. Null = permute predicted labels
among the shared sub-regions.

| region-restricted test | n | Spearman ρ | perm null | empirical p | verdict |
|---|---|---|---|---|---|
| sim **support** regions (sim predicts >0) | 16 | +0.338 | +0.002 | **0.110** | weak positive, **not significant** |
| **ventral SEZ slab** (DV≥⅔), 3×3 ML×AP sub-grid (4,312 voxels) | 9 | **−0.367** | +0.004 | **0.853** | null/negative |

Even restricted to **where the sugar sim predicts signal**, there is **no matched-condition
agreement**: the support-restricted correlation is a weak, non-significant positive (p=0.11), and
*within* the SEZ slab the sim's fine ML/AP pattern is **anti-correlated** with observed (ρ=−0.37,
p=0.85). This is the expected consequence of the sugar-vs-walking condition mismatch.

### 3c. DV-marginal profiles (sim vs observed)
Fraction of activity across 3 dorso-ventral layers (in this normalization **higher DV = more
ventral = toward SEZ**, per `fly_atlas`; so the top bin is the SEZ):

| DV layer (→ ventral/SEZ) | bin0 (dorsal) | bin1 (mid) | bin2 (ventral/SEZ) |
|---|---|---|---|
| **predicted (sugar sim)** | 0.002 | 0.024 | **0.974** |
| **observed (001869)** | 0.348 | 0.285 | 0.367 |

The sugar sim concentrates **97.4%** of predicted activity in the **ventral SEZ** (consistent with
the EXP-FLY07 anatomical validation), while observed whole-brain activity is **roughly uniform**
across DV. This clean dissociation — strong, correct ventral/SEZ prediction meeting a non-SEZ-
specific observed pattern — is exactly what a **condition mismatch** (feeding sim vs walking/visual
recording) predicts, and is **not** a failure of the (independently validated) registration.

## 4. The matched comparison that WOULD work — concrete spec

The infrastructure (registration `fly_atlas`, forward model `calcium_obs`, streaming `fly_nwb`,
comparison harness here) is **condition-agnostic and ready**. The only missing ingredient is the
**dataset**. A proper matched test needs:

1. **Dataset:** a **sugar/taste-evoked** (ideal) or **odor-evoked** **whole-brain pan-neuronal
   GCaMP** 2P recording with **explicit stimulus onset times** in the record, publicly streamable.
   - *Resource type that fits:* whole-brain stimulus-evoked fly imaging in the style of **Aimon
     et al. 2019 (PLoS Biol)** ("fast near-whole-brain imaging … during responses to stimuli")
     — odor/air-puff/sugar panels with logged stimulus timing. If/when such data is on DANDI (or
     another streamable store) with stimulus timestamps, it drops straight into this harness.
   - *Partial recovery path:* if the 001869 `VoltageRecording` channels can be **labeled** (from
     the authors / paper methods) to extract loom onset times, a **loom-matched** test becomes
     possible — paired with an LPLC2/LC4 looming-VPN drive (pre-committed, sensitivity-reported).
2. **Simulation:** drive the **matching sensory neurons** (sugar GRNs — already validated, reuse
   EXP-FLY02; or ORNs/PNs for odor — identifiable in the FlyWire annotation `super_class=sensory`
   + olfactory class), run the bounded Shiu LIF (`reproduce_sugar.py` pattern, `neu_exc=<ids>`).
3. **Observed:** stream the **stimulus-evoked epochs** (peri-stimulus window), compute per-voxel
   dF/F activity, register to the shared R2 grid (same `fly_atlas` primitives).
4. **Test:** regional Spearman ρ (predicted vs evoked observed) vs the **anatomy-scrambled null**,
   with bootstrap CI and orientation-flip sensitivity — **at fixed parameters, no fitting**.
   The question: *with a matched condition, does anatomy beat null?* Honest positive or negative.

## 5. Honest limitations & evidence level
- **No matched dataset is publicly available** — the headline result is a **documented gap**, not
  a biological measurement of reconstruction fidelity.
- The 001869 best-effort is an **UNMATCHED** comparison (sugar sim vs walking/visual-threat
  recording) on a **different individual** — a **replication of the negative**, not a matched test.
- **R2, not finer**; cross-individual axis alignment with a reported orientation-flip ambiguity;
  **no free parameters added** (the sugar drive and GCaMP6f params are fixed; the null is honest).
- The registration remains **independently validated** (EXP-FLY07 sugar→ventral SEZ); nothing here
  weakens that. The binding constraint is **condition matching + public data availability**.

## Reproduce
```bash
.venv/bin/python experiments/EXP-FLY08c/compare_condition_matched.py   # search-confirmed; streams 001869
# -> results/fly/exp_fly08c_condition_matched.json
# provenance: data-manifests/dandi_001869_loom_wholebrain.yaml
```
