# OBRI Small Nervous System Reconstruction Assessment — 2026-11-22

**Owner directive (High, primary biological research).** Synthesis of Track-E workstreams
(`DAVY_RESEARCH.md`, `CELEGANS_ASSESSMENT.md`) + OBRI prior work (CELEGANS00/01/02, bio-reconstruction-gap,
checkpoint/identifiability/MEASREQ). Private; no outreach. Director recommendation at §9.

**Headline:** three independent lines converge on one conclusion — **the wiring diagram alone does not
predict function; the predictive signal lives in measured functional/molecular layers.** (OBRI's own
3 CELEGANS negatives; Davy Deng's TEDx/compiler thesis; Randi & Leifer 2023's own finding.) C. elegans
+ DANDI 001075 make a **causal-intervention, held-out biological validation executable today** — the
first time the mission has a real perturbation-prediction endpoint on open data.

## 1. Verified findings — Davy's research  [VERIFIED unless noted]
"Davy" = **Davy Deng**, Harvard–MIT HST PhD student in **Ed Boyden's Synthetic Neurobiology Group (MIT
McGovern)** (ties Kording/Kreiman). TEDxMIT 2026 *"What does mind-uploading actually require?"*. Thesis:
the grounded path to whole-brain emulation runs through C. elegans, and **a wiring diagram is
INSUFFICIENT** — one also needs per-connection chemical/neurotransmitter signatures + whole-organism
activity-during-behavior as a "ground truth." **This independently matches OBRI's CAUSAL-TWIN /
bio-reconstruction-gap conclusion** (external validation of our direction). *Measured:* fast brain-wide
**voltage** imaging in **zebrafish, single-modality** (Nat. Methods 2026). *Proposed (not demonstrated):*
molecular-ultrastructure→dynamics "**compiler**" position paper (arXiv 2603.25713, w/ Kording) — same
structure→physiology gap as OBRI MEASREQ. **He has NOT demonstrated a complete functional C. elegans
reconstruction**, and **holds no released multimodal same-animal dataset** (it is his stated in-progress
goal — verified by absence).

## 2. Accessible datasets & code  [VERIFIED links resolve this run]
- **DANDI 001075** — Randi/Sharma/Dvali/Leifer 2023 *Nature* "Neural signal propagation atlas of C.
  elegans." **CC-BY-4.0, 113 subjects, 4.07 TB.** Single-neuron **optogenetic activation of identified
  neurons + simultaneous whole-brain GCaMP** (~10,438 stim pairs, NeuroPAL identity). **The interventional
  resource.** Processed companion: `github.com/leiferlab/pumpprobe` (Funatlas kernels), FunCoNN.
- **DANDI 000981** — chemosensory stim, both sexes, CC-BY (sensory, not named-neuron) — 2nd interventional axis.
- **DANDI 000776** — Atanas/Flavell 2023 *Cell*, 38 worms whole-brain + behavior, CC-BY — **no interventions**.
- **Connectome:** Cook 2019 (complete synaptic + gap-junction, both sexes); **NeuroPAL** (deterministic
  cross-animal cell identity); OpenWorm `ConnectomeToolbox`. Extrasynaptic/aminergic: Bentley 2016.

## 3. C. elegans vs fruit-fly (OBRI prototype) — **C. elegans wins decisively**
| axis | C. elegans | Fruit fly (OBRI prototype) |
|---|---|---|
| Connectome completeness | **Complete** (synaptic + gap junction, both sexes) | Partial/region (hemibrain/FlyWire; AL for the prototype) |
| Whole-brain single-neuron recordings | **Yes** (Randi/Flavell/Kato), deterministic identity (NeuroPAL) | Region-specific 2-photon; no whole-brain single-ID |
| **Open systematic INTERVENTIONS + activity** | **Yes — DANDI 001075 optogenetic** | **None open** (de Bivort set is observational, batch+expression-confounded) |
| Cross-animal cell identity | **Yes (NeuroPAL)** | No (the individuality problem that sank R2/BIOREC) |
| Held-out causal-perturbation validation | **Executable today** | Not available |
| Behavior co-registered | Yes (000776; 001075 is immobilized) | Yes (preference) but confounded |
*Verdict: for a currently-executable, causally-validated reconstruction test, C. elegans is strictly better.*

## 4. Most important missing biological measurements
1. **Per-connection neurotransmitter/receptor identity co-registered with the same animals' function** —
   Deng's stated goal; OBRI's MMCOMBO01/MEASREQ gap; not in open data at same-animal resolution.
2. **The MEASREQ regime channel** — causal plasticity-induction × single-synapse release variance (still
   open-data-blocked; the sponsored-acquisition ask).
3. **Individual-specific molecular variation** co-registered with function (the individuality axis).
4. 001075 is **immobilized** (no simultaneous behavior during stim) → behavior-linked causal validation
   needs a future freely-moving optogenetic+behavior set.

## 5. Proposed multimodal reconstruction architecture
A **functional-connectivity-constrained twin** (the model-class PIVOT the evidence demands — NOT the
falsified linear-anatomy twin): nodes = NeuroPAL-identified neurons; edges initialized from the Cook
connectome + extrasynaptic prior, but **weights/sign/temporal kernel fit to the MEASURED functional
responses** (Randi Funatlas kernels); nonlinear/kernel dynamics; optional NT-identity layer. Separate
**[MEASURED]** (connectome topology, NeuroPAL identity, ΔF/F responses, stim identity) from **[INFERRED]**
(functional weights, kernels, unobserved states). Validated ONLY by **held-out causal-intervention
prediction** (§6), never by behavioral resemblance.

## 6. One executable experiment — **EXP-SNSR-01** (falsifiable biological endpoint)
**Held-out-IDENTITY optogenetic perturbation-response prediction on DANDI 001075.** Fit the
functional-connectivity twin on a training set of stimulated neuron identities; **predict the full ΔF/F
response (sign + amplitude + timing) evoked by stimulating IDENTITIES never seen in training** (144
identities present in ≥2 animals). **Falsifiable endpoint:** held-out causal-response prediction accuracy.
**Baselines (OBRI CELEGANS01 pre-registered):** stimulus-only, empirical response-library, 60-draw
degree-null ensemble, connectivity-randomized. **Controls:** animal identity/batch (within- vs
across-animal hold-out; cluster bootstrap over 113 subjects), measurement artifact (GCaMP model, NeuroPAL
conf ≥0.75, stim-neighbor co-activation), leakage (no tuning on held identities; pre-registered metric).
**The open question is MODEL-CLASS:** OBRI's linear-anatomy twin already FAILED (CELEGANS01: twin amp 0.074
< stimulus-only 0.129, n=29); EXP-SNSR-01 tests whether a **functional-connectivity / nonlinear-kernel**
class predicts held-out interventions where anatomy did not. Behavioral resemblance ≠ reconstruction.

## 7. Estimated compute & data
Full 001075 = 4.07 TB (do NOT bulk-download). **Use the processed `pumpprobe` Funatlas responses/kernels +
a per-neuron-pair response subset** (GB-scale, not TB). Twin fit = modest (CPU or 1 GPU; the dynamics are
low-D per neuron). Phased: (a) metadata + processed-kernel download + a readiness/leakage check (CPU,
cheap); (b) pre-register + adversarial review; (c) the held-out run (bounded). **No expensive sim before
(a)+(b) confirm the held-out biological validation is sound** — per directive.

## 8. Collaboration opportunities (prospective, OWNER-GATED — nothing drafted/sent)
- **Leifer lab** (001075 producers): data already open — **no contact needed** to run EXP-SNSR-01.
- **Davy Deng / Boyden lab:** strong *scientific-alignment* signal (same connectome-insufficient thesis;
  his compiler = our structure→physiology gap). **IF** his in-progress multimodal C. elegans ground-truth
  materializes and is shareable, it is exactly what OBRI lacks (§4.1). Flag for owner; do not contact.

## 9. Recommendation — **GO (MODIFY-scoped)**
**GO** to make C. elegans + DANDI 001075 OBRI's primary reconstruction-validation testbed and to run
**EXP-SNSR-01**, because it delivers the one thing the fly prototype cannot: a **held-out CAUSAL-intervention
biological endpoint on open, verified, licensed data**, executable now. **MODIFY:** the model class must be
functional-connectivity/nonlinear (the linear-anatomy twin is already falsified — do not re-run it), and the
run is gated behind a readiness/leakage check → pre-registration → independent adversarial review (R2-level
rigor), with the honest prior that even this class may not fully predict held-out interventions (a bounded,
informative negative is a valid outcome, consistent with Randi's own "signal is in functional, not
anatomical, connectivity"). **NO-GO on:** bulk 4 TB download; any expensive sim before the readiness/leakage
check; treating behavioral resemblance as validation; external outreach. **Owner decisions:** (i) approve
pursuing EXP-SNSR-01 as the Track-E primary; (ii) note the Deng/Boyden collaboration as a prospective,
owner-gated option for the missing multimodal layer.

*Fly prototype + SNN engineering tracks continue unchanged. Reuse: CELEGANS00/01/02, MMCOMBO01, MEASREQ,
checkpoint/identifiability. Preserve negatives; adversarial review of any consequential positive.*
