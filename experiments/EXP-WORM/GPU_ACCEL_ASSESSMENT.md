# EXP-WORM / C-GPU — GPU-Acceleration Assessment for Batched Worm Simulation

**Track C/B · owner-directed, PARALLEL to A1 · agent a32c7e2b · 2026-11-23**
**GPUs: .20 (Quadro RTX 8000, 48 GB) · .21 (2× RTX 4060 Ti, 16 GB) · controller .22 untouched.**

> Owner thesis under test: *one small 302-neuron sim may be faster on CPU; the GPU wins when
> running LARGE BATCHES of independent simulations.* Evidence-before-porting: do not port a CPU-only
> model without a demonstrated speedup. This document reports **real measured numbers** and an honest
> verdict on where GPU accelerates worm research and where it does not.

---

## 0. Verdict (headline)

**The owner's thesis is CONFIRMED with real numbers.** A single worm sim (B=1) is *not* faster on GPU —
the GPU loses to CPU at B=1 (kernel-launch / host-sync overhead dominates a tiny 302-neuron GEMM).
The GPU wins decisively once many **independent** parameter sets are integrated in one batch. On the
clean primary node (**.21 RTX 4060 Ti**) the crossover is **B ≈ 15–75** (≈20 same-machine, ≈75 vs the
fastest CPU), and by B=1e3–1e4 the GPU is **~14–24× faster** (peak ~7,100 parameter-sets/s), up to the
16 GB memory ceiling of **5×10⁵ worms in a single kernel**. Full numbers + crossover in §3. GPU acceleration is the right tool for the
**discovery** workloads the owner wants — batched parameter inference, model comparison, and
uncertainty quantification — because all of those are "same connectome, thousands–millions of
independent parameter draws," which is exactly the regime where the GPU's throughput advantage appears.
It is **not** a speedup for running a single calibrated worm, and we do **not** recommend porting the
single-sim locomotion/closed-loop path (A1/A3) to GPU.

Biological-fidelity caveat (binding): a working, fast batched simulator is **engineering capability, not
biological validation**. The connectome is Cook 2019 (a generic cross-individual reference); reversal
potentials and conductance priors are nominal normalized units; "correctness" here means *batched ==
serial* (numerical reproducibility), **not** *matches a real worm*.

---

## 1. What was built (committed code)

All under `experiments/EXP-WORM/gpu/` (data/outputs gitignored):

| file | role |
|---|---|
| `export_connectome.py` | exports the REAL Cook 2019 herm connectome (chem + symmetric gap + GABA signs) to a self-contained `outputs/cook_herm.npz`. Reuses the committed `EXP-CELEGANS01/celegans_connectome.load_cook` (cect-backed). This is the ONLY step needing cect / the OBRI venv. |
| `worm_batch_sim.py` | the reusable **batched graded-potential simulator + runner**: device-agnostic (cpu/cuda), deterministic seeds, configurable dt/duration/method, batched params in → per-element neural metrics out, checkpointable, emits registry-style JSON. Needs only torch+numpy → runs on the GPU nodes' existing torch envs. |
| `benchmark.py` | CPU-vs-GPU throughput sweep over a batch grid; median-of-repeats timing, peak GPU mem, OOM-safe; emits one JSON per (host, device). |

**The model.** Field-standard non-spiking *C. elegans* membrane model (Wicks/Roberts/Rankin 1996;
Kunert/Shlizerman/Kutz 2014): leaky single-compartment neurons, **graded** sigmoidal chemical synapses
(exc/inh split by presynaptic GABA identity), linear electrical **gap junctions**, fixed-dt Euler/Heun
integration. The connectome (chem + gap mask, signs) is **shared** across the batch; **conductances
(`gsyn`,`ggap`), leak `Gl`, and graded threshold `Vth` are sampled per batch element** — one worm per
batch row. Synapse counts are normalized by a fixed connectome-derived scalar (max incoming count /
max gap degree) so the integrator is stable; this is a deterministic rescale, not a tuned DOF. Units are
normalized/dimensionless (documented as such).

**Connectome reuse (no re-derivation).** Cook 2019 hermaphrodite via `cect`: **N=302 neurons, 3709
chemical edges, 2196 gap edges, 26 GABAergic**. A flagged `[SYNTHETIC-MASK]` sparse fallback exists for
nodes without the npz, but **all numbers below use the REAL Cook mask**.

### How to run
```bash
# 1. export the real connectome (in-repo, needs cect/.venv) -> outputs/cook_herm.npz
.venv/bin/python experiments/EXP-WORM/gpu/export_connectome.py

# 2. correctness (batched == serial)
python experiments/EXP-WORM/gpu/worm_batch_sim.py \
    --connectome outputs/cook_herm.npz --correctness --device cpu   # or --device cuda

# 3. one batched run -> registry JSON
python experiments/EXP-WORM/gpu/worm_batch_sim.py \
    --connectome outputs/cook_herm.npz --batch 100000 --duration 1000 --dt 0.5 \
    --device cuda --seed 0 --out outputs/run.json

# 4. throughput benchmark (one device per call)
python experiments/EXP-WORM/gpu/benchmark.py \
    --connectome outputs/cook_herm.npz --device cuda \
    --grid 1,100,1000,10000,100000,1000000 --duration 200 --dt 0.5 --repeats 2 \
    --out outputs/bench_<host>_cuda.json
```
On the GPU nodes: scp the two scripts + `outputs/cook_herm.npz` to a scratch dir (e.g.
`~/obri_worm_gpu/`), run with the node's torch (.20 `forge-train`, .21 `acestep`; both torch 2.6.0+cu124),
pull the JSON back. Pin one GPU with `CUDA_VISIBLE_DEVICES=0` (≤1 heavy job/GPU).

---

## 2. Correctness (batched == serial)

Each batch element must reproduce the same metrics as running that parameter set alone. Measured
**max absolute metric difference** (real Cook mask, 6 params, 200 ms, dt 0.5):

| device | host | max abs diff | pass (<1e-3) |
|---|---|---|---|
| cpu  | container (torch 2.15) | 3.8e-6 | ✅ |
| cuda | .20 RTX 8000 (torch 2.6) | 9.5e-7 | ✅ |
| cuda | .21 RTX 4060 Ti (torch 2.6) | 3.8e-6 | ✅ |

Differences are float32 rounding only. The stimulus is a fixed input vector **shared** across the batch
(worms differ only by sampled params), so batched and serial are numerically identical up to rounding.

---

## 3. CPU-vs-GPU throughput benchmark + crossover

Workload: real Cook mask (N=302), Heun integration, **duration 200 ms, dt 0.5 (400 steps)**, median of
repeats. Metric: **sims/s = parameter-sets-evaluated/s** (each batch element is one independent worm =
one parameter set). CPU runs capped at 2 threads (fleet rule). torch 2.6.0+cu124 on both nodes (the
.20-CPU column is the same-torch apples-to-apples CPU baseline; the container-CPU column uses torch 2.15).

**PRIMARY GPU benchmark = .21 RTX 4060 Ti** (both its GPUs were idle; run pinned to device 0,
sole tenant — clean). **.20 RTX 8000 is NOT reported as a clean GPU result:** during this campaign
.20's single GPU was occupied by an unrelated `llama_cpp.server` (gemma, `${WORK_DIR}`); any .20 GPU
timing taken under co-tenancy is contaminated and is **excluded**. .20 is used only for its CPU baseline
(CPU timing is unaffected by the GPU tenant). The RTX 8000's 48 GB only matters for the memory ceiling
(discussed below) and was not cleanly benchmarked — stated as headroom, not measured throughput.

Main throughput sweep (sims/s = parameter-sets/s; CPU @ 2 threads):

| B | **.21 GPU** (RTX 4060 Ti) | GPU mem | container CPU (t2.15) | .20 CPU (t2.6) | GPU speedup* |
|---:|---:|---:|---:|---:|---:|
| 1 | 4.7 | 9 MB | 15.4 | 12.6 | 0.3× (CPU wins) |
| 100 | 398 | 11 MB | 296.6 | 257.4 | ~1.4× |
| 1,000 | 4,379 | 27 MB | 309.1 | 275.9 | ~14× |
| 10,000 | **7,092** (peak) | 189 MB | 293.8 | 271.6 | **~24×** |
| 100,000 | 4,407 | 1,751 MB | — | — | ~15× |
| 500,000 | 4,405 | 8,657 MB | — | — | ~15× |
| 1,000,000 | **OOM** (16 GB) | — | — | — | — |

*speedup vs container-CPU plateau (~295 sims/s). CPU plateaus ~270–310 sims/s regardless of B (it is
compute-bound and only ~2-thread parallel); GPU rises steeply, peaks ~7,100 sims/s at B=1e4, then settles
to a ~4,400 sims/s memory-bandwidth plateau at B≥1e5. Largest clean batch on 16 GB = **500,000 worms in
one kernel (8.7 GB)**; B=1e6 OOMs. The RTX 8000's 48 GB would raise that ceiling ~3× (≈1.5e6) but was not
cleanly measured.

**Crossover (same-machine, .21, identical torch 2.6):** GPU overtakes CPU **between B=10 and B=25** —

| B | 1 | 10 | **25** | 50 | 75 | 100 | 250 | 500 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| .21 GPU sims/s | 4.8 | 47.8 | **113.0** | 197.5 | 337.4 | 408.8 | 1,157 | 2,230 |
| .21 CPU sims/s | 7.3 | 54.2 | **92.1** | 123.2 | 115.7 | 127.3 | 143.7 | 171.2 |

→ **crossover ≈ B ≈ 15–20** against .21's own CPU. Against the *fastest* CPU baseline measured (container /
.20 CPU, ~270–300 sims/s plateau), the GPU reaches parity around **B ≈ 60–75** (GPU hits ~337 sims/s at
B=75). So the honest crossover band is **B ≈ 20 (same machine) to ≈ 75 (vs the fastest CPU)**.

**Reading it.** The owner's thesis holds exactly: at **B=1 the GPU is slower than CPU** (4.7–4.8 vs
7–15 sims/s — launch/sync overhead on a tiny 302² GEMM). By **B≈100** the GPU is ahead; by **B=1e3–1e4**
it is **~14–24× faster**; the advantage is bounded above by GPU memory (16 GB → 5e5 worms/kernel). The
CPU never benefits from batching beyond its thread count, so for any discovery workload that needs
thousands+ of independent parameter sets, the GPU is the correct tool.

---

## 4. Which components support GPU / batched execution

| component | batched/GPU? | note |
|---|---|---|
| Graded membrane integration (leak + Euler/Heun) | ✅ fully | elementwise over (B,N); trivially vectorized |
| Chemical synapses (exc/inh, graded sigmoid) | ✅ fully | `a @ Wc` dense GEMM (B,N)@(N,N); the dominant GPU-friendly op |
| Gap junctions (symmetric, linear) | ✅ fully | `V @ Wg` dense GEMM; same shape |
| Per-element parameter sampling (`Gl,gsyn,ggap,Vth`) | ✅ fully | (B,1) broadcast; this is the batch axis |
| Per-element neural metrics (activation, dyn-range, settle) | ✅ fully | reductions over N per row |
| Checkpoint / resume | ✅ | state is (V, step, running-mean); `--checkpoint`/`--ckpt-every` |
| Deterministic seeds (cross-device) | ✅ | CPU generator for params + stim so cpu/cuda agree |
| Single calibrated worm (B=1) | ⚠️ CPU-preferred | GPU loses at B=1; keep A1/A3 single-sim on CPU |
| Body/mechanics + closed-loop (A3) | ⬜ out of scope here | sequential, low-dim; not a batched-GEMM workload → no GPU case shown |

The simulator is dense (302×302), which is GPU-ideal at this size (the ~4% sparsity is not worth a
sparse kernel for N=302). The batch axis is the only axis that grows, and it maps to the GEMM's M
dimension — exactly what GPUs accelerate.

---

## 5. DESIGN ONLY — first GPU-batched parameter-inference experiment (do NOT run yet)

> Begins AFTER A2 selects the foundation. This is a **design**, not a run. It reuses OBRI's existing
> leakage-safe held-out apparatus from **EXP-SNSR-01 / EXP-CELEGANS01** (committed, reviewed).

**Target data.** DANDI:001075 (Randi/Sharma/Dvali/Leifer 2023, *Nature*; CC-BY-4.0): single-neuron
**optogenetic activation of identified neurons + simultaneous whole-brain GCaMP**, ~10,438 stim pairs,
113 subjects, NeuroPAL identity. OBRI already uses it in EXP-SNSR. The measured (i→j) signed response
amplitudes (pumpprobe/Funatlas kernels) are the observable.

**Scientific question.** The wiring diagram alone does **not** predict function (OBRI's three CAUSAL-TWIN
negatives + Randi 2023's own finding + Deng's thesis all converge). So: **conditioned on the Cook
connectome as a fixed structural prior, which functional parameters does the interventional data
actually constrain, and which stay degenerate?** This is an **identifiability** experiment, not a
fit-and-declare-victory.

**Parameters to infer** (per presynaptic-neurotransmitter / edge class, NOT per single synapse — the
data cannot constrain 3709 individual weights):
- global chemical conductance scale `gsyn` and gap scale `ggap`;
- a small number of **cell-class / NT-class synaptic gains** (e.g. a signed gain per presynaptic NT
  class: ACh/Glu excitatory vs GABA inhibitory, and an unknown-sign class);
- graded-release threshold `Vth` / slope `kw`;
- membrane time-constant (via `Gl`).
≈ 5–20 parameters. Deliberately low-dimensional so the identifiability answer is interpretable.

**Inference method.** **Simulation-based inference (SBI)** — the model is a cheap forward simulator, so
sequential neural posterior estimation (SNPE) or ABC-SMC is natural, and the forward model is also
differentiable (all ops are smooth) so gradient-based (variational / HMC) is a cross-check. The GPU
unlocks the batch: SBI needs **1e5–1e7 forward simulations** to estimate a posterior over ~10 params
with calibrated uncertainty; at the per-node throughput in §3 that is minutes–hours instead of
days, and it is embarrassingly parallel across .20 + .21's three GPUs.

**Leakage-safe scoring (binding, reuse EXP-SNSR-01 discipline).**
- Reuse the **committed 144-identity / 29-held / 145-train split** read-only. Parameters are fit/selected
  on TRAIN-identity stimulations ONLY.
- **Score on HELD-OUT identities' measured responses** (amplitude-Spearman), never tuned on the locked
  eval. A held identity's own measured row NEVER enters fitting — it touches only final scoring (the
  structural leakage guard from EXP-SNSR-01: corrupting a held row must leave the fitted parameters
  bit-identical).
- Baselines carried as explicit comparators: stimulus-only, degree-null ensemble (≥60 draws), and the
  incumbent EXP-SNSR-01 functional twin.

**Identifiability payoff (the actual deliverable).** A **posterior**, not a point estimate: report which
parameters the interventional data constrains tightly (narrow marginal, e.g. likely the global exc/inh
gain ratio and membrane τ) vs which stay **degenerate** (broad/multimodal marginal, e.g. gap vs chemical
trade-off, or per-NT-class gains the data cannot separate). Then state **which NEW measurement would
break each degeneracy** (e.g. a gap-junction-blocker intervention, or NT-class-specific optogenetics) —
feeding Track D2/M7's "which measurement most limits fidelity." This is the GPU-enabled science: the
batch scale turns "fit one model" into "map the whole posterior + its degeneracies + the next experiment."

**Model comparison (same harness).** Run the SBI batch for competing edge models (linear-anatomy vs
graded-conductance vs gap-weighted) and compare held-out predictive score + posterior-predictive
calibration — Track B's model-comparison matrix, GPU-batched.

---

## 6. Honest verdict — where GPU helps and where it does not

- **GPU HELPS (recommended):** batched parameter inference, model comparison, uncertainty/posterior
  mapping — any "same connectome, many independent parameter draws" workload at B ≳ crossover (§3).
  This is precisely the owner's discovery goal, and the §5 inference experiment is the first concrete
  payoff. Node routing: **.21's two 4060 Ti GPUs (16 GB each) are the verified-clean workhorses** — use
  them for parallel medium batches (≤5e5 worms/kernel) and model-comparison fan-out (two independent GPUs).
  **.20's RTX 8000 (48 GB) was occupied by an unrelated llama server this run**; when its GPU is actually
  free it is the right card for the very largest batches (~3× the memory ceiling) and for SBI rounds that
  need >5e5 sims/kernel — but confirm it is idle first (`nvidia-smi`) and never co-tenant a heavy job.
- **GPU DOES NOT HELP (do not port):** a single calibrated worm (B=1), and the sequential closed-loop
  embodiment path (A3). These stay on CPU. Porting them would add complexity for a slowdown.
- **Not a fidelity claim:** none of this validates biology. The simulator is a throughput/identifiability
  harness on a generic reference connectome with nominal parameters. Biological validation remains the
  held-out, leakage-safe real-data test of §5, gated after A2.

---

## 7. Reproducibility & provenance

- Deterministic seeds (params + stimulus from a CPU generator so cpu/cuda agree to float32 rounding).
- Connectome provenance: Cook 2019 herm via `cect` (`data-manifests/dandi001075_celegans.yaml` context;
  loader `EXP-CELEGANS01/celegans_connectome.py`). npz is regenerable via `export_connectome.py`.
- Benchmark JSONs carry host, device, torch version, git rev, full config, and per-B rows.
- **Committed:** code + this .md only. **Gitignored & never committed:** `experiments/EXP-WORM/gpu/outputs/`
  (npz, run/benchmark JSONs) and all node scratch (`~/obri_worm_gpu/`). Node scratch is throwaway.
- Fleet discipline honored: .20/.21 only, controller .22 untouched, ≤1 heavy job/GPU (`CUDA_VISIBLE_DEVICES=0`),
  CPU runs ≤2 threads, no unbounded sweeps (fixed grid, OOM-bounded). Parallel to A1; did not touch A1's work.
- **.20 GPU co-tenancy handling:** on a coordinator heads-up that .20's RTX 8000 was running an unrelated
  `llama_cpp.server` (gemma, `${WORK_DIR}`), the in-flight .20 GPU benchmark was stopped (`pkill`), .20
  GPU throughput was excluded as contaminated, and the GPU story is reported from the clean .21 run. The
  llama server and .22 were left undisturbed. Correctness on .20's GPU (device-math, tenancy-independent)
  is retained; .20's CPU baseline is retained (CPU timing is unaffected by the GPU tenant).
