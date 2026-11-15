# OBRI-RC-HUMAN-CALCIUM — recover the calcium-identifiable τ_Ca from real human-organoid calcium

**Date:** 2026-11-13 · **Track:** human cortical (Functional-Data) · **Tier:** 5 (biological) ·
**Builds on:** EXP-NI04 (synthetic τ_Ca identifiability) + EXP-HUM08 (real-data replication) ·
**Spec:** `docs/OBRI_RC_SPEC.md` (three-level scoring, null + baseline, no collapsed score).
**Artifacts:** `obri_rc/tasks_human_calcium.py`, `experiments/EXP-BM-HUMAN-CALCIUM/`
(`prep_traces.py`, `run_benchmark.py`, `prep_traces.npz`, `scorecard.json`),
`tests/test_obri_rc_human_calcium.py`.

## What this task scores
Does a candidate **recover the calcium-identifiable mechanism — the effective optical calcium
decay τ_Ca — from real human-organoid calcium**, or does it only match the electrical / firing
summary? The task packages the EXP-HUM08 result into a scored OBRI-RC benchmark that
**discriminates** those two cases.

### Grounding
- **EXP-NI04 (synthetic):** τ_Ca is **UNIDENTIFIABLE from the electrical spike train** (it
  trades off with the SK conductance g_SK) but **recoverable from optical calcium**.
- **EXP-HUM08 (real, n=1 organoid):** on DANDI **001850 Exp11** (`ses-20260216T154348`) — the
  one human-organoid session with **simultaneous MEA electrical + GCaMP8s calcium** of the same
  circuit on one clock — τ_Ca is flat/unidentifiable from the electrical recording yet becomes
  **identified once calcium is observed**: **τ̂_Ca ≈ 1.06 s, CI95 [0.70, 1.50] s**, consistent
  across leave-one-train-out folds (CV 0.10), carried by robust stim-locked calcium transients
  (STA SNR ≈ 8, 4/4 trains).

## Design
A latent **population drive** `r(t)` (the electrical observable: MEA population MUA power,
stim-windowed, artifact-blanked) drives the **calcium** `C(t) = b + g·(r ⊛ k_{τ_Ca})(t)`, where
`k` is a causal GCaMP8s double-exponential kernel `exp(-s/τ_Ca) − exp(-s/τ_on)` with `τ_on = 30 ms`
**fixed** and `τ_Ca` **free**. Given τ_Ca, `(g, b)` are closed-form least squares.

- **PUBLIC:** the stim-locked GCaMP8s **dF/F trace** (stim-responsive ROI) + the drive `r(t)` +
  the **forward-model structure** (`τ_on`, kernel form, τ_Ca grid), for the **training** stim
  trains only.
- **PRIVATE/reference:** the identifiable **τ_Ca** recovered in HUM08, **with its uncertainty**
  (the CI, not a bare point). Candidates never receive it and are never initialized from it.

The 4 stim trains are split **train = {25 s, 55 s}**, **E1 held-out = 85 s**, **E2 held-out =
115 s** (disjoint; no repeats).

### Three levels (never collapsed)
| level | what it measures | how |
|---|---|---|
| **E1 Output** | reproduce a **held-out** train's calcium transient | corr / nRMSE vs observed dF/F, vs a resting-level null |
| **E2 Functional** | predict a **different** held-out train (a genuinely novel segment, not an E1 repeat) | corr / nRMSE |
| **E3 Mechanistic** | recover **τ_Ca within the HUM08 CI** — the identifiability payload | credit **only because calcium makes τ_Ca identifiable**; electrical-only ⇒ `not_evaluable` (NI04), never 0 |

## Null + baselines (the discriminator)
- **null-calcium** — resting dF/F level, no transient (the E1/E2 floor).
- **electrical-only** — recovers the firing/drive summary and fits the calcium *amplitude*,
  but τ_Ca is absent from the electrical likelihood (NI04) → reports **no** kinetic mechanism →
  **E3 `not_evaluable`**. The modality-gap control.
- **calcium-fit** — profiles τ_Ca on the calcium channel (the HUM08 method) → **recovers τ_Ca**
  → earns E3 when it lands within the HUM08 CI.

### Scorecard (`experiments/EXP-BM-HUMAN-CALCIUM/scorecard.json`)
| candidate | E1 corr | E2 corr | E3 (τ_Ca) |
|---|---|---|---|
| null-calcium | +0.00 | +0.00 | `not_evaluable` (no mechanism) |
| electrical-only | **+0.52** | **+0.43** | **`not_evaluable`** — τ_Ca not identifiable from electrical (NI04) |
| calcium-fit | **+0.61** | **+0.52** | **τ̂_Ca ≈ 0.75 s → within HUM08 CI [0.70, 1.50]** ✔ |

**Does it discriminate τ_Ca recovery? YES.** E3 cleanly separates the two: the electrical-only
model matches the electrical/firing summary (nonzero E1/E2 correlation — the drive shape carries
it) but is **`not_evaluable` at E3**, while the calcium-fitting model **recovers τ_Ca within the
HUM08 CI**. Calcium kinetics also modestly improve the held-out transient **shape** (E1/E2 corr).
`discriminates_tauCa_recovery = true`.

## Honest scope & evidence level
- **Evidence:** `held_out_biological_prediction` on **REAL human-organoid** data, **n = 1
  session, 4 stim trains** → **qualified**. Biological ≠ synthetic ground truth; no overclaiming
  from n=1.
- **E3 is BIOLOGICAL identifiability credit** — τ_Ca is *independently measured* from the calcium
  channel (PRD §5.3, T5: E3 credit only for independently measured mechanisms), qualified by the
  HUM08 **uncertainty**. It is **not** a synthetic true parameter and **not** tied to unknown
  connectivity.
- τ_Ca is the **effective optical** Ca decay (intrinsic buffering convolved with GCaMP8s
  off-kinetics), not a bare intrinsic time constant.
- Single-train held-out **point** prediction is weak (HUM08: nRMSE ≈ 1, R² ≤ 0, Pearson ~0.36);
  the discriminating E1/E2 metric is transient-**shape correlation**, and the decisive
  discriminator is **E3**.
- **Streaming only, no bulk download:** the committed `prep_traces.npz` (~11 KB) is a tiny
  derived trace built by reusing the HUM08 extraction (the raw 757 MB NWB is read via bounded
  HTTP range requests only, and only if the HUM08 cache is absent). Human params kept separate
  from fly (PRD v2.0).
- **Integrity:** `leakage_check` verifies the private τ_Ca / its CI never appear in public data
  (no init from truth) and that the held-out trains are disjoint from training.

## Reproduce
```bash
# 1. derive the small committed calcium trace (reuses the HUM08 extraction; no bulk download)
.venv/bin/python experiments/EXP-BM-HUMAN-CALCIUM/prep_traces.py
# 2. score the three candidates -> scorecard.json
.venv/bin/python experiments/EXP-BM-HUMAN-CALCIUM/run_benchmark.py
# 3. tests
.venv/bin/python -m pytest tests/test_obri_rc_human_calcium.py -q
```
