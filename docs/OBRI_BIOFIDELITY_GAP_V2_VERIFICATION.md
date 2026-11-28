# OBRI Biofidelity Gap Report v2 (WP-C) — Independent Adversarial Verification

**Date:** 2026-11-25 · **Role:** independent adversarial verifier (B1-readiness campaign) · **Resource:** CPU-only, read-only source/file inspection + one lightweight metadata count on the committed derived cache.
**Target:** `docs/OBRI_BIOFIDELITY_GAP_REPORT_V2.md` (WP-C, commit 0164e82).
**Mandate:** verify-or-break the two load-bearing claims before the director acts (tightening the ORKB claim / authorizing an experiment); give a preliminary GO/NO-GO-to-design read on the implied experiment (H1). Adversarial but fair.
**Boundaries honored:** no protected-artifact writes (frozen fits, `.22`, forge-train, DB listener untouched); no bulk download (only the already-on-disk `trials.npz` derived cache was read); no edit to the WP-C report or ORKB. This document promotes nothing; the director acts on it.

---

## Verdict summary

| Claim | Verdict | One line |
|---|---|---|
| 1 — "weakly independent" / shared-substrate | **CONFIRMED** | Artifact-level map is accurate line-by-line; "weakly independent" is a fair statement about *generalization breadth*, not the naive "shared held-out set = not independent" error. |
| 2 — ceiling as unexcluded common cause → tighten the ORKB claim | **PARTIALLY CONFIRMED** | The ceiling-as-common-cause is real, measured, and correctly traced; but the proposed tightening adds **no precision** over the already-promoted claim, whose caveat (a) already encodes it. |
| 3 — H1 same-animal held-out feasibility | **GO-to-DESIGN** | Per-animal stimulation coverage is ample (61 animals ≥11 eligible stim-ids; ~1,165 within-animal held-out instances) — the N=1 / no-signal walls that killed Fish1.5 / Flavell are absent. Decisive powerability is a design risk, not a coverage blocker. |

---

## Claim 1 — "weakly independent" / shared-substrate — **CONFIRMED**

### 1a. The artifact-level map is accurate (verified by direct code/file inspection this pass)

Every cited sharing was checked against source:

| WP-C assertion | Verification | Status |
|---|---|---|
| CELEGANS01 / SNSR-01 / SNSR-02 / receptor-sign-L2 all read the same derived file `EXP-CELEGANS01/cache/trials.npz` | `worm_infer.py:107` loads `CEL01/cache/trials.npz`; header comment `:97` = "mirror run_snsr01_real.py EXACTLY; no new external data, on-disk cache only"; `snsr01_twin.py:116-118` (`MeasuredFunctional` wraps "EXP-CELEGANS01 `trials.npz`"); `snsr02_hopstrat.py:44` `import snsr01_twin as T` (reuses the harness verbatim) | **CONFIRMED** |
| Same committed 145-train / 29-held identity split, read from `result_celegans01.json` | `result_celegans01.json → holdout`: `n_train_identities=145`, `n_held_identities=29`, `n_eligible=174`; `worm_infer.py:118` reads `held_identities` from that JSON; `snsr01_twin.py:52` ("Reuse the COMMITTED EXP-CELEGANS01 … split read-only") | **CONFIRMED** (WP-C's "174-eligible/145-train/29-held" is correct; note `snsr01_twin.py:52`'s *comment* says "144-id" — that 144 is `n_eligible_ge2_animals`, a stale label in the comment, not in WP-C) |
| Same observation model (ΔF/F; baseline 10 s / response 20 s; conf 0.75; sign-thr 0.1; pooled by identity) | `result_celegans01.json → observation_model` matches WP-C exactly (baseline_s 10, response_s 20, confidence_threshold 0.75, sign_thr_dff 0.1); propagated through `trials.npz` | **CONFIRMED** |
| `stimulus-only` 0.129 as the shared bar (L1 excepted) | `snsr01_twin.py:91` `STIMULUS_ONLY_BAR = 0.129`; `result_celegans01.json` stimulus_only amp = 0.12909; L1 correctly marked "—" (it uses the target-marginal 0.545) | **CONFIRMED** |
| Receptor-sign L2 and L1 share `receptor_sign_table.npz` | `exp_worm_l1.py:53` lists `receptor_sign_table.npz` in `FROZEN_INPUTS` (L1 also shares `frozen_twin.pkl` + `cook_herm.npz` from CELEGANS01) | **CONFIRMED** |
| Genuine independence spans the model/estimator axis (linear twin → learned first-hop g → ABC graded → parameter-free reach → MLP) | Confirmed by the distinct model classes in `snsr01_twin.py` (`LinearAnatomyIncumbent`, `FunctionalConnectivityTwin`), `snsr02_hopstrat.py` (`M1FirstHopOnly`, `M3Explicit2Hop`), and the cited CELEGANS03-H5 MLP refutation | **CONFIRMED** |

One honest nuance WP-C already flags correctly: **L1 does not literally share `trials.npz`** — it consumes its own sealed participation observations (`DANDI001075-stim-participation`), but with the same extraction convention, the same split, and the same sign table. WP-C's table footnotes this ("own on-disk cache, same extraction convention"). Fair.

### 1b. Adversarial check: is "weakly independent" overstated?

**No — and WP-C does not commit the naive error.** The subtle trap is that *sharing the same held-out set + baseline is correct practice* (models should be judged on the same held-out set), so shared inputs are not, by themselves, a loss of independence. WP-C's verdict is not about evaluation hygiene; it is about **what the convergence can and cannot generalize to**, and it draws that line correctly:

- **NOT compromised** (survives): (i) the validity of each individual negative; (ii) the model-class-independence conclusion — five estimator classes spanning 0→6 fitted DOF, linear and nonlinear, all land the same side, and **CELEGANS03-H5 explicitly refutes "models too simple"**; (iii) the correctness of using one shared held-out set.
- **Compromised** (the real cost): the five are **not** five independent indictments of the *shared* assumptions (across-animal pooling S1, calcium S2, efficacy∝count S4, generic connectome S7). A single bias in the one ΔF/F extraction / pooling regime / split propagates bit-identically into all of them. So "five independent lines of evidence that *anatomy + inferred biology is insufficient in general*" would over-generalize; the honest reading is "one well-controlled observation replicated across estimators."

That is exactly the distinction WP-C draws (Part A.2, and PART I). The "weakly independent" label compresses "independent on the estimator axis, dependent on the data/observation/pooling/split axis" — which is the accurate decomposition, and it does **not** impugn the experiments' validity, only the breadth of the induction. **CONFIRMED.**

(Minor framing note, non-blocking: SNSR-01 is strictly the *first-hop positive exception*, not a pure negative; WP-C is internally aware of this and the promoted claim carves it out. Counting it among "the five convergent negatives" is loose shorthand, not an error.)

---

## Claim 2 — ceiling as unexcluded common cause → tightened ORKB claim — **PARTIALLY CONFIRMED**

### 2a. Do the ceiling numbers trace? — YES

All of WP-C's ceiling numbers trace verbatim to `experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md` (and its review):

| WP-C number | B1_FEASIBILITY_STUDY source | Status |
|---|---|---|
| intra-animal test-retest r = 0.61 | Part 1 table, line 50 | **CONFIRMED** |
| across-animal r = 0.11 (0.10 responsive) | Part 1 table, line 51 | **CONFIRMED** |
| animal-idiosyncrasy ≈ 4.55× signal | §"two-level decomposition", `α = 4.55 × signal` | **CONFIRMED** |
| across-animal hard ceiling ρ ≈ 0.18 at infinite trials | Part 1 ceiling table, k=∞ row | **CONFIRMED** |
| twin already at the ceiling (0.1515 vs stim 0.129) | `EXP-SNSR-01_RESULT.md` (0.1515 vs 0.1291, +0.0225, CI[0.0050,0.0405]); B1 study lines 91-92 | **CONFIRMED** |

The mechanism is sound: the across-animal reliability ceiling is a **measured** property of the pooling regime, it caps **both** the twin and the stimulus-only baseline, and because all five live in that regime and none varied it, it is a genuinely **unexcluded** alternative cause of the *relative* negatives (a low absolute ceiling compresses the headroom any estimator has to beat the marginal). This part of Claim 2 is correct and well-argued.

### 2b. Adversarial check: does the tightened claim add precision over the promoted one? — NO

This is where Claim 2 overreaches. The currently-promoted `CLM-WORM-CONVERGENT-NEGATIVE-SCOPED` (`orkb/seed/convergent_negative_scoped.json`, live on `.20`) **already** contains, verbatim:

> "CAVEATS THAT BIND THE CLAIM: **(a) ACROSS-animal only — the across-animal reliability ceiling (r=0.11 vs intra-animal 0.61) is an unexcluded alternative cause; same-animal is UNTESTED**; (b) [INFERRED] properties only …; (c) anatomy is NOT worthless — it buys a first-hop increment; (d) bounded by n=29 … GCaMP …"

WP-C's proposed replacement — *"no estimator class extracts deep across-animal function from this inferred-structure substrate beyond a trivial marginal, on a channel whose reproducibility ceiling may itself be binding"* — is a **restatement** of caveat (a) + the already-present "across-animal, inferred-structure, trivial-marginal" scope. Side-by-side:

- "no estimator class" — the promoted claim already enumerates four model classes and names the model-class span; the point is already made (and H5 is linked).
- "reproducibility ceiling may itself be binding" — the promoted caveat (a) is in fact **stronger and more precise**: it gives the numbers (r=0.11 vs 0.61) and calls the ceiling an "unexcluded alternative cause," not merely "may be binding."
- WP-C's version silently **drops** the explicit first-hop-positive carve-out (SNSR-01 +0.0225) and the decisive-null detail (p=0.22/0.89) that the promoted claim keeps.

So the tightening would be **lateral churn at best, a slight loss of precision at worst**. The one genuine contribution of WP-C here is the *quantitative sharpening* of the mechanism (4.55× idiosyncrasy; hard ceiling 0.18; twin sitting at it) — but that is **corroborating evidence for the existing caveat (a)**, not a reason to rewrite the claim statement.

**Recommendation on the ORKB claim: LEAVE AS-IS.** The promoted claim already encodes the ceiling as an unexcluded common cause with the numbers. If the director wants to capture WP-C's contribution without churn, the correct action is to **attach `B1_FEASIBILITY_STUDY` as an additional corroborating source on caveat (a)** — not to change the claim text. Do not rewrite the statement.

---

## Claim 3 — H1 (same-animal within-individual held-out) — **GO-to-DESIGN**

H1 = a within-animal re-split of DANDI:001075 (hold out one stimulated identity, predict it from that animal's *other* stimulated responses), vs across-animal pooling, with a mismatched-animal control. WP-C correctly flagged that **per-animal stimulation coverage must be verified first**. I verified it (lightweight count over the already-on-disk `EXP-CELEGANS01/cache/trials.npz`; no download):

```
104 animals · 222 distinct stim identities · 283 resp · 98,340 trials
Per-animal distinct stimulated identities: min 1 / median 12 / mean 13.6 / max 36
  animals with ≥5 stim-ids:  87
  animals with ≥10 stim-ids: 68
  animals with ≥15 stim-ids: 41
Per-animal stim-ids with ≥5 distinct responses (eligible as within-animal held-out targets):
  median 12 ; 68 animals ≥10 ; 25 animals ≥20
Usable for within-animal leave-one-stim-out (≥11 eligible stim-ids, i.e. ≥10 train + 1 held): 61 animals
Total (animal × held-stim) within-animal test instances: ~1,165
```

### Why this is GO-to-DESIGN (coverage wall absent)

- **The walls that killed the prior same-animal attempts are NOT present here.** Fish1.5 is N=1 same-animal (no within-animal replication); Flavell (DANDI:000776) returned no signal / underpowered on individual function; Hydra carries a high prior of the low-rank ensemble-redundancy trap. H1 on DANDI:001075 has **61 animals** each with ≥11 held-out-able stimulated identities and whole-brain responses per stim — ample coverage for a within-animal LOO design with a mismatched-animal control, pooled across 61 animals (~1,165 instances).
- **H1's target is structurally different from the Flavell/Hydra trap.** Those predict a held-out *neuron's spontaneous activity* from population co-activity (dominated by global/low-rank signal). H1 predicts a held-out *stimulated identity's causal response profile* from the same animal's other single-neuron perturbations — a perturbation structure the low-rank global-signal confound does not trivially solve.

### Why it is GO-to-DESIGN and NOT GO-to-run (the honest residual risks the design must clear)

1. **Pre-commit the mismatched-animal control AND a low-rank / shared-latent null.** Without the low-rank null, a within-animal "win" can still be ensemble redundancy (the Flavell trap), even on perturbation data. This is the single binding design pre-condition (same lesson as the same-animal dataset sweep, `OBRI_DATASET_INTELLIGENCE_SAMEANIMAL`).
2. **The r=0.61 "headroom" is test-retest, not held-out-identity.** The 0.61 ceiling is the reliability of a *repeat of the same condition* in the same animal; it does **not** transfer directly to predicting a *never-modeled* identity within that animal. H1's true estimand sits below 0.61 and is unpinned — the design must define it explicitly and not inherit 0.61 as the expected achievable.
3. **Small per-animal training sets + thin repeats.** A within-animal model trains on ~11 stim-identities (median), and trials-per-condition are thin (median 1, p90 2 — `B1_FEASIBILITY_STUDY` §Type-2). Per-animal fits will be noisy; power comes only from pooling the LOO across the 61 animals. The design must power-check that the within-animal model is strong enough to clear its *own* mismatched-animal control, not just that coverage exists.

**Net H1 signal: GO-to-DESIGN** — DANDI:001075 plausibly has enough per-animal stimulation+recording coverage for a within-animal held-out test with a mismatched-animal control (61 usable animals, ~1,165 instances), and it is not obviously killed by the N=1 / no-signal / low-rank walls that stopped the prior attempts — **provided** WP-G pre-commits the mismatched-animal + low-rank nulls and treats decisive powerability (not coverage) as the open question the design must settle.

---

## Handback (the required four items)

- **Claim 1 (weakly-independent / shared-substrate): CONFIRMED.** Every cited artifact-sharing verified line-by-line (`worm_infer.py:97,107,118`; `snsr01_twin.py:52,91,116-118`; `snsr02_hopstrat.py:44`; `exp_worm_l1.py:53`; `result_celegans01.json`). "Weakly independent" is a fair statement about generalization breadth; WP-C correctly credits what survives (model-class independence + H5) and does not commit the "shared held-out ⇒ not independent" error.
- **Claim 2 (ceiling as unexcluded common cause → tighten): PARTIALLY CONFIRMED.** Numbers trace exactly to `B1_FEASIBILITY_STUDY` and the mechanism is sound, but the proposed tightening restates (and slightly loosens) what the promoted claim's caveat (a) already says.
- **Claim 3 (H1 feasibility): GO-to-DESIGN.** Coverage verified ample (61 animals ≥11 eligible stim-ids, ~1,165 within-animal held-out instances); the Fish1.5/Flavell/Hydra walls are absent; decisive powerability is a design risk, not a coverage blocker.
- **ORKB-claim recommendation: LEAVE AS-IS** (optionally attach `B1_FEASIBILITY_STUDY` as corroborating evidence to the existing caveat (a); do **not** rewrite the statement).
- **H1 GO-or-NO-GO-to-design: GO-to-design** — reason: DANDI:001075 has adequate per-animal stimulation coverage (61 usable animals, ~1,165 instances) and H1's causal-perturbation target evades the low-rank trap, so the experiment is worth designing; it must pre-commit the mismatched-animal + low-rank nulls and prove powerability, which coverage alone does not guarantee.

---

*Verification only. No frozen fit, ORKB record, or protected artifact (`.22`, forge-train, DB listener) modified or queried-with-writes; the only data read was the already-committed derived cache `trials.npz` (metadata counts, read-only); no bulk download; lawful access. MEASURED / INFERRED / MODEL-PREDICTED kept distinct; negatives preserved; the finding is upheld where real and punctured (Claim 2's tightening) where it restates rather than sharpens.*
