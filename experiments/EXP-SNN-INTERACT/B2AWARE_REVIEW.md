# EXP-SNN-INTERACT — B2-aware B4: INDEPENDENT ADVERSARIAL REVIEW

**Reviewer role:** independent adversary (did NOT run the experiment). **Date:** 2026-11-22 · **Node:** .21 cuda:0, acestep env, ≤2 threads.
**Under review:** `benchmark/run_interact_b2aware_b4.py` → `result_interact_b2aware_b4.json` (.21), preliminary write-up `RESULT_B2aware_B4.md`.
**Central claim under review:** a super-additive SYNERGY — interaction **+0.0479**, t-CI [0.0223, 0.0734], boot-CI [0.0272, 0.0664] (both exclude 0), when B4's homeostasis regime is selected B2-aware.

## VERDICT: **SELECTION-ARTIFACT** (selection-on-target inflation; not a real synergy)

The +0.048 super-additivity is an artifact of co-selecting B4's regime to complement B2 and then evaluating B4-alone at that (for B4-alone, suboptimal) regime. When B4-alone is given its OWN grid optimum, its marginal benefit rises an order of magnitude and the interaction collapses to additive (CI includes 0). The positive also fails to survive doubling seeds at the identical regime pair (n=16 → additive) and is fragile to a single seed's GPU nondeterminism.

---

## 1. Floor — no TEST leakage (CONFIRMED)
Selection is VAL-only. In `run_interact_b2aware_b4.py`, `select_regimes()` receives only `Xtr_red, ytr_red, Xval, yval`; `Xte, yte` are loaded at line 353 **after** selection returns and are used only inside `refit_arm → evaluate()`, once per arm/seed. B4's B2-aware sweep maximizes the **B4B2 VAL** arm (speaker-disjoint val, split_seed=0, val_speakers [6,8]); TEST is never consulted for selection. Floor satisfied.

## 2. Reproduction & capacity match (CONFIRMED)
- Headline reproduces exactly from the committed per-seed arrays: CTRL 0.5815 · B2 0.4574 · B4 0.5885 · B4B2 0.5122; interaction +0.0479 t-CI [0.0223,0.0735], boot excl 0, **7/8** seeds positive.
- Capacity-matched: all four arms **108,544** trainable params (B2/B4 are zero-param regimes).
- **combined (B4B2−CTRL) = −0.0693**, t-CI [−0.0956,−0.0431], **0/8** seeds positive → the pair stays well below the clean B0 baseline. Not a net win over B0.

## 3. DECISIVE CHECK — re-select B4 standalone at its OWN optimum (same 6-cell grid)
Re-ran on .21 cuda:0 (VAL-only; TEST once). Fresh anchors reproduced the committed arms **bit-identically** (CTRL and B4@r10_b10 match to <5e-4), so the fresh B4-alone/B4B2-ownbest arms pair validly against the committed B2/B4B2.

**B4-alone VAL sweep over the pre-declared grid** (B4-ALONE config, argmax val):

| cell | r*, β | B4-alone VAL acc |
|---|---|---|
| r10_b10 (**the B2-aware pick**) | 0.10, 0.10 | 0.5599 |
| r10_b20 | 0.10, 0.20 | 0.5170 |
| r15_b10 | 0.15, 0.10 | 0.5744 |
| r15_b20 | 0.15, 0.20 | 0.5534 |
| r20_b10 | 0.20, 0.10 | 0.5623 |
| **r20_b20 (B4-alone OWN-BEST)** | **0.20, 0.20** | **0.5882** |

B4-alone's own optimum is **r20_b20** (near-baseline set-point r*=0.20, β=0.20), **not** r10_b10. The B2-aware search picked the down-regulating r10_b10 because it best complements B2's firing collapse — but that regime is poor for B4-alone.

**Re-analysis (n=8 paired, same device):**

| quantity | at B2-aware pick (r10_b10) | at B4-alone OWN-BEST (r20_b20) |
|---|---|---|
| **marginal_B4** (B4−CTRL) | +0.0070, CI [−0.024,+0.038], 4/8>0 (neutral) | **+0.0691, CI [+0.029,+0.110], 8/8>0** |
| B4-alone spike rate | ~0.122 (firing stays low) | ~0.188 (restored toward CTRL 0.215) |
| **INTERACTION** | +0.0479, CI [+0.022,+0.073] (excl 0) | — |
| &nbsp;&nbsp;Option A: B4B2@r10, B4-alone@own | — | **−0.0142, CI [−0.056,+0.027] (incl 0)**, boot [−0.048,+0.016] |
| &nbsp;&nbsp;Option B: clean factorial, both@own | — | **+0.0116, CI [−0.042,+0.065] (incl 0)**, boot [−0.029,+0.053] |
| combined (B4B2−CTRL) | −0.0693 (excl 0, 0/8>0) | −0.0435, CI [−0.079,−0.008] (excl 0, 1/8>0) |
| RESCUE (B4B2−B2) | +0.0548 (excl 0) | +0.0807 (excl 0) |

**Reading:** giving B4-alone its own optimum raises marginal_B4 from +0.007 (neutral) to **+0.069** (strong, 8/8). Because interaction = RESCUE − marginal_B4, the interaction **collapses from +0.048 to −0.014 (Option A) / +0.012 (Option B) — both CIs include 0.** This is the selection-on-target signature exactly as the concern described: picking the B4 regime that best complements B2 (max B4B2) and applying it to B4-alone (where it is suboptimal) mechanically suppresses marginal_B4 and inflates the interaction. **No synergy survives** once B4-alone is not handicapped by B2's preferred regime.

## 4. Convergent corroboration
- **n=16 at the identical regime pair:** the B2-aware run SELECTED the same (B2=mixed, B4=r10_b10) pair the parent's standalone selection picked (low_mod). The parent's own **n=16** reproduction of that exact pair (`repro_n16.log`, .21) is **additive**: interaction +0.0229, t-CI [−0.0098,+0.0557], boot [−0.0079,+0.0505] — CI includes 0. The super-additive positive does not survive doubling the seeds even at the co-selected regime.
- **Single-seed GPU fragility:** the B2-aware n=8 run is bit-identical to the parent n=8 run on every arm/seed **except seed 0** (pure run-to-run GPU nondeterminism in B2/B4B2). That one seed moved the interaction by +0.084; swapping seed 0 to the parent's GPU draw returns the interaction to exactly +0.0373 (the parent n=8 value). The point estimate is not robust to GPU nondeterminism on one seed.
- **marginal_B4 underpowered at the pick:** +0.007 (n=8) → +0.028 (n=16) at r10_b10 — the n=8 neutral marginal that drives the "synergy" is itself an underpowered low estimate.

## 5. Estimand (what the +0.048 CI actually describes)
The +0.0479 t-CI is the across-8-seed sampling interval of the paired interaction **conditional on**: the selected B2 regime (`mixed`), the selected B4 regime (`r10_b10`, argmax of the **B4B2** val arm over the 6-cell grid), and the single speaker-disjoint val split (split_seed=0). It does **not** propagate (a) selection uncertainty over which grid cell is chosen, (b) val-split sampling, or (c) the B2-regime choice. Because the selection criterion (max B4B2 val) is positively correlated with max RESCUE — the dominant positive term of the interaction — the conditional estimand is tilted upward relative to a selection-marginalized one. It supports at most "the interaction **at the B4B2-val-argmax regime, this split, n=8** is >0," **not** "a B2-aware-homeostasis synergy exists." A selection-aware null (resampling val splits / grid argmax) would be the proper interval; it was not run, and the decisive own-best re-analysis above already removes the positive.

## 6. Provenance note (incidental)
The committed `benchmark/result_interact_b4xb2.json` is the **n=8** parent (interaction +0.0373), not the n=16 reproduction its `RESULT.md` header cites; the n=16 result exists only as `repro_n16.log` on .21 and is not committed. Not part of this verdict, but the n=16 parent JSON should be committed so the additive reproduction is in the record.

## 7. Honest owner sentence
Even if the synergy had been real, it would only mean "B4 makes a deployed B2 less harmful super-additively" — the combined B2+B4 arm stays **−0.043 to −0.069 below the clean B0 baseline** in every configuration, so this is **not** owner-want #1 (a net out-performance of B0), which was already NEGATIVE on the decisive continual-learning test (EXP-CL-B2B4); and here the super-additivity itself is a selection-on-target artifact, so B4 homeostasis only **additively** mitigates B2's deficit at best.

---
### Reproduce the decisive check
```
# on .21 (acestep env), SHD cached under .research_data/shd
CUDA_VISIBLE_DEVICES=0 OMP_NUM_THREADS=2 ~/miniforge3/envs/acestep/bin/python /tmp/b4_ownbest_review.py
# -> /tmp/b4_ownbest_review_result.json  (B4-alone own-best = r20_b20; interaction incl 0)
```
