# EXP-SYNPHYS-WEIGHTS — design-first scoping (supervisor, 2026-11-26)

**Trigger:** Allen SynPhys r2.0 small acquired + verified + registered (`AllenSynPhys:r2.0`, 168 MB, sha256 99a5dfa3…, Allen Terms-of-Use). First OBRI measured-physiology dataset where per-edge functional efficacy is GROUND TRUTH.

## The mission-critical question this dataset can answer (that worm data cannot)
OBRI's binding gap is **unmeasured per-edge functional synaptic efficacy** in C. elegans. The open question underneath B1: *can that gap be bridged by cell-type priors (e.g. CeNGEN worm cell types), or must every edge be measured?* SynPhys has, for mammalian cortex, BOTH cell-type identity AND measured PSP amplitude per synapse — so it answers, in a ground-truth system:

**How much of measured synaptic efficacy (PSP amplitude) is explained by cell-type-pair identity vs. irreducible per-edge variability?**
- If cell-type explains most variance → the worm binding-gap is **partly bridgeable by cell-type priors** (a cheaper path than per-edge measurement; testable on CeNGEN).
- If residual per-edge variability dominates → **per-edge measurement is genuinely required** (confirms B1's necessity, now in a system with ground truth — a far stronger argument than asserting it from worm data alone).
Either outcome is scientifically useful and directly informs OBRI's forward strategy. This is NOT another connectome-insufficiency negative — it quantifies the *structure of the gap itself*.

## Data (verified from the SQLite)
`pair` (123,506: pre/post cell, has_synapse, has_electrical=387, distance), `synapse` (3,280: synapse_type ex=1473/in=1807, **psp_amplitude** [2,094 non-null], latency, rise/decay tau, psc_amplitude), `cell` (cre_type, cell_class, layer, depth), plus `dynamics` (M5 STP), `intrinsic` (M3), `resting_state_fit`. **2,094 measured synapses with cre_type at both ends**, 59 distinct cre-type pairs (pvalb/sst/vip labeled + an "unknown" fraction).

## Proposed design (CPU, minutes-scale; needs full design + independent review before running)
- **Primary:** variance decomposition of log(psp_amplitude) by cre-type-pair (or cell_class-pair) vs residual — held-out R² of a cell-type-pair-mean predictor on unseen synapses, cross-validated **by experiment/animal** (no within-experiment leakage), separately for E and I, controlling for inter-soma **distance** (SynPhys shows amplitude depends on distance). 
- **Baselines/controls:** overall-mean null; distance-only model; cell-type-shuffled null. A positive = cell-type carries real amplitude information beyond those.
- **Secondary:** same for STP parameters (`dynamics`) and electrical coupling.

## Design-first risks / honesty
1. **"unknown" cre_type fraction** — restrict primary to labeled types or use `cell_class`; report coverage.
2. **Measurement noise + detection threshold** in PSP amplitude (weak synapses missed) → biases; use the provided fits + report.
3. **Distance confound** — must control (amplitude ~ distance).
4. **Mammalian ≠ C. elegans** — this is **mechanism-TESTING / methods** (does cell-type predict weight *in principle, where ground truth exists*), NOT worm reconstruction. A worm claim would require CeNGEN + worm synaptic measurements (still gated).
5. Honest framing: answers "is weight cell-type-predictable in mammalian cortex," which *informs* (does not prove) the worm strategy.

## Verdict
**GO-TO-DESIGN** (not GO-TO-RUN). Data supports it; the question is novel and mission-aligned (quantifies the bridgeability of OBRI's binding gap in a ground-truth system). Next: full DESIGN.md (frozen by-animal split, distance control, E/I split, labeled-type restriction, baselines) → independent design review → fit-script → script review → run. Same discipline as EXP-WORM-CHEMO.
