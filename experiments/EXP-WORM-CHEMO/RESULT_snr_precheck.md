# EXP-WORM-CHEMO — risk-#4 gate result: evoked-response SNR/reliability (2026-11-26)

**Status:** PASSED (GO). CPU precheck, LLM-free, run on .22 from the acquired 000981 NWBs. This is a **data-QC property check**, not a scientific claim about reconstruction — it only establishes the dataset *can support* a stimulus→response experiment.

## Method
8-animal balanced sample (4 herm + 4 male). Per-neuron z-scored traces; per stimulus event at onset t, response vector = mean(z[t+2:t+12]) − mean(z[t−10:t−2]). Reliability = mean pairwise Pearson r of response vectors across the 3 repeats of the SAME stimulus. Nulls: cross-DIFFERENT-stimulus r (specificity), CTX-buffer cross-repeat r (sham). `snr_precheck.py` + `snr_precheck.json`.

## Result
| metric | value |
|---|---|
| within-stimulus reliability (median) | **0.362** |
| cross-different-stimulus null (specificity) | 0.171 |
| CTX buffer sham null | 0.161 |
| first-hop sensory fraction (top-3 responders) | 0.42 |

Within-stimulus reliability is ~**2×** both nulls, consistent across the 4 clean animals (0.31–0.43). Evoked chemosensory responses are **reliable and stimulus-specific** — risk #4 (buffer-dominated / unreliable evoked signal) is cleared.

## New caveat surfaced (feeds the design)
**4/8 animals returned NaN** (stim times fell outside the 1 Hz-assumed activity length; one animal had 382 ROIs = a different/!concatenated format). ⇒ the full experiment MUST read each animal's **actual per-animal sample rate / timestamps** (do not assume 1 Hz), and screen out malformed/duplicated-ROI records. Tractable data-engineering, not a blocker.

## Harmonization + full-corpus QC (2026-11-26, `harmonize.py` → `harmonized_manifest.json`, `reliability_fullcorpus.json`)
Correction to the precheck's caveat: the time-base is **not** heterogeneous — all 47 animals are uniform **1 Hz / T=4979**. The NaN was (a) small missing-value fractions in some traces and (b) genuine QC outliers. Fixed with a nan-safe, name-deduped QC layer (values are raw-scale 0–255 → per-neuron z-score):
- **43/47 animals QC-pass (22 herm + 21 male — sex-balanced).** Dropped 4 with cause: `m1-0428` nan_frac 10.3%; `m5-0701`/`m2-1014`/`m3-1014` too few tracked neurons (70/42/70 < 120). The two 382-ROI animals **pass after name-dedup** (they carried duplicate/second-channel ROI names).
- **Full-corpus reliability (nan-safe, all 43): within-stimulus 0.351 vs cross-different-stimulus 0.155 vs CTX-sham 0.163 (~2.2×).** Risk-#4 confirmed on the full qualifying corpus, not just the 4-animal sample.

The QC'd 43-animal, sex-balanced set (`harmonized_manifest.json`) is the clean data layer the prediction experiment will consume.

## Position after this gate
EXP-WORM-CHEMO: GO-TO-DESIGN → **risk-#4 PASSED**. Remaining before any fleet job (unchanged discipline): (1) per-animal time-base harmonization + QC screen; (2) first-hop (sensory) vs downstream partition — score downstream only; (3) frozen held-out split (across animals; sex-balanced); (4) baselines (stimulus-identity mean · sensory-response-only · matched-random wiring); (5) independent design review. Realistic prior still bounded (prior beyond-first-hop negatives); a bounded-negative is pre-registered as informative → routes to B1. Honesty invariants hold (calcium≠spikes; across-animal≠individual; structure-predicts=correlational not causal).
