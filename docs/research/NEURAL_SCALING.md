# EXP-NSE01 — Connectome graph-expansion infrastructure

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream G (Neural Scaling & Emergence) ·
**Milestone:** foundation (infrastructure, NOT large runs) ·
**Evidence:** `deterministic graph construction + measured topology` (NOT emergence)

> **Framing honesty (PRD §3).** This is EXPLORATORY scaling *infrastructure*.
> Increasing neuron (node) count does **not** imply intelligence, consciousness,
> or emergent capability, and a scaled graph is **not** a reconstruction of a
> larger animal. The only claims here are about **graph construction** and
> **measured topology / resource cost**. Computational feasibility, dynamical
> stability, functional capability, biological plausibility, and emergence are
> **separate** questions deferred to EXP-NSE02+. We measure; we do not assume.

## 1. What this delivers
A reusable, deterministic connectome graph-expansion module with provenance:
`projectv/scaling/graph_expand.py` (+ `projectv/scaling/__init__.py`). It loads
the real 630-release connectome once and expands it under two explicit growth
rules, with a compact `scipy.sparse`-compatible representation, memory estimation
before allocation, invariant validation, and checkpointing.

- Module: `projectv/scaling/graph_expand.py`
- Pilot: `experiments/EXP-NSE01/run_pilot.py` → `experiments/EXP-NSE01/pilot_stats.json`
- Tests: `tests/test_scaling.py`

## 2. Representation
`ConnectomeGraph` stores a directed, signed, weighted edge list as four flat
numpy arrays — `pre`/`post` (int32 node indices), `contacts` (int32, the Shiu
`Connectivity` synaptic-contact weight), `sign` (int8, **+1 excitatory /
-1 inhibitory**, the Shiu `Excitatory` column). `to_csr()` compiles to a
`scipy.sparse` CSR matrix `W[post, pre]` of signed weights (`sign * contacts`,
float32), matching `projectv.connectome.graph.Connectome.sparse_weight_matrix`.

Edge cost = 13 bytes (int32·3 + int8). CSR adds `nnz·8 + (n+1)·4`. Both are
reported by `estimate_memory(n_nodes, n_edges)` and checked *before* allocating.

## 3. Growth rules (both deterministic from an integer seed)

**A. Circuit replication — `replicate(base, k, seed, inter_copy_frac)`.**
Tile the real graph `k` times (node ids offset by `copy·n`). Each copy is an exact
duplicate, so its degree sequence and E/I ratio are preserved **exactly**. A
*sparse* ring of inter-copy edges (`round(inter_copy_frac·E)` edges from copy `i`
to copy `i+1`) adds controlled cross-talk. The ring keeps the inter-copy budget
**O(k) (linear)**, not O(k²) — a fully-connected inter-copy scheme would be
quadratic; we deliberately avoid it and **measure** the resulting edge count.
Edge growth: `k·E` intra + `k·round(inter_copy_frac·E)` inter.

**B. Proportional expansion — `proportional(base, scale, seed)`.** A Chung-Lu /
expected-degree model. `N = round(scale·n)` new nodes draw in/out degree weights
by bootstrapping the empirical degree sequences; `E_target = round(scale·E)` edges
are sampled with source ∝ out-degree and target ∝ in-degree; contacts are
bootstrapped from the empirical `Connectivity` distribution; signs are Bernoulli
at the global excitatory fraction. Self-loops and duplicate pairs are removed, so
the **measured** edge count sits just below `E_target` (reported, never
extrapolated). This approximately preserves mean degree, degree-distribution shape
(heavy-tailed), and E/I ratio.

## 4. Pilot measurements (630 release, seed=20260101, `inter_copy_frac=0.001`)

Run locally on the authorized host (211 GiB free RAM, memory-bound not CPU-bound):

| config | n_nodes | n_edges | mean degree | frac. excitatory | edge-list mem | gen. time |
|---|---|---|---|---|---|---|
| real_1x | 127,400 | 14,687,178 | 115.28 | 0.59920 | 0.178 GiB | 3.55 s (load) |
| replicate_2x | 254,800 | 29,403,730 | 115.40 | 0.59920 | 0.356 GiB | 0.33 s |
| replicate_5x | 637,000 | 73,509,325 | 115.40 | 0.59920 | 0.890 GiB | 0.80 s |
| proportional_2x | 254,800 | 29,317,761 | 115.06 | 0.59922 | 0.355 GiB | 14.2 s |
| proportional_5x | 637,000 | 73,376,558 | 115.19 | 0.59920 | 0.889 GiB | 46.5 s |

`mean degree` = edges / nodes (each directed edge counted once). Replication edge
counts include the inter-copy ring (29,374 at 2x; 73,435 at 5x). Proportional
counts are after removing ~0.1k self-loops and ~56–59k duplicate pairs from the
target — **measured** deltas, printed in `pilot_stats.json`.

**10x estimate (reported, NOT allocated):** replicate ≈ 2.88 GiB, proportional
≈ 2.88 GiB (edge-list + CSR), well under the 10 GiB budget guard. A request past
budget raises `MemoryBudgetExceeded` with the estimate instead of allocating.

### Linear vs quadratic edge growth (measured, per the PRD's caution)
Both strategies here grow edges **linearly** in scale (replication by
construction; proportional because `E_target = scale·E`). Edge count is a property
of the *rule*, not an inevitability — the inter-copy ring is the specific choice
that keeps replication linear. We report measured counts and never extrapolate.

## 5. Invariant validation (all passed)
- **Replication (A):** node count = `k·n`; intra-copy edge count = `k·E`; each
  copy's intra-copy out-degree sequence equals the base's (**degree preserved**);
  E/I fraction preserved (exact with no inter-copy edges; `0.59920` → `0.59920`
  measured at 2x/5x with the sparse ring).
- **Proportional (B):** node count = `round(scale·n)`; mean degree preserved
  within 2 % relative (`115.28` → `115.06`/`115.19`, ≤0.2 % here); E/I fraction
  preserved within 1 % absolute (`0.59920` → `0.59922`/`0.59920`).

`tests/test_scaling.py` covers determinism (same seed → identical `content_hash`),
exact preservation under pure replication, linear edge growth, approximate
preservation under proportional expansion, CSR compilation, memory-budget refusal,
and checkpoint round-trips (14 tests, all passing).

## 6. Provenance & checkpoints
Every generated graph carries a `provenance` dict (strategy, scale/k, seed, params,
base release, memory estimate, generation time; the loader also records the source
parquet SHA-256). `save()`/`load()` persist arrays + provenance as `.npz`.
`content_hash()` is an order-independent SHA-256 for reproducibility assertions.

## 7. Scope / what is explicitly NOT claimed
Infrastructure only. No neural simulation was run (that is EXP-NSE02+). No claim of
emergence, capability, intelligence, or biological realism of the scaled graphs.
The scaled graphs are synthetic constructions whose *topology* approximates chosen
statistics of the real connectome — nothing more.

## Reproduce
```bash
.venv/bin/python -m pytest tests/test_scaling.py -q
.venv/bin/python experiments/EXP-NSE01/run_pilot.py      # writes pilot_stats.json
```
