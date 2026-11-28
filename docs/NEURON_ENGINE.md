# Biologically Grounded Neuron Engine — EXP-N01/N02 Report

**Date:** 2026-11-05 · **PRD:** v1.2 · **Milestone:** G-N1 (working biological neuron) + first G-N2 ablation
**Validation target:** DANDI 000023 human Patch-seq (living cell) — `validated_against=biological_recording`

> Reproducing a recorded voltage trace demonstrates **electrical predictive
> fidelity under the tested conditions**, not biochemical or cellular
> equivalence (PRD §5.3). Human channel kinetics remain INFERRED.

## 1. Architecture (how it maps to PRD §4)

The engine separates **biology / compute backend / validation**, built on
existing Project V packages (no duplication):

| PRD concern | Implementation |
|---|---|
| Neuron models (biology) | `projectv/cellular/traces.py` (passive, LIF, AdEx — numpy reference) + `projectv/cellular/hh_neuron.py` (HH, **NEURON backend**) |
| Protocol / adapter | inject the *recorded* stimulus current → voltage trace + spikes; same protocol runs on numpy and NEURON backends (PRD §4.1) |
| Data adapter | `projectv/living/nwb_loader.py` (NWB icephys) |
| Validation metrics | `traces.py`: spike-count error, Γ spike-coincidence (Jolivet), subthreshold-Vm RMSE |
| Registry / scorecard | `projectv.experiments` (provenance, `validated_against`) |

Backends demonstrated: **numpy reference** (passive/LIF/AdEx) and **NEURON**
(HH). GPU/event-driven/FPGA are deferred (PRD §7.2–7.3); no hardware authorized.

## 2. EXP-N01 — single-neuron electrical reproduction

Cell **676839274** (human, DANDI 000023), 2.0 s long-square protocol; passive
measured Rin ≈ 102 MΩ, Vrest −75.5 mV (τ estimate fell back to 15 ms for this
cell — a known weak spot). 12 training sweeps (incl. subthreshold), 4 held-out
suprathreshold sweeps. Each model is fit to the training sweeps (spike-count
objective) and predicts held-out sweeps by injecting their recorded current.

## 3. EXP-N02 — complexity ablation (held-out)

| Model | Fit params | Median spike-count err | Median Γ (timing) | Median subthreshold RMSE | Wall/bio-s (CPU) |
|---|---|---|---|---|---|
| passive | 0 | 12.0 | 0.00 | **4.62 mV** | 0.003 |
| LIF | 3 | 8.5 | **0.047** | 6.95 mV | 0.004 |
| **AdEx** | 6 | **6.5** | 0.027 | 6.30 mV | 0.04 |
| HH (squid, NEURON) | 2 | 19.0 | 0.043 | 13.15 mV | 0.04 |

(Lower is better except Γ, where 1 = perfect, 0 = chance.)

### Findings (honest)

1. **The engine reproduces traces.** EXP-N01's pipeline — inject recorded
   current, simulate, compare to recorded voltage on held-out sweeps — works
   end-to-end on a real human neuron, with quantified held-out metrics.
2. **Added mechanism did NOT monotonically help** (EXP-N02's core question).
   AdEx (adaptation) gives the best held-out **spike-count** prediction; LIF is
   close; **passive** is best on **subthreshold** Vm (as expected). HH with
   classic squid kinetics does **not** improve — whether seeded to under- or
   over-fire it mispredicts counts and has the worst subthreshold RMSE, at 10×
   the compute of LIF.
3. **Spike *timing* is poorly predicted by all models** (Γ ≤ 0.05 ≈ chance).
   This is the key limitation: fitting to spike *counts* with simple models
   does not recover held-out spike timing.
4. **HH's failure is a fitting/kinetics issue, not proof conductance models are
   worse.** Matching the measured Rin forces a soma area at which standard HH
   densities sit near rheobase; a spike-count objective has no gradient while
   stuck at 0 spikes; and squid kinetics are wrong for human cortex at
   physiological temperature. The honest conclusion is that conductance-based
   modelling needs **proper human channel kinetics + trace-level multi-objective
   fitting** (BluePyOpt-style), not that it is inferior.

### What this answers

*How much neuron complexity is necessary for accurate electrical prediction?*
On this cell: a simple **adaptive** model (AdEx) is the best cheap predictor of
spike counts; more mechanism (HH) without correct kinetics and proper fitting
adds cost without accuracy; and **no simple model predicts spike timing** —
that is the open target for G-N2.

## 4. CPU benchmark & prospective GPU (PRD §7)

Reference CPU cost (wall-seconds per biological second, single cell, this host):
numpy passive/LIF ≈ 0.003–0.004; AdEx ≈ 0.04; NEURON HH ≈ 0.04. All are
pure-Python/scalar reference implementations. Prospective GPU optimizations
(deferred, must preserve numerical tolerance vs this reference): vectorized
state updates across a neuron population, batched event delivery, sparse
connectivity — relevant at EXP-N08 scaling, not for a single cell.

## 5. EXP-N03+ — chemical-synapse dataset inventory (specified, not built)

Chemical-synapse mechanisms can't be validated from current-clamp electrical
recordings. Candidate datasets are inventoried in
`docs/CHEMICAL_SYNAPSE_DATASETS.md` / `data-manifests/chemical_synapse_candidates.yaml`
(9 candidates). Headline: the **Allen Synaptic Physiology** dataset (mouse V1 +
**human MTG** multipatch) is the only native-human source and covers paired
EPSP/IPSP + short-term plasticity; isolated receptor currents, human calcium
imaging, and human LTP/LTD/STDP have **no good public human dataset** (rodent or
hiPSC-model only → INFERRED for human). Chemical/plasticity milestones (G-N3+)
remain gated on these.

## 6. Milestone status (PRD v1.2 §9 acceptance)

| Acceptance criterion | Status |
|---|---|
| ≥1 real human neuron loaded & validated | ✅ |
| Baseline model reproduces & predicts recorded responses | ✅ (passive subthr.; AdEx spike count) |
| Held-out electrical prediction metrics available | ✅ (count err, Γ, subthreshold RMSE) |
| Multiple model-complexity levels compared | ✅ passive/LIF/AdEx/HH |
| Deterministic when configured | ✅ (seeded; reference sims deterministic) |
| Tests: state updates, stimulus, stability, recording | ✅ `tests/test_traces.py` |
| Compute measured | ✅ (§4) |
| Registered with provenance/evaluation | ✅ registry + scorecard |
| Docs distinguish biological validation vs sim-vs-sim | ✅ (`validated_against`) |

**G-N1 met; first G-N2 ablation done.** Stopping here per directive §10 (report
before large-scale circuits). Chemical (G-N3), plasticity (G-N5), and scaling
(G-N6) are specified but not claimed — each needs its own biological validation.

## 7. Recommended next (ranked)

1. **Trace-level multi-objective fitting (G-N2 proper):** fit to voltage
   waveform + ISI + AP features (BluePyOpt), free densities, proper human/HH
   kinetics — target held-out **spike timing** (Γ), the current failure.
2. **EXP-N03 chemical synapse:** acquire a bounded Allen Synaptic Physiology
   human-MTG subset; validate AMPA/GABA-A PSP amplitude/kinetics + short-term
   plasticity (the only native-human-validatable chemistry).
3. **Multicompartment** (where morphology matches a recorded cell) — resolves
   the Rin↔area coupling that handicapped single-compartment HH.
4. **EXP-N08 scaling** once a single validated unit exists.

## 8. Reproduce

```bash
.venv/bin/python experiments/biological_neuron/exp_n01_n02.py
```
