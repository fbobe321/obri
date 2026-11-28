# EXP-NF02 — Minimal Neuron-Controlled Switch (Virtual Environment)

**Date:** 2026-11-08 · **PRD:** v1.4 Workstream B · **Cell:** 676839274 (human, DANDI 000023)
**Experiment:** `experiments/EXP-NF02/exp_nf02_neuron_switch.py`
**Module:** `projectv/embodiment/switch.py` (`NeuronSwitch`, `compare_to_biology`)

> The switch is an **engineered readout** of the neuron's electrical activity,
> **not** a claim that switching is its biological function (PRD §5.2). Its
> purpose is to make the reconstructed neuron's behaviour observable and to
> compare it, under the *same* injected current, against the biological recording.

## What it is

A single reconstructed neuron — the **same AdEx model class EXP-NF01 fits** for
cell 676839274, not a separate toy neuron (PRD §5.1) — drives a binary output
device. The readout turns action potentials into switch state:

- **momentary** — ON for a 6 ms pulse per spike (tracks every AP; adaptation
  shows as thinning pulses),
- **latch** — ON at the first spike, stays ON (a detector),
- **threshold** — ON while Vm exceeds a level (sub-AP depolarisation visible).

It is model-agnostic: it takes a `sim(i_pA, dt_s) → (V, spike_idx)` closure, so
any EXP-NF01 reconstruction plugs in unchanged.

## Demonstration (driven by the cell's OWN recorded currents)

```
[weak  ] I=  100 pA  model APs=0   bio APs=0    SWITCH |........................|   (stays OFF)
[strong] I=  290 pA  model APs=20  bio APs=24   SWITCH |....#############........|   (turns ON)
adaptation: ON-pulse ISI widens 30.1 ms → 54.0 ms over the sustained step
```

- **Weak stimulation** (100 pA): membrane depolarises but no AP → switch OFF.
- **Strong stimulation** (290 pA): action potentials → switch ON.
- **Sustained strong**: spike-frequency adaptation → ON pulses thin out (ISI
  30 → 54 ms) — a biological mechanism made directly observable.

## Biological comparison mode (PRD §5.4 — the scientific instrument)

On a mid suprathreshold sweep (210 pA) the environment runs the model switch and
a switch driven by the **recorded** voltage, under the same current:

```
I=210 pA   switch-state agreement = 0.981   (model 6 APs vs biology 15 APs)
  model  |............#.#.#.##.#.#................|
  biology|............############................|
```

**This makes discrepancies visible rather than hiding them (PRD §5.4).** The
0.981 state-agreement is **dominated by the long OFF period** (true negatives) —
taken alone it would be misleading. The spike raster exposes the real story: the
model **under-fires** (6 vs 15 APs) and fails to reproduce the dense early burst.
The honest readout is the raster + the count mismatch, not the inflated agreement
number — consistent with EXP-NF01's finding that this model class under-captures
the cell's strong early firing/adaptation.

## Acceptance (PRD §13)

- **AC-3 (minimal virtual embodiment):** ✅ a neuron-controlled switch driven by
  *actual simulated neuronal activity*, reproducible from the documented cell +
  sweep ids (`results/biological_neuron/runs/EXP-NF02_*/switch_readout.txt`).
- Uses the **same** neuron implementation as EXP-NF01 (PRD §5.1). ✅
- Comparison mode identifies discrepancies rather than hiding them. ✅
- Automated tests: `tests/test_embodiment_switch.py` (momentary/latch/threshold
  readouts, weak-vs-strong, biological-comparison agreement).

## Extensibility (PRD §5.5)

`NeuronSwitch` takes any `sim` closure and emits per-sample switch state, so it
already composes with: multiple neurons (several switches), synaptic drive
(feed one neuron's output current into another via `projectv/synapses`), and the
existing network closed-loop (`projectv/embodiment/interface.py`). No large
virtual organism is built in this phase (PRD §5.5).

## Reproduce
```bash
.venv/bin/python experiments/EXP-NF02/exp_nf02_neuron_switch.py
```
