# EXP-SNN-INTERACT — B4×B2: does firing-rate homeostasis rescue the instability short-term plasticity adds?

> ## ⚠️ REPRODUCTION UPDATE — n=16 (2026-11-22): the super-additive INTERACTION did NOT replicate
> An independent **n=16** reproduction (`benchmark/result_interact_b4xb2.json`, .21 GPU, capacity-matched,
> VAL-only selection, TEST untouched) was run specifically to firm up the n=8 preliminary super-additive
> interaction. **It demotes that claim:**
> - **RESCUE replicates and is robust:** `B4B2−B2 = +0.0510`, t-CI **[+0.0355, +0.0664]** (excludes 0).
>   Adding B4 homeostasis to a deployed B2 recovers accuracy — this survives doubling the seeds.
> - **The SUPER-ADDITIVE INTERACTION does NOT replicate:** `INTERACTION = +0.0229`,
>   t-CI **[−0.0098, +0.0557]** AND bootstrap-CI **[−0.0079, +0.0505]** — **both now include 0**
>   (vs n=8 where both excluded 0). At n=16 the marginal B4 benefit is itself slightly positive
>   (+0.0280, t-CI [+0.0003, +0.0558]), so the rescue is **consistent with B4's ORDINARY (additive)
>   benefit**, not a special synergy. `super_additive: False`, `interaction_present: False`.
> - **Still a partial rescue:** combined `B4B2−CTRL = −0.0405`, t-CI [−0.0657, −0.0152] — the pair
>   remains below the clean baseline.
>
> **Honest corrected verdict:** B4 homeostasis **additively mitigates** B2's deficit (robust, ~+0.05 at
> equal spike cost); the n=8 "super-additive synergy" was an **underpowered false positive** (its t lower
> bound was already ≈0). **This does NOT deliver owner-want #1 (a super-additive net-outperformance) on
> SHD** — the continual-learning flagship (Track C, .20) remains the decisive test of that claim; SHD
> single-task accuracy is not where B2+B4 synergy appears, if it appears anywhere. The n=8 analysis below
> is retained as the superseded preliminary record.

**Date:** 2026-11-21 (n=8 preliminary; superseded by n=16 above) · **Track 3 (Adaptive biological SNN, mechanism-discovery)** · **Node:** .21 RTX 4060 Ti (cuda:0), acestep env (torch 2.6.0+cu124), 8 CPU-threads capped at 2, single job · **Runtime:** 97 min · **Runner:** `benchmark/run_interact_b4xb2.py` · **Result JSON:** `benchmark/result_interact_b4xb2.json`

> **Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠ biological.** Relative, paired mechanism-*interaction* effect at a compute-limited operating point (absolute SHD acc capped ~0.58 here). B1–B4 are kept as **implementation-specific evidence, not universal verdicts.**

## Headline verdict (n=8 PRELIMINARY — SUPERSEDED, see reproduction update above)

**B4 firing-rate homeostasis PARTIALLY rescues B2's deficit, via a genuine SUPER-ADDITIVE interaction — but the combined model stays below the clean baseline, and the rescue is NOT a net firing-rate restoration.**

- **Interaction present and positive (super-additive):** `INTERACTION = (B4B2−B2) − (B4−CTRL) = +0.0373`, paired t-CI **[+0.0045, +0.0702]**, bootstrap-CI **[+0.0113, +0.0617]** (both exclude 0; 6/8 seeds positive). B4 helps *more* when B2 is present than it does alone.
- **Rescue present but PARTIAL:** adding B4 to B2 recovers `B4B2−B2 = +0.0443`, t-CI **[+0.0273, +0.0613]** (excludes 0) — about **38% of B2's −0.1151 deficit**.
- **NOT a full rescue:** combined `B4B2−CTRL = −0.0708`, t-CI **[−0.0953, −0.0462]** — the pair remains significantly below the clean B0 control.
- **Capacity-matched (not a capacity artifact):** all four arms have **108,544 trainable params** (B2 and B4 are fixed, zero-parameter regimes).

## Design (capacity-matched, paired-seed 2×2 factorial)

Four arms identical except two **independent** model seams (both zero trainable params → capacity-matched by construction):

| Arm | recurrent presyn seam (`mechanism_rec`) | threshold seam (`homeostasis`) |
|---|---|---|
| **CTRL** (B0) | Identity | off |
| **B2** | ShortTermPlasticity (TM `u·x`) | off |
| **B4** | Identity | per-unit adaptive threshold → r* |
| **B4B2** | ShortTermPlasticity | per-unit adaptive threshold → r* |

- **Pairing choice B4×B2 (over B4×B1):** B2 has the **largest standalone deficit** (−0.089 in the series vs B1 −0.031) → most room to test rescue; B2 acts at the **recurrent presynaptic seam** (the TM `u·x` gate scales recurrent drive), perturbing exactly the firing dynamics B4's per-unit threshold homeostasis regulates toward r*; both deterministic → bit-for-bit paired arms. The single most informative rescue pairing.
- **Selection (VALID-only, TEST untouched):** B2 TM regime and B4 homeostasis regime **each** selected on the speaker-disjoint val alone (argmax val acc). Selected: **B2 = `mixed`** (U=0.25, τ_rec=0.15, τ_fac=0.10), **B4 = `low_mod`** (r*=0.10, β=0.10, τ=20). Combined arm reuses both frozen regimes → clean factorial, regimes held fixed across arms. This is a **conservative** rescue test (B4 is *not* re-tuned in B2's presence).
- **Protocol:** regimes frozen → refit on ALL train for a fixed 15-epoch budget → TEST once per arm/seed. 8 paired seeds (0–7); seed k shares init/data/augmentation across all four arms (only the seams differ). Light augmentation held constant (ON) in all arms → every effect is marginal over an already-augmented baseline. GPU is not bit-identical to CPU → all arms same-device; only same-device paired differences interpreted.

## Results (8 paired seeds, SHD test, same-device)

| Arm | Test acc (mean ± sd) | Spike rate | SynOps (hidden/sample) |
|---|---|---|---|
| CTRL (B0) | **0.5815** ± 0.040 | 0.215 | 351,548 |
| B2 | **0.4665** ± 0.023 | 0.114 | 187,632 |
| B4 | **0.5885** ± 0.042 | 0.123 | 200,963 |
| B4B2 | **0.5108** ± 0.028 | 0.111 | 182,240 |

**Paired contrasts (t-CI, 95%):**

| Contrast | mean Δ | 95% t-CI | excl 0? | reading |
|---|---|---|---|---|
| marginal B2 (B2−CTRL) | **−0.1151** | [−0.1459, −0.0843] | yes | B2 **hurts** (reproduces the standalone negative, larger here under `mixed`) |
| marginal B4 (B4−CTRL) | **+0.0070** | [−0.0244, +0.0383] | no | B4 **neutral** on this split (`low_mod` selected; see note) |
| RESCUE (B4B2−B2) | **+0.0443** | [+0.0273, +0.0613] | yes | adding B4 to B2 **significantly recovers** accuracy |
| INTERACTION (B4B2−B2−B4+CTRL) | **+0.0373** | [+0.0045, +0.0702] | yes | **super-additive** (boot-CI [+0.0113, +0.0617]) |
| combined (B4B2−CTRL) | **−0.0708** | [−0.0953, −0.0462] | yes | combined **still below** CTRL (partial, not full) |

## Interpretation

1. **The interaction is real and super-additive.** If the two mechanisms were additive, B4B2 would land near `CTRL + marginal_B2 + marginal_B4 = 0.5815 − 0.1151 + 0.0070 = 0.473`. Observed B4B2 = **0.511**, i.e. **+0.037 above the additive prediction** (= the interaction term). Homeostasis does more work when a destabilizing mechanism is present than it does on its own.

2. **B4 alone is neutral here, yet contributes significantly with B2 present.** On this val split, `low_mod` (a down-regulating r*=0.10 target) was selected and B4-alone was a null (+0.007, n.s.) — this differs from the standalone-B4 SHD win (which selected `near_mod`), so this experiment is specifically about the **interaction**, not a reproduction of B4's standalone benefit. The value of homeostasis here is **conditional** on there being instability to counteract.

3. **The rescue is NOT a net firing-rate restoration (important mechanistic nuance).** B2 (`mixed`, depressing) already collapses firing to ~0.114 — essentially at B4's target r*=0.10 — and B4B2 fires ~0.111 (Δrate vs B2 = **−0.003**). So B4 does **not** pull firing back up toward a "healthy" rate; firing stays low in both arms. The +0.044 recovery comes from the **per-unit threshold adaptation redistributing excitability across units** at essentially **equal spike cost**, not from changing the aggregate rate. The intuitive "homeostasis restores the firing rate B2 disrupted" story is **not** what drives this rescue.

4. **Efficiency framing (fidelity/efficiency reported separately).** B2, B4 and B4B2 all fire ~0.11–0.12 vs CTRL 0.215 → all ~45–48% cheaper in SynOps than B0, at an accuracy cost. B4B2 vs B2: **same efficiency, +0.044 accuracy** → given a deployed B2 (which roughly halves SynOps but hurts accuracy), adding B4 homeostasis recovers ~38% of the lost accuracy **at no additional spike cost**.

## Limitations / honesty

- **Partial, not full rescue:** combined remains −0.071 below CTRL — homeostasis mitigates but does not neutralize B2's deficit. Neither B2 nor the pair beats the clean baseline.
- **Conservative design:** B4's regime was selected standalone (`low_mod`), not co-tuned with B2 present; a B2-aware B4 regime might rescue more (not run, to avoid a sweep / TEST leakage).
- **Modest power:** n=8 paired seeds; the interaction t-CI lower bound (+0.0045) is close to 0 (bootstrap-CI [+0.011, +0.062] is cleaner; 6/8 seeds positive). Directional-strong, not decisive.
- **Scope:** single dataset (SHD), compute-limited operating point (abs acc ~0.58), engineering-utility only. Implementation-specific `mixed`/`low_mod` regimes — not universal verdicts, not biological values. GPU results (same-device paired stats; not bit-identical to CPU).

## Reproduce

```
# on .21 (acestep env), SHD cached under .research_data/shd
CUDA_VISIBLE_DEVICES=0 python -m benchmark.run_interact_b4xb2 \
    --seeds 0 1 2 3 4 5 6 7 --device cuda --threads 2
```
