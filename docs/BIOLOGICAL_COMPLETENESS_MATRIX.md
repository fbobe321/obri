# Biological Completeness Matrix — reconstructing an individual neuron/mind

**Document type:** Evidence / uncertainty inventory (systematic matrix) · **Track:** B (Cellular fidelity) · **Workstream:** D (PRD v1.3)
**Created:** 2026-11-07 · **Author:** OBRI (Project V) (drafted with Claude Opus 4.8)
**Status:** structured synthesis of existing Project V work. No simulations were run to produce this document. It does not assert new results; it inventories them.

---

## 0. Purpose and how to read this

This matrix is a **systematic inventory of the biological state** that may need to be
*measured, inferred, or simulated* to faithfully reconstruct an **individual** neuron (and,
by extension, an individual mind) — the north star being **non-destructive human
uploading**. It is deliberately scoped as an **evidence-and-uncertainty inventory**, not a
fidelity claim (see §15a).

It is grounded in, and must not contradict, the following Project V documents; each row
cross-checks against them:

- `docs/NEURON_MECHANISM_INVENTORY.md` — L1–L5 mechanism inventory and human-data honesty.
- `docs/GN1_SPEC.md`, `docs/NEURON_ENGINE.md`, `docs/GN2_SPIKE_TIMING.md` — electrical engine spec, status, and the spike-timing ceiling.
- `docs/SYNAPSE_ENGINE.md`, `docs/SYNAPSE_MEASUREMENTS.md`, `docs/CHEMICAL_SYNAPSE_DATASETS.md` — chemical-synapse engine, measured human short-term plasticity, and the dataset-gap inventory.
- `docs/GN1_0_VALIDATION.md` + `data-manifests/track_b_cellular.yaml` — the acquired human morphology/ephys reference and first validation.
- `projectv/uncertainty/ledger.py`, `projectv/experiments/scorecard.py` — the evidence vocabularies.

### The two vocabularies used in every row

**Implementation status in Project V** (column 2) — one of exactly three, cross-checked
against the repo:

- **implemented & measured-validated** — code exists *and* a headline metric is validated against a living-organism recording (`biological_recording`/`biological_behavior`).
- **implemented, simulation-only** — code exists, but validation is against literature/another model (`reference_simulation`/`inferred_equivalence`/`unvalidated_assumption`), or against no biological measurement yet.
- **not implemented** — no mechanism in the codebase (data may still have been acquired; noted where so).

**Validation level** (column 4) — the PRD v1.3 §6 four-level quality vocabulary
(`scorecard.EVIDENCE_QUALITY`), which collapses the 7 `VALIDATION_TARGETS`:

| Level | Backed by |
|---|---|
| `measured_biological` | agreement with a living organism (`biological_recording` / `biological_behavior`) |
| `simulator_agreement` | agreement with another model (`reference_simulation` / `held_out_simulation`) |
| `inferred_equivalence` | inferred to match biology from data, not directly measured |
| `unvalidated_assumption` | asserted from literature/choice, or no check at all (`none`) |

The ledger's parameter-level scale (`MEASURED` > `INFERRED` > `SIMULATED` > `HYPOTHETICAL`,
`ledger.Provenance`) is used in the source/uncertainty columns, with the project's standing
rule enforced: **cross-species (rodent/NHP/hiPSC-model) priors are `INFERRED`, never
`MEASURED`**, and human microscopic parameters are almost always `INFERRED` even where human
*emergent* behavior is `MEASURED`.

**Measurability class** (column 7) — oriented to the non-destructive north star:

- **directly measurable** — observable today with an established modality (though often only *invasively*: patch-clamp, slice, fixed tissue). The flag in-cell notes whether that modality is non-destructive.
- **inferable** — not observed directly, but constrainable from other measurements (e.g. channel densities fit to emergent f–I).
- **currently unobserved at required resolution** — no modality resolves it in an individual living human at the needed spatial/temporal scale, *especially non-destructively*.

A compact color key for status, reused below: **[MV]** measured-validated · **[SIM]**
implemented simulation-only · **[NI]** not implemented.

---

## 1. Cell morphology & compartmental structure (L1)

| Mechanism | Biological role | Status in Project V | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Dendritic/axonal/somatic morphology (cable geometry) | Sets passive attenuation, compartmentalization, integration | **[SIM] acquired, not simulated** — real human SWC downloaded (Allen specimen 508279351, 10,529 pts; `track_b_cellular.yaml`), but the baseline **lumps it into a single compartment**; multicompartment simulation deferred to G-N1.2 (`GN1_0_VALIDATION.md` §6) | SWC reconstruction **MEASURED** from one human cell (Allen); human-specific compartmentalization findings (Beaulieu-Laroche 2018/2021) — human | `measured_biological` for the geometry *data*; **no validated simulation** of it yet | structure quasi-static; remodeling hours–days | Morphology-function link strong but **not yet exercised** in-model; one cell only | Reconstruction is **directly measurable** but **destructively** (fixed/sliced tissue, filled cell). In vivo non-destructive morphology at dendritic resolution in human: **currently unobserved** |
| Passive properties (Cm, g_leak/E_leak, Ra) | Charge spread, resting potential, τ_m | **[MV]** passive fit reproduces human Rin/Vrest/τ_m within ~3% (`GN1_0_VALIDATION.md` §3; `NEURON_ENGINE.md`) | Rin, Vrest, τ_m **MEASURED** in human (Allen summary + DANDI 000023) | `measured_biological` (subthreshold, tested conditions) | ms (τ_m) | Cm contested in human dendrites; Ra rarely measured, fit | Emergent passive props **directly measurable** (patch-clamp, invasive). Non-destructive: unobserved at single-cell resolution |
| Myelin / nodal geometry | Saltatory conduction, conduction delay | **[NI]** (inventory: lump as delay) | Partially characterized — human sparse | `unvalidated_assumption` | ms | Single-cell impact minor unless axonal timing targeted | Inferable; non-destructive in-cell: unobserved |

---

## 2. Neuron type & neurotransmitter identity (L3)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Cell-type identity (e+/e−, layer, e/i class) | Determines channel/receptor complement and connectivity rules | **[SIM]** used as a label/preset (`glutamatergic`/`gabaergic` presets, `synapses/chemical.py`); human MTG pairs carry class/layer labels (`SYNAPSE_MEASUREMENTS.md`) | Class/layer labels **MEASURED** in human MTG (Allen) | `measured_biological` (the label); `inferred_equivalence` (its mechanistic consequences) | stable | Type taxonomy itself is unsettled (transcriptomic vs morpho-electric) | **Inferable** from morphology/ephys non-destructively in principle; ground-truth type is destructive (Patch-seq, transcriptomics) |
| Neurotransmitter identity | Excitatory vs inhibitory signaling | **[SIM]** inferred from cell type (preset) | Ledger marks `neurotransmitter` **observation-sensitive**: `MEASURED` only with a source, else `INFERRED` (`ledger.py`) | `inferred_equivalence` | stable | Co-transmission, neuropeptides ignored | **Inferable** from type; direct ID destructive (IHC, Patch-seq). Non-destructive single-cell: unobserved |

---

## 3. Ion-channel distribution & gating (L2)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Na_v (transient + persistent) | AP upstroke; subthreshold boost | **[SIM]** HH channels exist (NEURON backend); squid-HH set fails to generalize (depolarization block, `GN1_0_VALIDATION.md` §3; HH worst in EXP-N02) | Gating **INFERRED** (rodent/squid/expression); human **AP waveform MEASURED** | `inferred_equivalence` (kinetics); emergent AP `measured_biological` | sub-ms–ms | **Human kinetics not measured**; fitting + kinetics issue, not model inferiority (`NEURON_ENGINE.md` §3) | Densities/gating **currently unobserved** non-destructively; **inferable** from emergent f–I/AP via BluePyOpt |
| K_v families (Kv3 delayed-rectifier, Kv4/A-type, Kv7/I_M, K_Pst) | Repolarization, fast spiking, **adaptation** | **[SIM]** inventory-specified; I_M/SK identified as the missing adaptation machinery (not yet in baseline, `GN1_0_VALIDATION.md` §4) | **INFERRED** (Hay 2011 rat prior); human adaptation index **MEASURED** (Allen) | `inferred_equivalence`; adaptation target `measured_biological` | ms–100s ms | Human channel densities unmeasured | Same as Na_v — unobserved directly, inferable from emergent behavior |
| Ca_v (HVA L/N/P/Q; LVA/T-type) | Ca influx, dendritic Ca spikes | **[NI]** (lumped at most; no validated Ca engine) | Human dendritic Ca spikes **MEASURED** (Gidon, Beaulieu-Laroche); subtype densities **INFERRED** | `inferred_equivalence` | ms | Per-subtype densities human-sparse | Unobserved directly non-destructively; inferable |
| HCN / I_h | Sag, resonance; **human-distinct** (reduced dendritic density) | **[SIM]** inventory core; sag is a G-N1.1 metric | Sag **MEASURED** in human; reduced dendritic I_h **MEASURED** (Beaulieu-Laroche; eNeuro 2023) — human | `inferred_equivalence` (kinetics); sag `measured_biological` | 10s–100s ms | Kinetics inferred; the human→rodent difference is real | Sag directly measurable (invasive); channel density unobserved non-destructively |
| Ca-activated K (SK, BK) | Medium/fast AHP; Ca-dependent adaptation | **[NI]** (SK flagged as provisional add if adaptation fails) | **INFERRED** (rodent) | `inferred_equivalence` | ms–100s ms | Couples L3 Ca → adaptation; load-bearing uncertain | Unobserved directly; inferable |

---

## 4. Receptor identity / density / location (L3)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| AMPA | Fast excitatory current | **[SIM]** `receptors.py` dual-exp conductance; EPSP 0.81 mV (`SYNAPSE_ENGINE.md`) | Human kinetics **INFERRED**; no isolated human receptor-current dataset (`CHEMICAL_SYNAPSE_DATASETS.md` cat. 2 = GAP) | `inferred_equivalence` | ~ms | Isolated human AMPA kinetics absent | Voltage-clamp isolation is **directly measurable but destructive** (slice); non-destructive: unobserved |
| NMDA (+ Mg²⁺ block, Ca²⁺ perm.) | Coincidence detector; **main plasticity Ca source** | **[SIM]** Jahr-Stevens Mg block; ×12.6 current increase −70→+40 mV (`SYNAPSE_ENGINE.md`) | Mechanism established cross-species; human NMDA-spike behavior **MEASURED**; isolated kinetics **INFERRED** | `inferred_equivalence` (mechanism `simulator_agreement` internally) | ms–100s ms | Single most load-bearing receptor for L4; human isolation absent | As AMPA — destructive isolation; receptor density by PET is coarse, not synapse-resolution |
| GABA-A | Fast inhibition (Cl⁻) | **[SIM]** double-exp, outward current at −55 mV (`SYNAPSE_ENGINE.md`) | Human kinetics **INFERRED** | `inferred_equivalence` | ms | E_Cl, kinetics inferred | Destructive isolation; non-destructive: unobserved |
| GABA-B, mGluR (metabotropic) | Slow inhibition; modulatory IP3→Ca | **[NI]** (deferred) | **INFERRED**; human quant. sparse/absent | `unvalidated_assumption` | 100s ms–s | Quantitative role open in human | Unobserved non-destructively |
| Receptor **density & subcellular location** | Sets synaptic gain and plasticity readiness | **[NI]** (synapses are lumped conductances, not spatially resolved receptor pools) | No human synapse-resolution density map | `unvalidated_assumption` | stable (minutes on trafficking) | A core unknown for *individual* reconstruction | **Currently unobserved at required resolution** non-destructively (EM/IHC destructive; PET coarse) |

---

## 5. Synaptic strength & release dynamics (L3)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Quantal synaptic strength (PSP amplitude, kinetics) | Per-connection weight | **[MV]** curve-fit human PSP amp/rise/decay/latency reproduced; decay-τ 5.6–118 ms spanned (`SYNAPSE_MEASUREMENTS.md`, EXP-VF02) | **MEASURED** (Allen human MTG multipatch, n=14 connections) — human | `measured_biological` (fit to averaged real responses) | ms–100s ms | Small human n; single source; PPR is a scalar per connection | **Directly measurable** via paired/multipatch — **invasive/destructive** (slice). Non-destructive in human: unobserved |
| Release probability / vesicle pools (Tsodyks-Markram) | Dynamic Pr driving transmission | **[MV]** TM release model; fitted U 0.43–0.95, biologically plausible | **MEASURED** release summaries (Allen human); release machinery biochem mostly rodent | `measured_biological` (STP summaries) | ms–s | Nanodomain geometry inferred; strongly-depressing synapse pushed U to bound | Inferable from paired-patch trains (invasive); non-destructive: unobserved |

---

## 6. Short-term plasticity (L3) — **the strongest measured-validated chemistry**

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Facilitation/depression (Tsodyks-Markram) | Dynamic gain over a spike train | **[MV]** reproduces full measured human PPR range: **14/14 within 0.05, median error 0.0** (EXP-VF02); **held-out** 250 ms recovery predicted, single-pool TM median err 0.086 and beats two-pool in 15/20 (EXP-VF02b) | **MEASURED** human MTG PPR 0.28–1.38; STP trains (Allen) — human | `measured_biological` (incl. a genuine held-out recovery test) | ms–hundreds ms | Only **50 Hz / 250 ms** condition exists in the small DB; no multi-frequency, no raw per-pulse traces (`SYNAPSE_MEASUREMENTS.md`) | **Directly measurable** (paired-pulse/train, invasive slice). Non-destructive in human: unobserved |

---

## 7. Intracellular calcium & signaling (L3)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Ca²⁺ influx + single lumped pool (Hay CaDynamics style) | Master second messenger; plasticity trigger | **[NI]** NEURON+RxD environment exists and is smoke-tested (`GN1_0_VALIDATION.md`) but **no Ca engine validated**; no human Ca data | Human Ca microdomains **Insufficiently understood**; datasets rodent only (DANDI 000223 rat, 000336/000399 mouse) — rodent | `unvalidated_assumption` (→ `inferred_equivalence` if rodent priors used) | ms–s | Getting Ca right is the crux of L3 and prerequisite for L4 | Spine Ca imaging **directly measurable but invasive** (indicators, 2-photon); native-human at microdomain resolution **currently unobserved** |
| Ca buffering (calbindin, PV, calmodulin) | Shapes free-Ca transient | **[NI]** | Buffer IDs/concentrations human-sparse | `unvalidated_assumption` | ms–s | Cell-type dependent | Unobserved directly non-destructively; inferable |
| Signaling cascades (CaMKII, calcineurin, PKA/PKC) | Decode Ca → weight change / channel modulation | **[NI]** (inventory: abstract into Ca-based rule first) | Rich rodent/biochemical models; human quant. sparse | `unvalidated_assumption` | s–min | Implicitly captured by a Ca rule until it fails | Unobserved in living human; inferable |

---

## 8. Long-term plasticity — LTP / LTD / STDP (L4)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Pair-based STDP | Timing-dependent weight change | **[SIM]** `plasticity.py` eligibility-trace STDP; asymmetric window, acquisition + retention demo (EXP-VF03) | Literature rule; **no native-human LTP/LTD/STDP dataset** (`CHEMICAL_SYNAPSE_DATASETS.md` cat. 5 = GAP; rodent/hiPSC only) | `simulator_agreement` (rule demo); human = **`unvalidated_assumption`** | induction ms (timing); expression min–h/days | **Riskiest cross-species transfer** in the whole program | Induction protocols **invasive/destructive**; non-destructive human: **currently unobserved** |
| Calcium-based plasticity (Graupner-Brunel / Chindemi) | Unify STDP + rate + pattern via Ca thresholds | **[SIM]** compared vs pair-STDP (EXP-P01) | **Negative finding:** with literature params **neither rule reproduces rodent (Sjöström 2001) frequency dependence** | `simulator_agreement`; human `unvalidated_assumption` | min–h | Frequency-dependent plasticity **not automatic**; needs params + data we lack for human | Rides L3 Ca (itself unobserved in human); inferable only once Ca is |
| Homeostatic scaling / metaplasticity (BCM) | Slow normalization; stability over days | **[NI]** | Insufficiently understood in human | `unvalidated_assumption` | hours–days | Key to *long-term adaptation* but late on ladder | Unobserved at required resolution non-destructively |

---

## 9. Structural synaptic changes (L4/L5)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Spine formation/elimination, bouton remodeling | Structural substrate of long-term memory | **[NI]** scorecard `structural_fidelity.remodeling` = *not measured* (`scorecard.py`) | In-vivo 2-photon remodeling is **rodent**; native human absent | `unvalidated_assumption` | minutes–days | Whether structure or weight carries durable memory is unresolved | Longitudinal synapse-resolution imaging **currently unobserved** in living human non-destructively |

---

## 10. Neuromodulatory state (L3)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Neuromodulators (ACh, DA, 5-HT, NE) & receptor state | Set gain, plasticity gating, excitability; part of moment-to-moment "state" | **[NI]** scorecard `chemical_fidelity.neuromodulation` = *not measured*; no module | Diffuse-system modulation; human single-neuron state unmeasured | `unvalidated_assumption` | s–min (tonic longer) | A major axis of *individual state* omitted entirely | PET/microdialysis are **coarse**; single-neuron modulatory state **currently unobserved** non-destructively |

---

## 11. Metabolic / organelle influences (L5) — backlog V-021

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Na⁺/K⁺-ATPase load & ATP budget | Caps sustainable firing; energy-limited adaptation | **[NI]** (deferred to G-N1.5) | Attwell-Laughlin budgets are **rodent/theoretical** | `unvalidated_assumption` | s–min | Could explain long-timescale adaptation | fMRI/PET are population proxies; single-neuron ATP **currently unobserved** |
| Mitochondria (ATP + Ca buffering) | Strongest V-021 candidate for real functional significance | **[NI]** | Insufficiently understood as an electrophysiological element in human | `unvalidated_assumption` | s–min | May matter via Ca + energy coupling | Unobserved at required resolution non-destructively |
| ER / IP3R / RyR stores | Intracellular Ca release, Ca waves | **[NI]** | IP3R dynamics mostly non-human | `unvalidated_assumption` | ms–s | "Neuron within a neuron" hypothesis unresolved | Unobserved non-destructively |
| Ribosomes / local protein synthesis, UPS turnover, axonal transport, autophagy | Set effective channel/receptor densities over time; late-LTP | **[NI]** (inventory: likely omit until a held-out failure demands) | Insufficiently understood quantitatively in human | `unvalidated_assumption` | min–days | V-021 working answer: safely omitted for the electrical core | Unobserved non-destructively |

---

## 12. Glial & extracellular interactions (beyond a single neuron)

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Astrocyte coupling, lactate shuttle (ANLS), K⁺/glutamate buffering, extracellular space | Modulate transmission, metabolism, excitability | **[NI]** (out of single-neuron scope; inventory §9 flags ANLS contested) | Human in vivo sparse/contested | `unvalidated_assumption` | s–min | Debated even in rodent | **Currently unobserved** at required resolution non-destructively in human |

---

## 13. Persistent state potentially encoding memory

| Mechanism | Biological role | Status | Source evidence (human/rodent) | Validation level | Timescale | Uncertainty | Measurability class |
|---|---|---|---|---|---|---|---|
| Synaptic weight set (checkpointed) | Candidate memory substrate | **[SIM]** exact checkpoint continuation / restore; weights stable across silent gaps (EXP-VF03, EXP-S01) | This is **engineering `state_fidelity`** (exact bit-restore), **not** a biological-memory validation | `simulator_agreement` (checkpoint); biological encoding `unvalidated_assumption` | seconds–lifetime | Exact restore proves *simulator* determinism, **not** that weights are where the memory lives | The persistent biological substrate of an individual's memory is **currently unobserved** non-destructively — the crux unknown for uploading |
| Bistable molecular switches (CaMKII), structural state | Durable storage beyond electrical activity | **[NI]** | Rodent/biochemical | `unvalidated_assumption` | h–lifetime | Which variable is the "engram" is open | Unobserved non-destructively |

---

## 14. Status roll-up (what the matrix actually finds)

| Implementation status | Mechanisms |
|---|---|
| **implemented & measured-validated** (`measured_biological`) | **Short-term plasticity** (human PPR 14/14 + held-out recovery); **passive/emergent electrical** behavior within tested conditions (Rin/τ_m/Vrest; AP waveform; spike *count*; adaptation as a measured target); **quantal synaptic strength & TM release** (human MTG fits) |
| **implemented, simulation-only** (`simulator_agreement`/`inferred_equivalence`) | AMPA/NMDA/GABA-A **receptor mechanisms**; **HH ion channels** (kinetics inferred; squid-HH fails to generalize); **pair-STDP and Ca-based LTP/LTD rules** (and the negative EXP-P01 finding); **checkpointed weight state** |
| **acquired but not simulated** | **Morphology** (real human SWC in hand; single-compartment baseline lumps it) |
| **not implemented** (`unvalidated_assumption`) | Explicit **intracellular Ca engine & buffers**; **signaling cascades**; **receptor density/location**; **structural synaptic remodeling**; **neuromodulatory state**; **metabolism/ATP & organelles (V-021)**; **glia/extracellular**; biological **persistent-memory substrate** |

**One honest headline:** spike *counts* are reproducible and predictable; spike *timing* is
partly irreducible (bio-vs-bio ceiling ≈0.32 Γ @4 ms; AdEx reaches ~45% of it — `GN2_SPIKE_TIMING.md`),
so timing targets must be reported **relative to the biological ceiling**, not as raw Γ.

---

## 15. Closing judgments

### 15a. What this matrix does NOT establish

This is an **evidence/uncertainty inventory, not proof of whole-brain fidelity.** An
extensive, well-populated checklist does not demonstrate that a reconstructed neuron — let
alone a mind — is faithful. Specifically:

- **Breadth ≠ depth.** Listing thirteen mechanism families, most marked *not implemented* or
  *simulation-only*, is a map of what is missing as much as what is present.
- **Within-condition validation ≠ predictive fidelity under unseen conditions.** The
  measured-validated rows (STP, passive electrical) are validated against *averaged* or
  *single-condition* human data (e.g. **one** 50 Hz STP condition; summary ephys features),
  not the full combined-condition, adaptation-over-time test that G-N1.6 demands.
- **Simulator agreement is not biology.** Receptor and plasticity mechanisms reproduce
  *literature behavior*; per `scorecard.validation_banner()`, that is explicitly **not**
  agreement with a living organism.
- **Single cell, single source.** Human electrical data = DANDI 000023; human synaptic data =
  Allen MTG (small n). Cross-cell, cross-type, cross-individual variability is untested.
- **No module exists** for neuromodulation, metabolism, glia, structural remodeling, or a
  biological memory substrate — so the matrix cannot speak to whether an individual's *mind*
  (which plausibly lives partly in those) is captured at all.
- **Completeness of the list itself is unproven.** The complexity ladder (G-N1 §3) adds
  mechanisms only when a held-out failure forces it; the matrix may be missing mechanisms
  not yet implicated.

### 15b. Ranked: measurements/validations that would most reduce reconstruction uncertainty

Ranked by expected uncertainty reduction for **faithful individual-neuron** reconstruction:

1. **Human ion-channel kinetics + densities** (trace-level multi-objective fit, BluePyOpt against per-sweep Allen NWB on the real morphology). The single biggest `INFERRED`→constrained move; it is the identified residual-model gap for spike timing (`GN2_SPIKE_TIMING.md` §diagnosis, `NEURON_ENGINE.md` §7).
2. **Native-human LTP/LTD/STDP induction data.** The riskiest cross-species transfer and the sole gating gap for learning/memory fidelity (`CHEMICAL_SYNAPSE_DATASETS.md` cat. 5). Without it, all L4 claims stay `unvalidated_assumption` for human.
3. **Native-human intracellular Ca²⁺ dynamics** (spine/microdomain imaging with stimulation). Prerequisite for *any* principled L4 — the Ca signal is what the plasticity rule reads.
4. **Multi-frequency / per-pulse human short-term-plasticity traces** (full Allen DB). Upgrades the strongest existing result from a single-condition check to a true multi-frequency held-out prediction.
5. **Isolated human receptor currents** (voltage-clamp AMPA/NMDA/GABA kinetics). Moves receptors off `inferred_equivalence`.
6. **Receptor density & subcellular location per synapse**, and **structural synaptic state** — the parameters that most plausibly encode an *individual's* memory and are entirely unimplemented.
7. **Neuromodulatory state** of the individual cell — a whole omitted axis of moment-to-moment identity.
8. **Per-neuron metabolic/mitochondrial state (V-021)** — needed only to explain long-timescale/energy-limited adaptation, but the strongest organelle candidate for genuine functional significance.

### 15c. Non-destructive obtainability of the top items

The north star is **non-destructive human uploading**. Against that bar:

| Rank | Measurement | Non-destructive today? | Reality |
|---|---|---|---|
| 1 | Channel kinetics/densities | **No — destructive/invasive** (patch-clamp, slice) for ground truth | But **inferable** non-destructively *if* an emergent read-out existed; currently emergent data are themselves invasive |
| 2 | Human LTP/LTD/STDP | **No — invasive induction** (slice/organoid) | No native-human non-destructive route exists; hiPSC assembloids are a destructive *model* |
| 3 | Intracellular Ca²⁺ | **No — invasive** (indicators, 2-photon) | Microdomain resolution in living human: **currently unobserved** by any modality |
| 4 | Multi-frequency human STP | **No — invasive** paired/multipatch | Requires live slice |
| 5 | Isolated receptor currents | **No — invasive** voltage-clamp | — |
| 6 | Receptor density/location; structural synaptic state | **Partly, coarsely** — PET (receptor density, low res); **structure not at synapse resolution** in vivo | True synapse-resolution requires destructive EM/IHC → **currently unobserved non-destructively** |
| 7 | Neuromodulatory state | **Partly, coarsely** — PET/microdialysis at tissue scale | Single-neuron state **unobserved** non-destructively |
| 8 | Metabolic/mitochondrial state | **Partly, coarsely** — fMRI/PET population proxies | Single-neuron ATP/organelle state **unobserved** |

**Bottom line for the north star:** essentially **none** of the highest-value measurements is
currently obtainable at the required single-neuron resolution **non-destructively** in a
living human. The project's measured-validated footing rests on **invasively** acquired human
slice/patch data (Allen, DANDI). Closing the individual-reconstruction uncertainty with
*today's* modalities implies destructive or invasive access; a genuinely non-destructive path
would require either new modalities or validated **inference** from non-destructively
observable emergent signals — which is itself unproven and is the deepest open problem the
matrix exposes.

---

## Sources (grounding, not a literature review)

Project V internal: `docs/NEURON_MECHANISM_INVENTORY.md`, `docs/GN1_SPEC.md`,
`docs/NEURON_ENGINE.md`, `docs/GN2_SPIKE_TIMING.md`, `docs/SYNAPSE_ENGINE.md`,
`docs/SYNAPSE_MEASUREMENTS.md`, `docs/CHEMICAL_SYNAPSE_DATASETS.md`,
`docs/GN1_0_VALIDATION.md`, `data-manifests/track_b_cellular.yaml`,
`projectv/uncertainty/ledger.py`, `projectv/experiments/scorecard.py`.
External datasets as cited in those docs: Allen Cell Types Database, Allen Synaptic
Physiology (aisynphys, human MTG), DANDI 000023 (human Patch-seq), and the rodent/hiPSC sets
inventoried in `CHEMICAL_SYNAPSE_DATASETS.md`.

---

## Addendum (2026-11-07) — What must be measured to reconstruct a *synaptic state*

Derived from the measured-human experiments EXP-VF01/VF01b/VF01c, V-038
(`docs/SYNAPSE_IDENTIFIABILITY.md`), and EXP-P01b (`docs/PLASTICITY_VALIDATION.md`).
This is an **evidence/uncertainty inventory for a single synapse**, not a claim
of whole-brain fidelity.

| Synaptic property | Identifiable from | Measurement actually required | Status |
|---|---|---|---|
| Release probability U / initial strength | multi-frequency induction | ≥2 stimulation frequencies, ~8–16 trials each | identifiable (measured-validated, human STP) |
| Frequency-scaling of depression | multi-frequency trains | 10–100 Hz trains | identifiable (chemistry beats fixed for higher-freq held-out) |
| Depression **recovery timescale τ_d** | recovery-interval protocol | variable post-train delays (NOT more frequencies/trials) | **NOT identifiable from induction alone** |
| Facilitation vs depression regime | low + high frequency | ≥2 frequencies spanning the regime | identifiable |
| Receptor identity / isolated currents | voltage-clamp of isolated AMPA/NMDA/GABA | pharmacology / Mg-dependence protocols | not tested (needs isolated-current data) |
| Long-term plasticity (LTP/LTD/STDP) | pairing freq × timing | induction + long-term follow-up | mechanism (calcium) reproduces rodent; **no human data** |
| Quantal parameters (n sites, q) | variance/failure analysis | many trials + failure statistics | partially (aisynphys model params) |

**Headline requirements for faithful synapse identification:** (1) multiple
stimulation frequencies; (2) a separate recovery-interval protocol for τ_d;
(3) ~8–16 trials/condition (precision plateau); (4) voltage-clamp isolated
currents for receptor identity; (5) for learning/memory state, long-term
plasticity induction data — which **does not exist for human synapses**.

**Residual model-error floor (~0.21 held-out):** even with adequate data, the
single-timescale TM leaves unexplained variance — some synaptic behaviour is not
captured by this model class. More *data* cannot fix this; a better-justified
*mechanism* might (but two-pool did not — added parameters alone are not the answer).

**Non-destructive gap (stated precisely):** every requirement above is met
*today* only by **invasive paired patch-clamp in slices**. This establishes that
**existing non-destructive technologies cannot provide the comprehensive
individual-synapse characterization our *current* reconstruction approach
requires** — it does NOT establish that such measurement is *fundamentally*
impossible non-destructively. Whether a future non-destructive modality (or a
reconstruction approach needing less per-synapse data) could close this gap is an
open long-term research question, not a settled limit — the central tension for
the non-destructive-uploading north star.

## Addendum (2026-11-08, PRD v1.4) — individual-neuron functional reconstruction

From EXP-NF01/NF03 on human neuron 676839274 (held-out stimulation; biological
repeatability ceilings). This is the NEURON-level analogue of the synapse matrix:
which functional properties are predictable, and what must be measured.

| Neuronal property | Predictable from step data? | Measurement actually required | Status / evidence |
|---|---|---|---|
| Subthreshold Vm (novel naturalistic input) | yes, well | passive fit from subthreshold steps | passive corr 0.999, RMSE 1.77 mV — **8.6× above 0.206 mV bio noise floor** → missing active subthreshold conductances |
| Spike **count**, in-range | yes, but a lookup beats mechanism | dense amplitude ladder | nearest-amp err 1.0 < AdEx 4.0; counts reproducible (CV 0.014) → count errors are model error |
| Spike **timing**, sustained firing | partly — biologically capped | repeated identical sweeps (to get the ceiling) | model Γ 0.05–0.09 < **ceiling Γ 0.273** (neuron itself only partly reproducible) |
| Spike **timing**, brief strong stimulus | in principle yes (deterministic) | precise brief-pulse repeats | **bio Γ = 1.0** (triple-pulse) → failures here would be pure model error |
| Firing-rate **adaptation** | yes, when properly fit | sustained steps + within-sweep ISI | bio ISI-adapt 0.70 ≈ **AdEx 0.73** — captured once fit with differential evolution; the earlier "0.22" was a FITTING ARTIFACT (gradient fit stalled on the integer-count objective) |
| Response to **out-of-range / ramp** input | no (persists after fitting) | ramp / accommodation-probing recordings | LIF/AdEx over-fire ~45× (23 Hz vs 0.5 Hz) even when adaptation is well fit; an adaptive-threshold mechanism fit to steps does NOT close it (V-043) → ramp accommodation **not identifiable from step data** |

**Headline requirements for faithful single-neuron functional reconstruction:**
(1) subthreshold steps (passive) **and** a mechanism for active subthreshold
conductances (the residual implicates a voltage-dependent outward conductance);
(2) an accommodation mechanism for strong/ramp input — AND training data that
constrains it (V-043: accommodation is not identifiable from step data alone);
(3) the **per-protocol biological repeatability ceiling** (from identical
repeats) — timing predictability is protocol-dependent (Γ 0.27 sustained vs 1.0
brief), so the ceiling must be measured before attributing a timing error to the
model; (4) genuinely held-out *stimulus classes*, since in-range interpolation
hides the lack of mechanism; (5) **proper fitting** — a derivative-free fit, not
a gradient fit of the discontinuous spike-count objective.

**Model-gap summary (corrected after proper fitting):** the passive/LIF/AdEx
ladder captures subthreshold voltage, in-range counts AND **adaptation** (the
earlier adaptation gap was a fitting artifact). The remaining real gaps are
(a) active subthreshold conductances (8× noise floor) and (b) ramp/strong-input
accommodation — and (b) is an **identifiability** problem as much as a mechanism
one: a candidate accommodation mechanism (V-043) cannot be constrained from the
step data available, so closing it needs accommodation-probing recordings.
