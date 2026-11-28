# EXP-CL-B2-STP — Independent Adversarial Review

**Reviewer:** OBRI independent adversarial reviewer (CPU; read/analyze only — did NOT run the experiment, no re-run, no promotion, no commit).
**Date:** 2026-11-23 · **Target:** `experiments/EXP-CL-B2-STP/RESULT.md` (committed 9ad96dd).
**Data source:** `.21` FS `~/obri_bench/benchmark/result_cl_b2_stp.json` (status COMPLETE, 80 sequences), recomputed with the acestep env python. All numbers below are recomputed from the per-cell `all_contrasts_B2_vs_B0[*].t.paired_diffs` and the raw per-seed R matrices.

---

## VERDICT: **NEGATIVE-ARTIFACT**

The headline claim — "at short sequences (nt3), B2 STP **reduces forgetting** by ~0.05, a real short-horizon retention niche" — is **a learning-deficit definitional artifact, not a memory benefit.** B2 does not retain more; it learns each earlier task to a *lower peak accuracy*, and `forgetting = peak − final` falls mechanically because the peak falls. In **no cell** does B2 have higher absolute final accuracy on the earlier (forgettable) tasks. The one effect that survives multiple-comparison correction (nt3_r20 forgetting) is itself this artifact.

**Recommendation: DO NOT PROMOTE — demote to a NEGATIVE.** Record as: *"Isolated B2 STP gives no continual-learning retention benefit on leakage-safe SHD class-IL. The apparent nt3 forgetting reduction is an artifact of B2 learning each task to a lower peak (retention equal-or-worse in absolute terms; at nt3_r0 both arms retain exactly zero). Converges with the Track B/C finding that no SNN mechanism raises the CL ceiling."* This is a clean, mechanism-honest negative — a fully valid outcome.

---

## CHECK 1 — Is the nt3 forgetting reduction a real memory benefit or a DEFINITIONAL ARTIFACT? → **ARTIFACT. BLOCKER.**

`continual_learning_metrics` (benchmark/metrics.py L208-209) computes
`forgetting = mean_{j<K-1} ( max_{i>=j} R[i,j] − R[K-1,j] )` = **peak-minus-final per task.** An arm that learns less (lower peak) shows less forgetting with zero retention improvement. Recomputed per-task PEAK vs FINAL on the exact tasks (j<K-1) the metric uses, n=10 per cell:

| cell | PEAK B2 | PEAK B0 | **dPEAK (B2−B0)** | FINAL B2 | FINAL B0 | dFINAL | dForget |
|---|---|---|---|---|---|---|---|
| **nt3_r0** | 0.6645 | 0.7192 | **−0.0547 (p=0.030)** | **0.0000** | **0.0000** | +0.0000 | **−0.0547** |
| **nt3_r20** | 0.6582 | 0.7177 | **−0.0595 (p=0.008)** | 0.2027 | 0.2161 | **−0.0135** | −0.0460 |
| nt5_r0 | 0.6560 | 0.6344 | +0.0216 (ns) | 0.0000 | 0.0071 | −0.0071 | +0.0287 |
| nt5_r20 | 0.6345 | 0.6668 | −0.0323 (ns) | 0.1343 | 0.1593 | −0.0250 | −0.0073 |

- **nt3_r0 is the smoking gun:** final accuracy on the earlier tasks is **exactly 0.0000 for BOTH arms** — complete catastrophic forgetting in both. `dForget = −0.0547` is **identically equal to `dPEAK = −0.0547`** (since dFINAL=0). B2 "forgets less" *solely* because it peaked 0.0547 lower. There is literally **zero retention in either arm** — a retention "benefit" where final retention is zero is incoherent.
- **nt3_r20:** B2 peaks 0.0595 lower AND its final accuracy on earlier tasks is also **lower** (−0.0135) — i.e. **B2 retains strictly less in absolute terms.** `dForget = dPEAK − dFINAL = −0.0595 − (−0.0135) = −0.046`. The forgetting metric "improves" only because the peak dropped faster than the (already-worse) final.
- **In no cell does B2 have higher absolute final accuracy on the forgettable tasks** (nt3_r0: tie at 0; nt3_r20: −0.0135; nt5_r0: −0.0071; nt5_r20: −0.0250). The retention claim has no support at the level of the raw R matrix.

The director's RESULT.md recorded the risk ("artifact of how forgetting is defined when per-task accuracy is low"); the recomputation confirms it is realized, decisively, at both nt3 cells. **This alone invalidates promotion.**

## CHECK 2 — forgetting vs backward_transfer double-count → **CONFIRMED exact negatives. MINOR (already caveated).**

`max|forgetting + backward_transfer| = 0.00e+00` across all 10 B2 sequences in every cell → `max_{i>=j} R[i,j] = R[j,j]` always (peak is the immediate post-task diagonal; no later task ever improves an earlier one). So forgetting and BWT are one effect, not two. The machine verdict's `cells_metrics_B2_beneficial = [nt3_r0:forgetting, nt3_r0:backward_transfer, nt3_r20:forgetting, nt3_r20:backward_transfer]` **over-counts 2 effects as 4.** RESULT.md item 4 already states this caveat correctly. (It also means "peak" = "how well B2 learned the task," reinforcing Check 1: B2 simply learns each task less well.)

## CHECK 3 — nt5 accuracy sign-flip (r0 +0.023 vs r20 −0.033) → **contradictory; neither is a clean benefit. MAJOR.**

Recomputed final_accuracy paired diffs (n=10):
- **nt5_r0:** mean +0.0230, 8 pos / 2 neg, boot CI [+0.006, +0.040], p_t=0.036 — leans positive.
- **nt5_r20:** mean −0.0331, 2 pos / 8 neg, boot CI [−0.056, −0.011], p_t=0.026 — leans negative.

Same mechanism, same sequence length, opposite sign depending only on replay budget. This is a replay×STP interaction of inconsistent sign, not a robust accuracy effect; it is exactly the pattern a high-variance family produces by chance. The only unambiguous reading is the **harmful** cell (nt5_r20, −0.033). No coherent accuracy benefit.

## CHECK 4 — Multiple comparisons → **only the artifact survives. MAJOR.**

Family = 4 cells × {final_accuracy, forgetting} = 8 tests (BWT dropped as exact-neg of forgetting; retention is a correlated re-expression). Paired-t p-values, Holm and Benjamini-Hochberg at α=0.05:

| rank | test | mean Δ | p_raw | Holm sig | BH sig |
|---|---|---|---|---|---|
| 1 | nt3_r20:forgetting | −0.0460 | 0.0045 | **YES** | **YES** |
| 2 | nt5_r20:final_accuracy | −0.0331 | 0.0263 | no | no |
| 3 | nt3_r0:forgetting | −0.0547 | 0.0305 | no | no |
| 4 | nt5_r0:final_accuracy | +0.0230 | 0.0358 | no | no |
| 5-8 | (rest) | — | ≥0.135 | no | no |

**Only `nt3_r20:forgetting` survives correction** — and Check 1 shows that cell is the learning-deficit artifact (B2 peaks 0.0595 lower, retains 0.0135 less). `nt3_r0:forgetting` (the cell the headline leans on) does **not** survive. Neither nt5 accuracy effect survives. After correction there is **no surviving genuine benefit.**

## CHECK 5 — Leakage / capacity → **PASS. No finding.**

- Capacity: `trainable_params_per_arm = {B0: 108544, B2: 108544}`, `capacity_matched=True`. STP seam adds zero params (IdentityMechanism vs ShortTermPlasticity, both pure-arithmetic). ✓
- Homeostasis isolation: `homeostasis_installed=false`; `_arm_seams` installs no Homeostasis for B0/B2. B2 is cleanly isolated from B4. ✓
- Leakage-safety (code, run_cl_b2b4.py L140-156, L186-253): inference logits masked to `classes seen-through-current-task` (a function of training progress, never the per-sample task id); TEST subset frozen and used only to fill the reported R matrix; within-task eval uses a 15%-held-out-from-TRAIN split, never TEST. Pairing is per-(nt,replay,ordering,seed) with shared init/data-order/aug/replay-buffer; B2 deterministic → bit-identical same-device pairing. No seed/ordering leakage found. ✓

## CHECK 6 — n=10 adequacy (5 seeds × 2 orderings) → **effectively ordering-limited; nt3_r0 is one-ordering. MAJOR.**

The 10 points are 5 seeds × **2 fixed orderings**, not 10 independent draws. Per-ordering breakdown of the forgetting paired diffs:

- **nt3_r0:** ordering-0 mean **−0.1059**, ordering-1 mean **−0.0034** — a ~30× disparity; the "effect" is essentially carried by a single task ordering and vanishes in the other. Generalization across orderings is **not** demonstrated.
- **nt3_r20:** ordering-0 −0.0388, ordering-1 −0.0533 — consistent across orderings (the more credible of the two cells, but still the Check-1 artifact).

With only 2 orderings, across-ordering generalization is essentially untested, and treating n=10 as independent overstates power — especially at nt3_r0, where the headline effect is ordering-specific. The animal of analysis should be seed×ordering with explicit ordering heterogeneity reported; it is not n=10 i.i.d.

---

## Fidelity cross-check
Recomputed forgetting paired-diff means match the stored audited values exactly: nt3_r0 = −0.0547, nt3_r20 = −0.0460 (stored `paired_diffs` reproduced byte-for-byte). The arithmetic in RESULT.md is correct; the **interpretation** of that arithmetic as a retention benefit is what fails.

## Finding severities
- **BLOCKER (Check 1):** nt3 forgetting reduction is a learning-deficit artifact (lower peak, equal-or-worse absolute retention; nt3_r0 retains zero in both arms).
- **MAJOR (Check 4):** only the artifact cell survives Holm/BH; no genuine benefit survives correction.
- **MAJOR (Check 3):** nt5 accuracy sign-flips with replay — no coherent accuracy benefit; one clearly harmful cell.
- **MAJOR (Check 6):** nt3_r0 effect is ordering-specific (ord0 −0.106 vs ord1 −0.003); n≠10 i.i.d.
- **MINOR (Check 2):** forgetting/BWT exact negatives → machine verdict over-counts 2 effects as 4 (RESULT.md already caveats).
- **PASS (Check 5):** capacity-matched, STP isolated, protocol leakage-safe.

## Promote-or-not
**Do NOT promote as a CL benefit, not even a bounded niche.** Demote to a negative result. The honest one-line record: *"Isolated short-term plasticity provides no continual-learning retention benefit; the apparent short-sequence forgetting reduction is a definitional artifact of lower peak learning (B2 never retains more in absolute terms; at replay=0 both arms retain zero)."* No re-run is required to reach this conclusion — the raw R matrices already on `.21` are dispositive. If the director wishes to salvage anything, the only defensible positive statement is accuracy-neutrality at nt3 combined with a harmful cell at nt5_r20 — i.e. B2 is at best harmless-and-sometimes-harmful, consistent with the owner-want-#1 NEGATIVE.
