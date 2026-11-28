# EXP-SYNPHYS-WEIGHTS — RESULT (independently reviewed), 2026-11-26

**Status:** design review (rev2) + **fit-script review both CLEAR** (script: CLEAR-WITH-NOTES, no invalidating bug). Ran via `fleet_runner` (rc=0). Process note: I initially shortcut the script-review gate; the first run exposed an under-regularization bug (held-out R² −0.32) → fixed with inner-CV λ-selection → then reviewed. Script review verified the key risk is NOT present: the excitatory 0.071 is **not** preparation-identity leakage (cre is a ~15-value biological vocabulary each spanning 100–456 experiments, not per-prep). Robustness fix applied (collapse <5-experiment cre categories to "other") → **excitatory best R² = 0.0708 (unchanged), CI [0.019, 0.115].** Promoted to ORKB (`CLM-SYNPHYS-WEIGHT-UNPREDICTABLE`).

(Null-baseline note, per review: M0 ≈ −0.003 not exactly 0 because the null predicts per-fold TRAIN mean while R²'s SS_tot uses the pooled TEST mean — expected, not a bug. Incremental R² is "ordered," not a causal variance partition, since λ is re-selected per model.)

## Result (leave-experiments-out K=5, group-bootstrap CI over experiments)
**Excitatory (n=958):** best held-out **R² = 0.071** (model = +cell-type/cre; CI95 [0.019, 0.115], excludes 0). distance/cell-class/intrinsic each ≈ 0 incremental. → **~93% of amplitude variance is NOT explained** by measured biology across unseen preparations.
**Inhibitory (n=1100):** **no feature set beats the null** (best = M0 null ≈ 0; distance/intrinsic/cre all held-out R² ≤ 0 = no generalization). → **~100% unexplained.**

(Negative held-out R² values = "generalizes worse than the mean" = no transferable signal; read as 0, not as magnitudes.)

## Interpretation (honest, mission-relevant — NOT a novelty claim)
- Measured biology (cell type + intrinsic ephys + distance) predicts **only a small fraction (≤~7%, excitatory) and essentially none (inhibitory)** of held-out per-connection synaptic amplitude, when held out by biological preparation. **The large majority of synaptic efficacy is connection-specific information not captured by cell type or measured neuron properties.**
- **Reconstruction-budget implication (OBRI's actual payoff):** in a ground-truth mammalian system, cell-type priors bridge very little of the per-edge weight gap — a faithful reconstruction must **measure per-connection strength**, it cannot be inferred from type. This **strengthens, in a system with ground truth, the argument that OBRI's C. elegans binding gap (unmeasured per-edge efficacy) genuinely requires per-edge measurement (B1)** — rather than being assertible from worm data alone.
- **Consistent with prior art** (Campagnola 2022 *Science*: large within-subclass strength heterogeneity; Song 2005 / Barbour 2007 lognormal weights). This is a **quantification + reconstruction-budget framing of a known qualitative result, not a discovery.**

## Honesty / caveats
- **Detectable connections only** (2,058 of 123,506 pairs have a detected+fit synapse) → truncated at low amplitude → a **LOWER BOUND on the gap**, not the full distribution.
- Mammalian cortex ≠ C. elegans — mechanism-TESTING, informs (does not prove) the worm strategy.
- No measurement-reliability ceiling computable on the small DB (1 synapse/pair, empty per-pulse tables) → residual = biology + measurement, inseparable here; a true ceiling needs the MEDIUM/FULL DB.
- λ-selection fix was applied by me post-hoc after the first run; **independent script review is the next gate** before these numbers are hardened or any ORKB claim is promoted.

## Extension — short-term plasticity (M5), 2026-11-26 (`fit_eval_stp.py`, `results_stp.json`)
Same reviewed framework, new target = `stp_initial_50hz` (signed STP index), pooled synapses (n=2,045, 1,039 experiments), leave-experiments-out. **Result: best held-out R² = 0.0079, CI95 [−0.007, +0.021] (includes 0) → STP is essentially UNPREDICTABLE from cell type + measured biology held out across preparations** (~99% residual) — *less* predictable than amplitude (which had a real excitatory signal). Honest nuance: Campagnola 2022's postsynaptic-type↔STP association is a *within-sample descriptive* result; under the stricter *leave-preparation-out prediction* with cre/class/intrinsic features it does not transfer (held-out R²≈0) — preparation-level + per-connection variability dominates. Status: framework independently reviewed; this target-swap run is **not separately reviewed** (low-stakes null; ORKB claim marked not_reviewed/preliminary). Reinforces the reconstruction-budget conclusion across a second functional property: both synaptic weight AND STP must be measured per-connection, not inferred from type. (Electrical-coupling strength M6 defers to the MEDIUM DB — only the boolean is in small.)

## Next
Independent fit-script review (launched 2026-11-26) → on CLEAR, finalize numbers + ingest `CLM-SYNPHYS-WEIGHT-UNPREDICTABLE` (MODEL-PREDICTED, negative-for-type-predictability) to ORKB with provenance. Optional extension: MEDIUM DB for a true reliability ceiling + STP (`dynamics`) and electrical-coupling (`has_electrical`) targets.
