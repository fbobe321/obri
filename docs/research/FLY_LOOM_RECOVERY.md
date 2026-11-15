# EXP-FLY08d — Loom-onset recovery from the 001869 photodiode, and the loom-matched test

**Date:** 2026-11-13 · **PRD:** v2.0 (PRIMARY objective) · **Milestone:** M2/M3 ·
**Evidence:** onsets = `recovered stimulus timing` (strong); matched test = **not licensed** — an
**honest null** at whole-brain R2 / ~1.88 Hz. Negatives preserved. Streamed only; nothing downloaded.

> **Why this experiment exists.** EXP-FLY08c concluded that OBRI's fly structure→function
> validation is blocked *only* by the absence of a **condition-matched** recording, and that the
> strongest candidate — **DANDI 001869** (Clandinin Lab, whole-brain pan-neuronal GCaMP6f under
> **visual threat / loom**, same rig as 000727) — could not be used because its public NWB carries
> **no labeled loom-onset timing**. That conclusion assumed the raw `VoltageRecording_0` channels
> were **unlabeled**. This experiment re-opens that gap: the channels are in fact **labeled**, loom
> onsets **are** recoverable, and a loom-matched test is attempted — with a strict non-circular
> validation gate that it must pass first.

## 1. The channels are labeled — loom onsets ARE recoverable (overturns the EXP-FLY08c assumption)

Session `sub-fly-226_ses-20240403-0.nwb` (asset `9a58bf7a…`) carries
`acquisition/VoltageRecording_0` = **(18,000,000 × 4) float64 @ 10 kHz, 1800 s**. Its HDF5
attributes — not read by EXP-FLY08c — label it:

- `description` = **"Voltage recordings (photodiode)"**
- `comments` = **"Columns: ['Time(ms)', ' Input 4', ' Input 6', ' Input 7']"**

Streaming the full decimated (100 Hz) trace resolves the channel roles:

| col | channel | behaviour | role |
|---|---|---|---|
| 0 | Time(ms) | 0 … 1,799,999.9 ms, dt 0.1 ms | sample clock (fs = 10 kHz) |
| 1 | In4 | full 0–3.3 V swing **every** 10 ms window; decimated mean flat (49 % duty) | always-on **sync clock** — no stimulus info |
| 2 | In6 | low-amplitude, same ~7.5 s rhythm as In7 but one long gap | incomplete correlate |
| 3 | **In7** | flat **~0.002 V** baseline, sharp discrete rises to **~0.24 V**, ~1 s/event | **stimulus photodiode** |

**Onset detection (In7).** Threshold at `baseline + 0.3·(p99−baseline)`, group crossings within 2 s
into one event, onset = first crossing. Result:

- **198 discrete onsets**, first at **302.1 s** (≈ 302 s of pre-stimulus baseline), last ≈ 1795 s.
- **Highly regular:** inter-event interval **median 7.58 s**, range **[6.44, 8.62] s**, **CV = 0.080**.
- **Highly stereotyped:** per-event waveform correlation to the population mean **median 0.907**.
- Raw 10 kHz confirms each event: sharp rise at e.g. 302.0908 s, 309.4007 s (a clean discrete marker,
  not the In4 clock, which swings continuously regardless).

This is a **periodic visual-stimulus train** — exactly the shape of a repeated looming paradigm. So,
contrary to EXP-FLY08c / the earlier manifest, **stimulus timing is recoverable** from the public NWB.

**Clock alignment.** The functional series is **T = 3384** volumes; the simultaneous VR spans exactly
**1800 s** (both `starting_time = 0`). **3384 / 1800 = 1.88 Hz** is therefore the *effective* volume
rate (the stored `imaging_rate = 1.0` Hz is a placeholder; 1.88 Hz also matches the 000727 rig).
Onset(s) → volume via this rate — **derived from the volume count, never fit to the calcium.**

## 2. Non-circular validation gate (the onsets must earn the matched test)

**Anti-circularity design.** Onsets are defined **only** from the photodiode — a *physical* record of
the display, independent of the brain — so "find" never touches the calcium (honoring *"don't use the
same calcium to both find and test"*). The validation then asks two **disjoint** questions:

- **Structural (photodiode only):** are the events discrete, regular, stereotyped? → **PASS**
  (CV 0.080, stereotypy 0.907, n = 198).
- **Independent biological anchor (calcium, connectome-FREE):** does a **reproducible stimulus-locked
  response exist at all**? This must hold *before* we ask the connectome to predict *where* it is.
  Three converging, alignment-faithful tests — none of which use the connectome, the registration, or
  the VPN prediction, so none leak the held-out regional pattern the matched test would check:

| independent anchor (no connectome) | statistic | null | verdict |
|---|---|---|---|
| whole-brain **global** peri-onset dF/F transient | amp **0.0126** | time-shuffle mean 0.0119, **p = 0.47** | no transient |
| per-voxel **split-half reliability** of the evoked map (11,858 vox) | Spearman **r = −0.002** | shuffle p95 = 0.010, **p = 0.35** | no reproducible map |
| **held-out** responsive-voxel test (top 2 % on half A) | half-A evoked **3.30** → **held-out half-B 0.00** | all-voxel half-B = 0.00 | selection = noise |
| **alignment lag-scan** (±6 vol) | all amps **0.009–0.026** | shuffle p95 = 0.029 | no offset rescues it |

Per-voxel `|mean|/SEM` across the 198 onsets has **p99 ≈ 2.6** over 11,858 voxels — i.e. **no voxel**
carries a reliable evoked response above chance. The lag-scan's only supra-null peaks sit ~5 s from
onset (≈ ⅔ of the 7.58 s ISI) — **periodicity aliasing**, not an onset-locked response; the
physiologically expected 0…+2 s window is at/below null.

**Verdict: onsets recovered + structurally valid, but the independent calcium anchor FAILS.**
`onsets_valid = False`.

## 3. The loom-matched test — NOT run (and why that is the correct call)

The matched test was fully built and is ready: the **pre-committed** loom-VPN drive (`vpn_ids.py`:
**LPLC2 + LC4 + LC6**, 377 neurons present in the Shiu 630 model, fixed *before* any comparison;
simulated by `drive_vpn.py` → `loomVPN_bounded_n2.parquet`, 1,638 neurons fired) → **fixed GCaMP6f
forward model** (`calcium_obs`, no fitting) → **fly_atlas R2 grid** → predicted peri-loom regional
pattern, to be compared to the observed peri-loom pattern by Spearman ρ vs an anatomy-scrambled null
with bootstrap CI and flip sensitivity (the EXP-FLY08c harness).

It is **deliberately not executed**, because the observed side has **no validated loom-evoked
signal**. Forcing a correlation between a connectome prediction and an **unconfirmed** (noise-level)
observed pattern would risk a **manufactured positive** — precisely the failure mode the strict rules
forbid. The honest, non-circular action is to **withhold the test** until the observed response is
independently real.

## 4. Honest null — and how the blocker has shifted

- **Recovered (new):** loom **stimulus timing** — 198 regular, stereotyped onsets — contradicting the
  earlier "timing not recoverable" conclusion. The photodiode channel is usable.
- **Still missing:** a **detectable, reproducible loom-evoked calcium response** in this *public,
  whole-brain-averaged, ~1.88 Hz voxel stream*. The whole-brain volumetric GCaMP6f, baseline-normalized
  per voxel, has a per-onset noise level (dF/F std ≈ 11) that **dilutes** a response concentrated in
  small VPN / optic-glomerulus / descending-neuron populations below the single-voxel floor; the
  authors' own ROI-segmented pipeline (not the raw voxel stream) is likely required to see it.
- Therefore the fly functional-prediction remains **data-blocked — but less so**: the binding
  constraint has moved from *"no stimulus timing"* to *"no reproducible evoked response in the public
  voxel data."* A recording with ROI-extracted traces (or a higher-SNR evoked response) would drop
  straight into the ready matched-test harness, with the onsets this experiment recovers.

## 5. A pre-committed-drive caveat worth recording (for the eventual positive test)

The fly_atlas R2 registration places each neuron by **soma position**. LC/LPLC VPN somata sit on the
**optic-lobe rim**, whereas their functionally relevant output — the **optic glomeruli** and the
descending escape pathway — is in the **central brain**. So even with a response-bearing recording,
the soma-based R2 prediction for a VPN drive is a **conservative / partially mis-localized** proxy for
where loom activity actually appears. This is a known R2 limitation (different individuals, voxel data,
soma-vs-axon), to be reported alongside any future matched-test ρ — not a free parameter.

## 6. Evidence level & limitations

- **Onsets:** strong, directly recovered from a physical photodiode record; reproducible.
- **Matched test:** **not licensed** → **honest null**, not a biological measurement of reconstruction
  fidelity. Converging negative across four independent, connectome-free anchors.
- **R2, not finer**; **different individual**; cross-individual flip ambiguity (would be reported as
  sensitivity *if* the test ran); **no free parameters** anywhere (drive pre-committed, forward-model
  fixed, alignment derived from volume-count/duration, nulls honest).
- The registration itself remains **independently validated** (EXP-FLY07 sugar → ventral SEZ); nothing
  here weakens it. The binding constraint is **evoked-response detectability in public data**.

## Reproduce
```bash
.venv/bin/python experiments/EXP-FLY08d/vpn_ids.py            # pre-committed LPLC2+LC4+LC6 -> ids
.venv/bin/python experiments/EXP-FLY08d/drive_vpn.py 2        # bounded Shiu LIF loom-VPN drive
.venv/bin/python experiments/EXP-FLY08d/loom_matched_test.py  # onset recovery + validation + (gated) test
# -> results/fly/exp_fly08d_loom_matched.json
# provenance: data-manifests/dandi_001869_loom_photodiode.yaml
```
