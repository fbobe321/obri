# OBRI B1 Collaboration Proposal — Targeted perturbation in *C. elegans*: a measured anatomy→function bridge

> # ⛔ DO-NOT-SEND — OWNER-REVIEW-GATED ⛔
> **This is an internal proposal for the OWNER to review and decide whether/how to use. It is NOT outreach and
> contains NO message to any laboratory and NO named recipient.** OBRI has contacted no one and has no send
> capability. Any approach to any laboratory is the owner's decision alone. The owner-gated draft message lives
> separately in `experiments/EXP-CAUSAL2HOP/OUTREACH_DRAFT.md` and remains unsent. Preparing this proposal is
> authorized; sending is not.

**Date:** 2026-11-25 · **Priority:** P0 · **Status:** ✅ **COLLABORATION-READY** — consolidation of multiply-reviewed
material; independent adversarial review DONE (`OBRI_B1_COLLABORATION_PROPOSAL_REVIEW.md`, 4487b9b: CHANGES-REQUIRED, 0
BLOCKER / 1 MAJOR / 4 MINOR; honesty audit PASSED on reconstruction-unproven + identifiability≠recovery) → all 5 fixes
applied by the Director (G2 over-27 median SNR ≈0.4 + prior-spread dependence now stated; "whole nervous system"
superlative softened to the 27-motif existence test; G3-vs-G2 power scope clarified; partial-routing-share framing
tightened). **Awaiting only the owner's message + recipient decision (DO-NOT-SEND).**
**Governing directive:** `docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md` (B1 = next major initiative;
G1–G3 framing; narrow milestone; lab-capability ask; honesty guardrails; DO-NOT-SEND).

**This document is consolidation + reframing of already-reviewed work — NOT new science and NOT new claims.** Every
quantitative figure traces to a committed, independently-reviewed source, cited inline. Nothing here invents a new
motif, number, model, or capability.

**Source artifacts consolidated (all committed, reviewed):**
- `experiments/EXP-CAUSAL2HOP/PROPOSAL_v4.md` — the cleared pre-registration (27 model-independent relay motifs;
  asymmetric twin-falsification frame; MVE ~8–10 animals × ~5–6 motifs).
- `experiments/EXP-CAUSAL2HOP/FINAL_REVIEW.md` — final pre-outreach independent review
  (**PREDICTIONS SURVIVE — WITH CORRECTIONS**; 3 honesty corrections applied).
- `experiments/EXP-CAUSAL2HOP/COLLABORATION_PACKAGE_DRAFT.md` — the collaboration package (4-condition assay; request).
- `experiments/EXP-WORM/B1_PERTURBATION_FEASIBILITY.md` + `experiments/EXP-WORM/B1_PERTURBATION_REVIEW.md`
  — the identifiability feasibility study (MODIFY; SOUND-WITH-CORRECTIONS, no BLOCKERs) — **simulation-only**.
- `experiments/EXP-CAUSAL2HOP/B1_INITIATIVE_REVIEW.md` + `docs/OBRI_OVERNIGHT_B1_DERISK_REPORT_2026-11-25.md`
  — the B1 de-risk + review that established the SCOPE limits of the identifiability argument.

---

## 0. One-paragraph summary

OBRI has built competing, independently-grounded computational models of the same real *C. elegans* signal-propagation
circuit that **no existing open measurement can distinguish**, because the open record (DANDI:001075) contains
single-neuron *stimulation* but **no silencing of the wired intermediate neuron**. We propose **one narrow, bounded,
pre-registered experiment** — within each animal, stimulate neuron A while optogenetically silencing the connectome-wired
intermediate B, and read neuron C — that would (G1) obtain the same-animal perturbation→response measurements our models
need, (G3) deliver an immediate held-out falsification test of a first-hop-only functional "twin" against the
connectome-propagation class, and (G2) begin — on the parallel-path motif subset — to test whether such targeted
measurements can constrain otherwise-ambiguous synaptic parameters (a hypothesis our simulations suggest is feasible,
**not** a demonstrated result). The ask is a **lab capability**, not a dataset: a group that can perform targeted
single-neuron optogenetic perturbation with cell-type-specific opsin expression + simultaneous whole-brain functional
calcium imaging + NeuroPAL-style identity in *C. elegans*. A successful result would provide the **first measured-perturbation
test of whether anatomical wiring carries A→B→C signal flow** (a model-independent existence test over 27 pre-registered
motifs); it would **not**, by itself, demonstrate whole-nervous-system reconstruction or recover all biological synaptic weights.

---

## 1. Why this, why now (the measurement gap)

On the stratum that matters most for reconstruction — **polysynaptic, two-or-more-hop responses** — OBRI's models make
qualitatively different predictions, yet every existing open measurement is consistent with all of them
(`COLLABORATION_PACKAGE_DRAFT.md §1`). The decisive gap is intervention type: the public atlas has single-neuron
stimulation but no intermediate-node silencing, so a measured A→C response **cannot be decomposed** into a direct/diffuse
effect versus propagation through the wired path A→B→C — exactly where the models differ. On the held-out ≥2-hop stratum
the models are statistically tied on the open data: EXP-SNSR-02 beyond-first-hop Δ_DEEP = +0.0095, CI [−0.0074, +0.0279]
(**includes 0**); the explicit-2-hop amplitude term β selected **0.0** (`COLLABORATION_PACKAGE_DRAFT.md §1`). Additional
compute is no longer the binding constraint; **the missing biological measurement is** (`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`,
"what this changes operationally").

Reaching this boundary is itself progress: a precise statement of the one measurement that would move anatomy→function
reconstruction forward.

---

## 2. The three goals (owner's framing)

This proposal is organized around the owner's three explicit goals. **One experiment (the milestone in §3) directly
delivers G1 and G3 and begins to test G2's hypothesis on a subset of its motifs.** The goals are three questions the
measurements answer, not three separate experiments.

### G1 — Obtain same-animal functional responses to controlled neural perturbations

**What we would measure.** In each animal, for each relay motif A→B→C, a **4-condition, within-animal, interleaved
assay** (`COLLABORATION_PACKAGE_DRAFT.md §4`; `PROPOSAL_v4.md §5`):

| Condition | Manipulation | Readout |
|---|---|---|
| 1 | stimulate A, B intact | A-evoked response at C → `R` (the measured baseline) |
| 2 | stimulate A, B silenced | A-evoked response at C → `ΔC` |
| 3 | silence B, no A-stim | tonic-drive subtraction (B's standing drive to C) |
| 4 | sham / no-opsin | light-artifact / off-target control |

- **Perturbation:** targeted **single-neuron optogenetic silencing** of the wired intermediate B, using a
  **K⁺-selective channelrhodopsin (WiChR / KCR)** rather than a Cl⁻-conducting opsin. Rationale (de-risk work):
  Cl⁻-opsin reversal can *depolarize* where E_Cl is depolarized (Mahn et al. 2016, PMID 26950004), a real risk in small
  graded neurons; K⁺-selective opsins hyperpolarize regardless of [Cl⁻] and are 2-photon-compatible (Vierock 2022;
  Ott et al. 2024, PMID 38658537 — KCR validated as a silencer in *C. elegans*, so far pan-neuronal/behavioral)
  (`COLLABORATION_PACKAGE_DRAFT.md §4`).
- **Readout:** **whole-brain / circuit functional calcium (GCaMP)** in the **same animal**, with **NeuroPAL** cell
  identity (`COLLABORATION_PACKAGE_DRAFT.md §4`; `PROPOSAL_v4.md §5`).
- **Controls** (each a named identifiability threat): non-intermediate control D (silence a degree-matched off-path
  neuron; expect `f_D≈0`); a gain/recurrence probe scoped to every Cook-reciprocal motif (bidirectional gap-junction
  channel a hyperpolarizing silencer can engage); acute-vs-sustained windows (homeostatic re-routing; acute primary);
  sham/no-opsin + NeuroPAL neighbour check (`PROPOSAL_v4.md §5`; `COLLABORATION_PACKAGE_DRAFT.md §4`).

This is the measurement OBRI's models need and that the open record lacks.

### G2 — Establish whether targeted measurements can constrain otherwise-ambiguous synaptic parameters

**This is a HYPOTHESIS the measurements would TEST — supported by simulation-only feasibility modeling, NOT a demonstrated
result.** State plainly:

- OBRI's forward-model simulations find the **targeted-perturbation endpoint is ~100–300× more weight-identifiable than
  the passive (observation-only) endpoint** (`B1_PERTURBATION_FEASIBILITY.md` headline + §summary). Concretely: at a
  realistic design (`N15×k8`), **10 of 27 motifs** cross identifiability SNR ≥ 1 at the perturbation endpoint vs **0 of 27**
  at the passive endpoint; the identifiability concentrates in the **partial-routing-share subset** — parallel-path
  (`n_inter ≥ 2`) motifs where the silencing effect is a graded-weight-dependent routing share bounded away from
  saturation (**not all `n_inter ≥ 2` qualify — ~⅓ also saturate**, `B1_PERTURBATION_REVIEW.md` Claim 2) — and is absent
  on sole-relay motifs where the effect saturates to `f≈1` and is weight-insensitive (`B1_PERTURBATION_FEASIBILITY.md §summary`).
- **Critical scoping (honesty guardrail, binding):** the "~100–300×" is **feasibility modeling on OBRI's own forward
  model — NOT recovery of biological weights.** Every `f` in that study is model-generated; the silencing arm is absent
  from the open data; the recommendation was **MODIFY**, flagged for and passed by independent adversarial review
  (SOUND-WITH-CORRECTIONS, no BLOCKERs) with the standing caveats: *simulation-only*; *partial, model-dependent
  identifiability*; and **sensitivity ≠ reconstruction** — measuring the endpoint *constrains*
  the weight field but does **not** demonstrate exact-weight recovery (`B1_PERTURBATION_FEASIBILITY.md §GO/MODIFY/NO-GO`;
  `B1_PERTURBATION_REVIEW.md` verdict).
- **Two further corrections the feasibility review required *before promotion into this proposal* (stated here, not buried):**
  (a) the honest **median identifiability SNR over all 27 motifs is ≈ 0.4** — i.e. *below* threshold; the favorable
  median ≈ 1.38 is taken over only the 19 motifs with a defined response (7 of the 8 excluded are low-SNR sole-relays).
  So most motifs are *not* individually identifiable; the signal is concentrated, not pervasive. (b) The G2 identifiability
  is **prior-spread-dependent**: the entire effect is the spread of a model output across an *imposed* lognormal weight
  prior and scales ≈ linearly with it — the verdict sits *at* threshold at σ≈1.0 and only clears it if the true biological
  weight uncertainty is ≥ ~1.6–2.7× fold. Both per `B1_PERTURBATION_REVIEW.md` (SOUND-WITH-CORRECTIONS). The honest **count**
  (10/27 vs 0/27) is sound and stays the lead; it is the *magnitude* framing that carries these caveats.
- **What the real experiment would contribute to G2:** the same 4-condition assay (G1), run on the **parallel-path
  (`n_inter ≥ 2`) subset in a within-individual design**, is the first biological data that could begin to test whether
  the perturbation endpoint actually constrains graded weights — turning a simulation-only feasibility claim into a
  measured one. It is scoped as a **component/secondary question**, not the first milestone, and not a claim of
  weight reconstruction.

### G3 — Test whether those measurements improve predictions of independent neural responses

**The held-out, independent-neural-response prediction test is an asymmetric twin-FALSIFICATION test** carried by
**27 pre-registered model-independent relay motifs** (`PROPOSAL_v4.md §2`; `relay_motifs_v4.json`):

- The **SNSR functional "twin"** (first-hop-only, dense g-imputed `W`, held-out-validated on EXP-SNSR-01) predicts that
  silencing a wired intermediate leaves C's A-evoked response essentially unchanged: **`f≈0`** (the load-bearing figure
  is **max `|f_twin|` = 0.024 over the 27 PRIMARY**; PRIMARY median +0.0002 — the +0.0006 reported elsewhere is the
  46-motif candidate-set median) (`PROPOSAL_v4.md §1`; `FINAL_REVIEW.md` Concern A; recomputed in `B1_SCIENTIFIC_VERIFICATION.md`).
- The **connectome-propagation class** predicts the wired intermediate carries the signal: **`|f|≈1`**, carried on the
  PRIMARY set by a **parameter-free structural degree/path-count null** (mean `|f_null|` = 0.828, min 0.507), corroborated
  by the parameter-free Sale & Richardson path operator [PREPRINT] (`corr(f_SR,f_null)` = 0.947 on the 46-motif CANDIDATE
  set; **0.73 over the 27 PRIMARY**, 0.991 over all motifs — the qualitative claim "S&R ≈ structural null, both `f≈1`, not
  mutually discriminable" holds at every grouping) (`PROPOSAL_v4.md §1–2`; `FINAL_REVIEW.md` table; `B1_SCIENTIFIC_VERIFICATION.md`).
- **Decision (held-out, pre-committed):** a large pooled silencing effect `|f|≈1` (CI excludes the off-path control
  `f_D` and is large) **FALSIFIES the first-hop-only twin** and supports connectome propagation; `f≈0` (CI includes
  `f_D`) is **consistent-with-but-cannot-confirm** the twin — an intentionally **asymmetric** test, not symmetric
  multi-model discrimination and not reconstruction (`PROPOSAL_v4.md §5`; `FINAL_REVIEW.md` verdict).

Because PRIMARY is both *selected* and *falsified* by the parameter-free structural null, the headline verdict does not
depend on either preprint model (`PROPOSAL_v4.md §5`, decision-rule-1). **Full-transparency disclosure (from the final
review):** two conservative, **remove-only** touches of the fitted LDS remain in the common eligibility filter — a
ratio-stability gate `|f_LDS|≤1.2` that only *excludes* motifs, and the LDS **anatomical** mask used to help define "B is
a wired relay"; neither supplies a large-effect prediction and neither can inflate the PRIMARY set
(`FINAL_REVIEW.md`, correction 1; `COLLABORATION_PACKAGE_DRAFT.md §2`).

---

## 3. The single measurable experimental MILESTONE (narrow)

**One concrete, bounded, falsifiable first experiment — explicitly NOT "fund the mind-uploading initiative"
(`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`, distinction 4).**

> **Minimum Viable Experiment (MVE):** the G1 4-condition within-animal silencing assay on **~8–10 animals × ~5–6
> pre-registered model-independent relay motifs**, drawn from the 27 PRIMARY set, preceded by the hard
> silencing-efficacy + sign pilot (§4).

**Pre-registered GO / BOUNDED-NEGATIVE decision rule** (frozen before any measurement; `PROPOSAL_v4.md §5`):
- **GO (twin falsified):** PRIMARY pooled `mean|f|` CI excludes the off-path control `f_D` **and** is large → the wired
  2-hop path carries causal signal; the first-hop-only twin is falsified; connectome-propagation class supported.
- **BOUNDED-NEGATIVE (fails to falsify):** PRIMARY `mean|f| ≈ 0` / CI includes `f_D` → consistent-with-the-twin — a
  class statement, **not** positive confirmation, carrying the compensation and individual-wiring caveats. This is an
  informative, publishable outcome (favours diffuse/direct/first-hop routing), not a failure.
- **Efficacy-contingent sample size (pre-registered; `B1_SCIENTIFIC_VERIFICATION.md` stress-test):** the binding variable
  is silencing efficacy η, not baseline N. G3 power stays ≥0.90 at the MVE under any *single* degradation (η=0.5, ΔF/F
  compression, or high animal variability), and drops below 0.8 only when η≲0.4 **and** f-variability is high at N8·M4.
  So the measured pilot efficacy escalates N: **η≥0.5 → MVE (8–10) stands · η∈[0.4,0.5) → N≈15 · η<0.4 → N≈20 or defer**
  until the silencing is improved. (Readout reliability, not sample size, is the rate-limiter — per the overnight de-risk.)

**Power:** all 27 PRIMARY motifs clear the measured power floor `|ΔF/F|≥0.05` (16 at ≥0.07); the pooled twin-vs-null
contrast (Δ`f`≈0.8) gives **>0.99 power at ~8–10 animals × 5–6 motifs** after the design effect — the MVE is comfortably
met, with **27 PRIMARY motifs ≫ the ~6 required** (`PROPOSAL_v4.md §5`, MVE verdict). No new motifs or animals are needed
to clear the MVE.

The milestone delivers **G1** (the same-animal perturbation measurements) and **G3** (the held-out twin-falsification
verdict) directly — and the `>0.99` power applies to **this G3 contrast.** On the **partial-routing-share** subset
(parallel-path `n_inter ≥ 2` motifs where `f` is bounded away from the saturating `f≈1` — roughly two-thirds of
`n_inter ≥ 2`, per `B1_PERTURBATION_REVIEW.md` Claim 2) it additionally yields the first biological data bearing on
**G2's** identifiability hypothesis — but note the simulation-only G2 feasibility point sits at ~N15–20 (at threshold),
so the ~8–10-animal MVE powers **G3, not G2**; a decisive G2 readout would need the deferred acquisition add-ons
(simulation-supported feasibility only; §2-G2).

---

## 4. The LAB CAPABILITY required (the heart of the ask)

Per the owner, **the ideal collaboration is a laboratory capability, not more recordings**
(`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`, distinction 3). We are asking for a lab **that can collect THESE
measurements**, not for anyone to share existing data.

**Required capability — all four, in the same *C. elegans* preparation:**
1. **Targeted single-neuron optogenetic perturbation** — silence one identified neuron (the wired intermediate B) with
   single-cell spatial precision (e.g. 2-photon targeting).
2. **Cell-type-specific opsin expression** — a K⁺-selective inhibitory opsin (WiChR / KCR) expressed in / driven to the
   targeted neuron.
3. **Simultaneous whole-brain / circuit functional calcium imaging** — read the downstream neuron C (and verify B's
   physical neighbours are unperturbed) in the same animal, concurrently with the perturbation.
4. **NeuroPAL-style cell identity** — unambiguous identification of A, B, C, and neighbours across animals.

**HARD PRE-CONDITION before any experiment (a gate, not an afterthought; `COLLABORATION_PACKAGE_DRAFT.md §4`;
`PROPOSAL_v4.md §5`):** a **silencing-efficacy + SIGN pilot.** Targeted single-neuron silencing + whole-brain readout in
*C. elegans* is **not demonstrated in the literature** — only single-neuron *stimulation* + whole-brain GCaMP has been
(Randi 2023); the silencing arm is a genuine **integration** of two separately-demonstrated capabilities. Before anything
else: **B's own GCaMP must drop** under the opsin light (efficacy), **and** an independent sign cross-check must confirm
the direction (the silencing could otherwise invert every `f`). The pilot's true risk is **engineering integration, not
unsolved biophysics** (`COLLABORATION_PACKAGE_DRAFT.md §4`).

**Recipient:** left as a **placeholder / selection criteria for the owner to decide.** A lab possessing the capability
lineage above is the selection criterion; the owner alone chooses and confirms any specific recipient, affiliation, and
whether contact is appropriate. **No named recipient and no send-text appear in this document.** (The method lineage and a
single owner-gated candidate flag live in `COLLABORATION_PACKAGE_DRAFT.md §6`, FLAG-ONLY, inclusion implying no
relationship or endorsement; the owner-gated draft message is `OUTREACH_DRAFT.md`, unsent.)

---

## 5. OBRI's ready computational contribution (built, reviewed, reproducible)

All of the following are already built, committed, and independently reviewed — ready to run the moment measurements
exist (`COLLABORATION_PACKAGE_DRAFT.md §3`; `PROPOSAL_v4.md §7`):

- **A pre-registered, leakage-safe falsifier-motif list** — the 27 model-independent PRIMARY motifs (null-carried
  `|f_null|>0.5`, measured-powered `|ΔF/F|≥0.05`, feedforward in **both** the LDS and Cook masks, twin-pinned
  `|f_twin|<0.1`), frozen before any new measurement and byte-reproducibly regenerated
  (`relay_motifs_gen_v4.py` → `relay_motifs_v4.json`).
- **A four-model prospective prediction framework with reproducible code** — the SNSR twin, the real fitted Creamer LDS
  (silencing operator validated **exactly** against the repo's own `calculate_stams`, max|diff|=0 — `FINAL_REVIEW.md`
  Concern B), the Sale & Richardson operator, and the parameter-free structural null — each giving a per-motif `f`.
- **Power / MDE analysis** — `>0.99` pooled power at ~8–10 animals × 5–6 motifs (`PROPOSAL_v4.md §5`).
- **The identifiability feasibility harness** — `validation/b1_perturbation/perturbation_identifiability.py`
  (simulation-only; MODIFY/reviewed) that defines the G2 scoping (`B1_PERTURBATION_FEASIBILITY.md`).
- **A sign-aware analysis pipeline ready to run on results the moment they exist** — the `mean|f|` endpoint with
  pre-committed excitatory-drop / disinhibition strata, the mixed-effects estimator, the controls, and the pre-registered
  decision rule, all committed.

Additional compute is no longer OBRI's primary constraint; the breakthrough depends on acquiring these measurements
(`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`).

---

## 6. What a successful result WOULD and would NOT establish (honest)

**It WOULD:**
- Deliver the **first measured-perturbation existence test of anatomical A→B→C signal flow** (model-independent, 27
  pre-registered motifs) — same-animal responses to a controlled single-neuron perturbation (G1).
- Provide a **held-out falsification** of the first-hop-only functional twin against the connectome-propagation class
  (G3): a GO verdict establishes that the wired polysynaptic path carries causal signal; a BOUNDED-NEGATIVE verdict is an
  informative class statement favouring diffuse/direct routing.
- Begin — on the parallel-path subset — to **test** whether targeted measurements can constrain otherwise-ambiguous
  synaptic parameters (G2), converting a simulation-only feasibility claim into a measured one.

**It would NOT, by itself (binding honesty guardrails):**
- Demonstrate **whole-nervous-system reconstruction** or whole-brain emulation.
- **Recover all biological synaptic weights.** The G2 identifiability figure (~100–300×) is **simulation-only feasibility
  modeling on OBRI's own forward model**, and **sensitivity ≠ reconstruction** (`B1_PERTURBATION_FEASIBILITY.md`;
  `B1_PERTURBATION_REVIEW.md`).
- **Finely discriminate within the propagation class** — the structural null, Sale & Richardson, and the real LDS are not
  separated by this experiment (`corr(f_SR,f_null)` = 0.947 candidate-set / 0.73 over PRIMARY — not mutually discriminable
  at any grouping); a positive licenses "the wired 2-hop path carries causal
  signal (twin falsified)," not "model X beats model Y" (`PROPOSAL_v4.md §6`; `FINAL_REVIEW.md`).
- **Positively confirm the twin** from an `f≈0` outcome (the asymmetry).

**Prediction ≠ reconstruction; necessity ≠ correlation; calcium ≠ spikes; identifiability ≠ reconstruction.**

---

## 7. Honesty guardrails checklist (binding; verified against sources)

- [x] **No whole-brain-emulation / reconstruction claim.** Stated explicitly (§6); the ask is a bounded falsification +
      measurement experiment (`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`, guardrail 6).
- [x] **No "measured weights will succeed" claim.** G2 is a hypothesis to test; the ~100–300× is simulation-only
      feasibility, not demonstrated recovery (§2-G2; `B1_PERTURBATION_FEASIBILITY.md` MODIFY).
- [x] **Identifiability ≠ reconstruction.** The feasibility study shows the endpoint *constrains* the weight field, not
      exact-weight recovery (§2-G2, §6; `B1_PERTURBATION_REVIEW.md`).
- [x] **Preprints flagged.** Creamer LDS and Sale & Richardson are bioRxiv preprints; their causal silencing readings are
      extrapolations beyond what the authors validated (§5, §G3; `PROPOSAL_v4.md §3`).
- [x] **Asymmetric twin-FALSIFICATION framing preserved.** `|f|≈1` falsifies; `f≈0` fails to falsify (never confirms) —
      not symmetric multi-model discrimination, not reconstruction (§2-G3, §3; `FINAL_REVIEW.md`).
- [x] **Silencing efficacy + sign is a HARD pre-condition.** Targeted single-neuron silencing + whole-brain readout is a
      not-yet-demonstrated integration; B's own GCaMP must drop and sign must be confirmed before any experiment (§4;
      `COLLABORATION_PACKAGE_DRAFT.md §4`).
- [x] **Exhaustion is SCOPED, not absolute.** We have exhausted the datasets identified under current requirements; we
      have not proven all useful public data are exhausted (`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`,
      distinction 1).
- [x] **DO-NOT-SEND.** No recipient, no send-text; owner decides contact (banner; §4).

---

## 8. Open mapping points for the Director to adjudicate

Flagged honestly where the existing material and the owner's 3-goal framing did not map one-to-one:

1. **G1 and G3 are two faces of ONE experiment, not two.** The milestone (§3) is the B1-A causal-2hop silencing assay;
   G1 is its measurements and G3 is the held-out prediction test performed on those measurements. The proposal treats
   them as one bounded experiment answering two of the goals. (Clean, but worth the Director confirming the single-experiment
   reading is intended.)
2. **G2 does not have its own cleared, pre-registered standalone experiment.** It rests on the B1-PERTURBATION-FEASIBILITY
   study, which is **MODIFY / simulation-only**, and which the B1 initiative review explicitly de-bundled from B1-A as an
   **orthogonal** question (existence-of-causal-propagation vs sufficiency-of-measured-parameters). I have therefore
   scoped G2 as a **hypothesis the same measurements begin to test on the parallel-path subset**, not as the first
   milestone and not as a cleared result. If the Director wants G2 elevated to a co-equal milestone, that needs the
   acquisition additions the de-risk report named (an intra-animal noise-ceiling anchor fix-(a) and a model-class-expansion
   arm fix-(b)) — out of scope for this deliberately narrow first proposal.
3. **The motif subset differs by goal.** G3's clean twin-falsification runs on the full 27 PRIMARY set (including
   sole-relay motifs where `f` saturates to ≈1); G2's identifiability lives specifically in the parallel-path
   (`n_inter ≥ 2`) subset where `f` is a graded routing share. The MVE (~5–6 motifs) serves G3 cleanly; to also serve G2
   the Director may wish the motif selection to over-sample `n_inter ≥ 2` motifs. Noted, not assumed.
4. **No new numbers were created.** The **count** (10/27 vs 0/27) is sound per the feasibility review and is carried as the
   lead; it is the *magnitude* ("~100–300×" / SNR) that carries the review's required caveats — the honest over-27 median
   SNR ≈ 0.4 (favorable 19-median ≈ 1.38) and the prior-spread dependence — now stated in §2-G2.

---

**Provenance / footprint.** Synthesis + reframing of committed, reviewed artifacts only. **No new computation, no new
data, no new fitting, no bulk download, no outreach, no draft message to any lab.** Independent review is required before
"collaboration-ready" is declared (`OBRI_DIRECTOR_DECISION_2026-11-25_B1_COLLABORATION.md`). **DO-NOT-SEND — owner-review-gated.**
</content>
</invoke>
