# EXP-PARAM-IDENT — Independent Review Request (pilot, pre-scale)

**Requested 2026-11-28.** Do **not** self-promote to the scaled (sample-gen) run until reviewed.

## What to review
1. **Infra claim:** torch 2.5.1+cu121 in isolated `.venv_gpu` sees both RTX 4060 Ti; pilot ran on `cuda:0`.
   The project `.venv` torch is CPU-only (`2.15.0+cpu`) — a CUDA wheel had to be installed to use the GPUs.
   B1c runs in a *separate* venv (`EXP-MAMM-NEURON01/external/venv310`) and was not touched.
2. **Pilot result (population covariation leg):** effective dim 23.1 vs shuffle-null 24.8±0.5 (z=−3.3,
   p<5e-4). Is "real but modest covariation; mostly independent params across cells; upper bound on
   per-cell degeneracy" a fair reading? Any over-claim?
3. **Honest costing:** the full experiment is **NEURON-sample-gen-bound (~300–400 CPU-h), not GPU-bound
   (<2 GPU-h)**. Does deferring sample-gen (to avoid starving B1c) vs. fleet-dispatch (SSH-auth unverified)
   match program priorities?
4. **Degeneracy-null & leakage logic** (DESIGN §3–4): is the column-shuffle null + train/score protocol
   split sufficient before the per-cell surrogate leg?

## Known caveats (already flagged in DESIGN §7)
- 60 distinct cells of varied Cre-type/layer, not repeated fits → covariation conflates compensation with
  cell-type structure; population leg is an upper bound only.
- Cross-transform-class spread comparison (linear vs log params) is invalid; only within-class claims made.

## Verdict requested
GO / MODIFY / BLOCK on staging NEURON sample-gen for the per-cell surrogate identifiability leg.
