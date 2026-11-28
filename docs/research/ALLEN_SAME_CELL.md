# EXP-HUM06 — Same-cell human morphology + ephys: does MEASURED structure beat a point model?

**Date:** 2026-11-12 · **Track:** human cortical (Neuron+Reconstruction) ·
**Builds on:** EXP-HUM05 (paired-data discovery), EXP-HUM02 / EXP-N01-N02 (morphology-free
held-out human ephys) · **Data:** Allen Cell Types Database (human, same-cell SWC + ephys)
**Compute:** local NEURON 9.0.2, `.venv/bin/python` · **Artifacts:** `experiments/EXP-HUM06/`

## The question

EXP-HUM05 found the one genuinely-in-reach **same-specimen** human structure+function pairing:
Allen Cell Types human neurons that carry BOTH a reconstructed morphology (SWC) **and**
patch-clamp ephys of the **same recorded cell**. EXP-HUM06 uses it to ask the directive's
question at single-cell scale:

> Does a **morphology-constrained** neuron model — the cell's own measured dendritic/axonal
> geometry loaded into NEURON — predict that cell's **held-out** ephys **better** than the
> **morphology-free** AdEx point model (EXP-HUM02 / N01-N02), or does the point model match it?

Here **morphology is a MEASURED structural constraint, not a free parameter**. That is the new
thing versus EXP-HUM02, where the human cell was fit with no structural information at all.

## Cells used (same-cell pairing)

Two human cells, each with its own SWC reconstruction + ephys NWB (provenance, URLs, sha256 in
`data-manifests/allen_celltypes_subset.json`; raw data gitignored under
`data/raw/allen_celltypes/`):

| specimen | donor | recon | morphology (SWC) | area → C @cm=1 | measured C | ephys |
|---|---|---|---|---|---|---|
| 531526539 | H16.06.007 (26 y) | 582653938 | 244 sections (1 soma, 30 basal, 58 apical, 155 axon) | 21 108 µm² → **211 pF** | 177 pF | Long-Square f-I, 50 kHz |
| 488386504 | H15.06.016 (27 y) | 623320232 | 235 sections (axon fragmented, 22 roots) | 18 920 µm² → **189 pF** | 154 pF | Long-Square f-I, 50 kHz |

**Morphology is a meaningful measured constraint, not arbitrary:** the whole-cell capacitance
implied by the reconstructed surface area at the biophysical `cm = 1 µF/cm²` (211 / 189 pF) lands
within ~20-25 % of the capacitance measured electrically from the cell's own subthreshold sweeps
(177 / 154 pF). Structure and function agree on the same cell.

## Models (both fit to the SAME training sweeps, scored on the SAME held-out sweeps)

- **Morphology-constrained (NEURON, 3 fit params).** The cell's SWC is imported into NEURON as a
  full multicompartment tree — geometry, area and branch topology are **measured, fixed**. `pas`
  everywhere (`e_pas` = measured V_rest, `cm` = 1 fixed, so the membrane time constant is a
  *prediction* of measured-area × measured-Rin, not a knob). Classic Hodgkin-Huxley Na/K in the
  spike-initiating zone (soma + axon). Only three **densities** are fit: `g_pas` (to the
  subthreshold sweeps) and somatic/axonal `gnabar`, `gkbar` (to training spike counts). The
  dendritic tree is a purely passive load — morphology shapes the current sink.
- **Morphology-FREE AdEx point model (6 fit params).** The EXP-HUM02 / N01-N02 baseline, unchanged:
  whole-cell passive measured from the same cell + six fitted AdEx spiking params. **No spatial
  structure.**

Both receive the **identical** recorded current (same crop + 10 kHz downsample) and predict the
**same held-out** sweeps (interpolation split, odd-indexed suprathreshold held out, as in
EXP-HUM02). Metrics median-aggregated over held-out sweeps: **subthreshold** Vm correlation & RMSE
(spikes masked — the fair apples-to-apples fidelity, since HH spikes overshoot to +40 mV while
AdEx marks a 20 mV peak), Γ spike-coincidence, spike-count error.

## Result — measured morphology does NOT beat the point model

| cell | model | params | sub-corr | sub-RMSE | nRMSE | Γ | spk-cnt err |
|---|---|---:|---:|---:|---:|---:|---:|
| 531526539 | **morphology-constrained** | 3 | 0.982 | 9.85 mV | 0.76 | 0.00 | 9 |
| 531526539 | AdEx (morphology-free) | 6 | 0.989 | **9.19 mV** | 0.71 | 0.00 | **5** |
| 488386504 | **morphology-constrained** | 3 | 0.994 | 10.30 mV | 0.73 | **0.12** | 3 |
| 488386504 | AdEx (morphology-free) | 6 | 0.995 | **9.14 mV** | 0.65 | 0.00 | 3 |

**Reading it honestly:**

- **Subthreshold voltage: a tie.** Both models track the held-out subthreshold trace almost
  identically (corr 0.98-0.99); AdEx is marginally better on sub-RMSE (by ~0.7-1.2 mV). **Adding
  the cell's measured morphology does not improve held-out subthreshold prediction** — the point
  model's whole-cell passive already captures the cell's RC behaviour, and the extra spatial detail
  buys nothing at the soma under somatic current injection. (The one flicker of a structure signal:
  on cell 488386504 the morphology model gets a small positive Γ = 0.12 where AdEx gets 0.)
- **Spiking: the point model matches or wins.** The morphology-constrained HH model, using classic
  **squid** kinetics at 6.3 °C, cannot reproduce the **graded** human f-I: on cell 531526539 the
  real cell climbs 1 → 9 → 14 → 18 spikes across 170-290 pA, while the single-density HH model stays
  near-silent (0-1 spikes) and then **runs away** (35 spikes at 290 pA) — the same over-firing
  failure LIF showed in EXP-HUM02. Its training spike-count error stays high (51 / 20) because no
  single Na/K density fits a near-all-or-none f-I. AdEx's adaptation current holds high-drive firing
  in check and matches or beats the HH model on spike count (5 vs 9 on cell 1; tied on cell 2). The
  Na density chosen (0.5 / 0.7 S/cm²) is **interior** to the search grid (extended to 1.0), so this
  is a genuine kinetics limitation, not a fitting-boundary artifact.

**Verdict (both cells):** the **morphology-free AdEx point model matches and slightly beats** the
morphology-constrained model on this cell's held-out ephys. **Measured morphology does not improve
single-cell held-out electrical prediction here.** The binding limitation is **channel kinetics /
adaptation**, not structure: squid HH lacks the human channel kinetics and the M-/SK-type
adaptation currents that shape the real graded f-I. Those true channels are **unknown** → E3 stays
`not_evaluable`.

## Scope (precise)

- This is **held-out biological PREDICTION (electrical)** on ONE real human neuron, now with a
  **MEASURED structural constraint** — the cell's own reconstructed morphology — on the **same
  cell**. That is a genuine (if partial) **same-specimen structure+function pairing** at
  **single-cell** scale.
- **Morphology is validated measured structure, NOT a free parameter.** It is load-bearing (it sets
  the area, capacitance and dendritic sink) and it is corroborated by the independent electrical
  capacitance measurement (area→C ≈ measured C). This is the step EXP-HUM02 could not take.
- **E3 (recovering the cell's true channel identities/kinetics) remains `not_evaluable`** — we do
  not know this neuron's real channels (squid HH is an inferred stand-in, noted as a known limit in
  `projectv/cellular/hh_neuron.py`). Morphology being measured does **not** make channels measured.
- **Single cell, not circuit.** No synapses, no connectivity. The honest circuit-scale gap (no
  human EM + co-registered function) is unchanged (EXP-HUM05 rank 5).
- **Reconstruction caveat:** Allen axon reconstructions are partial; cell 488386504's SWC imports
  as 22 disconnected trees (fragmented axon). Disconnected fragments are electrically inert at the
  soma, but the axonal geometry is incomplete — one more reason the structural constraint is real
  but imperfect.

## Honest one-line answer

On two same-cell human pairings, **loading the neuron's own measured morphology did not beat the
morphology-free AdEx point model** at predicting its held-out ephys: subthreshold prediction is a
tie (corr ≈ 0.98-0.99) and the point model's adaptation gives it the edge on spiking. Morphology is
a *validated, load-bearing measured constraint* (its area→capacitance matches the electrically
measured value), but **structure alone does not improve single-cell electrical prediction** — the
limitation is unknown human **channel kinetics/adaptation** (E3 not_evaluable), not geometry.

## Reproduce

```
.venv/bin/python experiments/EXP-HUM06/acquire.py            # download SWC + ephys (gitignored)
.venv/bin/python experiments/EXP-HUM06/run_hum06.py          # both cells (subprocess per cell)
.venv/bin/python -m pytest tests/test_hum06.py -q
```

Files: `experiments/EXP-HUM06/{acquire,allen_loader,morph_model,run_hum06}.py`,
`experiments/EXP-HUM06/results/`, `data-manifests/allen_celltypes_subset.json`,
`tests/test_hum06.py`.
