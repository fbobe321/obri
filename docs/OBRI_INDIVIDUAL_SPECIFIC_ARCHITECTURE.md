# OBRI Individual-Specific Reconstruction — Architecture + Validation Roadmap (WP-F)

**Date:** 2026-11-25 · **Work package:** WP-F (B1-readiness campaign) · **Resource:** CPU-only, read-only analysis.
**Mandate:** a *design/architecture* study — the computational requirements to move from a GENERIC worm simulation to
an INDIVIDUAL-SPECIFIC biological model. Produce an architecture + identifiability map + validation roadmap, and a
design-first hypothesis for director gating *only if* a clean, credibly-powered open-data test exists. **This document
promotes nothing to ORKB, invents no biological ground truth, launches no sweep, and does not pass simulation
self-consistency off as biological fidelity.**

**Builds on (cited, not re-derived):**
`docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` (the scoped convergent negative; across-animal caveat) ·
`docs/OBRI_BIOFIDELITY_GAP_REPORT_V2.md` (WP-C: weakly-independent negatives; ICR-vs-MMB dichotomy; H1) ·
`docs/OBRI_DIRECTOR_DECISION_2026-11-25_STRATEGIC_PIVOT.md` (individual-specific = central priority) ·
`experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md` (ρ≈0.11 across vs 0.61 intra; two-level variance model) ·
`experiments/EXP-CAUSAL2HOP/B1_INITIATIVE_REVIEW.md` + `docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_PERTURBATION_FEAS.md`
(B1 identifiability is simulation-only feasibility) · the three individual-specific **walls**: Flavell
(`experiments/EXP-INDIV-FUNC/V3_HELDOUT_REVIEW.md`), Hydra (`experiments/EXP-HYDRA-INDIV/DESIGN.md`), Fish1.5
(`experiments/EXP-FISH15-CLEM/WORTH_IT_ASSESSMENT.md`). ORKB prior art read-only from `.20` (`orkb.claim`).

**Evidence vocabulary (held strictly):** `[MEASURED]` = an experimental value · `[INFERRED]` = derived from other
measurements via a model/rule (expression→sign, counts→weights) · `[MODEL-PREDICTED]` = produced by a simulator or
analyst judgement. **Identified ≠ Constrained ≠ Reconstructed ≠ Validated.** Recovering a parameter in a model
(identifiability) is **not** demonstrating the biology has that value (reconstruction).

---

## 0. The problem, stated precisely

A GENERIC worm model fits one parameter set to one reference connectome (Cook 2019) and one pooled-across-animal
response atlas, and predicts "the worm." The pivot (Director, 2026-11-25) demands an **INDIVIDUAL-SPECIFIC** model:
one whose parameters are fit to *a particular animal* and that predicts *that animal's* responses — including to
**withheld interventions**. The core scientific obstacle is **not** compute; it is **identifiability**: which
individual parameters can be pinned down by which measurements, and at what point the measurement channel (not the
model) becomes the binding constraint.

The campaign's own measured anchor frames the whole problem. On DANDI:001075 (Randi/Leifer; C. elegans single-neuron
optogenetic stim → whole-brain GCaMP; 104 animals, 222 stimulated identities, 283 recorded identities, ~98k clean
trials), **intra-animal single-trial reliability `r ≈ 0.61` vs across-animal `r ≈ 0.11`** (hard across-animal ceiling
`ρ ≈ 0.18` at infinite trials). The two-level variance fit gives **animal-idiosyncrasy variance ≈ 4.55× the
reproducible signal** — irreducible by trial-averaging, because no number of trials averages out the idiosyncrasy of
a *different* animal (`B1_FEASIBILITY_STUDY.md` Part 1, independently reproduced). **Individual idiosyncrasy is ~4.5×
larger than the thing the generic model predicts.** That single fact is why "individual-specific" is the mission, and
why across-animal reconstruction has a low ceiling regardless of how good the structure is.

---

## 1. The ten WP-F questions (evidence + identifiability)

### Q1 — What measurements are NECESSARY to identify an individual's neural dynamics?
A model of an individual's dynamics `x_{t+1} = f_θ(x_t, u_t)` (state `x`, stimulus/intervention `u`, parameters `θ`)
is identifiable from data only to the extent the data vary the quantities `θ` controls. The necessary measurement set
decomposes by what each parameter class needs (Q2/Q3):

1. **Repeated, same-animal, stimulus-locked activity** (≥1, ideally ≥8 repeats/condition) over **many distinct driven
   conditions** — necessary to separate reproducible structure from readout noise (the `r=0.61` channel) and to give
   `f_θ` enough input variation to constrain a per-individual parameter. `[MEASURED]`; **present** in DANDI:001075
   (though mostly single-trial: median 1 trial/(stim,resp,animal), p90=2 — the intra ceiling sits at the single-trial
   `0.61`, not the `0.93` that k=8 would give).
2. **Neuron identity / correspondence** — necessary so that "the same cell" is defined across conditions and across
   animals (the mismatched-animal control, Q7). `[MEASURED]` in C. elegans (named neurons); **absent** in Hydra
   (unnamed, non-stereotyped) and unreliable across-animal in zebrafish hindbrain — the reason Hydra's individual test
   is ill-defined and Fish1.5's is N=1.
3. **Per-individual structure** (that animal's own connectome / synaptic weights), paired with that animal's function —
   necessary to make *structure* individual-specific rather than a generic substitution. **Absent in all open worm
   data** (Cook 2019 is one animal, substituted by name for all). This is the named structural gap (F4).
4. **Targeted interventions** (stimulate A while silencing B, read C) — necessary to identify the parameters that
   passive observation leaves degenerate (Q3). **Absent** in DANDI:001075 (stimulation-only); the silencing arm is the
   B1-A pilot that does not yet exist in any species.

**Identifiability reading:** activity + identity (1,2) are necessary and *present* and constrain the **shared +
per-individual-gain/state** layer. Per-individual **structure and efficacy** (3,4) are necessary for the deeper
individual claim and are **data-blocked** on open data — the dividing line that organizes this whole document.

### Q2 — Which latent parameters can be constrained from ACTIVITY RECORDINGS ALONE?
From same-animal driven activity, *without* intervention, the identifiable per-individual quantities are the ones that
shape the **observable response manifold** under the stimuli actually delivered:
- **Per-individual output gain / observation scale** (GCaMP expression, indicator gain) — identifiable as a per-animal
  scalar/low-rank multiplier; a large share of the 4.55× idiosyncrasy is plausibly *this* (indicator + state), not
  wiring (`GAP_REPORT_V2` S2, Part D).
- **Per-individual low-dimensional latent state** (behavioural/arousal state at recording time) — identifiable as a
  shared latent with per-animal loadings (the IBL/Allen method class, Q10).
- **First-hop functional edge corrections** — identifiable and *reliably* positive but **small and first-hop only**
  (SNSR-01 `+0.0225`, CI[0.005,0.041]; does not extend deeper, SNSR-02 β=0).
- **Coarse cell-class electrophysiology scalars** — identifiable in-sample from existing activity (`GAP_REPORT_V2` H4),
  though at risk of absorbing variance without generalizing.

**What activity alone CANNOT constrain (degeneracies):** the **sign and magnitude of individual synaptic efficacies**
along polysynaptic paths. Passive propagation is a near-worst case: many weight configurations produce the same
observed steady-state response (`B1_PERTURBATION_FEASIBILITY`: 0/27 motifs weight-identifiable from the global passive
endpoint). And a measured-graded-per-edge-weight field has an **intrinsically tiny held-out footprint** through
recurrent dynamics (`corr(|count-pred|,|func-pred|)=0.999`; noise-free advantage over a matched shuffle only
0.13–0.31) — so even *if* you had it, passive activity could not identify it (the F4 canary, reproduced at 302-neuron
scale). **Key distinction:** activity alone constrains the **response-manifold / gain / state** layer; it leaves the
**causal-efficacy** layer degenerate.

### Q3 — Which require TARGETED INTERVENTION (→ the B1 rationale)?
The degeneracies in Q2 are exactly what intervention breaks. Stimulating A and **silencing** intermediate B isolates
the A→C path's dependence on the B-mediated weights: the project's own feasibility model reports the targeted-
perturbation endpoint is ~**100–300× more weight-identifiable** than the passive endpoint (10/27 vs 0/27 motifs).
**BINDING CAVEAT (carried verbatim from the synthesis + B1 reviews):** this is **FEASIBILITY MODELING on OBRI's own
forward model — a SIMULATION — not demonstrated recovery of biological weights**; the over-all-27 median sits ~0.4,
right at the identifiability threshold; it is a **rationale to TEST**, never evidence measured weights *will* succeed.
Intervention is **necessary-in-principle** to identify individual causal efficacy; whether it is **sufficient** is the
open question B1 would test. The required measurement (single-neuron inhibitory-opsin silencing of B + whole-brain
GCaMP + NeuroPAL) **exists in no species** and is an undemonstrated integration (`B1_INITIATIVE_REVIEW` Check 5).

### Q4 — What is LOST when measurements from different animals are combined? (quantify)
Pooling by neuron identity across animals discards the entire per-individual variance component. Quantified from the
measured two-level model:
- Reproducible-signal variance `= 1` (unit). Across-animal idiosyncrasy `α = 4.55`. Single-trial readout `ν = 3.55`.
- **Across-animal reliability `ρ = 0.11`** (single trial), hard ceiling **`0.18`** at infinite trials (trial-averaging
  moves 0.11→0.18 only — it cannot touch `α`). **Intra-animal reliability `ρ = 0.61`** single-trial (→ 0.93 at k=8).
- **What is lost:** a factor of `~5.5×` in attainable held-out correlation (0.61 vs 0.11 single-trial), and the entire
  `4.55×`-signal idiosyncrasy term. A generic/pooled model is **provably capped near ρ≈0.15** — which is exactly where
  EXP-SNSR's twin already sits (amp-Spearman 0.13–0.15). **The across-animal negatives are therefore compatible with a
  ceiling that binds regardless of the structural substrate**; they do not isolate "structure insufficient" from
  "across-animal channel exhausted" (`CONVERGENT_SYNTHESIS_REVIEW` caveat (a), the strongest caveat).

This is corroborated, not worm-specific, in mammalian cortex: a frozen population decoder does **not** transfer across
days/animals (`CLM-F-CROSS-DAY-FAILS`, [MEASURED] negative: NL03 week-apart R²=−0.315; IBL cross-animal at/below
chance) — "the representation is present but its *implementation* is individual-and-recording-specific." Pooling
destroys the implementation.

### Q5 — How should uncertainty be propagated through the reconstructed model?
Three uncertainty sources compose and must be propagated jointly, never collapsed to a point estimate:
1. **Observation/readout noise** (`σ_w ≈ 0.057–0.089 ΔF/F`; single-trial `ρ=0.61`) → a per-condition likelihood, not a
   fixed target. **Score against a reliability-ceiling, not against 1.0** (a model at the ceiling is "done").
2. **Parameter posterior** — carry the **solution ensemble**, not one fit (ABC/posterior samples), because the passive
   endpoint leaves weights degenerate (Q2): report the *set* of `θ` consistent with the data, and propagate it to
   prediction intervals. A single fit manufactures false confidence over a flat likelihood ridge.
3. **Individual-vs-group partition uncertainty** — the posterior over *how much* of a parameter is shared vs individual
   (hierarchical shrinkage, Q10) is itself uncertain at small per-animal N and must be reported.

**Propagation method:** hierarchical Bayesian posterior predictive — sample `θ_individual ~ p(θ | that animal's data,
group prior)`, push through `f_θ`, through a calibrated **calcium forward model** (nonlinearity + temporal kernel +
rectification — currently *missing* from all five negatives, `GAP_REPORT_V2` H3), and report the **predictive interval**
on held-out MEASURED responses. **Resampling unit = ANIMAL** for all CIs (never neuron/trial — the Hydra/fly power
trap). Uncertainty that crosses the decision threshold is reported as INCONCLUSIVE, not forced to a verdict.

### Q6 — Which parameters SHOULD vary between individuals (vs be shared/species-general)?
Prior-and-evidence-based partition (the parameter hierarchy, §2 formalizes it):
- **Species-general / SHARED (pool across animals; strong prior):** gross connectome topology (C. elegans is
  stereotyped/named — the premise that makes the whole program possible), cell-class identity, receptor/channel
  *families*, the graded-release functional form, sign *rules*. Evidence: named-neuron stereotypy; the graded membrane
  family is the *correct* shared class (`GAP_REPORT_V2` Part E — do **not** spend budget individualizing it).
- **INDIVIDUAL-specific (must vary):** observation gain / indicator expression; behavioural-state latent at recording
  time; fine per-edge efficacy and developmental wiring variation (Witvliet 2021 shows isogenic animals differ);
  per-animal excitability/threshold offsets. Evidence: the `4.55×` idiosyncrasy term; cross-day/animal decoder
  non-transfer (`CLM-F-CROSS-DAY-FAILS`); and the *positive* that individual-specificity is a **real, recoverable
  signal** — a persistent subject-specific representation is recoverable ~6× chance across sessions
  (`CLM-F-SUBJECT-IDENTITY`, [MEASURED], **mixed**: "but this is identity/decoding, NOT a stored memory" — the
  identifiability≠reconstruction honesty caveat, imported).
- **CONTESTED / to-be-determined by H1:** how much of the *functional* idiosyncrasy is wiring vs state vs indicator.
  This partition is **unknown** and is precisely what the open-data test (§7) is designed to begin to resolve.

### Q7 — How to measure success WITHOUT overfitting an animal's recorded behavior?
The success criterion is a **conjunction of controls**, each killing a specific failure mode the program has already
paid for. A claim of individual-specific reconstruction counts **only if it clears ALL of:**
- **(a) Held-out by condition, within animal** (leave-one-stimulated-identity-out) — predicts MEASURED responses the
  model never saw, in the same animal. Not self-consistency.
- **(b) Beats the SHARED-LATENT / low-rank null** (`Δ_pop = R²_own − R²_shared > 0`, animal-clustered CI excludes 0).
  Kills the **Flavell geometry-vs-function confound** (a unit looked predictable only via shared population geometry;
  Δ_pop ≤ 0) and the **Hydra low-rank trap** (a rank-~3 ensemble code makes any held-out neuron predictable from shared
  structure — the null is *unbeatable by construction* there, so the control is mandatory).
- **(c) Beats the MISMATCHED-ANIMAL control** (`Δ_mm = R²_own − R²_foreign > 0`, animal-clustered CI excludes 0) — the
  same individual-fitted model must do **worse** on a *foreign* animal. This is the definition of "individual-specific."
  It is **well-defined in C. elegans** (named neurons) — the exact reason it is *ill-defined* in Hydra (no
  correspondence) and *impossible* in Fish1.5 (N=1, no second co-registered animal).
- **(d) Beats a stronger-than-expression confound** — the Flavell lesson: beating a 2-scalar anatomical proxy is a
  **low bar** (`V3_HELDOUT_REVIEW`: +0.05 over size+brightness did **not** secure "neural function beyond
  position/anatomy"; ~35% of the stable signature stayed position-explainable). The confound to beat must be the
  *strongest available*, pre-registered.
- **(e) NOT scored against its own simulation.** Self-consistency (model reproduces model) is explicitly excluded;
  the target is always **held-out MEASURED** response.

**One line:** success = *within-animal held-out MEASURED prediction that beats shared-latent, mismatched-animal, AND
the strongest anatomical proxy, with animal-clustered CIs and a pre-registered MDE* — never simulation self-consistency.

### Q8 — What constitutes an INDEPENDENT TEST of a reconstructed nervous system?
Strongest → weakest, with what each actually licenses:
1. **Held-out INTERVENTION prediction** (predict the response to a perturbation — stim/silencing motif — the model was
   never fit on). This is the **only** test that probes the causal-efficacy layer and the pivot's defining move
   (correlational→causal). **Data-blocked** on open worm data; it is the B1-A target. *This is the gold standard.*
2. **Mismatched-animal held-out** (c above) — licenses "individual-specific," independent of any simulator, because it
   is a contrast between two real animals' data under a transferred model. Runnable on DANDI:001075 (§7).
3. **Held-out condition within animal** (a) — licenses "generic structure predicts this individual's unseen responses";
   independent of the fitting conditions but not of the simulator's structural priors.
4. **Cross-day / cross-session stability** (the mammalian analogue; `CLM-F-CROSS-DAY-FAILS`) — a persistence test.

**Non-tests (explicitly excluded):** reproducing the data the model was fit on; simulation self-consistency; recovering
a *generic* connectome's own simulated output; beating only chance or a weak anatomical scalar. An independent test must
be **external to the fit, external to the simulator where possible, and animal-clustered.**

### Q9 — How should the system represent UNOBSERVED neural states?
Most neurons are unrecorded in any given condition, and the behavioural state is never directly observed. Represent
unobserved state as a **latent-variable / state-space model**, not as missing data to be imputed pointwise:
- **Latent dynamical state `x_t`** carrying the unobserved neurons + global state, with an observation model mapping
  `x_t` → the recorded ΔF/F subset (plus the calcium forward model, Q5). This is the ALLEN01 method class — "can an
  individual neuron's activity be predicted from an **INCOMPLETE** recording of the surrounding population?"
  (`CLM-SB-ALLEN01`, [MEASURED] positive, preliminary — demonstrated feasible in mammalian cortex).
- **Marginalize, don't impute:** propagate uncertainty over the latent (Q5), so unobserved neurons contribute a
  distribution, not a false point value.
- **Honest ceiling:** the latent is only identifiable up to the subspace the observations span; components orthogonal to
  every delivered stimulus are **not** recoverable (a structural unidentifiability, not a tuning failure) and must be
  reported as such — do not let a flexible latent **absorb** structure it cannot see and re-badge it as explained
  variance (the Hydra manufacture-a-positive trap).

### Q10 — Which existing computational methods are most relevant?
| Method class | Role in the architecture | Evidence / prior art | Caveat |
|---|---|---|---|
| **State-space / LDS + nonlinear SSM** | represent `x_t`, unobserved neurons, latent state (Q9) | ALLEN01 incomplete-population reconstruction (`CLM-SB-ALLEN01`, [MEASURED]+) | identifiable only in the stimulated subspace |
| **System identification** (input-driven, subspace/EM) | fit `f_θ` from stim→response; per-individual edge corrections | SNSR-01 first-hop learned map (+0.0225) | first-hop only; deeper is degenerate without intervention (Q3) |
| **Hierarchical Bayesian individual-vs-group** | the shared↔individual partition (Q6) + shrinkage + partition uncertainty (Q5) | IBL01 shared-vs-individual region-representation (`CLM-SB-IBL01`, [MEASURED]+); IBL individual-gap CI excludes 0 (`CLM-F-SUBJECT-IDENTITY`) | small per-animal N → wide partition posteriors |
| **Latent-variable models** (shared latent + per-animal loadings) | the low-rank null AND the state representation | the Flavell/Hydra nulls are latent-variable models used *as controls* | a null here, a model there — must be kept distinct |
| **ABC / simulation-based inference** | posterior over degenerate weights; carry the ensemble (Q5) | the project's ABC-graded forward model | passive endpoint → flat ridge; report the set |
| **Measured-function-beats-proxy test** | the MMB arm (measured weights) | SYNPHYS01: measured synaptic physiology explains function beyond anatomy+type proxies (`CLM-SB-SYNPHYS01`, [INFERRED]+, Allen SynPhys/Campagnola 2022) | cortical slice, sampled pairs — proxy, not the worm |

**Design principle:** the SAME latent-variable machinery serves as **both** the representation of unobserved state
(Q9) **and** the null that individual-specific structure must beat (Q7b). Build it once; use it honestly on both sides.

---

## 2. The parameter hierarchy (SHARED vs INDIVIDUAL)

A three-tier generative model `response = G( structure, θ_shared, θ_individual, state ; stimulus )`:

| Tier | Parameters | Partition | Identifiable from | Evidence status |
|---|---|---|---|---|
| **T0 — Species-general (SHARED, strong prior, pooled)** | connectome topology; cell-class identity; receptor/channel *families*; graded-release form; sign *rules*; gap-junction structure | **SHARED** | across-animal pooling (legitimate here) | `[MEASURED]` (Cook) / `[INFERRED]` (sign rules); graded family is the correct shared class |
| **T1 — Individual static (MUST vary)** | observation/indicator gain; per-edge efficacy; developmental wiring deviation; per-cell excitability/threshold | **INDIVIDUAL** | per-animal activity (gain) + **intervention** (efficacy) + per-animal structure (wiring) | gain: activity-identifiable; efficacy/wiring: **data-blocked** / intervention-needed |
| **T2 — Individual state (MUST vary, time-varying)** | behavioural/arousal latent at recording; neuromodulatory gain | **INDIVIDUAL × time** | same-animal activity (shared latent + per-animal loadings) | activity-identifiable as a latent; mechanism not |

**The partition is the architecture.** T0 pooled gives the generic model. T1+T2 are what "individual-specific" *adds*,
and they are exactly the `4.55×` idiosyncrasy term pooling throws away. The open question — resolvable only partly on
open data — is **how T1-wiring/efficacy divides from T2-state** inside that idiosyncrasy.

---

## 3. The identifiability map (ACTIVITY-ALONE vs NEEDS-INTERVENTION vs DATA-BLOCKED)

| Individual quantity | Activity-alone? | Needs intervention? | Needs per-animal structure? | Open-data status |
|---|---|---|---|---|
| Observation / indicator gain (T1) | **YES** (per-animal scalar/low-rank) | no | no | **runnable now** (DANDI:001075) |
| Behavioural-state latent (T2) | **YES** (shared latent + loadings) | no | no | **runnable now** |
| First-hop functional edge correction | **YES, but small + first-hop only** (SNSR-01) | no (deeper: yes) | no | runnable; bounded positive known |
| Coarse cell-class e-phys scalars | **YES in-sample** (generalization unproven) | no | no | runnable (H4) |
| **Deep / polysynaptic efficacy SIGN+magnitude** | **NO** (degenerate under passive) | **YES** (stim-A/silence-B/read-C) | helps | **data-blocked** (B1-A pilot) |
| Per-individual WIRING (vs generic substitution) | **NO** (no per-animal connectome paired w/ function) | — | **YES** | **data-blocked** (no paired open set) |
| Short-term plasticity / release statistics | **NO** | **YES** (paired functional) | — | **data-blocked** |

**Reading:** the **gain + state + first-hop** layer is activity-identifiable **now**; the **causal-efficacy + wiring**
layer needs **intervention and/or per-animal structure** that open data does not supply. The dividing line *is* the B1
rationale — and it is also why the across-animal ceiling (Q4) must be excluded **first**: until the within-animal
re-split (§7) shows structure carries signal in the favorable regime, an "efficacy is the limit" (MMB) conclusion is
not licensed (`GAP_REPORT_V2` Part G — ICR is logically prior to MMB).

---

## 4. Success criterion (the independent test) — explicitly NOT self-consistency

A reconstructed individual nervous system is validated **only** by the conjunction in Q7 (a∧b∧c∧d∧e), scored on
**held-out MEASURED** responses, animal-clustered, with a pre-registered MDE and the solution-ensemble uncertainty of
Q5. The **single cleanest independent test** is, in strength order:

> **Held-out INTERVENTION prediction** (predict an animal's response to a withheld stim/silence motif) — the only test
> that reaches the causal-efficacy layer and the pivot's correlational→causal move. **Data-blocked** on open data (B1).

The **cleanest test runnable NOW** is its correlational precursor:

> **Within-animal held-out, beating the mismatched-animal control** (Q8.2 + Q7c) — licenses "individual-specific"
> without any simulator self-reference, as a contrast between two real animals. This is §7.

**Self-consistency (model reproduces its own simulation) is never a success criterion** and must not appear in any
verdict; nor is reproducing the fit data, beating chance, or beating a weak anatomical scalar.

---

## 5. Uncertainty propagation (summary spec)
Hierarchical Bayesian posterior-predictive, animal-clustered: `θ_individual ~ p(· | animal data, group prior)` →
`f_θ` → calcium forward model → predictive interval on held-out MEASURED ΔF/F. Carry the **solution ensemble** (flat
passive likelihood ridge), report the **individual-vs-group partition posterior** (not a point split), and score
against the **reliability ceiling** (`ρ=0.61` intra single-trial, not 1.0). Threshold-crossing uncertainty →
INCONCLUSIVE, not a forced verdict. Resampling unit = **animal**, always.

---

## 6. Staged roadmap

**Stage A — ICR tests on OPEN data (runnable now, CPU; director-gated designs, no sweep launched here).**
- **A1 = H1-precise (§7): within-animal held-out re-split of DANDI:001075.** Decides the ICR-vs-MMB fork (is the
  across-animal *ceiling* the binding constraint, or is structure insufficient even within-animal?). **Highest value.**
- **A2: calcium forward model re-scoring** (`GAP_REPORT_V2` H3) — re-score frozen outputs through a calibrated GCaMP
  transform; a positive partially overturns the whole convergent set at once (shared omission S2). Cheap, high-leverage.
- **A3: noise-ceiling test** — across-animal ceiling already ≈0.11 from existing data; intra ceiling at k≥8 needs a
  small dedicated test-retest (not in current open data). Anchors every other verdict.

**Stage B — needs B1-MEASURED data (owner-gated; NOT launchable now).**
- **B1-A: held-out intervention prediction** (stim-A/silence-B/read-C) — the gold-standard independent test (Q8.1),
  the only route to the causal-efficacy layer. The silencing measurement exists in no species (undemonstrated
  integration). **Rationale established (simulation feasibility); sufficiency untested.**
- **B1-B: measured per-edge efficacy** — the MMB arm, logically **downstream** of A1/A2 (not licensed while ICR
  confounds stand); worm-blocked, proxied by Allen SynPhys (SYNPHYS01).

**Explicitly retired / down-weighted (walls to respect):** Hydra (low-rank null unbeatable + N≈5 + no neuron identity →
NO-GO-TO-BUILD); Fish1.5 (N=1 → individual-specificity control undefined; observational → no causal axis; MARGINAL
correlational-only unlock); graded→spiking "upgrade" (graded is the correct class); generic-weight passive property-
addition (underpowered at any scale — the F4 canary).

---

## 7. Design-first open-data hypothesis for DIRECTOR GATING — **A1 / H1-precise**

**Not launched.** A precise, powered, open-data instantiation of WP-C's H1, threading all three prior walls. **Directly
verified runnable this pass** by a read-only coverage scan of `experiments/EXP-CELEGANS01/cache/trials.npz`.

**Hypothesis (falsifiable).** Evaluated **within one animal** (leave-one-stimulated-identity-out, predict that animal's
responders to the held-out stimulated identity), a connectome+sign model predicts held-out **MEASURED** responses
**above** (i) a per-animal **shared-latent/low-rank** null and (ii) the across-animal result, by a margin exceeding the
reliability-ceiling gap — AND a **per-animal-calibrated** variant beats the **mismatched-animal** control.
**Falsifier:** within-animal held-out does **not** beat the shared-latent null and/or the per-animal model does **not**
beat the mismatched-animal control → the convergent negatives are **genuinely structural/mechanistic, not a pooling
artifact**, and the MMB (measured-weights/intervention) case gains support. **Both outcomes are decisive** for the
ICR-vs-MMB fork — this is a design where every branch is informative.

**Why this threads the walls (the reason it is clean where Flavell/Hydra/Fish were not):**
- *vs Hydra:* C. elegans neurons are **named** → the mismatched-animal control is **well-defined** (Hydra's is not);
  and **N=104 animals** → animal-clustered CIs are not the ~5-cluster power wall.
- *vs Fish1.5:* **N=104, not N=1** → the individual-specificity (mismatched-animal) control is **runnable**.
- *vs Flavell:* the pre-registered confounds to beat are the **shared-latent null AND the mismatched-animal control**,
  not a weak anatomical scalar; and the regime removes the across-animal ceiling rather than fighting a position
  confound.

**Verified feasibility (read-only, this pass; coverage from `trials.npz`, 98,340 trials):** 104 animals; median **12**
distinct stimulated identities/animal; **68** animals with ≥10, **41** with ≥15, **25** with ≥20; median **58** distinct
responders/animal (max 99); median **620** (stim,resp) pairs/animal. → Leave-one-stimulated-identity-out is runnable on
**~41–68 animals** (choose the ≥10 or ≥15 threshold at pre-registration). Healthy animal-cluster count for CIs.

**Pre-registered controls / nulls (ALL must be addressed; animal as resampling unit):**
1. **Shared-latent / low-rank null** (Flavell+Hydra): per-animal `Δ_pop = skill_own − skill_sharedlatent > 0`, CI
   excludes 0. Latent fit on TRAIN conditions/neurons only (leakage-safe).
2. **Mismatched-animal control** (individual-specificity proper): a per-animal-calibrated model applied to a **foreign**
   animal must do worse — `Δ_mm > 0`, CI excludes 0. (Pre-run gate: verify shared-identity overlap between animal pairs
   supports the contrast; abort-to-INCONCLUSIVE if not, per the SNSR-03 rule.)
3. **Across-animal baseline** (the regime being escaped) and **stimulus-only** (0.129) as reference bars.
4. **Strongest anatomical/degree confound**, pre-registered (not a weak scalar).

**Decision rule (SNSR-03-disciplined):**
- **GO-positive:** (1) AND (2) clear at a pre-registered MDE → "the across-animal **ceiling**, not structure, was the
  binding constraint; generic structure carries individual-predictive signal in the favorable regime." Reframes the
  convergent negative (does not overturn the scoped claim — which was explicitly across-animal).
- **BOUNDED-NEGATIVE-DECISIVE:** tight animal-clustered upper bound below `δ_equiv` on (1) → "structure insufficient
  even within-animal" → **MMB/intervention gains support**; a clean, decision-relevant negative.
- **INCONCLUSIVE → report + do not over-read** (control ill-defined at overlap, or MDE unreachable).

**Honest ceilings bound EVERY branch (no branch reconstructs an individual):**
- The connectome is **GENERIC** (Cook 2019 substituted by name) — A1 tests the **evaluation-regime** (pooling)
  confound, **NOT** individual *structure*. A GO-positive means "pooling was the limiter," **not** "we reconstructed
  this animal's wiring." Individual *structure* still needs per-animal paired data (data-blocked).
- **Single-trial** intra reliability (`ρ≈0.61`, median 1 trial/condition) caps attainable skill; k-averaging to 0.93 is
  **not** available in open data.
- **Calcium ≠ spikes**; sign/weights remain `[INFERRED]`. A1 is **method-validation of the regime claim**, explicitly
  **not** biological reconstruction. MEASURED (the held-out responses) vs INFERRED (structure/sign) vs MODEL-PREDICTED
  (the forward model) kept distinct throughout.

**Resource:** CPU-scale (the frozen runs were CPU-bounded); **design → independent adversarial review → freeze → run**,
never an immediate launch. **This document launches nothing** and recommends A1 as the director's next gate.

---

## 8. Discipline / what was and was NOT done
Analysis/design only. Read-only throughout: the three strategic docs, B1 feasibility + reviews, the three individual-
specific walls, a bounded read-only `np.load` shape+aggregate on `trials.npz` (no heavy compute, no write, no commit),
and read-only `orkb_ro` queries on `.20` (no writes; `orkb_ro` is read-only by grant). **No experiment, frozen fit,
`.22`/forge-train/DB-listener, or ORKB record modified or write-queried.** No sweep launched, no compute job, no data
committed. No biological ground truth invented; no simulation self-consistency claimed as fidelity; MEASURED / INFERRED
/ MODEL-PREDICTED and Identified / Reconstructed kept strictly distinct. Negatives preserved. The A1 proposal is
**design-first for director gating**, not a result. Any consequential promotion requires independent adversarial review
(not performed here).

*Sources: the cited OBRI docs above; DANDI:001075 (Randi/Leifer) via the committed `trials.npz` cache (read-only);
ORKB `.20` `orkb.claim` (`CLM-F-CROSS-DAY-FAILS`, `CLM-F-SUBJECT-IDENTITY`, `CLM-SB-SYNPHYS01…`, `CLM-SB-IBL01…`,
`CLM-SB-ALLEN01…`), read-only. Prior art (Campagnola 2022 Science; Witvliet 2021; Cook 2019) as cited in the source docs.*
