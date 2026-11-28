# EXP-INDIV-FUNC · DESIGN (pre-registration draft, Track D) — does individual neural FUNCTION carry individual-specific information, after killing BOTH the batch and the expression-scale confounds?

**Status:** DESIGN ONLY (no run). CPU-only, no heavy compute. One bounded, falsifiable experiment.
**Lineage:** repairs the two confounds that sank the 30-day fly prototype —
- R2 **BATCH confound** (`EXP-FLYIND30/R2_HELDOUT_RESULT.md`): the individual-specificity increment was underpowered because same-imaging-date flies share structure (35 dates, median 3 flies/date, MDE≈0.10); the result-review's forward ask was *pre-register the single-swap within-batch null and power to MDE ≤ 0.05*.
- BIOREC **EXPRESSION-SCALE confound** (`EXP-BIOREC-DESIGN/EXPRESSION_CONTROL.md`): the batch-robust held-out-odor "fingerprint" was 84.5% (PN)/92.1% (ORN) a per-(fly,glomerulus) GCaMP/segmentation **amplitude scale** (ROI-size alone 76.8%), and genuinely-neural odor-**pattern** individuality was ≈0.
- Gap context (`docs/bio_reconstruction_gap/BIO_RECONSTRUCTION_GAP.md` §4–§6): "individual functional-checkpoint persistence across days (Allen Visual Behavior 2P + Marks & Goard CC0)" is the named highest-value next biological experiment; eligibility axis from `EXP-FLYIND30/R1_ELIGIBILITY_REPORT.md`.

---

## 1. The specific question
> Within a single individual, does a recorded unit's **stimulus-response relational FUNCTION** carry a **unit-specific**, **stimulus-generalizing** signature that (a) persists across acquisition days, (b) survives removal of per-unit response amplitude, and (c) is adequately distinguishable from **same-day-recorded neighbor units** — i.e. is there individual-specific neural *function* that is NOT an acquisition-day/batch effect and NOT a per-unit measurement/expression scale?

Unit of "individuality" = **the tracked recorded unit (a chronically-matched neuron) inside one animal.** This is the resolution-appropriate, adequately-powered form of the owner's individual question: a neuron is "an individual" whose functional identity we can re-measure on a held-out day against **same-day** competitors — the only structure in open data that makes the within-batch, amplitude-free test *powered*. Between-**animal** individuality is pre-registered as a SECONDARY/data-gated extension (§8), not the primary claim.

Rationale for pushing individuality to the unit level: the fly prototype tried animal-level individuality and hit a hard power wall (3 individuals per batch). Chronic 2P gives **hundreds of tracked units per animal per session** → the within-batch (same-day) individual-specificity contrast the R2 review demanded becomes powered by 2 orders of magnitude, while keeping both confounds structurally defeatable.

---

## 2. Dataset + eligibility
**Primary candidate (Track A manifest `data-manifests/allen_observatory.yaml`): Allen Institute Visual Behavior 2P (`visual-behavior-ophys`, AWS Open Data `s3://allen-brain-observatory/`, CC-BY-4.0).** Why it qualifies:
- **Same cells across days** via stable `cell_specimen_id` across 3–11 daily sessions — gives the per-unit test–retest needed for a *persistent* functional identity (gap-doc §4: "the only open set pairing same-cells-across-days with a learned behavior"; anon S3 verified HTTP 200).
- **Shared standardized stimulus set** (natural-scene images; change-detection task) presented to every animal/session → a common stimulus basis across units, animals and days, which is required to compare functional geometry and to build a **held-out-stimulus** split.
- **Expression proxies are directly available per unit** (`roi_mask` area; mean baseline/`dff` offset) → the EXPRESSION_CONTROL covariate (ROI size, baseline-F) is extractable in this exact modality.
- **Multiple animals imaged per calendar day** across a production cohort → supplies the *within-day* distractor pool for the single-swap null.

**Immediately-scriptable fallback (gap-doc §4): Marks & Goard 2021** (Nat Commun `10.1038/s41467-021-25436-3`; Dryad `10.25349/D9M606`, **CC0, ~14.5 GB**) — same V1 cells over **5–7 weeks** under passive visual stimuli. Use if Allen within-day animal multiplicity (eligibility gate E2 below) is not met; it supplies the same-cell-across-days and held-out-stimulus structure, at the cost of the behavioral/task context.

**Two eligibility gates Track A must sign off before a run (this is where the design is DATA-GATED):**
- **E1 — shared stimulus basis with ≥ ~40 distinct stimulus conditions** per session (to split train/held-out stimuli and estimate a stable per-unit relational signature). Verify from the stimulus table.
- **E2 — within-day animal multiplicity ≥ 3** (≥3 animals sharing ≥1 calendar day) **OR** an explicit day↔unit separation (same unit on ≥2 days with ≥1 overlapping day across animals) sufficient to populate the single-swap null. This is the one fact that decides runnable-now vs data-gated; Track A to confirm from `ophys_session_table` acquisition dates.

Eligibility NOT in doubt (already established upstream): real biological observation, open license, per-unit expression proxies, held-out-stimulus feasibility. A **method pilot is runnable now** with zero new data on the already-on-disk de Bivort odor set (`EXP-FLYIND30`, md5-verified on `.22`): its L/R-hemisphere × run1/run2 repeats give a 2-point per-fly test–retest to smoke-test the amplitude-normalization + RDM + single-swap-null pipeline before the Allen download.

---

## 3. The exact split + BOTH confound controls

### 3a. Signal construction (kills the EXPRESSION/measurement-scale confound)
For each (unit, session) build a **relational functional signature**, never a raw amplitude:
1. Per-unit, per-session **z-score across stimuli** (subtract that unit's across-stimulus mean, divide by its across-stimulus SD). This removes any per-(unit,session) **multiplicative + additive amplitude scale** — the exact object EXPRESSION_CONTROL showed was the fly "fingerprint."
2. From the z-scored responses on the **TRAIN stimulus subset** only, compute the unit's signature as its **stimulus-tuning vector** (and, at the population level, the **representational dissimilarity matrix (RDM)** across stimuli — a correlation-distance object that is invariant to per-unit scale by construction).
3. **Held-out-stimulus generalization is the load-bearing move:** the signature is *fit* on train stimuli and *scored* on a disjoint **held-out stimulus** set. A per-unit multiplicative/additive amplitude scale **cannot** generate held-out-stimulus relational structure — so any surviving held-out-stimulus match is functional, not expression. (Directly answers BIOREC: test the pattern after removing amplitude, in a regime where scale cannot transfer.)

**Pre-registered expression-proxy covariate the neural effect MUST beat:** an identical pipeline run on a **proxy signature** built only from `roi_mask` area + baseline-F (mean pre-event dF/F offset) per unit (the EXPRESSION_CONTROL variables). The neural held-out-stimulus match must exceed the proxy match with CI separation; otherwise the "function" is measurement idiosyncrasy and the result is NEGATIVE.

### 3b. Identity split (kills the BATCH/acquisition-day confound)
Primary contrast = **held-out-day unit re-identification against a SAME-DAY panel**:
- Fit each unit's signature on its **day-A** session(s), train stimuli.
- On a **held-out day B**, score the match between unit u's day-A signature and the **held-out-stimulus** day-B signatures of a candidate panel.
- **Pre-registered single-swap within-batch null (R2 review's explicit recommendation):** the candidate panel on day B is composed of **units recorded on day B** (the same acquisition batch as the target) — the matched true unit vs. **same-day neighbor units**. Because every candidate shares day B, the discriminant **cannot** exploit "which day / which batch": acquisition-day structure is held constant across matched and null. Individual identity is thereby structurally separable from acquisition day. This is the single-swap (one true vs one swapped same-batch competitor) null, pre-registered, replacing the R2 *averaged* within-date null that biased the contrast.
- **Animal-nested:** matched and distractor units drawn within the **same animal** for the primary (isolates unit-functional identity from animal identity); the cross-animal variant is the §8 secondary.

Power: replication unit = one (unit, held-out-day) identification trial; hundreds of tracked units × multiple held-out days per animal × multiple animals → the within-batch contrast is powered far past the R2 MDE≈0.10 wall. Pre-register the realized N after E1/E2 so MDE ≤ 0.05 on the primary margin (§4); if the verified N cannot reach MDE ≤ 0.05, the experiment is declared under-powered and NOT run (no repeat of the R2 near-miss).

---

## 4. Pre-registered primary metric, minimum effect, uncertainty
- **Primary metric:** held-out-day, held-out-stimulus, same-day-panel **re-identification margin** Δ = (neural-signature identification score) − (max of [chance, expression-proxy-signature identification score]), where identification score = balanced rank-accuracy (equivalently AUC of matched-vs-same-day-mismatched signature similarity). Reporting rank/AUC, not R², per MMCOMBO01's "report coverage/rank not R²" discipline.
- **GO rule (ALL required):** (i) neural identification CI excludes chance; (ii) **Δ CI excludes 0** (neural beats the **same-day single-swap** null AND the **expression-proxy** covariate) — the decisive individuality+function test; (iii) held-out-**stimulus** generalization CI excludes 0 (not just held-out trials of trained stimuli) — the anti-expression-scale clincher.
- **Minimum effect:** pre-registered **MDE ≤ 0.05** on Δ (the R2 forward ask). Minimum reportable positive Δ ≥ 0.05 with CI excluding 0.
- **Uncertainty:** **cluster bootstrap with the animal (and, nested, the held-out-day) as the resampling unit** — never the unit/trial — so CIs respect the batch structure, mirroring R2's date-cluster bootstrap. 10k resamples, two-sided.

---

## 5. The falsifier
**The experiment is NEGATIVE (individual-specific neural FUNCTION NOT demonstrated) if the held-out-stimulus neural identification margin Δ over the same-day single-swap null does NOT exceed the expression-proxy covariate with CI excluding 0 (rule ii/iii fails).** Concretely, a null outcome is: amplitude-normalized held-out-stimulus signatures re-identify units no better than (a) chance within the same-day panel, or (b) the ROI-size/baseline-F proxy signature — i.e. the surviving individual signal is measurement scale or shared stimulus-driven structure, not unit-specific function. This is a pre-committed, reachable negative (it is the *expected* outcome if EXPRESSION_CONTROL's fly result generalizes), and it is reported as the finding, not engineered around.

---

## 6. Compute envelope
CPU-only, ≤2 threads, deterministic seed. Allen: download a **subset** of `visual-behavior-ophys` sessions (a few cohorts with E2-satisfying same-day structure; tens of GB, ROI/dF/F tables only, not raw movies) or Marks & Goard Dryad (~14.5 GB CC0). All compute is per-unit z-scoring, tuning-vector/RDM construction, nearest-signature identification, and a 10k animal-cluster bootstrap — seconds-to-minutes on CPU. **No GPU, no training of large models, no heavy compute.** Data stays in gitignored `.research_data/` (never committed), per project policy.

---

## 7. Honest claim boundary
- This tests **individual-specific neural FUNCTION** — whether a unit's stimulus-response relational structure is a stable, stimulus-generalizing, amplitude-independent, batch-separated signature. It does **NOT** recover neural state, synaptic weights, or circuit parameters: **function identity ≠ neural reconstruction.**
- No behavioral prediction is attempted or claimed here; **behavioral prediction ≠ neural reconstruction**, and this experiment sits on the function axis, not the behavior axis.
- A POSITIVE establishes only that *functional identity is a real, persistent, measurement-independent property at the unit level within an animal* — a **prerequisite** for any individual-reconstruction program, not evidence of it. Calcium ≠ spikes; representational geometry ≠ mechanism; re-identification ≠ causal checkpoint; within-animal unit-specificity ≠ between-animal individuality (§8).
- Evidence classes not collapsed; negatives preserved as the finding; consequential **positives** require independent adversarial review before promotion (project standing policy).

---

## 8. Pre-registered SECONDARY / data-gated extension (animal-level individuality)
Same machinery, individuality unit = **animal**: does an animal's population RDM on held-out stimuli re-identify that animal on a held-out day against a **same-day panel of OTHER animals** (single-swap within-day animal null), beating the expression-proxy RDM? This is the direct animal-level analogue of R2's question with both confounds fixed, but it is **gated on E2** (≥3 animals per shared day) and on cross-animal RDM alignment being defined over the shared stimulus basis only. Reported separately; a null here with a positive at the unit level is itself informative (functional identity is unit-real but not animal-separable at this scale).

---

## 9. Runnable-now vs data-gated — verdict
- **Method/pipeline:** RUNNABLE NOW on CPU; pilotable immediately on the on-disk de Bivort repeats (no new data) to validate the amplitude-normalization + single-swap-null + bootstrap code.
- **Mission run:** **DATA-GATED on Track A** confirming E1 (shared ≥~40-condition stimulus basis) and E2 (within-day animal/unit multiplicity for the single-swap null) on Allen Visual Behavior 2P, then the subset download. Fallback Marks & Goard CC0 is immediately downloadable if E2 fails on Allen. No GPU, no sponsored data, no external correspondence required.
