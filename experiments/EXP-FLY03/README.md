# EXP-FLY03 — Cross-backend reproduction + EXP-FLY04 performance benchmark

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream A · **Evidence:** `reproduced reference
simulation` (software reproducibility + a common baseline — NOT biological reconstruction).

## What this is
Runs the Shiu connectome LIF model (`external/shiu`, MIT, **630 release**) under the
documented **sugarR** activation (21 right-hemisphere sugar-sensing neurons @ 150 Hz, 1 s
trials) across **multiple Brian2 execution backends** and checks they agree, then measures
performance per backend and host.

Same graph / equations / stimulus in every configuration. The model is stochastic
(Poisson drive), so equivalence is judged on **spike-rate statistics + total spikes**, not
bit-identical output — though under a matched RNG seed the backends in fact reproduce each
other's spike counts exactly (see the benchmark doc).

## Runner
`run_backend.py` — one backend per invocation, serial (`n_proc=1`, model rebuilt per trial,
matching how the reference parallelises trials). Records spike stats + wall-clock split
(build vs run), real-time factor, and peak RSS (self + child processes).

```bash
# local CPU host, cython runtime (same config as EXP-FLY02):
ORIG_CWD=<repo-root> .venv/bin/python experiments/EXP-FLY03/run_backend.py \
    --device runtime_cython --n-run 3 --host local --out results/fly/backend_local_runtime_cython.json
# C++ standalone:
ORIG_CWD=<repo-root> .venv/bin/python experiments/EXP-FLY03/run_backend.py \
    --device cpp_standalone --n-run 3 --host local --standalone-dir /tmp/sa_fly \
    --out results/fly/backend_local_cpp_standalone.json
```

Backends: `runtime_cython` (default; needs g++), `runtime_numpy` (no compiler),
`cpp_standalone` (needs g++). Result JSONs for the headline runs are saved under
`results/` here (the canonical `results/fly/` is git-ignored).

## Results
See **`docs/research/FLY_BACKEND_BENCHMARK.md`** for the equivalence verdict, the full
performance table across backends/hosts, whether GPU helped (measured), and caveats.
