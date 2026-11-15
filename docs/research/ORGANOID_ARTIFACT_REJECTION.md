# Human neural-organoid stim "dose-response": artifact rejection and honest null (EXP-HUM03b)

**Date:** 2026-11-12 · **Track:** Functional-Data, human cortical organoid (P3) ·
**Experiment:** EXP-HUM03b (artifact-rejected reanalysis of EXP-HUM03) ·
**Data label:** `biological_recording (artifact-dominated)`

## Why this reanalysis
EXP-HUM03 reported a "saturating recruitment curve" from DANDI 001336 (human brain organoid, shell
MEA, subject BO2, session W1Stim-111723; 5/10/20/30/40/50/60 µA biphasic pulses, 30 kHz, 3
electrodes, ~3 pulses/amplitude). An independent reviewer (see
`ORGANOID_DOSE_RESPONSE.md`, director's correction) showed the measured "evoked response" is a
**volt-scale, monotone post-stimulus decay** (peak ~6 V on a ~6 mV baseline, decaying over hundreds
of ms) — the signature of a **stimulation / amplifier-recovery artifact**, not neural activity.
Genuine neural field potentials and multi-unit activity (MUA) are **µV–mV** and
transient/oscillatory. This reanalysis separates stimulation artifact from physiological signal and
asks whether **any** neural response survives artifact rejection.

**Honesty stance (project lead):** "It is acceptable if HUM03 ultimately produces no usable neural
recruitment result." Honesty over positive results. Either outcome is a valid, publishable result.

## Method (`experiments/EXP-HUM03b/reanalyze.py` → `results.json`)
Same pulse detection as EXP-HUM03 (threshold the ES_STIM monitor; ~3 pulses/amplitude at ~30–60 s).
Per pulse, per electrode, baseline = pre-pulse window [−510, −10] ms. Four complementary measures:

- **A. Artifact magnitude & tail duration** — raw ES peak |V| and the latency at which the raw
  signal stops exceeding 8× the baseline std (how long the volt-scale recovery transient lasts).
- **B. Exclusion-window dependence** — high-pass (Butterworth, >300 Hz, zero-phase `sosfiltfilt`)
  RMS over a post-stim window **[W, 500] ms** for blanking windows **W ∈ {5, 20, 50, 100} ms**, vs a
  matched inter-pulse **null**. If the "response" shrinks toward the null as W grows, it was the slow
  artifact tail, not a fixed-latency neural burst.
- **C. MUA / spike search (artifact-masked)** — threshold crossings in the high-passed signal at
  5× the robust baseline MAD-σ (1 ms refractory), counted **only on samples where the raw signal has
  returned to within 8× baseline std** (artifact-masked-out), plus the fraction of the post-stim
  window that is even usable.
- **D. Decisive clean-late test** — spike rate in a window **[700, 1200] ms** post-stim, *after the
  volt-scale artifact has fully decayed*, vs a matched pre-stim null window [−700, −200] ms (same
  per-pulse threshold). This is the cleanest test for any surviving evoked or sustained firing.

Null = inter-pulse quiet segments (>1.5 s from any pulse), identical windows and detector.

## Results

### A. The "evoked response" is an amplifier-railing artifact
| Amp (µA) | raw peak \|V\| | artifact tail (ms) |
|---:|---:|---:|
| 5  | **0.80** | ~0 (no railing artifact delivered) |
| 10 | 6.38 | 500 |
| 20 | 6.37 | 486 |
| 30 | 6.12 | 485 |
| 40 | 6.13 | 472 |
| 50 | 6.12 | 500 |
| 60 | 6.15 | 463 |

The raw post-stim peak **rails at ~6.1–6.4 V and is essentially flat across 10–60 µA** — it does
**not scale with injected current**, the hallmark of a **saturating/railing amplifier**, not a
graded biological response. The transient is **monotone-decaying and lasts ~460–500 ms**, i.e. it
occupies essentially the entire physiologically-relevant post-stim window. (The original EXP-HUM03
"evoked RMS" and its "saturating curve" are this artifact's magnitude and its mild high-charge
roll-off, reproduced in `results.json` as `art_rms_5_505_v` for completeness.)

### B. The high-pass "response" is the artifact decay, not a neural burst
High-pass (>300 Hz) RMS in [W, 500] ms, mean over pulses/electrodes (null ≈ **3.38 mV**):

| Amp (µA) | W=5 ms | W=20 ms | W=50 ms | W=100 ms |
|---:|---:|---:|---:|---:|
| 10 | 8.42 | — | — | 5.98 |
| 20 | 10.43 | — | — | 5.84 |
| 40 | 7.57 | — | — | 5.23 |
| 60 | 5.10 | — | — | 4.32 |

The high-passed excess **shrinks monotonically toward the ~3.4 mV null as the blanking window W
grows and as the measurement window moves later** — exactly the behaviour of a slow artifact tail
being progressively excluded, **not** a fixed-latency evoked burst (which would persist at a stable
latency regardless of W). It converges to null only once the volt-scale tail has decayed.

### C. No clean evoked window exists; the "spikes" are artifact
Within the 500 ms post-stim window, only **~10–15 %** of samples are even usable (not artifact-
masked). The threshold crossings found in those slivers are **23–272 mV in amplitude — 10–90× the
~3 mV noise floor — and cluster in the first ~50 ms and at the artifact-mask boundary.** Real MUA
spikes sit at/just above the noise floor and are temporally dispersed; these are artifact-tail
crossings, so the naïve "post-stim spike rate" (40–70 Hz) is **an artifact, not evoked MUA**.

### D. Decisive: once the artifact is gone, firing = baseline
Spike rate in the clean late window [700, 1200] ms vs matched pre-stim null (spikes/s/electrode):

| Amp (µA) | clean-late rate | pre-stim null rate | late raw std |
|---:|---:|---:|---:|
| 10 | **0.00** | 0.89 | 9 mV |
| 20 | **0.00** | 0.44 | 9 mV |
| 30 | **0.22** | 1.78 | 8 mV |
| 40 | **0.22** | 1.11 | 15 mV |
| 50 | **0.22** | 0.44 | 15 mV |
| 60 | **0.22** | 0.00 | 36 mV |

At every supra-"threshold" amplitude the clean-late firing rate is **at or below the pre-stim null
(~0–2 Hz)**. There is **no evoked firing-rate increase and no sustained response** once the
volt-scale artifact has decayed. This organoid/MEA is essentially electrically quiet (very low
spontaneous spiking at the mV noise floor), and stimulation does **not** raise it.

### Re-examination of the "5–10 µA threshold"
The 5 µA point is **not a neural threshold**. At 5 µA the raw peak is only ~0.8 V (no amplifier
railing; artifact tail ~0 ms), whereas 10 µA already rails at ~6.4 V. The EXP-HUM03 "5 µA: only 2/3
pulses respond" therefore marks **the current at which a detectable railing stimulation artifact
begins to be delivered**, not the recruitment of neurons. (The 5 µA recording is additionally
contaminated by large non-stimulus transients: its inter-pulse/"baseline" segments reach ~1.3 V and
its clean-late std is ~476 mV, inflating both its "late" and "null" spike rates equally — a noisy
recording segment, not an evoked response.)

## Verdict — honest NULL
**No usable neural response survives artifact rejection.** The EXP-HUM03 "saturating recruitment
curve" is **stimulation/amplifier artifact magnitude vs injected charge** (a railing amplifier that
saturates at ~6 V and decays over ~0.5 s), **not** neural recruitment:
- the "evoked" signal is volt-scale and monotone-decaying (not µV–mV, not oscillatory);
- its peak **rails flat across 10–60 µA** rather than grading with current;
- the high-pass "response" **tracks the artifact decay** and converges to the null with longer blanking;
- the only clean (post-artifact) window shows **firing at or below baseline** at all amplitudes.

The genuinely real deliverables are the **pipeline** and a **reproducible stim-locked artifact with a
delivery threshold near 5–10 µA**. **Neural recruitment is NOT established.** This is labeled
`biological_recording (artifact-dominated)`.

## What measurement/controls would resolve it
1. **Hardware/stim-artifact suppression at acquisition:** sample-and-hold or front-end blanking of
   the amplifier during and immediately after the pulse, or a stim isolator with faster recovery, so
   the post-stim window is not railed for ~0.5 s.
2. **Template subtraction / SALPA-style artifact removal** on raw data recorded with sufficient
   headroom (no saturation) — only meaningful if the amplifier does not rail in the first place.
3. **Proper spike sorting on a non-railing recording** with a true µV noise floor (this dataset's
   noise floor is ~3 mV in volt units; spontaneous activity is at/below it), with evoked MUA/LFP
   measured 5–100 ms post-stim once a clean window exists.
4. **A biological negative control:** repeat after synaptic blockade (e.g. TTX / glutamate-receptor
   block) — a genuine neural response disappears, an amplifier artifact does not.
5. **More pulses per amplitude** (n ≫ 3) and multiple sessions/organoids for statistical power.

## Files
- `experiments/EXP-HUM03b/reanalyze.py`, `experiments/EXP-HUM03b/results.json`
- Raw NWB are gitignored under `data/raw/organoid_001336/`; provenance in
  `data-manifests/organoid_001336_subset.json`.

## Scope / limits
Single subject (BO2), single session, n = 3 pulses/amplitude, 3 electrodes. An electrode is not a
neuron. All values are in the NWB's native `volts` unit; conclusions rest on ratios to matched
nulls, the amplitude-independence of the railing peak, and the artifact's time course — not on
absolute gain. This reanalysis does not edit or supersede the EXP-HUM03 files; it documents the
artifact-rejected interpretation.
