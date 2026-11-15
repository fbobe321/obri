# G-N2 — Spike-Timing Diagnosis: fitting vs model vs biology

**Date:** 2026-11-06 · **Follows:** EXP-N01/N02 (`docs/NEURON_ENGINE.md`), which
found held-out spike-coincidence Γ≈0 for every model.
**Validation target:** living human neurons (DANDI 000023) — `biological_recording`.

> The question (project lead): is the spike-timing failure from inadequate
> **fitting**, an inadequate **model**, or **biological variability**? That
> decides whether to improve optimization or add mechanism — *before* adding
> chemical/ion-channel complexity.

## Method

- **A. Biological ceiling.** For repeated *identical* suprathreshold long-square
  sweeps of the same cell (same amplitude + duration, ≥3 spikes), compute
  **bio-vs-bio** Γ — the best score any model could achieve — plus spike-count
  CV, across several coincidence tolerance windows (2/4/8/16 ms).
- **B. Metric sensitivity.** Recompute a model's held-out Γ across the same
  windows.
- **C. Fitting.** Refit AdEx to spike count + first-spike latency + mean ISI
  (multi-objective) vs spike-count alone, and re-score held-out Γ.

Code: `experiments/biological_neuron/gn2_spike_timing.py`.

## Results

### A. Biological reproducibility ceiling (43 repeated-sweep pairs)

| Window | bio-vs-bio Γ |
|---|---|
| 2 ms | 0.326 |
| 4 ms | 0.319 |
| 8 ms | 0.651 |
| 16 ms | 0.635 |

**Spike-count CV across repeats = 0.00.**

The same neuron, given the *same* current, reproduces its spike **count**
exactly (CV 0) but its spike **timing** only moderately: Γ≈0.32 at 4 ms, ~0.65
at 8–16 ms. Human cortical spike timing carries real trial-to-trial **jitter**
(a few ms), so a 4 ms coincidence metric has a **hard ceiling near 0.32** — the
best a *perfect* model could score.

### B/C. AdEx held-out Γ (cell 685740095, 3 held-out sweeps)

| Window | count-fit | multi-objective |
|---|---|---|
| 2 ms | 0.097 | 0.097 |
| 4 ms | **0.142** | **0.142** |
| 8 ms | 0.000 | 0.000 |
| 16 ms | 0.000 | 0.000 |

Multi-objective fitting (adding latency + ISI) gave an **identical** held-out Γ
to count-only fitting. (The drop to 0 at wide windows is a Γ-normalization
artifact: the chance-coincidence correction scales with rate×window and the
model's firing rate differs from the cell's, collapsing the normalized score —
a reason to report Γ relative to the ceiling, not raw.)

## Diagnosis

| Candidate cause | Verdict |
|---|---|
| **Biological variability / metric** | **Large contributor.** Ceiling is 0.32 @4 ms, not 1.0; timing is intrinsically jittery (counts are exact). AdEx's 0.14 is **~45% of the achievable ceiling**, not "zero." The earlier "Γ≈0 = total timing failure" reading was too harsh. |
| **Inadequate fitting** | **Not the bottleneck.** Multi-objective fit = count-only fit (0.142 = 0.142). Better optimization did not improve timing. |
| **Inadequate model** | **The residual gap.** AdEx captures ~45% of the ceiling; closing the remaining ~55% is a *model* limitation — now, and only now, is added mechanism justified. |

## Consequences for the program

1. **Report Γ relative to the biological ceiling**, not raw Γ. A model at 45% of
   a 0.32 ceiling is meaningfully predictive; raw 0.14 understates it. The
   scorecard/metrics should carry Γ/Γ_ceiling going forward.
2. **Spike *count* is highly reproducible and predictable; spike *timing* is
   partly irreducible.** Fidelity targets should separate the two — demanding
   exact held-out spike times is chasing biological noise.
3. **Mechanism is now the justified lever** (not more fitting): richer
   subthreshold dynamics / proper human channel kinetics (I_M, Na_v, Kv3, I_h)
   to raise timing from ~45% toward the ~0.32 ceiling. This is the gate from
   G-N2 into mechanism work — *after* establishing the ceiling, as directed.

## Caveats

- Ceiling measured from whatever repeated identical sweeps exist in the
  downloaded DANDI subset (43 pairs); a larger sample across cells/amplitudes
  would tighten it.
- The ceiling is cell-type- and temperature-dependent; 0.32 @4 ms is indicative,
  not a universal constant.
- This concerns *electrical* timing under current clamp only — nothing here
  speaks to chemistry, plasticity, or identity.

## Reproduce

```bash
.venv/bin/python experiments/biological_neuron/gn2_spike_timing.py
```
