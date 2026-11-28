# D4 — Biological Reconstruction Requirements Matrix (PRD v1.0 · RI-6)

**Date:** 2026-11-22 · **Author:** OBRI Synthesis & Critical-Review agent ·
**Governing PRD:** `docs/OBRI_PRD_SCIENTIFIC_INTELLIGENCE_v1.0.md` (RI-6 Minimum-Sufficient-Biology → the Reconstruction Requirements Matrix).
**Status:** design/synthesis deliverable draft. **DO NOT COMMIT** (director commits). **No code, no experiments, no new data, no re-runs.**

**Inputs (every claim grounded in these; DOIs/PMIDs/result-files cited inline; nothing fabricated):**
`docs/ri/D5_RECONSTRUCTION_ARCHITECTURE.md` (6 layers + per-layer data-SUPPORTED/BLOCKED),
`docs/ri/D9_DIRECTOR_EXECUTIVE_REPORT.md` (data-limited conclusion + scorecard),
`docs/ri/CELEGANS_ATLAS.md`, `docs/ri/DATASET_REGISTRY.json`, `docs/ri/D3_PRIOR_ART_AUDIT.md`,
`experiments/EXP-SNSR/EXP-SNSR-01_RESULT.md` + `EXP-SNSR-02_RESULT.md`,
`docs/bio_reconstruction_gap/BIO_RECONSTRUCTION_GAP.md` (CAUSAL-TWIN negatives + H5 refutation),
`docs/MEASUREMENT_REQUIREMENTS.md` (EXP-NI02/03/04), and the reviewed OBRI memories
(CAUSAL-TWIN, BWSI/MEASREQ measurement-sufficiency, checkpoint, SNN benchmark).

---

## 0. What this document is — and the honesty rules it holds

This is the program's central scientific statement: **per biological mechanism, what is actually established vs
what is unknown for a *reconstruction* of a C. elegans nervous system**, grounded only in verified evidence
(OBRI's independently-reviewed results + primary literature). It is **not** a claim that the organism can be
reconstructed. Four boundaries are held in every row:

- **Prediction ≠ reconstruction.** A held-out response-prediction win (even the SNSR-01 positive) is evidence
  about *one layer under one measurement model*, not a reconstructed circuit.
- **Necessity ≠ correlation; ablation ≠ universal necessity.** Only perturb-and-measure (and, for redundant
  stores, *combinatorial* ablation) adjudicates necessity (BWSI-02). A "store-everything-that-changed" detector
  is fooled by a maximally-correlated non-causal decoy (BWSI-02, maps onto Davidson Ca≠ACh).
- **A negative under one model/dataset ≠ the mechanism is unimportant.** CELEGANS02's expression-predicted
  extrasynaptic edges collapsing to w=0 in a *linear* twin is a verdict on *that model+that inferred structure*,
  not on extrasynaptic signaling (whose *measured* importance is independently established). Likewise the SNN
  benchmark's B1/B2 engineering-utility negatives are about *fixed-param mechanisms in a trained SHD net*, not
  about those mechanisms' biological role.
- **Preserve `[MEASURED]` vs `[IN-SILICO]` vs `[INFERRED]`.** A fitted value that reproduces a measurement is
  not measured; an edge inferred from co-expression is not a measured edge; an in-silico sufficiency result for a
  *modelled* circuit is not a statement about where real memories live.

**Status taxonomy (one headline status per mechanism; sub-statuses noted in-cell):**

| Status | Meaning (strict) |
|---|---|
| **SUPPORTED** | An open measurement meaningfully constrains the mechanism at the stated level (structure/identity/demonstration). Does **not** imply sufficiency for function. |
| **NECESSARY-under-test** | Causal necessity established by a *specific* perturb-and-measure test (name the test + whether in-silico or biological). |
| **SUFFICIENT-under-test** | Sufficiency established by a *specific* held-out test (name it). |
| **UNKNOWN** | Status unresolved **for lack of measurement** (data-blocked), *not* for lack of a model. Name the blocking measurement. |
| **UNSUPPORTED** | A *specific* instantiation was tested and failed — scoped to that model+dataset, never generalized to "mechanism unimportant." |

---

## 1. The matrix (rows = PRD §2 Objective-C mechanism list; 15 mechanisms → 6 D5 layers)

> **Reading key for the "Necessity vs Sufficiency" column:** "established" = a specific named test; "suggested" =
> ablation/association only (weaker, per the ablation≠necessity rule); "falsified" = a sufficiency claim was tested
> and failed. `[MEASURED-open]`/`[INFERRED]`/`[DATA-BLOCKED]`/`[IN-SILICO]`/`[cross-species]` tag the evidence.

| # | Mechanism (layer) | Evidence status | Tested in OBRI? (verdict) | Necessity vs Sufficiency (honest) | Blocking measurement (open / owner-gated) | **Headline** |
|---|---|---|---|---|---|---|
| 1 | **Anatomical connectivity** (chemical + gap adjacency) · L1 | `[MEASURED-open]` reference (Cook 2019, 10.1038/s41586-019-1352-7; wormwiring.org xlsx locally-verified). Individual-specific anatomy `[DATA-BLOCKED]` | CELEGANS01 (linear twin, NEGATIVE); **CELEGANS03-H5** (richer MLP, NEGATIVE — H5 "models-too-simple" **REFUTED**, gap is real); SNSR-01 (first-hop POSITIVE +0.0225); SNSR-02 (no beyond-first-hop) | **Sufficiency FALSIFIED**: anatomy alone under-predicts function (Randi 2023; Yan 2017 10.1038/nature24056; 3 CAUSAL-TWIN negatives). First-hop structure→function necessity *suggested* (SNSR-01), but wiring-specific contribution only ~0.01 over a degree-null | Same-animal EM co-registered to that animal's functional recording (**owner-gated**; no open dataset pairs them) | **SUPPORTED** (reference-measured) / sufficiency-UNSUPPORTED |
| 2 | **Chemical synapse properties** (functional weight) · L3a | Contacts `[MEASURED-open]`; **functional weight `[DATA-BLOCKED]` for worm**; `[MEASURED, cross-species]` Allen SynPhys (Campagnola 2022, 10.1126/science.abj5861), Dürst (Zenodo 6997651) | SYNPHYS01 (measured function > type/anatomy proxies for *rank* not magnitude; conn-prob AUC 0.709, >92% of log\|psp\| variance residual); SYNSNN01–05 (measured physiology → modest rank-only; **n×Pr degeneracy wall**) | Measured functional weight carries *part* of the missing info (SYNPHYS01 — necessity-*consistent*, not proof). **EM contact ≠ functional weight** (BWSI-05). Not sufficient. | Measured per-connection functional weight (release × receptor), co-registered to the functional atlas (**owner-gated**) | **UNKNOWN** (functional weight) |
| 3 | **Electrical gap junctions** · L1/L2 | Structure `[MEASURED-open]` (Cook 2019 gap-junction adjacency); **conductance values `[DATA-BLOCKED]`** | Folded into CELEGANS03-H5 (gap junctions in the MLP added nothing over target-responsiveness); not isolated as a mechanism | Not isolated → necessity *untested*; conductances unmeasured. Shuffle-invariant structural features dominate the SNSR null | Cell-pair-resolved gap-junction conductances (invasive dual-patch; **not open**) | **UNKNOWN** (conductance) |
| 4 | **Graded membrane potentials** · L2 | Graded (non-spiking) nature qualitatively `[MEASURED]`/established (genetics, sparse ephys); **cell-specific dynamics `[DATA-BLOCKED]`** (open functional data is calcium, not voltage) | Not directly tested in worm. c302 params are `[INFERRED]` (hand-tuned, D5 L2). L6 hard-rule: Vm ≠ fluorescence | Graded representation is a biological *requirement* (necessity *qualitative*, not a held-out test). c302 is a demonstration engine, not a validated predictor | Cell-type-resolved membrane-voltage recordings / voltage imaging in identified neurons (invasive; **not open**) | **UNKNOWN** (cell-specific) |
| 5 | **Action potentials** (regenerative events) · L2 | `[INFERRED]`/partial — present in a *minority* (AWA, RMD, AVL, DVB) per targeted ephys (sparse literature). **Not resolvable in open whole-brain calcium** (~1.7 s volume rate) | Not tested in worm. SNN spiking work is **engineering, not worm-faithful** (D9 §5) | Spiking admitted per-neuron only where biologically supported, never global. Functional role for worm prediction *unknown* | Voltage/spike recording (not calcium) in identified neurons (**not open**) | **UNKNOWN** |
| 6 | **Ion-channel conductances** · L2 | Channel *families* `[MEASURED]` qualitatively (WormBase/genetics); **quantitative per-cell conductances `[DATA-BLOCKED]`** | **EXP-NI02/03/04** (`[IN-SILICO]`): a hidden slow-Na inactivation state is CC-**unidentifiable** (d′≈2) but VC-resolvable (d′≈199, ≈68–190× contrast); τ_Ca trades off with g_SK, recoverable **non-destructively by Ca imaging** | **Measurement-type-specific identifiability**: do not collapse an unidentified conductance to one fitted value — carry the observationally-equivalent set (preserve-uncertainty rule) | Cell-type-resolved **voltage-clamp** where a hidden state demands it (NI03); **no non-destructive analog** for membrane-electrical hidden states (NI02); **not open** | **UNKNOWN** (quantitative) |
| 7 | **Receptor identities** · L3 | `[MEASURED-open]` — CeNGEN expression (Taylor 2021, 10.1016/j.cell.2021.06.023) + biochemically-grounded ligand↔receptor pairings (Ripoll-Sánchez 2023). The *vocabulary* is measured | Used as L3b structure; CELEGANS02 added expression-predicted edges (failed, scoped) | Receptor identity is the measured signaling vocabulary (SUPPORTED). **Expression ≠ functional weight** (BWSI); functional consequence not sufficient | Per-connection receptor *number/conductance* co-registered to function (SDS-FRL gives number but structural; functional unmeasured; **not open**) | **SUPPORTED** (vocabulary) |
| 8 | **Neurotransmitter dynamics** (release) · L3a | NT *identity* `[MEASURED-open]` (CeNGEN + classical maps); **release dynamics/statistics `[DATA-BLOCKED]`** | SYNSNN02/04, BWSI-03/08: the **presynaptic RELEASE factor** is the single critical gap; SYNSNN04 — adaptive fidelity needs release *statistics* beyond mean+STP *if* plasticity reads release variance | NT identity SUPPORTED; release dynamics are **the single highest-value missing quantity** (BWSI-08). Not sufficient from identity alone | Presynaptic release statistics (quantal n, Pr, trial-to-trial variance) per connection (**owner-gated**; `MMCOMBO01` STEP0: optical+electrical+STP+Ca on one synapse does not exist in open data) | **UNKNOWN** (release dynamics) |
| 9 | **Neuropeptide / extrasynaptic signaling** · L3b | Vocabulary `[MEASURED-open]` (ligand–receptor biochem + CeNGEN); **neuron-to-neuron edges `[INFERRED]`** (draft, Ripoll-Sánchez 2023, 10.1016/j.neuron.2023.09.043); **edge weights/dynamics `[DATA-BLOCKED]`**. Measured anchor: Randi 2023 ≥53 candidate purely-extrasynaptic pairs via unc-31 | **CELEGANS02** = reviewed **NEGATIVE**: expression-predicted extrasynaptic edges added to the *linear* twin fitted to **exactly w=0** (RETIRED). Scoped: negative for that model+inferred structure, **not** evidence extrasynaptic is unimportant | **Importance SUPPORTED** by measured evidence (dense wireless layer; unc-31 pairs); **inferred-edge + linear instantiation UNSUPPORTED**; *measured* edges UNKNOWN. The gap between the two is the research target | **MEASURED** extrasynaptic connection strengths (not expression-predicted), co-registered to the functional atlas — **the #1 missing measurement** (D5 §6, D9 §7); **owner-gated**, no open dataset | **UNKNOWN** (measured edges) + UNSUPPORTED (inferred-linear) |
| 10 | **Neuromodulatory state** · L3b/L4 | `[DATA-BLOCKED]` per-synapse for worm. Cross-species state sensors exist `[cross-species]` (GRAB-DA/dLight, DANDI 000351/001552/001084/001038/000971 — STATE, not per-synapse weight) | Not isolated in worm. DANDI:001075 is immobilized with **no arousal/state covariates** (a primary limit) | H2 (neuromodulatory state) is an unresolved competing explanation for the anatomy-function gap; **not tested causally** | Neuromodulator-state imaging (GRAB-type) simultaneous with the worm functional atlas (sensors open cross-species; worm co-registration **not open**) | **UNKNOWN** |
| 11 | **Short-term plasticity (STP)** · L2/L4 | `[MEASURED, cross-species]` (Allen SynPhys STP; Dürst); **worm `[DATA-BLOCKED]`** | **SNN benchmark B2** (TM STP) = reviewed **ENGINEERING-UTILITY NEGATIVE** (−0.089 on SHD, fixed-param) — *separate scorecard, not worm fidelity*. SYNPHYS01: measured STP adds **rank** info beyond proxies (Spearman 0.32→0.57) | Measured STP is rank-informative (SYNPHYS01 — necessity-*consistent* for function). **Engineering-utility negative ≠ biologically unimportant** (fixed-param in a trained net; scoped) | Worm per-connection STP (paired recordings; **not open**) | **UNKNOWN** (worm) / cross-species SUPPORTED |
| 12 | **Long-term plasticity (LTP/LTD)** · L4 | **`[DATA-BLOCKED]` for worm** — no open longitudinal before→after-learning functional recording. 001075 immobilized/no learning; 000776 observational, minutes-scale | `[IN-SILICO]`: BWSI-01/02/03 (memory lives in **silent-persistent synaptic weight**; ablating learned g abolishes behavior, restore recovers — **causal**); CHKPT01–05; SYNSNN04 (hidden params diverge after learning if plasticity reads release variance). SNN **B3** (Hebbian) under review | **NECESSARY-under-test (IN-SILICO only)**: memory = persistent weight, shown causally in a *modelled* circuit (BWSI-02). **For the worm: UNKNOWN** (no data). Question A (where real memories live) stays data-blocked | Same-animal, same-synapse **before→after conditioning** functional weights (worm analogue of the fly-plasticity wall; BWSI-06's absent alive→preserved validation); **owner-gated** | **UNKNOWN** (worm) / in-silico NECESSARY |
| 13 | **Homeostatic regulation** · L4 | **`[DATA-BLOCKED]` for worm**; mechanism known from literature | SNN **B4** (homeostasis) planned/under review `[IN-SILICO engineering]`; SYNSNN05 — divergence *survives* config-blind multiplicative homeostasis (homeostasis does not erase the hidden-param channel) | Not established for worm. Engineering-utility pending; in-silico role is a non-erasure control, not a necessity test | Longitudinal activity-set-point / regulation recordings in identified worm neurons (**not open**) | **UNKNOWN** |
| 14 | **Developmental / metabolic state** · L1/L4 | Developmental anatomy variation `[MEASURED-open]` (Witvliet 2021, 10.1038/s41586-021-03778-8, 8 isogenic connectomes across development); **metabolic/energetic state `[DATA-BLOCKED]`** | Not isolated; Witvliet informs the L1 across-individual variability band (encode wiring as a per-edge CI) | Developmental variability is measured (SUPPORTED, as an uncertainty band). Metabolic state untested | Metabolic/energetic state co-registered to function (**not open**) | **SUPPORTED** (developmental) / metabolic UNKNOWN |
| 15 | **Body dynamics + sensory feedback** · L5 | Mechanistic demonstration **SUPPORTED** (BAAIWorm, Zhao 2024, 10.1038/s43588-024-00738-w; Sibernetic — reproduce lifelike locomotion). DANDI:000776 freely-moving neural+behavior `[downloadable]` partially constrains | Not an OBRI experiment (reuse / build-nothing). **Flavell D#4** behavior-prediction = **UNDERPOWERED NO-GO** (geometry confound, N=38) | Body+sensory loop demonstrates lifelike behavior (sufficiency for *demonstration*, not per-animal prediction). Not a held-out predictor | Simultaneous whole-brain + high-res posture in the *same* freely-moving animal at scale (partially open in 000776, but observational/minutes-scale/underpowered) | **SUPPORTED** (demonstration) / predictive UNKNOWN |

---

## 2. Status counts (headline per mechanism)

| Headline status | Count | Mechanisms |
|---|---:|---|
| **SUPPORTED** (measured at some level; **not** sufficiency) | **4** | #1 anatomy (reference), #7 receptor identities (vocabulary), #14 developmental anatomy, #15 body/sensory (demonstration) |
| **UNKNOWN** (data-blocked, **not** model-blocked) | **11** | #2, #3, #4, #5, #6, #8, #9, #10, #11, #12, #13 |
| **SUFFICIENT-under-test** | **0** | — (the only sufficiency claim available, anatomy→function #1, was **FALSIFIED**) |
| **NECESSARY-under-test (for the worm, biological)** | **0** | — (#12 is NECESSARY *in-silico* only; #2/#11 are necessity-*consistent* cross-species; none is a biological worm necessity test) |
| **UNSUPPORTED** (scoped instantiation failed) | **1 sub-finding** | #9 inferred-edge + linear augmentation (CELEGANS02 RETIRE) — scoped, not "mechanism unimportant" |

**The honest bottom line in one sentence:** of 15 reconstruction-required mechanisms, **4 are measured only at the
structural / identity / demonstration level, 11 are UNKNOWN — and every one of the 11 is blocked by a missing
*measurement*, not a missing model** — and **zero** mechanisms are established SUFFICIENT for function (the one
sufficiency claim that could be tested, anatomy→function, was falsified). This is the per-mechanism expression of
D9's "the mission is data-limited, not model-limited."

**Why "measurement, not model" is an evidence claim, not an excuse:** it is *earned* by **CELEGANS03-H5**, which
refuted the "models-too-simple" hypothesis (H5) directly — a regularized nonlinear MLP with multi-hop + gap
junctions, capacity-swept, reproduced CELEGANS01 bit-for-bit and still lost to stimulus-only (connectome adds
nothing, V2 Δ=−0.010 CI incl 0), with the richer model *worse*. **SNSR-02** independently confirmed a richer kernel
class does not extend the advantage beyond first-hop (explicit-2-hop β selected 0.0). A richer model cannot extract
intervention information that is **absent from the static wiring** — so the UNKNOWNs are genuine measurement gaps.

---

## 3. Synthesis — top measurement-blocked mechanisms by unblock-leverage

Ranking the UNKNOWN rows by **how many downstream rows one measurement would unblock** (not by novelty). Each is
UNKNOWN *purely for lack of measurement*, confirmed by the H5 refutation.

### #1 — Co-registered **MEASURED synaptic + extrasynaptic connection strengths** (release × receptor), in/cross-registered to a Randi-style stim→whole-brain-response assay
- **Directly unblocks:** #2 chemical synapse weight, #8 neurotransmitter/release dynamics, #9 neuropeptide edge weights, #7 receptor functional consequence. **De-risks:** #1 anatomy (supplies the measured structure→function target that the inferred map lacks) and #6 ion-channel conductance (a measured functional-weight target). → **4 rows directly + 2 de-risked.**
- **Why highest leverage:** it is the *convergent* bottleneck named by three independent OBRI lines — the CAUSAL-TWIN negatives (anatomy + *inferred* extrasynaptic structure can't predict interventions), the BWSI/MMCOMBO release-factor gap (EM contact ≠ weight; expression ≠ weight; the presynaptic release factor is the one unrecovered channel), and the inferred-wireless-edge failure (CELEGANS02). It is the only measurement that attacks the **primary mission's binding uncertainty** (anatomy under-predicts function) rather than internal-machinery identifiability. **Owner-gated; no open dataset.**

### #2 — Cell-type-resolved **membrane-voltage / conductance recordings** (voltage, not calcium) in identified neurons
- **Unblocks the entire L2 block:** #4 graded membrane potentials, #5 action potentials, #6 ion-channel conductances, #3 gap-junction conductances. → **4 rows.** Also calibrates **L6** (the Vm→Ca→fluorescence forward model) so that the dominant open modality (calcium at 1.7 s) can be interpreted at all — without it the calcium→voltage inverse is ill-posed.
- **Scope honesty:** this unblocks *internal biophysical identifiability*, and NI02/03 show it is **measurement-type-specific** (voltage-clamp where a hidden state demands it; no non-destructive analog for membrane-electrical hidden states). High row-count, but one step removed from the primary "does structure predict function" question. **Owner-gated / invasive; not open.**

### #3 — Same-animal, same-synapse **before→after-conditioning functional weights** (longitudinal plasticity)
- **Unblocks the L4 adaptive block:** #12 long-term plasticity, #13 homeostatic regulation; partially #10 neuromodulatory state and #14 metabolic state. → **2 rows directly + 2 partial.**
- **Why it ranks third despite being the whole mission's ultimate target:** it is the deepest biological ask (longitudinal + perturbational + same-synapse), currently has **no open worm dataset of any kind** (001075 has no learning covariates; 000776 is observational/minutes-scale), and the in-silico necessity (BWSI: memory lives in persistent weight) is already specified — so the marginal row-unblock per unit of (enormous) acquisition cost is lower than #1. **Owner-gated.**

---

## 4. Does the evidence confirm D9's "#1 single highest-value missing measurement"?

**D9/D5 #1 = co-registered MEASURED synaptic *and* extrasynaptic/neuropeptidergic (release × receptor) connection
strengths, in the same preparation, cross-registered to a Randi-style stim→whole-brain-response assay.**

**CONFIRMED by this matrix — with one honest refinement.**

- **Confirmed on leverage:** §3 independently re-derives the same measurement as rank #1 by downstream-unblock count
  *and* by mission-leverage. It is the unique measurement that unblocks the mechanisms (#2, #7, #8, #9) most
  plausibly responsible for "anatomy under-predicts function," and it is the one the three convergent OBRI lines all
  point to (CAUSAL-TWIN negatives + H5 refutation; BWSI/MMCOMBO release-factor; CELEGANS02 inferred-edge failure).
- **Confirmed on necessity-logic:** the matrix shows no mechanism is SUFFICIENT and the only falsified sufficiency
  claim is anatomy→function — so the binding question is "what measured functional quantity closes the gap," which
  is exactly what #1 supplies. The H5 refutation rules out "a better model closes it."
- **Honest refinement (a mild challenge, not an overturn):** on *raw row-count* alone, measurement #2 (voltage/
  conductance recordings, §3) unblocks a comparable number of rows (4) and is a hard prerequisite for interpreting
  the one modality open data actually gives us (calcium, via L6). A strict "rows-unblocked" accountant could call it
  a near-tie. D9's #1 wins decisively only once you weight by **proximity to the primary mission's binding
  uncertainty** (the anatomy-function gap) rather than by internal-identifiability breadth. The ranking therefore
  **holds**, but its justification should be stated as *mission-leverage-weighted*, not *raw-row-count* — otherwise
  the L2 voltage measurement is an equally defensible "highest-value" pick for a program whose goal was faithful
  internal biophysics rather than causal-response prediction. Both are owner-gated; neither is resolvable
  autonomously on open data.

---

## 5. Provenance / honesty footer

Synthesis/design only. **No code written, no experiment run, no data downloaded, no git commit (director commits).**
All DOIs/PMIDs/DANDI-ids/result-files are carried from the verified inputs listed in the header and are **not
re-verified from primary source in this pass**; flags from those inputs are preserved (Creamer LDS = **preprint**,
bioRxiv 10.1101/2024.09.22.614271 / PMID 41040343, **not peer-reviewed**; exact peptide–GPCR pair count **not
re-verified**; WormBase release id **WebFetch-blocked**; in-silico BWSI/CHKPT/SYNSNN/NI results are **sufficiency
for *modelled* circuits**, not statements about where real memories live; SNN B1/B2 are **engineering-utility**
results on a separate scorecard, never evidence about biological importance). Every UNKNOWN names its blocking
measurement and whether it is open or owner-gated. **Most mechanisms are not reconstructable from available open
data today; prediction is not reconstruction; necessity is not correlation.**
