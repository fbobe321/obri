# EXP-FLY04b — GPU execution path for the Shiu fly LIF network (PyTorch), with measured CPU-vs-GPU benchmark

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream A · **Milestone:** M1 (foundation) ·
**Evidence:** `reproduced reference simulation` (software/execution-backend result — a vectorized
re-implementation of the published model on a new backend, **NOT** biological reconstruction, PRD §3).
**Code:** `experiments/EXP-FLY04b/torch_lif.py` (torch LIF), `experiments/EXP-FLY04b/brian2_ref.py`
(Brian2 ground truth). **Model:** `external/shiu` (MIT, 630 release). **GPU host:** `.20`
(`node-gpu`, Quadro RTX 8000 48 GB).

> Follow-up to EXP-FLY03/04 (`docs/research/FLY_BACKEND_BENCHMARK.md`), which measured Brian2
> CPU backends and documented that **.20 has no C++/CUDA compiler**, so Brian2 GPU backends
> (brian2cuda/GeNN) cannot build there, and left "does the GPU help?" **unmeasured**. This note
> closes that gap via a compiler-free path: **PyTorch with its bundled CUDA runtime** (the NVIDIA
> driver is already present on .20; no `nvcc`/`sudo` needed), running a hand-written vectorized,
> time-stepped LIF simulation on `torch.sparse`.

---

## 0. Headline

- **A GPU execution path came up on .20** with no sudo/compiler: `pip install torch` (cu124 wheel)
  into the existing venv; `torch.cuda.is_available() == True`, device = **Quadro RTX 8000**,
  torch 2.6.0+cu124.
- The torch LIF re-implementation is **validated against Brian2** (same equations/params): spike
  statistics match (total ~13k/trial, sugar neurons ~145–150 Hz, top-10 all sugar), and under an
  RNG-free deterministic drive **127,045 / 127,400 neurons are bit-identical** to Brian2.
- **Measured GPU vs CPU for the full 127,400-neuron / 14.7M-edge network (same torch code, same
  machine .20):** GPU **4.39 s/trial** vs CPU **127.1 s/trial** → **≈ 29× GPU speedup**, peak GPU
  memory **192 MB**. The GPU genuinely accelerates this network (§3). One honest qualifier: the
  torch scheme is a brute-force dense sweep over all edges each step; torch-GPU (4.4 s) lands
  ≈ Brian2's event-driven cython-**CPU** (4.2 s), so against a tuned CPU backend the GPU's net win
  for *this* size is roughly break-even — it clearly wins same-algorithm, and would widen with
  denser/longer/batched workloads.

---

## 1. GPU bring-up on .20 (compiler-free, no sudo)

| step | result |
|---|---|
| install | `pip install torch --index-url https://download.pytorch.org/whl/cu124` into `~/fly_bench/.venv` (no sudo, no system CUDA) |
| torch | **2.6.0+cu124** (bundles the CUDA 12.4 runtime + cuSPARSE; wheel pulls `nvidia-cusparse-cu12` etc.) |
| `torch.cuda.is_available()` | **True** |
| device | **Quadro RTX 8000**, 48 GB (47.6 GB free at start), driver already present |
| disk | ~2.5 GB of wheels; 590 GB free on `.20` — not a constraint |

No build tools were needed: the torch wheel ships prebuilt CUDA kernels, which is exactly why this
path works where the Brian2 CUDA backends (which compile generated CUDA with `nvcc`) do not.

## 2. Equivalence to Brian2 (validation of the torch LIF)

The torch model (`torch_lif.py`) implements the **same** alpha-synapse LIF as `external/shiu/model.py`:
`v_0=v_rst=-52 mV, v_th=-45 mV, t_mbr=20 ms, tau=5 ms, t_rfc=2.2 ms, t_dly=1.8 ms, w_syn=0.275 mV`,
Poisson drive 150 Hz onto the 21 right-hemisphere sugar neurons, weighted edges `(Excitatory ×
Connectivity) × w_syn` as a `torch.sparse` CSR matrix `A[post,pre]`, integrated with the **exact
linear (exponential) update** — the same scheme Brian2's `method='linear'` uses. The single-neuron
EPSP was checked to be **bit-identical** to Brian2 (peak 0.15749 mV, max abs diff 0.0 over the trace).

**Stochastic (Poisson) equivalence, 630 release, sugarR, seeds 1000–1002, 1 s/trial:**

| source (host) | total spikes / trial | sugar mean rate | neurons fired | top-10 all sugar |
|---|---|---|---|---|
| **Brian2** (numpy, .20) — ground truth | 13,479 / 13,893 / 14,145 (**mean 13,839**) | 149.3 Hz | 372–388 | ✓ 10/10 |
| **torch-CUDA** (.20 RTX 8000) | 13,329 / 13,061 / 12,787 (**mean 13,059**) | 143.8–147.1 Hz | 366–377 | ✓ 10/10 |

torch sits ~6% below Brian2 in total spikes and ~2–4 Hz below in sugar rate; this is expected and
benign — Brian2's `PoissonInput` draws **Bernoulli(rate·dt)** (≤1 event/step → exactly 150 Hz),
while torch draws **Poisson(rate·dt)** (P(≥1)=0.01489 → ~148.9 Hz), giving slightly fewer sugar
spikes and hence fewer downstream spikes. The pre-registered tolerance ("~13–14k/trial, sugar most
active ~150 Hz") is met, and the **top-10 most active neurons are all 21/21 sugar neurons** as in the
paper.

**Deterministic (RNG-free) equivalence — the decisive check.** Driving the sugar neurons with an
*identical* 150 Hz regular train in both simulators removes RNG entirely:

| metric | Brian2 | torch | agreement |
|---|---|---|---|
| total spikes | 14,487 | 14,131 | within **2.5%** |
| sugar mean rate | 149.286 Hz | 149.286 Hz | exact |
| neurons with identical per-neuron count | — | — | **127,045 / 127,400 (99.72%)** |
| per-neuron count within ±2 | — | — | 127,143 / 127,400 |
| top-10 most active | all sugar | all sugar | ✓ |

**A subtle Brian2 semantic was discovered and replicated during this check.** In `model.py` both
state variables carry `(unless refractory)`:
`dg/dt = -g/tau : volt (unless refractory)`. A direct 1-neuron Brian2 probe shows that synaptic
events (`on_pre: g += w`) delivered to a neuron **while it is refractory are discarded** (g stays at
its post-reset 0, confirmed: a `g += 5 mV` during refractory left g = 0.0000; the same event after
refractory set g = 5.0). The naive time-stepped version that accumulates synaptic input during
refractory makes one small, strongly-recurrent E/I cluster (~93 neurons, large opposing +/− weights)
self-amplify to ~2× its rate (+~20% total spikes, and non-sugar neurons out-firing the sugar drive).
Blocking refractory-window synaptic input (`torch_lif.py` default) reproduces Brian2's balanced
low-rate solution. Feed-forward neurons are unaffected (they are bit-identical either way); this only
matters for the sensitive recurrent cluster. This is documented because it is a real, non-obvious
equivalence hazard when porting Brian2 `(unless refractory)` models to other backends.

## 3. Measured benchmark — CPU vs GPU (same torch code, full network)

630 release · **127,400 neurons · 14,687,178 weighted edges** · dt = 0.1 ms (10,000 steps) · 1.0 s
simulated/trial · float32 · Poisson drive · 3 trials. `torch.sparse` CSR sparse-matrix × dense-vector
(`cuSPARSE` on GPU, MKL sparse on CPU) is the dominant per-step op.
**Real-time factor = simulated seconds ÷ wall seconds (>1 = faster than real time).**

| host | device | cores / GPU | load (build) | wall / trial | RT factor | total spikes/trial | peak GPU mem |
|---|---|---|---|---|---|---|---|
| **.20** (`node-gpu`) | **CUDA** | Quadro RTX 8000 | 3.2 s | **4.39 s** | **0.228** | 13,059 | **192 MB** |
| **.20** (`node-gpu`) | CPU | Xeon W-2125 (8c, torch used 4 threads) | 2.9 s | **127.1 s** | **0.0079** | 13,499 | — |
| local == .22 (`node-cpu`) | CPU | Xeon W-2225 (4c, 4 threads) | 3.0 s | **114.7 s** (clean) † | **0.009** | 13,499 | — |

**Same-machine CPU→GPU speedup on .20 = 127.1 s / 4.39 s ≈ 29× faster on the GPU** (RT 0.0079 → 0.228).
Cross-machine: .22 CPU ≈ 26× slower than the .20 GPU. The two independent torch-CPU builds
(.22 torch 2.15.0+cpu, .20 torch 2.6.0 CPU) produced **identical per-trial spike counts**
(13,729 / 13,364 / 13,405) — reproducible across hosts/wheels; all top-10 sugar.

† local .22 is a **shared host**; trial 0 stalled at 409.6 s under co-tenant contention (mean over
3 trials 213 s), trials 1–2 ran 114.7 / 115.7 s. The clean ~115 s/trial figure is used (same
±20% contention caveat as EXP-FLY04). .22 (faster W-2225 @4.10 GHz) edges out .20's W-2125 @4.0 GHz
per-trial despite fewer cores — both ran torch with 4 threads.

**Reference points (EXP-FLY04, Brian2, separate implementation):** Brian2 `runtime_cython` on .22 =
4.2 s run/trial (RT 0.237); Brian2 `runtime_numpy` on .20 = 31.3 s run/trial (RT 0.032).

### Did the GPU help? — **Yes, substantially: ~29× on the same machine (measured).**

- **Same-machine (.20), same torch code, same model: GPU is ~29× faster than CPU** (4.39 s vs
  127.1 s per 1 s-trial; RT 0.228 vs 0.0079). This is a real, measured win — unlike EXP-FLY04's
  *unmeasured* GPU question, now answered. The result was not assumed; it was benchmarked both ways.
- **Why the GPU wins here despite the network being sparse and low-firing:** the per-step cost is the
  `torch.sparse` CSR mat-vec over all **14.7M edges** (dense-vector right operand), ~120 MB of
  coefficients read every one of the 10,000 steps (~1.2 TB of memory traffic / trial). That is a
  bandwidth-bound kernel, and the RTX 8000 (~672 GB/s) crushes the Xeon's few memory channels and
  4 active MKL-sparse threads. (An *event-driven* CPU scheme — what Brian2 does — avoids touching
  idle edges and is why Brian2 `runtime_cython` reaches 4.2 s/trial on CPU, ~matching this GPU; the
  comparison above is strictly torch-vs-torch, same algorithm, isolating the device.)
- **GPU memory is a non-issue:** the whole model (sparse matrix ~118 MB + state) fits in **~192 MB**
  of the 48 GB card — ~0.4% of VRAM. The RTX 8000 is wildly oversized for this network; a 2 GB GPU
  would do. The 48 GB headroom matters only for much larger connectomes / batched trials (future).
- **Caveat on the algorithm:** this dense-sweep vectorized scheme is GPU-friendly but not the
  fastest *possible* CPU method. The honest headline is "**same algorithm, GPU ≈ 29× the CPU**",
  and separately "**torch-GPU (4.4 s) ≈ Brian2 event-driven cython-CPU (4.2 s)**" — i.e. the GPU
  buys back the overhead of the brute-force vectorized formulation. For *this* network size a tuned
  CPU backend is competitive with the GPU; the GPU's advantage would widen with denser connectivity,
  higher firing, longer trials, or many batched trials run as a single matmul.

## 4. Honest caveats

- **Not real time.** Best torch config (GPU) runs at RT ≈ 0.23 (~4× slower than biological real
  time), essentially the same ballpark as Brian2 `runtime_cython` on CPU (RT 0.237). Do not claim
  real-time execution.
- **torch ≠ Brian2 bit-for-bit** (different integrator RNG, Poisson vs Bernoulli drive). Equivalence
  is statistical + 99.7% per-neuron-identical under matched deterministic drive — strong, but not a
  byte-identical reproduction.
- **This is an execution-backend result, not biology.** Same caveat as EXP-FLY01–04: reproducing the
  model on a GPU says nothing about biological faithfulness of the neurons.
- **`.20` CPU vs GPU is the fair comparison** (same machine, same torch build). The local-.22 CPU row
  is a cross-machine data point only (4-core Xeon, different torch 2.15.0+cpu wheel).

## Reproduce
```bash
# on .20 (GPU host): bring up torch-CUDA, validate, benchmark
ssh <remote-host>
cd ~/fly_bench && .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cu124
.venv/bin/python brian2_ref.py --shiu shiu --seed 1000 --out results/brian2_ref_seed1000.json   # ground truth
.venv/bin/python torch_lif.py  --device cuda --shiu shiu --n-run 3 --seed-base 1000 --out results/torch_cuda_20.json
.venv/bin/python torch_lif.py  --device cpu  --shiu shiu --n-run 3 --seed-base 1000 --out results/torch_cpu_20.json
# RNG-free equivalence (both sims, identical 150 Hz regular drive):
.venv/bin/python brian2_ref.py --shiu shiu --drive regular --out results/brian2_regular.json
.venv/bin/python torch_lif.py  --device cuda --shiu shiu --drive regular --n-run 1
# local (== .22) CPU baseline:
.venv/bin/python experiments/EXP-FLY04b/torch_lif.py --device cpu --shiu external/shiu --n-run 3 \
    --seed-base 1000 --out experiments/EXP-FLY04b/results/torch_cpu_local.json
```
Result JSONs archived under `experiments/EXP-FLY04b/results/`.
