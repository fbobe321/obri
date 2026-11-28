# B1 INITIATIVE — Independent Adversarial Review

**Date:** 2026-11-24 · **Reviewer role:** INDEPENDENT adversarial (did NOT author the B1 initiative, the causal-2hop package, or the acquisition plan) ·
**Target:** `docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_INITIATIVE.md` (promotes B1 to a concrete collaboration initiative; tracks B1-A causal-2hop silencing + B1-B measured-weights acquisition; owner's distinguishing design H-weights/H-more/H-model). ·
**Supporting read:** `experiments/EXP-CAUSAL2HOP/COLLABORATION_PACKAGE_DRAFT.md` + `FINAL_REVIEW.md` (causal-2hop already PASSED-with-corrections — not relitigated), `docs/OBRI_BIOFIDELITY_OVERNIGHT_REPORT_2026-11-25.md`, `docs/ri/B1_ACQUISITION_PLAN.md`, `docs/ri/B1_DISCRIMINATING_MEASUREMENT_VERIFICATION.md`, `experiments/EXP-WORM/RECEPTOR_SIGN_TABLE_BUILD.md` + `receptor_sign_table.provenance.json`. ·
**Mode:** analysis only; CPU; read-only. **The frozen receptor-sign run was not touched (confirmed untouched). No outreach, no new computation, no experiment launched. This reviews an INTERNAL owner-gated doc — ⛔ DO-NOT-SEND stands. Director commits this `.md` only.**

---

## VERDICT: **SOUND-WITH-CORRECTIONS** — with **one BLOCKER** on the central distinguishing-design identifiability claim

The underlying experiments are individually worth doing and are honestly built: B1-A is already independently cleared (FINAL_REVIEW, PASSED-with-corrections); the B1-B add-one-measured-property-vs-matched-controls machinery (equal-DOF arms, train-only fit, held-out scoring, matched nulls, capacity-confound refusal, GO-fires-review) is genuinely strong experimental discipline. **But the headline framing — that a factorial can cleanly separate H-weights from H-more from H-model — overstates what the design can logically deliver.** The three-way distinction is only *partially* identifiable; two of the three outcomes are confounded and one (H-model) is a residual bucket confirmable only by a null result. The initiative should proceed, but the distinguishing-design claim must be reframed to what it can actually identify before it informs any funding/collaboration decision. Below, per-check, BLOCKER/MAJOR/MINOR with specific fixes.

---

## Check 1 — Is the distinguishing design identifiable in principle? **NO, not as a clean three-way separation.** [BLOCKER + 2 MAJOR]

The factorial (add measured property P → held-out Δ vs matched controls; one property suffices → H-weights; only the combination helps → H-more; nothing helps → H-model) is a sound *test of a single proposition* — "does property P beat null N on observable O" — but it does **not** logically separate the three hypotheses. Concrete failure modes:

**[BLOCKER] F1 — H-more and H-model are confounded by compensation/overfitting-around-structure.** A measured property can improve held-out prediction not because it supplies biologically-necessary information, but because it gives the fitted free parameters a better regressor with which to *compensate for a mis-specified architecture* (a nuisance-correlate win). In that case "the combination helps" reads as **H-more** when the truth is **H-model** (the measurement only patched a structural hole). The overnight report's own F4 finding sharpens this: connectome-derived functional weights are currently held-out **harmful** in this architecture (amp-Spearman 0.089 vs 0.129 stimulus-only). So "adding measured weights fails to help" could equally mean *weights are not the limit* (H-model) **or** *this architecture integrates weights in a way that cannot use them* (also H-model, but for a mundane implementation reason) **or** *the measured weights are noisy/miscalibrated*. A held-out improvement and a held-out null are each compatible with ≥2 of the three hypotheses. This is the exact ambiguity the owner's own honesty frame warns about ("without sufficiently informative measurements we often cannot tell data-limit from model-limit apart") — and the factorial does not resolve it; it inherits it.

**[MAJOR] F2 — the trichotomy omits a fourth, dominant category: H-observation (measurement-channel insufficiency).** The held-out observable is slow saturating GCaMP (~1.7 s). If the differences the properties encode live below the calcium observation ceiling, **no** property closes the gap, and the design reads **H-model** when the true limit is the *readout modality*. This is not hypothetical: the overnight screen killed C2 (graded-vs-LIF) precisely because "20 s / 1.7 s calcium integrates away the sub-second signature," and killed C3/C4 on measurement walls too. The four computable-now experiments all died on a *measurement channel*, not on model structure. A design meant to adjudicate "data vs model" that cannot distinguish "model-structural limit" from "this observable can't see it" is missing its most frequently-realized outcome.

**[MAJOR] F3 — "closes the gap" is undefined; the trichotomy is a continuum forced into three bins.** Improvement is graded. If measured weights recover 40% of the residual and weights+sign recover 55%, is that H-weights ("weights are the key ingredient") or H-more ("need both")? The doc sets no threshold for "suffices" / "closes," no pre-registered effect-size ladder, and no rule for partial improvement. Without that, the H-weights/H-more assignment is an after-the-fact judgement call on a continuous quantity — not an identification.

**F4 — H-model is a residual bucket, positively unfalsifiable here.** "No measured property closes the gap → H-model" infers a structural limit from the *absence* of a measurement effect, over the necessarily-finite set of properties actually tried. That is absence-of-evidence, not evidence of a structural limit; one could always argue the next unmeasured property would have helped. H-model is at best *suggested*, never *identified*, by this design.

**What the design CAN identify (and this is real and worth stating):** for a specific property P, a specific matched null N, and a specific observable O, whether *adding P beats N on O under equal DOF and train-only fitting*. That is a legitimate, leakage-safe, capacity-controlled per-property necessity-over-null test. It is NOT a three-way discriminator of H-weights/H-more/H-model.

**Fix (required before the claim informs a decision):** Reframe the distinguishing design as a **per-property "beats-matched-null-on-this-observable" ladder**, not a clean H-weights/H-more/H-model identifier. Explicitly add **H-observation** as a fourth outcome and state that a global null (nothing helps) is jointly compatible with H-model *and* H-observation and cannot separate them on calcium alone. Pre-register the "gap-closed" effect-size thresholds and the partial-improvement decision rule. State plainly that a *positive* for a property is interpretable (that property carries necessary-over-null information for this observable) but that a *negative* is **not** a clean vote for H-model.

---

## Check 2 — Does the initiative overclaim what OBRI brings? **Mostly disciplined, two naming overclaims.** [1 MAJOR, 1 MINOR]

The doc largely preserves the correct scope — the overnight report is scrupulous ("Interface + reproducibility only — no biological-validity claim"; modular baseline bit-identical 19/19; harness 17/17 leakage/capacity/missing-null refused by construction). The computational artifacts genuinely are "ready now," and that is a fair claim.

**[MAJOR] The label "tested biological-fidelity framework" imports a validity claim the tests do not support.** The framework is tested for **interface fidelity, reproducibility, and leakage/capacity safety** — NOT biological fidelity. Naming it a "biological-fidelity framework" and listing it under "materially stronger than the research-question stage" invites a funder to read *biological validity as tested*. Fix: call it a **"leakage-safe, reproducibility-tested modular evaluation framework (biological validity NOT tested)"** everywhere it appears in a contribution list.

**[MINOR] "receptor-sign … proof-of-concept of the add-measured-property milestone"** — the run is live and frozen at 74/152 with **no verdict**. "Proof-of-concept" prejudges a result not yet in. It is a proof that the *protocol instantiates* the milestone, not that the milestone is *met*. Fix: "a live, frozen, protocol-complete *instance* of the add-property test; verdict pending, routed to independent review on completion."

---

## Check 3 — Is the milestone operationalization sound? **Largely yes; one category-slip and one shared-substrate caveat.** [1 MAJOR, 1 MINOR]

The receptor-sign instance is well-built and the leakage discipline is real: the sign table reads **zero** functional/held data (armed `h5py` guard raises on `funatlas.h5`; `load_signal_propagation_atlas` monkeypatched to no-op; build completed with guard un-tripped). M⊇B is bit-identical; M and B fit the identical six ABC params (equal DOF → no capacity win); the controls are constructed and validated (8/8): `flip_matched` (PRIMARY) preserves per-presynaptic flip count and permutes *which* postsynaptic targets carry the deviation — correctly isolating "do the receptor-identified **locations** matter" beyond "how many flips"; `degree_matched` guards sign↔hub-ness; `plain` preserves the marginal. This is a genuinely matched-control design and I credit it.

**[MAJOR] Category slip: receptor-sign is [INFERRED], not [MEASURED].** The milestone says "take a biological **measurement** not used to construct the model." The provenance JSON *itself* labels the property `"receptor-expression-derived [INFERRED] postsynaptic synaptic sign; NOT per-edge measured."` It is an inference (Fenyves NT+R rule) over an independent **measured modality** (CeNGEN scRNA-seq expression) — not a measurement of the property (sign) itself. Calling receptor-sign "the **first instance** of this [add-a-*measured*-property] milestone" (decision doc §milestone, §contributions) papers over the [MEASURED]≠[INFERRED] boundary the project otherwise polices. Fix: describe it precisely as "the first instance of adding an **independently-derived** property (receptor-sign, [INFERRED] from an independent measured modality, leakage-safe w.r.t. the held functional data)," and reserve "first [MEASURED]-property instance" for the B1-B measured-weights arm when/if it runs.

**[MINOR] The property is independent of the held functional data but NOT of the connectome.** The table is built on the exact Cook-2019 edge set/neuron ordering the base model uses. This is **not** held-out leakage (anatomy is shared by all arms and all controls, so it cannot inflate M over the nulls), but the decision doc's unqualified "a measurement not used to construct the model" should be stated as "not derived from the **held functional observations**" — the connectome *is* used to construct the model and is shared. Minor wording.

---

## Check 4 — B1-A / B1-B coherence: do they bear on the same question? **Partly — they are two different axes bundled under one headline.** [1 MAJOR]

They are both valuable, but they answer **different questions** and B1-A cannot feed the distinguishing design as framed:

- **B1-A** is an asymmetric **twin-FALSIFICATION existence test**: does the wired polysynaptic path carry *causal* signal at all (|f|≈1 falsifies the first-hop-only twin; f≈0 only fails to falsify)? FINAL_REVIEW is explicit that it does **NOT** discriminate within the propagation class and does **NOT** reconstruct weights.
- **B1-B** is a **measured-property-sufficiency** test: does adding a measured parameter close the anatomy→function *held-out prediction* gap vs matched nulls (the H-weights/H-more/H-model axis)?

These are orthogonal: existence-of-causal-propagation (B1-A) vs sufficiency-of-measured-parameters-for-prediction (B1-B). A B1-A positive (wired path carries signal) does **not** tell you whether *measured weights vs more vs model-structure* closes the prediction gap. **[MAJOR] The decision doc's §"distinguishing design" lists "the B1-A causal-2hop constraints" as one of the properties to "add" in the factorial alongside measured weights, receptor-sign, tonic, gap conductance.** That is a logical seam: B1-A yields a **binary falsification verdict over 27 motifs**, not a per-edge measured property you can incorporate into the digital worm and re-score on equal footing with a weight matrix. Treating a falsification outcome as an additive "property" in a sufficiency factorial conflates two incompatible object types. Fix: present B1-A and B1-B as **two complementary but distinct questions** of the initiative (A: does the wired 2-hop path carry causal signal; B: do measured parameters close the prediction gap), and remove B1-A from the list of "properties to add" in the factorial — or, if a derived constraint from B1-A is to be used, specify exactly what scalar/edge-level object is added and how, rather than "the causal-2hop constraints."

---

## Check 5 — Strongest skeptic objection

A skeptical funder or collaborating neuroscientist's single sharpest line:

> *"You have built the **consumer** for a measurement that does not exist in any species and has no demonstrated method in worm, and your flagship deliverable — telling data-limit from model-limit — is the one thing your design provably cannot deliver cleanly."*

Unpacked, and all load-bearing: (1) The B1-B rate-limiter — co-registered **measured** per-connection functional weights in one preparation — "does not exist in any species" and is "a multi-year wet-lab program" (B1_ACQUISITION_PLAN §2). (2) The one concrete feasible experiment, B1-A's silencing arm, is **NOT-DEMONSTRATED** (single-neuron-targeted optical silencing + whole-brain readout is a genuine new integration; B1_DISCRIMINATING_MEASUREMENT_VERIFICATION verdict 1). (3) The computational framework being "ready now" does not move either rate-limiter — readiness of the consumer is not readiness of the data. (4) Per Check 1, even once the measurement exists, the factorial confounds H-more with H-model and omits H-observation, so the promised "distinguish data-limit from model-limit" verdict is not cleanly earned. (5) F4 shows derived weights are currently held-out *harmful* in this architecture, so a measured-weights null is pre-loaded with an architecture-vs-data confound.

The honest rebuttal OBRI can make — and should foreground instead of the three-way-identification claim — is narrower and defensible: *OBRI has a leakage-safe, capacity-controlled, pre-registered harness that can, per independently-derived property, test necessity-over-matched-null on held-out neural observations, and a cleared causal experiment that can falsify the first-hop-only twin.* That is real and fundable on its own terms. The overreach is the clean H-weights/H-more/H-model story layered on top.

---

## Required corrections (before this doc informs any funding/collaboration decision)

1. **[BLOCKER — Check 1]** Reframe the distinguishing design from a clean H-weights/H-more/H-model identifier to a **per-property necessity-over-matched-null ladder**. Add **H-observation** as an explicit fourth outcome. State that a global null is jointly compatible with H-model and H-observation and does not separate them on calcium; pre-register "gap-closed" thresholds and the partial-improvement rule; state that a per-property *negative* is not a clean vote for H-model.
2. **[MAJOR — Check 4]** De-bundle: present B1-A (twin-falsification / causal-path existence) and B1-B (measured-parameter sufficiency) as two distinct questions. Remove "B1-A causal-2hop constraints" from the list of additive "properties" in the factorial, or specify the exact derived object and incorporation method.
3. **[MAJOR — Check 3]** Fix [MEASURED]≠[INFERRED]: receptor-sign is the first **independently-derived (leakage-safe)** property instance, not the first **measured-property** instance. Qualify "not used to construct the model" → "not derived from the held functional observations" (the connectome is shared).
4. **[MAJOR — Check 2]** Rename "tested biological-fidelity framework" → "leakage-safe, reproducibility-tested modular evaluation framework (biological validity NOT tested)" in every contribution list.
5. **[MINOR — Check 2]** Receptor-sign: "proof-of-concept" → "live, protocol-complete instance; verdict pending."

**Already in order (credit where due):** DO-NOT-SEND / owner-gated banners intact; B1-A honesty frame preserved verbatim (asymmetric falsification, preprints flagged, silencing-efficacy+sign pilot as a gate, prediction≠reconstruction); receptor-sign leakage guard armed and un-tripped; equal-DOF / capacity-confound-refused harness; matched nulls genuinely matched (flip/degree/plain); the owner's own qualification that "measured weights alone" is NOT proven is carried faithfully; frozen run protected.

---

## Summary (≤8 lines)

- **Verdict: SOUND-WITH-CORRECTIONS**, with **one BLOCKER** on the central distinguishing-design claim.
- **Is the distinguishing design analytically identifiable? NO — not as a clean three-way separation.** It is a sound per-property beats-matched-null test, but H-more and H-model are confounded (a measurement can help by compensating for a mis-specified architecture), H-model is a residual bucket confirmable only by a null, "gap-closed" is undefined, and the trichotomy omits H-observation (the calcium readout ceiling) — the outcome OBRI's own negatives most often hit.
- **Single most important weakness:** the initiative's flagship promise — adjudicating data-limit vs model-limit via the factorial — is the one thing the factorial provably cannot deliver cleanly; a per-property negative does not cleanly vote H-model.
- **Second:** the rate-limiter measurement (co-registered measured functional weights) exists in no species and the one feasible experiment (B1-A silencing) is an undemonstrated integration — "ready now" refers only to the computational consumer, not the data.
- The experiments are individually worth doing; reframe the claim, de-bundle B1-A from B1-B, and fix [MEASURED]≠[INFERRED]. ON-1 should cross-check Check-1's confounds empirically. **Review only — no experiment changed, nothing launched, DO-NOT-SEND stands.**
