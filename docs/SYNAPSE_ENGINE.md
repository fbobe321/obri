# Chemical Synapse & Plasticity Engine (Tracks C / P)

**Date:** 2026-11-06 · **PRD:** v1.3 (fidelity before performance) · **Gates:** G-VF2 (synapse), G-VF3 (adaptive circuit)

> PRD v1.3 evidence levels are tracked explicitly in the scorecard: every metric
> declares `validated_against` ∈ {measured_biological (biological_recording/
> _behavior), simulator_agreement, inferred_equivalence, unvalidated_assumption}.

## Components (built on the existing neuron engine)

`projectv/synapses/`:
- `receptors.py` — AMPA, NMDA (Jahr-Stevens Mg²⁺ block), GABA-A double-exponential conductances.
- `chemical.py` — `ChemicalSynapse` = Tsodyks-Markram release (facilitation u, depression x) + receptors; deterministic or seeded-probabilistic vesicle release. Presets: `glutamatergic`, `gabaergic`.
- `plasticity.py` — pair-based STDP (eligibility traces).
- `electrical.py` — gap-junction coupling.
- `circuit.py` — coupled integrator: presynaptic spike train → synapse → post cell (passive / LIF / voltage-clamp), paired-pulse helper.

All receptor/release *kinetics* are literature values for mammalian cortex →
`inferred_equivalence` / `unvalidated_assumption` unless checked against a
measurement.

## EXP-VF02 — digital synapse, validated vs measured human synapses ✅

**Part 1 — mechanism (inferred):** glutamatergic EPSP 0.81 mV; **NMDA ×12.6
current increase −70→+40 mV** (Mg²⁺ block); GABA-A outward current at −55 mV
(inhibition); paired-pulse depression (0.70) vs facilitation (1.52). A single
synapse's EPSP is subthreshold (0/20 pre→post spike transmission) — biologically
correct: cortical spikes require many summating inputs.

**Part 2 — MEASURED human validation (`biological_recording`):** against the
**Allen Synaptic Physiology** dataset (small DB, 177 MB; human MTG multipatch;
`data/raw/aisynphys/measured_synapses.json`, 14 human connections;
`docs/SYNAPSE_MEASUREMENTS.md`):

| | result |
|---|---|
| measured human PPR range | 0.28 – 1.38 (depressing ↔ facilitating) |
| digital synapse reproduces | **14 / 14 within 0.05** PPR (median error 0.0) |
| fitted release U | 0.43 – 0.95 (biologically plausible) |
| measured decay-τ range | 5.6 – 118 ms |

**Finding:** the Tsodyks-Markram release model is **adequate to reproduce the
full measured range of human cortical short-term plasticity** with plausible
release parameters. (Caveat: PPR is a single scalar per connection, so this is
model-class *adequacy*, not a held-out prediction; the strongly-depressing 0.28
synapse pushed U to its 0.95 bound, slightly under-depressing — a lead for a
two-pool release model.) Amplitudes/decay-τ are aisynphys curve-fits of real
averaged responses.

## EXP-VF03 — experience-dependent change in a minimal circuit (mechanism demo)

Pair-based STDP on a 2-input → 1-post motif:
- **STDP window** asymmetric (causal Δt>0 potentiates, acausal Δt<0 depresses).
- **Acquisition:** causal input 0.50→0.87 (potentiated); acausal 0.50→0.00 (depressed).
- **Retention:** weights stable across a 5 s silent gap.
- **State fidelity:** weights restore exactly from checkpoint.

**Honesty:** literature STDP rule → `reference_simulation` / `inferred_equivalence`;
**not** biologically validated. The dataset inventory
(`docs/CHEMICAL_SYNAPSE_DATASETS.md`) found **no good public human LTP/LTD/STDP
dataset** (rodent / hiPSC-model only), so learning/memory fidelity cannot yet be
validated against human measurement — an explicit gap, not a passed gate.

## Fidelity-scorecard status (PRD v1.3 §6)

| Dimension | Best evidence so far |
|---|---|
| Electrical | biological_recording (EXP-N01/N02; spike timing vs ceiling, G-N2) |
| Chemical | inferred_equivalence (NMDA/GABA mechanisms) |
| **Synaptic** | **biological_recording** (human PPR reproduced, EXP-VF02) |
| Learning | reference_simulation (STDP demo; human data gap) |
| Memory | reference_simulation (retention demo) |
| State | checkpoint continuation (exact) |
| Structural / Functional | not yet addressed |

## Phase 2 — held-out validation, mechanism comparison, integration (2026-11-06)

### EXP-VF02b — held-out STP prediction (stronger than fitting) ✅

Beyond fitting PPR (EXP-VF02): fit a release model to each human synapse's
**train depression** (PPR + 50 Hz induction) and **predict the held-out 250 ms
recovery**. Compares single-pool TM vs a two-timescale (fast+slow) depression
model. 20 human synapses (Allen Synaptic Physiology).

| Model | Median held-out recovery error | Better in |
|---|---|---|
| **single-pool TM** | **0.086** | 15/20 |
| two-timescale | 0.115 | 5/20 |

**Finding (fidelity-vs-complexity, honest & counterintuitive):** the simpler
single-pool model **generalizes better** to the held-out recovery; the extra
timescale **overfits** the two training targets and predicts worse. On this
(single-frequency) data, added mechanism is **not** justified. `biological_recording`.
*Caveat:* the small DB has only 50 Hz and no raw per-pulse traces, so this is a
single-frequency induction→recovery test (the strongest the data allows); a
multi-frequency test needs the full DB. aisynphys metric definitions may differ
from ours in absolute terms, but the single-vs-two-pool comparison is internally
valid (identical protocol).

### EXP-P01 — plasticity-mechanism comparison (contradictory finding)

Pair-STDP vs calcium-based (Graupner-Brunel) on STDP window + frequency
dependence. Biological target (Sjöström 2001, **rodent**): low-freq pairing→LTD,
high-freq→LTP at the same positive lag.

**Finding (negative/contradictory):** with literature parameters, **neither rule
reproduces the biological frequency dependence.** Pair-STDP *does* become
frequency-dependent (Δw: +0.33 @1 Hz → −0.49 @50 Hz) but in the **wrong
direction** (high-freq LTD — an artifact of overlapping eligibility traces);
calcium-based stays weakly potentiating (no sign change) with these params.
Reproducing frequency-dependent plasticity is **not automatic** — it needs
careful parameterization, and validating it needs data we don't have for human.
`reference_simulation`; biological goalpost is rodent (cross-species).

### EXP-S01 — integrated electrochemical circuit (Track S) ✅

3-neuron circuit (input→E1→I, I⊣E1) combining AdEx electrical + chemical
synapses (AMPA/NMDA/GABA + TM release) + STDP on one clock (`projectv/circuits/`):
- **electrochemical propagation:** input 20 → E1 11 → I 10 spikes;
- **E/I regulation:** feedback inhibition cut E1 firing (13→11);
- **adaptation:** STDP potentiated input→E1 (w 1.0→2.7);
- **state fidelity:** weights stable across a silent gap; exact checkpoint restore.

Connections are *effective/lumped* (so a connection can drive a postsynaptic
spike; a single cortical synapse cannot). The synaptic layer is measured-validated
(EXP-VF02/02b); the circuit as a whole is a mechanism integration,
`reference_simulation` — not yet validated against a measured biological circuit.

## Reproduce

```bash
.venv/bin/python experiments/biological_neuron/exp_vf02_digital_synapse.py
.venv/bin/python experiments/biological_neuron/exp_vf02b_heldout_stp.py
.venv/bin/python experiments/biological_neuron/exp_vf03_plasticity.py
.venv/bin/python experiments/biological_neuron/exp_p01_plasticity_rules.py
.venv/bin/python experiments/circuits/exp_s01_integrated_circuit.py
```

## Next (ranked)

1. **EXP-VF01 electrical-vs-electrochemical** on a real circuit once a matched
   pre/post pair is modeled; two-pool release for strongly-depressing synapses.
2. **Human plasticity data** is the key gap for Tracks P learning/memory — pursue
   rodent LTP/LTD (clearly cross-species/INFERRED) until human data exists.
3. **G-VF3 proper:** validate the STDP circuit against a measured plasticity
   induction protocol (rodent first, labeled).
