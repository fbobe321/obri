# EXP-HUM08 — NI04 on REAL human-organoid data: is τ_Ca identifiable from MEA electrical alone, or only with calcium?

**Date:** 2026-11-12 · **Track:** human cortical (Functional-Data) · **Builds on:** EXP-NI04
(synthetic Ca/SK identifiability, `docs/MEASUREMENT_REQUIREMENTS.md`) + EXP-HUM07 (paired
inventory, `docs/research/ORGANOID_PAIRED_INVENTORY.md`) + EXP-HUM03b (stim-artifact rejection).
**Data:** DANDI **001850** session **Exp11** (`ses-20260216T154348`, asset `63e89686`), the ONE
asset with **simultaneous** MEA electrical + GCaMP8s calcium of the same human cortical organoid.
**Method:** HTTPRangeFile streaming (667 range requests, **no bulk download**; 757 MB file).
**Artifacts:** `experiments/EXP-HUM08/exp_hum08_ca_identifiability.py`, `.../results.json`.

## The question
EXP-NI04 (synthetic) found that the intracellular-calcium decay **τ_Ca is UNIDENTIFIABLE from the
current-clamp spike train** (it trades off with the SK conductance g_SK) but is **recoverable
NON-DESTRUCTIVELY from calcium imaging**. Exp11 is the first **human** dataset where both channels
exist for the same circuit at once, so it is the natural real-data test: does observing calcium
change τ_Ca identifiability on a real organoid, in the NI04 direction?

## Design (held-out biological prediction)
A **latent population rate** r(t) drives BOTH readouts:
- **electrical** E(t) = r(t): MEA population MUA power (high-pass >300 Hz RMS, 18 ch), stim-windowed,
  with the stim/amplifier **artifact blanked** (adaptive ~0.55–1.0 s, measured per train as in HUM03b).
- **calcium** C(t) = b + g·(r ⊛ k_{τ_Ca})(t): a causal GCaMP8s double-exponential kernel (fast rise
  τ_on = 30 ms fixed; **τ_Ca = FREE** effective optical Ca decay). Given τ_Ca, (g,b) are closed-form
  least squares, so the τ_Ca profile likelihood is exact and cheap.

Calcium is **raw/unsegmented**, so ROIs are made here: a **stim-responsive ROI** (top-5% pixels by
stim-triggered response) + a field-mean ROI; dF/F uses a rolling-percentile F0 (removes bleaching).

**Discriminator — (A) electrical-only vs (B) +calcium:**
- **(A)** τ_Ca does not enter the electrical objective at all → its profile is **flat** → τ_Ca
  **unidentifiable** (CI unbounded). This is NI04's prediction, and on real data it is **structural**.
- **(B)** add the observed calcium → does the τ_Ca profile acquire a **finite minimum + bounded CI**?
  **Leave-one-train-out:** ROI + τ_Ca fit on 3 trains, predict the held-out train's calcium.

## Findings (REAL human organoid, n = 1 session, 4 stim trains)

| quantity | result |
|---|---|
| MEA signal scale | genuine µV MUA (std ~297 µV, range −1410…776 µV) — **not** the volt-scale artifact of 001336 |
| **stim-locked calcium** | **YES** — STA peak **dF/F = 0.090**, pre-stim SD 0.011, **SNR ≈ 7.9**, all **4/4 trains positive** |
| (A) electrical-only τ_Ca | **UNIDENTIFIABLE** — profile flat, CI unbounded (τ_Ca absent from the electrical likelihood) |
| (B) +calcium τ_Ca (responsive ROI) | **IDENTIFIED** — τ̂_Ca ≈ **1.06 s**, **CI95 [0.70, 1.50] s**, profile **peaked**, pooled fit R² = 0.24 |
| (B) field-mean ROI (robustness) | τ̂_Ca ≈ 3.2 s (longer/less reliable — dominated by non-responsive, bleaching pixels) |
| **τ_Ca cross-fold consistency** (LOTO) | per-fold **[1.14, 1.30, 0.99, 1.06] s**, **CV = 0.105** → calcium pins the SAME timescale regardless of held-out train |
| held-out single-train **point** prediction | **weak**: Pearson r ≈ 0.36, R² < 0 (offset-sensitive, harsh at n=1) |
| electrical-only held-out R² (flat prior) | **uncontrolled** — spans a range of ~3.6 in R² with no electrical-based way to pick τ_Ca |

## Verdict — REPLICATES the NI04 identifiability direction (qualified)
On this real human cortical organoid, **τ_Ca is uninformed by the electrical recording** (structural:
it is absent from the electrical likelihood) **yet becomes identified once calcium is observed** — the
τ_Ca profile is peaked (CI 0.70–1.50 s), the estimate (~1.06 s effective optical Ca decay) is
**consistent across all leave-one-train-out folds** (CV 0.10), and **robust stim-locked calcium
transients** (SNR ~8, 4/4 trains) carry it. This is the human-organoid analog of NI04's core claim:
the slow calcium timescale is a hidden state the electrical readout does not constrain but optical
calcium does.

**What we do NOT claim:** single-train **held-out point prediction** is weak (R² at/below 0; Pearson
~0.36) — amplitude/timing trial-to-trial variability, the artifact blank removing the transient's
rising edge, and n=1 all limit it. The replication is of **identifiability** (flat→peaked, cross-fold
τ_Ca consistency, clear transients), **not** of strong predictive calcium forecasting.

## Evidence level & honest limits
**`held_out_biological_prediction` on REAL human-organoid data** (stronger than synthetic NI04 where
it replicates), but:
- **n = 1 session, 4 stim trains** — small; no overclaiming from n=1.
- **Electrode / imaging-voxel resolution, NOT single neurons; organoid, NOT native cortex.**
- MEA unit labelled "volts" is really **µV**; calcium `imaging_rate` attr (1.0 Hz) is wrong → the
  **~15.2 Hz timestamps** were used.
- Calcium **raw/unsegmented** → ROIs constructed here (stim-responsive + field mean).
- The fitted **τ_Ca is the EFFECTIVE OPTICAL Ca decay** — intrinsic Ca buffering **convolved with the
  GCaMP8s indicator off-kinetics** — **not** NI04's pure intrinsic τ_Ca. Its ~1 s value is in the
  plausible GCaMP8s-convolved range but should not be read as a bare biophysical Ca time constant.
- Stim **artifact blanked** (~0.55–1.0 s) → the transient's **rising edge is partly unobserved**;
  the fit is dominated by the **decay**, which is what τ_Ca governs.
- "Electrical alone cannot identify τ_Ca" is **partly structural** (τ_Ca is absent from the electrical
  likelihood), so the informative real-data content is squarely the **(B) +calcium** side — which is
  where identifiability and cross-fold consistency are demonstrated.

## Reproduce
```bash
.venv/bin/python experiments/EXP-HUM08/exp_hum08_ca_identifiability.py
```
Streaming extraction (~6 min, 667 HTTP range requests) is cached to
`experiments/EXP-HUM08/extracted_traces.npz` (derived traces only — **not committed, not raw data**);
re-runs reuse the cache and only refit.
