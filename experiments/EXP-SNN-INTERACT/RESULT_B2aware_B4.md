# EXP-SNN-INTERACT — B2-aware B4: can co-selecting homeostasis WITH STP present turn additive rescue into synergy? — NO (reviewed → SELECTION-ARTIFACT)

## Review outcome (independent adversarial, `B2AWARE_REVIEW.md`): SELECTION-ARTIFACT — the +0.048 "synergy" is selection-on-target inflation, not a real interaction.
**Decisive own-best re-analysis** (VAL-only, TEST once; CTRL/B4 anchors reproduced the committed arms bit-identically):
- The B2-aware search picked B4=**r10_b10** (down-regulating — best *complements* B2's firing collapse), but B4-alone's **own** optimum over the same 6-cell grid is **r20_b20**. Applying the B2-complementary regime to B4-alone artificially handicaps it.
- At B4-alone's own set-point, **marginal_B4 rises +0.0070 (neutral, CI incl 0) → +0.0691 (CI [+0.029,+0.110], 8/8 positive)** (firing restored 0.12→0.19 toward CTRL 0.215).
- Since INTERACTION = RESCUE − marginal_B4, de-handicapping B4-alone **collapses the interaction** to −0.0142 (CI [−0.056,+0.027]) [co-selected] or +0.0116 (CI [−0.042,+0.065]) [clean factorial, both@own-best] — **both include 0. No synergy survives.**
- **Corroboration:** (a) the n=16 reproduction at this exact co-selected regime is **additive** (+0.0229, CI incl 0); (b) the n=8 point estimate is **fragile to single-seed GPU jitter** (seed-0 run-to-run noise moved +0.0373→+0.0479; swapping it back recovers the parent). (c) No TEST leakage (selection is VAL-only); capacity-matched 108,544; **combined −0.069 below CTRL, 0/8 seeds positive — never a net win over B0.**
- **Estimand:** the +0.048 CI is conditional on the selected regime + single val split and does NOT propagate selection uncertainty; because the selection criterion (max B4B2 val) correlates with max RESCUE (the interaction's dominant term), it is **biased upward**.
- **Honest conclusion:** B4 homeostasis **additively mitigates** B2's deficit at best — there is no super-additive synergy. Even the mitigation leaves the pair below B0, so this is NOT owner-want #1 (net-outperformance, already NEGATIVE on the decisive CL test). Consistent with the frozen-regime n=16 (additive) and the CL flagship (negative).

---
### (original preliminary writeup, superseded by the SELECTION-ARTIFACT verdict above)

**Date:** 2026-11-22 · **Node:** .21 cuda:0 · **Seeds:** 8 paired · **Runner:** `benchmark/run_interact_b2aware_b4.py` · **Result JSON:** `benchmark/result_interact_b2aware_b4.json` · **Follows up:** the frozen-regime n=16 B4×B2 (which was ADDITIVE, interaction +0.023 CI incl 0).

> **Engineering-utility benchmark ONLY; SHD, not continual learning.** **NOT PROMOTED — under independent adversarial review** for a selection-induced-inflation concern (below). The decisive owner-want-#1 test (B2+B4 net-outperform on CL) was EXP-CL-B2B4 → NEGATIVE; this is an SHD interaction probe.

## Preliminary result — apparent super-additive SYNERGY (pending review)
When B4's homeostasis regime is selected **B2-aware** (on VAL, maximizing the B4B2 arm, over a pre-declared 6-cell grid r*∈{.10,.15,.20}×β∈{.10,.20}), the B4×B2 interaction becomes **super-additive**:
- **INTERACTION (B4B2−B2−B4+CTRL):** +0.0479, t-CI **[0.0223, 0.0734]**, boot-CI **[0.0272, 0.0664]** — both exclude 0. (`super_additive: True`.)
- **RESCUE (B4B2−B2):** +0.0548, CI [0.0377, 0.0719] (excludes 0).
- **marginal B4 (B2-aware regime, applied to B4-alone):** +0.0070, CI **[−0.024, +0.038]** — **neutral**.
- **combined (B4B2−CTRL):** **−0.0693** — the pair REMAINS BELOW the clean baseline (NOT a net-outperformance of B0).
- Capacity-matched (all arms 108,544 params); VAL-only selection, TEST touched once.

## ⚠️ The selection-induced-inflation concern (why this is PENDING, not promoted)
The ONLY change from the frozen-regime n=16 run (which was ADDITIVE) is that B4's regime is now chosen to **maximize the B4B2 val arm**. The interaction = RESCUE − marginal_B4; because the selected regime is optimized for B4B2 and **marginal B4-alone is neutral (+0.007)** under it, the super-additivity may be **largely a selection-on-target artifact**: picking the B4 regime that best complements B2 mechanically maximizes (B4B2−B2) while leaving B4-alone small. The 8-seed TEST CI is **conditional on the selected regime** and does NOT propagate the selection uncertainty (which of 6 grid cells was picked, on a val split). No TEST leakage (selection is val-only), but the honest estimand is "the interaction AT the val-argmax regime," not an unconditional synergy.

**Review must decide:** is there a genuine B2-aware-homeostasis synergy, or is +0.048 inflated by selecting B4 to complement B2 (and is the conditional CI the right inference)? A proper check: a selection-aware / split-resampled null (how often does val-argmax selection produce super-additivity by chance?), and whether B4-alone evaluated at ITS OWN best regime changes the interaction.

## Honest framing regardless of review outcome
- **Combined stays below CTRL** — even if the synergy is real, this is "B4 makes B2 less harmful, super-additively," NOT "B2+B4 beats B0." Owner-want #1 (net-outperform) is NOT met on SHD (and was NEGATIVE on CL).
- SHD single-task, n=8, implementation-specific regimes; not biological, not universal.
