# G1 — Reference Reproduction Report (V-001, FR-03)

**Gate:** G1 (Reproduction) · **Status:** exit criterion met ✅
**Date:** 2026-11-04

> G1 exit criterion (PRD §6): *"Documented replication of selected Shiu or Eon
> tests."* This report documents that replication, including deviations and
> their causes (FR-03).

## Reference

- **Model:** Shiu et al., *A leaky integrate-and-fire computational model based
  on the connectome of the entire adult Drosophila brain* (bioRxiv 2023;
  Nature 2024). LIF dynamics over the FlyWire connectome, Brian2 simulator.
- **Repository:** `philshiu/Drosophila_brain_model`, cloned to
  `external/Drosophila_brain_model`, pinned at commit **`91bdd1e`**
  (see `data-manifests/g1_reproduction.yaml`).
- **Selected test:** `sugarR` from the repo's `example.ipynb` — activate 21
  sugar-sensing neurons as 150 Hz Poisson inputs on the FlyWire **v630**
  release and measure whole-brain firing rates. The repo ships a **30-trial**
  reference output (`results/example/sugarR.parquet`, 448 neurons spiking).

## Method

`experiments/g1_shiu_reproduction.py` re-runs `sugarR` here (6 trials),
computes per-neuron mean firing rates with the repo's own `utils.get_rate`,
and compares against the shipped 30-trial reference on the union of neurons
that fired in either run. Because the Poisson drive is stochastic, individual
spike *times* are not expected to match — this is a **Dynamics-level** claim
(PRD §3.1): the firing-rate *pattern* is reproduced, not the exact trajectory.

## Result (vs. the shipped 30-trial reference)

Two reproductions were run: a quick 6-trial kickoff and a full 30-trial parity
run (matching the reference's trial count).

| Metric | 6-trial | 30-trial (parity) |
|---|---|---|
| Pearson corr. of log(1+rate) | 0.979 | **0.981** |
| Spearman rank corr. of rate | 0.988 | **0.990** |
| Top-20 active-neuron overlap (Jaccard) | 0.905 | **0.905** |
| MN9 motor-neuron rate (ours / ref) | 86.7 / 93.3 Hz | **83.0 / 93.3 Hz** |
| Sugar neurons active | 21 / 21 | **21 / 21** |
| Neurons spiking (ours / ref) | 408 / 448 | **436 / 448** |
| Wall-clock | ~54 s | ~290 s (4 cores) |

**Verdict:** replicated (threshold: Pearson ≥ 0.6, Jaccard ≥ 0.3, MN9 > 0).
`validated_against = reference_simulation` — this is reproduction of the Shiu
model's *output*, **not** agreement with a living fly (see §"Scope" below).
Full metrics and run records are in `results/runs/V-001_*/` (git-ignored;
re-generate with the harness).

### What the parity run revealed (honest correction)

Going from 6→30 trials improved neuron-count coverage (408→436 of 448) but did
**not** close the MN9 motor-neuron gap (86.7→83.0 vs. the reference's 93.3 Hz).
The rank/rate *pattern* is near-identical (Spearman 0.990), so the ~11% MN9
discrepancy is **systematic, not statistical** — most plausibly the Brian2
2.10.1-vs-2.5.1 / numpy-2 numerics difference (deviation #2 below), not the
trial count. Closing it would require pinning the paper's exact environment;
it does not affect the G1 verdict (rate-pattern reproduction), but it is a
concrete lead for a future exact-environment parity check.

## Deviations from the reference, and causes (FR-03)

1. **Trial count.** Both a 6-trial and the full 30-trial parity run were done
   (see table). More trials improved neuron-count coverage (436/448) but did
   **not** close the MN9 gap, isolating that discrepancy as systematic rather
   than statistical — reclassified under deviation #2.
2. **Brian2 2.10.1 vs. 2.5.1 (paper) — version hypothesis REFUTED.** The
   independent MN9 investigation (`docs/MN9_INVESTIGATION.md`) tested this
   directly. MN9 stayed ~81–84 Hz across Brian2 2.6.0→2.10.1, numpy 1.26→2.5,
   and both codegen targets (cython and numpy); the paper-closest installable
   env (Brian2 2.6.0 + numpy 1.26 + compiled Cython) gave ~81 Hz, not 93. The
   model integrates with `method='linear'` (exact), so a fixed ~11% offset
   cannot originate in version/RNG differences. Brian2 2.5.1 *exactly* is
   untestable here (no cp312 wheel; won't build on Python 3.12) — the only
   residual untested factor.
   **Most likely cause:** a difference in how the *shipped reference artifact
   was generated* (input neuron set / parameters / provenance — the upstream
   repo is a single squashed commit), not our installed packages. Evidence: the
   reference has more neurons spiking (448 vs ~413) and lower per-trial variance,
   i.e. a slightly stronger/steadier drive. This is a provenance difference in a
   reference *simulation*, not a discrepancy with any biological measurement.
3. **numpy 2.5.4 / pandas 3.1.0** (vs. numpy 1.24 / pandas 1.x in the paper's
   `environment_full.yml`). Recorded; no divergence attributable to these.

## Reproduce

```bash
.venv/bin/python experiments/g1_shiu_reproduction.py --n-run 6     # ~1 min
.venv/bin/python experiments/g1_shiu_reproduction.py --n-run 30    # full reference parity
```

## Next

- Optional: full 30-trial parity run to tighten the MN9 estimate.
- G3 (Perturbation) builds directly on this: the model's silencing path
  (`neu_slnc`) is the lesioning primitive — the `example.ipynb` already silences
  the top-3 sugar neurons and measures the MN9 drop, a ready V-001→V-011 bridge.
