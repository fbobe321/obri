# EXP-SYNPHYS-WEIGHTS — design (AWAITING independent design review before any run)

**Question (owner-GO):** How much of measured synaptic efficacy (PSP amplitude) is predictable from cell type and other MEASURED biological properties, vs. irreducible connection-specific variability — and does that predictability generalize across recording conditions and cell classes? This quantifies whether OBRI's per-edge binding gap is bridgeable by biological priors or genuinely requires per-edge measurement. **Mechanism-testing / methods** in a ground-truth system — NOT C. elegans reconstruction (mammalian measured physiology does not transfer directly to worm).

**Status:** data acquired+verified+registered (`AllenSynPhys:r2.0`); design per owner improvements (2026-11-26). NOT run. → independent design review; then fit-script → script review → run. Prior-art review gates any novelty claim.

## Data (verified from the SQLite, small r2.0)
- `synapse` (3,280; **psp_amplitude** 2,094 non-null; synapse_type ex/in; latency, rise/decay tau).
- `resting_state_fit` (3,363; per-synapse `ic_amp`, kinetics, **`ic_nrmse`** fit quality).
- `synapse_model` (2,121; quantal: release sites/prob, mini-amp, **`ml_mini_amplitude_cv`**, **confidence_intervals** → per-synapse uncertainty).
- `dynamics` (3,283; STP with **`_std`/`_n`** → measurement variability).
- `intrinsic` (17,965; per-cell measured ephys: rheobase, input_resistance, tau, ap_width… = predictor features M3).
- `cell` (cre_type, cell_class, layer, depth), `pair` (distance, has_electrical=387, experiment_id).
- 4,880 experiments (biological preparations).

## Target & predictor sets (nested — attribute variance, owner improvement #1)
Target: `log(|psp_amplitude|)` (E and I **separately**; sign is set by type). rev2: drop the 3 exact-zero inhibitory entries and guard near-zero excitatory denormals (min 1.3e-20 → log≈−46 outliers; winsorize/floor). **Selection bias (verified, uncorrectable):** only 2,094 of 123,506 pairs have a detected+fit synapse → the sample is truncated at low amplitude, so results hold **only for detectable connections and are a LOWER BOUND on the gap**, not the full weight distribution. Fit NESTED models, report incremental held-out R²:
1. **M0 null:** overall E/I mean.
2. **+distance:** inter-soma distance (SynPhys amplitude is distance-dependent — a mandatory control, not a finding).
3. **+presynaptic cell type**, **+postsynaptic cell type** (cre_type; fall back to `cell_class` where cre_type unknown; report coverage).
4. **+connection class + measured physiological properties:** E/I, pre/post `intrinsic` features (rheobase, Rinput, tau, ap_width), latency/kinetics.
5. **Nuisance accounted:** experimental batch (experiment_id), recording/fit quality (`ic_nrmse`) — as covariates so apparent predictability is not inflated by batch.

Report a variance-partition (as an **ordered** incremental partition, NOT causal shares — type↔intrinsic↔layer are collinear; state the ordering): fraction of amplitude variance attributable to distance · pre-type · post-type · connection class · physiology · residual.

**rev2 (design review): individual cell-pair variance component REMOVED — non-identifiable.** Every measured pair has exactly ONE synapse (verified: 2094 pairs, 1 synapse each; pulse_response* tables empty), so a pair random effect equals the residual exactly. The residual is therefore **pair-biology + measurement noise, inseparable on this DB** — reported as such, not as an estimated pair-specific component.

## Leakage-safe evaluation (owner improvement #2 — critical) — rev2
**Leave-ENTIRE-biological-preparations-out (experiment_id) is the SOLE primary CV.** Verified: cells never cross experiments, so holding out whole experiments closes all cell/reciprocal/co-record leakage paths. A pair-level split is NOT used as primary (281 presynaptic cells are reused across 2–4 measured pairs → leave-pairs-out leaks cells); if any pair-level view is shown, it groups by **cell**, not pair. Predicted R² and all metrics on held-out experiments only; cell-type means, intrinsic models, any fitted parameter computed on TRAIN experiments only.

## Measurement variability — FLOOR, not ceiling (owner improvement #3, rev2 reframed)
**Design review (verified): a true reliability ceiling is NOT computable on the small DB** — every measured pair has exactly one synapse and the per-pulse tables (`pulse_response*`) are empty, so there are no repeated measurements of a connection. `ic_nrmse` is a within-trace fit error (not pair-to-pair reliability); `synapse_model` CIs / `dynamics` `_std` are parameter-fit uncertainties. So:
- Report **absolute R² and R²-vs-null as PRIMARY** (not ceiling-relative).
- Use the parameter-fit uncertainties only as an explicitly-labeled **lower-bound FLOOR on measurement noise** that BOUNDS (does not equal) the irreducible residual.
- **The per-edge-necessity conclusion must NOT depend on the ceiling.** Soften B1 language accordingly: a large residual = "substantial connection-specific information unexplained by measured biology (part biological, part measurement — inseparable here)," which is *suggestive* of per-edge-measurement value, not proof.
- A genuine reliability ceiling is a **future extension requiring the MEDIUM/FULL DB** (which carries `pulse_response` time-series for repeat-level noise) — flagged, not attempted now.

## Secondary objective (owner) — generalization (rev2)
Does the predictor set generalize **across cell classes and recording conditions**, using **cell_class / E-I / distance / intrinsic features only** (NOT cre_type — human tissue has no transgenic cre labels, a different label space; mouse→human on cre_type is ill-posed). Report cell-class transfer R² and, as a flagged-small-N exploratory, mouse↔human on the shared feature space (human measured ≈277). Useful **regardless of whether the within-condition model succeeds**.

## Honesty / interpretation
- Mammalian cortex ≠ C. elegans: this tests the PRINCIPLE "is weight predictable from measured biology where ground truth exists," informing (not proving) the worm strategy. A worm claim needs CeNGEN + worm synaptic measurements (gated).
- calcium/ephys measurement noise is real and bounded here (the ceiling makes that explicit).
- "unknown" cre_type fraction handled via cell_class + coverage reporting; a result must hold on the labeled subset.
- **Novelty — settled by prior-art review (2026-11-26): the QUALITATIVE result is ALREADY PUBLISHED; do NOT claim it as novel.** Campagnola et al. 2022 *Science* (the SynPhys flagship) already states cell subclass divides along the *variability* axis while the *strength* axis holds large WITHIN-subclass heterogeneity (i.e. cell type does not explain most amplitude variance); Song 2005 / Barbour 2007 establish lognormal within-type weights as consensus; a 2022 *Commun Biol* deep-learning paper already predicts synaptic properties "approaching intrinsic experimental variability" (the measurement-ceiling method, on hippocampal data). **What is defensibly NOT-yet-published (the only reportable contribution): (1) a formal variance-partition R²/ICC on the public SynPhys data (Campagnola stated it only qualitatively — verify vs their supplements before claiming), (2) the measurement-ceiling-relative split of residual into biological-irreducible vs measurement-noise, (3) held-out-by-preparation transfer, (4) the RECONSTRUCTION-BUDGET framing: given connectome+cell-types, how close to the measurement ceiling can you get, and how many bits per connection must a checkpoint store — ties to OBRI's checkpoint/BWSI thesis.** Frame the deliverable as "sharper quantification of a known qualitative result + reconstruction-budget implication," NOT a discovery. This is still worth running: it gives OBRI a concrete number for whether cell-type priors can bridge the per-edge gap.

## Resource / outcome
CPU, minutes-scale (2k synapses). GO = no single outcome is "required": high cell-type R² → supports biological priors (bridgeable gap); large residual near measurement ceiling → strengthens the per-edge-measurement-necessary argument (B1). Both are reportable, honest results. Detached+checkpointed per standing rule; gated on design review.
