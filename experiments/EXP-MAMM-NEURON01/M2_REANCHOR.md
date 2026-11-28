# EXP-MAMM-NEURON01 — M2 RE-ANCHOR on the sound cell (Allen's exact eFEL feature metric)

**Date:** 2026-11-23 · **Agent role:** OBRI reproduction agent (Milestone-5 discipline).
**Scope:** the ONE bounded item recommended by `M2_VERSIONFIX.md` §4.1–4.2 — re-anchor the quantitative
M2 baseline on the *verified sound* cell **486239338** (model **496538888**), scored with **Allen's exact
eFEL feature definitions** (in particular **AP_amplitude = peak − threshold**, *not* absolute peak) and
per-feature **z = |f_model − μ_rec| / σ_rec** against Allen's reported "typically < 2 SD" bar
(Nandi 2022, *Cell Reports* 39(13):111176). **CPU-only. Reused the gitignored venv310 (AllenSDK 2.16.2 +
NEURON 9.0.2 + compiled mechanisms) + the cell-2 model/NWB from `M2_VERSIONFIX.md`. No M3 build, no
held-out run. No git commit (director commits the .md). External venv/model/traces stay gitignored.**

This document closes the M2 re-anchor; it does **not** supersede `M2_VERSIONFIX.md` (which falsified the
NEURON-version hypothesis and established cell 486239338 as sound) — it builds directly on it.

---

## 0. Headline verdict

**Does the SOUND cell reach Allen's < 2 SD bar on the voltage-amplitude features with the correct feature
definition (AP_amplitude = peak − threshold)? → NO — but the correct definition changes the picture
decisively, and the failure mode is now a narrow, documented *somatic-amplitude/shape ceiling*, not a
broken reproduction.**

- Using **AP_amplitude = peak − threshold** (eFEL `AP_amplitude`) instead of absolute peak **cuts the
  AP-amplitude z from ≈ 11–16 down to ≈ 3.0–4.3** — a 4–5× reduction. The task's hypothesis ("even if
  absolute peak undershoots, peak − threshold may match") is **directionally confirmed**: the model's low
  absolute peak (+8.6 mV vs recorded +22.2) is largely compensated by its lower threshold
  (−60.9 vs −51.9 mV), so the *amplitude* residual is only ≈ 4.7 mV. **But ≈ 4.7 mV ≈ 3–4.3 σ, so it does
  not clear < 2 SD.**
- **Resting Vm (z ≈ 8), threshold (z ≈ 5–14), spike width (z ≈ 54), and absolute peak (z ≈ 11–16) all
  miss** — though dramatically less than cell 1 (which had resting z = 33, absolute-peak z = 78 and did
  not even overshoot 0 mV). Cell 2 **rests near −89 mV and overshoots 0 mV**; it is a genuinely better fit.
- **What clears < 2 SD:** **spike timing** — `time_to_first_spike` z ≈ 0.9. **f–I / Spikecount is
  borderline** — z ≈ 1.7 at higher drive, ≈ 2.0–2.4 near rheobase (model systematically under-fires by
  ~40%). **Adaptation** ordinal direction agrees (model under-adapts) but σ is not estimable (n = 1 repeat).

**→ M2 FROZEN WITH A DOCUMENTED SOMATIC-AMPLITUDE/SHAPE CEILING** on cell 486239338 / model 496538888 /
NEURON 9.0.2 / eFEL 5.7.10. **M3 scoring MAY proceed, scoped to the feature class that reproduces to
< 2 SD: spike TIMING** (and, with the stated borderline caveat, f–I ordinal structure) — **NOT** absolute
or relative spike amplitude, **NOT** threshold, **NOT** width, **NOT** resting Vm to < 2 SD. This is the
honest "freeze-with-documented-amplitude-ceiling" outcome the pre-registration must record.

---

## 1. Pins (what is frozen)

| Item | Value |
|---|---|
| Cell (specimen) | **486239338** (Cux2-CreERT2;Ai14, V1 L2/3 spiny; de novo "sound" control, `M2_VERSIONFIX.md` §3) |
| All-active model | **496538888** (Allen served biophysical_perisomatic/all_active model for this cell) |
| NWB / stimulus | `486239336.nwb` (Core-1/Core-2 long-square set), junction potential **−14.0 mV** (fit.json) |
| Training sweep | fit.json `fitting[0].sweeps = [39]` = **150 pA** long-square (near-rheobase) |
| NEURON | **9.0.2** (version-invariance established in `M2_VERSIONFIX.md` §2: bit-identical 7.8.2/8.0.2/9.0.2) |
| AllenSDK / eFEL | **2.16.2 / 5.7.10** (eFEL `offset` warning non-fatal) |
| Feature frame | **true Vm** (junction-corrected): recorded `v_raw − 14`; model `v_raw` (model runs in true-Vm frame) |
| z definition | **z = \|f_model − μ_rec\| / σ_rec**, Nandi 2022; μ = recorded feature at 150 pA, σ = Core-2 repeat SD |
| σ source | **110 pA repeat group {37,47,48,49,50}** (n = 5 Core-2 repeats) — the only amplitude with repeats |
| eFEL feature defs | `voltage_base`(resting), **`AP_amplitude`=peak−threshold**, `AP_begin_voltage`(threshold), `AP_width`, `peak_voltage`(abs peak), `Spikecount`(f–I), `time_to_first_spike`(latency), `adaptation_index2` |

---

## 2. The cell-2 z-table (Allen eFEL features, true-Vm, 150 pA training sweep)

Model features from `reanchor_m2.py` (NEURON 9.0.2, somatic `v`, resampled to the stimulus grid, eFEL on
the junction-corrected trace); recorded μ from sweep 39 (150 pA); **σ from the 110 pA Core-2 repeats**
(n = 5). AP-shape features reported as **mean over the spike train** (standard eFEL `AP_amplitude`); the
first-spike variant is in §3.

| eFEL feature | Model | Rec μ (150 pA) | σ (Core-2) | **z** | vs Allen < 2 SD |
|---|---|---|---|---|---|
| `voltage_base` (resting Vm) | −88.72 | −92.23 | 0.43 | **8.15** | ✗ (cf. cell-1 z = 33) |
| **`AP_amplitude` (peak − threshold)** | **69.45** | **74.17** | **1.11** | **4.26** | ✗ near (cf. abs-peak z ≈ 16) |
| `AP_begin_voltage` (threshold) | −60.86 | −51.93 | 0.65 | **13.74** | ✗ |
| `AP_width` | 0.486 | 0.977 | 0.009 | **53.8** | ✗ gross |
| `peak_voltage` (absolute peak) | +8.58 | +22.24 | 0.86 | **15.81** | ✗ (cell-1 z = 78; cell-2 *does* overshoot 0) |
| `Spikecount` (f–I @150 pA) | 7 | 13 | 2.95 | **2.03** | ~ borderline |
| `time_to_first_spike` (latency) | 29.0 | 54.2 | 28.4 | **0.89** | ✓ |
| `adaptation_index2` | 0.010 | 0.042 | n = 1 | — | model under-adapts (σ not estimable) |

**Key test (as specified):** model **AP_amplitude (peak − threshold) = 69.45 mV** vs recorded
**74.17 mV** → residual **4.7 mV ≈ 4.3 σ → MISSES z < 2.** The absolute-peak comparison misses far worse
(z ≈ 15.8). So the correct feature definition is *necessary* and *greatly* improves the amplitude z, but is
**not sufficient** to clear Allen's bar on this somatic all-active model.

---

## 3. Robustness checks (first-spike variant, f–I across amplitudes)

**First-spike AP-shape features** (what the prior-pass context numbers — resting −92.2, AP_amplitude ≈ 75.9,
threshold −52.8, peak +23.0, 13 spikes — correspond to), with σ from the first-spike repeat SD:

| First-spike feature | Model | Rec μ | σ | z |
|---|---|---|---|---|
| `AP_amplitude_first` (peak − threshold) | 68.53 | 75.56 | 2.35 | **3.00** |
| `AP_begin_voltage_first` (threshold) | −59.82 | −52.59 | 1.45 | 4.98 |
| `peak_voltage_first` (absolute peak) | +8.71 | +22.97 | 1.28 | 11.11 |

First-spike AP_amplitude (peak − threshold) reaches **z = 3.0** (its σ is wider), the *best case* for the
amplitude feature — still > 2. **Verdict is robust to mean-over-train vs first-spike: AP_amplitude=peak−
threshold misses z < 2 either way (z = 3.0–4.3).**

**f–I curve (Spikecount, z vs 110 pA repeat σ = 2.95):** the model **systematically under-fires** at every
amplitude (roughly parallel, shifted):

| pA | 110 | 130 | 150 | 170 | 190 | 210 | 230 |
|---|---|---|---|---|---|---|---|
| recorded μ | 3.8 | 11 | 13 | 16 | 18 | 19 | 21 |
| model | 0 | 4 | 7 | 9 | 12 | 14 | 16 |
| z | — | 2.37 | 2.03 | 2.37 | 2.03 | 1.70 | 1.70 |

f–I clears < 2 SD only at the highest drives (210/230 pA, z = 1.70) and is **borderline-to-miss near
rheobase** (z = 2.0–2.4). The near-rheobase σ (2.95) is itself inflated by rheobase spike-count
variability, so these z's are **generous** to the model; the under-firing is real. Spike **timing order**
(latency monotone-decreasing with drive) matches; `time_to_first_spike` is the single feature clearly
within z < 2 (and even its σ, 28.4 ms, is inflated by near-rheobase latency jitter).

---

## 4. Interpretation — the all-active somatic-amplitude/shape ceiling

The sound cell confirms the diagnosis split in `M2_VERSIONFIX.md`:

1. **Not a version blocker, not a pipeline bug** (settled in `M2_VERSIONFIX.md`): cell 2 rests at −89 mV
   and its AP overshoots 0 mV; the pipeline is sound.
2. **With the correct feature definition** (peak − threshold) the AP-amplitude discrepancy collapses from a
   gross ≈ 16 σ (absolute peak) to a moderate ≈ 3–4.3 σ. The remaining residual is a **~4.7 mV somatic AP
   amplitude attenuation** plus a **hyperpolarized threshold (~9 mV)**, a **narrow spike (~0.5 vs ~1.0 ms,
   z ≈ 54)**, a **~3.5 mV depolarized resting Vm (z ≈ 8)**, and a **~40% f–I under-firing**.
3. This residual pattern — **somatic AP peak/width attenuation with preserved timing** — is the classic
   signature of a **detailed all-active model whose multi-objective fit (multiple protocols, soma + AIS +
   dendrite features, Hall-of-Fame selection) does not minimize the *single-location somatic* z we score
   here**. Allen's "< 2 SD" is reported **across the full training objective** (many features × protocols),
   not guaranteed for an arbitrary single somatic feature on an externally re-run served model. We do **not**
   have the per-cell BluePyOpt Hall-of-Fame checkpoint (the served artifact is one selected model), so we
   cannot select the HOF member that best matches somatic amplitude; this is a stated limitation, not a
   result we can improve within scope.

**Milestone-5 honesty:** we therefore do **not** claim M2 "reproduced" on amplitude/shape/resting. We claim
only what the data support: **timing reproduces to < 2 SD; f–I ordinal structure reproduces borderline;
amplitude/shape/resting do not reach < 2 SD even on the sound cell with the correct feature definition.**

---

## 5. Milestone-5 verdict — M2 freeze and M3 scope

- **M2 status: FROZEN WITH A DOCUMENTED SOMATIC-AMPLITUDE/SHAPE CEILING.** Pinned at cell **486239338** /
  model **496538888** / NEURON **9.0.2** / AllenSDK **2.16.2** / eFEL **5.7.10** / true-Vm frame /
  z-definition and σ-source as in §1, with the z-table in §2–3 as the frozen reference numbers.
- **Features M2 is frozen as a quantitative baseline *on*** (z < 2, scorable by M3):
  **spike timing — `time_to_first_spike`** (z ≈ 0.9). **f–I / `Spikecount` ordinal structure** admitted
  **with an explicit borderline caveat** (z ≈ 1.7 high-drive, 2.0–2.4 near rheobase; model under-fires).
- **Features under the documented CEILING (M3 must NOT score to < 2 SD):** `AP_amplitude` (peak−threshold,
  z ≈ 3–4.3), `AP_begin_voltage`/threshold (z ≈ 5–14), `AP_width` (z ≈ 54), `peak_voltage`/absolute peak
  (z ≈ 11–16), `voltage_base`/resting Vm (z ≈ 8).
- **Can M3 scoring proceed? YES — scoped.** M3 (the OBRI leg) may be scored **only against the timing
  (and caveated f–I) feature class** on identical held-out splits (DESIGN.md S1). Absolute/relative spike
  amplitude, threshold, width and resting-Vm-to-<2-SD are **out of scope for M3 scoring** and must be
  recorded as such in the pre-registration. **(Unchanged upstream gate: pre-registration + independent
  design review + owner approval before any M3 build / held-out run — none performed here.)**
- **A third cell is NOT required.** Cell 2 is not anomalous (it is the sound control); its ceiling is the
  honest property of the somatic all-active re-run, reproducible and now quantified. Chasing a third cell
  would only re-confirm the same ceiling; the scoped freeze is the correct stopping point.

---

## 6. Provenance / honesty footer

Reproduction/verification of **published** Allen work only (Gouwens 2018 Nat Commun
10.1038/s41467-017-02718-3; Nandi 2022 Cell Reports 10.1016/j.celrep.2022.111176). **CPU-only; reused the
gitignored venv310 + cell-2 model/NWB; deterministic re-run of the cell-2 feature extraction only; no bulk
download.** All external venv/model/traces remain **gitignored and uncommitted** (director commits this .md
only). No M3 build, no held-out run. **No result reframed to look positive:** the correct feature
definition (peak − threshold) genuinely and substantially improves the AP-amplitude z, *and* it still does
not reach Allen's < 2 SD bar on the sound cell — so M2 is frozen on the features that do reproduce
(timing), with the amplitude/shape/resting ceiling documented, exactly as the Milestone-5 discipline
requires.

**Repro artifacts (gitignored):**
- `external/run_496538888/reanchor_m2.py` — model + recorded eFEL feature driver (true-Vm, Allen defs).
- `external/run_496538888/reanchor_raw.json` — per-amplitude recorded (repeats) + model feature dump.
- `external/run_496538888/ztable.py` — z-table / σ computation from `reanchor_raw.json`.
- `external/venv310/` — AllenSDK 2.16.2 + NEURON 9.0.2 + eFEL 5.7.10; compiled mechs in `x86_64/`.
- fit.json: `junction_potential = −14.0`, training `sweeps:[39]` (150 pA); σ from 110 pA repeats {37,47,48,49,50}.
