# EXP-WORM C1 — Independent Adversarial Design Review (pre-build)

**Reviewer role:** independent adversarial reviewer (did NOT design C1). CPU-only, read-only.
**Scope:** review the *design* of candidate **C1** (baseline/tonic-activity → inhibition visibility)
BEFORE it is built. No experiment run, no sweep, no fit, no GPU touched, no data committed. The
frozen receptor-sign run (`.22`/`.21`) and its assets were read only (table + provenance), never
modified.
**Date:** 2026-11-24 · **Verdict target:** GO / CHANGES-REQUIRED / NO-GO for *building* C1 (building
remains separately gated behind receptor-sign completion + L1).
**Governing docs:** `docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md` (§6 eval levels, §17 integrity);
`MECHANISM_VALIDATION_BACKLOG.md` §C1; `VALIDATION_HARNESS.md` §5–6.

---

## 0. Verdict

**NO-GO for building C1 as specified.** Two independent BLOCKERS, each sufficient on its own, and
both grounded in the data already on disk (not in opinion):

1. **Construct validity is empirically falsified on the available data.** The receptor-inhibitory
   first-hop structure that C1's model arm and its only declared null (`flip_matched`) are both built
   around **does not predict the measured negative-ΔF/F subset at all.** On the held identities,
   `P(ΔF/F < −0.10 | predicted-inhibitory) = 0.118` vs `P(ΔF/F < −0.10 | predicted-excitatory) =
   0.137` (raw observations; 0.074 vs 0.063 at the edge-pooled level). The endpoint therefore scores
   a **nuisance correlate** (network/indicator/baseline dynamics), not monosynaptic inhibition
   visibility — exactly the "confound shared by the model arm AND every declared null" that WP-F §6
   flagged as the harness's blind spot.
2. **The held test is not powerable.** Restricted correctly to held (29) × first-hop ×
   receptor-inhibitory-covered × recorded, the **positive class is 2 events, on 2 of 29 held
   sources** (ADLL, RIGR, one edge each). A per-source AP endpoint with a held-source paired CI is
   driven by n≈2 informative sources; no honest CI can exclude 0, and a "GO" would be two individual
   edges of noise.

These are not fixable by threshold/arm tweaks: the signal C1 targets is **absent in the only dataset
that can run it now.** C1 as a mechanism-*necessity* experiment is **foregone on DANDI:001075.** A
narrowly-scoped *descriptive* salvage exists (§8) but it is a different, non-GO deliverable and should
be renamed, not shipped under the C1 GO rule.

I preserve this as an honest pre-registered negative (PRD §17). It does **not** contradict the prior
OBRI negatives — it **converges** with them (the binding constraint is measured data, not model class).

---

## 1. Construct validity — **BLOCKER**

**Finding (BLOCKER-1a): the endpoint does not measure inhibition visibility.** C1's claim is that a
non-zero baseline + the real receptor-inhibitory sign pattern reproduces the measured negative-ΔF/F
subset. I tested that claim directly against the on-disk data (`EXP-CELEGANS01/cache/f_sub-*.json`,
110 subjects; `gpu/receptor_sign_table.npz`, 3709 chem edges, 518 inhibitory-covered):

| Held, first-hop, recorded | n | measured ΔF/F < −0.10 | rate |
|---|---|---|---|
| predicted-**inhibitory** (sign=−1) | 27 edges / 110 raw obs | 2 edges / 13 obs | **0.074 / 0.118** |
| predicted-**excitatory** (sign=+1) | 237 edges / 1389 raw obs | 15 edges / 190 obs | **0.063 / 0.137** |

The receptor sign carries **~zero discriminating information** about which first-hop pairs show a
measured negative — if anything the *excitatory*-predicted edges show marginally more negatives. **15
of 17** held measured-negative first-hop pairs sit on edges the model predicts *excitatory*, so a
model that emits negatives on receptor-inhibitory edges mislabels them. The ΔF/F<−0.10 event is
therefore a proxy for something other than monosynaptic inhibition (polysynaptic suppression,
adaptation/decay, baseline normalization, motion) — a **construct the endpoint cannot separate from
the mechanism.**

**Finding (BLOCKER-1b): the shared confound has no matched null.** The declared decisive null
`flip_matched` permutes *which inhibitory edges carry the flip* at fixed per-presyn flip count. It
controls "is it the REAL sign pattern" — but the empirically operative driver of measured negatives
is **not sign**; it is a magnitude/degree/distance/observation-model correlate that `flip_matched`
**preserves unchanged** (it permutes signs, not weights/distances). Both the model arm and
`flip_matched` inherit the same nuisance structure → a spurious separation is possible and would read
as a GO. **Missing matched nulls (all absent):** (i) **degree/synapse-count-matched** (measured
negatives vs non-negatives on predicted-inh held edges have indistinguishable synapse counts — 1–2 vs
median 2 — i.e. strength does not separate them either, underscoring the signal is noise); (ii)
**distance-matched** (short-path responders dominate measured amplitude regardless of sign); (iii) a
**calcium-observation-model / baseline-level-matched** null. The last is the sharpest: ΔF/F is floored
near −1 (global min observed = −0.988) — the indicator compresses negatives asymmetrically, and a
neuron's capacity to show a negative deflection is gated by its baseline fluorescence, **which is the
very quantity C1's model baseline encodes.** That is a near-circular construct: the measured
"inhibition-visible" subset is partly *defined by* baseline, and the model's win could be an
observation-model tautology, not biology.

**Required (if ever revisited):** a declared, matched null for EACH of degree, distance, and
baseline/observation-level, plus a pre-registered demonstration (on train only) that measured
negatives are separable from these nuisances at all. On current data that demonstration fails.

---

## 2. Leakage / selection — **MAJOR** (secondary to §1; harness process-guards are sound)

- **Process guards: adequate.** `manifest.py` enforces train/held disjointness at seal (lines
  171–177), endpoint `scored_on=="held"` (178–182), ≥1 matched null + decisive-null-must-be-matched
  (183–197), and equal free-param counts (202–208). The runtime leakage guard (held-row-corruption
  bit-identity) and exactly-once held scorer are real and ported from the frozen pipeline. No
  train→held bleed or endpoint-on-train is possible by construction. Good.
- **BLOCKER-adjacent DOF — the −0.10 threshold (MAJOR).** Not pre-committed/derived anywhere I can
  find; it is asserted in `MECHANISM_VALIDATION_BACKLOG.md §C1(6)` and `VALIDATION_HARNESS.md §5`
  with no justification. It is a strong researcher degree-of-freedom: held positives are **2** at
  −0.10 and **4** at −0.05 — the cutoff roughly doubles the (already tiny) positive class and sits
  directly on the knee of an underpowered count. Threshold, the first-hop restriction, and the
  "pooled-mean vs per-observation" choice must all be frozen in the manifest *with* a pre-declared
  robustness sweep before any build. (The first-hop restriction itself is defensible — it mirrors the
  frozen L1/SHIU §4.2 convention — so it is not the problem; the amplitude cutoff is.)

---

## 3. Arm fairness / capacity — **BLOCKER** (tautology by construction)

The harness checks equal fitted DOF (`manifest._validate` d). But the *biological* fairness is the
issue the DOF check cannot see. C1's own text concedes: "A pure zero-baseline model that cannot
produce *any* negative response scores at chance on this subset **by construction**." So:

- The zero-baseline LIF arm is **structurally incapable** of expressing the endpoint's target. On a
  negative-subset metric it is a **constant at the chance floor** — a decorative strawman, not an
  informative baseline. A GO of "non-zero beats zero on a metric only non-zero can express" is
  **tautological**, not evidence that the non-zero operating point is *correct*.
- Therefore the only informative contrast is **non-zero arm vs the flip-matched null** — which is a
  **receptor-sign-necessity** test. That is (a) the frozen run's question (§5), and (b) empirically
  dead on this data (§1: sign does not predict negatives). The arm that was supposed to make C1
  distinct (zero-baseline) contributes nothing; strip it and C1 collapses into a weaker, non-gating
  restatement of the frozen sign experiment.

**Required:** replace the zero-baseline strawman with a baseline arm that *can* express negatives but
is mis-specified (e.g. baseline present but sign-shuffled, or baseline-matched-to-excitatory), so the
contrast is non-trivial. On current data even this cannot reach significance (§4).

---

## 4. Does existing data power it? — **BLOCKER** (no)

Computed on disk (held = the committed 29 identities from `result_celegans01.json`):

- First-hop receptor-inhibitory-covered **recorded** edges in held: **27**, on **9** held sources.
- Positive class (pooled ΔF/F < −0.10): **2 edges**, on **2 sources** (ADLL:1, RIGR:1). At −0.05: 4.
- Whole-dataset (not just held): 518 inhibitory-covered edges → only **198 recorded** → only **12**
  with pooled mean < −0.10, spread over 74 sources. The minority-subset caveat the design flags
  ("power is limited") is a severe understatement: after the correct held/first-hop restriction the
  positive class is **single digits, concentrated on ≤2 held sources.**

A per-source AP with a held-source paired bootstrap CI cannot be meaningfully estimated when 27 of 29
held sources contribute **0** positives and the signal is 2 edges. Any CI that "excludes 0" here would
be an artifact of 1–2 individual (presyn,resp) pairs, not a population effect. **Honest power verdict:
inadequate by roughly an order of magnitude; not rescuable by the ABC/GPU refinement (it adds fit
precision, not positives).**

---

## 5. Non-duplication — **MAJOR** (not distinct enough from frozen run + settled negatives)

- **vs the frozen receptor-sign run:** C1's informative core (§3) is sign-necessity on the signed
  first-hop subset. The frozen run **already scores held first-hop signed structure**: `score_signed`
  (S1, per-identity signed-response Spearman) and `score_s2` (S2, per-edge d=1 sign-agreement on held
  pairs, first stratum, including negative measured signs) in `gpu/worm_infer.py` /
  `worm_addprop_run.py`. C1's claimed novelty is "the zero-baseline arm the frozen run does not run"
  + an AP metric — but the zero-baseline arm is tautological (§3), so what remains is a
  metric-reskin of S1/S2. This risks being read as **contending with / duplicating** the frozen run
  the PRD freezes. The backlog's own C5 entry already routes sign-necessity to the frozen run and says
  "do not open a parallel sign experiment"; C1 re-opens it through the back door.
- **vs SNSR-02 / CELEGANS03-H5:** once the zero-baseline strawman is removed and the endpoint is
  honestly an amplitude-ranking-within-inhibitory-edges question (which 6% are most negative), it is
  governed by the **settled deep-null / data-limited verdict**. C1 routes to the same conclusion.

C1 is **not** genuinely non-duplicative in its informative part.

---

## 6. Honest prior + value — **BLOCKER** (both outcomes uninformative)

- A **GO** is unreachable without tripping §1–§4 (it would be ≤2 edges and/or a shared-confound
  artifact) — and even taken at face value it would be *prediction* at calcium resolution (≈1.7 s,
  ΔF/F ≠ voltage ≠ spikes), pooled **across animals by identity ≠ a reconstructed individual** — i.e.
  L1/first-hop at best, **never** reconstruction, recovered conductances, or a baseline value.
- A **NO-GO/null** is the modal and, here, near-certain outcome — but it is **weak and expected**: it
  cannot be read as "a non-zero baseline doesn't help inhibition" because the data cannot distinguish
  that from "ΔF/F<−0.10 isn't inhibition" (§1) at this power (§4). A null here teaches little the
  three prior negatives did not already establish.
- **Compute value: low.** CPU-only rank form is cheap, but cheap × uninformative is still not worth
  building+reviewing+maintaining a harnessed experiment that is foregone before it runs.

---

## 7. Severity ledger

| # | Check | Finding | Severity |
|---|---|---|---|
| 1 | Construct validity | Receptor sign does not predict measured negatives (0.118 vs 0.137); endpoint = nuisance correlate; shared confound uncontrolled | **BLOCKER** |
| 1 | Missing nulls | degree-, distance-, baseline/observation-model-matched nulls all absent; `flip_matched` preserves the operative confound | **BLOCKER** |
| 2 | Leakage/selection | process guards sound; −0.10 (and pooling) are un-pre-registered DOF on an underpowered count | MAJOR |
| 3 | Arm fairness | zero-baseline cannot express the endpoint → tautological strawman; informative contrast = frozen run's question | **BLOCKER** |
| 4 | Power | held positive class = 2 edges on 2 sources; ~10× underpowered; ABC cannot add positives | **BLOCKER** |
| 5 | Non-duplication | informative core duplicates frozen S1/S2 sign-necessity; else routes to settled deep-null | MAJOR |
| 6 | Value | GO uninformative/unreachable; NO-GO weak & expected; low compute value | **BLOCKER** |

---

## 8. If the team insists on salvaging something (not a GO experiment)

Only a **descriptive, non-necessity** study is honest on this data, and it must NOT carry C1's GO
rule or claim "inhibition visibility":

1. **Characterize the measured negative-ΔF/F subset first** (train only): what *does* predict it? Test
   sign vs synapse-count vs path-distance vs baseline-fluorescence vs polysynaptic reachability. This
   is the prerequisite §1 demonstration; the data above predicts sign loses.
2. If (1) finds a real driver, build the matched nulls for *that* driver before any model arm.
3. Reframe explicitly as an **observation-model / baseline descriptive characterization** (L2 caveat),
   not a mechanism-necessity GO, and keep it off the frozen-sign territory.
4. The genuinely decisive version needs **voltage/faster-indicator or paired recordings** (new
   measurement; M7 roadmap) — the same resolution wall C7 hit. Document C1 as *evaluated-and-foregone
   on open data*, like C7.

---

## 9. ≤8-line summary

1. **Verdict: NO-GO for building C1 as specified** (and building stays gated behind receptor-sign + L1 regardless).
2. **Single most important blocker:** construct validity — on the on-disk held data the receptor-inhibitory sign
   pattern does NOT predict the measured negative-ΔF/F subset (P(ΔF/F<−0.10): 0.118 inh vs 0.137 exc; 15/17 held
   negatives sit on *excitatory*-predicted edges). The endpoint scores a nuisance correlate the only declared null
   (`flip_matched`) does not control.
3. **Can existing data power it? No** — held positive class is **2 events on 2 of 29 sources** (first-hop ×
   receptor-inhibitory × recorded); ≈10× underpowered; GPU/ABC adds precision, not positives.
4. **Non-duplicative? No** — its only informative contrast (non-zero vs flip-null) is the frozen run's
   sign-necessity question (already in S1/S2); the zero-baseline arm is tautological by construction.
5. **Honest prior preserved:** C1 converges with (does not contradict) the three prior OBRI negatives — the limit
   is measured data, not model class. A scoped *descriptive* salvage exists (§8) but is a different, non-GO deliverable.

---

### Provenance / honesty footer
Read-only review. Numbers computed this pass from committed assets only:
`experiments/EXP-CELEGANS01/cache/f_sub-*.json` (110 subjects), `experiments/EXP-WORM/gpu/receptor_sign_table.npz`
(3709 edges, 518 inhibitory-covered), held split from `experiments/EXP-CELEGANS01/result_celegans01.json`
(`holdout.held_identities`, n=29). No model fit, no sweep, no GPU, no data committed; frozen receptor-sign run and
`.22/.21` untouched. `[MEASURED]` ΔF/F / stim identity ≠ `[INFERRED]` receptor sign; calcium ≠ voltage ≠ spikes;
across-animal pooling ≠ same individual. A null/NO-GO is a valid, pre-registered outcome and is preserved as such.
