# Measured chemical-synapse properties — Allen Synaptic Physiology (aisynphys)

**Document type:** Extracted measurement summary · **Track:** B (Cellular fidelity)  
**Supports:** G-N1.3 (chemical signaling), G-N1.4 (plasticity); EXP-N03/N06  
**Created:** 2026-11-06 · **Author:** OBRI (Project V) (extracted with Claude Opus 4.8)  
**Status:** real measured subset downloaded and extracted (not inferred).

## Source and provenance

- Dataset: **Allen Institute Synaptic Physiology (aisynphys)**
- DB file: `synphys_r2.1_small.sqlite` (size class **small**, schema 22, release 2.1)
- Bytes downloaded: **176,771,072** (~177 MB)
- Source URL: https://allen-synphys.s3-us-west-2.amazonaws.com/synphys_r2.1_small.sqlite
- SHA-256: `7372499fdd874f057565080d5769baaf2659ef39d9f3bc3c7147dd1e1c280a53`
- Local (gitignored): `data/raw/aisynphys/database/synphys_r2.1_small.sqlite`; per-connection JSON: `data/raw/aisynphys/measured_synapses.json`
- Provenance manifest: `data-manifests/aisynphys.yaml`
- Connections extracted: **14** (all **HUMAN**)

## Honesty / measured vs fitted

All rows below are **native human** cortical multipatch paired recordings (temporal cortex = MTG multipatch, plus frontal/parietal). The small DB also contains mouse V1 data (not extracted here).

- **PSP amplitude, rise time, decay tau, latency** are aisynphys **curve-FIT** parameters of the *averaged measured* PSP (`synapse` table, from `avg_response_fit`). They summarize real measured responses but are fit-derived, not raw peak reads.
- **Paired-pulse ratio (50 Hz)** and **STP initial/induction** are **MEASURED** amplitude ratios computed from recorded pulse trains (`dynamics` table). PPR<1 = depressing, >1 = facilitating.
- Decay-tau fits were filtered to <120 ms to drop a few fits pinned at the ~500 ms fit ceiling.

## Human connections (n=14)

| pair_id | region | type | pre → post (class/layer) | PSP amp (mV) | rise (ms) | decay τ (ms) | latency (ms) | PPR@50Hz | STP induction |
|---|---|---|---|---|---|---|---|---|---|
| 95182 | temporal cortex (MTG) | excitatory | ex L3 → ex L3 | 5.7402 | 6.5804 | 16.7789 | 2.2595 | 0.5959 | -0.642 |
| 96221 | temporal cortex (MTG) | excitatory | ex L3 → in L3 | 4.2362 | 2.6586 | 17.6338 | 1.1375 | 0.4717 | -0.9395 |
| 66806 | temporal cortex (MTG) | excitatory | ex L3 → in L3 | 3.7553 | 1.0677 | 5.5856 | 0.836 | 0.2843 | -0.9047 |
| 48367 | frontal cortex | excitatory | mixed L3 → ex L3 | 3.3244 | 2.8634 | 21.4854 | 0.9881 | 0.6443 | -0.6783 |
| 106982 | temporal cortex (MTG) | excitatory | ex L2 → in L2 | 3.3173 | 10.1043 | 118.1338 | 1.6064 | 0.6371 | -0.6897 |
| 81800 | temporal cortex (MTG) | excitatory | ex L2 → ex L2 | 3.1457 | 4.1488 | 19.5687 | 0.9015 | 0.77 | -0.4782 |
| 96048 | temporal cortex (MTG) | excitatory | ex L5 → None L5 | 2.8885 | 4.171 | 18.2023 | 2.1141 | 1.3764 | -0.4836 |
| 81674 | temporal cortex (MTG) | excitatory | ex L2 → None L2 | 2.4737 | 1.8675 | 18.1596 | 1.3856 | 0.7432 | -0.7246 |
| 95197 | temporal cortex (MTG) | excitatory | ex L3 → None L3 | 2.4604 | 5.8937 | 33.7178 | 2.2596 | 0.7237 | -0.2637 |
| 26355 | temporal cortex (MTG) | inhibitory | in L5 → ex L5 | -2.3557 | 4.4338 | 35.3984 | 0.8361 | 0.7072 | -0.6175 |
| 43331 | temporal cortex (MTG) | inhibitory | in L4 → in L4 | -1.6068 | 3.0236 | 21.0896 | 0.8393 | 0.5322 | -0.7885 |
| 86012 | temporal cortex (MTG) | inhibitory | in L2/3 → mixed L2/3 | -1.2154 | 11.2667 | 90.3493 | 4.111 | 0.5715 | -0.2583 |
| 86010 | temporal cortex (MTG) | inhibitory | in L2/3 → in L2/3 | -0.8263 | 7.8296 | 101.3579 | 3.7068 | 0.6134 | -0.3912 |
| 26353 | temporal cortex (MTG) | inhibitory | in L5 → ex L5 | -0.8096 | 4.5315 | 38.3239 | 1.0365 | 0.7563 | -0.6299 |

**Source:** Allen Institute Synaptic Physiology dataset (aisynphys), `synphys_r2.1_small.sqlite`. Cite per Allen Terms of Use.

## Train dynamics (for held-out validation)

Extracted to `data/raw/aisynphys/measured_dynamics.json` (20 human **TCx / temporal-cortex (MTG multipatch)** chemical synapses, `dynamics.qc_pass=1`, ordered by `n_source_events`; 17 depressing / 3 facilitating by `stp_induction_50hz`).

**What the DB actually contains — and what it does NOT:**

- **No raw per-pulse data.** In `synphys_r2.1_small.sqlite` the raw time-series tables (`pulse_response`, `pulse_response_strength`, `pulse_response_fit`, `stim_pulse`, `stim_spike`, `recording`, `test_pulse`) are **empty (0 rows)**. The "small" DB ships aggregate tables only. Measured per-pulse amplitude arrays (pulse 1..8 of a train, recovery pulses) **cannot be extracted here**; the full/medium DB would be required.
- **Only one stimulus condition exists: 50 Hz, 250 ms recovery.** `dynamics` exposes only `*_50hz` fields and its `stp_all_stimuli` column is empty (`"[]"`). `synapse_model.ml_stp_all_stimuli` holds exactly one key for every human synapse: `["ic", 50, 0.25]` (current-clamp, 50 Hz induction, 0.25 s recovery). **No 10/20/100 Hz data anywhere.**
- **The model's 12-element `pulse_amplitudes` array is degenerate** — all 12 entries identical (same mean, std, n=6000). It is a pooled quantal/resting-amplitude reference, **not** a decaying per-pulse train, and carries no per-pulse STP. STP is captured only by the scalar summaries `stp_initial` / `stp_induction` / `stp_recovery`.

**Fields extracted per synapse:**

- `measured_50hz`: **measured** amplitude ratios from recorded pulses (`dynamics` table) — `paired_pulse_ratio_50hz`, `stp_initial_50hz`, `stp_induction_50hz`, `stp_recovery_250ms`, `stp_recovery_single_250ms`, each with `_std` / `_n`.
- `model_release_params`: aisynphys stochastic-release-model **max-likelihood fits** (`synapse_model`) — `n_release_sites`, `base_release_probability`, `mini_amplitude`, `depression_amount`/`depression_tau`, `facilitation_amount`/`facilitation_tau`, `strength`, `quanta_per_spike`. These are **frequency-general**.
- `model_predicted_50hz`: model predictions (500 simulated trials) for the single stored `["ic",50,0.25]` stimulus.

**Held-out test feasibility:**

- A true **multi-frequency** within-synapse test (fit at freq A, predict freq B) is **NOT possible** with this small DB — only 50 Hz exists.
- **Possible (weaker):** (a) **induction → recovery** — fit depression/facilitation to the measured 50 Hz induction (`stp_initial`/`stp_induction`) and predict the measured 250 ms `stp_recovery_250ms`; both are measured. (b) **Mechanistic cross-check** — fit a model to the measured 50 Hz summaries and compare recovered parameters against the frequency-general aisynphys release-model params above.

**Source:** Allen Institute Synaptic Physiology dataset (aisynphys), `synphys_r2.1_small.sqlite`. Cite per Allen Terms of Use.

---

## Per-trial / per-pulse data (V-038) — MEDIUM DB downloaded 2026-11-07

**Key result: single-trial per-pulse amplitudes ARE present in the medium DB.** The earlier blocker — "raw single-trial per-pulse tables are empty" — applied only to the *small* DB. The **medium** tier populates them.

### Download

- DB file: `synphys_r2.1_medium.sqlite`, size class **medium**, schema 22, release 2.1
- Bytes downloaded: **11,125,997,568** (~10.36 GB) — byte-exact match to the S3 `Content-Length` recorded before committing; within the 100 GB budget. Full (~249 GB) was **not** downloaded.
- Source URL: https://allen-synphys.s3-us-west-2.amazonaws.com/synphys_r2.1_medium.sqlite
- SHA-256: `dbf19786f9e0d0d73c26351dc29d69ef8c10a2e67e32e19ac73034a5624d48c5`
- Local (gitignored): `data/raw/aisynphys/database/synphys_r2.1_medium.sqlite`
- Downloaded via aisynphys's own resume-capable downloader (`aisynphys.util.download`), cache pointed at `data/raw/aisynphys`.

### Raw-table row counts — small vs medium

| table | small | medium |
|---|---|---|
| `pulse_response` (per pulse, per sweep; raw trace BLOB) | 0 | **23,191,476** |
| `pulse_response_strength` (deconvolved per-pulse amplitude) | 0 | **22,997,863** |
| `pulse_response_fit` (fitted per-pulse amplitude) | 0 | **1,309,302** |
| `stim_pulse` (pulse index in train, timing) | 0 | **7,030,145** |
| `stim_spike` | 0 | 6,403,585 |
| `recording` / `sync_rec` | 0 | 874,521 / 236,192 |

`resampled_response` is absent from the medium DB (full tier only).

### What was extracted — `data/raw/aisynphys/pulse_responses.json` (gitignored, ~3.99 MB)

- SHA-256: `08c1ca2381fc31e5e33f05557f4d80f38b77199452b613abb8ac6e947a5770b3`
- **60 human connections, all TCx (temporal cortex / MTG multipatch)** — 43 excitatory / 17 inhibitory. All `organism = human`; `region` stamped on every connection. Selected from 382 qualifying human synapses (320 TCx) having ≥2 induction frequencies with ≥3 trials each.
- Per connection: `pair_id`, organism, region, `synapse_type`, pre/post `cell_class` + `layer`, `connection_type`.
- **Granularity: true SINGLE-TRIAL per-pulse — `amplitude[pulse][trial]`.** For each `(clamp_mode, induction_freq)` the file stores a list of trials; each trial is one sweep (`recording_id`) holding an ordered per-pulse amplitude array, plus a per-pulse `mean/std/n` aggregate.
  - **Primary amplitude: `dec_amp`** — deconvolved baseline-subtracted peak (`pulse_response_strength`), signed to physiological polarity. **~96%** of single-trial per-pulse entries populated.
  - **Secondary: `fit_amp`** — aisynphys per-event fitted PSP/PSC amplitude (`pulse_response_fit`), signed. Sparser (**~56%**; null where the event lacks a stored fit).
- **Units:** current clamp (`ic`) → **volts** (PSP); voltage clamp (`vc`) → **amperes** (PSC). 59/60 connections have `ic` data; all 60 have `vc`.
- **Induction frequencies present: 10, 20, 50, 100, 200 Hz** (plus sparse 25 Hz). Per-connection coverage: 10 Hz (59), 20 Hz (60), 50 Hz (60), 100 Hz (59), 200 Hz (53).
- **Pulses per train: 12** (8 induction, pulse_index 0–7, + 4 recovery, 8–11). 0-based.
- **Trials per condition: median ~10, range 3–64** (richest at 50 Hz, up to 64 sweeps).

### Feasibility — UPGRADED to single-trial

- A **prediction-accuracy-vs-trial-count sweep IS now possible**: subsample the single-trial arrays (n = 1, 2, 5, 10, … up to 64 at 50 Hz) and measure how within-synapse STP-model fit/predict accuracy degrades with fewer trials. The small DB gave only n≈5 summary stats; this gives the raw sweeps.
- A **within-synapse multi-frequency held-out test at single-trial resolution** is possible for essentially all 60 connections (≥2 induction frequencies each, mostly 5 frequencies).

**Honesty:** amplitudes are **measured** (deconvolved / fitted from recorded traces), not fabricated. The sign convention and the lower `fit_amp` coverage are recorded in the JSON's `schema` header. Provenance: `data-manifests/aisynphys.yaml` (`synphys_r2.1_medium`, `pulse_responses_json`).

**Source:** Allen Institute Synaptic Physiology dataset (aisynphys), `synphys_r2.1_medium.sqlite`. Cite per Allen Terms of Use.

---

## Expanded dataset (2026-11-07) — multi-frequency, human + mouse

**Artifact:** `data/raw/aisynphys/measured_synapses_expanded.json` (gitignored; ~9.0 MB, sha256 `29738dd7ef737ff5846ff6fd5e3bb8fb6f323e1aba6eaff12069f6910b02ddf4`). Extracted from the same `synphys_r2.1_small.sqlite` (177 MB, already present — nothing re-downloaded).

### DB size tiers (from `download_urls.json`, verified via S3 HTTP HEAD)

| tier | bytes | ~size | contents vs small | action |
|---|---|---|---|---|
| **small** | 176,771,072 | 0.16 GB | aggregate tables only; raw-trace tables empty | **present (used)** |
| **medium** | 11,125,997,568 | **10.36 GB** | adds single-trial `pulse_response` rows | **NOT downloaded** (not needed for the goal) |
| **full** | 267,676,073,984 | **249 GB** | adds raw NWB timeseries | **NOT downloaded** (over budget / blocker) |

### Key correction to the earlier "only 50 Hz" claim

The section above (dated 2026-11-06) concluded "only one stimulus condition exists: 50 Hz" and that `dynamics.stp_all_stimuli` is empty. **That was wrong** — it generalized from the *model* table (`synapse_model.ml_stp_all_stimuli`, which does store only one 50 Hz key) and from the ~20 human connections first extracted (202 of 487 human `dynamics` rows *do* have an empty `stp_all_stimuli`). In fact the **measured** `dynamics.stp_all_stimuli` column holds **multiple induction frequencies** for a large subset of connections.

### What the small DB actually contains

- **Connections extracted: 3,297 chemical synapses** — **487 human** (376 ex / 111 in; temporal/frontal/parietal cortex, MTG) + **2,810 mouse** (1,106 ex / 1,704 in; mostly primary visual cortex). All `synapse`-table chemical synapses are included, each marked measured vs model-fit.
- **Measured multi-frequency STP IS present.** Induction frequencies with real (non-NaN) measured STP across the dataset: **10 Hz (720 conns), 20 Hz (1,125), 50 Hz (1,851), 100 Hz (472)**, plus sparse 25 Hz (6) and 200 Hz (36). Only current-clamp (`ic`) exists. Per frequency the DB gives measured `stp_initial`, `stp_induction` (8-pulse train), and `stp_recovery` keyed by recovery delay (0.125–4 s), each as {mean, std, n}.
- **Connections usable for a within-synapse multi-frequency held-out test (≥2 freqs with measured `stp_induction`): 1,083** — **174 human + 909 mouse**. (A stricter count allowing any recovery-delay variant gives ~187 human.)
- **Model-fit params** (`synapse_model`, ml_*): n_release_sites, base_release_probability, mini_amplitude(+cv), depression/facilitation amount+tau, strength, quanta_per_spike — frequency-general stochastic-release-model ML fits. Exported as `model_fit` and clearly separated from `measured`.
- **Raw per-pulse data: still NOT present.** `pulse_response` / `stim_pulse` / `recording` / `baseline` tables are empty (0 rows). The `pulse_amplitudes` array inside `stp_all_stimuli` is degenerate (constant across the 12 pulse positions) and is **not** exported. True single-trial per-pulse amplitudes require **medium (10.36 GB)** or **full (249 GB)**.

### Held-out test feasibility — UPGRADED

- **A multi-frequency within-synapse held-out test IS now possible** using the small DB alone: for the 1,083 multi-frequency connections, fit an STP/release model to the measured `stp_induction`/`stp_initial` at one frequency (e.g. 50 Hz) and predict the measured value at another (10/20/100 Hz). No download required.
- **Limitation:** the prediction target is the *summary* STP ratio per frequency, not single-trial per-pulse traces. A per-pulse-resolved version would require the medium tier (single-trial `pulse_response`, 10.36 GB) — available within budget but not needed for the fit-one-freq/predict-another test, so it was not downloaded.

**Source:** Allen Institute Synaptic Physiology dataset (aisynphys), `synphys_r2.1_small.sqlite`. Cite per Allen Terms of Use.
