# OBRI Reconstruction-Benchmark Arc — cumulative synthesis (2026-11-27)

The continuous-replenishment pivot produced a coherent, independently-gated reconstruction arc across
THREE biological scales on real data. This is the mission-level answer it yields. (Updates the R6
fidelity synthesis `EXP-RECON-01_FIDELITY_SYNTHESIS_2026-11-27.md` with the B1/B2/B3 results.)

## The three experiments (all: design review → fix → build → result review / decisive control)
| Scale | Experiment | Data | Held-out test | Result | Status |
|---|---|---|---|---|---|
| Single neuron | B1 EXP-NEURON-RECON | Allen Cell Types (30 cells) | predict held-out current-injection responses; own-fit vs within-type template | **NEGATIVE (scoped)** — individual identity is EXCITABILITY/operating-point, not reconstructable fine timing beyond cell type. First "positive" was an excitability confound, caught by review + the operating-point-matched control. | closed, preserved |
| Synapse (2-neuron) | B2 EXP-CIRCUIT-RECON | Allen SynPhys (897 conns) | predict withheld-regime postsynaptic train from own measured STP | **BOUNDED POSITIVE (review-cleared)** — own-fit TM reconstructs withheld 4 s recovery beyond own-nearest raw measurement; SURVIVES the denoising-fair control (+0.168 CI[0.146,0.190]). Aggregate-only (95% sub per-connection MDE). | **PROMOTED (scoped)** `CLM-SYNPHYS-RECOVERY-RECON` |
| Circuit (multi-neuron) | B3 EXP-CIRCUIT-RECON-MULTI | crab pyloric CPG (STG, 25 preps×6 cond) | predict withheld neuron phase from rest + textbook connectome | **NEGATIVE** — connectome beats condition-mean but FAILS the shuffled-connectome null (recovery is generic phase coupling, not identifiable as the specific wiring). Caveat: 3-node readout limits shuffle discriminability. | closed, preserved |

## The convergent mission answer
1. **Where measured per-connection FUNCTIONAL parameters are available, bounded functional reconstruction WORKS** — B2 is the one positive: a connection's own measured STP (τ_rec) reconstructs a withheld dynamical regime beyond its nearest raw measurement, population-level, surviving the confound control that killed B1's apparent positive. This is the first review-cleared demonstration of the program's core thesis.
2. **Anatomy / connectome + population-type priors do NOT reconstruct individual or deviation structure** — convergent across scales and species: B1 (single-neuron individual timing = excitability only), B3 (connectome reconstructs the canonical CPG rhythm but not prep/condition deviations, not identifiable from wiring), and the prior WORM body (R0–R6: count-connectome ≈ random on function; measured efficacy is the binding requirement). This is **the anatomy→function binding gap**, now demonstrated on single-neuron (mammal), synapse (mammal), and circuit (crustacean) scales — not just worm.
3. **The binding requirement = measured per-connection functional parameters** (efficacy, STP, intrinsics). B2 shows they enable reconstruction when present; B1/B3 + worm show their ABSENCE (only anatomy/type priors) caps reconstruction at the canonical/average level.

## What would resolve the open gaps (ranked; mostly owner-gated/data-limited)
- **Individual/deviation reconstruction** needs per-connection measured functional params on the SAME specimen (worm per-edge efficacy = no open archive, owner-gated collaboration; richer-readout CPG [IC/VD + intracellular] to make the connectome identifiable; retinotopic-controlled chronic 2P for clean individual-specificity = Allen 42 TB embargoed).
- **B2 extension:** the recovery-reconstruction positive is bounded/aggregate — a larger paired-recording corpus (A2) would test per-connection resolvability + generalization.

## Honest scope (binding)
Every result is scoped: simulation/model-fit ≠ validated biological reconstruction; B2 is aggregate-level,
one synaptic hop, mammalian; B1/B3 are negatives with stated readout/model limits; individual-specificity
stays 0% (no result used specimen-own data to reconstruct that specimen's individuality). No consciousness/
identity claim. The arc is well-gated INCREMENTAL science with one real positive — the accessible open-data
reconstruction space (single-neuron · synapse · small circuit) is now substantially explored; the
high-value frontier (measured per-connection functional params for individual/deviation reconstruction)
remains owner-gated.

## UPDATE (2026-11-27 late) — B1b all-active MODEL-CLASS reconstruction: CONFIRMED + PROMOTED
A fourth result now anchors the arc as its **first strong positive**. Where B1 (reduced single-compartment AdEx) was a scoped NEGATIVE for individual-timing, the **model-class layer** — does a biophysical multi-compartment (morphology) model out-reconstruct the reduced AdEx on held-out spike timing — is a **CONFIRMED positive**:
- Discovery (9 cells): all-active beats AdEx; **survived + strengthened** the refit-matched model-class control (ec29da1).
- Pre-registered out-of-sample confirmation (19 NEW cells, freeze 67fd348 < scoring): **primary non-Htr3a n=11 ΔΓ +0.152 CI[+0.061,+0.263], 10/11**, robust to dropping the dominant cell. Independent adversarial review **GO-WITH-QUALIFICATION** (fab8b80) — every number re-derived, freeze provable, no leakage, control fair.
- The post-hoc Htr3a "exception" was an **n=2 artifact**; 8 new Htr3a cells are positive (+0.102 CI[+0.050,+0.159]) → the effect **broadens across cre lines** (secondary/exploratory).
- Registered: `CLM-NEURON-ALLACTIVE-RECON-CONFIRMED`. **Scope unchanged:** model-class/morphology fidelity, NOT individual specificity (0%); timing-only; subgroup-directional.

**Refined mission answer:** the binding requirement has two faces — (1) measured per-connection FUNCTIONAL params enable bounded reconstruction (B2); (2) richer MODEL CLASS / morphology measurably improves single-neuron dynamical reconstruction over a reduced model (B1b, now confirmed) — BUT neither closes the individual-specificity gap (B1/B3/worm). "Better biophysical detail reconstructs the TYPE/dynamics better; it does not yet reconstruct the INDIVIDUAL." This is the program's first reconstruction positive to survive both a decisive confound control and a pre-registered out-of-sample confirmation.
