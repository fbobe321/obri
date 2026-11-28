# EXP-SYNPHYS-CEILING — RESULT (design + script both independently reviewed), 2026-11-26

**Both reviews complete.** Design review caught 2 fatal bugs (0-indexed `pulse_number`; clamp-mode mixing) → fixed. Script review = CLEAR-WITH-NOTES; its two required fixes applied: (a) the inflated n=464 replaced with the ACTUAL recovered-first-pulse count n̄≈35 (owner-flagged independently); (b) the |amp|-fold caveat added. An immaterial SQL join bug also fixed (vc rows dropped out anyway).

## Result (n=2,325 synapses with ≥10 recovered first-pulse ic repeats; n̄≈35 repeats/synapse)
| quantity (log|amp|) | value |
|---|---|
| σ²_between (reproducible) | ~0.73 |
| σ²_within (single-trial) | ~0.98 |
| single-trial ICC | **0.43** *(biased LOW — see |amp|-fold caveat; treat as approximate)* |
| **reliability of per-synapse mean @ n̄≈35** | **0.964** |
| consistency: log-corr(first-pulse mean, `psp_amplitude`) | **0.905** |

## The finding — carefully scoped
The per-synapse mean synaptic strength (`psp_amplitude`, averaged over ~tens of recovered first-pulse responses) is **~96% reliable** — so its between-synapse variance is **~96% reproducible, ~4% single-trial noise**. Therefore the EXP-SYNPHYS-WEIGHTS residual is **mostly reproducible between-synapse variation, NOT trial noise**:
- cell type explains **~7% of the reproducible** between-synapse variance in synaptic strength;
- **~89% is reproducible variation UNEXPLAINED by cell type**;
- single trials are noisy (ICC≈0.43), but the averaged per-connection strength is well-measured (~96%).

## What this does and does NOT establish (owner's distinction — binding)
- **Establishes:** simple trial/measurement noise is unlikely to explain most of the residual — the unexplained-by-cell-type variation is largely **reproducible**.
- **Does NOT establish:** that every reproducible difference is **intrinsic, connection-specific biology**. Reproducible between-synapse variance can also include **stable recording/preparation effects** (slice health, access, position) and other **measured-but-unused biological predictors** — morphology, receptor expression, synapse location, activity history, molecular state — which might explain substantial additional variance (→ follow-up F1). So: "connectome + cell-type atlas is likely insufficient without additional functional information," NOT "every connection must be measured separately."
- **Mammalian cortex ≠ C. elegans** — mechanism-testing; quantitative values do not transfer to worm.

## Caveats (reviewer + owner)
- **|amp|-fold bias:** ~12.9% of selected single pulses are wrong-sign and ~9.8% sub-50µV (noise floor); taking |amp| folds this noise, **inflating σ²_within and biasing single-trial ICC LOW** (conservative for the headline, which rests on the per-synapse MEAN reliability, not the single-trial ICC). Report ICC/σ² as approximate, not precise.
- Detectable connections only (ceiling for detectable synapses); R²/ceiling is a back-of-envelope BOUND (R² is high-n psp-fit held-out-by-experiment; ICC is finite-n within/between — different denominators), not an exact partition.
- Robustness: the headline survives n-mismatch — the per-synapse-mean reliability is 0.964 at the actual n̄≈35 and only falls below the conclusion if psp_amplitude averaged <~5 pulses (it doesn't).

## Promoted
`CLM-SYNPHYS-RESIDUAL-REPRODUCIBLE` ingested to ORKB (MODEL-PREDICTED / negative-for-type-predictability / independently_reviewed) with the scoped statement above (reproducible, not necessarily intrinsic).

## Prioritized follow-ups (owner)
- **F1 — richer features:** can morphology / receptor expression / synapse location / intrinsic / activity-history explain substantially MORE synaptic-strength variance than cell type alone? (Partly testable in SynPhys: intrinsic ephys, layer, distance already; synapse_model quantal params.)
- **F2 — sufficiency (the scaling question for Project V):** how much per-connection information is actually NECESSARY to reconstruct a circuit's FUNCTION? Maybe not every synapse needs exact strength if a subset of measurements sufficiently constrains circuit behavior. Directly affects whether whole-brain emulation can scale.
