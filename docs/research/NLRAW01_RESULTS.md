# NLRAW01 — Signal Characterization Results (NL-DATA01 Phase C, 2026-11-19)

**Experiment:** `experiments/EXP-NLRAW01/exp_nlraw01.py` → `result_nlraw01.json`
**Test:** `tests/test_nlraw01.py` (11 passed)
**Data provenance:** `data-manifests/neuralink_challenge_provisional.yaml`

> **DATA LABEL (carried on every result): PROVISIONAL.** PROVISIONALLY-authenticated
> single-channel Neuralink Compression-Challenge snippets (two byte-identical GitHub mirrors,
> SHA-256 `a2288c85…`); **NOT** independently verified against Neuralink's original.
> **SINGLE-CHANNEL only** — no electrode geometry, no channel identity, no cross-channel timing,
> no labels, no 1024-channel array structure. All "spikes" below are **CANDIDATE threshold
> crossings, NOT spike-sorted neurons.** **µV calibration is UNKNOWN** (int16, unknown analog
> gain): amplitudes are in **ADU / int16 units, never µV.** This is a **descriptive** signal
> characterization — no biological model is fit, no neuron is identified. Raw `.zip`/`.wav` are
> local + gitignored and were **never committed or redistributed** (Neuralink ToU: personal,
> non-commercial, no redistribution).

## Scope
All **743** files analyzed (no file subsampling). AR(4) fit on a 40k-sample deterministic stride
per file (bounded compute). Full run ≈ **12 s**. SHA-256 re-verified at runtime (matches).

## Spectral content (Welch PSD, band-power fraction of total)
| band | definition | median frac | p10–p90 |
|---|---|---|---|
| LFP | <300 Hz | **0.73** | 0.56–0.84 |
| spike | 300–3000 Hz | **0.145** | 0.041–0.30 |
| high/noise | >3000 Hz (→Nyquist 9765.5 Hz) | **0.036** | 0.011–0.097 |

Low-frequency (LFP) power dominates, as expected for broadband extracellular voltage. The
**spike band carries more power than the high/noise band in essentially every file** (spike/high
power ratio **median 3.6×**, p10 2.3×, min 0.8×) — the 3-band structure expected of extracellular
recordings (cf. Buzsáki et al. 2012).

## Noise floor / SNR (robust, MAD-based)
- Spike-band noise σ = `median(|x_bp|)/0.6745` (Quian Quiroga et al. 2004): **median ≈ 398 ADU**
  (p10 280, p90 529). Three files are effectively flat (σ < 100 ADU).
- Robust peak SNR (99.9th-pct rectified spike-band amplitude / σ): **median 3.7** (p10 3.3, p90 6.3).
  (The aggregate `max` is a degenerate ~1e12 from a near-constant dead channel where σ→0 — an
  artifact of flat channels, not a real SNR.)

## Candidate action-potential events (CANDIDATE threshold crossings — NOT sorted neurons)
Negative-going crossings below −k·σ on the 300–3000 Hz band, 1 ms refractory.
| threshold | median rate | p90 rate | max rate | median trough amp (ADU) |
|---|---|---|---|---|
| k = 4σ | **2.77 Hz** | 29.5 Hz | 285 Hz | **≈ 1890** (p10 1210, p90 2840) |
| k = 5σ | 0.40 Hz | 15 Hz | 284 Hz | — |

**Mean candidate-spike waveform** (k=4, pooled over **39,357** detections, trough-aligned, −0.5…+1.0 ms):
biphasic **negative-dominant** deflection — trough **≈ −2515 ADU** at the alignment point, small
positive rebound **≈ +578 ADU**, total width **~1 ms**. This is the canonical extracellular-spike
shape, but remains a CANDIDATE-crossing template, **not a sorted-unit template**.

## Amplitude / dynamic range / clipping structure
- Per-file broadband std **483 → 31,173 ADU** (median 1280) — strongly heterogeneous channels.
- Full-scale clipping (|x| ≥ 32767): **overall 0.38%** of all samples (same order as the Phase-B
  inventory's 0.22%; the small difference is the negative rail −32768 counted here). **Clipping is
  highly concentrated** — only **8/743 files** clip at all, and **5 files carry ≥90% of all clipped
  samples** (one reaches 75% of its samples clipped). Clipping is a *minority-channel saturation*
  phenomenon, **not** a uniform corpus property.

## Entropy & temporal predictability
- Per-sample Shannon entropy: raw 16-bit **median 6.25 bits/sample** (p10 5.45, p90 7.05; max 9.55
  of 16 possible) → substantial redundancy. After 8-bit quantization: **median 4.32 bits/sample**
  (of 8 possible).
- Temporal predictability: lag-1 autocorrelation **median 0.95**; AR(4) 1-step-ahead in-sample R²
  **median 0.905** (p10 0.76, p90 0.97). The signal is highly 1-step-predictable (dominated by
  low-frequency structure) — consistent with its high compressibility (this is a *compression*
  benchmark corpus).

## Per-file heterogeneity → quality tiers (DESCRIPTIVE, rule-based; NOT a trained classifier)
Rules (ADU/int16 units; first match wins): **dead/flat** if std < 600 **or** σ < 100;
**saturated** if clip fraction > 2%; **active** if 5σ candidate rate ∈ [1,300] Hz, clip ≤ 2%,
spike/high power > 0.5; else **low-rate-structured**.

| tier | count | % |
|---|---|---|
| active (clear candidate-spike activity) | **292** | 39% |
| low-rate-structured (band structure, few supra-5σ events) | 426 | 57% |
| dead / flat | **23** | 3% |
| saturated (clipping-dominated) | 2 | <1% |

### How many files carry plausible neural activity? (two honest framings)
- **Conservative:** **292/743 (39%)** show *clear* supra-threshold candidate-spike activity
  (≥1 Hz at 5σ, spike>high band, no saturation).
- **Permissive:** only **23/743 (3%)** look genuinely dead/flat; the other **720/743 (97%)** carry
  non-flat broadband signal with spike-band power above the high/noise band (median ~3.6×) — i.e.
  plausible neural-type structure, though many have a *low* candidate-event rate at the strict
  threshold. **2** files are clipping/saturation-dominated.

This is an engineering **signal-quality** judgment, **not** a claim of identified neurons.

## Literature comparison (QUALITATIVE — no µV claim)
µV calibration is unknown, so amplitudes are **not** compared in µV. Band definitions, event
rates, and waveform shape are compared against published extracellular electrophysiology, with
every cited paper **verified via OpenAlex** (2026-11-19):

- **Quian Quiroga, Nádasdy & Ben-Shaul (2004)**, *Unsupervised Spike Detection and Sorting with
  Wavelets and Superparamagnetic Clustering*, **Neural Computation**, DOI
  `10.1162/089976604774201631` — source of the robust MAD noise estimate σ = median(|x|)/0.6745
  and the k·σ negative-threshold candidate detector; spike band ~300–3000+ Hz.
- **Buzsáki, Anastassiou & Koch (2012)**, *The origin of extracellular fields and currents — EEG,
  ECoG, LFP and spikes*, **Nature Reviews Neuroscience**, DOI `10.1038/nrn3241` — extracellular
  band structure (LFP <~300 Hz vs unit band ~300–3000 Hz), brief (~1 ms) negative-dominant
  extracellular spikes, cortical single-unit rates typically ~0.1–50 Hz.

**Qualitative verdict:** the active-tier files reproduce the expected extracellular picture — a
3-band PSD with spike-band power above the noise band, brief (~1 ms) negative-going candidate
events, and candidate rates order-of-magnitude consistent with cortical unit activity. This is
*consistent with* real extracellular neural recordings; it is **not** proof of neuron identity,
and no µV-level amplitude comparison is asserted.

## Honest limitations
1. **PROVISIONAL authenticity** — two agreeing mirrors is internal consistency, not independent
   verification; no official checksum exists.
2. **Single-channel, no geometry/labels** — no cross-channel, no array structure, no ground truth.
   Nothing here speaks to the 1024-channel array or to whole-individual state.
3. **Candidate ≠ sorted** — threshold crossings are not sorted single units; multi-unit
   contamination, noise crossings, and missed low-amplitude spikes are all possible. No sorting,
   no neuron count.
4. **ADU, not µV** — unknown gain; all amplitudes are int16 ADU. Literature amplitude comparison
   is deliberately omitted.
5. **Descriptive, not inferential** — these are signal statistics. "Plausible neural activity"
   tiers are an engineering quality judgment, not a biological inference.
6. **Unknown front-end provenance** — "raw" means broadband PCM; any on-device filtering/gain is
   unknown, so the band fractions reflect the delivered signal, not necessarily the analog neural
   signal.

## Reproduce
```
.venv/bin/python experiments/EXP-NLRAW01/exp_nlraw01.py     # ~12 s, re-verifies SHA-256
.venv/bin/python -m pytest tests/test_nlraw01.py -q         # 11 passed
```
