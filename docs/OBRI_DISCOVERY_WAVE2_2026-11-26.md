# OBRI Broader-Discovery (Wave 2) — Still-Blocked Families, Individual-Variation & Cross-Species Weak Priors

**Date:** 2026-11-26 · **Campaign:** Data Expansion (`docs/OBRI_DATA_EXPANSION_CAMPAIGN_2026-11-26.md`, queue entry "Wave 2 broader discovery a47439fc") · **Extends:** D1/D2 (`docs/OBRI_MECHANISM_CONSTRAINTS_D2_2026-11-26.md`) + D6 (`docs/OBRI_EVIDENCE_COVERAGE_D6_2026-11-26.md`) · **Agent:** broader-discovery (Wave 2). **Resource:** CPU / lawful metadata-first web + ORKB `orkb_ro` read-only. **No data downloaded; no DB mutated; md only.**

**Scope served (owner "look beyond our previous searches").** The Wave-1 worm sweep (D2/D6) found measured M3/M1/M6 constraints and firmed the M4/M2/M5 walls. This Wave-2 covers the explicitly-broader scope: (1) is ANY lawful measured source available for the STILL-BLOCKED families (M4 per-edge efficacy, M2 extrasynaptic concentration/diffusion, M5 plasticity rule)? (2) does MEASURED individual-variation / connectome-variability-across-individuals data exist (owner search #11)? (3) deeper electrophysiology / channel-kinetics / supplementary archives Wave-1 may have missed; (4) cross-species transferable constraints, ONLY as explicitly-flagged WEAK priors.

**Binding honesty (held throughout).** MEASURED vs INFERRED vs INDIRECTLY-CONSTRAINED vs cross-species-TRANSFER (weak prior) vs ABSENT kept explicit. A cross-species proxy or an expression/structure dataset is NOT inflated into a measured worm functional constraint. Firming a wall with an exhaustive-search statement is itself a deliverable (it sharpens the "measure-next" target).

**ORKB-reconcile baseline (verified `orkb_ro`, 2026-11-26; 16 tables, 156 publications, worm-relevant datasets enumerated).** Relevant records ALREADY HELD (so this wave does not re-count them): Cook 2019 both-sexes connectome (`locally_verified`), **Witvliet 2021 "Connectomes across development"** (`described` = metadata-only, NOT downloaded), Randi 2023 propagation atlas (113 animals), Flavell/WormWideWeb freely-moving, CeNGEN, Ripoll-Sánchez, Beets 2023, NeuroPAL, c302/OpenWorm/BAAIWorm models, and the Wave-1 ephys/receptor/gap-junction primary papers (Nicoletti 2019/2024, Naudin 2024, Goodman 1998, J Neurophysiol 2006, Bamber 2003, Richmond 1999, Liu 2006 JBC, Six-innexins 2013, Larsch 2013, L'Etoile EGL-4, ncomms1304, PMC7704255). Cross-species measured-function held: Allen SynPhys (abstract-only), MICrONS functional, Marks & Goard, zebrafish Fish1.5 (Boulanger-Weill, same-animal EM+calcium). **ORKB holds ZERO quantified worm per-edge central synaptic efficacy, ZERO absolute in-vivo extrasynaptic concentration, ZERO quantified synaptic plasticity rule** (unchanged from D2).

Classification tags: **NEW** (measured, not in ORKB, lawfully obtainable) · **COMPLEMENTARY** (tightens a held record) · **DUPLICATE** (already in ORKB) · **ACCESS-BLOCKED** (measured but not open for this endpoint) · **UNSUITABLE** (not a measured functional constraint) · **ABSENT** (no measurement exists anywhere) · **WEAK-PRIOR** (cross-species / proxy; bounds, does not claim).

---

## Target 1 — The STILL-BLOCKED families: is ANY lawful measured source available?

### M4 — per-edge functional synaptic efficacy at connectome scale (the binding wall)

**Exhaustive-discovery verdict: CONFIRMED-BLOCKED at connectome scale; newly-constrained at the NMJ class.**

- **No lawful measured source supplies connectome-wide per-edge efficacy in worm.** This remains the binding gap (the L3 per-synapse search the staging rule forbids). Searches for recent (2023–2024) central-neuron paired physiology returned only: biophysical membrane models (Nicoletti 2024 — M3, held), optogenetic central PSCs for a *handful* of pairs (ncomms1304 — held), and channel-localization work (RIM/RIM-BP CaV2 localization differentially regulates transmission, J Neurosci 2024) — none a per-edge efficacy matrix.
- **NEW measured constraint at the accessible (NMJ) scale, NOT in ORKB:** **Liu, Hollopeter, Jorgensen & Bargmann 2009, *PNAS* 106:10823 "Graded synaptic transmission at the C. elegans NMJ"** [MEASURED, patch]. Simultaneously-recorded motor-neuron depolarization → muscle evoked current shows a **continuously-graded input→output transfer function** (release scales with membrane potential via passive propagation + non-saturating Ca²⁺ influx), plus **use-dependent short-term depression**. This is a measured *transfer-function + STP* anchor for the cholinergic/GABAergic NMJ class — beyond the Richmond 1999 evoked/miniature currents already held. **Classify: NEW (class-level magnitude + STP anchor)** — honesty: NMJ proxy, NOT the 3709 central chemical edges.
- **Cross-species per-edge measured efficacy (WEAK-PRIOR):** Allen SynPhys (held, >92% of log|PSP| variance residual to anatomy — argues efficacy ≠ count), MICrONS functional (held), zebrafish Fish1.5 same-animal EM+calcium (held). **No NEW cross-species per-edge source beyond those held → cross-species M4 is saturated in ORKB.** All remain cross-species ≠ worm; bound, do not seed a worm per-edge value.

### M2 — in-vivo extrasynaptic / neuropeptide concentration + diffusion (measured, not expression)

**Exhaustive-discovery verdict: NEWLY-CONSTRAINED (relative spatiotemporal dynamics); absolute concentration + diffusion length CONFIRMED-BLOCKED.**

- **NEW crack (partial), NOT in ORKB:** **GRAB-DA genetically-encoded dopamine sensors are deployed in C. elegans** (Schafer lab — Sumin Cho sensor-development thesis; reviewed in Muralidhara & Hardege, Cambridge, "The dopaminergic system of C. elegans" 2025). Three affinity variants (DA1h high, DA1m medium, DAmut control) enable **simultaneous calcium imaging + measured LOCAL dopamine transients**, correlating spatiotemporal extrasynaptic dopamine signalling with neural activity in vivo. Monoamine signalling in worm is confirmed *primarily extrasynaptic* (dopamine, tyramine via metabotropic receptors). **This upgrades D2's M2 extrasynaptic status from "ABSENT (no measurement)" to "indirectly-measured (relative spatiotemporal extrasynaptic dynamics)."**
- **Honesty (binding):** GRAB readout is **ΔF/F (relative), NOT absolute concentration**, and yields **no measured diffusion coefficient / diffusion length**. Sensor affinities (DA1h/DA1m Kd) are known in vitro, but the model's M2 free params (g_extra, E_extra, **in-vivo concentration, diffusion range, release dynamics**) are still not quantified in absolute units. Beets 2023 EC50 (affinity) remains the measured ceiling (held, DUPLICATE). **So: relative extrasynaptic dynamics = NEW/indirect; absolute concentration + diffusion = ABSENT (blocked).**

### M5 — synaptic plasticity RULE (measured before→after Δ at a synapse)

**Exhaustive-discovery verdict: long-term weight-change rule CONFIRMED-BLOCKED; short-term depression newly-constrained (NMJ class only).**

- **A quantified central-synapse learning→Δweight rule is ABSENT.** Confirmed by direct inspection of the leading candidate: **Bhattacharya, Aghayeva, Rahman & Hobert 2019, *Cell* "Plasticity of the electrical connectome of C. elegans"** (PMC10064801) — fetched and read. It measures **structural/molecular plasticity only**: experience/state-dependent **innexin-expression remodeling** and formation of **de novo electrical synapses** (e.g. `inx-6` induced in AIB → new AIB↔BAG gap junctions in dauer/L1-diapause, reversible on feeding; INX-6::GFP puncta colocalization). **It provides NO absolute before/after conductance values, NO quantified synaptic weights, NO electrophysiological plasticity rule** — the authors call it "only the first layer of regulation." → the *molecular substrate* for plasticity, NOT a plasticity rule. **UNSUITABLE as a measured rule.**
- **NEW measured SHORT-TERM plasticity (NMJ class):** the graded-NMJ work (Liu 2009, above; and ACh evoked currents depress rapidly even at **≥1 Hz**) is a **measured use-dependent short-term depression** — a plasticity *rule at the NMJ class*, not a long-term learning rule at central synapses. **Classify: NEW (short-term depression, NMJ proxy) / ABSENT (long-term synaptic rule).**
- Measured adaptation *timescales* (Larsch 2013, L'Etoile EGL-4) already in D2 as COMPLEMENTARY (timescale only) — unchanged.

---

## Target 2 — Individual-variation / connectome-variability across individuals (owner search #11)

**Verdict: YES — measured individual-variation data exists, both STRUCTURAL and FUNCTIONAL. It constrains WHICH elements should vary vs stay conserved (the variable-vs-core partition), NOT the magnitude of per-parameter individual differences.**

### Structural between-individual variability (measured EM)
- **Witvliet et al. 2021, *Nature* "Connectomes across development"** — **ALREADY IN ORKB** (dataset `Connectomes across development (Witvliet 2021)`, availability `described` = metadata-only). 8 isogenic animals L1→adult; 3,113 connections classified stable/variable/dynamic; **~43% of connections variable across isogenic animals.** Variability partition (measured): **motor-neuron inputs AND outputs LOW-variability (conserved core)**; **modulatory neurons MOST variable**; **sensory-neuron outputs considerably variable.** **Key limitation (honesty):** mostly ONE connectome per timepoint → it compares stable/variable/dynamic across development but **cannot fully resolve true animal-to-animal variability at a fixed age.** **Classify: DUPLICATE (dataset held) / the variability *analysis* is a COMPLEMENTARY measured constraint not yet distilled into an ORKB claim.**
- **Brittin, Cook, Hall, Emmons & Cohen 2021, *Nature* "A multi-scale brain map… whole-brain volumetric reconstructions" (contactome)** — **NOT IN ORKB → NEW.** Combines multiple animals to map the nerve-ring membrane-contact network AND its cross-individual variability; headline measured finding: **"a precisely wired core circuit is embedded in a background of variable connectivity"** — i.e. the connectome is NOT invariant, converging with Witvliet. **Classify: NEW (structural individual-variation complement).** Honesty: membrane-contact + adjacency structure, NOT functional efficacy.
- **Cook et al. 2019 both-sexes** — held (`locally_verified`); sex-level structural variation.

### Functional between-individual variability (measured activity)
- **Kato/Zimmer-lineage whole-brain Ca²⁺ imaging (immobilized microfluidic, ~5–7 worms, 107–131 neurons each)** — MEASURED **consistent, quantified inter-individual differences in identified-neuron activation** between genetically-identical animals performing the same behavior. The practical signature: per-individual PCA reveals cyclic neuronal dynamics, but **projecting all individuals onto a common PCA basis fails** — and only **~15 neurons were successfully identified across ALL worms**. (This is the functional analog of the structural variability, and it is WHY cross-animal prediction has a low ceiling.) Likely **NEW** to ORKB at the claim level (the "Universality of macroscopic neuronal dynamics" immobilized-cohort analysis is not among held pubs). **Classify: NEW/COMPLEMENTARY (measured functional between-individual variability).**
- Held records that ALSO carry across-animal functional variability: **Randi 2023** (113 animals, `locally_verified`) and **Flavell/WormWideWeb** (freely-moving) — DUPLICATE, but they are the in-ORKB measured substrate for functional individual variation.

**What it constrains (for the L3 individual-variation search-space question).** The measured data says the **sensorimotor core (motor I/O, muscle inputs) is conserved** while the **modulatory + sensory-output periphery is the variable compartment** — so individual-specific parameters SHOULD be concentrated in modulatory/sensory-peripheral edges, not the conserved core. **Honesty:** this bounds the *location/partition* of inter-individual variation (which edges vary) and shows variation is real and substantial (~43% structural); it does **NOT** supply a measured distribution of per-parameter (efficacy/kinetic) differences between individuals — that remains unmeasured.

---

## Target 3 — Deeper electrophysiology / channel-kinetics / supplementary archives

- **ICGenealogy (IonChannelGenealogy):** 2378 voltage-/Ca²⁺-gated ion-channel NEURON models in 211 clusters, web API, quantitative kinetics comparison. **Channelpedia (Blue Brain):** 180 annotated channels, 50 Hodgkin-Huxley models, kinetics section. **Both are predominantly CROSS-SPECIES (mammalian-dominated) → WEAK-PRIOR only** for M3 per-cell channel kinetics; neither supplies worm-native per-channel conductance densities at connectome scale (that gap = D-class, blocked). **Classify: WEAK-PRIOR (cross-species kinetics repositories).**
- **NEW M3 class-exception refinement, NOT in D2:** **Liu, Ji, Zhao et al. 2018, *Cell* "C. elegans AWA olfactory neurons fire calcium-mediated all-or-none action potentials."** This is a MEASURED **exception to the "all-graded, non-spiking" family assumption** D2 asserted was confirmed — a subset of worm neurons (AWA; cf. also plateau/AP literature) produce regenerative all-or-none Ca²⁺ spikes. **Relevant to the H4 cell-class split: the I-V/excitability class is not uniform — at least one sensory class is spiking.** **Classify: NEW/COMPLEMENTARY (M3 refinement — adds a measured spiking class).** Honesty: AWA-specific; most head neurons remain graded (Goodman/Nicoletti).
- Worm-native biophysics already held (Naudin 2024, Nicoletti 2019/2024) — DUPLICATE; no further open worm channel-kinetics archive surfaced beyond these + the cross-species repos.

---

## Target 4 — Cross-species transferable constraints (WEAK priors only)

- **Per-edge measured efficacy:** Allen SynPhys (mouse/human multipatch, held), MICrONS functional (held), zebrafish Fish1.5 same-animal EM+calcium (held). No NEW source. All **WEAK-PRIOR** (cross-species ≠ worm): bound the *claim that efficacy ≠ count* and the residual-variance magnitude, do NOT seed a worm per-edge value.
- **Channel kinetics:** ICGenealogy / Channelpedia (above) — WEAK-PRIOR.
- No cross-species source *cracks* a worm wall; their role is to bound plausible ranges and to EXEMPLIFY the untested measured-weight class (consistent with the held `CLM-MAMM-CROSS-SPECIES-SCOPING depends_on (NON-resolution)` discipline — cross-species measured weights do NOT resolve the worm gap).

---

## Summary table — Wave-2 discovery (extends D2/D6)

| Family / target | Wave-2 finding (source) | Classification | Exhaustive-discovery status |
|---|---|---|---|
| **M4 per-edge efficacy (connectome)** | no lawful measured worm source; central physiology = handful of pairs only | — | **CONFIRMED-BLOCKED** |
| **M4 NMJ class / STP** | graded NMJ transfer-function + short-term depression (Liu 2009 PNAS) | **NEW** (NMJ proxy) | newly-constrained (class-level) |
| **M4 cross-species per-edge** | Allen SynPhys / MICrONS / Fish1.5 (held) | **WEAK-PRIOR / DUPLICATE** | saturated in ORKB |
| **M2 extrasynaptic relative dynamics** | GRAB-DA dopamine sensors in worm (Schafer; Muralidhara 2025) | **NEW** (indirect, relative) | newly-constrained |
| **M2 absolute conc + diffusion** | ΔF/F ≠ concentration; no diffusion coefficient | **ABSENT** | **CONFIRMED-BLOCKED** |
| **M5 long-term plasticity rule** | electrical-connectome plasticity = innexin remodeling, no conductance Δ (Bhattacharya/Hobert 2019) | **UNSUITABLE** (substrate only) | **CONFIRMED-BLOCKED** |
| **M5 short-term depression** | NMJ use-dependent STD (Liu 2009; ACh depress ≥1 Hz) | **NEW** (NMJ proxy) | newly-constrained (short-term only) |
| **Individual-var — structural** | Witvliet 2021 (~43% variable; core vs modulatory partition); Brittin 2021 contactome (core + variable background) | Witvliet **DUPLICATE/COMPLEMENTARY**; Brittin **NEW** | exists; constrains variable-vs-core partition |
| **Individual-var — functional** | Kato/Zimmer inter-individual identified-neuron differences (~15 shared-ID neurons; cross-animal PCA fails); Randi/Flavell (held) | **NEW/COMPLEMENTARY** (+ DUPLICATE) | exists; bounds low cross-animal ceiling |
| **Channel kinetics** | ICGenealogy (2378 models) / Channelpedia (180) | **WEAK-PRIOR** (cross-species) | no worm-native archive |
| **M3 excitability class** | AWA all-or-none Ca²⁺ spikes (Liu 2018 Cell) | **NEW/COMPLEMENTARY** | refines (non-uniform spiking) |

**Exhaustive-discovery status per still-blocked family (headline):**
- **M4 per-edge efficacy @ connectome scale — CONFIRMED-BLOCKED** (no lawful measured source; worm NMJ proxy + cross-species weak priors only). Newly-constrained at NMJ class (Liu 2009 STD/transfer).
- **M2 absolute extrasynaptic concentration + diffusion — CONFIRMED-BLOCKED**; **NEWLY-CONSTRAINED** for *relative* spatiotemporal extrasynaptic dynamics (GRAB-DA).
- **M5 long-term synaptic plasticity rule — CONFIRMED-BLOCKED** (electrical-connectome plasticity is structural/molecular, not a quantified rule); **NEWLY-CONSTRAINED** at NMJ short-term depression only.

**Measure-next (sharpened).** The three walls are now firmed by exhaustive search: the single highest-value missing measurements remain (a) **quantified central per-edge synaptic efficacy in identified animals** (M4 binding gap), (b) **absolute in-vivo extrasynaptic concentration + diffusion length** (M2 — GRAB gives the *method*, needs absolute calibration), (c) **a quantified central-synapse before→after plasticity rule** (M5). Individual-variation data (Witvliet/Brittin/Kato) is sufficient to **partition** the search space (vary the modulatory/sensory periphery, conserve the sensorimotor core) but NOT to set per-parameter individual-difference magnitudes.

*Boundaries honoured: lawful metadata/open-figure sourcing only; no download, no paywall/anti-bot bypass; ORKB read-only (`orkb_ro`); no DB/frozen-artifact/.20/.22/.129 mutation; MEASURED vs INDIRECT vs INFERRED vs WEAK-PRIOR vs ABSENT kept explicit; proxy/cross-species scope limits named per item; no parameter range invented. Any ingestion of these into ORKB or into the search priors remains subject to the PRD scientific gates + independent review. Brittin 2021, GRAB-DA worm imaging, Kato/Zimmer individual-variation analysis, and Liu 2009/2018 are flagged as candidate ORKB additions (dataset/claim level) pending review.*
