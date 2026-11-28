# Plasticity Validation (Workstream B)

**Date:** 2026-11-07 · **PRD:** v1.3 · **Gates:** G-VF3 (adaptive circuit), toward G-VF4 (memory-relevant state)

> Honesty: there is **no public native-human synaptic long-term-plasticity
> recording** (STDP window, frequency-dependence, LTP/LTD time course, or
> retention) — verified across DANDI/OpenNeuro/Zenodo/CRCNS/OSB/EBRAINS/ModelDB
> (`docs/PLASTICITY_DATASETS.md`). All plasticity validation is therefore
> cross-species (rodent) or a human model/proxy, logged `inferred_equivalence` /
> `reference_simulation`, never native-human.

## B1 — investigating the EXP-P01 negative result

EXP-P01 found that neither pair-STDP nor calcium-based (Graupner-Brunel)
plasticity reproduced biological frequency-dependence with literature
parameters. Evidence on the candidate causes:

- **Stimulation frequency / eligibility windows (confirmed contributor):** the
  canonical biological dataset (Sjöström et al. 2001, rat V1 L5) shows that at
  low pairing frequency, spike *timing* dominates (pre→post LTP, post→pre LTD),
  while at ≥40 Hz **both orders give LTP and timing collapses**. A pair-STDP
  rule with a fixed Δt window is *structurally* frequency-independent per
  pairing; our EXP-P01 pair-STDP showed frequency dependence only as an
  artifact of overlapping eligibility traces, and in the wrong direction.
- **Parameter choices / calcium thresholds (confirmed contributor):** the
  Graupner-Brunel rule *can* produce frequency-dependent LTD→LTP, but only for
  calcium threshold/decay parameters that put low-frequency calcium between
  θ_d and θ_p and high-frequency calcium above θ_p. Our default literature
  params did not; this is a fitting problem, not a structural one.
- **Not** primarily a receptor or homeostatic issue at this stage (those
  mechanisms are not yet in the plasticity path).

Conclusion: the negative is a **parameterization + rule-class** issue against a
real, known biological pattern — resolvable by fitting a calcium-based rule to
the Sjöström data (staged below), not a software defect.

## B2 — datasets (see docs/PLASTICITY_DATASETS.md)

Best available: **Sjöström 2001** (rat V1 L5 pairing-frequency × timing; LTP/LTD
magnitude). Digitized summary points (10 freq×timing + 4 Poisson-rate) were
extracted to `data/raw/plasticity/measured_plasticity.json`
(`data-manifests/plasticity.yaml`). Rodent → cross-species (INFERRED for human).
Other candidates: hiPSC thalamocortical assembloids (human model, organoid);
DANDI 000399 mouse BTSP; human PAS/TMS (systems-level proxy, not synaptic).

## B3 — mechanism comparison (EXP-P01 + EXP-P01b DONE)

Implemented and compared: pair-STDP, triplet-ready STDP traces, calcium-based
Graupner-Brunel (`projectv/synapses/plasticity.py`).

**EXP-P01b** (`experiments/biological_neuron/exp_p01b_sjostrom.py`) fit each
model to the 10 measured Sjöström (frequency × timing) points (SEM-weighted),
resolving the EXP-P01 negative:

| model | weighted RMSE | reproduces LTD→LTP flip (Δt=−10) |
|---|---|---|
| fixed (no plasticity) | 3.03 | — |
| timing-only STDP (freq-independent) | 2.56 | **No** (structural) |
| pair-STDP (online) | 2.75 | yes, but as a trace-overlap side-effect; fits poorly |
| **calcium (Graupner-Brunel)** | **1.75** | **Yes** (0.1 Hz −0.38 → 50 Hz +0.48) |

**Finding:** the calcium-based model reproduces the biological frequency-
dependence *best* and captures the hallmark LTD→LTP transition at Δt=−10 that a
frequency-independent rule structurally cannot — i.e. **frequency-dependent
plasticity needs a mechanism (calcium accumulation), not just a timing window.**
**Negative preserved:** even the best fit is ~1.75 SEM off (deterministic G-B,
limited 6-parameter fit) — not a quantitatively faithful reproduction. And this
is **rodent (rat V1), cross-species, a reproduction fit (not held-out), INFERRED
for human.**

## B4 — memory-relevant state (EXP-VF03 / EXP-S01)

Demonstrated: a synapse/circuit **retains** a learned weight change after the
inducing stimulus stops (silent gap) and restores it **exactly** from a
checkpoint (`exp_vf03_plasticity.py`, `exp_s01_integrated_circuit.py`;
`state_fidelity`). Caveat (explicit): **a stable numerical weight is not, by
itself, biological memory fidelity** — the retention *time course* has not been
compared to a biological measurement (no human data; rodent LTP-maintenance data
would be the cross-species reference).

## Evidence summary

| Mechanism | Dataset | Held-out | Evidence level |
|---|---|---|---|
| Short-term plasticity (depression/facilitation) | Allen Synaptic Physiology (human) | cross-frequency joint fit | **biological_recording** |
| STDP window | literature rule | — | inferred_equivalence |
| Frequency-dependent LTP/LTD | Sjöström 2001 (rodent) | not yet fit (EXP-P01b staged) | reference_simulation |
| Retention / checkpoint | — | — | none (numerical only) |

## Next (ranked)
1. **EXP-P01b** — fit Graupner-Brunel to Sjöström; reproduce frequency-dependent
   LTD→LTP (rodent, labeled). Resolves the EXP-P01 negative with real data.
2. **Retention time-course** vs a rodent LTP-maintenance dataset.
3. Pursue any accessible human plasticity signal (hiPSC/PAS-TMS) as an explicit
   proxy, clearly labeled.
