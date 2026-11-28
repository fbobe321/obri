# EXP-NLRAW02 — Information Retention Across BCI Representations (OBRI NL-DATA01 Phase C)

**Owner-priority experiment.** Date 2026-11-19. Single-channel, offline, deterministic (seed=0).
Runtime ~8 s. Script: `experiments/EXP-NLRAW02/exp_nlraw02.py`;
result: `experiments/EXP-NLRAW02/result_nlraw02.json`; tests: `tests/test_nlraw02.py`
(`11 passed`). Provenance: `data-manifests/neuralink_challenge_provisional.yaml`.

> **Independent review (`3fae3db`): RESULTS STAND (reproduce bit-for-bit, leakage-clean, honesty strong) — but
> NOVELTY is LOW / NOT DIFFERENTIATED. 0 BLOCKER; 2 MAJOR (novelty overstatement) + 5 MINOR, integrated.**
> **Correction:** the "natively 10-bit" result is **not a new discovery** — it empirically *confirms* Neuralink's
> **documented** N1 10-bit ADC spec (the "NEW FINDING" label is retracted). The other headline findings re-derive
> established work: information lost raw→events→counts — **Nason 2020, Nat Biomed Eng (10.1038/s41551-020-0591-0)**
> and **Trautmann 2019, Neuron (10.1016/j.neuron.2019.05.003)**; equal-bit PCA spike-*shape* vs amplitude coding —
> **PLoS ONE 2014 (10.1371/journal.pone.0093779)** (~4 PCA coeffs × ~6 bits ≈ 24 bits/spike is the standard
> operating point this hybrid occupies). Genuinely new here = only the *packaging* (a predeclared, leakage-
> controlled, reproducible head-to-head with bootstrap CI on this provisional corpus) — good hygiene, not new
> science. **Re-scope this as an honest verification/baseline, not a novel contribution.** Minor caveats: the R4
> equal-bit comparator saturates so the P=16 "equal budget" mildly flatters R7; the pytest suite guards
> consistency/labels and does not recompute from the zip; events→counts shape R²=0 is definitional; 200/743 files
> used. **Partnership recommendation: MODIFY bordering NO-GO** (below).

## Data (PROVISIONAL; local-only; never committed/redistributed)
PROVISIONALLY-authenticated Neuralink Compression-Challenge snippets (NL_DATA01): 743 single-channel
WAV, 19,531 Hz, mono, int16, ~5 s each. SHA-256 `a2288c85…` (matches NL_DATA01 provenance). Read
locally from `.research_data/neuralink/A_dovrine_data.zip` via `zipfile`+`wave`; gitignored.

## Research question
Which measurable properties of the raw recordings DISAPPEAR when raw waveforms are reduced to the
common BCI representations (threshold spike events, binned counts)? Is there a better-preserving
representation at EQUAL BIT BUDGET?

## Method (leakage-free)
- **Split:** 120 TRAIN / 80 TEST files, disjoint (seeded permutation; split hash recorded).
- **Held-out time:** per-file detection σ (robust MAD) fit on the FIRST half, detection + ALL metrics
  on the SECOND half. The template, PCA shape basis, and every quantizer range are fit on TRAIN
  FILES only — no test data in any fit or normalization.
- **Representations:** R0 raw int16; R1 lossless (zlib, bit-exact); R2 reduced bit-depth (12/10/8);
  R3 bandpass 300–3000 Hz (reference waveform); R4 threshold events (−4.5σ, time+trough amplitude);
  R5 binned candidate counts (1/5/10/20 ms); R6 learned-codec (justified skip — R7's PCA codec fills
  the role); R7 HYBRID = spike-band power envelope + per-event PCA SHAPE residual.
- **Predeclared primary metric:** reconstruction R² of (a) candidate-spike waveform SHAPE (±1 ms
  windows) and (b) the bandpassed waveform, recoverable from each reduced rep; plus binned MI fraction
  I(xb;recon)/H(xb). **Stopping rule:** all reps computed once on held-out test; equal-budget R7-vs-R4
  at a predeclared ±10% budget tolerance and payload grid; no test re-tuning.

## Headline finding 1 — the "16-bit" data is NATIVELY 10-bit
The corpus uses **exactly 1,023 distinct int16 values (= 2¹⁰ − 1)**: these are **10-bit recordings
stored in 16-bit WAV containers**. Mean per-file entropy ≈ **6.3 bits/sample**. Consequences:
- zlib lossless (R1) reaches **~7.2 bits/sample (≈2.24× compression) with ZERO loss**.
- 10-bit uniform quantization is **near-lossless** (RMSE ≈ 0.6 ADU — residual grid offset only);
  8-bit is the first genuinely lossy depth (RMSE ≈ 74 ADU, PSD log-corr still ≈1.000).
- The uniform-quantizer RMSE is **non-monotone** (10-bit ≪ 12-bit) *because* the native 1,023-level
  grid is reproduced by the 10-bit grid but is not a sub-grid of the 12-bit grid — i.e. the
  non-monotonicity is a *measurement* of native depth. NLRAW01 did not flag this.

A "~6-bit bit-depth saving" here is container padding, **not** discarded neural signal.

## Headline finding 2 — information LOST raw → events → counts (quantified)
Primary metric, pooled over 2,252 held-out test spike events / 59 test files:

| Transition | What is kept | Measured retained information |
|---|---|---|
| raw → lossless (R1) | everything | reconstruction error = 0 (bit-exact) |
| raw → bandpass+EVENTS (R4) | spike timing + amplitude + mean shape | spike-shape R² up to **0.66**; full bandpassed-waveform R² only **~0.07** |
| EVENTS → COUNTS (R5) | firing RATE only | spike-shape R² **= 0** (structural); waveform R² **≤ 0** at all bin widths (1–20 ms) |

So: **bandpass+threshold discards nearly all full-waveform variance** (sub-threshold + background;
full-waveform R² ≈ 0.07) while retaining spike timing/amplitude/mean shape. **Binning to counts then
discards within-bin timing and ALL waveform shape**, leaving only rate. Binned MI fraction
I(xb;recon)/H(xb) is **~0.012 for events** and **~0 for counts** — tiny in both cases, because the
bandpassed waveform is dominated by background the sparse reps do not encode.

## Headline finding 3 — the hybrid preserves MORE shape at equal bit budget (with a caveat)
Equal-bit-budget head-to-head: SAME detected events, SAME ISI-timing cost (0.0091 bits/sample for
both — within the ±10% tolerance); only the **per-event payload** differs. R4 spends payload on a
quantized amplitude; R7′ spends the same payload on K = ⌊P/4⌋ PCA SHAPE coefficients.

| Per-event payload P (bits) | R4 shape R² | R7 shape R² | Δ (R7−R4) |
|---|---|---|---|
| 4 (K=1) | 0.641 | 0.631 | **−0.010** (near-tie / slight loss) |
| 8 (K=2) | 0.655 | 0.678 | +0.023 |
| 12 (K=3) | 0.655 | 0.731 | +0.077 |
| **16 (K=4)** | **0.655** | **0.768** | **+0.113** |
| 24 (K=6) | 0.655 | 0.820 | +0.165 |

At the headline matched budget (16 bits/event), **Δ = +0.113, bootstrap 95% CI [+0.056, +0.166]**
(2,000 resamples over held-out files) → the CI excludes 0, so **the hybrid preserves more spike
SHAPE at equal budget: YES.** Separately, R7's power envelope restores band POWER/PSD that events
zero out (PSD log-corr R7 ≈ 0.72 vs R4 ≈ 0.69). **Honest caveat / preserved negative:** at the
lowest budget (4 bits ≈ 1 coefficient ≈ amplitude), R7 does **not** beat R4 — the advantage is not
free; it requires enough budget to afford >1 shape coefficient.

## Baselines
- **Lossless reference (R1):** zlib bit-exact, ~2.24× (reaches the entropy floor).
- **Quantization reference (R2):** uniform 12/10/8-bit; 10-bit near-lossless, 8-bit RMSE ≈ 74 ADU.
- **Conventional preprocessing (R4/R5):** 300–3000 Hz bandpass + 4.5σ threshold; binned counts.

## Honesty (hard constraints)
- **Numerical entropy / reconstruction error is NOT biological information or preserved cognition.**
  Retained entropy ≠ retained neural meaning; a good waveform R² does not imply biologically-relevant
  information survives.
- Data are **PROVISIONAL** (plausible but not independently verified against Neuralink's original),
  **single-channel** snippets, **int16 ADU** (unknown µV calibration), of unknown exact analog-front-end
  provenance. **Candidate threshold crossings ≠ sorted neurons**; agreement is rep-vs-rep, not vs
  biological ground truth.

## Verdict
Conventional preprocessing is lossy in a representation-specific way: **events throw away the
background/sub-threshold waveform; counts additionally throw away timing and shape, keeping only
rate.** For pure *waveform* preservation the simple baselines dominate — the data are natively 10-bit,
so lossless/10-bit quantization already preserves essentially everything measurable at a modest bit
cost, and the hybrid does not need to beat them there. Where the hybrid *does* help is at the sparse
event budget: at equal per-event bits it reconstructs candidate-spike **shape** significantly better
than amplitude-only events (Δ R² +0.11, CI excludes 0) and restores band power the event rep
discards. All numbers are measurable-signal-retention only, on PROVISIONAL single-channel data —
**not** evidence that biological information or cognition survives the reduction.
