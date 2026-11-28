# RECON-B1b — ALL-ACTIVE held-out reconstruction PRE-REGISTRATION (frozen before scoring)

Frozen 2026-11-27, BEFORE any all-active Γ was read. Reuses the B1 frozen split
manifest (`../frozen_manifest_full.json`) and the B1 within-cell reliability
ceilings + per-cell MDE (`../results_full.json`) unchanged. No re-fit, no new split.

## Model under test
Each cell's **shipped Allen all-active multi-compartment biophysical model**:
morphology = `{cid}_recon.swc` (AllActiveUtils truncates the reconstructed axon to
a 60 µm stub, `axon_type=truncated`, exactly as Allen's pipeline / M2), biophysics =
`{cid}_allactive_fit.json` (42-entry genome + passive + conditions). Built with the
official AllenSDK biophysical pipeline (`load_description`→`create_utils`→
`generate_morphology`→`load_cell_parameters`), NEURON 9.0.2, venv310 (py3.10,
allensdk 2.16.2). The all-active model is **NOT re-fit to the recording** — it is
Allen's own fit → this tests **MODEL-CLASS / morphology reconstruction fidelity**,
NOT new individual-specificity.

## Primary endpoint (identical to B1, same sweeps/epoch/metric)
Held-out **Noise-2** frozen-noise sweeps (`predict_Noise2`, seed-disjoint from the
AdEx fit's Noise-1), epoch **[10, 21] s**, Γ coincidence factor (Jolivet–Kistler,
Δ = 3.0 ms, chance-normalized), data spikes from the full-rate recording (−20 mV /
2 ms refractory). Primary comparison, per cell, per held-out sweep:

  **Γ(all-active)  vs  Γ(AdEx own-fit, from B1)  vs  Γ(passive floor)**

against the within-cell reliability ceiling + per-cell MDE (both from B1, frozen).

## Compute-bounded choices (pre-registered, fair)
- Sim dt = **0.025 ms** (40 kHz, NEURON's aliasing floor; Allen default 0.005 ms is
  8× heavier and infeasible for 11 s noise sweeps on CPU). Fixed a priori.
- **Clipped window [9, 21] s**: the noise stimulus is **exactly 0 pA during
  [6,10] s and [14,18] s** (verified), so the cell is at rest at t=10 s; a 1 s
  zero-current pre-roll from t=9 reproduces the t=10 state without simulating
  [0,9] s. Scored epoch is still [10,21] s. Model spikes detected on raw soma Vm
  (no junction shift; spike TIMING is offset-robust — the B1/M2 "suprathreshold Vm
  amplitude is NOT a pass/fail channel" lesson is carried).
- Cells: the **9 B1 primary-eligible** cells; run as many as the ~40 min CPU budget
  allows (4 workers, one process per cell, per-cell checkpoint → resumable). If the
  budget is exhausted, the realized subset is reported honestly (smallest viable set
  acceptable per directive).

## Primary question (frozen)
Does the all-active biophysical model (which USES morphology) predict held-out
frozen-noise spike timing **better than** the reduced single-compartment AdEx (B1)
and passive? Report Δ = Γ(all-active) − Γ(AdEx), per cell + aggregate, vs the
within-cell reliability ceiling and per-cell MDE. Positive, null, and negative are
all valid pre-registered outcomes. Suprathreshold Vm amplitude is not a pass/fail
channel; primary = spike timing. No individual-specificity claim (all-active is not
individual-refit).

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
