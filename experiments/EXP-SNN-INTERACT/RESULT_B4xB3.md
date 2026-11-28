# EXP-SNN-INTERACT — B4×B3: does firing-rate homeostasis interact with long-term (Hebbian fast-weight) plasticity?

**Date:** 2026-11-22 · **Node:** .21 cuda:1 · **Seeds:** 8 paired · **Runner:** `benchmark/run_interact_b4xb3.py` · **Result JSON:** `benchmark/result_interact_b4xb3.json` · **Finalized by director** from the detached-job JSON.

> **Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠ biological.** Capacity-matched paired 2×2; implementation-specific, not universal.

## Headline — NEGATIVE (no detectable interaction)

**B4 firing-rate homeostasis and B3 (HebbianFastWeights) do NOT show a detectable interaction — effects are additive / underpowered.** Companion to the B4×B2 and B4×B1 runs; reported to preserve the negative.

- **INTERACTION (B4B3−B3−B4+CTRL):** +0.0201, t-CI **[−0.0461, +0.0863]**, bootstrap-CI **[−0.0316, +0.0701]** — **both include 0**. No interaction.
- **combined (B4B3−CTRL):** +0.0035 — essentially at baseline.
- **super_additive:** False.
- **Capacity-matched:** all 4 arms 108,544 trainable params (B3 = `HebbianFastWeights`, a detached fast-weight tensor → zero added trainable params, like B1/B2/B4; confirmed at runtime). The interaction contrast holds B3's dynamic representational capacity constant within each difference → not a capacity artifact.

## Interpretation
Across the homeostasis × {B1, B2, B3} interaction map, **only B4×B2 shows any interaction** (and that only under B2-aware co-selection — see `RESULT_B2aware_B4.md`); B4×B1 and B4×B3 are both null. Homeostasis does not generically interact with the other mechanisms; its interaction is specific to B2's deterministic recurrent-excitability deficit.

## Limitations / honesty
- n=8 paired seeds; "additive **/ underpowered**" — a non-detection, not proof of absence. Not promoted.
- Single dataset (SHD), same-device paired GPU stats, implementation-specific regimes.
- **Decision:** do NOT escalate B4×B3 to n=16 (interaction centered near 0, combined at baseline — no borderline positive to firm up). Retire this pairing.
- Triple B2×B4×B1/B3 gated on ≥2 non-null pairwise interactions → still not met (B4×B1 null, B4×B3 null; B4×B2 only under co-selection) → triple SKIPPED.
