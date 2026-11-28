# AJILE12 — Human ECoG cross-session move/rest decoding (EXP-AJILE12, PRD v2.3 Program B)

2026-11-17. First OBRI result on **real human intracranial** recordings. Deterministic; bounded
streaming (no bulk download). **Independent review required before any biological claim is accepted
(PRD v2.3 §7/§11).** Finished by the director from the implementer's hardened code after its handback.

> **Evidence ceiling (hard).** `held_out → cross_session_biological_generalization` of **MOVEMENT STATE
> (move vs rest)** from ECoG band-power. This is **NOT** memory, identity, personality, synaptic
> weights, or mind-upload. ECoG channels / band-power features / decoder weights are **NOT** neurons or
> synapses; a transferable decoder is not a recovered mind.

## Dataset & access (verified)
AJILE12 = **DANDI 000055, CC-BY-4.0** (Peterson, Singh, Dichter, Scheid, Rao, Brunton — "AJILE12:
Long-term naturalistic human intracranial neural recordings and pose"). Human intracranial ECoG @ 500 Hz
(94 ch, µV) + upper-limb pose + `intervals/reaches` event table (~156 reach events/session) + per-electrode
quality flags. Session NWBs are ~10–16 GB (24-hour recordings); **streamed via HTTP range reads**
(dependency-free `HTTPRangeFile` + h5py, reusing the FLY06 streaming pattern) — only ~160–230 MB/session
partial-read, **no bulk download, no raw data committed** (manifest: `data-manifests/ajile12_dandi000055.yaml`).
3 subjects (sub-01/02/03) × 2 **genuinely different-day** sessions (ses-3 → ses-4).

## Task, baseline, decoder
**MOVE** (1.0 s window at reach onset) vs **REST** (1.0 s, ≥5 s from any reach, same chunk span), features
= log band-power in 6 bands (line-noise bands skipped) × 20 good channels, with common-average reference.
Decoder = **ridge/LDA** (closed-form, day-0-CV-selected λ — replaced an unstable GD logistic). Baseline =
within-day decoder (ceiling); floor = label-shuffle chance + a **window-level** label-permutation null. **N ≈ 40
events/session** — a deliberately bounded, honest proxy of the Peterson et al. decoding setting (they use
far more events + deep nets, ~0.6–0.7 AUC); this is **not** a reproduction of their full pipeline.

## Results (hardened run, 3 subjects, AUC)
| regime | mean AUC | per-subject (sub-01/02/03) |
|---|---|---|
| **within-day ceiling** | **0.612** | 0.688 / 0.528 / 0.622 |
| **cross-session ZERO-SHOT (frozen, no refit)** | **0.541** | 0.561 / 0.524 / 0.536 |
| **cross-session small-calibration** (unlabeled re-norm, separate column) | **0.527** | 0.543 / 0.516 / 0.521 |

## Verdict — PRESERVED NEGATIVE, and UNDERPOWERED (the load-bearing caveat)
- A **frozen human-ECoG move/rest decoder checkpoint does NOT robustly generalize zero-shot across days**
  at this bounded scale: cross-session AUC ≈ 0.54, hovering just above chance; per-subject CIs span 0.5;
  the (window-level) label-permutation p-values were non-significant.

> **Independent-review note (director, 2026-11-17; `AJILE12_REVIEW.md` [264d4e6]): verdict STANDS —
> 0 blocker, 0 major, 4 minor; evidence-ceiling honesty PASS.** Reviewer re-ran the tests (17/17) and
> recomputed all three AUC means to exact match. Minor corrections applied: the stale "L2 logistic"
> decoder labels in the result JSON/code were fixed to **ridge/LDA** (the actual, already-used decoder —
> numbers unchanged); the permutation null is **window-level** (not reach-grouped), which is mildly
> anti-conservative yet still non-significant, so the negative is robust. **Acknowledged residual
> limitations (immaterial to the conclusion):** the bootstrap CI resamples windows i.i.d. rather than
> clustering by reach-pair (mild CI understatement), and no permutation-p was computed on the marginal
> within-day gate. None of these change the underpowered-negative conclusion.
- **Small unlabeled calibration recovers no meaningful gap** (0.527, if anything slightly lower) — unlike
  the NHP NL04 result where a short *supervised* output-map recalibration worked.
- **Crucial caveat (do not over-read):** the **within-day ceiling is itself only weakly above chance
  (0.61 mean; sub-02 at 0.53)**, so the competent-baseline gate is marginal. There is little within-day
  signal to transfer — this is therefore **"no evidence for zero-shot transfer at this scale," NOT
  evidence that transfer is impossible.** The bottleneck is power/SNR: N≈40 events, 20 channels, 3
  subjects, 1-s band-power windows — a far cry from the published full-data deep-net pipeline.
- **What would firm it up:** more reach events + channels per session (the full AJILE12 pipeline), or the
  higher-SNR intracortical BrainGate data (owner fetch) — the same NL02/NL03/NL04 machinery applies.

## Honest engineering notes (two real bugs fixed)
1. AJILE12 ECoG contains **NaN-filled dropout gaps**; an all-NaN window produced NaN decoder weights →
   degenerate 0.5 predictions (caught by the pipeline's own frozen-weights check). Fix: reject any window
   with non-finite ECoG (`n_windows_nan_skipped` logged).
2. An unstable gradient-descent logistic gave an at-chance ceiling; replaced with the stable ridge/LDA +
   CAR + N_REACH 40 above.

## Leakage / subject-separation (asserted in code + tests; 17/17 pass)
- **Genuine different-day sessions** (train ses-3, test ses-4, same subject; `session_id(day0) !=
  session_id(heldout)` asserted) — **never split one recording into fake sessions.**
- **Within-subject cross-session only**; subjects never pooled; same-subject-same-electrode-subset
  asserted. **Cross-subject not attempted** (per-subject montages differ, no shared channel space) —
  documented as data-blocked, not faked.
- **Zero-shot strictly no-refit**: decoder bytes identical to day-0 (and finite-weights asserted); zero
  held-out data used. Small-calibration kept in a **separate column**; CAL/EVAL windows disjoint; EVAL
  class-balanced.
- **No bulk download** (streamed MB ≪ file size asserted); no `.nwb`/`.h5` committed; de-identified subject
  labels only.

## Status
Code/tests/manifest + this doc committed; **routed to independent review** before the negative is accepted
as a finding. Evidence class stays `cross_session_biological_generalization` of movement state — decoding,
not memory.
