# OBRI v0.1 — Scientific Findings (reviewed-claims summary)

**Lead note (read first).** Every claim below is **scoped, evidence-tagged, and independently
reviewed**. **Negatives are preserved** — two of the five registered claims are negative results,
kept because they are informative. OBRI makes **no** claim of reconstruction, identity, or
consciousness; "individual-specificity persistence" is a *necessary condition* for individual
reconstruction, not reconstruction itself. All mechanistic (`E3`) results are synthetic; biological
results are held-out *prediction* (often summary-level), not mechanistic validation.

This document summarizes the registered claims in the machine-readable registry
[`../experiments/data_acquisition/claims_to_register.json`](../experiments/data_acquisition/claims_to_register.json).
To trace any claim to its result doc, dataset id, and public source, follow the recipe in
[`../AGENTS.md`](../AGENTS.md) §3. Dataset provenance lives in
[`../data-manifests/`](../data-manifests) and
[`../experiments/data_acquisition/datasets_to_register.json`](../experiments/data_acquisition/datasets_to_register.json).

| Claim id | Polarity | Maturity | Evidence class | Independent review |
|---|---|---|---|---|
| CLM-INDIV-SPECIFICITY-R2-CONFIRMED | positive (confirmed) | confirmed, within-dataset (multi-subject) | held-out identity-persistence analysis | adversarial review **GO** |
| CLM-NEURON-ALLACTIVE-RECON-CONFIRMED | positive | reviewed, confirmed | held-out biological prediction | **GO-with-qualification** |
| CLM-SYNPHYS-RECOVERY-RECON | positive | reviewed | held-out biological prediction | **GO** |
| CLM-NEURON-RECON-INDIV-NEGATIVE | negative | reviewed | held-out biological prediction | **NO-GO** on the strong positive (negative confirmed) |
| CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE | negative | reviewed (negative) | held-out biological prediction | **GO-with-qualification** (negative conclusive-within-readout) |

---

## 1. CLM-INDIV-SPECIFICITY-R2-CONFIRMED — individual tuning-fingerprint persistence
- **Polarity / maturity:** positive, **CONFIRMED within one dataset** (multi-subject replication).
- **What is claimed:** head-direction tuning *fingerprints* in anterodorsal-thalamus cells are
  individually specific and persist across sessions (~weeks) enough to re-identify tracked cells
  above a pre-committed, PD-matched, HD-shuffle-controlled floor. Established via a 5-stage
  pre-registered progression ending in an **out-of-sample confirmation** on a score-blind subject
  (rule frozen before scoring) and replicated across **5 subjects within DANDI:001676**.
- **Evidence:** `experiments/EXP-LONGITUDINAL-INDIV/R2_FRESH_RESULT.md` (+ `R2_FRESH_REVIEW.md`,
  `R2_BROADEN_RESULT.md`). Dataset **DANDI:001676** (chronic 1P calcium, ADn head-direction cells,
  CC-BY-4.0).
- **Independent review:** mandatory adversarial review **PASSED (GO)** — freeze-before-score,
  scorer byte-identity, subject independence, rule fairness, and leakage all verified.
- **Scope / limitations:** ONE dataset / ONE region (ADn) / ONE modality (1P calcium); the within-
  subject cohorts are a robustness check, not independent replicates. **Cross-dataset generality is
  NOT confirmed** (see §1a). This is identity *persistence* — a necessary condition for individual
  reconstruction — **not** reconstruction, identity, or consciousness.

### 1a. Cross-dataset (DANDI:001431): tested → downgraded (preserved honest negative on generality)
- The attempted generalization to a deliberately different dataset (extracellular ephys / mouse V1 /
  orientation) **failed independent adversarial review (NO-GO / downgrade)**. Under the decisive
  rate-matched-distractor control, the rate-normalized tuning-**shape** fingerprint **fails the
  confirmation floor** at every band; cross-day identity there is **mainly mean-firing-rate-carried**,
  with only a small residual (~1.6–2.0×) shape signal. Recorded as **PARTIAL / rate-carried — NOT
  confirmed general** ([`../experiments/EXP-LONGITUDINAL-INDIV/R2_CROSSDATASET_INDREVIEW.md`](../experiments/EXP-LONGITUDINAL-INDIV/R2_CROSSDATASET_INDREVIEW.md)).
  Integrity checks (freeze-before-score, byte-identical gates, exact reproduction) all passed. The
  original result doc retains its pre-review verdict text **under a SUPERSEDED banner** so the
  downgrade is visible, not erased. Blanket "general" is **not** supported.

## 2. CLM-NEURON-ALLACTIVE-RECON-CONFIRMED — biophysical model-class reconstruction
- **Polarity / maturity:** positive, reviewed & confirmed (pre-registered out-of-sample).
- **What is claimed:** on 11 new Allen mouse-cortical cells (disjoint from discovery/held sets), the
  all-active multi-compartment biophysical **model class** out-reconstructs a reduced
  single-compartment AdEx on held-out frozen-noise spike timing (Γ, Δ=3 ms): pre-registered primary
  non-Htr3a mean ΔΓ **+0.152**, 95% CI **[+0.061, +0.263]**, 10/11 positive; survives a
  long-square-refit-matched control and a population-template control.
- **Evidence:** `experiments/EXP-NEURON-RECON/allactive/CONFIRM_RESULT.md` (+ `CONFIRM_PREREG.md`,
  `CONFIRM_REVIEW.md`, `REFIT_CONTROL_RESULT.md`). Allen Cell Types.
- **Independent review:** adversarial review **GO-with-qualification** — every pre-registered number
  reproduced, cell sets disjoint, no test leakage, control fair.
- **Scope / limitations:** **model-class / morphology fidelity, NOT individual specificity**
  (individual specificity 0%); timing-Γ only; 11/19 per-cell deltas below the individual MDE, so the
  claim-bearing signal is subgroup-directional. **Bounded: protocol-specific** — a companion test
  (`B2GEN_RESULT.md`) shows it does **not** generalize cross-protocol; the in-regime advantage is
  largely excitability/absolute-rheobase.

## 3. CLM-SYNPHYS-RECOVERY-RECON — short-term-plasticity recovery payoff (bounded positive)
- **Polarity / maturity:** positive, reviewed (aggregate, scoped).
- **What is claimed:** per-connection measured short-term plasticity, fit as a Tsodyks–Markram model
  on one stimulation regime, carries a small but experiment-cluster-robust held-out **reconstruction**
  payoff for the withheld 4 s recovery regime over the connection's own nearest raw measurement
  (full 12-pulse profile dRMSE median **+0.140** / mean **+0.243**, 95% CI **[+0.214, +0.277]**,
  CI-separated across 615 experiments); survives a zero-data-quantity-asymmetry control.
- **Evidence:** `experiments/EXP-CIRCUIT-RECON/BENCHMARK_RESULT.md` (+ `DESIGN.md`). Allen **SynPhys**
  r2.0 (`data-manifests/allen_synphys.yaml`), mammalian cortex.
- **Independent review:** result-review **GO**; corroborated by the reviewer's independently-run
  control.
- **Scope / limitations:** single-connection synaptic transmission only; **aggregate-level** (below
  each connection's own reliability floor for ~95% of connections); the win is **mostly per-pulse
  shape regularization**, not long-gap extrapolation; the **frequency axis is negative/underpowered**;
  mammalian only (does **not** transfer to *C. elegans*); no novelty on the TM machinery itself.
  Reconstruction ≠ function ≠ whole-system.

## 4. CLM-NEURON-RECON-INDIV-NEGATIVE — individual single-neuron timing is not reconstructable (preserved negative)
- **Polarity / maturity:** **negative**, reviewed.
- **What is claimed (as a negative):** an individual mouse cortical neuron's apparent own-fit-AdEx
  advantage over a within-cre-line population template on held-out spike timing (raw mean ΔΓ +0.066,
  8/9 cells) **does NOT survive an operating-point-matched control**: once each within-type donor is
  gain-rescaled to fire the recipient's own spike count on its rheobase-scaled stimulus, the advantage
  collapses to mean ΔΓ **−0.002** (95% CI [−0.036, +0.036], sign-test ns). **Extended** to the
  all-active multi-compartment model class (B1c) — the collapse holds there too (matched +0.030, CI
  includes 0, sign-p = 0.50).
- **Evidence:** `experiments/EXP-NEURON-RECON/CONTROL_RESULT.md`,
  `experiments/EXP-NEURON-RECON/BENCHMARK_RESULT.md`, `.../allactive/INDIV_RESULT.md`. Allen Cell Types.
- **Independent review:** adversarial review returned **NO-GO** on the strong positive (excitability/
  operating-point confound); the pre-stated matched control **confirmed the scoped negative**. No
  promotion.
- **Scope / limitations:** single-compartment somatic reduced-AdEx and all-active multi-compartment;
  frozen-noise spike timing near fitted drive. **Conclusion:** the individual single-neuron functional
  signal is **excitability / operating-point + cell type**, NOT reconstructable individual spike
  timing. Does not establish or refute individual timing at finer (e.g. richer multi-compartment)
  resolution — a deferred follow-up.

## 5. CLM-PYLORIC-CONNECTOME-SUFFICIENCY-NEGATIVE — connectome insufficiency for collective dynamics (preserved negative)
- **Polarity / maturity:** **negative**, reviewed (conclusive-within-readout).
- **What is claimed (as a negative):** the textbook-fixed crab pyloric connectome, given the rest of
  the circuit's observed state, reconstructs the canonical rhythm and the *average* neuromodulatory
  shift (beats a condition-mean, CI-separated on 2/4 held-out targets) **but FAILS the decisive
  shuffled-connectome null** — for the primary target ~**47%** of 200 topology/sign shuffles tie or
  beat the real wiring (the real connectome sits mid-distribution). So connectome-sufficiency does
  **not** extend to prep/condition-specific collective-dynamics deviation beyond generic triphasic
  coupling — a biological restatement of OBRI's convergent anatomy→function **binding gap**.
- **Evidence:** `experiments/EXP-CIRCUIT-RECON-MULTI/BENCHMARK_RESULT.md` (+ `DESIGN.md`,
  `RESULT_REVIEW.md`). Crab (*Cancer borealis*) STG pyloric CPG (Zenodo), 25 preps × 6 conditions.
- **Independent review:** result-review **GO-with-qualification**; pre-registration clean, all primary
  numbers reproduced, two independent nulls agree. Caught and corrected a 3/4→2/4 overcount
  (conservative direction) and a fold-leakage caveat.
- **Scope / limitations:** **instrument-limited** by a 3-node extracellular readout (small shuffle
  space) — the negative is **conclusive that the specific textbook wiring adds no identifiable payoff
  over generic coupling in this readout**, but is instrument-limited as evidence for general
  connectome-insufficiency; a richer (intracellular) readout is data-walled. Population-canonical (not
  per-prep) wiring; crustacean STG only.

---

### How to verify any of the above
1. Open [`../experiments/data_acquisition/claims_to_register.json`](../experiments/data_acquisition/claims_to_register.json)
   and read the claim's `statement`, `scope_caveats`, and `sources`.
2. Open each `sources[].path` result/review doc in the tree and read its frozen verdict.
3. Resolve the dataset id in `datasets_to_register.json` / `data-manifests/` to its public archive.

No claim in this release asserts reconstruction, identity, consciousness, or confirmed cross-dataset
generality. Scoped, evidence-tagged, independently reviewed — negatives included.
