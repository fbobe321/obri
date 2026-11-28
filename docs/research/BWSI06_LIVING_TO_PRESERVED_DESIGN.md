# BWSI-06 — Living-to-Preserved Synapse Ground Truth: a wet-lab-ready measurement specification

**OBRI / BWSI Phase II experiment EXP-BWSI06 (P0, biological-validation DESIGN).** 2026-11-17.
Companion machine-readable spec: `experiments/EXP-BWSI06/measurement_spec.json`.
Builds on **BWSI-05** (`docs/research/BWSI05_PRESERVATION_MATRIX.md`, sources S01–S27 in
`experiments/EXP-BWSI05/preservation_sources.json`) and **BWSI-03**
(`docs/research/BWSI03_WEIGHT_DECOMPOSITION.md`). Addresses PRD §6 (BWSI-06) and directive Q4.
**Evidence class:** `experiment_design` · **e3_biological:** `not_evaluable` (nothing run; no data).

> **Honesty boundary (load-bearing, read first).** This is an experiment **DESIGN**, not an
> experiment, and **not an authorization** to conduct any human or animal experiment. It makes **no
> OBRI biological-validity claim**, no mind-upload / "read a brain's weights" / captured-a-memory
> claim. Its entire PURPOSE is to specify the wet-lab experiment that would make **Question A** (where
> is learned information physically represented, and does preserved tissue expose it) eventually
> **testable** — Question A is **NOT answered here and remains DATA-BLOCKED**. The central gap this
> design targets is **BWSI-05's finding U7**: *no published study measures a single synapse's
> functional weight, preserves that synapse, re-identifies it, infers its weight from the preserved
> state, and validates against the withheld living recording.* Collaborator naming (§12) is a
> **literature-grounded listing**, NOT outreach; any correspondence is **owner-gated (drafts only,
> not sent)** per OBRI policy — no draft or outreach is produced here. Effect sizes used for
> sample-size reasoning are **ASSUMED and flagged**, reasoned by analogy to OBRI's in-silico power
> precedents (PL17, HUM10); **no biological effect size is fabricated**. All citations are BWSI-05's
> verified set (DOIs confirmed via Crossref 2026-11-17) plus the project-verified Davidson & Hige 2023.

---

## 1. The question this experiment would answer

**Do preserved synaptic properties predict a synapse's PRIOR LIVING functional strength — and which
components of the weight survive, which do not?** BWSI-03 established that the functional weight is not
one scalar but a **decomposition** (W1 scalar efficacy → W2 pre/post → … ) and that the **presynaptic
release side is the hard, readout-irrelevant-yet-plasticity-critical target**. BWSI-05 established that
across every validated preservation method the field recovers connectivity, morphology, and molecular
identity/count, but **no method has been shown to recover the functional weight, release probability,
or plasticity state from preserved tissue and validate it against that same synapse's living function**
(matrix Row H; U1–U7). BWSI-06 specifies the experiment that would directly test this — the one
experiment whose absence is itself BWSI-05's headline finding.

The design must therefore deliver a per-synapse **ground-truth pairing**:
`{living functional measurement}  ⟷  {same synapse, preserved, structural + molecular measurement}`,
with the living measurement **withheld** from the inference step and used only for scoring.

---

## 2. Recommended preparation (with the tradeoff rationale from BWSI-05)

The decisive constraint is **re-identification**: the SAME synapse must be functionally characterized
alive and then relocated in the preserved tissue (BWSI-05 U7; the CLEM state of the art, S19–S21,
stops at the **cell** level — function is cell-resolved, structure is synapse-resolved, and the gap is
unclosed). We therefore recommend a **staged two-tier preparation**, chosen so that the first tier
makes the re-identification crux actually tractable and the later tiers add circuit- and
behavioural-memory validity.

### 2a. Primary recommendation — TIER 1 (method-establishing): dissociated rodent hippocampal neurons on photo-etched gridded CLEM substrates

**Why first / why recommended.** This is the only regime where every leg of the pipeline is already
demonstrated *individually* in the BWSI-05 literature, so the experiment's novelty is confined to
*joining* them rather than inventing each:
- **Maximal optical access + direct functional decomposition.** Paired / autaptic patch-clamp gives
  the unitary EPSC (the W1 scalar weight) and **quantal analysis gives the pre/post decomposition**
  (release probability `Pr`, quantal content `N`, quantal size `q`) — exactly BWSI-03's W2 target, with
  `Pr` as the structurally-invisible variable to be tested.
- **The re-identification crux is solvable here today.** Gridded (finder-pattern) coverslips give
  absolute coordinates shared by the live microscope and the EM; this is the most mature same-sample
  CLEM substrate.
- **The only demonstrated live-function→preservation pipeline runs in exactly this prep.** Flash- and
  zap-and-freeze (S15 Watanabe 2013; S17 Kusick 2020) use cultured hippocampal neurons: live
  (optogenetic/electrical) triggering followed by high-pressure freezing of the **same** sample at a
  defined ms delay. Their result is also the key **caution**: the dynamic release/docking state is
  **transient**, so this pipeline captures Pr-related state only at the instant of freezing, never as a
  stored scalar (S15–S17; BWSI-05 U2).
- **The structure↔strength calibration this design must test was built in this lineage.** Matsuzaki/
  Kasai 2-photon uncaging (S12) and SDS-FRL receptor counting (S11) both operate on this tissue class.

**Tradeoff cost (stated honestly).** Dissociated culture is **not a circuit with a behaviour / memory**;
its plasticity is cellular (pairing- or chem-LTP), not an associative memory. It therefore tests the
*synapse-level* structure→function law but not *learned-behaviour preservation* (metric M5). That is
why Tier 1 is paired with Tiers 2–3 below rather than used alone.

### 2b. TIER 2 (circuit validity): organotypic hippocampal slice culture

Adds a **near-native circuit** with chronic (days) imaging of the **same spine** through structural
plasticity, connected-pair recordings, 2-photon glutamate uncaging (the S12 calibration regime), and
standard LTP/LTD induction. Re-identification in the denser neuropil is harder than in dissociated
culture and requires **near-infrared branding (NIRB)** fiducials plus sparse labelling (§3).
Tradeoff: between dissociated culture (easiest re-ID, least circuit) and acute slice / in-vivo (most
native, hardest re-ID). BWSI-05's fixation-artifact results (ECS collapse ~6×, S02; spine-neck
distortion, S03; PSD thickening with fixation delay +23–90%, S04) bite harder here than in thin
culture and mandate the cryo/HPF control arm (§6).

### 2c. TIER 3 (behavioural-memory arm): *Drosophila* mushroom-body KC→MBON compartment

The **only** arm that ties to a genuine **associative memory** and to **OBRI's own modelled circuit**
(BWSI-03 uses the FlyWire `gamma1pedc` compartment). Genetically identified, stereotyped connectome
(FlyWire/hemibrain already exists); compartmentalised dopaminergic plasticity with **per-bouton calcium
plasticity already measured in vivo** (Davidson & Hige 2023, eNeuro, doi 10.1523/ENEURO.0275-23.2023 —
project-verified); whole-brain EM available. In-vivo 2-photon of KC boutons **before/after conditioning**
yields a learned-state functional readout; FIB-SEM of the same brain closes the loop.
**Tradeoff cost:** the fly functional readout is a **presynaptic bouton-calcium proxy**, not a direct
postsynaptic EPSC per synapse — it measures (at best) a release-correlated signal, and single KC→MBON
electrophysiology is impractical; same-brain in-vivo→EM relocation at single-synapse weight resolution
is at the frontier and unestablished. Its weaknesses are **complementary** to Tier 1's (behaviour but
weak per-synapse weight, vs per-synapse weight but no behaviour), which is why both are specified.

### 2d. Alternatives considered and deprioritised

| Prep | Strength | Why not primary |
|---|---|---|
| Acute rodent slices | Most native mammalian circuit; paired recordings | Short viable window; per-synapse alive→EM re-ID hardest (dense neuropil, no chronic fiducial history) |
| In-vivo cortex (CLEM lineage S19–S21) | Behaviourally relevant, native | Function is **cell-level only**; this is exactly the gap BWSI-05 says is unclosed — not a fix |
| Cultured connected pairs (micro-island/autaptic) | Cleanest quantal decomposition | Simplest subset of Tier 1; folded into Tier 1 as the quantal-analysis configuration |
| NMJ (fly/worm, S16) | Large accessible synapse | Not CNS; weak transfer to learned-memory circuits |

**One-line recommendation:** run **Tier 1 first to establish and validate the re-identification +
structure→function pipeline** (and to quantify, not assume, where it fails — notably `Pr`), then extend
to **Tier 2** for circuit validity and **Tier 3** for behavioural-memory validity. No single prep
satisfies all constraints; the tiers are chosen so their failure modes do not overlap.

---

## 3. The re-identification / relocation strategy (the crux)

Grounded in BWSI-05's CLEM / array-tomography lineage (S05, S19–S21) and pushed from the demonstrated
**cell** scale down to the **single-synapse** scale this experiment requires.

1. **Absolute-coordinate substrates.** Photo-etched finder-grid coverslips (Tier 1) give a shared XY
   frame between the live microscope and the EM; alphanumeric cells localise each recorded synapse.
2. **Sparse fluorescent labelling for unique identity.** Sparse cytosolic FP to isolate the recorded
   neurite, plus synaptic reporters that also pre-measure functional components optically:
   **SEP-GluA1** (surface AMPA receptor number ≈ postsynaptic weight component, the S11 variable read
   live) and **vGlut-/synaptophysin-pHluorin** (release reporting). Each bouton/spine is made uniquely
   identifiable so it survives the live→fixed handoff.
3. **Near-infrared branding (NIRB) fiducials.** Laser-burned fiducial marks around the ROI create
   landmarks that survive fixation and appear in EM — the established CLEM relocation trick for dense
   tissue (Tier 2/3), registering the live fluorescence volume to the EM volume.
4. **Endogenous + bead landmarks.** Soma positions, vasculature, and fiducial beads give coarse
   registration; serial-section z-registration + automated correlative-registration software give fine
   alignment.
5. **Functional-state freezing where the variable is transient.** For `Pr`/docking, the only access is
   **flash/zap-and-freeze** (S15, S17): trigger release live, HPF the **same** sample at a defined ms
   delay. This is the sole same-sample route to release-side state — and, per S15–S17, it yields a
   **transient instant**, not a stored weight. The design records this as a measured limitation, not a
   recoverable weight.
6. **Relocation accuracy is a PRIMARY method metric, gated before any weight claim.** Report the
   fraction of recorded synapses successfully relocated, XY/Z registration error (nm), and false-match
   rate, using decoy (non-recorded) synapses as distractors. If relocation fails, the weight-prediction
   metrics are **not evaluable** — this gate prevents a spurious structure→function claim built on
   mis-registered synapses.

**Honest status:** no published pipeline has relocated a **functionally-weight-characterised single
synapse** through preservation and read its weight back (BWSI-05 U7). This section specifies that
pipeline; its single-synapse-scale success is **unestablished** and is the experiment's primary
methodological risk (§11 R1).

---

## 4. Experimental sequence

1. **Select circuit** — Tier 1 dissociated hippocampal culture (then Tier 2 organotypic slice; Tier 3
   fly MB) on a re-identification-capable substrate (§3).
2. **Measure function ALIVE, per synapse** — unitary EPSC (W1) and quantal decomposition `Pr, N, q`
   (W2) by paired patch + quantal analysis; 2-photon uncaging current for postsynaptic responsiveness;
   optical SEP-GluA1 / pHluorin reporters. (Tier 3: in-vivo bouton-calcium learned-state readout.)
3. **Record stimulus–response relationships** — input–output curves, short-term plasticity (paired-
   pulse, trains → `u,x` of BWSI-03 W4).
4. **Measure plasticity before/after conditioning** — induce LTP/LTD (Tier 1/2) or associative
   conditioning (Tier 3); record the per-synapse **sign + magnitude of change** on the subset that
   changes (~a minority of synapses; BWSI-03/CHKPT note ~7% plastic).
5. **Preserve the SAME tissue** — primary: HPF/cryo near-native arm; paired: chemical fixation arm
   (so fixation artifacts are measured as a covariate, S02–S04). Controlled **fixation-delay series**.
6. **Relocate the recorded synapses** — §3 pipeline; log relocation metrics (§3.6).
7. **Image structure + selected molecular markers** — EM/FIB-SEM for morphology (spine/PSD/AZ volume,
   docked-vesicle count); SDS-FRL / array-tomography / ExM for receptor count + marker identity
   (S05–S11). All markers chosen a priori; **identity/count only, not activity state** (BWSI-05 U3).
8. **Infer functional parameters from the preserved measurements** — fit a structure+marker →
   function map on a **training** subset of synapses (BWSI-04 anti-leakage discipline: disjoint from
   the scored set; no refit on withheld recordings; independent generative decoys where synthetic
   calibration is used).
9. **Compare predictions against the WITHHELD living recordings** — score the eight metrics of §5
   against population-average and anatomy-only baselines.

---

## 5. Primary metrics and scoring (mirrors OBRI's PL18 baseline discipline)

Every metric predicts a **withheld living** quantity from **preserved** measurements, and must beat
**both** a **population-average** baseline (predict the mean for all synapses) and an **anatomy-only**
baseline (predict from spine/PSD/AZ volume via the S12 living correlation) on **held-out** synapses.
Expected negatives are preserved, not averaged away.

| # | Metric | Predictor (preserved) | Target (withheld living) | Scoring statistic | Baselines & expected result |
|---|---|---|---|---|---|
| **M1** | Functional-weight prediction error | spine/PSD vol + receptor count + markers | unitary EPSC / uncaging current | held-out Spearman ρ, normalized RMSE, 90% prediction interval | vs pop-avg + anatomy-only; must beat both to claim recovery |
| **M2** | Release-probability prediction | AZ area, docked-vesicle count, Bassoon/RIM/Munc13 | `Pr` from quantal analysis | ρ, calibration slope | **designed hard negative** (S15–S17, U2): expect ≈ baseline; quantify the failure |
| **M3** | Postsynaptic-response prediction | AMPA-receptor count (SDS-FRL/SEP), PSD area | quantal size `q` / uncaging current | ρ, RMSE | **expected strongest link** (S11); vs PSD-area-only |
| **M4** | Plasticity prediction | before/after markers on changed subset | sign + magnitude of ΔEPSC | sign accuracy (vs chance), magnitude ρ | ties to BWSI-03: ≥2 bits sign, ≥4 bits magnitude; vs "predict no change" |
| **M5** | Learned-response preservation | preserved-inferred weight matrix | withheld learned circuit/behavioural response | behavioural-discrimination recovery vs naive (BWSI-04 round-trip on REAL inferred weights) | Tier 2/3 only; vs random-reinit circuit |
| **M6** | Between-synapse variability | full preserved state | distribution/rank-order of living weights | rank ρ, variance-explained | tests Bartol ~4.7-bit claim (S13) rather than assuming it |
| **M7** | Within-preparation generalization | map fit on synapse subset | held-out synapses, same prep | held-out ρ, ΔRMSE train→test | guards against refitting (BWSI-04 leakage safeguard) |
| **M8** | Across-preparation generalization | map fit on preps 1..k | unseen prep k+1 | held-out ρ, degradation vs within-prep | the real test of a transferable structure→function law |

**Primary success criterion (honest, split).** (a) The **postsynaptic** components (M1 partial, M3)
beat both baselines on held-out synapses **within and across preparations** (M7, M8) → a demonstrated,
transferable structure→postsynaptic-weight law. (b) **M2 (release probability) is expected to FAIL**
and the design's job is to **quantify** that failure, not hide it — a null M2 is a reportable result
(it confirms BWSI-05 U2 with same-synapse data). (c) M5 tests whether the *recoverable* components
suffice to reinstate the learned response, directly linking to BWSI-03's W1/W2 sufficiency result.

---

## 6. Essential biological controls

- **Cryo/HPF vs chemical-fixation paired arm** (S02, S03): sister samples preserved both ways;
  structure→function law refit per arm, so fixation-induced geometry bias (ECS ~6×, spine-neck) is a
  measured covariate, not a hidden confound.
- **Fixation-delay / agonal-interval series** (S04): graded delay before fixation on matched samples;
  PSD thickening / vesicle-docking shifts measured as a dose, bounding how much of a human post-mortem
  readout would be antemortem signal vs death artifact (U4).
- **Transient-state control** (S15–S17): flash/zap-and-freeze at multiple ms delays shows the docked-
  vesicle / release state is an instant, not a stored weight — the control that *defines* M2's ceiling.
- **Decoy / distractor synapses**: non-recorded synapses mixed into the relocation + inference set to
  measure false-match and false-discovery rates (BWSI-04 adversarial-decoy discipline).
- **Marker-specificity controls**: antibody / label omission and knockout-validated epitopes; report
  per-marker retention efficiency (array-tomography / ExM caveat, S05–S10).
- **Leakage / circularity control**: the inference map is fit on a disjoint synapse set; withheld
  recordings are sealed until scoring; pre-registered analysis; independent reviewer checks for hidden
  refitting (PRD §9).
- **Baseline controls**: population-average and anatomy-only predictors computed on the same splits.

---

## 7. Required instruments (identity only; no fabricated specs)

Live: patch-clamp rig (paired/autaptic), 2-photon microscope with glutamate-uncaging laser, confocal/
spinning-disk for SEP-GluA1 / pHluorin, optogenetic stimulation (for flash-and-freeze), in-vivo
2-photon (Tier 3). Preservation: high-pressure freezer + freeze-substitution; chemical-fixation /
en-bloc staining / resin line; NIRB-capable laser. Structural/molecular: serial-section or FIB-SEM;
SDS-FRL freeze-fracture replica line + immunogold; array-tomography / ExM optical super-resolution.
Compute: correlative-registration + segmentation pipeline. (Resolution *targets* below are tied to what
BWSI-05 shows each modality achieves; exact instrument model specs are left to the executing lab and
are **not invented here**.)

## 8. Measurement-resolution targets (tied to BWSI-05 achievable-per-modality)

| Quantity | Modality | Target resolution | BWSI-05 anchor |
|---|---|---|---|
| Connectivity / synapse location | EM / FIB-SEM | ~4 nm in-plane | S22–S24 |
| Spine/PSD/AZ morphology | EM (cryo preferred) | nm; cryo near-native | S02, S03, S13, S18 |
| AMPA-receptor count | SDS-FRL immunogold | ~20–30 nm, ~1 gold/receptor | S11 |
| Molecular identity/location | array tomo / ExM / MAP | ~60–200 nm | S05–S09 |
| Docked-vesicle / release state | time-resolved HPF | nm + ms (live-triggered) | S15–S17 |
| Live unitary weight / `Pr,N,q` | patch + quantal analysis | single-connection | S12 (calibration regime) |
| Relocation registration | CLEM pipeline | target ≤ synapse spacing; report achieved | S19–S21 (cell-level today) |

---

## 9. Metadata schema (machine-readable; full field list in the JSON)

Per synapse: `synapse_uid`, preparation/tier, substrate + grid coordinates, NIRB fiducial IDs, live
functional record (`epsc_unitary`, `Pr`, `N`, `q`, uncaging current, STP `u,x`), conditioning protocol
+ before/after Δ, preservation arm (cryo/chem) + fixation delay, relocation status + registration error
+ match confidence, structural measurements (spine/PSD/AZ volume, docked-vesicle count), molecular
markers (identity + count + retention efficiency), train/test split label, withheld flag, predicted vs
actual per metric, evidence/verification tags. Governance fields: `is_design_only=true`,
`biological_validity_claimed=false`, `question_A_status="data_blocked"`.

## 10. Dataset format & analysis protocol

**Format:** per-synapse records (JSON/Parquet) linked to EM/optical volumes (standard neuro-imaging
containers) with the §9 schema; split labels and withheld flags stored with the data. **Analysis
pipeline:** (1) relocate + gate on registration metrics (§3.6); (2) fit structure+marker→function map
on the TRAINING synapse split only; (3) predict withheld living quantities; (4) score M1–M8 vs both
baselines with held-out and across-prep splits; (5) mixed-effects models with preparation as a random
effect (synapses within a prep are correlated); (6) report negatives (expected M2 null) and per-arm
fixation effects; (7) independent review for leakage/circularity before any claim.

---

## 11. Major technical risks

- **R1 — Re-identification failure (the crux, U7).** No synapse-scale alive→preserved relocation is
  demonstrated. *Mitigation:* grid + NIRB + sparse labelling; relocation accuracy gated as a primary
  metric before any weight claim (§3.6). If it fails, M1–M8 are `not_evaluable` — reported as such.
- **R2 — Release-probability structural invisibility (U2, S15–S17).** `Pr` is transient; static
  structure cannot expose it. *Not a fixable risk* — designed in as M2's expected negative; measured
  functionally alive so the failure is quantified, not assumed.
- **R3 — Fixation / agonal artifacts (S02–S04).** ECS collapse, spine-neck distortion, PSD thickening
  with delay. *Mitigation:* cryo-vs-chem paired arm + fixation-delay series as covariates (§6).
- **R4 — Size↔weight mapping may not survive preservation (U1, S12/S13).** The calibration is
  living-only; its survival is the experiment's central unknown. A null result is itself the finding.
- **R5 — Molecular functional-state loss (U3).** Markers give identity/count, not activity/phospho
  state. *Mitigation:* restrict predictors and claims to count/identity.
- **R6 — Leakage / circularity (BWSI-04 safeguard).** *Mitigation:* disjoint fit/score splits, sealed
  withheld recordings, pre-registration, independent review.
- **R7 — Throughput / attrition.** CLEM is low-throughput and relocation attrition reduces effective N;
  sample sizes (§13) must budget for it.

---

## 12. Potential research collaborators (literature-grounded listing — NOT outreach)

A DESIGN listing of groups whose **published** methods each cover one leg of the pipeline; a real
experiment would need a team spanning live physiology + CLEM + molecular imaging. **This is not
outreach; any correspondence is owner-gated (drafts only, not sent).** Drawn from BWSI-05's cited
authors + the project-verified fly reference.

- **Live-function→preservation (flash/zap-and-freeze, the same-sample pipeline):** Watanabe (S15, S17),
  Jorgensen (S15, S16).
- **CLEM / functional connectomics (alive→EM co-registration):** Reid, Lee, Bock, the MICrONS
  Consortium (S19–S21); Lichtman, Helmstaedter, Kasthuri (connectomic EM, S22–S24).
- **Molecular multiplexing on preserved tissue:** Micheva & Smith (array tomography, S05); Boyden
  (ExM, S06–S08); Chung (MAP, S09).
- **Single-synapse receptor counting:** Shigemoto (SDS-FRL, S11).
- **Spine-volume↔current calibration / 2-photon uncaging:** Kasai / Matsuzaki (S12); Harris, Sejnowski,
  Bartol (nanoconnectomics, S13).
- **Near-native cryo structure / fixation artifacts:** Knott (S02, S03); Zuber, Dubochet (S14, S27).
- **Drosophila MB behavioural-memory arm:** Hige & Davidson (per-bouton calcium plasticity, eNeuro
  2023, doi 10.1523/ENEURO.0275-23.2023); Aso/Rubin (MB split-GAL4 + compartment maps); FlyWire /
  hemibrain connectome groups.

---

## 13. Estimated sample-size requirements (assumptions FLAGGED; reasoned by analogy, not fabricated)

**These are statistical-power calculations under ASSUMED effect sizes, by analogy to OBRI's in-silico
power precedents — NOT measured biological effect sizes.** PL17 found the weight-sign partial-
correlation statistic reaches power ≈1.0 at **N≈263 synapses** (a Davidson-compartment-scale N) and the
receptor-KO lobe statistic needs **N≳20** units at σ=0.02; HUM10 achieved parameter identifiability at
**n=4 cells** but flagged that as small. We reason from the same discipline.

**The primary unit is the SYNAPSE** (≈ tens–hundreds measurable per preparation). For a structure→
function **correlation** at α=0.05, power 0.8 (two-sided, Fisher-z — a standard derivation, not a
biological number), the required synapse count for an **ASSUMED** true ρ is:

| ASSUMED true ρ (structural proxy ↔ living weight) | required n synapses |
|---|---|
| 0.3 (weak) | ≈ 85 |
| 0.5 (moderate) | ≈ 29 |
| 0.7 (strong) | ≈ 13 |

- **The ρ values are ASSUMPTIONS, flagged as such** — the real structural-proxy correlation is unknown
  (that is what the experiment measures). We anchor the *planning* assumption at **ρ≈0.5 (moderate)**
  because S11/S12 suggest receptor-count/spine-volume are real-but-scattered proxies, and mark it
  explicitly as an assumption, not a result.
- **Within-preparation (M7):** ~**3–5 preparations × ~100 synapses each** comfortably clears the ρ≈0.5
  bar for the postsynaptic metrics (M1, M3) with margin for the relocation attrition of R7.
- **Across-preparation (M8):** generalization requires **≥8 preparations/animals** (mirroring PL17's
  N≳20 for its harder arm and HUM10's caution that n=4 is small), to fit preparation as a random effect
  and still estimate the across-prep law.
- **Plasticity (M4):** only the **changed subset** (~7%, BWSI-03/CHKPT) carries the sign/magnitude
  signal, so the total synapse budget is inflated **~10–15×** so the changed subset alone reaches the
  ρ≈0.5 threshold.
- **Clustering:** synapses within a preparation are correlated → effective N < nominal; inflate by a
  **design-effect factor** under an **ASSUMED ICC** (flagged) and use mixed-effects models.
- **M2 (release probability):** powered to **detect a null** — i.e., to put a tight upper bound on ρ(Pr,
  structure) — which (lower-bounding achievable ρ) needs comparable or larger N than M1/M3.

All effect sizes above the Fisher-z arithmetic are **ASSUMPTIONS, explicitly flagged**; no biological
effect size is asserted as known.

---

## 14. Honest framing & what this does / does not establish

**Does:** convert BWSI-05's open gap (U7) into a **concrete, falsifiable, wet-lab-ready protocol** — a
per-synapse alive→preserved ground-truth test with a scored prediction pipeline, baselines, controls,
metadata, and a sample-size plan — and it names the single methodological crux (re-identification) and
the single designed-in negative (release probability).

**Does not:** answer **Question A**. Nothing is run; no tissue is measured; **Question A remains
DATA-BLOCKED**. This design is **not authorization** to conduct human or animal experiments. It asserts
**no OBRI biological-validity claim**, no mind-upload / captured-a-mind / "read a brain's weights" claim.
A future positive result would, at most, establish that *certain postsynaptic weight components* are
recoverable from preserved tissue in *the tested preparation* — the design predicts (and is built to
quantify) that the **release side will not be**, consistent with BWSI-05 U2. Collaborator naming (§12)
is a literature listing, not outreach; correspondence is owner-gated (drafts only, not sent).

---

## 15. Relation to the program

Feeds the BWSI acceptance criterion §11(5) ("a technically specific living-to-preserved experiment
design"). Consumes BWSI-03's weight decomposition (what must be recovered: the pre/post split, with
`Pr` the hard target) and BWSI-05's preservation matrix (what each modality can measure + U1–U7). Its
scoring pipeline (M5, M7) mirrors BWSI-04's in-silico reconstruction frontier applied to **real**
inferred weights, and its negatives (M2) are preserved per OBRI discipline. **Design only; a lack of
biological measurements remains an explicit limitation.**
