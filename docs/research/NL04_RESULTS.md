# NL04 — Functional Checkpoint Recovery / Cross-Day Decoder Stabilization

**OBRI PRD v2.3, Program A (Neuralink-compatible functional reconstruction), §3.3 NL04.**
**Agent C (modeling). Date: 2026-11-17. Evidence class:** `cross_session_biological_generalization`.

## Question

NL03 found naive cross-day decoder transfer FAILS week-apart (R² negative; qualified as a
single-session estimate) and representation drift tracks decoder drift (r=0.95). The
Neuralink audit surfaced the **latent-alignment family** (Degenhart 2020,
`10.1038/s41551-020-0542-9`; NoMAD / Karpowicz 2025, `10.1038/s41467-025-59652-y`) that
restores a **fixed** decoder across days with little/no recalibration. **NL04 tests whether
a stabilization checkpoint recovers the gap.**

## Checkpoint

A velocity decoder is trained on **day-0** (`indy_20161005_06`) and serialized as three parts:

- **session-INDEPENDENT latent params** = the decoder `{W0 (lagged ridge), zmu0, zsd0}` that
  maps a **standardized day-0 latent → cursor velocity**. Never refit in the frozen/aligned
  regimes.
- **session-DEPENDENT observation params** = `{mu0 (feature mean), V0 (day-0 PCA subspace,
  96×10)}` mapping 96-channel neural observations → the latent. These **drift** across days;
  alignment re-estimates them from new-day neural data.
- **uncertainty** = within-day held-out decode **R²=0.326** [95% CI 0.30, 0.35].

Feature = per-electrode **multiunit** rate (96 channel-matched electrodes) — the only
cross-day-comparable representation (sorted-unit identity is not matched across days), same
as NL03. √-rate, 250 ms-scale smoothing, 10-D PCA latent, lagged ridge. Deterministic (seed 0).

## Four transfer regimes (kept distinct), scored on held-out new-day time

Later days: `indy_20161006` (1 d), `indy_20161007` (2 d), `indy_20161013` (8 d, week-apart).
New-day split = first 50 % **calibration** / last 50 % **held-out eval** (3-bin gap). All
regimes scored on the **same held-out eval block**; alignment & calibration fit on the
calibration window only.

| day-pair | days | **1 FROZEN** (floor) | **2 ALIGNED** unsup. (0 labels) | 2b SC-affine (frozen dec., ~600 lab) | 2c SC-relearn-output (~600 lab) | **3 FULL** retrain (ceiling) |
|---|---|---|---|---|---|---|
| →20161006 | 1 | 0.267 [0.23, 0.30] | **0.275** [0.24, 0.31] | 0.170 | 0.172 | 0.330 [0.30, 0.36] |
| →20161007 | 2 | 0.130 [0.09, 0.17] | **0.284** [0.25, 0.32] | 0.258 | 0.231 | 0.361 [0.33, 0.39] |
| →20161013 | **8** | **−0.148** [−0.20, −0.10] | **−0.371** [−0.45, −0.30] | 0.074 | **0.288** [0.25, 0.32] | 0.378 [0.35, 0.41] |

- **4 SUBJECT-INDEPENDENT transfer — DATA-BLOCKED** (single subject, monkey Indy; a second
  subject is not available in the authorized set). **Not faked, not inflated.**
- Controls (all day-pairs): predict-the-mean velocity **chance floor R² ≈ 0** (≤ 0.05);
  NL03-style naive per-channel-z transfer reported alongside.
- CIs are time-bin bootstraps (2000 resamples) of the mean(vx,vy) R² on the held-out block.

## KEY verdict

**Does latent alignment recover the frozen→full-retrain gap?**

1. **UNSUPERVISED alignment (zero labels) recovers the gap for ADJACENT days, but NOT
   week-apart.** It recovers **~67 %** of the frozen→full gap at 2 days (0.130 → 0.284, near
   the 0.361 ceiling) and is a small positive at 1 day (already-good frozen). Mean adjacent
   gap recovered **+40 %**.
2. **Week-apart, unsupervised alignment FAILS — a preserved NEGATIVE.** It makes transfer
   *worse* (−0.148 frozen → −0.371 aligned). The rigid Procrustes subspace rotation is
   ill-posed when drift is large (NL03 subspace overlap ≈ 0.30 at ≥6 days): ~70 % of the
   week-apart top-10 subspace is genuinely new and cannot be recovered without labels.
3. **A SMALL supervised calibration rescues week-apart.** Reusing the checkpoint's
   day-0-anchored latent and **relearning only the k→velocity output map from ~600 labeled
   bins (~30 s)** converts the negative frozen transfer to **R²=0.288** — **83 % of the
   frozen→full gap** and **76 % of the full-retrain ceiling**. A frozen-decoder **affine-only**
   output correction (6 params) is **insufficient** week-apart (0.074): the week-apart
   failure is in the latent mapping, not merely an output rotation.

**One-line answer:** a stabilization checkpoint **recovers most of the week-apart gap**, but
**only with a short (~30 s) supervised recalibration** — unsupervised latent alignment alone
suffices for adjacent days and actively fails by a week, matching the NL03 drift.

## Evidence ceiling & honesty (hard)

- **Ceiling = cross_session DECODING / motor-state stabilization ONLY.** A stabilized decoder
  is **NOT** a reconstructed mind; latent dims ≠ neurons; decoding cursor velocity ≠ memory,
  identity, or upload.
- **Leakage safeguards (confirmed in `result_nl04.json`):** alignment uses **new-day NEURAL
  stats only** (no velocity labels), fit on the **calibration window only**; evaluation on a
  **held-out new-day block** with a 3-bin gap (no overlap); the small-calibration variant
  **states its label budget (600 bins)**; full-retrain never sees the eval window; frozen uses
  no new-day data; **genuine different-calendar-day** sessions; single subject — **N not
  inflated**; raw recordings gitignored (no bulk data committed).
- **Baselines:** frozen (floor) and full-retrain (ceiling) are competent, not strawmen; a
  predict-the-mean chance control (R² ≈ 0) and the NL03-style naive transfer are included.

## Preserved negatives

1. **Unsupervised latent alignment does NOT rescue week-apart transfer** (−0.148 → −0.371);
   it only helps adjacent days. Large drift breaks rigid subspace alignment.
2. **A frozen-decoder affine output correction is insufficient week-apart** (0.074 ≪ 0.378
   ceiling) — the drift is in the latent map, not the output.
3. **Small-calibration can underperform the full day-0 decoder on ADJACENT days** (1 d:
   0.170 vs 0.267 frozen): when transfer already works, ~600 labels is worse than reusing the
   full-data decoder — unsupervised alignment is the better choice there.
4. **Subject-independent transfer is DATA-BLOCKED** (single subject) — reported, not faked.

## Reproduce

```
.venv/bin/python experiments/EXP-NL04/exp_nl04.py        # -> result_nl04.json  (~18 s)
.venv/bin/python -m pytest tests/test_nl04.py -q
```

Deterministic (seed 0, fixed splits), numpy/scipy only. Reuses the frozen read-only loader/
models `experiments/EXP-NL01/nl_common.py` and the same genuine multi-day O'Doherty–Makin NHP
sessions (Zenodo `10.5281/zenodo.583331`, CC-BY-4.0; raw `.mat` gitignored, provenance in
`data-manifests/odoherty_makin_nhp.yaml`).
