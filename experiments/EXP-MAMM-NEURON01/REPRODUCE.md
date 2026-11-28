# EXP-MAMM-NEURON01 — M2 REPRODUCE-FIRST RECORD (Allen all-active single-neuron model)

**Date:** 2026-11-22 · **Agent role:** OBRI reproduction agent (Milestone-5 reproduction discipline).
**Gate:** REPRODUCE-FIRST / MODIFY (`PRIOR_ART.md`). This document is the **M2 reference** reproduction
record. **CPU-only. Per-cell download only (no bulk). No OBRI (M3) model built. No held-out run. No git
commit of external code/data (director commits the .md only).**

**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-22_ADVANCE_BIORECON.md` (P1; must not
displace P0). **Scope of this step:** reproduce the strongest published baseline (Allen all-active model)
locally as the frozen M2 reference *before* any OBRI model. **DO NOT COMMIT** (director commits .md only).

---

## 0. Headline

- **Toolchain + model-execution reproduction: FULL SUCCESS.** The official Allen all-active biophysical
  model for a verified V1 cell was downloaded and run through the **official AllenSDK biophysical
  pipeline** on NEURON, driven by the cell's **own recorded current-clamp stimuli**.
- **Quantitative behavioral fit vs the recorded cell: PARTIAL / not-yet-reconciled.** Qualitative spiking
  regime and near-threshold subthreshold Vm reproduced; suprathreshold spike-train details and absolute
  resting Vm diverge. Per **Milestone-5**, this is reported as a **partial reproduction** — the deviations
  were **not** reconciled against Allen's *published per-feature* fit-quality metric in this bounded pass,
  so **no claim of a clean quantitative reproduction is made.**
- **M2 reference: ESTABLISHED as a frozen, runnable pipeline** (versions pinned, model+stimulus cached
  with hashes, mod files compiled, driver + raw traces saved). **NOT YET frozen as the quantitative M2
  baseline** — one reconciliation step remains (see §6) before M3 is scored against it.

---

## 1. Toolchain status (CPU-only; gitignored venv under `external/`)

**Host:** Linux x86_64 (6.8.0-51-generic), system Python 3.12.3 only.

**Blocker found and solved (documented honestly):** AllenSDK 2.16.2 hard-pins `numpy<1.24` (→ numpy
1.23.5), `pandas==1.5.3`, `scipy<1.11`. numpy 1.23.5 has **no cp312 wheel**, so on the host's Python 3.12
pip builds it from source and fails (`pkgutil.ImpImporter` removed in 3.12). A no-pins/modern-numpy
install got the AllenSDK **biophysical runner to import**, but the download path then hit genuine numpy-2
API removals (`numpy.VisibleDeprecationWarning`). **AllenSDK 2.16.2 is fundamentally a Python ≤3.10 /
numpy<1.24 package.**

**Resolution (lightweight, no compilation):** used `uv` (already on host) to fetch a **standalone CPython
3.10.19** and build a venv, where AllenSDK installs cleanly with its exact pinned deps. NEURON ships a
prebuilt cp310 manylinux wheel. No GPU, no heavy build.

| Component | Version | Status |
|---|---|---|
| Python | 3.10.19 (uv standalone) | OK (venv `external/venv310`) |
| allensdk | 2.16.2 | OK (exact pins satisfied) |
| numpy / scipy / pandas | 1.23.5 / 1.10.1 / 1.5.3 | OK (AllenSDK's pinned versions) |
| NEURON | 9.0.2 (HEAD ba57833, 2026-08-10) | OK — imports, `nrnivmodl` compiles mod files (gcc 13.3) |
| setuptools | 80.10.2 (for `pkg_resources`) | OK |

**Reproducibility note (Milestone-5):** the original Allen all-active models (Gouwens 2018 / Nandi 2022)
were produced on **NEURON ~7.x (2018)**. This reproduction runs **NEURON 9.0.2** — a different major
version. Mod-file / integrator behavior can differ across NEURON majors; this is a documented caveat for
the quantitative deviations in §4.

Recreate the env (gitignored):
```
cd experiments/EXP-MAMM-NEURON01/external
uv venv --python 3.10 venv310
uv pip install --python venv310/bin/python allensdk neuron "setuptools<81"
```

---

## 2. Cell + model reproduced (verified-accessible route, per-cell only)

- **Specimen:** `483101699` — *Cux2-CreERT2;Ai14-198018.04.01.01*, mouse V1 (one of the 3 verified
  all-active cells in `DESIGN.md`/`PRIOR_ART.md`; Allen API filter `[m__biophys_all_active$gt0]` → 200,
  confirmed live this pass; 107 all-active cells total).
- **All-active NeuronalModel id:** `515175354` ("Biophysical - all active"), resolved via Allen Brain Map
  API `model::NeuronalModel`.
- **Downloaded per-cell package** (111 MB, streamed via `BiophysicalApi.cache_data`, `cache_stimulus=True`;
  NO bulk download) under gitignored `external/run_515175354/`:
  - `515175354_fit.json` — 42-entry genome (conductance densities), passive params, conditions
    (celsius 34 °C, v_init −90 mV, ena 53 / ek −107 mV), `junction_potential = −14.0 mV`.
    `sha256 d92df6d2c997418e369c6c65b7b4d35b268ed67c2cffad937094534b8c675d93`
  - morphology SWC (`..._514351601_m.swc`) + marker SWC
  - `manifest.json` (`sha256 95f275bb…5951c224`)
  - 16 mechanism mod files (NaV, NaTa, NaTs, Nap, Kv3_1, Kv2like, Kd, K_P, K_T, Im, Im_v2, Ih, SK,
    Ca_HVA, Ca_LVA, CaDynamics) — compiled with `nrnivmodl` → `special` + `libnrnmech.so`.
  - **Stimulus NWB `483101697.nwb`** (the cell's own recorded current-clamp sweeps + responses).
    `sha256 5a1af970…f189c861ee`
- **License:** Allen Institute Terms of Use (open, citation-required).

---

## 3. Reproduction run (faithful AllenSDK pipeline; bounded)

- **Pipeline used (official AllenSDK, not re-implemented):** `allensdk.model.biophysical.runner.load_description`
  → `create_utils` (→ `AllActiveUtils`) → `generate_morphology` → `load_cell_parameters`
  (sets genome conductances per section, `v_init`, `celsius`) → `setup_iclamp` (plays the recorded
  stimulus vector into a somatic `IClamp`) → NEURON `h.run()` → `get_recorded_data` (Allen's own junction-
  potential correction + resampling). Spike/subthreshold features extracted with Allen's own
  `allensdk.ephys.ephys_extractor.EphysSweepFeatureExtractor` for sim **and** recorded traces (fair,
  same extractor). Driver: `external/run_515175354/driver_run.py`; outputs `compare_results.json`,
  `traces.npz` (gitignored).
- **Stimulus class:** **Long Square** (1.0 s current step, 1.02→2.02 s), the standard Allen f–I protocol.
- **Bounded choices (documented):** 3 representative Long Square sweeps — **−70 pA** (subthreshold),
  **+110 pA** (strong subthreshold in this cell), **+250 pA** (suprathreshold) — of 28 available. Each
  sweep's NWB episode is 8.02 s at 200 kHz; the simulation was **truncated to step-end + 0.5 s**
  (tstop 2.52 s) because the omitted tail is post-step at-rest baseline and all reported features
  (spike count/rate/latency/ISI/adaptation, step steady-state Vm) lie **within** the step. Allen's exact
  dt (sim rate = 200 kHz, = stimulus rate; no sub-sampling) and all fit parameters were otherwise
  unchanged. ~108 s wall per sweep (full dendritic morphology, ~504k time steps), CPU-only.

---

## 4. Simulated vs recorded — matched and unmatched (with numbers)

| Sweep (Long Square) | Metric | Allen model (sim) | Recorded cell | Verdict |
|---|---|---|---|---|
| −70 pA (subthr.) | spikes | 0 | 0 | ✅ match (regime) |
| −70 pA | step steady-state Vm | −77.6 mV | −86.7 mV | ✗ ~9 mV offset |
| −70 pA | subthreshold trace RMSE (over step) | — | — | **9.5 mV** (poor) |
| +110 pA (strong subthr.) | spikes | 0 | 0 | ✅ match (regime) |
| +110 pA | step steady-state Vm | −56.1 mV | −54.7 mV | ✅ close |
| +110 pA | subthreshold trace RMSE (over step) | — | — | **2.25 mV** (good) |
| +250 pA (suprathr.) | spikes | **29** | **18** | ✗ model over-fires (~+60 %) |
| +250 pA | mean rate | 29 Hz | 18 Hz | ✗ |
| +250 pA | 1st-spike latency | 14.6 ms | 30.6 ms | ✗ model fires earlier |
| +250 pA | mean ISI | 34.6 ms | 54.9 ms | ✗ |
| +250 pA | adaptation ratio (ISI_last/ISI_first) | **0.54** (accelerates) | **2.36** (adapts) | ✗ **sign flipped** |
| +250 pA | mean spike peak | **+3.9 mV** | **+46 mV** | ✗ large amplitude gap |
| all | resting/baseline Vm | −67.8 mV (constant) | ≈ −78 mV | ✗ ~10 mV depolarized |

**What is adequately matched:** (a) the **rheobase bracket** — model non-spiking at −70/+110 pA and
spiking at +250 pA, consistent with the recorded cell (rheobase between 110–250 pA); (b) **near-threshold
subthreshold membrane potential** (+110 pA step RMSE **2.25 mV**).

**What is NOT matched:** suprathreshold spike-train quantities (count 29 vs 18, rate, latency, ISI),
**spike-frequency adaptation sign** (model *accelerates*, cell *adapts*), **spike peak amplitude**
(sim ≈ +4 mV flat across the train vs rec ≈ +46→+41 mV), and **absolute resting Vm** (~10 mV depolarized;
hyperpolarized-step RMSE 9.5 mV).

**Honest attribution of the deviations (not reframed as success):**
1. **Allen all-active models are *feature*-optimized** (multi-objective GA on spike-shape / f–I feature
   vectors), **not** trace-likelihood or absolute-Vm fits; fit quality is known to degrade at high drive
   and absolute resting Vm / adaptation are not primary objectives (Gouwens 2018; Nandi 2022). The +250 pA
   point is ~2.5× rheobase — exactly where divergence is expected.
2. **NEURON 9.0.2 ≠ the original ~NEURON 7.x (2018).** Integrator / mod-file behavior can shift spike
   amplitude and count across NEURON majors — a real reproduction caveat.
3. **Comparison-convention reconciliation is incomplete.** The ~10 mV baseline offset is partly the
   `junction_potential = −14 mV` applied to the model by `get_recorded_data` vs the as-stored recorded
   trace; and Allen's *reported* fit quality is defined at the **feature (z-score) level with their exact
   windows and the model's stored training errors**, which this bounded pass did **not** load or match.
   The spike-peak gap (≈40 mV) is **not** explained by junction potential and remains open.

**Milestone-5 conclusion:** the model **runs faithfully** and reproduces the **qualitative** response;
a **quantitative** match to Allen's **published per-feature** fit quality is **not established** here, so
reproduction is reported as **PARTIAL** and **not** claimed as successful at the metric level.

---

## 5. M2 reference status

**ESTABLISHED as a frozen, re-runnable pipeline:** pinned toolchain (§1), cached model + stimulus with
SHA256 (§2), compiled mechanisms, and a saved driver + raw traces (§3) all live under gitignored
`experiments/EXP-MAMM-NEURON01/external/` (added to `.gitignore`). Anyone can reproduce the exact run.

**NOT YET frozen as the quantitative M2 baseline:** before M3 (the OBRI leg) is scored against M2, the
feature-level fit-quality reconciliation in §6 must be done so the M2 numbers are the ones M3 is compared
to on identical held-out splits (S1 in `DESIGN.md` §5).

---

## 6. Next gate (unchanged order; one reconciliation added)

1. **(reproduction close-out, bounded) — DONE 2026-11-22, see `M2_CLOSEOUT.md`.** Reconciled the
   comparison to **Allen's reported fit quality** (z-score = |f−μ|/σ, "typically < 2 SD"; Nandi 2022
   PMC9793758) at the **feature level**, junction-corrected, in Allen's optimization regime (fit.json
   training sweep 51 = 190 pA; rheobase ≈ 150 pA — NOT the +250 pA ≈ 1.7× rheobase extrapolation used
   above). **Result: PARTIAL / does NOT match.** Junction correction was already applied (consistent raw
   frame) and does **not** close the ~10 mV baseline gap. Timing/adaptation/f–I features reproduce (z ≈
   0.4–1.9), but **voltage-amplitude features miss grossly**: resting Vm z = 33, spike-peak amplitude z =
   78 (model APs peak at −9 mV, not +31), threshold z = 24, width z = 9 — vs Allen's < 2 SD. Signature
   (timing intact, amplitude collapsed) → **NEURON 9.0.2 vs ~7.x mechanism/mod-file discrepancy**.
   **⇒ M2 NOT frozen as the quantitative baseline; needs a version-matched (NEURON 7.x) re-run.** Full
   numbers + source in `M2_CLOSEOUT.md`.
2. **Pre-register the 2 non-duplicative endpoints** (`PRIOR_ART.md` §3): the leakage-safe
   **leave-out-protocol-class × leave-out-cell generalization curve**, and **calibrated identifiability**
   (EXP-NI02/03/04 d′ machinery) — the *only* authorized claims.
3. **Independent design review** → **owner-gated** bounded held-out run. **No M3 build, no held-out run
   until pre-registration + review clear** (per the gate).

---

## 7. Provenance / honesty footer

Reproduction of **published** Allen work only (Gouwens 2018 Nat Commun 10.1038/s41467-017-02718-3; Nandi
2022 Cell Reports 10.1016/j.celrep.2022.111176; Gouwens 2019 Nat Neurosci 10.1038/s41593-019-0417-0).
**CPU-only; per-cell streaming (111 MB), no bulk download; external venv + model/data gitignored; no git
commit of external code/data** (director commits this .md only). **Boundaries held:** methodology/execution
reproduction ≠ biology claim; prediction ≠ reconstruction; mammalian ≠ human-brain. A **documented partial
reproduction with its deviations stated** is the honest outcome — no result reframed to look positive.
