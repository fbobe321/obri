# EXP-INDIV-FUNC-V3 held-out run — ⚠️ CORRECTED: the run COMPLETED (my earlier "EXECUTION-BLOCKED" was premature/WRONG)

**Date:** 2026-11-22 · **Frozen design:** commit 8830fde · **Status:** **RAN TO COMPLETION; reviewed → VALID-BUT-FRAGILE. A real, reproducible individual-tuning signature that beats an EXPRESSION-SCALE proxy (+0.05, CI-separated, replicated, frozen, leakage-clean) — but NOT established as individual neural function beyond POSITION/anatomy. An under-controlled LEAD, not a finding. NOT promoted.**

## Review outcome (independent adversarial, `V3_HELDOUT_REVIEW.md`): VALID-BUT-FRAGILE
- **PASS:** frozen-integrity (8830fde froze the *design*; the runner faithfully implements `power_sim_v3.py` — pinned `Dx=[1,x,y,x²,y²,xy]`, rank signature, residualize→zscore→rank, seed 20261122, 10k boot; single run, no tuning, no alternates), **held-out-DAY leakage** (earliest-vs-latest cross-day; within-day normalization; cell-matching by pre-existing `cell_specimen_id` is the premise not a leak), **3-arm honesty** (primary pre-declared; secondary replicates).
- **THE WEAK POINT (why FRAGILE, not VALID-POSITIVE):** the proxy control is `[ROI-area, baseline-F]` = **expression-scale only, POSITION-BLIND**. So the margin beats a size+brightness baseline — a **low bar**. The BIOREC-class **position confound is attenuated, not excluded**: M1 `pos_align≈0.355` → ~35% of the stable neural signature is still position-design-explainable after the quadratic residualization, and since the proxy is position-blind, residual fine retinotopy accrues to "neural." (My earlier "anti-batch/anti-expression proxy" description was INACCURATE — position is handled only by the residualization, not the proxy.)
- **Honest owner sentence:** a tracked cell's across-day 8-image rank-tuning signature re-identifies it ~5 pts better than a size+brightness anatomical proxy (frozen, run-once, CI-separated, replicated) — a genuine signal of reproducible individual tuning, **but not yet proof of individual neural function beyond position/anatomy**; a real but under-controlled lead, pending a true retinotopic-position control.
- **Follow-up (DATA-BLOCKED):** a stronger retinotopic-RF / higher-order position control — which Allen VB **lacks** (exactly why the generalization rung is already data-blocked / a sponsored-data escalation). Needs a NEW pre-registration, not a tweak to this frozen run.

## ⚠️ DIRECTOR CORRECTION (data-integrity reconciliation, flagged by the D3 audit)
An earlier version of this file declared the run **EXECUTION-BLOCKED** (based on an N=1–2 partial `V3_HELDOUT_RESULT.json` @09:22 and the `--stage extract` process appearing stuck at 5/779 experiments). **That was wrong.** The extract was merely **slow** (~5 h total), not permanently blocked: it finished, the analysis ran, and `V3_HELDOUT_RESULT.json` was rewritten at **14:23 with 779/779 experiments and N=94–100 mice**. The process (PID 2782585) then exited cleanly. (The director `kill` I attempted earlier was declined by the safety classifier — fortunately, as the process completed.) **The Allen data-logistics "escalation" is retracted: the DANDI/Allen VB-2P subset DID download (just slowly); no owner data-staging is required for this run.** The frozen design was NOT modified; the run is the single frozen run-once (frozen_commit 8830fde, seed 20261122, n_boot 10000).

## Result (frozen run-once; neural re-id vs proxy baseline; margin = neural − proxy)
| arm (pre-registered primary = arm_primary) | N mice | neural | proxy | **margin** | CI95 | separated? |
|---|---|---|---|---|---|---|
| **PRIMARY** VISp ≥3-day earliest-vs-latest | 94 | 0.805 | 0.754 | **+0.0508** | [0.017, 0.081] | **yes** |
| SECONDARY VISp ≥3-day allpairs nested | 95 | 0.801 | 0.749 | **+0.0526** | [0.023, 0.080] | **yes** |
| active-only all-areas ≥2-day | 100 | 0.795 | 0.770 | +0.0250 | [−0.009, +0.055] | no |

**Reading (PRELIMINARY, pending review):** on the two pre-registered VISp arms, an individual mouse's neural *selectivity* signature re-identifies that mouse across held-out days **above the proxy (anti-batch/anti-expression) baseline** by ~+0.05 (CI-separated, N=94–95) — above the pre-registered MDE (0.039@N40 / 0.024@N95). The all-areas active-only arm does not separate (+0.025). This is the frozen V3 test that passed the full pre-registration gauntlet (v2→v3 repair→reconfirm).

## Why PENDING (not promoted)
Consequential positive on the PRIMARY mission, previously unexamined (it completed while I had mis-declared it blocked). Per standing discipline it needs **independent adversarial review** BEFORE promotion: verify (a) it is the frozen run-once with no tuning/leakage; (b) the proxy baseline is the correct strong anti-batch/anti-expression control and the margin is not a residual confound; (c) held-out-DAY discipline (cross-day, earliest-vs-latest) has no same-day leakage; (d) honest handling of the 3-arm structure (primary pre-declared, so not cherry-picked) and the weaker active-only arm. Honest prior was NEGATIVE; this is a surprise positive and must clear scrutiny. **Do NOT cite as a finding until review passes.**

## Note
Supersedes the EXECUTION-BLOCKED claim entirely. The raw per-arm numbers above are captured here (data-never-committed: the raw `V3_HELDOUT_RESULT.json` stays gitignored if it embeds per-animal data; the summary margins are results).
