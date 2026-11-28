# EXP-WORM-H1 — Independent Confirmatory Re-Review (v2 pre-registration: `DESIGN.md` @ 2f2df52)

**Reviewer:** independent confirmatory (B1-readiness campaign) · **Date:** 2026-11-25 · **Resource:** CPU-only; read-only on
`trials.npz` (metadata/counts only); no sweep, no compute job, no write to any protected artifact (frozen fits, `.22`,
forge-train, DB listener, ORKB). `DESIGN.md` NOT edited.
**Mandate:** verify that the v1 review's 4 MAJOR / 4 MINOR are *genuinely* closed (not cosmetically), and stress-test the
**v2 re-centring on N2 (own-vs-mismatched-animal) as the primary decisive statistic** for NEW issues. Return
CLEAR-TO-BUILD / CHANGES-REQUIRED / NO-GO and an explicit go/no-go on proceeding to the τ-swept confirmatory power-sim
(the first gated BUILD step). Adversarial but fair — a false CLEAR here wastes the campaign's first real compute run.

---

## VERDICT: **CLEAR-TO-BUILD**

All **4 MAJOR genuinely closed**, all **4 MINOR closed**. The v2 re-centring on N2 is **sound, leakage-safe, and
verified well-powered**, and — contrary to a worry one might raise — it *strengthens* the design rather than opening a new
hole: I independently reproduced the N2 coverage and additionally checked the one thing N2-as-primary newly leans on (the
size of the *shared responder set* actually scored per swap), and it is healthy. Three **NEW-MINOR** items remain, none of
which make the power-sim falsely reassuring and none of which block *starting* it; they are pre-**freeze** conditions
(i.e. settle them inside / alongside the power-sim, before the real-response run), not pre-power-sim blockers.

**Finding count: 0 BLOCKER · 0 MAJOR-open · 4 MAJOR-closed · 3 NEW-MINOR (pre-freeze).**

**Coverage re-verification (read-only, `trials.npz`, independently recomputed this pass — every headline reproduces):**

| Quantity | DESIGN v2 claim | My recompute | Status |
|---|---|---|---|
| animals · stim · resp · trials | 104 · 222 · 283 · 98,340 | 104 · 222 · 283 · 98,340 | **exact** |
| per-animal distinct stim (median) | 12 | 12 | **exact** |
| usable animals (≥11 eligible stim-ids, ≥5 resp each) | 61 | 61 | **exact** |
| within-animal (animal × held-stim) instances | ~1,165 | 1,165 | **exact** |
| N2-defined instances | 95.5% | 1,113 / 1,165 = **95.5%** | **exact** |
| animals with ≥10 N2-defined held stims | all 61 (median 17) | 61 / 61, median 17, min 10 | **exact** |
| responders / eligible instance (median) | 57 ("v1's ~30 was conservative") | **60** | **honest (v2 under-claims by 3)** |

The responders figure lands *slightly above* v2's stated 57 — i.e. v2 remains conservative on the power-favourable side,
exactly the honest direction. The coverage gate is real and, if anything, modestly understated.

---

## Per-MAJOR closure verdict

### MAJOR-1 — N1 under-specified / ported Flavell trap / false "same experiment" → **GENUINELY CLOSED** (with one NEW-MINOR accuracy caveat, below)

- **(a) Does N2-as-primary resolve the central fork (structure-insufficient vs across-animal-channel-exhausted)? — YES.**
  N2 (own-calibrated model does *worse* on a foreign animal, `Δ_mm>0`) is a direct test of whether within-animal
  calibration carries signal that across-animal pooling discards. `Δ_mm>0` ⇒ individual-specific signal exists in the
  favourable regime ⇒ the across-animal **channel/ceiling** was a real limiter (S1). A tight `Δ_mm≈0` ⇒ within-animal
  re-splitting recovered no individual-predictive advantage ⇒ S1 pooling was **not** the sole binding constraint. That maps
  one-to-one onto WP-C's fork, and it does so **without any simulator self-reference** (a contrast of two real animals'
  data under a transferred model). Promoting it from the fragile arm to the primary arm is a substantive strengthening, not
  a relabel. **Resolves the fork.**
- **(b) New N1 coherent + leakage-safe + distinct from the stimulus-only marginal? — YES.** N1 is now *one* construction: a
  leakage-safe low-rank regression from a **generic-anatomy feature of the held-out stimulated identity** (Cook
  out-edge/sign/degree onto the shared responder set) → responder amplitudes, fit on TRAIN stims only, rank-CV'd
  k∈{1,2,3,5,8}, max-over-k. Because the regressor is a feature *of the held stimulus*, it can predict a fully-held-out
  stimulus row — the exact objection in v1's MAJOR-1 (a PCA of the train-response matrix has no coordinate for a held
  stimulus and collapses to the marginal). It is strictly a **stronger** null than the stimulus-only marginal (which
  ignores *which* identity was stimulated); the marginal (0.129) is correctly retained as a weaker *reference* bar, not as
  N1. Leakage-safe (held stim/responders/trials excluded from fit and rank-CV). **Coherent and distinct.**
- **(c) Is Δ_mm just a relabelled SNSR-01 (+0.0225)? — NO.** SNSR-01's +0.0225 is *anatomy-twin beats stimulus-only
  marginal, across-animal (pooled regime)*. Δ_mm is *own-animal-calibrated model beats a foreign-animal model on the
  identical within-animal held-out responses*. Different estimand, different regime, different confound killed. The v1
  crux ("Δ_pop risks being a relabelled connectome-beats-marginal = SNSR-01") is dissolved by (i) demoting N1 to a
  *supporting* null and (ii) making the **primary** statistic Δ_mm, which is not an anatomy-vs-marginal contrast at all.
  **Not a relabel.**
- **(d) Is the WP-F A1 "divergence not same-experiment" now honest? — SUBSTANTIVELY YES, with a prose-accuracy caveat
  (NEW-MINOR-1).** The *substance* of the divergence is correct and load-bearing: the Flavell/Hydra low-rank trap predicts
  a held-out *neuron* from the *observed* surrounding population at test, so shared geometry has something to lean on;
  under H1 nothing of the held *stimulus* is observed at test, so that null does **not** port — which is precisely why N1
  had to be re-specified. That reasoning is honest and right. **However**, v2 states the divergence as "WP-F A1 … holds out
  a NEURON," whereas WP-F's own §7 A1 proposal is explicitly **"leave-one-stimulated-identity-out"** — i.e. A1 holds out a
  *stimulus*, the same unit as H1. The genuine relationship is therefore: H1 and WP-F §7 A1 share the held-out unit, and
  H1 **corrects** A1's null (A1 mis-ported the Flavell low-rank null onto a stimulus-held-out design). v2 instead
  re-attributes A1 to the neuron-held-out (ALLEN01/Q9) *method class*. The science is unaffected (the N1 re-spec stands
  either way), but the narrative misdescribes WP-F §7. See NEW-MINOR-1.

### MAJOR-2 — τ asserted / power-sim can't validate τ / wrong (absolute) effect anchor → **GENUINELY CLOSED**

- **Estimator leakage-safe? — YES.** τ̂ is the between-animal SD of the **train-fold** paired advantage (own-train-skill −
  null-train-skill), bias-corrected by subtracting the within-animal sampling term s_a. It reads TRAIN folds only; the
  held-out responses that define the confirmatory contrast never enter it. Clean.
- **Gate genuinely binds (not self-fulfilling)? — YES.** v1's defect was a response-noise-only sim that could only bound
  the H0 SD and never the σ_between term that *contains* τ, so the gate was clearable by construction. v2 **injects an
  explicit advantage-heterogeneity term τ**, sweeps τ∈[0, τ_max] with τ_max = the empirical upper-90% bound, and requires
  **MDE(τ_max) < δ_equiv on Δ_mm**. The §4 arithmetic flips sign across the plausible range and I re-derived it:
  at τ=0.05, σ_between=√(0.05²+0.025²)=0.0559 → MDE=2.80·0.0559/√61=**0.020 < 0.0225** (pass); at τ=0.10,
  σ_between=0.1031 → MDE=**0.037 > 0.0225** (fail). So whether H1 is powered is decided by where empirically-estimated
  τ_max lands — the gate can and will return NO-GO. **Binds.** The effect anchor is correctly moved to the own-vs-null
  **advantage** (Δ_mm/Δ_pop), and v1's "recover 10–20% of the 0.61-vs-0.11 absolute gap" anchor is withdrawn in text.
- *Residual (not a defect, noted):* the train-fold advantage SD is a *proxy* for the held-out advantage SD and need not be
  identical; the design hedges correctly by using the **upper** τ bound and tasking the power-sim to reconcile the two
  estimation routes. Acceptable; the power-sim is the right place to confirm it.

### MAJOR-3 — pooled, own-model-only gate (floor dilution + no null-adequacy) → **GENUINELY CLOSED**

- **False-BOUNDED-NEGATIVE (floor dilution) closed:** GATE A is now a **per-animal inclusion filter** — an animal enters
  the Δ contrasts only if its own model clears its own within-animal label-shuffle; floored animals are **excluded, not
  averaged in**; and the decisive Δ must **agree** on the qualifying subset *and* all 61 (sign + significance), with
  divergence routed to **INCONCLUSIVE (training-limited), never BOUNDED-NEGATIVE**. That subset-vs-all-61 agreement
  requirement is a strong anti-gaming constraint that closes the dilution path the pooled v1 gate left open.
- **False-GO (under-fit null) closed:** GATE B is a **symmetric null-adequacy check** — the N1 regression *and* the N2
  foreign model must each clear *their own* within-animal shuffle; an under-fit null routes that animal/contrast to
  INCONCLUSIVE, not GO. A GO can no longer ride "own fits, null couldn't be fit."
- Both v1-named failure modes are addressed symmetrically. *Residual completeness item → NEW-MINOR-2 (pin the per-animal
  shuffle α, shuffle count, and the multiple-testing handling across 61 simultaneous per-animal tests before freeze).*

### MAJOR-4 — BOUNDED-NEGATIVE over-licenses under retained S2 → **GENUINELY CLOSED**

The S1/S2 asymmetry is now stated in §1 ("GO is S2-clean; BOUNDED-NEGATIVE is S2-confounded") **and carried into the §6
decision table**: a BOUNDED-NEGATIVE licenses only "S1 across-animal pooling was not the **sole** binding constraint" and
routes the program to **exclude S2 next (run H3 / WP-F A2 calcium re-scoring)** — explicitly **not** to MMB/B1. The v1
§6-vs-§7 inconsistency (S7 conceded S2 but §6 licensed past it) is resolved; §6 and §7 are now consistent. This is a
substantive scoping fix, not a cosmetic hedge. **Closed.**

### MINORs — all CLOSED

- **MINOR-1** (per-animal DOF): pinned to the frozen CELEGANS01 twin — exactly **3 scalars** (`alpha`, `w_gj`,
  sign-threshold), grid-searched on TRAIN stims only, **no per-edge free parameters**. Auditable, small leakage surface.
- **MINOR-2** (δ_equiv commensurability): argued rather than assumed (same amp-Spearman metric; within-animal **paired**
  contrast has lower variance ⇒ porting the across-animal floor is conservative on detection); final re-expression in
  paired units correctly **deferred to the power-sim** rather than pre-decided.
- **MINOR-3** (~30→57 responders): corrected; my recompute (median 60) confirms the correction and shows v2 is still
  slightly conservative.
- **MINOR-4** (N2 under-sold): corrected and credited; the 95.5% / all-61-≥10 / median-17 figures reproduce exactly.

---

## NEW-issue check — does making N2 primary introduce anything new?

I specifically stress-tested the four hazards the mandate named for the N2 re-centring.

1. **Leakage-safety of the mismatched-animal pairing — CLEAN.** In each A→B swap, "own" = B's model scored on **B's**
   held-out responses; "foreign" = A's model scored on **B's** held-out responses, with A≠B disjoint animals/trials and
   A's model never having seen any of B's data. No shared trials, no shared animal, no identity leak (the connectome is
   generic, so no per-animal structure leaks either). The swap is a nested resampling level *inside* the animal cluster,
   and the paired difference is taken **inside** each A→B swap (never own − mean-of-foreign — the R2/F2 fix). Leakage-safe.

2. **Own-vs-foreign confounded by per-animal SNR / coverage? — FIRST-ORDER CANCELLED; a second-order residual → NEW-MINOR-3.**
   Both predictions in Δ_mm are scored on the **identical target** (B's held-out responses), so the *target's* SNR/noise is
   common to both arms and **cancels** in the paired difference — the dominant SNR-confound is structurally removed. The
   remaining asymmetry is *training-set size*: B's own model is trained on B's stims, A's on A's. If "own" animals
   systematically had more training data, Δ_mm could be inflated for a non-individual reason. Two things bound this: (i)
   every usable animal serves as **both** own (as B) and foreign (as A) across the full design, so train-size advantage is
   symmetric in expectation; (ii) GATE B already requires the foreign model to clear its own trainability floor. What is
   *not* yet pre-registered is an explicit check that Δ_mm is not explained by the per-swap train-size difference — cheap
   to add (NEW-MINOR-3).

3. **I additionally probed the one substrate N2-as-primary newly depends on — the *shared responder set* actually scored
   per swap** (N2 is defined only on shared (stim,resp) identities, so a high *instance* coverage could still hide thin
   per-swap overlap). It is healthy: **per-swap shared-responder overlap median 26, p10 = 16, 0% of swaps below 5
   responders** (11,614 swaps); per-instance best-foreign overlap median 36, **minimum 13**. So every N2 Spearman is scored
   on a substantial responder set — the N2 arm is not quietly resting on 3–4-point rank correlations. This is a genuine
   *credit* to the re-centring, not a defect.

4. **Conjunction rule frozen correctly? — YES.** A GO requires **Δ_mm > δ_equiv (N2 primary) AND Δ_pop > 0 (N1 supporting)
   AND GATE A AND GATE B**, animal-clustered CIs excluding 0 at the MDE, robust across subset-vs-all-61 (§2, §6). The
   "must beat BOTH nulls" conjunction is pre-registered and frozen before any real-response scoring.

5. **Is δ_equiv appropriate for Δ_mm specifically? — HANDLED HONESTLY, deferred to the power-sim.** δ_equiv=+0.0225 is
   SNSR-01's across-animal skill difference; the GATE applies it to a within-animal paired advantage. The design does not
   hard-assert commensurability — it tasks the power-sim to express MDE, τ, and δ_equiv in the same within-animal
   paired-advantage units **and report whether δ_equiv needs re-expression** before the run-once. That is the right place
   to settle it; applying the across-animal floor in the interim is conservative on detection (paired variance is lower).

**Net NEW-issue finding:** the N2-primary re-centring introduces **no new MAJOR**. It is leakage-safe, the paired-on-same-
target structure cancels the first-order SNR confound, and the per-swap responder overlap is robust. The only genuinely new
item is the un-pre-registered train-size covariate check (NEW-MINOR-3).

---

## The three NEW-MINOR items (pre-FREEZE, not pre-power-sim)

- **NEW-MINOR-1 (accuracy of the A1 divergence narrative).** v2's "WP-F A1 holds out a NEURON" misdescribes WP-F §7, whose
  A1 is "leave-one-stimulated-identity-out" (a *stimulus*-held-out design). The honest framing is: H1 and WP-F §7 A1 share
  the held-out unit; H1 **corrects A1's null** (A1 mis-ported the Flavell low-rank trap onto a held-out-stimulus design).
  The N1 re-specification stands regardless, so this is a one-line prose correction for the record, not a design change.
- **NEW-MINOR-2 (pin the GATE A/B shuffle machinery).** The gate *mechanism* is correct, but the per-animal label-shuffle
  threshold (α per animal), the shuffle count, and the multiple-testing handling across 61 simultaneous per-animal
  trainability/adequacy tests are not numerically pinned. Pin them in the frozen pre-registration (and have the power-sim
  report MDE sensitivity across the plausible qualifying-N_c range, since GATE A sets N_c and N_c drives MD(τ) via √N_c).
- **NEW-MINOR-3 (train-size covariate for N2).** Pre-register a cheap check that Δ_mm is not explained by the per-swap
  (own_train_size − foreign_train_size) difference (partial correlation / covariate on the per-swap advantages), closing
  the second-order "better-trained, not individual" path on the now-primary arm.

None of these alters the power-sim's inputs in a way that could make it *falsely reassuring*: NEW-MINOR-1 is documentation;
NEW-MINOR-3 affects real-run interpretation, not the synthetic MDE; NEW-MINOR-2 is already implicitly respected if the
power-sim runs on the realistic qualifying N_c (which the §4 spec requires). They are freeze-gate conditions.

---

## Recommendation on proceeding to the τ-swept confirmatory power-sim

**PROCEED.** Run the confirmatory, τ-swept power-simulation now — it is the correct next gate and, with the four MAJOR
fixes in place, it is a **genuine abort gate** (upper-τ, advantage-anchored, injected-heterogeneity) rather than the
self-fulfilling one v1 flagged. Required of the sim, as pre-registered in §4 and re-affirmed here: (1) derive τ̂
leakage-safe from train-only advantages and sweep τ∈[0, τ_max]; (2) inject the explicit advantage-heterogeneity term;
(3) target the own-vs-null **advantage** (Δ_mm primary, Δ_pop supporting), not absolute skill; (4) run on the **realistic
qualifying N_c** (not an optimistic 61), reporting **MDE(τ)** and confirming **MDE(τ_max) < δ_equiv on Δ_mm** before any
real-response scoring; (5) report whether δ_equiv needs re-expression in paired-advantage units. If MDE(τ_max) > δ_equiv,
the design honestly returns **NO-GO-TO-BUILD** at that step — as intended.

The three NEW-MINOR items are **pre-freeze** conditions (settle them in the frozen pre-registration that the power-sim
output feeds into), **not** blockers to starting the power-sim.

---

## Handback summary

- **Verdict: CLEAR-TO-BUILD.**
- **MAJORs genuinely closed: all 4** (1 N1/fork re-centring; 2 τ derivation + binding gate; 3 symmetric per-animal gate;
  4 scoped negative-licensing). Not cosmetic — each addresses the v1 crux substantively, and coverage/N2 claims reproduce
  exactly against `trials.npz`.
- **New issue from the N2-primary re-centring:** no new MAJOR. N2 is leakage-safe, the paired-on-same-target structure
  cancels the first-order per-animal SNR confound, and the per-swap shared-responder overlap is robust (median 26, min 13).
  Three NEW-MINOR pre-freeze items: (1) the A1-divergence prose misattributes WP-F §7 A1 as neuron-held-out when it is
  stimulus-held-out (substance unaffected); (2) pin the GATE A/B shuffle α / count / multiple-testing; (3) pre-register a
  train-size covariate check for Δ_mm.
- **Go/No-go on the confirmatory power-sim: GO (proceed).** It is now a real abort gate; the three NEW-MINOR items are
  pre-freeze, not pre-power-sim.

---

*Confirmatory review / analysis only. No build, freeze, run, sweep, or download performed; the only data read was the
committed derived cache `trials.npz` (metadata/counts, read-only) — every coverage number independently reproduced
(104/222/283/98,340; 61 usable; 1,165 instances; N2 95.5%, all 61 ≥10, median 17; responders median 60; per-swap shared
overlap median 26, min best-overlap 13). `DESIGN.md` not edited; no frozen fit, `.22`, forge-train, DB listener, or ORKB
record modified or write-queried. MEASURED / INFERRED / MODEL-PREDICTED and Identified / Reconstructed kept distinct;
negatives preserved.*
