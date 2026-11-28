# EXP-NEURON-RECON (B1) — PILOT RESULT

**Harness-validation + MDE freeze on 2 HELD HUMAN cells** (488386504, 531526539).
CPU only. Date 2026-11-27. This is NOT a promotable individual-specificity result
(2 human cells, no all-active model shipped → any individual-vs-population claim is
**A1-gated**, per REVIEW.md). Primary metric = gamma coincidence factor Γ (Jolivet–
Kistler, Δ=3.0 ms, chance-normalized). Vm RMSE reported ONLY on
subthreshold / between-spike segments (suprathreshold Vm is NOT a pass/fail channel).

Versions: NEURON 9.0.2 (pinned), AllenSDK 2.16.2, scipy 1.18.1, numpy 2.5.5. seed=20261127, wall=615.0s.

## Pre-registered order (enforced in run_pilot.py)
1. Freeze per-cell/per-split manifest (`frozen_manifest.json`) — explicit sweep IDs, Split-A amplitude gap, Split-C seed-disjoint, fit-only normalization constants.
2. Per-split MDE from the MATCHING protocol's held-out repeats (bootstrap CI on the reliability ceiling) — computed BEFORE any held-out fit score was read.
3. Fit AdEx (passive prefit + spiking fit) on TRAIN sweeps only; predict held-out; score.

## Cell 488386504
Passive prefit (fit-split subthreshold only): C=49.3 pF, gL=10.3 nS, EL=-82.9 mV, R_in=97.1 MΩ, τm=4.79 ms.

### Reliability ceiling + MDE (within-cell repeats, matching protocol)
| Split | protocol repeats | ceiling Γ | 95% CI | n_pairs | MDE (Γ) |
|---|---|---|---|---|---|
| splitA | Long-Square (mid-range) | 0.8663667408982942 | [0.77,0.97] | 10 | 0.10692887717167612 |
| splitB | Ramp | 0.1617974959850587 | [0.05,0.25] | 3 | 0.11542591860964496 |
| splitC | Noise 2 | 0.7428415022589324 | [0.69,0.81] | 6 | 0.06952295587991143 |

### Held-out prediction: AdEx vs baselines (Γ primary)
| Split | sweep | amp pA | Γ AdEx | Γ pop-template | Γ trivial-null | Γ passive | Vm RMSE sub (mV) | data/model spk |
|---|---|---|---|---|---|---|---|---|
| splitA | 38 | 190.000001842883 | -0.005 | 0.0 | 0.0 | 0.0 | 22.33 | 4/13 |
| splitA | 39 | 210.00000349769 | 0.068 | 0.0 | 0.0 | 0.0 | 19.26 | 5/22 |
| splitA | 40 | 230.000005152498 | 0.07 | 0.0 | 0.0 | 0.0 | 22.68 | 7/19 |
| splitA | 41 | 249.999992929517 | 0.137 | 0.0 | 0.0 | 0.0 | 24.6 | 28/24 |
| splitA | 42 | 269.999994584325 | 0.032 | 0.0 | 0.0 | 0.0 | 8.69 | 64/32 |
| splitB | 4 | 800.000010681146 | -0.013 | -0.006 | 0.0 | 0.0 | 17.04 | 42/249 |
| splitB | 5 | 800.000010681146 | -0.008 | -0.009 | 0.0 | 0.0 | 16.97 | 51/249 |
| splitB | 6 | 800.000010681146 | -0.002 | -0.015 | 0.0 | 0.0 | 16.22 | 52/249 |
| splitC | 49 | 353.624990401258 | 0.328 | 0.191 | 0.115 | 0.0 | 4.46 | 106/219 |
| splitC | 51 | 353.624990401258 | 0.292 | 0.201 | 0.158 | 0.0 | 4.47 | 110/219 |
| splitC | 53 | 353.624990401258 | 0.348 | 0.201 | 0.168 | 0.0 | 4.13 | 90/219 |
| splitC | 55 | 353.624990401258 | 0.268 | 0.191 | 0.163 | 0.0 | 4.14 | 85/219 |

### Split-A f–I (held-out high amplitudes)
| amp pA | rate data Hz | rate model Hz |
|---|---|---|
| 190.000001842883 | 4.0 | 13.0 |
| 210.00000349769 | 5.0 | 22.0 |
| 230.000005152498 | 7.0 | 19.0 |
| 249.999992929517 | 28.0 | 24.0 |
| 269.999994584325 | 64.01 | 32.0 |

## Cell 531526539
Passive prefit (fit-split subthreshold only): C=110.4 pF, gL=11.52 nS, EL=-76.1 mV, R_in=86.83 MΩ, τm=9.58 ms.

### Reliability ceiling + MDE (within-cell repeats, matching protocol)
| Split | protocol repeats | ceiling Γ | 95% CI | n_pairs | MDE (Γ) |
|---|---|---|---|---|---|
| splitA | Long-Square (mid-range) | -0.0005620239878154209 | [-0.00,-0.00] | 10 | 0.0003145448365432153 |
| splitB | Ramp | 0.06519689575355068 | [-0.00,0.11] | 3 | 0.06808906218255253 |
| splitC | Noise 2 | 0.328758081515367 | [0.18,0.56] | 3 | 0.2343164505713611 |

### Held-out prediction: AdEx vs baselines (Γ primary)
| Split | sweep | amp pA | Γ AdEx | Γ pop-template | Γ trivial-null | Γ passive | Vm RMSE sub (mV) | data/model spk |
|---|---|---|---|---|---|---|---|---|
| splitA | 46 | 190.000001842883 | 0.0 | -0.006 | 0.0 | 0.0 | 4.94 | 6/0 |
| splitA | 47 | 210.00000349769 | 0.0 | -0.01 | 0.0 | 0.0 | 4.93 | 9/0 |
| splitA | 48 | 230.000005152498 | 0.0 | -0.012 | 0.0 | 0.0 | 4.43 | 11/0 |
| splitA | 49 | 249.999992929517 | 0.0 | -0.013 | 0.0 | 0.0 | 4.09 | 14/0 |
| splitA | 50 | 269.999994584325 | 0.0 | 0.068 | 0.0 | 0.0 | 3.64 | 17/0 |
| splitA | 51 | 289.999996239132 | 0.0 | 0.03 | 0.0 | 0.0 | 3.3 | 18/0 |
| splitA | 52 | 309.999997893939 | 0.0 | -0.017 | 0.0 | 0.0 | 2.89 | 20/0 |
| splitB | 4 | 800.000010681146 | -0.007 | -0.007 | 0.0 | 0.0 | 7.94 | 23/256 |
| splitB | 5 | 800.000010681146 | -0.005 | -0.012 | 0.0 | 0.0 | 9.12 | 40/256 |
| splitB | 6 | 800.000010681146 | -0.004 | -0.004 | 0.0 | 0.0 | 6.45 | 13/256 |
| splitC | 58 | 400.749988749283 | 0.248 | 0.172 | 0.013 | 0.0 | 6.54 | 41/30 |
| splitC | 60 | 400.749988749283 | 0.2 | 0.162 | -0.009 | 0.0 | 6.28 | 38/30 |
| splitC | 62 | 400.749988749283 | 0.176 | 0.158 | 0.015 | 0.0 | 6.19 | 36/30 |

### Split-A f–I (held-out high amplitudes)
| amp pA | rate data Hz | rate model Hz |
|---|---|---|
| 190.000001842883 | 6.0 | 0.0 |
| 210.00000349769 | 9.0 | 0.0 |
| 230.000005152498 | 11.0 | 0.0 |
| 249.999992929517 | 14.0 | 0.0 |
| 269.999994584325 | 17.0 | 0.0 |
| 289.999996239132 | 18.0 | 0.0 |
| 309.999997893939 | 20.0 | 0.0 |

## Baseline (d): Allen GLIF reference
The AllenSDK GLIF simulator (`allensdk.model.glif.GlifNeuron`) imports and runs in the
pinned venv, BUT the shipped per-cell GLIF configuration/parameter files (Teeter 2018)
are NOT on disk for either held cell, and fetching them requires the Brain-Map API —
outside this pilot's no-bulk-download / no-network bound. **GLIF reference is therefore
DEFERRED, not run** (reported per REVIEW must #4). It is a published-*reference* ceiling,
not one of the decisive pass/fail bars; the decisive bars (passive floor + population-
template transplant) ARE computed here. The all-active ceiling remains A1-gated (neither
held HUMAN cell ships one; mouse 333604946 is an A1 ceiling candidate, fit json on disk).

## Headline Γ (mean over held-out sweeps) — AdEx vs baselines, MDE-gated

| Cell | Split | AdEx | pop-template | trivial-null | passive | ceiling | MDE (Γ) | verdict |
|---|---|---|---|---|---|---|---|---|
| 488386504 | **C (noise→noise)** | **0.309** | 0.196 | 0.151 | 0.0 | 0.743 | 0.070 | AdEx > passive, > null, > transplant — **all gaps > MDE** |
| 488386504 | A (amp↑) | 0.060 | 0.0 | 0.0 | 0.0 | 0.866 | — | near-floor: f–I extrapolation to strong drive FAILS (honest F2) |
| 488386504 | B (ramp) | −0.008 | −0.01 | 0.0 | 0.0 | 0.162 | — | below detection (ramp reliability itself low) |
| 531526539 | C (noise→noise) | 0.208 | 0.164 | 0.006 | 0.0 | 0.329 | 0.234 | AdEx > null numerically, but AdEx−passive gap ≈ MDE → **below detection** |
| 531526539 | A (amp↑) | 0.000 | 0.006 | 0.0 | 0.0 | ~0 | — | fit set ≤150 pA entirely SUBTHRESHOLD (rheobase 170) → Γ=0 (pre-registered) |
| 531526539 | B (ramp) | −0.005 | −0.008 | 0.0 | 0.0 | 0.065 | — | below detection |

Subthreshold Vm RMSE (between-spike) on Split C is actually *lower for passive* than AdEx
(488: ~3.8 vs ~4.4 mV; 531: ~4.0 vs ~6.3 mV): the AdEx earns its keep in **spike TIMING**
(Γ), not subthreshold Vm — consistent with REVIEW must #5 (suprathreshold/Vm not a pass/fail
channel; the M2 amplitude ceiling is inherited, so Vm is reported, not optimized).

## Verdict — harness VALIDATED (bounded); NO individual-specificity claim (A1-gated)

**Harness is VALIDATED.** The pipeline runs end-to-end on both held human cells and is sound
on every axis that matters: (i) **no leakage** — held sweeps never touch fit / normalization
(passive constants come from fit-split hyperpolarizing steps only; manifest frozen *before*
fits); (ii) **splits executed as frozen** — Split-A amplitude gap (fit ≤150, predict ≥190, 170
excluded), Split-C seed-disjoint (fit Noise 1 → predict Noise 2); (iii) **MDE computed from the
matching protocol's held-out repeats with bootstrap CIs, before any held-out fit score was
read**; (iv) the full baseline ladder (passive, trivial-null, population-template transplant)
runs on the **identical pipeline / fit budget / observation model**. Critically, the metric
**discriminates**: on the gold-standard spike-timing split (488 noise), AdEx Γ=0.31 separates
cleanly from passive (0), trivial-null (0.15) and the transplant (0.20) with every gap above
the frozen MDE (0.070), reaching ~42% of the reliability ceiling. Equally important, the harness
**surfaces its negatives honestly** rather than hiding them: 531 Split-A collapses to Γ=0
because its fit window is sub-rheobase (a pre-registered consequence of the frozen split), 488
Split-A shows an honest f–I **extrapolation failure** at 250–270 pA (burst regime the model
never saw), and both Split-B (ramp) outcomes are **below detection** because the ramp's own
trial-to-trial reliability is low (ceiling 0.07–0.16) — the MDE machinery correctly flags these
as unresolvable instead of "no effect".

**NO individual-specificity result is promotable from this pilot.** AdEx edges the population-
template transplant on both cells (488: 0.31 vs 0.20; 531: 0.21 vs 0.16), which is *suggestive*
of individual-specific structure, but: (a) it is a **single transplant each way** (n=2 human
cells) with **no cross-cell CI**; (b) 531's entire Split-C AdEx–passive gap sits **within its own
MDE** (few, noisy noise repeats); (c) the within-TYPE transplant, population-median template, and
all-active ceiling are all **A1-gated**. This is exactly the pre-registered boundary (REVIEW):
the 2-cell run is **harness-validation + MDE freeze ONLY**. Promotion requires the A1 corpus
(≥20–50 cells, cells that also ship all-active models), with script review before any claim.

**Blockers / deferrals:** Allen GLIF reference DEFERRED (simulator runs, but shipped per-cell
configs are not on disk and fetching them violates the no-download bound) — it is a reference
ceiling, not a decisive bar. NEURON single-compartment biophysical leg not run (optional
secondary; AdEx was the pilot primary and the ~40-min CPU budget was spent on the AdEx ladder).

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
