# EXP-MAMM-NEURON01 — M2 VERSION-FIX / NEURON-version resolution

**Date:** 2026-11-23 · **Agent role:** OBRI reproduction agent (Milestone-5 discipline).
**Scope:** the ONE bounded close-out item flagged in `M2_CLOSEOUT.md` §5 — resolve or precisely
document the **NEURON-version discrepancy** hypothesised to cause the voltage-amplitude feature miss
(spike peaks not crossing 0 mV; per-feature z = 9–78 vs Allen's < 2 SD) while timing reproduces.
**CPU-only. Reused the existing gitignored venv/model/traces; added two version-matched NEURON builds
and one cross-cell control model, all gitignored. No M3 build, no held-out run. No git commit (director
commits the .md). External venvs/models/builds remain gitignored.**

This document **supersedes the NaV-version hypothesis in `M2_CLOSEOUT.md` §0/§4** with a decisive test.

---

## 0. Headline verdict

**Did a version-matched NEURON run achieve z < 2 on the voltage-amplitude features? → NO.**
**Is the discrepancy a NEURON-version (NaV ~7.x → 9.0.2) change? → NO — the hypothesis is FALSIFIED.**

The Allen all-active model `515175354` (cell `483101699`) produces **bit-identical** output under
**NEURON 7.8.2, 8.0.2, and 9.0.2** (spike peak **−9.402 mV**, baseline **−81.761 mV**, 7 spikes @190 pA,
0 spikes @150 pA — identical to 3 decimals; 7.8.2 differs from 9.0.2 only by sub-microsecond numerical
noise in width/ISI, e.g. 0.869 vs 0.868 ms). **NEURON 7.8.2 is the last 7.x release (2021)** —
contemporaneous with the Allen all-active model era — so the amplitude collapse is **present identically
in the 7.x lineage**. The ~40 mV spike-amplitude deficit and ~10 mV resting-Vm offset are **NOT a NEURON
major-version regression.**

**A cross-cell control settles the cause.** A *second* verified all-active cell
(`486239338` / model `496538888`), run through the **identical pipeline under NEURON 9.0.2**, **rests
correctly at −90 mV** (base→final −90.0 / −89.1) and produces an **overshooting spike (soma peak
+10.3 mV, crosses 0 mV)**. The pipeline is therefore **not systematically broken**: the anomaly
(no overshoot, +10 mV resting drift) is **specific to cell `483101699`'s published model artifact**.

**→ M2 is NOT frozen as a quantitative baseline on cell `483101699`, and the reason is now precise:
not a NEURON/NaV version blocker (falsified) and not a generic driver bug (controlled out), but an
outlier/poor-quality published model for this one cell. M3 must not be scored against this model's
quantitative baseline. M2 should be re-anchored on a better-behaved verified cell (candidate:
`486239338`) and/or aligned to Allen's exact AP-amplitude feature definition before any freeze.**

---

## 1. NEURON versions tried, install status, feasibility

| NEURON | Python | Wheel (cp, arch) | Install | Era |
|---|---|---|---|---|
| **9.0.2** (HEAD, 2026-08) | 3.10.19 | cp310 manylinux_2_27 x86_64 | OK (pre-existing `venv310`) | current |
| **8.0.2** (2021) | 3.10.19 | cp310 manylinux2014 x86_64 | OK (`venv_nrn80`) | first C++ major |
| **7.8.2** (2021) | 3.9 | cp39 manylinux2014 x86_64 | OK (`venv_nrn78`) | **last 7.x release** |

- Each venv: `uv venv` standalone CPython + `uv pip install allensdk==2.16.2 neuron==<v> "setuptools<81"`
  (AllenSDK's exact pinned deps: numpy 1.23.5 / scipy 1.10.1 / pandas 1.5.3). All installed cleanly.
- **7.x source build NOT required.** NEURON **7.8.2 ships a cp39 x86_64 wheel**, and AllenSDK 2.16.2
  runs on Python 3.9, so the last-7.x test was done with a prebuilt wheel (no toolchain/compilation
  path needed). NEURON 7.4/7.5 (the exact 2018 fit-era versions) have **no cp3x wheel and no PyPI
  sdist**; a source build of those was **not attempted** and is **unnecessary** — see §2: 7.8.2 already
  brackets the 7.x lineage to the model era and is bit-identical to 8.0/9.0, so any residual 7.4→7.8.2
  change would have to **exactly cancel** to zero across two further majors, which is implausible.
- Mechanisms were **recompiled with each NEURON's own `nrnivmodl`** (gcc 13.3) into separate build dirs
  (`run_515175354/nrn80_build`, `nrn78_build`); runs used per-version symlinked run dirs
  (`nrn80_run`, `nrn78_run`) so the correct `x86_64/libnrnmech.so` loads.

---

## 2. Per-feature results under each NEURON version (cell 483101699, model 515175354)

Model features from the **same driver** (`external/run_515175354/model_sim_rheo.py`), true-Vm
(junction-corrected) frame, at the fit.json training sweep **51 = 190 pA** and rheobase sweep
**49 = 150 pA**. Experimental μ/σ and z-scores as in `M2_CLOSEOUT.md` §3 (unchanged — see below).

### Sim features are version-invariant

| Feature (sweep 51, 190 pA) | NEURON 7.8.2 | NEURON 8.0.2 | NEURON 9.0.2 |
|---|---|---|---|
| baseline/resting Vm (mV) | −81.761 | −81.761 | −81.761 |
| spike-peak amplitude (mV) | **−9.402** | **−9.402** | **−9.402** |
| spike threshold (mV) | −58.824 | −58.824 | −58.824 |
| n spikes | 7 | 7 | 7 |
| first-spike latency (ms) | 35.51 | 35.51 | 35.51 |
| f–I rate (Hz) | 7.0 | 7.0 | 7.0 |
| spike width (ms) | 0.868 | 0.869 | 0.869 |
| mean ISI (ms) | 153.094 | 153.109 | 153.109 |
| adaptation ratio | 1.2754 | 1.2751 | 1.2751 |
| n spikes @150 pA | 0 | 0 | 0 |

`diff` of the sim-feature blocks: **9.0.2 ≡ 8.0.2 exactly**; **9.0.2 vs 7.8.2** differs only in
width (0.869→0.868 ms, 0.1%) and ISI (153.109→153.094 ms, 0.01%) — floating-point/codegen noise,
**not** the 40 mV amplitude gap.

### z-scores (identical under all versions; vs Allen "typically < 2 SD")

| Feature | Model (all NEURON v) | Exp μ ± σ | **z** | vs < 2 SD |
|---|---|---|---|---|
| resting/baseline Vm | −81.76 | −92.04 ± 0.31 | **33.2** | ✗ gross |
| spike-peak amplitude | −9.40 | +32.39 ± 0.54 | **77.7** | ✗ gross |
| spike threshold | −58.82 | −49.01 ± 0.42 | **23.6** | ✗ gross |
| spike width | 0.869 | 0.763 ± 0.012 | **8.9** | ✗ |
| first-spike latency | 35.5 | 129.8 ± 20.6 | 4.6 | ~ |
| f–I rate | 7.0 | 4.5 ± 1.29 | 1.9 | ✓ |
| mean ISI | 153.1 | 215.9 ± 43.7 | 1.4 | ✓ |
| adaptation ratio | 1.275 | 1.179 ± 0.23 | 0.4 | ✓ |

**Best amplitude-feature z achieved across all three NEURON versions: unchanged (resting z = 33,
peak z = 78, threshold z = 24).** No version achieves z < 2 on any voltage-amplitude feature.

---

## 3. NaV / mechanism audit — mechanism is healthy; cell-1 artifact is the outlier

The NaV hypothesis (`M2_CLOSEOUT.md` §4) was that a NaV current-magnitude change between NEURON
versions collapses the AP. Three independent checks refute it:

1. **Cross-version bit-identity (§2).** The *same* `NaV.mod` (Carter et al. 2012 12-state Markov,
   `SOLVE activation METHOD sparse`), compiled by three different NEURON `nrnivmodl` toolchains across
   two major-version boundaries (7→8 C++ migration, 8→9), yields the same current and the same −9.4 mV
   peak. There is no version-dependent NaV magnitude change in the 7.8.2–9.0.2 range.

2. **Soma/AIS probe (cell 1, 9.0.2).** Somatic AP peaks at −9.4 mV and the **AIS (axon[0]) peaks even
   lower, −24.6 mV** — i.e. the spike-initiation zone is *less* excitable than the soma, abnormal for a
   healthy all-active model. `min ina_soma = −0.71 mA/cm²`, self-consistent with `g·(v−ena)` at the
   collapsed peak. Testing `axon_type = stub` vs `truncated` did **not** recover overshoot
   (stub: soma −16.4 / AIS −22.7, fewer spikes; truncated: soma −9.4 / AIS −24.6) — so the axon
   replacement convention is not the fix either. Passive genome params (e_pas −73…−83, g_pas, cm 2.16–9.6,
   Ra) are confirmed applied by Allen's own `load_cell_parameters`; dt = 0.005 ms (200 kHz, = stimulus
   rate), so numerical under-resolution is excluded.

3. **Cross-cell control (decisive).** A second verified all-active cell `486239338` (model `496538888`,
   training sweep 39 = 150 pA), run through the **identical driver + the same NaV.mod + NEURON 9.0.2**:

   | | cell 483101699 (515175354) | cell 486239338 (496538888) |
   |---|---|---|
   | resting Vm (raw, v_init −90) | drifts to **−81.9** (✗ +8 mV) | holds **−90.0 → −89.1** (✓) |
   | somatic spike peak (raw) | **−9.4 mV** (no overshoot) | **+10.3 mV** (overshoots 0) |
   | recorded peak (raw) | +30.8 | +37.6 |

   The pipeline produces a **correct resting Vm and an overshooting AP** for cell 2. The NaV mechanism
   and the pipeline are therefore **sound**; cell 1's model is an **outlier** (anomalous resting drift,
   sub-zero spike peak). *(Note: cell 2's peak +10.3 still undershoots the recorded +37.6 by ~27 mV —
   a residual somatic-peak attenuation common to detailed all-active models and/or a sign that Allen's
   optimised "AP amplitude" feature is threshold-relative with HOF-best model selection, not absolute
   somatic peak. This is a metric-alignment item, separate from the version question.)*

---

## 4. M2 freeze / blocked verdict and what proceeds

- **NEURON-version resolution: COMPLETE.** Versions tried: 7.8.2, 8.0.2, 9.0.2 (all installed, all run).
  **Verdict: the NaV/NEURON-version hypothesis is FALSIFIED** — bit-identical amplitude collapse across
  the 7.x→9.0.2 lineage. This is **not** a reproducibility blocker of the "NEURON changed under us" kind,
  and **not** a toolchain blocker (no 7.x source build was needed).

- **M2 on cell 483101699: BLOCKED — NOT frozen.** Reason, now precise: the **published model artifact
  `515175354` is an outlier / poor-quality fit** (resting-Vm drift + non-overshooting somatic AP),
  reproducible under every NEURON version. z < 2 is not achievable on the voltage-amplitude features for
  this cell under faithful simulation. (Timing/adaptation/f–I features do reproduce, z = 0.4–1.9.)

- **Pipeline + toolchain reproduction: FROZEN / runnable** (unchanged) — and now **positively validated**
  by a second cell that rests correctly and overshoots.

- **Can M3 scoring proceed? NO — not against cell 483101699's model as the quantitative M2 baseline.**
  Recommended, in priority order (all still gated: pre-registration + review + owner approval, no held-out
  run yet):
  1. **Re-anchor M2 on a better-behaved verified cell** — `486239338` / `496538888` rests at −90 mV and
     overshoots; compute its full per-feature z-table (Core-2 μ/σ) and freeze M2 there if z < 2.
  2. **Align the comparison to Allen's exact feature definition** — AP amplitude as peak−threshold (eFEL)
     with Allen's extraction windows and the **Hall-of-Fame *best* model** (the downloaded `fit.json` may
     not be the HOF-best of the 40/cell), before declaring any cell's amplitude z.
  3. If no verified cell reaches z < 2 on absolute/relative spike amplitude via the somatic comparison,
     document that **the all-active somatic-AP amplitude is not reproducible to < 2 SD by this route** as
     the honest M2 ceiling, and score M3 only on the features that do reproduce (timing/f–I/adaptation),
     recorded explicitly in the pre-registration.

**Honesty footer.** Reproduction/verification of published Allen work only (Gouwens 2018; Nandi 2022).
CPU-only; reused gitignored venv/model/traces + two version-matched NEURON builds + one cross-cell
control download (per-cell streaming, no bulk); all external artifacts remain gitignored and uncommitted
(director commits this .md). No result reframed to look positive: the original NaV-version hypothesis was
**disproved by my own tests**, and M2 remains **open/blocked** on the originally chosen cell — now for a
documented and narrower reason (model-artifact quality, not NEURON version).

**Repro artifacts (gitignored):**
- `external/venv_nrn80` (NEURON 8.0.2, py3.10), `external/venv_nrn78` (NEURON 7.8.2, py3.9).
- `external/run_515175354/nrn80_build` + `nrn80_run/{compare_rheo.json,run_nrn80.log}` (8.0.2 result).
- `external/run_515175354/nrn78_build` + `nrn78_run/{compare_rheo.json,run_nrn78.log}` (7.8.2 result).
- `external/run_515175354/{nav_audit.py,nav_audit.log,axon_test.py}` (mechanism/axon/soma-AIS audit).
- `external/run_496538888/` (cross-cell control: model 496538888, cell 486239338) +
  `run_cell2.py,run_cell2.log`.
- fit.json: `junction_potential = −14.0`, training `sweeps:[51]` (cell 1) / `sweeps:[39]` (cell 2).
</content>
