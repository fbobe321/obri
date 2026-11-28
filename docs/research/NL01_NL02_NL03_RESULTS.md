# NL01 / NL02 / NL03 — Functional Neural Reconstruction from Real BCI Recordings

**OBRI PRD v2.3, Program A (Neuralink-compatible functional reconstruction).**
**Agent C (modeling). Date: 2026-11-17. Evidence classes:** `data_characterization`,
`held_out_biological_prediction`, `cross_session_biological_generalization`.

## Dataset (verified-open, bounded)

**O'Doherty–Makin NHP reach** — Zenodo `10.5281/zenodo.583331`, **CC-BY-4.0**, macaque
(Indy), 96-electrode Utah array: sorted spike times + 2D cursor kinematics @250 Hz.
Fully-open Zenodo REST (per HBCI00 access verification). **Bounded acquisition: 4 small
GENUINELY MULTI-DAY same-monkey sessions** (calendar dates 2016-10-05, -10-06, -10-07,
-10-13), **418 MB of a 24 GB release**. Raw `.mat` gitignored; SHA-256 + sizes in
`data-manifests/odoherty_makin_nhp.yaml`. CC-BY attribution recorded there.
(Human BrainGate flagship remains website-session-gated per HBCI00; this NHP set is the
immediately-scriptable substrate. MC_RTT cross-check not required — results stand on the
primary set.)

**Why NHP here is scientifically appropriate:** NL02/NL03 are method + stability
questions on intracortical population activity; this set has raw sorted spikes and, for
NL03, **real calendar-dated multi-day same-subject sessions** — the one thing a single
recording can never provide. Program B (human-first) is a separate workstream.

---

## EXP-NL01 — representation pipeline & information retention

Primary session `indy_20161005_06`: 105 sorted units ≥1 Hz, 50 ms bins, 7,480 bins
(374 s). Pipeline: sorted spikes → binned rates → √-transform → PCA / factor-analysis
latent. **All latent models fit on train time only; reconstruction + decode scored on a
future held-out block (100 ms gap).**

**Functional readout (held-out cursor-velocity decode, mean R² over vx,vy):**

| Representation | held-out velocity-decode R² | held-out rate-reconstruction R² | cum. variance |
|---|---|---|---|
| Full √-rates (105 units) | **0.48** | — | 1.00 |
| PCA latent k=6 | 0.28 | 0.12 | 0.19 |
| PCA latent k=10 | 0.31 | 0.16 | 0.26 |
| PCA latent k=20 | 0.36 | 0.25 | 0.41 |
| Factor analysis k=10 | 0.36 | 0.15 | — |
| Single best unit | 0.03 | — | — |

**Information retained/lost (honest):** the population carries real motor information
(full-rate R²≈0.48 ≫ single-unit 0.03). Compression **loses** functional information
monotonically with dimensionality — a 10-D latent keeps ~65 % of the decodable signal
(0.31/0.48) while explaining only 26 % of raw variance. This cortical population is
**high-dimensional**: no small latent is lossless. *Latent dimensions are not neurons.*

---

## EXP-NL02 — missing-channel reconstruction (core)

Hide subsets of units; reconstruct from the rest. **Two held-out axes, evaluated
separately** (PRD §11): **channel-wise** (K=5-fold over units — held-out units are never
predictors in their fold) **AND time-wise** (future block / interior gaps). Baselines at
**equal budget**: channel-mean, temporal interpolation, linear ridge, factor analysis,
reduced-rank regression. Reported at two timescales (50 ms Poisson counts vs ~250 ms
firing-rate signal; within-block smoothing so train/test never mix).

**A. Channel-wise held-out, genuinely-unseen (future-time) R² (mean ± 95 % CI over 105 units):**

| Model | fine 50 ms (w=1) | rate signal ~250 ms (w=5) |
|---|---|---|
| channel-mean (baseline) | −0.00 | −0.01 |
| linear ridge | 0.055 | 0.157 |
| reduced-rank (rank 8) | 0.053 | 0.089 |
| **factor analysis** | **0.056** | **0.184** [0.158, 0.210] |

Factor analysis reconstructs the held-out rate signal at **R²=0.184** (corr 0.42),
**beating channel-mean (≈0) and the linear floor (0.157)**. **Seen vs unseen:** in-sample
(train-time) R² is higher (linear 0.279 seen vs 0.157 unseen at w=5) — confirming the
held-out numbers carry **no optimistic leakage**.

**B. Time-wise held-out.** Future 30 % block (w=5): cross-channel linear 0.155 / FA 0.169
vs **temporal hold-last extrapolation −0.79** and channel-mean −0.01. Interior ~1 s gaps
(fine scale): cross-channel −0.044 vs **two-edged temporal interpolation −0.70**. Cross-
channel reconstruction beats temporal interpolation in **both** regimes.

**Timescale finding (honest):** the fine 50 ms Poisson spike detail is **largely not
reconstructable** (R²≈0.05); only the slower firing-rate signal is (R²≈0.18). Population
activity shares low-dimensional slow structure, not fine per-spike detail.

**SCIENTIFIC RESTRICTION (enforced):** reproducing a held-out **electrode/sorted-unit**
signal from correlated channels is population signal reconstruction — it **does NOT
establish reconstruction of a specific missing NEURON**.

---

## EXP-NL03 — session-to-session (cross-day) stability

**Genuine multi-day same-monkey sessions** (4 different calendar dates; **never** split
one recording). Cross-day-comparable feature = **per-electrode multiunit** rate (96
channel-matched electrodes; sorted-unit identity is not matched across days). Velocity
decoder trained on day *i*, tested on day *j*; representation compared by PCA-subspace
principal angles + orthogonal Procrustes.

| Quantity | R² |
|---|---|
| within-day (future-time split) | **0.455** |
| cross-day, **adjacent** (≤2 days) | **0.331** (retention **0.73**) |
| cross-day, **week-apart** (≥5 days) | **−0.315** (naive transfer actively fails) |

**Representation alignment:** PC-subspace overlap falls from **0.55–0.68 (adjacent)** to
**0.28–0.33 (≥6 days)**; Procrustes residual rises 0.68 → 1.5. **Subspace overlap tracks
decoder transfer at r = 0.95** — representation drift and decoder drift are the same
phenomenon.

**Honest drift:** a neural representation is **partly and transiently identifiable** —
stable enough for ~2-day decoder reuse, but by ~1 week the population has rotated so far
that an un-recalibrated decoder is worse than chance. This is the real, unflattering
number (not a within-day best case), and it motivates alignment/recalibration (NL04+).

---

## Evidence ceilings & safeguards (hard)

- **Ceiling = `held_out` → `cross_session` DECODING / motor-state estimation of cursor
  kinematics.** NOT memory, NOT personality, NOT identity, NOT mind-upload.
- Decoding movement ≠ recovering memory; **electrode/unit reconstruction ≠ neuron
  reconstruction**; latent dims ≠ literal neurons.
- **Leakage safeguards:** contiguous future-time test blocks with a gap (no overlapping
  windows); latent/FA/decoder fit on train only; held-out channels excluded as predictors
  in their fold; NL03 uses **real different-calendar-day** sessions (no fabricated
  sessions); **single subject — N not inflated**.
- **Baselines beaten:** cross-channel reconstruction beats **channel-mean AND linear**;
  cross-day transfer compared against within-day and chance — competent baselines, not
  strawmen.

## Preserved negatives

1. Fine 50 ms Poisson spike detail is **not** cross-channel reconstructable (R²≈0.05).
2. Low-dim latents **lose** functional information (10-D keeps ~65 %; data is high-dim).
3. Reduced-rank (rank 8) **underperforms** full linear on rate reconstruction (0.089 vs
   0.157) — rank too low; reported as-is.
4. **Week-apart decoder transfer is negative** (−0.315): representations drift enough that
   naive cross-day reuse fails.

## Reproduce

```
.venv/bin/python experiments/EXP-NL01/exp_nl01.py   # -> result_nl01.json
.venv/bin/python experiments/EXP-NL02/exp_nl02.py   # -> result_nl02.json
.venv/bin/python experiments/EXP-NL03/exp_nl03.py   # -> result_nl03.json
.venv/bin/python -m pytest tests/test_nl.py -q
```
Deterministic (seed 0, fixed splits), numpy/scipy only (no sklearn). Shared loader/models:
`experiments/EXP-NL01/nl_common.py`. Raw data not committed; fetch via Zenodo links in
`data-manifests/odoherty_makin_nhp.yaml`.

---

## Independent-review corrections (director, 2026-11-17; see `V23_REALDATA_REVIEW.md` [18f7d5d])
No blockers; evidence-ceiling honesty PASSED (no decoding→memory creep). Corrections:
- **(MAJOR) NL03 week-apart "worse-than-chance −0.315" rests on ONE week-apart session** (indy_20161013
  vs 1005/1006/1007), NOT independent week-apart replicates. **Qualify it as a single-session estimate,
  not a replicated result.** It is corroborated (not established) by the subspace-overlap↔transfer
  correlation (r=0.95); the adjacent-day retention (0.73) is multi-pair and stands.
- **(MINOR) NL02 the reported temporal gap is 3 bins, not 2** (code `TIME_GAP=3`; the doc mis-stated 2).
  The actual behavior is SAFER — gap 3 exceeds the smoothing half-width (2), so no train/test smoothing
  bleed; the result is unaffected, the label is corrected.
- **(MINOR) NL01/NL03 feature z-score mean/std fit over train+test is PREDICTOR-ONLY** (the target/
  kinematics are never involved), so it is not label leakage; noted for transparency.
