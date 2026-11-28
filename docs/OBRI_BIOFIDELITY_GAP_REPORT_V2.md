# OBRI Biological Fidelity — Gap Report v2 (WP-C)

**Date:** 2026-11-25 · **Work package:** WP-C (B1-readiness campaign) · **Resource:** CPU-only, read-only analysis.
**Governing PRD:** `docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md`. **Builds on (does not re-derive):**
`docs/ri/biofidelity_registry.json` + `experiments/EXP-WORM/BIOLOGICAL_FIDELITY_MATRIX.md` (F1–F8),
`docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` (the reviewed scoped claim), `experiments/EXP-WORM/D2_MISSING_MECHANISMS.md`
(the P/M/D taxonomy), and the frozen negatives (CELEGANS01, SNSR-01/02, receptor-sign L2, EXP-WORM-L1).

## Purpose & the central question

The digital-worm program has produced a *convergent* set of negatives: a wiring diagram plus **[INFERRED]**
biological properties does not reach a trivial **[MEASURED]**-marginal baseline for deep, across-animal held-out
functional prediction. The convergent-synthesis review already endorsed a **scoped** version of this and flagged
four shared design choices (dataset, across-animal pooling, GCaMP observation, inferred structure). This report
does two things that review did not:

1. **Deepens the dependency audit into a concrete artifact-level map** (Task 2) — the negatives share far more
   than "the same dataset": they share the *same extracted derived data file, the same frozen split, the same
   observation model, and in two cases the same inferred-sign table*. The independence is confined to the
   model/estimator axis.
2. **Separates MEASURABLE MISSING BIOLOGY from INADEQUATE COMPUTATIONAL REPRESENTATION** (Task 9) and produces a
   **prioritized list of falsifiable hypotheses** (Task 10), ranked by (plausibility of changing the model's
   causal predictions × measurability).

**Evidence vocabulary (held strictly throughout):** `[MEASURED]` = an experimental value; `[INFERRED]` = derived
from other measurements through a model/rule (expression→sign, counts→weights); `[MODEL-PREDICTED]` = produced by
one of our simulators or by analyst judgement (plausibility scores are analyst judgement, labelled as such).
**Represented ≠ Constrained ≠ Validated ≠ Necessary ≠ Sufficient.** No mechanism below is asserted necessary or
sufficient. Consequential claims are flagged as requiring independent review before any ORKB promotion; this
document promotes nothing.

---

## PART A — The dependency audit: how independent ARE the negatives, really?

### A.1 Artifact-level dependency map (verified by reading the code this pass)

The five results usually cited as "convergent" are **CELEGANS01**, **SNSR-01**, **SNSR-02**, **receptor-sign L2**
(EXP-WORM ADD-MEASURED-PROPERTY), and **EXP-WORM-L1**. Inspecting the sources rather than the prose:

| Shared substrate | CELEGANS01 | SNSR-01 | SNSR-02 | Receptor-sign L2 | EXP-WORM-L1 | Evidence |
|---|---|---|---|---|---|---|
| Raw dataset DANDI:001075 (Randi/Leifer) | ✔ | ✔ | ✔ | ✔ | ✔ | all result docs |
| **Same extracted derived file `EXP-CELEGANS01/cache/trials.npz`** | ✔ (built it) | ✔ | ✔ | ✔ | (own on-disk cache, same extraction convention) | `snsr01_twin.py:118`; `worm_infer.py:97–108` ("mirror run_snsr01_real.py EXACTLY … on-disk cache only") |
| **Same frozen 174-eligible / 145-train / 29-held IDENTITY split** (read from `result_celegans01.json`) | ✔ | ✔ | ✔ | ✔ | ✔ | `snsr01_twin.py:52`; `worm_infer.py:118,597`; L1 result §1 |
| **Same observation model** (ΔF/F = post-offset mean − pre-baseline / F0; baseline 10 s, response 20 s, conf 0.75, sign-thr 0.1; **pooled by identity across animals**) | ✔ | ✔ | ✔ | ✔ | ✔ | `result_celegans01.json:observation_model`; propagated via `trials.npz` |
| Cook 2019 connectome (counts + gap matrix) | ✔ | ✔ | ✔ | ✔ | ✔ | all |
| **`stimulus-only` 0.129 as the bar** | ✔ | ✔ | ✔ | ✔ | — (uses target-marginal 0.545) | `snsr01_twin.py:91`; L1 uses a different baseline |
| **Same `receptor_sign_table.npz` (CeNGEN×Fenyves)** | — | — | — | ✔ | ✔ | `exp_worm_l1.py:53`; receptor-sign build |

**Independent across the five (the genuine degrees of freedom):**

| Axis | Values spanned |
|---|---|
| Model / estimator class | linear propagation twin `(I−αA)⁻¹−I`; learned first-hop structure→function edge map; ABC-fit graded recurrent forward model; parameter-free signed-reachability; **+ regularized nonlinear MLP (CELEGANS03-H5)** |
| Primary endpoint | amp-Spearman (×4) vs first-hop participation-AP (L1) |
| Decisive null | degree-null ensemble / flip-matched sign-shuffle / fan-out deep-scramble / matched sign-shuffle |
| Fitted DOF | 0 (L1, parameter-free reach) → 2 (linear twin) → 6 (ABC graded) → MLP capacity sweep |

### A.2 Independence verdict

**The convergence is real but it is convergence across *one* axis only — the model/estimator class — on top of a
single shared data-generating-and-observation substrate.** Concretely:

- **What the convergence genuinely rules out:** "the negative is an artifact of a particular model class / a
  too-simple model." Five model classes spanning 0→6 fitted DOF, linear and nonlinear, parameter-free and ABC-fit,
  all land on the same side; **EXP-CELEGANS03-H5 explicitly refuted the models-too-simple (H5) hypothesis** (a
  richer MLP with multi-hop + gap + nonlinear tanh propagation was *worse* than stimulus-only). This is a strong,
  non-trivial result and it is the part that survives.
- **What the convergence CANNOT rule out — because every result inherits it identically:** anything in the shared
  substrate. A single choice made once in the CELEGANS01 extraction (the ΔF/F window, the 0.1 response threshold,
  identity-pooling across animals) propagates **bit-identically** into all five via `trials.npz` and the committed
  split. These are not five independent observations of "structure is insufficient"; they are five estimators
  reading one derived observation of one dataset under one pooling regime. The receptor-sign L2 and L1 negatives
  additionally share the *identical* inferred-sign artifact, so they are not independent tests of "inferred sign
  is uninformative" — they are two endpoints on one sign table.

**The quantitative sharpening the synthesis review lacked (B1_FEASIBILITY_STUDY, independently reproduced):** the
shared across-animal pooling regime has a **measured** reliability ceiling. Intra-animal test–retest `r = 0.61`;
across-animal (pool by identity, predict a held-out animal) `r = 0.11` (0.10 responsive). The two-level variance
model fit to both anchors gives **animal-idiosyncrasy variance ≈ 4.55× the reproducible signal**, and an
across-animal **hard ceiling of ρ ≈ 0.18 even at infinite trials**. SNSR-01's twin already sits at 0.1515 and
stimulus-only at 0.129 — i.e. **the models are already operating at the across-animal reproducibility ceiling.**
This is decisive for interpretation: a shared ceiling that binds *regardless of the structural substrate* can
generate all five negatives on its own. The negatives do **not** separate "inferred structure is insufficient"
from "the across-animal channel is near-exhausted," because they never varied the axis (pooling regime) on which
those two explanations differ.

> **Dependency verdict (one line).** The negatives are **independent in model class and refute the
> models-too-simple hypothesis, but they are NOT independent in data, observation model, pooling regime, held-out
> split, or (for two of them) the inferred-sign artifact — and they all sit at a MEASURED across-animal ceiling
> (ρ≈0.11–0.18) that is itself an unexcluded common cause. They are best read as one well-controlled observation
> replicated across estimators, not five independent lines of evidence.** The strongest honest claim is therefore
> narrower than "anatomy + inferred biology is insufficient": it is "*no estimator class* extracts deep
> across-animal function from this inferred-structure substrate beyond a trivial marginal — on a channel whose
> reproducibility ceiling may already be the binding constraint."

---

## PART B — Biological assumptions SHARED by the failed models (Task 1)

Each assumption is tagged with its evidence status and with whether it is a candidate *common cause* of the
negatives (i.e. untested because shared).

| # | Shared assumption | Status | Where it enters | Common-cause risk |
|---|---|---|---|---|
| S1 | **Across-animal pooling is a valid surrogate for an individual** (responses pooled by neuron identity across worms) | `[INFERRED]` modelling choice | observation model, all five | **HIGHEST** — measured ceiling ρ≈0.11–0.18; animal idiosyncrasy 4.55× signal |
| S2 | **Calcium ΔF/F is a faithful proxy for the neural response** (amplitude over a 20 s window) | `[MEASURED]` signal, `[INFERRED]` as "the response" | observation model, all five | HIGH — spike↔ΔF/F nonlinearity + temporal blur, shared |
| S3 | **Synaptic sign = CeNGEN expression × Fenyves ionotropic rule** (postsynaptic receptor determines sign) | `[INFERRED]` from scRNA-seq | receptor-sign L2, L1; (GABA-only split in others) | MEDIUM — only 32.3% edge coverage; mRNA ≠ surface protein current |
| S4 | **Synaptic efficacy ∝ anatomical synapse count** (× global class conductances) | `[INFERRED]` (counts `[MEASURED]`, proportionality assumed) | all five | MEDIUM-HIGH — the named binding gap (efficacy ≠ count) |
| S5 | **Graded, linear-ish propagation on a static connectome** (no STP/STD, no plasticity, no state) | `[INFERRED]` / field-standard | all five | MEDIUM — but H5 tested nonlinearity and found no rescue |
| S6 | **One parameter set for all 302 neurons** (uniform `~9` scalars; no cell-specific dynamics/channels) | `[INFERRED]` BlindGuess priors | all five forward models | MEDIUM — in-sample constrained, does not generalize |
| S7 | **The connectome is a generic cross-individual reference** (Cook 2019 labelled substitution for each animal) | `[MEASURED]` (one animal) used as `[INFERRED]` for all | all five | MEDIUM — compounds S1 |

The crucial observation: **S1, S2, S4, S7 are shared across *all five* and were never varied.** They are precisely
the assumptions a convergent negative *cannot* indict, because convergence requires them held fixed. S3 and S5/S6
were partially varied (receptor-sign vs GABA-only; linear vs MLP) and those variations are the parts that
genuinely generalize.

---

## PART C — Why even FIRST-HOP prediction fails (Task 3)

EXP-WORM-L1 found the model *below* the target-marginal baseline even at first hop (model AP 0.412 < baseline
0.545, Δ −0.133, CI excludes 0; p vs sign-shuffle = 0.886). This is stronger than a "deep-null" and needs its own
cause analysis. Candidate causes, with evidence:

1. **The baseline already absorbs the dominant signal (metric/baseline confound).** The target-marginal baseline
   encodes "which neurons are globally responsive" — a `[MEASURED]` per-target rate. Across-animal, that marginal
   is near the reproducibility ceiling (S1), so it is a *strong* bar. A first-hop structural score that is
   uncorrelated with per-target global responsiveness will lose to it even if the structure is locally correct.
   SNSR-02's own diagnosis (high-ranked ~9% first-hop targets carry disproportionate rank weight) is the same
   mechanism seen from the amplitude side. **This is an inadequate-representation (baseline/metric) issue, not
   evidence that first-hop wiring is wrong.**
2. **Parameter-free drive mismatched to magnitude.** L1's drive `|Σ 0.5^k M^k|` is a fixed-decay reachability
   score with 0 fitted DOF; it was deliberately not calibrated to response magnitude. First-hop *amplitude* in
   SNSR-01 (the +0.0225 positive) required a *learned* first-hop edge map (α=0.3). So first-hop structure does
   carry a little signal, but only when a functional correction is *fit* — the parameter-free form discards it.
3. **Sign enters first-hop scores only through multi-hop interference** (L1 model §3), so at pure first hop the
   decisive sign-shuffle is nearly inert (null Δ −0.1275 ≈ real Δ −0.1331) — the receptor-sign specificity is not
   carrying first-hop participation information beyond the baseline.
4. **The across-animal ceiling again.** First-hop participation is still an across-animal quantity; S1 binds here
   too.

**Reading:** the first-hop failure is predominantly a **baseline-is-strong + uncalibrated-drive + across-animal-
ceiling** story (computational-representation + shared-substrate), not proof that the connectome's first-hop
topology is biologically wrong — SNSR-01 shows a fitted first-hop map *does* clear stimulus-only by +0.0225.

---

## PART D — Calcium-imaging limitations for recovering electrophysiological dynamics (Task 4)

The shared endpoint (S2) is GCaMP ΔF/F. Known, `[MEASURED]`-literature limitations and how each could bias the
negatives:

| Limitation | Effect on the endpoint | Does it plausibly mask real structure? |
|---|---|---|
| **Temporal low-pass / slow decay** (indicator τ ≫ membrane τ; C. elegans responses are graded and slow) | Fine timing and fast transients blurred; the 20 s amplitude window integrates them out | Partially self-mitigated: the endpoint is a 20 s *amplitude*, not timing — so timing blur matters less for *this* metric than for an L2-dynamics metric. Reduces, does not eliminate, the concern. |
| **Nonlinear, saturating, non-negative transform** (ΔF/F is a compressive function of underlying signal; little sensitivity to hyperpolarization) | Sign and dynamic-range compression; inhibition under-represented; a model that predicts graded V is scored against a nonlinearly-transformed, rectified observable | **Yes** — a forward model outputting membrane-V is penalised for the *indicator transform* it never applies. This is a concrete inadequate-observation-representation gap. |
| **Indicator- and expression-level heterogeneity across animals** | Per-animal gain differences inflate across-animal variance | Feeds S1 directly — part of the 4.55× idiosyncrasy may be *indicator* idiosyncrasy, not neural |
| **Stimulus co-activation of neighbours** (optogenetic spillover) | Corrupts the "single-neuron stim" assumption at the source | Adds noise to the structural target; shared across all five |

**Implication:** the models output an electrophysiological variable (graded V / propagated drive) but are scored
against a **nonlinearly-transformed, temporally-blurred, rectified** observable, with **no explicit calcium
forward model** in any of the five. This is a shared, cheap-to-test representation gap (see H3 below).

---

## PART E — Graded-potential vs spiking representation: does the model match the biology? (Task 5)

This is a case where OBRI's representation is **largely correct**, and that matters for the dichotomy.

- **Biology `[MEASURED]`:** C. elegans is predominantly **non-spiking / graded** (Wicks 1996; Kato 2015;
  Goodman/Lockery ephys). A minority show action potentials / regenerative dynamics (AWA, RMD, AVL, DVB per
  targeted ephys).
- **OBRI representation:** single-compartment **graded-potential** membrane with sigmoidal graded release
  (`connectome_ns.py:106–133`) — the field-standard and *correct primary* worm model class (unlike Shiu's LIF,
  which is wrong for the worm).
- **Verdict:** the graded-vs-spiking choice is **not a plausible cause of the negatives** — it is a point of good
  fidelity. The residual mismatch is the untreated **minority of regenerative cells** (a cell-specific-dynamics
  gap, folded into F3/S6), not the graded assumption itself. **Do not spend measurement budget "fixing" the
  graded model to spiking.** This is an important negative finding for the gap report: a plausible-sounding
  "representation gap" that the evidence says is *not* the problem.

---

## PART F — Mechanism inventory: present, absent, or mis-represented (Tasks 6–7)

Consolidated from the F1–F8 registry and D2, with the fidelity question made explicit per mechanism. Full
hypothesis templates for the actionable ones are in Part H.

| Mech | Status | Represented? | Constrained? | Validated? | Fidelity question |
|---|---|---|---|---|---|
| **F1 sign** | partial | yes (adapter) | imposed (attribution nulls) | **NO** (NO-GO) | inferred sign insufficient *for this endpoint* |
| **F1 receptor kinetics** | absent | no | — | — | temporal receptor filter missing (desensitization, rise/decay) |
| **F2 neuropeptide / extrasynaptic** | absent | no (0 of 31,417 edges) | — | — | wireless modulatory layer entirely unmodelled |
| **F2 neuromodulation (monoamine)** | absent | no | — | — | state/gain terms absent; could *be* part of S1 idiosyncrasy |
| **F3 graded membrane family** | partial | **yes (correct family)** | in-sample | NO (held-out) | correct class (Part E) |
| **F3 cell-specific dynamics / channels / morphology** | absent–partial | no (uniform 9 scalars) | — | — | 302 cells share one param set; regenerative minority untreated |
| **F4 functional efficacy (≠ count)** | partial | counts×class scale | in-sample | **NO (held-out negative)** | the named binding gap |
| **F4 STP / STD / release prob** | absent | no | — | — | no short-term plasticity |
| **F5 plasticity / internal state** | absent | no | — | — | stateless; data-blocked for the worm |
| **F6 gap junctions** | functional | yes (structure + global g) | in-sample | NO (held-out) | not innexin-type / rectifying resolved |
| **F7 embodiment** | partial | loop closes | fitted to kinematics | **NO (0 crawlers, ~292k evals)** | neural drive bottleneck, consistent with F4 |
| **F8 development / slow** | absent | no | — | — | out of scope |

**Electrical coupling (F6)** is the best-represented mechanism and is first-class in every variant; its gap is
*type-resolution* (innexin-specific/rectifying conductances), which needs `[INFERRED]` innexin expression — a
second-order refinement, not a leading cause.

**Individual-specific circuit differences + state dependence (Task 7).** Two distinct axes, both pointing at S1:
(i) **structural** individual variability is `[MEASURED]`-open (Witvliet 2021, 8 isogenic developmental
connectomes) but is *not paired* with per-individual function, so it cannot currently be tested as a cause;
(ii) **state/idiosyncrasy** variance is the measured 4.55× animal-idiosyncrasy term — it may be behavioural-state
(F2/F5), indicator (S2), or wiring (Witvliet) in origin, and the experiments as designed *cannot attribute it*
because they pool it away. This is why the same-animal test (H1) is the single most decision-relevant experiment.

---

## PART G — The central dichotomy: MEASURABLE MISSING BIOLOGY vs INADEQUATE COMPUTATIONAL REPRESENTATION (Task 9)

This extends D2's P/M/D taxonomy (Parameter-identifiable / Missing-mechanism / Data-blocked) to the *neural
prediction* question (D2 analysed the locomotion/buckling failure; here the target is the held-out functional
negatives).

**Definitions used here.**
- **Inadequate Computational Representation (ICR):** the gap is in *how we model or evaluate on data we already
  have* — the observation model, the eval regime (pooling), the baseline/metric, an unfit parameter the structure
  already supports, or a missing transform. **Fixable without new biological measurement.** Falsified or confirmed
  cheaply.
- **Measurable Missing Biology (MMB):** the gap is a *biological quantity absent from the model that is not
  constrainable by any data we hold* — would require a new measurement (possibly blocked for the worm, possibly
  accessible in a proxy system). **The genuine "needs new data" class.**

| Candidate gap | ICR or MMB | Why | Worm-measurable now? |
|---|---|---|---|
| Across-animal pooling regime (S1) | **ICR** (eval design) | re-analysable within-animal on existing data; ceiling is a regime property | **Yes** (re-analysis; feasibility to verify) |
| Calcium forward model (S2) | **ICR** (observation) | add published GCaMP transform to the eval; no new data | **Yes** |
| Baseline/metric strength (Part C) | **ICR** | choose estimand/baseline; re-score existing | **Yes** |
| Class-level conductance / coarse cell-class split (S6 coarse) | **ICR** (parameter, P-class) | structure already present; fit from existing | **Yes** |
| Receptor-sign *representation* (S3) | **ICR** (which inferred encoding) | a different sign rule / weighting is still inferred-from-existing | **Yes** (bounded; one encoding already NO-GO) |
| **Measured per-edge functional efficacy (F4)** | **MMB** | efficacy ≠ count; no open worm dataset pairs measured weights + whole-circuit function | **No (worm-blocked)**; proxy via Allen SynPhys |
| STP/STD / release statistics (F4) | **MMB** | not in any static wiring; needs paired functional measurement | No (worm-blocked) |
| Neuromodulatory / extrasynaptic *state* (F2) | **MMB** | dynamic, not in static wiring; needs concurrent biosensor + stim atlas | No (not co-registered in open data) |
| Full per-cell electrophysiology / channels (F3) | **MMB** (D-class) | needs per-neuron voltage-clamp; not in any whole-worm set | No |
| Plasticity / longitudinal state (F5) | **MMB** | needs before→after longitudinal functional recording | No (data-blocked) |
| Innexin-type gap conductances (F6) | **MMB (soft)** | needs innexin expression (inferred) + junction ephys | Partial (inferred only) |

**The dichotomy's punchline.** The *cheapest, highest-leverage* gaps are **ICR** — and critically, **they are
exactly the shared-substrate assumptions (S1, S2, baseline) that the convergent negatives could not indict.** Until
the ICR items are tested, we cannot attribute the negatives to MMB at all. The program has (correctly) named
measured functional weights (F4) as the leading MMB candidate, but the across-animal ceiling means an MMB
conclusion is **not yet licensed**: a model could have perfect measured weights and still be capped at ρ≈0.18
across animals. **The ICR tests are logically prior to any MMB claim.**

---

## PART H — Prioritized falsifiable hypotheses (Tasks 8 & 10)

Ranked by **(plausibility of changing the model's causal predictions) × (measurability)**, each scored 1–5
(`[MODEL-PREDICTED]` / analyst judgement, not measured). For every hypothesis: biological evidence · existing
computational support · relevant negatives · required measurements · proposed validation · identifiability limits ·
expected value. **None is asserted necessary or sufficient.**

### H1 — Same-animal (within-individual) held-out reconstruction breaks the across-animal ceiling [ICR] — score 5×5 = 25

- **Hypothesis (falsifiable):** evaluated *within one animal* (hold out a stimulated identity, predict it from
  that animal's other stimulated responses), a connectome+sign (or even stimulus-only) model exceeds the
  across-animal ceiling (intra ρ=0.61 vs across 0.11). **Falsifier:** within-animal held-out does **not** beat the
  across-animal result by a margin exceeding the ceiling gap → the negatives are genuinely structural/mechanistic,
  not a pooling artifact, and MMB claims gain support.
- **Biological evidence `[MEASURED]`:** intra-animal test–retest r=0.61 vs across r=0.11; animal idiosyncrasy
  4.55× signal (B1_FEASIBILITY_STUDY, independently reproduced).
- **Existing computational support:** the twin already sits at 0.15 ≈ the across-animal ceiling → headroom only
  exists in the within-animal regime.
- **Relevant negatives:** all five live in the across-animal regime; same-animal is **untested** (synthesis
  review caveat (a), the strongest caveat).
- **Required measurements:** **none new** — re-analysis of DANDI:001075. *Identifiability limit / honest caveat:*
  feasibility depends on per-animal stimulation coverage (need enough stimulated identities per worm to hold one
  out); this must be verified before the test is declared runnable, and single-animal n will be small.
- **Proposed validation:** construct a within-animal leave-one-stimulated-identity-out split; compare to the
  committed across-animal split with identical model + metric; report per-animal and pooled CIs.
- **Expected scientific value:** **decisive** — it is the one test that separates "across-animal channel
  exhausted" from "structure insufficient," and it reframes the entire convergent-negative interpretation. This is
  the single highest-priority item in the report.

### H2 — Measured per-edge functional synaptic weights close the gap where inferred structure fails [MMB] — score 5×2 = 10 (worm) / 5×3 (proxy)

- **Hypothesis:** a model with **[MEASURED]** per-edge efficacy (+ STP) predicts held-out responses better than
  the same model with EM-count / expression-derived weights. **Falsifier:** measured weights do **not** beat
  count/expression weights on matched held-out responses.
- **Biological evidence `[MEASURED]`:** Allen SynPhys (Campagnola 2022) — measured PSP *is* the weight; >92% of
  log|PSP| variance is residual to anatomy; SYNPHYS01 (reviewed) found measured function adds real rank
  information proxies miss (Spearman 0.32→0.57).
- **Existing computational support:** F4 held-out negative + H5 refutation localise the gap to a
  measurement/structure gap, not model capacity.
- **Relevant negatives:** CELEGANS01/SNSR-02/CELEGANS03-H5 (count-based insufficient); CELEGANS02 (expression-
  predicted extrasynaptic → w=0).
- **Required measurements:** paired measured functional weights + whole-circuit function in **one** preparation.
  **No open worm dataset supplies this** (the named structural gap). *Identifiability limit:* Allen SynPhys is a
  cortical **slice**, sampled pairs, not a whole small nervous system; PSP ≠ single-synapse weight; the proxy
  *tests* the mechanism, it does not fill the worm gap.
- **Proposed validation:** (accessible) measured-vs-proxy weight test on Allen SynPhys (partly done, SYNPHYS01);
  (worm, blocked) owner-gated targeted-perturbation design (B1) — **note:** B1's "~100–300× more identifiable" is
  **simulation-only feasibility on OBRI's own forward model**, not evidence measured weights *will* succeed
  (binding synthesis caveat §5).
- **Expected value:** high — this is the leading MMB candidate and the mission's forward path — **but it is
  logically downstream of H1/H3** (an MMB conclusion is not licensed while the ICR confounds stand).

### H3 — An explicit calcium forward model changes the held-out ranking [ICR] — score 3×5 = 15

- **Hypothesis:** scoring a forward model's membrane-V output through a calibrated GCaMP transform (compressive
  nonlinearity + temporal kernel + rectification) rather than against raw ΔF/F changes which models clear the bar.
  **Falsifier:** adding the calcium forward model leaves all five negatives materially unchanged.
- **Biological evidence `[MEASURED]`:** published GCaMP indicator kinetics/nonlinearity (indicator calibration
  literature); C. elegans graded, slow responses.
- **Existing computational support:** none of the five applies a calcium observation model — a shared omission
  (S2).
- **Relevant negatives:** every result's honesty block flags "calcium ≠ spikes" but none *acts* on it.
- **Required measurements:** none new (published indicator parameters). *Identifiability limit:* the endpoint is
  already a 20 s amplitude, so timing-blur sensitivity is reduced → the expected effect is **modest**; the
  nonlinearity/rectification (inhibition under-representation) is the more plausible lever than timing.
- **Proposed validation:** re-score the existing frozen model outputs through a parameterised GCaMP forward model;
  sensitivity-sweep the indicator parameters; report whether any negative flips.
- **Expected value:** high leverage-per-cost — because S2 is shared across all five, a positive here would
  partially overturn the *entire* convergent set at once; a negative hardens the MMB case.

### H4 — A coarse cell-class electrophysiology split improves generalization [ICR, P-class] — score 3×4 = 12

- **Hypothesis:** replacing the single 9-scalar parameter set with a few **class-level** sets (e.g. B-type /
  D-type inhibitory / command / regenerative-minority) improves held-out prediction. **Falsifier:** class-level
  parameters do not beat the uniform set out-of-sample.
- **Biological evidence `[MEASURED]`:** cell classes differ (RMD/AWA regenerative vs graded B-class; Nicoletti
  2019/2024 ephys-constrained HH for ~8 classes).
- **Existing computational support:** D2 flags the coarse split as P-class (identifiable from existing kinematics/
  function); current uniform params are in-sample-constrained but don't generalize (F3/F4).
- **Required measurements:** none for the coarse split (fit from existing); full per-cell is D-class (blocked,
  needs per-neuron voltage-clamp). *Identifiability limit:* risk of absorbing variance without generalizing;
  carry the solution ensemble, not one fit.
- **Proposed validation:** add class-level conductance DOF to `worm_infer`, re-run the held-out protocol.
- **Expected value:** medium; also feeds the F7 locomotion fix (D2 B1–B5).

### H5 — A different inferred-sign / weighting encoding is informative where CeNGEN×Fenyves was not [ICR, bounded] — score 2×4 = 8

- **Hypothesis:** an alternative inferred encoding (different threshold, graded receptor-abundance weighting,
  monoaminergic edges included, innexin-weighted gap) carries held-out signal the frozen sign table did not.
  **Falsifier:** alternative encodings also fail the flip-matched null.
- **Relevant negatives:** receptor-sign L2 NO-GO + L1 NO-GO bound **one** encoding (coverage 32.3%, 11.6% flips)
  under **two** endpoints; representation-specificity caveat (synthesis §3.6) means other encodings are not
  indicted. *Identifiability limit:* still `[INFERRED]`; mRNA ≠ surface current (CeNGEN limitation); diminishing
  returns given the ceiling.
- **Expected value:** low-medium; a cheap bounded follow-up, not a mission pivot.

### H6 — Neuromodulatory/behavioural-state is a large component of the idiosyncrasy term [MMB] — score 3×1 = 3 (worm)

- **Hypothesis:** the 4.55× animal-idiosyncrasy variance is substantially neuromodulatory state, recoverable with
  a concurrent biosensor. **Falsifier:** measured neuromodulator state does not reduce across-animal residual.
- **Relevant negatives:** CELEGANS02 (expression-predicted extrasynaptic → w=0, scoped). *Identifiability limit:*
  no open worm dataset co-registers a neuromodulator biosensor with the single-neuron-stim atlas; GRAB-DA sets
  exist but are bulk/regional state, not per-synapse modulatory weight (bio-recon-gap §4 H2).
- **Expected value:** high if measurable, but **worm-blocked now** → low current priority.

### Hypotheses explicitly DOWN-weighted (stated to prevent misallocation)

- **Graded→spiking "upgrade":** rejected (Part E) — the graded family is correct; not a cause.
- **Neuropeptide 31,417-edge layer for the *neural-amplitude* endpoint:** D2 classifies as modulatory, not the
  core generator; adding 31k unconstrained inferred edges is massive unidentifiability. Evidence-gated for
  behavioural-state fidelity only.
- **Full per-cell biophysics from kinematics/function:** unidentifiable (D-class); do not attempt.

---

## PART I — Handback summary

### Shared-assumption dependency verdict (how independent ARE the negatives?)

**Weakly independent.** They are independent on **one** axis — model/estimator class (linear, learned-first-hop,
ABC-graded, parameter-free, nonlinear-MLP; 0→6 DOF) — and that independence is meaningful: it refutes the
models-too-simple hypothesis (CELEGANS03-H5). But they are **not** independent on data (same `trials.npz`),
observation model (same ΔF/F window + identity pooling), held-out split (same committed 145/29), primary baseline
(stimulus-only 0.129), or — for receptor-sign L2 and L1 — the inferred-sign artifact (same `receptor_sign_table.npz`).
All five sit at a **[MEASURED]** across-animal reproducibility ceiling (ρ≈0.11–0.18; idiosyncrasy 4.55× signal)
that is an **unexcluded common cause**. They should be read as **one well-controlled observation replicated across
estimators**, not five independent confirmations — which **tightens the promotable claim to**: "no estimator class
extracts deep across-animal function from this inferred-structure substrate beyond a trivial marginal, on a channel
whose reproducibility ceiling may itself be binding." (This is consistent with, and slightly narrower than, the
already-ingested scoped claim `CLM-WORM-CONVERGENT-NEGATIVE-SCOPED`; it would need independent review before any
ORKB refinement — this report self-promotes nothing.)

### The single highest-priority MMB vs the single highest-priority ICR

- **Highest-priority MEASURABLE MISSING BIOLOGY:** **measured per-edge functional synaptic weights (efficacy ≠
  count; + STP/release statistics)** — the named binding gap (F4), supported by Allen SynPhys (>92% strength
  variance residual to anatomy; SYNPHYS01). But it is **worm-data-blocked** and, crucially, **logically downstream
  of the ICR tests**: the across-animal ceiling means measured weights are not yet licensed as *the* answer.
- **Highest-priority INADEQUATE COMPUTATIONAL REPRESENTATION:** **the across-animal pooling regime itself (S1)** —
  testable on existing data via a within-animal held-out reconstruction (H1). It is the single most
  decision-relevant experiment because it determines whether the negatives reflect structure insufficiency (→ pursue
  MMB) or channel exhaustion (→ the across-animal program is near its ceiling regardless of mechanism).

### Top-3 ranked falsifiable hypotheses + required measurements

1. **H1 — Same-animal held-out reconstruction beats the across-animal ceiling.** *Required:* none new; within-animal
   re-split of DANDI:001075 (verify per-animal stim coverage first). *Decides the ICR-vs-MMB fork.*
2. **H3 — An explicit calcium forward model (nonlinearity + rectification + kernel) changes the held-out ranking.**
   *Required:* published GCaMP indicator parameters; re-score existing frozen outputs. *High leverage because S2 is
   shared across all five.*
3. **H2 — Measured per-edge functional weights beat count/expression weights.** *Required (worm):* paired measured
   weights + whole-circuit function in one prep — **no open dataset supplies this** (the structural gap);
   *accessible proxy:* Allen SynPhys measured-vs-proxy test (partly done). *The leading MMB candidate, but gated
   behind H1/H3.*

---

*Analysis/intelligence only. No experiment, frozen fit, ORKB record, or protected artifact (`.22`, forge-train,
DB listener) was modified or queried-with-writes; all cited results are read-only from committed docs/code and
verified by source inspection this pass. Negatives preserved; MEASURED / INFERRED / MODEL-PREDICTED kept distinct;
no mechanism asserted necessary or sufficient. Consequential reframings (tightened convergent claim; MMB vs ICR
ordering) would require independent adversarial review before any ORKB promotion — not performed here.*
