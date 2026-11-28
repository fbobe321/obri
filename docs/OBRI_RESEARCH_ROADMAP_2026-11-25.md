# OBRI Research Roadmap — B1-Readiness Capstone (WP-I)

> # ⛔ INTERNAL SYNTHESIS — NO EXTERNAL RELEASE, NO OUTREACH ⛔
> **This document synthesizes the B1-readiness campaign's reviewed outputs into a collaboration-ready internal
> roadmap. It implies NO external release, NO contact with any laboratory, and NO funding commitment.** Anything
> collaborator-facing lives in `docs/OBRI_COLLABORATION_TECHNICAL_APPENDIX.md` under a DO-NOT-SEND banner; whether,
> whom, and how to approach anyone is the owner's decision alone.

**Date:** 2026-11-25 · **Work package:** WP-I (capstone synthesis) · **Priority:** P0 · **Resource:** CPU-only, read-only synthesis.
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-25_STRATEGIC_PIVOT.md` + `_B1_COLLABORATION.md`.
**This is consolidation of already-reviewed work — NOT new science and NOT new claims.** Every quantitative figure
traces to a committed, independently-reviewed source, cited inline. Nothing here is re-derived.

**Builds on (all committed, reviewed):** `docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` (the scoped convergent negative,
ORKB-ingested) · `docs/OBRI_B1_COLLABORATION_PROPOSAL.md` + `_REVIEW.md` + `experiments/EXP-CAUSAL2HOP/B1_*` (WP-A) ·
`docs/OBRI_LAB_CAPABILITY_REPORT_2026-11-25.md` (WP-B) · `docs/OBRI_BIOFIDELITY_GAP_REPORT_V2.md` (WP-C) ·
`docs/ORKB_SOURCE_COVERAGE_REPORT_2026-11-25.md` + `ORKB_RETRIEVAL_EVALUATION_2026-11-25.md` (WP-D/E) ·
`docs/OBRI_INDIVIDUAL_SPECIFIC_ARCHITECTURE.md` (WP-F) · `docs/OBRI_ALTERNATIVE_ENDPOINTS_MATRIX.md` +
`experiments/EXP-WORM-H1/DESIGN.md` + `DESIGN_REVIEW_v2.md` (WP-G/H1).

**Evidence vocabulary (held strictly):** `[MEASURED]` = an experimental value · `[INFERRED]` = derived from other
measurements via a model/rule (expression→sign, counts→weights) · `[MODEL-PREDICTED]` = produced by a simulator or
analyst judgement. **Identified ≠ Constrained ≠ Reconstructed ≠ Validated ≠ Necessary ≠ Sufficient.**

---

## 0. Conservative executive summary

Over a multi-experiment campaign on one real *C. elegans* dataset (DANDI:001075, Randi/Leifer — single-neuron
optogenetic stimulation + whole-brain calcium imaging), OBRI has established a **reviewed, scoped negative result**: a
model built from anatomical connectivity plus `[INFERRED]` biological properties (connectome counts, expression-derived
synaptic sign) does **not** beat a trivial `[MEASURED]`-marginal baseline for deep, whole-network, **across-animal**
held-out functional prediction — convergently across five estimator classes (linear propagation twin, learned
first-hop edge map, ABC-graded recurrent model, parameter-free signed-reachability, and a richer nonlinear MLP that was
*worse* than stimulus-only), at both a participation endpoint (AP 0.412 < 0.545 baseline) and an amplitude endpoint
(Spearman 0.074–0.106 < 0.129 baseline), against multiple matched nulls. The **sole exception** is a small, reproducible
*first-hop-only* structure→function correction (SNSR-01, +0.0225, CI [0.005, 0.041]) that does not extend to deeper
hops. **This is explicitly NOT a demonstration that anatomy is worthless, that measured biology would also fail, or
that reconstruction is impossible — and reconstruction remains UNPROVEN.** The result is *scoped*: it is across-animal
only (a `[MEASURED]` across-animal reliability ceiling — intra ρ≈0.61 vs across ρ≈0.11; animal idiosyncrasy ≈4.55× the
reproducible signal — is an unexcluded common cause that could generate the negatives on its own), it tests `[INFERRED]`
structure only (never `[MEASURED]` functional weights), and the five results are **weakly independent** — "one
well-controlled observation replicated across estimators" on a shared data/observation substrate, not five independent
lines of evidence. The forward path therefore forks into (a) **internal, open-data tests that are logically prior** —
chiefly whether within-animal evaluation escapes the across-animal ceiling (H1, CLEAR-TO-BUILD) and whether a calcium
observation model changes the ranking (H3) — and (b) an **owner-gated measured-biology experiment** (B1: targeted
single-neuron silencing + whole-brain readout), whose rationale is established but whose central G2 identifiability
figure ("~100–300×") is **simulation-only feasibility on OBRI's own forward model, not demonstrated biological weight
recovery** (over-27 median SNR ≈ 0.4, at threshold; prior-spread dependent). OBRI is *prepared*: the analysis pipelines,
pre-registered decision rules, lab-capability map, and risk register are built, committed, and reviewed, so the moment
measurements or a collaboration become available, the science can run without delay.

---

## 1. Scientific narrative — what the worm program found

Across 2026, the OBRI digital-worm line asked one question in five ways on the same dataset: *does a wiring diagram plus
inferred biological properties predict measured neural function?* (`OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` §1–2.)

| Experiment | Model class | Endpoint | Headline | Result |
|---|---|---|---|---|
| **CELEGANS01** | Linear propagation twin `(I−αA)⁻¹−I` | amp-Spearman (L2) | twin **0.074** < stim-only **0.129** | NEGATIVE (linear class falsified; beats degree-null) |
| **SNSR-01** | Learned first-hop structure→function edge map | amp-Spearman (L2) | twin **0.1515** > **0.1291** (+0.0225, CI [0.005, 0.041]) | **POSITIVE** (small, first-hop only) |
| **SNSR-02** | Hop-stratified + explicit 2-hop term β | amp-Spearman per hop | deep Δ +0.0095, CI incl 0; **β selected 0.0** | BOUNDED-NEGATIVE (no deep extension) |
| **Receptor-sign (L2)** | ABC-graded recurrent + `[INFERRED]` CeNGEN×Fenyves sign | amp-Spearman (L2) | **0.106** < 0.129; sign-shuffle **p=0.216** | NO-GO |
| **EXP-WORM-L1** | Parameter-free signed-reachability (0 DOF) | first-hop participation AP (L1) | model **0.412** < marginal **0.545**; p_shuffle=0.886 | NO-GO (below baseline every stratum) |

The reviewed, ORKB-promoted conclusion (`CLM-WORM-CONVERGENT-NEGATIVE-SCOPED`, independently endorsed) is the **scoped**
form: *on across-animal C. elegans optogenetic calcium, held out by neuron identity, anatomy + `[INFERRED]` biology
fails to reach a trivial `[MEASURED]`-marginal baseline for deep/whole-network prediction, at both L1 and L2, against
decisive sign-shuffle nulls — with a first-hop-only positive exception.* The independence is real on **one** axis only:
model/estimator class (0→6 fitted DOF; linear, nonlinear, parameter-free, ABC-fit — and CELEGANS03-H5 explicitly
refuted "the models are too simple"). It is **not** independent in data, observation model, pooling regime, held-out
split, or (for two results) the inferred-sign table — all propagate bit-identically from one `trials.npz` extraction
(WP-C Part A). The negatives are best read as **one well-controlled observation replicated across estimators**.

---

## 2. What OBRI has ACTUALLY demonstrated — and what it has NOT

### Demonstrated (`[MEASURED]` / reviewed)
- **A convergent, reviewed, scoped negative** across five estimator classes and two endpoints (above). The
  "models-too-simple" explanation is refuted (H5 richer MLP was worse than stimulus-only).
- **A `[MEASURED]` across-animal reliability ceiling:** intra-animal single-trial test–retest ρ≈0.61 vs across-animal
  ρ≈0.11 (hard ceiling ρ≈0.18 at infinite trials); two-level variance fit → **animal idiosyncrasy ≈4.55× the
  reproducible signal** (`B1_FEASIBILITY_STUDY`, independently reproduced). The models already sit *at* this ceiling.
- **A genuine first-hop positive:** anatomy + a *fitted* first-hop functional map buys a small, reproducible increment
  (SNSR-01, +0.0225) — so "anatomy buys nothing" is FALSE.
- **Research infrastructure, built and reviewed:** a provenance-aware research knowledge base (ORKB: 257 claims, 141
  publications, 239 relationships, 52 reviews; 33/34 = 97.1% on the frozen retrieval benchmark, honestly reported;
  evidence discipline enforced in-DB — WP-D/E); a literature-grounded laboratory-capability map (WP-B); a
  collaboration-ready, multiply-reviewed B1 proposal with committed analysis pipelines (WP-A); and a
  **CLEAR-TO-BUILD** within-animal pre-registration (H1/WP-G).

### NOT demonstrated (stated plainly)
- **Reconstruction is UNPROVEN.** No result reconstructs a nervous system, recovers biological synaptic weights, or
  predicts a withheld causal intervention. **Identifiability ≠ recovery; prediction ≠ reconstruction; necessity ≠
  correlation; calcium ≠ spikes.**
- **The negative is SCOPED, not absolute.** Binding caveats (`CONVERGENT_SYNTHESIS_REVIEW` §7): (a) **across-animal
  only** — the reliability ceiling is an unexcluded alternative cause; same-animal reconstruction is **untested**;
  (b) **`[INFERRED]` structure only** — it does not test whether `[MEASURED]` functional weights would succeed;
  (c) **anatomy is not worthless** (first-hop positive); (d) bounded by n=29 power and the GCaMP observation model.
- **The convergence is weakly independent** (WP-C): five estimators on one shared substrate, all sitting at the same
  `[MEASURED]` ceiling. The strongest honest claim is narrower than "anatomy + inferred biology is insufficient."
- **The B1 "~100–300× more weight-identifiable" figure is SIMULATION-ONLY feasibility on OBRI's own forward model** —
  NOT demonstrated biological weight recovery. The honest over-27 median SNR is **≈0.4 (at/below threshold)**; the whole
  signal is the spread of a model output across an *imposed* lognormal weight prior and needs true graded-weight
  uncertainty ≥~1.6–2.7× fold to clear threshold (`B1_PERTURBATION_REVIEW`; `B1_RISK_REGISTER` R6–R8). It is a
  **rationale to TEST**, never evidence measured weights *will* succeed.

---

## 3. Unresolved scientific questions

| # | Question | Status | Resolving experiment |
|---|---|---|---|
| **Q1 (the central fork)** | Is the **across-animal pooling ceiling** the binding constraint (ENDPOINT/ICR), or is `[INFERRED]` structure insufficient **even within-animal** (MODEL/MEASUREMENT/MMB)? | **Open; logically prior to all MMB claims** | **H1** (within-animal held-out; open data; CLEAR-TO-BUILD) |
| **Q2** | Does the **calcium observation model** (compressive nonlinearity + rectification + temporal kernel) mask real structure? None of the five applies one. | Open; cheap to test | **H3** (re-score frozen outputs through a calibrated GCaMP forward model — ICR) |
| **Q3** | Do **`[MEASURED]` per-edge functional weights** beat count/expression-`[INFERRED]` weights? | Open; worm-data-blocked; **logically downstream of Q1/Q2** | Allen SynPhys proxy (SYNPHYS01, partly done); worm = B1-B |
| **Q4** | Does anatomical wiring carry **A→B→C causal signal** under a targeted perturbation (silence the wired intermediate)? | Open; **data-blocked** (silencing arm exists in no species) | **B1** twin-falsification (owner-gated) |
| **Q5** | How does the 4.55× idiosyncrasy term **partition** into wiring vs behavioural state vs indicator gain? | Open; data-blocked (not co-registered in open data) | same-animal structure+function + concurrent biosensor (future) |

**The ordering is load-bearing (WP-C Part G):** the cheapest, highest-leverage gaps (Q1, Q2) are *inadequate
computational representation* (ICR) — fixable on data already held — and they are exactly the shared-substrate
assumptions the convergent negatives could not indict. **An MMB ("measured weights are the answer") conclusion is not
licensed while the ICR confounds stand.**

---

## 4. Minimal viable biological-data acquisition (ties WP-A spec ↔ WP-B capability gap)

The one measurement OBRI's models need and the open record lacks is **intervention type**: DANDI:001075 has single-neuron
*stimulation* but **no silencing of the wired intermediate**, so a measured A→C response cannot be decomposed into
direct/diffuse effect vs propagation through A→B→C (`B1_COLLABORATION_PROPOSAL` §1).

**The MVE (`B1_MEASUREMENT_REQUIREMENTS` §1, §5):** a **4-condition, within-animal, interleaved silencing assay** on
**~8–10 animals × ~5–6 of the 27 pre-registered PRIMARY relay motifs**, preceded by a hard efficacy+sign pilot.

| Condition | Manipulation | Readout |
|---|---|---|
| 1 | stimulate A, B intact | A-evoked response at C → `R` |
| 2 | stimulate A, B **silenced** | A-evoked response at C → `ΔC` (⇒ `f = ΔC/R`) |
| 3 | silence B, no A-stim | tonic-drive subtraction |
| 4 | sham / no-opsin | light-artifact / off-target control |

**Minimum measurements M1–M7:** M1 targeted single-neuron silencing of B · M2 same-animal C readout in B-intact/B-silenced
· M3 A-stim held fixed · M4 NeuroPAL identity for A/B/C + B's neighbours · M5 silencing-efficacy readout (B's own GCaMP
must drop; η) · M6 independent sign cross-check · M7 off-path control neuron D (expect f_D≈0). M1–M4 deliver the
model-separating contrast; M5–M6 are the HARD pre-condition; M7 is the identifiability control.

**The lab-capability gap = the silencing arm (WP-B).** Four capabilities are needed **in the same animal**: (A)
targeted single-neuron optogenetic perturbation · (B) **cell-type-specific K⁺-selective inhibitory opsin — the SILENCING
arm** · (C) simultaneous whole-brain calcium imaging · (D) NeuroPAL identity. A, C, D are individually mature and are
**VERIFIED together with single-neuron *activation*** in two labs (the exact rig behind DANDI:001075). **Capability B —
targeted single-neuron *silencing* integrated with a simultaneous whole-brain readout — is demonstrated by NO published
lab** (K⁺-opsin silencing in the worm exists only pan-neuronally/behaviorally). **This single integration is the binding
gap and the heart of the ask:** a lab *capability* to collect these measurements, not an existing dataset. The risk is
**engineering integration of two separately-demonstrated capabilities, not unsolved biophysics** — which is why the
efficacy+sign pilot is a gate, not an afterthought.

---

## 5. Expected computational deliverables from that data

All already built, committed, and independently reviewed — ready to run the moment measurements exist
(`B1_COLLABORATION_PROPOSAL` §5):
- **Frozen, leakage-safe falsifier-motif list** — 27 model-independent PRIMARY motifs, byte-reproducibly regenerated
  (`relay_motifs_gen_v4.py` → `relay_motifs_v4.json`), frozen before any measurement so selection cannot be tuned.
- **Four-model prospective prediction framework** — SNSR twin, real fitted Creamer LDS (silencing operator validated
  max|diff|=0 against the repo's own `calculate_stams`), Sale & Richardson operator, parameter-free structural null;
  each gives a per-motif `f`.
- **Power/MDE analysis** — pooled G3 power >0.99 at ~8–10 animals × 5–6 motifs.
- **Identifiability feasibility harness** (`validation/b1_perturbation/perturbation_identifiability.py`) — simulation-only;
  defines the G2 scoping.
- **Sign-aware analysis pipeline** — the `mean|f|` endpoint (excitatory-drop / disinhibition strata), mixed-effects
  estimator, controls, η-normalized fallback, and the pre-registered GO/BOUNDED-NEGATIVE rule.

**On data arrival OBRI produces:** per-motif `R`, `ΔC`, `f=ΔC/R`, measured η, `f_D`; η-normalized `f/η`; pooled `mean|f|`
with animal-clustered CI; the **GO / BOUNDED-NEGATIVE twin-falsification verdict** (G3); and — on the parallel-path
subset — the first biological data that converts the simulation-only G2 identifiability *hypothesis* into a measured
one. **Internally, now:** the H1 within-animal re-analysis (§7) and, conditionally, the H3 calcium re-scoring.

---

## 6. Independent validation strategy

The campaign's standard is already operational and should bind every future step:
- **Conjunction of controls for any individual-specific claim** (WP-F Q7, H1): held-out `[MEASURED]` response (never
  self-consistency), **animal as the resampling unit**, beats a **shared-latent/low-rank null**, beats a
  **mismatched-animal control**, and beats the **strongest** (not a weak) anatomical proxy — all pre-registered.
- **Asymmetric twin-falsification** (B1/G3): `|f|≈1` falsifies the first-hop-only twin; `f≈0` *fails to falsify* and
  never confirms it. Not symmetric model discrimination, not reconstruction.
- **Process:** design-first → **independent adversarial review** → freeze → **run-once** (director-gated). No
  immediate launches. Every headline number must reproduce from committed artifacts (the B1 verification reproduced all
  to the digit).
- **ORKB evidence discipline:** a reviewed-gate before any program-level promotion; `[MEASURED]`/`[INFERRED]`/
  `[MODEL-PREDICTED]` kept distinct in-DB; scoped claims carry their caveats *inside* the statement text.
- **Uncertainty:** carry the solution ensemble (flat passive likelihood ridge), score against the reliability ceiling
  (ρ≈0.61, not 1.0), report threshold-crossing uncertainty as INCONCLUSIVE rather than forcing a verdict.

---

## 7. Milestone plan — GO / MODIFY / NO-GO

### Track A — Internal, open-data, runnable NOW (CPU-only; no owner action required)

**M-A0 · H1 confirmatory τ-swept power simulation** — the first gated BUILD step and a *genuine abort gate*. H1 is
pre-registered and **CLEAR-TO-BUILD** (`EXP-WORM-H1/DESIGN_REVIEW_v2.md`: all 4 MAJOR + 4 MINOR closed; coverage
reproduced — 61 usable animals, ~1,165 within-animal instances, N2 defined on 95.5%).
- **GATE:** `MDE(τ_max) < δ_equiv (= +0.0225)` on the primary Δ_mm advantage, with τ_max derived leakage-safe from
  train-only advantages.
- **GO → BUILD/freeze/run-once:** proceed to the within-animal held-out run (3 NEW-MINOR pre-freeze items first).
- **NO-GO-TO-BUILD:** if `MDE(τ_max) > δ_equiv`, the design honestly aborts at this step (the §4 band shows it binds —
  passes at τ≈0.05, fails at τ≈0.10).

**M-A1 · H1 run-once outcome** (conditional on M-A0 GO):
- **GO-positive** (Δ_mm > δ_equiv, animal-clustered, both nulls beaten): the **across-animal ceiling/pooling (S1), not
  structure, was the binding constraint** — *reframes* (does not overturn) the scoped across-animal claim; routes the
  program to within-animal / individual evaluation. (S2-clean.)
- **BOUNDED-NEGATIVE (scoped):** S1 pooling was **not the sole** constraint — **MODIFY**, routes to M-A2 (calcium
  re-scoring), **NOT** directly to B1 (the retained calcium model S2 is an unexcluded confound).
- **INCONCLUSIVE:** training-limited/underpowered → report the bound, retire the endpoint, fork stays open.

**M-A2 · H3 calcium forward-model re-scoring** (ICR, cheap, high-leverage): re-score the frozen model outputs through a
calibrated GCaMP transform. A positive **partially overturns the entire convergent set at once** (shared omission S2); a
negative hardens the MMB case. Runnable now; sequenced after/with H1's negative branch.

*(Supporting, ongoing: the Allen SynPhys measured-vs-proxy weight test (H2/SYNPHYS01) as the accessible MMB proxy;
ORKB enrichment as supporting infrastructure.)*

### Track B — Owner-gated; requires a collaboration / measurement access (NOT launchable internally)

**M-B0 · B1 silencing-efficacy + sign pilot (HARD GATE #1):** B's own GCaMP must drop under opsin light (measured η) and
an independent sign cross-check must confirm hyperpolarization. **GO** if η≳0.5 and sign confirmed; **MODIFY** (escalate
N: η∈[0.4,0.5)→N≈15, η<0.4→N≈20 or defer); **NO-GO/defer** until silencing improves. This de-risks R1 (the single biggest
risk) and R4 (sign inversion).

**M-B1 · B1 MVE G3 twin-falsification** (8–10 animals × 5–6 PRIMARY motifs; >0.99 power):
- **GO (twin falsified):** pooled `mean|f|` CI excludes the off-path control `f_D` **and** is large → the wired 2-hop
  path carries causal signal; connectome-propagation class supported. First measured-perturbation existence test of
  anatomical A→B→C signal flow. *Does NOT* establish whole-nervous-system reconstruction or recover weights.
- **BOUNDED-NEGATIVE (fails to falsify):** `mean|f|≈0` / CI includes `f_D` → a class statement favouring
  diffuse/direct/first-hop routing (carries compensation/re-routing caveat R2) — informative, **not** twin confirmation.

**M-B2 · B1 G2 weight-identifiability (deferred, secondary):** on the parallel-path (`n_inter≥2`, `f` bounded away from
1) subset at N≈15–20 — begins to convert the simulation-only identifiability *hypothesis* into a measured one. **Not**
delivered by the MVE and **not** a claim of weight reconstruction.

---

## 8. Research-cost / resource model (SOURCED ranges; assumptions marked)

**Numbers below are ranges with provenance, per the honesty gate — precise monetary/personnel/timeline figures are NOT
invented; they are owner/collaborator-domain and marked UNKNOWN.**

| Item | Estimate | Provenance / basis |
|---|---|---|
| **OBRI computational cost (Track A, H1 + H3)** | **CPU-scale, near-zero marginal** | `[SOURCED]` H1 DESIGN §7 ("the frozen runs were CPU-bounded"); WP-F §7 "CPU-scale." No GPU/cluster needed. |
| **OBRI analysis-on-arrival (B1 pipelines)** | **Already built; near-zero marginal to run** | `[SOURCED]` `B1_COLLABORATION_PROPOSAL` §5 — pipelines committed and reviewed. |
| **Biological per-animal throughput** | **tens of minutes/animal; order "a handful of animals/day"** | `[SOURCED, INFERRED-from-trial-lengths]` WP-B §7: Randi 2023 measured 23,433 pairs; Kato/Dunn ran 16–24 min/worm, 10–30 epochs. Not a vendor-stated figure. |
| **MVE scale vs demonstrated throughput** | **~8–10 animals × 5–6 motifs — comfortably within demonstrated per-animal throughput** | `[SOURCED]` WP-B §7; `B1_COLLABORATION_PROPOSAL` §3. |
| **Dominant cost/time driver** | **The silencing-efficacy + integration pilot** (undemonstrated capability B) | `[SOURCED]` WP-B §5, `B1_RISK_REGISTER` R1 (the single biggest, non-self-de-riskable risk). |
| **Pilot duration / personnel / monetary cost** | **UNKNOWN — requires a collaborator** | `[ASSUMPTION/UNKNOWN]` No sourced figure exists; engineering-integration of an undemonstrated rig. Do not quote a number. |
| **Sample-size escalation (efficacy-contingent)** | N≈8–10 → **N≈15 (η∈[0.4,0.5))** → **N≈20 or defer (η<0.4)** | `[SOURCED]` `B1_SCIENTIFIC_VERIFICATION` §4; `B1_READINESS_CHECKLIST` #23. |
| **G2 (weight-identifiability) scale** | **N≈15–20 on parallel-path subset** (deferred add-on) | `[SOURCED]` `B1_MEASUREMENT_REQUIREMENTS` §1; proposal §3. |

**Resource reading.** OBRI's own constraint is **no longer compute** — it is the missing biological measurement
(`STRATEGIC_PIVOT`). Track A is fully internal and cheap. Track B's cost is dominated by standing up the undemonstrated
silencing arm, which OBRI cannot de-risk itself and whose cost cannot be honestly quantified from available sources.

---

## 9. What OBRI should do NEXT

**Single most important internal action (within boundaries, no owner required):** run **M-A0 — the H1 confirmatory
τ-swept power simulation** (CPU-only, open data). It is the logically-prior ICR test that decides the central fork
(across-animal ceiling vs structure-insufficient) before any measured-weights/B1 conclusion can be licensed, it is
CLEAR-TO-BUILD, and it is a genuine abort gate. If it clears, freeze and run-once; if not, it honestly returns
NO-GO-TO-BUILD. H3 (calcium re-scoring) follows as the second cheap, high-leverage internal test.

**What genuinely requires the owner (collaboration / measurement access — NOT an OBRI action under DO-NOT-SEND):** the
entire Track B. B1 cannot start without a laboratory that can collect the silencing + whole-brain measurements. The
owner alone decides whether, whom, and how to approach any lab; writes any message; and whether contact is appropriate.
Everything collaborator-facing is in `docs/OBRI_COLLABORATION_TECHNICAL_APPENDIX.md` under DO-NOT-SEND.

---

*Synthesis only. No experiment, frozen fit, ORKB record, or protected artifact (`.22`, forge-train, DB listener) was
modified. All cited results are read-only from committed docs. MEASURED / INFERRED / MODEL-PREDICTED kept distinct;
reconstruction-unproven stated plainly; the 100–300× identifiability flagged simulation-only; the convergent negative
kept in its scoped form. No external release or outreach implied. CPU-only.*

🤖 Generated with [Claude Code](https://claude.com/claude-code)
