# EXP-SNN-INTERACT — B4×B1: does firing-rate homeostasis rescue the deficit probabilistic release adds?

**Date:** 2026-11-22 · **Node:** .21 RTX 4060 Ti (cuda:1, pulled to idle GPU) · **Seeds:** 8 paired · **Runner:** `benchmark/run_interact_b4xb1.py` · **Result JSON:** `benchmark/result_interact_b4xb1.json`

> **Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠ biological.** Relative, paired mechanism-*interaction* effect at a compute-limited operating point (abs SHD acc capped ~0.58 class). Implementation-specific evidence, not universal verdicts.

## Headline verdict — NEGATIVE (no detectable interaction)

**B4 firing-rate homeostasis does NOT rescue B1 (probabilistic release)'s deficit, and there is no detectable B4×B1 interaction — effects are additive / underpowered.** This is the companion to the B4×B2 reproduction and is reported to preserve the negative.

- **marginal B1 (B1−CTRL):** −0.0452, t-CI [−0.0763, −0.0142] (excludes 0) — B1 hurts (reproduces the standalone −0.031-class deficit).
- **marginal B4 (B4−CTRL):** +0.0070, t-CI [−0.0244, +0.0383] — B4 neutral on this split.
- **RESCUE (B4B2−B2 analog, B4B1−B1):** −0.0112, t-CI [−0.0343, +0.0119] (**includes 0**) — adding B4 to B1 does **not** significantly recover accuracy.
- **INTERACTION (B4B1−B1−B4+CTRL):** −0.0182, t-CI [−0.0617, +0.0253], bootstrap-CI [−0.0547, +0.0119] (**both include 0**) — no interaction.
- **combined (B4B1−CTRL):** −0.0564, t-CI [−0.0829, −0.0300] — the pair stays below the clean baseline.
- **Capacity-matched:** verdict `capacity_matched: True` (B1 and B4 are fixed, zero-parameter regimes).

## Interpretation

The B4 homeostasis rescue is **mechanism-specific to B2, not general.** Where B2 (short-term plasticity, a recurrent-presynaptic depressing gate) left B4 a robust *additive* ~+0.05 recovery to work with (see `RESULT.md` n=16), B1 (probabilistic release, a stochastic-dropout-like deficit) offers **no such handle** — the rescue term's CI straddles 0 and the interaction is null. This is consistent with the mechanistic reading that B4's per-unit threshold adaptation can redistribute excitability to compensate a *deterministic* excitability collapse (B2) but not a *stochastic* transmission loss (B1).

## Limitations / honesty

- n=8 paired seeds; the verdict explicitly allows "additive **/ underpowered**" — this is a non-detection, not a proof of absence. A null interaction at n=8 is weak evidence; not promoted.
- Single dataset (SHD), compute-limited operating point, same-device paired GPU stats. Implementation-specific regimes, not universal verdicts.
- Decision: **do NOT escalate B4×B1 to n=16** — marginal B4 is neutral here and both the rescue and interaction CIs are centered near/below 0, so there is no borderline positive worth firming up (unlike B4×B2). Retire this pairing.

## Reproduce
```
# on .21 (acestep env), SHD cached under .research_data/shd
CUDA_VISIBLE_DEVICES=1 python -m benchmark.run_interact_b4xb1 \
    --seeds 0 1 2 3 4 5 6 7 --device cuda --threads 2
```
