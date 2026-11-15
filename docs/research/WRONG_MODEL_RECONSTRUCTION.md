# EXP-TC04 — Wrong-model reconstruction: can a simpler model fake the right one?

**Date:** 2026-11-11 · **PRD:** v1.7 §12 · **Evidence:** `synthetic_validation` (not a
real-brain claim, §16)

> EXP-TC03/TC03b shared the reference's model family. With a **real brain we won't know
> whether our model family is correct** (project lead). So this generates reference data
> from a RICHER generator — a recurrent **spiking** network (model M2) with **Hebbian
> plasticity** — and reconstructs it with the SIMPLER **neural-mass** model (wrong family:
> no spikes, no plasticity). Same observation pipeline (spatial pooling + HRF + TR).

## Result

**Stationary (pre-plasticity).** The wrong-family neural-mass model, fit only to the
spiking network's pooled BOLD, **reproduces** it (train r=0.918) and **generalizes to
held-out stimuli** (r=0.968). A model from the wrong family passes output *and* functional
equivalence on stationary data.

**Plasticity-driven change (the mechanism the mass lacks).** We taught a directed
**pop2 → pop0** association (co-stimulation + Hebbian strengthening; the two populations
sit in *different* pooled BOLD channels). Then we probed **pop2 alone**:

| probe pop2 → channel 0 (pop0) | response |
|---|---|
| pre-learning (spiking) | 0.75 |
| **post-learning (spiking)** | **15.97** (a large acquired response) |
| fitted non-plastic mass (fit pre-learning) | 0.55 (predicts baseline) |

The spiking network **learned** a new functional pathway (driving pop2 now activates pop0);
the pre-fit neural-mass, having fixed weights and no plasticity, **structurally cannot**
represent it and keeps predicting the pre-learning baseline.

## Interpretation

**Output/functional equivalence on stationary data does NOT certify the mechanism.** A
wrong-family model reproduced and generalized the observations yet was blind to a mechanism
(plasticity) the true system possesses. The missing mechanism became visible **only through
a learning/perturbation probe**, not through more stationary fitting. For a real brain of
unknown model family, this means **stationary fMRI fit is insufficient**: exposing omitted
mechanisms requires **perturbation and longitudinal/learning measurements**.

This complements EXP-TC03b: there, the *right-family* model fit from fMRI still missed
internal parameters (connectivity, hidden timescales); here, a *wrong-family* model misses
an entire mechanism class. Both point the same way — **behavioural equivalence is not
mechanistic fidelity**, and the remedy is targeted *additional* measurement (structural,
chemical, and now **perturbation/longitudinal**), not a better stationary fit.

## Honest caveats
- The Hebbian effect size here is **deliberately strong** (≈16× on the taught pathway →
  +2037% probe response); it is a clear *existence proof* of the dissociation, **not** a
  biologically calibrated learning rate. A weaker, graded version is future work.
- Synthetic throughout; the "wrong model" is still a simplification we chose. Real
  model-family uncertainty is larger and unquantified.
- The stationary equivalence (0.97) is itself only on this pooled-BOLD observation and this
  stimulus set.

## Where this leaves the program
Organizing principle confirmed: **which measurements recover information fMRI fundamentally
loses?** So far — structural connectivity (wiring), sparse optical calcium (hidden chemical
timescale), and **perturbation/learning probes (mechanism class, e.g. plasticity)**. Next:
EXP-TC05 measurement-budget optimization (which combination, given a fixed budget, maximally
identifies the generator).

## Reproduce
```bash
.venv/bin/python experiments/EXP-TC04/exp_tc04_wrong_model.py
```
