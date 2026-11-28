# G-N1.0 — Validation Report

**Gate:** G-N1.0 (Track B foundation) · **Status:** foundation complete; findings below
**Date:** 2026-11-05 · **Backlog:** Track B (see `docs/GN1_SPEC.md`)

> **Honesty header.** Unlike the Track-A Shiu reproduction (which measured
> agreement with another *simulation*), the metrics here are compared against
> measurements of a **living human neuron** — scorecard
> `validated_against = biological_recording`. The comparison uses Allen
> *summary features* (not yet per-sweep traces; those come in G-N1.2).

## 1. What was built

| Deliverable | Artifact |
|---|---|
| Cellular simulation environment | NEURON 9.0.2 + RxD, verified (electrical + reaction-diffusion smoke tests) — `projectv/cellular/neuron_env.py` |
| Pinned environment | `requirements-track-b.txt` |
| Human neuron reference data | Allen specimen **508279351** (MTG spiny/pyramidal): morphology SWC (10,529 points) + summary ephys features — `data-manifests/track_b_cellular.yaml` |
| Biological mechanism inventory | `docs/NEURON_MECHANISM_INVENTORY.md` |
| Baseline model | reduced single-compartment HH — `projectv/cellular/single_cell.py` |
| Validation experiment | `experiments/gn1_0_validate_neuron.py` (logged to `results/runs/GN1.0_*`) |

## 2. Reference neuron (all values MEASURED from one living cell)

Allen Cell Types Database specimen 508279351 (`H16.06.004.01.04.01`), human
middle temporal gyrus, spiny (pyramidal), with full dendritic + axonal
reconstruction. Summary features used here:

| Feature | Value | Role in split |
|---|---|---|
| Resting potential | −80.5 mV | fit (subthreshold) |
| Input resistance | 78.0 MΩ | fit (subthreshold) |
| Membrane τ | 27.3 ms | fit (subthreshold) |
| Rheobase | 260 pA | **held out** (suprathreshold) |
| f-I slope | 0.032 Hz/pA | **held out** (suprathreshold) |
| Adaptation index | 0.32 | **held out** (suprathreshold) |

**Split declared before fitting:** fit the model's *passive* (subthreshold)
behaviour only; *predict* all spiking (suprathreshold) behaviour. This is a
genuine subthreshold→suprathreshold generalization test.

## 3. Result

**Fit (passive) — excellent:**

| Feature | Biological | Model | Rel. error |
|---|---|---|---|
| Resting potential | −80.5 mV | −79.5 mV | 1.3% |
| Input resistance | 78.0 MΩ | 80.2 MΩ | 2.9% |
| Membrane τ | 27.3 ms | 27.3 ms | 0% (set analytically) |

**Held-out (spiking) — poor, with a diagnostic failure mode:**

| Feature | Biological | Model | Note |
|---|---|---|---|
| Rheobase | 260 pA | 550 pA | 2.1× too high |
| f-I slope | 0.032 Hz/pA | ~0 | undefined — see below |
| Adaptation index | 0.32 | undefined | undefined — see below |

The baseline fires **a single onset spike and then enters depolarization
block** at every suprathreshold current (1 spike from 550–750 pA, 0 below).
It never fires repetitively, so f-I slope and adaptation are undefined, not
merely mis-valued.

## 4. Interpretation (why this is the *expected, useful* result)

The failure is mechanistic and informative, not a bug:

1. **High-Rin passive fit + weak leak.** Matching Rin = 78 MΩ forces a small
   leak conductance. Once the squid-HH Na current depolarizes the cell, there
   is too little repolarizing conductance to bring it back, so it sticks in a
   depolarized, Na-inactivated state → depolarization block after one spike.
2. **Squid-HH K is insufficient.** Sustained repetitive firing in real
   human cortical neurons depends on fast delayed-rectifier K (Kv3) and other
   K currents absent from the squid-HH `hh` mechanism.
3. **No adaptation machinery.** There is no M-type (I_M) or Ca-dependent
   (SK) current, so even if it fired repetitively it could not reproduce the
   measured adaptation index.

This is exactly the **mechanism complexity ladder** in action (GN1_SPEC §3):
passive fitting alone, with generic/cross-species active channels, provably
fails to generalize to spiking — which identifies, as *measured evidence*
rather than assertion, the mechanisms G-N1.2 must add. It also reinforces the
inventory's judgment that human channel kinetics are INFERRED, not MEASURED.

## 5. Recommendations for G-N1.2 (electrical core)

Add, on the real SWC morphology, the minimal active set the mechanism inventory
proposed, and fit it to the Allen sweeps:

- **Na_v** (+ small persistent), **Kv3 fast delayed-rectifier**, **A-type K**,
  **M-type K (I_M)** for adaptation, **HCN/I_h** for sag (human-distinct), leak.
- Provisional **HVA Ca_v + lumped Ca pool + SK**, included only if I_M + Na_v
  slow inactivation are insufficient for the adaptation metric.
- Fit with BluePyOpt / a multi-objective optimizer against Allen current-clamp
  sweeps; channels described in NeuroML2. This requires compiling `.mod`
  mechanisms (`nrnivmodl`) — a deferred install beyond the built-ins used here.
- Upgrade the held-out comparison from summary features to **per-sweep traces**
  (download the specimen's NWB), enabling spike-time and trace-level metrics.

## 6. Blockers / limitations (honest)

- Validation is against Allen **summary features**, not per-sweep recordings;
  per-sweep (NWB) held-out validation is deferred to G-N1.2.
- Single compartment (not the real morphology yet) — morphology is acquired and
  summarized, but the baseline lumps it; morphological simulation is G-N1.2.
- Human channel kinetics remain INFERRED/cross-species everywhere; no microscopic
  parameter here is measured-in-human.
- One cell only; cross-cell / cross-type variability is future work.

## 7. Reproduce

```bash
.venv/bin/python experiments/gn1_0_acquire_allen.py       # fetch Allen data + manifest
.venv/bin/python experiments/gn1_0_validate_neuron.py     # fit + predict + score
.venv/bin/python -c "from projectv.cellular import environment_report; print(environment_report()['all_passed'])"
```
