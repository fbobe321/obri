# EXP-FLY03 / EXP-FLY04 — Cross-backend reproduction + performance benchmark

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream A · **Milestone:** M1 (foundation) ·
**Evidence:** `reproduced reference simulation` (software reproducibility + a common
baseline — **NOT** biological reconstruction, PRD §3).
**Runner:** `experiments/EXP-FLY03/run_backend.py` · **Model:** `external/shiu` (MIT, **630
release**) · **Stimulus:** documented *sugarR* activation (21 right-hemisphere sugar-sensing
neurons @ 150 Hz, 1 s trials, serial `n_proc=1`, model rebuilt per trial).

> Scope: this is a **software / execution-backend** check — "does the same model give the
> same answer on different Brian2 backends and hosts, and how fast?" It is **not** evidence
> that the simulated neurons are biologically faithful.

---

## 1. Equivalence result — PASS (byte-identical under matched seed)

The model is stochastic (Poisson drive), so the pre-registered test was **spike-rate
statistics + total spikes**, not bit-identical output. In practice, with the RNG seed matched
per trial (`seed(1000+trial)`), **all three execution configurations produced identical spike
counts on every trial** — a stronger result than statistical equivalence, and direct evidence
that the graph, equations, and stimulus are implemented identically across backends and hosts.

| trial | spikes | neurons fired | mean sugar-neuron rate |
|---|---|---|---|
| 0 | 13,479 | 372 | 149.3 Hz |
| 1 | 13,893 | 362 | 153.0 Hz |
| 2 | 14,145 | 388 | 154.7 Hz |
| **Σ / mean (3 trials)** | **41,517** (~13,839/trial) | ~374 | ~152 Hz |

Identical for **all** of: `runtime_cython` @ local(.22), `cpp_standalone` @ local(.22),
`runtime_numpy` @ .20. Consistency checks:
- **~13,839 spikes/trial → ~415k scaled to 30 trials**, matching the paper's **>400,000**
  spikes and the EXP-FLY02 bounded reproduction (~13,875/trial). ✓
- The **top-10 most active neurons are all sugar neurons**, firing at **~150 Hz** = the
  Poisson drive rate; 21/21 sugar neurons fire. ✓

**Verdict:** cross-backend and cross-host reproduction confirmed (equivalence = PASS).

---

## 2. Performance table (EXP-FLY04, measured)

630 release · 127,400 neurons · 14,687,178 weighted edges (Brian2 synapses) · 52,793,639
anatomical synaptic contacts (Σ Connectivity, collapsed into the weighted edges) · 1.0 s
simulated per trial · serial, model rebuilt per trial. Brian2 2.10.1, Python 3.12.3.
**Real-time factor = simulated biological seconds ÷ wall seconds (>1 = faster than real time).**

| host | CPU (cores) | GPU | backend | build /trial | run /trial | wall /trial | RT factor (run) | peak RSS |
|---|---|---|---|---|---|---|---|---|
| local (== .22, `node-cpu`) | Xeon W-2225 @4.10 (4) | — | **runtime_cython** | 0.9 s | **4.2 s** | **5.4 s** | **0.237** | 3.39 GB |
| local (== .22, `node-cpu`) | Xeon W-2225 @4.10 (4) | — | **cpp_standalone** | 0.9 s | 10.2 s † | 11.4 s | 0.098 (0.22 sim-only) | 3.18 GB |
| .20 (`node-gpu`) | Xeon W-2125 @4.00 (8) | Quadro RTX 8000 48 GB (idle) | **runtime_numpy** | 0.7 s | 31.3 s | 32.3 s | 0.032 | 3.60 GB |

† `cpp_standalone` `run /trial` **includes C++ compilation**. Decomposed (single-trial probe):
**~1.3 s python graph + ~9.5 s C++ compile + ~4.6 s pure simulation** (`device._last_run_time`).
The **pure post-compile simulation (~4.6 s/sim-s) is essentially identical to cython-runtime's
~4.2–4.6 s/sim-s** — standalone gives **no compute speedup for this network**; the compile is
fixed overhead that a single 1 s trial does not amortize.

Totals (3 trials): runtime_cython 16.2 s wall; cpp_standalone 34.1 s wall; .20 numpy 96.9 s wall.

**Note:** "local" and host ".22" are the **same machine** (`node-cpu`, the session's primary
host, which shares `.`). The genuinely distinct second host is **.20**
(`node-gpu`). `.20` does not share the filesystem and had no venv — it was set up for this
benchmark (rsync of `model.py`/`utils.py` + the two 630 files, a no-sudo `venv --without-pip`
+ `get-pip.py`, then `pip install brian2 pandas pyarrow joblib`).

---

## 3. Did the GPU help? — Not measured (honest answer: unknown)

**No GPU execution was benchmarked, so no GPU speedup is claimed.** The Quadro RTX 8000 on
.20 is idle and has ~47 GB free (necessary but **not sufficient** — availability ≠ speedup).
Blockers, all measured:
- **No Brian2 GPU backend is installed** anywhere (`brian2genn`, `brian2cuda` both absent),
  and there is **no CUDA toolkit / `nvcc`** on the local host or .20.
- **.20 has no C++ compiler at all** (`g++`/`gcc` absent) — it cannot even build
  `cpp_standalone`, let alone a CUDA backend, without installing build tools (needs `sudo`).

Running a Brian GPU backend would require installing GeNN/Brian2CUDA **and** the CUDA toolkit
**and** a compiler on .20 — a real setup cost beyond this experiment's budget. **Documented as
a next step, not done.** Given that the CPU pure-simulation cost (~4.6 s for 1 s of a
14.7M-synapse network) is dominated by dense synaptic updates, a GPU *might* help the run
phase — but per the project's measurement discipline, **this must be benchmarked, not
assumed.**

---

## 4. Honest caveats

- **Not real-time.** The best configuration (cython-runtime) runs at RT factor **0.24**, i.e.
  **~4x slower than biological real time**; numpy-runtime is ~30x slower. Do **not** claim
  real-time execution for this model on CPU.
- **cpp_standalone is slower here, not faster.** For this per-trial-rebuild workflow (which
  mirrors how the reference parallelises trials), C++ compilation is unamortized overhead.
  Standalone would only pay off by compiling **once** and running **many / long** trials from
  one build — and even then the pure-sim time ≈ runtime, so the expected win is marginal for
  this network. Recommended default backend: **`runtime_cython`**.
- **Timing noise on the shared host.** The local host is shared with unrelated workloads; an
  earlier runtime_cython run had one trial at 43.9 s vs ~4.3 s for its siblings (co-tenant
  contention). Table values are from a clean run; treat ±~20% as noise and prefer the
  run-phase figure (less sensitive to one-off stalls) for comparison.
- **Peak RSS method.** Reported as `max(RUSAGE_SELF, RUSAGE_CHILDREN)`. For runtime backends
  everything is in-process (~3.4–3.6 GB); for `cpp_standalone` the Python side builds the
  14.7M-edge arrays (self ~3.2 GB) and the compiled binary runs as a child — the 14.7M-synapse
  arrays dominate memory either way. These are peaks, not necessarily simultaneous.
- **.20 ran numpy-only.** Because .20 lacks a compiler, its row uses `runtime_numpy`, which is
  **not directly comparable** to the local cython/standalone rows (interpreted vs compiled
  codegen). It is included to show (a) equivalence holds on a second, independent host and
  (b) the cost of the no-compiler fallback. A compiler-enabled `cpp_standalone`/GPU run on .20
  is the documented next step.

## Reproduce
```bash
# local (== .22): cython runtime + C++ standalone
ORIG_CWD=. .venv/bin/python experiments/EXP-FLY03/run_backend.py \
    --device runtime_cython  --n-run 3 --host local --out results/fly/backend_local_runtime_cython.json
ORIG_CWD=. .venv/bin/python experiments/EXP-FLY03/run_backend.py \
    --device cpp_standalone  --n-run 3 --host local --standalone-dir /tmp/sa_fly \
    --out results/fly/backend_local_cpp_standalone.json
# .20 (8-core host, numpy runtime — no compiler there):
ssh <remote-host> 'cd ~/fly_bench && ORIG_CWD=$PWD .venv/bin/python run_backend.py \
    --device runtime_numpy --n-run 3 --host gpu-host-.20 --shiu ~/fly_bench/shiu \
    --out results/backend_20_runtime_numpy.json'
```
Headline result JSONs are archived under `experiments/EXP-FLY03/results/`.
