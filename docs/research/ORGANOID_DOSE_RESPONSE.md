# Human neural-organoid electrical-stimulation dose-response (EXP-HUM03)

**Date:** 2026-11-12 · **Track:** Functional-Data, human cortical (PRD v2.0 supplement) ·
**Experiment:** EXP-HUM03 · **Data label:** `biological_recording` / `held-out biological prediction`

## Dataset
- **DANDI 001336** "Neuromodulation in neural organoids with shell MEAs" — **human brain organoid**,
  CC-BY, version `0.250911.2228`.
  (<https://dandiarchive.org/dandiset/001336/0.250911.2228>)
- **Subject BO2, session W1Stim-111723** — a clean electrical-stimulation **dose-response series**:
  biphasic pulses at **5 / 10 / 20 / 30 / 40 / 50 / 60 µA**, **233 µs per phase**.
- Each NWB (~0.11–0.13 GB) has `acquisition/ES` (recorded response) and `acquisition/ES_STIM`
  (stimulation-current monitor), both `(~2.4–2.6M, 3)` float64, **unit volts**.
- **Sampling rate = 30 000 Hz** (found on `acquisition/ES/starting_time.attrs['rate']`; `starting_time`
  value = 0.0). 3 electrodes (`ES/electrodes = [0,1,2]`). Recording ≈ 80–87 s.
- Acquisition is bounded/resumable to the **gitignored** `data/raw/organoid_001336/` (7 files,
  **0.844 GB total**); provenance (asset IDs, sizes, sha256-head) in
  `data-manifests/organoid_001336_subset.json`. Raw data is **not committed**.

## Method (`experiments/EXP-HUM03/`)
- `acquire.py` — resumable HTTP-Range download of the 7 amplitude files (reuses the organism-agnostic
  `projectv.living.fly_nwb` streaming loader / DANDI asset resolution).
- `analyze.py` — pulse detection + evoked-response measurement; writes `results.json`.
  - **Pulse detection:** threshold the stim-current monitor at 0.5·|max| across the FULL recording and
    group crossings. The stim monitor **scales linearly with amplitude** (0.001 V/µA: 5 µA→0.005 V …
    60 µA→0.060 V), confirming dose. Each pulse is **biphasic, 7+7 = 14 samples** (233 µs/phase).
  - **Pulses are sparse and occur mid-recording:** exactly **3 pulses per amplitude**, ~15 s apart,
    at sample indices ≈ 0.9M–1.8M (≈ 30–60 s in) — none in the first ~900k samples.
  - **Evoked response:** post-stimulus window **+5…+505 ms** (the first ~0–3 ms direct pulse artifact
    is excluded by starting at +5 ms), baseline-subtracted against a pre-pulse window **−510…−10 ms**;
    RMS and peak computed per electrode, **averaged over the 3 electrodes, then over the 3 pulses**
    (mean ± std, n = 3 pulses). Peak latency and a wider 5–995 ms window were used to check the shape.
  - **Null:** 5 196 **sham triggers** placed in the pre-stimulus quiet region, identical windows →
    null evoked-RMS mean **0.0127 V**, p95 **0.034 V**.

## Result — a saturating recruitment curve (threshold ≈ 5–10 µA)

| Amp (µA) | evoked RMS (V), mean ± std | peak (V) | peak latency | pulses responding | ×null (mean) |
|---:|---|---:|---:|:--:|---:|
| 5  | **0.77 ± 0.66** | 0.80 | (ill-def.) | **2 / 3** | 60× |
| 10 | 1.694 ± 0.001 | 5.77 | ~14 ms | 3 / 3 | 133× |
| 20 | 1.721 ± 0.002 | 5.88 | ~15 ms | 3 / 3 | 135× |
| 30 | 1.728 ± 0.003 | 5.80 | ~16 ms | 3 / 3 | 136× |
| 40 | 1.561 ± 0.016 | 4.50 | ~17 ms | 3 / 3 | 123× |
| 50 | 1.639 ± 0.024 | 4.23 | ~22 ms | 3 / 3 | 129× |
| 60 | 1.430 ± 0.060 | 2.97 | ~74 ms | 3 / 3 | 113× |

- **Threshold ≈ 5–10 µA.** At **5 µA** the response is at threshold: **only 2 of 3 pulses** evoke a
  response (per-pulse evoked RMS = [0.006, 1.10, 1.19] V — one pulse is indistinguishable from null),
  hence the large variance. From **10 µA every pulse responds**.
- **Sharp onset then saturation (10–30 µA):** evoked RMS plateaus at **~1.70–1.73 V (~110–136× null)**,
  extremely consistent (std ≈ 0.002 V), with a fast **~15 ms** peak latency.
- **Mild high-amplitude roll-off (40–60 µA):** evoked RMS and peak modestly **decline** (peak
  5.8 V → 3.0 V) and the **peak latency lengthens (~15 → ~74 ms)**. The wider 5–995 ms window shows the
  same gentle roll-off, so it is not a window-truncation artifact. The curve is therefore **saturating
  and non-monotonic at the high end**, not monotonically increasing.
- **Clearly above null** at every supra-threshold amplitude (≥ ~110× the null mean; well beyond null p95).

**Interpretation.** This is a classic **saturated recruitment curve** for an electrically stimulated
neural population: a threshold near 5–10 µA, steep recruitment, a plateau, and a mild high-charge
roll-off / slowing. That the curve **saturates rather than scaling linearly with amplitude** is the
honest discriminator favouring **genuine population recruitment** over purely passive/ohmic artifact
scaling (a passive artifact tail would grow ~linearly with current). The lengthening peak latency and
reduced peak at 40–60 µA are consistent with saturated recruitment plus altered/slower network
dynamics or mild depression at high charge injection.

## Honest scope and limits
- **Human brain ORGANOID on a shell MEA** — this characterizes the organoid's real electrical
  **input–output (recruitment) behaviour**. It is **NOT a reconstruction**.
- **Electrode-level resolution:** a recording **electrode is not a neuron**; the "evoked response" is an
  **electrode-level population / field signal** (3 electrodes), not single-unit or single-neuron activity.
- **n = 3 pulses per amplitude** → uncertainty reported as std over pulses; the 5 µA point is explicitly
  near-threshold/variable. Single subject (BO2), single session; no cross-session/cross-organoid
  generalization claimed.
- The **direct stimulation artifact** (~0–3 ms, up to several volts, amplitude-dependent) is excluded by
  the +5 ms window start. A slow post-stimulus MEA transient can still include some electrode/amplifier
  recovery; the saturation shape and the sub-threshold 5 µA failures argue the measured signal is
  dominated by a genuine evoked population response rather than passive recovery.
- Values are in the NWB's native `volts` unit (large relative to typical µV MEA spikes); all metrics are
  **baseline-subtracted and compared to a matched null**, so conclusions rest on ratios, not absolute gain.

## Files
- `experiments/EXP-HUM03/acquire.py`, `analyze.py`, `results.json`
- `data-manifests/organoid_001336_subset.json` (provenance; raw NWB gitignored under
  `data/raw/organoid_001336/`)

---
## Independent reviewer correction (director, post-hoc)
A waveform audit of one 40 µA pulse (local read) shows the post-stimulus ES signal is a
**monotone decay** — RMS 0–5 ms = 2.46 V, 5–50 ms = 3.75 V, 50–500 ms = 1.20 V; successive
166 ms bins |V| = **2.35 → 0.67 → 0.14 V**; peak **5.9 V** — on a 6 mV baseline. Neural field
potentials are µV–mV and oscillatory/sustained; a **volt-scale monotone decay is stimulation /
amplifier-recovery ARTIFACT**, not neural activity. Therefore the "saturating recruitment
curve" is most likely **artifact magnitude vs stimulus charge** (electrode/amplifier railing
and saturating), **not** confirmed neural recruitment. The genuinely informative bit is the
~5–10 µA **threshold** (5 µA: only 2/3 pulses respond). **Downgraded evidence:** the pipeline
+ a reproducible stim-locked signal with a threshold are real; **neural recruitment is NOT
established**. Next step to claim neural activity: artifact blanking / template subtraction,
high-pass filtering, and looking for µV–mV spikes/LFP in later windows. Labeled
`biological_recording (artifact-dominated)`.
