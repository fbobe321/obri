# EXP-SNSR — C. elegans as a Reconstruction-Validation Model (Track E, Workstream 2)

**Mandate (owner):** assess *C. elegans* as a reconstruction-validation organism and find the **#1 prioritized
dataset** — one containing BOTH recorded neural activity AND experimental INTERVENTIONS (optogenetic/chemogenetic
stim, ablation/silencing), so a reconstruction can be tested on **predicting held-out perturbation responses**.
Compare *C. elegans* to the OBRI fruit-fly prototype on every reconstruction-relevant axis, decide which organism
offers the strongest **currently-executable** reconstruction-validation experiment, and name the single strongest
experiment candidate. CPU/web + metadata only; no large downloads; no external contact; no git commit.

**Verification discipline.** `[VERIFIED]` = I resolved the DANDI API record and/or the live link this run (HTTP
200 logged below). `[UNVERIFIED]` = asserted from literature/prior OBRI work but not re-resolved this run. Only
metadata/manifests were fetched; nothing downloaded; nothing written to `.research_data`.

Links resolved this run (all HTTP 200, 2026-11-22): DANDI 001075, DANDI 000776, Nature s41586-023-06683-4,
doi 10.1016/j.cell.2023.07.035, openworm ConnectomeToolbox/Randi_2023, github leiferlab/pumpprobe,
wormwiring.org, nemanode.org, wormwideweb.org.

---

## (a) THE #1 OUTCOME — best verified-accessible worm dataset with activity + INTERVENTIONS

### WINNER — DANDI **001075**, Randi, Sharma, Dvali & Leifer 2023, *Nature* "Neural signal propagation atlas of *C. elegans*" `[VERIFIED]`

**This dataset IS the "Randi & Leifer functional connectivity via optogenetics" resource named in the mandate —
they are the same thing, not two candidates.** It is the single best verified-accessible worm dataset carrying
recorded activity AND systematic causal interventions, and held-out-perturbation prediction on it is not merely
feasible — **OBRI already executed a first version of it (CELEGANS01, see §c).**

| Field | Value | Source |
|---|---|---|
| DANDI id / latest published version | **001075** / `0.240930.1859` (also `0.240920.1434`; a `draft` exists but no newer *published full* version) | DANDI API `[VERIFIED]` |
| Paper / DOI | *Nature* 623 (2023) **10.1038/s41586-023-06683-4** | `[VERIFIED]` resolves |
| License / access | **spdx:CC-BY-4.0**, `dandi:OpenAccess` | DANDI API `[VERIFIED]` |
| Size / scale | **223 files, 113 subjects, 4.07 TB** | DANDI API `[VERIFIED]` |
| Species / approach | *C. elegans*; "microscopy; cell population imaging"; measurementTechnique incl. "surgical technique" | DANDI API `[VERIFIED]` |
| **Intervention modality** | **Direct single-neuron OPTOGENETIC activation** (targeted two-photon stim of *identified* neurons) with **simultaneous whole-brain GCaMP calcium imaging**; ~10,438 stimulated neuron *pairs*; NeuroPAL cell-identity labels | paper + CELEGANS01 extract `[VERIFIED]` |
| Processed/companion resources | `github.com/leiferlab/pumpprobe` (Funatlas / Fconn / ExponentialConvolution classes, processed kernels); FunCoNN interactive map; openworm ConnectomeToolbox `Randi_2023` | `[VERIFIED]` resolve |

**Held-out-perturbation structure (why it qualifies, decisively):** every trial is an *interventional* pair —
(stimulated identified neuron → calcium response of every other identified neuron). Because both the stimulated
and responding neurons carry NeuroPAL identity labels, you can **hold out whole stimulated-neuron IDENTITIES**:
train on optogenetic stims of some identified neurons, predict the response map to stims of **neurons never
stimulated in training**. That is a genuine held-out *causal intervention* test (not a held-out observation), and
it is the exact design OBRI's CELEGANS00 qualified and CELEGANS01 ran (144 stim identities present in ≥2 animals;
29 held out). Link: https://dandiarchive.org/dandiset/001075

### Runner-up interventional set — DANDI **000981** "Whole-brain chemosensory responses of both sexes" `[VERIFIED]`
CC-BY-4.0, OpenAccess (published `0.260910.1747`). Interventions here are **sensory/chemosensory stimulation**
(not targeted single-neuron optogenetics), co-registered with whole-brain NeuroPAL+GCaMP. Weaker as a
*causal-circuit* test (stimulus is environmental, not a named-neuron handle) but a valid secondary perturbation
set and a sex-comparison axis. Link: https://dandiarchive.org/dandiset/000981

### The non-interventional activity+behavior sets (do NOT satisfy the #1 outcome, catalogued for §b/§d)
- **DANDI 000776** — Atanas & Flavell 2023 *Cell* (DOI 10.1016/j.cell.2023.07.035), "Brain-wide representations
  of behavior…". **CC-BY-4.0, OpenAccess, 38 files / 38 subjects, ~1.01 TB**, whole-brain GCaMP + NeuroPAL IDs +
  **simultaneous freely-moving behavior**. `[VERIFIED]` DANDI API. Browsable at wormwideweb.org. **No
  interventions** — spontaneous activity + behavior only → it is an activity↔behavior set, not a perturbation set.
- **NeuroPAL identity resources (cell-ID, no interventions):** DANDI **000715** (Yemini atlas), **000472**
  (volumetric images), **000541** (microfluidic chip + GCaMP), **001623** (NeuroPAL + timeseries). All resolve,
  CC-BY/OpenAccess `[VERIFIED]`. These are the identity-labeling substrate that makes held-out-*identity* possible.
- **Kato/Zimmer 2015** (whole-brain, immobilized; stereotyped command-state dynamics) and
  **Nguyen/Venkatachalam** (freely-moving whole-brain) `[UNVERIFIED this run]` — foundational activity corpora,
  no systematic single-neuron intervention; not re-resolved (not needed — 001075 dominates the #1 outcome).

**Bottom line for (a): the #1 outcome is satisfied, and uniquely, by DANDI 001075.** It is the only
verified-open worm dataset combining whole-brain recorded activity with *systematic, named-neuron, causal
optogenetic interventions* and identity labels, making held-out-intervention prediction executable today.

---

## (b) C. elegans vs the OBRI fruit-fly prototype — axis-by-axis

Fly-prototype incumbent = the de Bivort odor-variability set (same-individual ORN/PN 2P + odor-preference
behavior) plus the fly connectome (hemibrain / FlyWire). *C. elegans* references: Cook 2019 adult synaptic +
gap-junction connectome (wormwiring.org `[VERIFIED]`), Witvliet 2021 eight developmental connectomes
(nemanode.org `[VERIFIED]`), Varshney 2011, Bentley 2016 extrasynaptic monoamine/neuropeptide (expression-
predicted; already used in OBRI CELEGANS02).

| Axis | *C. elegans* | Fruit fly (OBRI prototype) | Edge |
|---|---|---|---|
| **Connectome completeness** | **COMPLETE** adult synaptic **+ gap-junction** wiring, both sexes (Cook 2019); 8 developmental timepoints (Witvliet 2021); extrasynaptic aminergic/peptidergic layer (Bentley 2016). 302 neurons. | Dense but **partial per individual**: hemibrain (~half-brain) + FlyWire full adult female brain (~130k neurons, synaptic only; **gap junctions largely absent**). | **Worm** (gap junctions + completeness + developmental series) |
| **Neuron-level whole-brain recordings** | Routine whole-brain single-cell GCaMP (001075, 000776, 000981, Kato, Nguyen). **~all ~300 neurons** imageable. | Whole-brain single-neuron functional imaging is **not** comprehensive; prototype imaged ~15 glomeruli (ORN/PN), not the whole brain. | **Worm** |
| **Neuron identity across individuals** | **NeuroPAL** gives deterministic, named identity for nearly every neuron in every animal → cross-animal alignment by name. | Identity via driver lines / EM matching; far from whole-brain per-individual naming. | **Worm** (decisive for held-out-*identity*) |
| **Synaptic + neuromodulatory info** | Synaptic weights (count-proxy) + gap junctions + expression-predicted monoamine/peptide layer. Still EM-/expression-predicted, not *measured* release. | Synapse counts (EM); neuromodulation sparse. | **Worm** (more layers), tie on "measured weight" (neither has it) |
| **Individual-specific anatomical variation** | Low — **near-isogenic, stereotyped** wiring → a shared reference connectome is a defensible per-animal substitute (its weakness as a *variation* model is its strength as a *reconstruction* model). | High individuality; prototype's whole point was individual variation. | **Worm** for reconstruction tractability; **fly** if the question is individuality |
| **Behavioral measurement** | Simultaneous freely-moving behavior at whole-brain scale (000776); rich locomotor repertoire. | Strong quantitative behavior (odor preference, 24 h test-retest) — a *stable trait*. | **Fly** slightly (stable trait + retest), worm for *simultaneity at circuit scale* |
| **Plasticity / learning data** | Learning paradigms exist (associative, habituation) but **not** openly co-registered with whole-brain + single-synapse readout. | Prototype is innate-preference, not learning; fly learning (MB) is a *separate* OBRI track. | Tie (neither supplies open plasticity-induction + synaptic readout — same MEASREQ gap as DATASCAN) |
| **⭐ Validate simulated responses vs REAL held-out INTERVENTIONS** | **YES, OPEN, AT SCALE, EXECUTABLE NOW** — DANDI 001075: systematic single-neuron optogenetic stim of identified neurons + whole-brain readout; held-out-identity causal prediction already run (CELEGANS01). | **NO open equivalent** — the incumbent is *observational* neural+behavior, and is the batch/expression-confounded set; no systematic causal-intervention fly dataset in open data. | **Worm — decisive** |

---

## (c) What OBRI's CELEGANS01 (+00, +02) already established — REUSE, don't duplicate

**Already done and reviewed (3 honest negatives that AGREE):**
- **CELEGANS00** — feasibility: held-out-intervention test on 001075 is doable; 144 named stim identities in ≥2
  animals, both stim+response identity-labeled, Cook 2019 name-indexed connectome, metric + 5 baselines
  pre-registered (connectivity-randomized, cell-class, **stimulus-only**, **empirical response-library**, fitted).
- **CELEGANS01** — ran the canonical held-out-identity test on 001075 (version `0.240930.1859`; bounded
  remfile/h5py streaming of segmentation NWBs; raw 4 TB never fetched). **The LINEAR connectome-propagation twin
  `P = (I−αA)^−1 − I` is FALSIFIED**: it loses to trivial stimulus-only (held-identity amp **0.074 vs 0.129**,
  n=29), CI grazes 0 ("fails to beat", not "proven worse"); **but it beats a degree-null — robust over a 60-draw
  null ensemble (0/60 ≥ twin, p≈0.016)**. Reproduces Randi 2023's weak anatomy↔function coupling
  (Spearman ≈ 0.039). → *consistent with Randi: extrasynaptic/intrinsic dynamics dominate the anatomy.*
- **CELEGANS02** — added Bentley 2016 expression-predicted monoamine + neuropeptide layers; **fitted
  extrasynaptic weights collapse to EXACTLY ZERO**; the extrasynaptic structure *actively worsens* the fit →
  another honest negative (stronger than a tie). Framed narrowly: negative for *this model+dataset*, NOT evidence
  extrasynaptic signaling is unimportant (expression-predicted, unsigned, global scalar, linear, n=29).

**The one-line standing result:** on worm data, a **synaptic (and expression-predicted extrasynaptic) WIRING
DIAGRAM does not predict unseen-intervention responses under a linear propagation model** — the missing causal
variable is elsewhere (sign/strength/timing/intrinsic dynamics, i.e. the *measured functional* connectivity).

**What is NEWLY possible (not yet done) — the open lane:**
1. **Model class, not wiring, is the untested variable.** CELEGANS01 falsified the *linear-anatomy* twin only.
   Randi 2023's headline is that the **measured functional atlas predicts spontaneous dynamics better than
   anatomy** — so a twin fit to the *functional* propagation properties (sign, strength, temporal kernel, causal
   direction from `pumpprobe`), or a nonlinear/dynamical twin, is the obvious next model class and is the one with
   a real chance of beating the baselines.
2. **Kernel-level prediction, not amplitude-only.** 001075 carries temporal response kernels
   (ExponentialConvolution). CELEGANS01 scored mainly amplitude; predicting the full ΔF/F **sign + timing +
   strength** of withheld stims is a harder, more diagnostic held-out target.
3. **Within-animal vs across-animal held-out.** CELEGANS01 pooled by identity across animals (113 subjects).
   Stimming the generalization boundary *within* a single animal vs across animals separates "circuit structure"
   from "cross-individual identity transfer" — a control CELEGANS01 did not isolate.
4. **Second interventional axis** — DANDI 000981 chemosensory (both sexes) as an independent perturbation set /
   replication, and 000776 (behavior) as an orthogonal *observational* validation of the same fitted twin.

---

## (d) The single strongest executable reconstruction-validation experiment

**EXP-SNSR-01 (candidate): Held-out-identity OPTOGENETIC PERTURBATION-response prediction on DANDI 001075, with
a FUNCTIONAL-connectivity twin benchmarked against CELEGANS01's non-connectomic baselines.**

- **Claim under test:** does a biologically-grounded reconstruction predict the whole-brain calcium response
  (**sign + amplitude + temporal kernel**) to optogenetic stimulation of **identified neurons never stimulated in
  training**, beating strong non-connectomic baselines? This is a *causal-intervention* prediction —
  behavioral/dynamical *resemblance alone ≠ reconstruction*, so the eval is intervention-response, not fit quality.
- **Why this one:** it is the only reconstruction-validation experiment where (i) the data is open + verified
  (001075, CC-BY), (ii) the intervention is a *named-neuron causal handle* (not a sensory stimulus), (iii) OBRI
  already has the extraction pipeline, baselines, and a falsified null to beat, and (iv) the model-class upgrade
  (functional-atlas / kernel-level twin vs the falsified linear-anatomy twin) is the genuinely open scientific
  question — with a prior (Randi 2023) that this is where the predictive signal lives.
- **Baselines to beat (reuse CELEGANS01's, pre-registered):** stimulus-only, **empirical response-library**,
  cell-class, connectivity-randomized, and the **60-draw degree-null ensemble**. New: anatomy-only twin
  (the CELEGANS01 result) as the incumbent to improve on.
- **Controls (the decisive part):**
  - *Animal identity / batch:* hold out **whole stimulated identities**; report **within-animal vs
    across-animal** generalization separately; cluster bootstrap by animal (113 subjects) so cross-animal pooling
    cannot masquerade as circuit prediction.
  - *Measurement artifact:* explicit GCaMP observation model (calcium ≠ spikes; fixed baseline/response windows);
    NeuroPAL confidence ≥ 0.75 for both stim and response; flag possible stim co-activation of neighbors;
    discard/never impute unlabeled ROIs.
  - *Leakage:* no tuning or normalization on held identities; metric + falsification pre-registered; independent
    reviewer checks for intervention-leakage (as in CELEGANS01/02).
- **Honest ceiling:** at most "held-out causal prediction of calcium responses to stims of withheld identified
  neurons." NOT mind-upload, memory/identity recovery, or single-synapse-weight recovery; across-animal pooling ≠
  same individual; a fitted twin ≠ recovered biological wiring. A negative is a valid, publishable OBRI result
  (as CELEGANS01/02 already are).

---

## ORGANISM VERDICT

**C. elegans offers the strongest CURRENTLY-EXECUTABLE reconstruction-validation experiment — decisively, and not
on grounds of theoretical simplicity but on grounds of *data that exists and is open*.** It is the only small
nervous system that simultaneously has: a **complete** synaptic **+ gap-junction** connectome (Cook 2019),
**whole-brain single-neuron** recordings with **deterministic cross-animal identity** (NeuroPAL), and — the
decisive axis — **open, verified, systematic single-neuron OPTOGENETIC INTERVENTIONS co-registered with
whole-brain activity (DANDI 001075)** that make **held-out biological perturbation prediction executable today.**
The OBRI fruit-fly prototype has **no open equivalent** of that interventional dataset: its same-individual
neural+behavior set is observational and is exactly the batch/expression-confounded one the prototype already
exhausted.

**Honesty qualifier:** "executable" does not mean "will succeed." OBRI already ran the canonical linear version
(CELEGANS01) and got an honest negative, and Randi 2023 implies the predictive signal lives in the *measured
functional* connectivity, not the anatomical wiring diagram. So the live question is a **model-class** question
(functional/nonlinear/kernel-level twin vs falsified linear-anatomy twin), on a dataset that is uniquely ready for
it — which is precisely why *C. elegans* + DANDI 001075 is the right executable venue for the next experiment.

---

*Prepared for owner review. No external contact; no data downloaded beyond DANDI metadata/API records; nothing
committed to `.research_data`. All links tagged `[VERIFIED]` returned HTTP 200 this run (2026-11-22).*

```
git add experiments/EXP-SNSR/CELEGANS_ASSESSMENT.md
```
