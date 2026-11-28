# Integrated Electrochemical Digital Neuron (Workstream C)

**Date:** 2026-11-07 · **PRD:** v1.3 · **Gate:** toward G-VF4 (integration)
**Status:** mechanism integration working + numerically quality-controlled; circuit-level biological validation is future work.

## C1 — component audit

| Component | Module | Status |
|---|---|---|
| Passive / LIF / AdEx | `projectv/cellular/traces.py`, `circuits/network.py` | implemented; AdEx used in circuits |
| Hodgkin-Huxley | `projectv/cellular/hh_neuron.py` (NEURON) | implemented; squid kinetics (does not generalize — see NEURON_ENGINE.md) |
| AMPA / NMDA(Mg block) / GABA-A | `projectv/synapses/receptors.py` | implemented; literature kinetics (inferred) |
| Tsodyks-Markram release | `projectv/synapses/chemical.py` | implemented; **measured-validated vs human STP** (SYNAPSE_GENERALIZATION.md) |
| Gap junction | `projectv/synapses/electrical.py` | implemented |
| STDP / calcium (Graupner-Brunel) | `projectv/synapses/plasticity.py` | implemented; simulation-only (EXP-P01 negative) |
| Coupled network + checkpoint | `projectv/circuits/network.py` | implemented |

**Issue found & properly diagnosed this phase (corrected).** A quality test
caught V → −237 mV under sustained adaptation. Initial reaction was to add an
E_K floor — but on investigation (prompted by the project lead's caution that a
clamp may mask a deeper problem) a **dt-sensitivity test proved the undershoot
is a forward-Euler integration artifact, not biophysics**: with the floor
removed, min V was −29923 mV at dt=0.5, −953 at dt=0.1, −374 at dt=0.05, −91.5
at dt=0.01, −85.9 at dt=0.005 — i.e. it **diverges at coarse dt and converges to
~−85 mV as dt→0**. So the real fix is a **small timestep** (dt ≤ ~0.01 ms for
this AdEx), not a clamp. The `v_floor` was therefore demoted to a documented
**numerical safety guard** (default −120 mV; prevents NaN/blow-up only, rarely
engages at a correct dt) and EXP-S01 now runs at **dt = 0.01 ms**. Proper
long-term fix: exponential-Euler or adaptive stepping for the stiff AdEx spike
term (recommended next). A second, genuine biophysical effect also surfaced:
GABA-A's driving force reverses sign when V dips below E_Cl, so feedback
inhibition is sign-sensitive to operating voltage (handled by setting E_Cl below
the operating range for a clean E/I demo).

**Known gaps (not yet integrated):** explicit intracellular calcium engine and
buffers; signaling cascades; receptor density/location; dendritic compartments;
metabolism/organelles; neuromodulation. (See BIOLOGICAL_COMPLETENESS_MATRIX.md.)

## C2 — integrated state model

`IntegratedNeuron` (AdEx: V, adaptation w, with E_K floor) + `Connection`
(chemical synapse carrying its own receptor + Tsodyks-Markram release state,
optionally STDP-modulated weight), stepped by `Network` on one shared clock.
Synaptic state is kept separate from neuron state (biologically appropriate).
The interface admits additional receptors/mechanisms without changing the
stepping contract. No deep-learning layers or backprop are imposed.

## C3 — integrated demonstration (EXP-S01)

`experiments/circuits/exp_s01_integrated_circuit.py` — a 3-neuron circuit
(input → E1 → I, I ⊣ E1) exercises the full chain on one clock:
presynaptic stimulation → AdEx action potentials → Tsodyks-Markram release →
AMPA/NMDA/GABA-A receptor current → postsynaptic response → STDP weight change →
altered response under repeated stimulation → exact checkpoint/restore.
Result: electrochemical propagation (input 20 → E1 10–11 → I ~10 spikes), E/I
regulation (feedback inhibition removes ~2 E1 spikes), STDP potentiation
(w 1.0 → ~2.3–2.8), weights stable across a silent gap, exact state restore.
Connections are **effective/lumped** (one modelled connection = a bundle, so it
can drive a postsynaptic spike; a single cortical synapse's ~1 mV EPSP cannot).
`reference_simulation` — the synaptic layer is measured-validated, the circuit
as a whole is not.

## C4 — numerical / biological quality controls

`tests/test_integration_quality.py` verifies:
- **deterministic replay** — identical spike times on re-run (fixed seed);
- **state bounds** — release resources x∈[0,1], u∈[0,1]; conductances ≥0;
  STDP weight within [w_min, w_max]; V floored at E_K (no blow-up under 3 s
  sustained drive, V∈(−200, 60) mV);
- **causality** — postsynaptic voltage does not deflect before the presynaptic
  spike;
- **checkpoint integrity** — checkpoint → perturb → restore reproduces state exactly.

## Remaining biological gaps / next

1. **Explicit intracellular calcium** coupling release + NMDA + calcium-based
   plasticity (currently plasticity reads spikes, not a shared Ca signal).
2. **Circuit-level biological validation** — EXP-S01 is a mechanism integration;
   validating a *measured* small circuit (e.g. a connected pair from Allen
   Synaptic Physiology) is the next fidelity step.
3. Dendritic compartments / morphology (SWC acquired, not yet simulated).

## Reproduce
```bash
.venv/bin/python experiments/circuits/exp_s01_integrated_circuit.py
.venv/bin/python -m pytest tests/test_integration_quality.py -q
```
