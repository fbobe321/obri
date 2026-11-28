# EXP-NSE02 — Simulating the scaled connectome networks (feasibility + stability + compute)

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream G (Neural Scaling & Emergence) ·
**Milestone:** EXP-NSE02 (simulate the scaled graphs, measure) ·
**Evidence:** `measured dynamical regime + compute cost of scaled connectome simulations`
(software/dynamics result — **NOT** emergence, capability, intelligence, or biology).

> **Framing honesty (PRD §3).** Scaling here is **EXPLORATORY**. A graph with `k`×
> the nodes is **not** a reconstruction of a larger animal, and more neurons does
> **not** imply intelligence, consciousness, or emergent capability. This note
> measures three **separate** things and reports them separately:
> **(1) computational feasibility** (does it run, finite & bounded, at what cost?),
> **(2) dynamical stability** (balanced / silent / runaway firing regime?), and
> **(3) functional preservation** (is the real network's low-rate regime kept?).
> **Capability / emergence is NOT measured or claimed here** (that is NSE03/04).
> We measure; we do not assume.

## 0. Headline

- Combined EXP-NSE01 (`projectv/scaling/graph_expand.py`, deterministic connectome
  expansion) with EXP-FLY04b (`experiments/EXP-FLY04b/torch_lif.py`, the Brian2-
  validated vectorized torch LIF) to **actually simulate** the scaled fly networks on
  an internal CUDA GPU host. The two growth rules (circuit **replication** and
  **proportional** Chung-Lu expansion) were simulated at **1×, 2×, 5× and 10×** with
  the exact FLY04b model/params and Poisson sugar-style drive.
- **1× cross-check passes:** the graph_expand-based pipeline reproduces FLY04b's
  validated result on the real 630 connectome (13,195 mean spikes; driven neurons
  146 Hz; balanced-sparse 0.10 Hz mean), confirming the simulation path is faithful.
- **Replication preserves the firing regime EXACTLY at every scale** (per-neuron mean
  rate invariant at ~0.105 Hz; total spikes linear in `k`; downstream firing fraction
  constant ~0.28 %). It is **dynamically stable and scale-invariant** — bigger did
  **not** mean different.
- **Proportional expansion produces a DIFFERENT, SILENT regime** — present already at
  **1×** and unchanged by scale (per-neuron mean ~0.029 Hz; the downstream network
  essentially does not ignite, firing fraction ~0.04 %). This is a **structural**
  failure of the growth rule, not a scale effect, and **not** a runaway.
- **No runaway / no instability / no blow-up at any scale.** Every run was finite and
  bounded; the regime was set by **structure (which growth rule), not by size.**
- **Compute scales ~linearly in edges** (feasibility): 14.7 M→147 M edges ran in
  4.4 s→~45 s/trial at 0.28–2.8 GB GPU — comfortably inside the 48 GB card.

## 1. Method

**Graphs.** Built with the EXP-NSE01 module (unmodified): `load_real_connectome`
(630 release, 127,400 nodes / 14,687,178 edges) then `replicate(k, inter_copy_frac=
0.001)` and `proportional(scale)` at scale ∈ {1, 2, 5, 10}, seed `20260101`.

**Simulator.** The EXP-FLY04b torch LIF (unmodified) `simulate()` was imported and
reused verbatim, including its **Brian2-faithful `block_refrac_input=True`** default
(synaptic events delivered to a refractory neuron are discarded — the documented
`(unless refractory)` equivalence hazard). Params identical to FLY04b:
`v_0=v_rst=-52 mV, v_th=-45 mV, t_mbr=20 ms, tau=5 ms, t_rfc=2.2 ms, t_dly=1.8 ms,
w_syn=0.275 mV·contacts, dt=0.1 ms, 1 s/trial`, exact exponential integration.
The propagation matrix `A[post,pre] = sign·contacts·w_syn` is built directly as a
`torch.sparse` CSR (no scipy), identical in convention to `torch_lif.load_network`.

**Matched drive.** 150 Hz Poisson, `W_POI = 68.75 mV`/event, onto driven neurons that
(like real sugar neurons) have refractory period 0:
- *replication kx*: the real 21 sugar neurons **in each copy** (21·k driven), i.e. the
  natural scaled FLY04b drive. Sugar FlyIDs are mapped into graph_expand's node index
  by reproducing its `np.unique` relabelling (verified exact).
- *proportional*: Chung-Lu graphs have no biological sugar neurons, so a **controlled**
  matched drive of `round(21·scale)` random nodes at the same rate (same driven
  *fraction* as 1×). This isolates "degree/E-I-preserving **random** structure" from
  "scale".

2 trials/config (Poisson seeds 1000–1001). Code: `experiments/EXP-NSE02/scaled_sim.py`;
raw results `experiments/EXP-NSE02/results/nse02_cuda*.json`.

## 2. Measured scaling table (internal CUDA GPU host, torch 2.6.0+cu124, float32)

`mean_Hz` = all-neuron mean firing rate; `nd_mean_Hz` / `nd_fired%` = **non-driven**
(downstream) network mean rate and fraction that fired at all; `driven_Hz` = mean rate
of the driven neurons; `RT` = simulated s ÷ wall s; `GPU` = peak MB. All runs
**finite & bounded** (no NaN/Inf; max per-neuron rate ≤ refractory ceiling 454 Hz).

| config | nodes | edges | **regime** | mean_Hz | nd_mean_Hz | nd_fired% | driven_Hz | tot.spikes | wall s | RT | GPU MB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| real_1x (=rep 1×) | 127,400 | 14,687,178 | **balanced-sparse** | 0.104 | 0.079 | 0.27 | 146.2 | 13,195 | 4.4 | 0.227 | 280 |
| replicate_2x | 254,800 | 29,403,730 | **balanced-sparse** | 0.104 | 0.080 | 0.28 | 145.2 | 26,551 | 8.6 | 0.116 | 561 |
| replicate_5x | 637,000 | 73,509,325 | **balanced-sparse** | 0.105 | 0.081 | 0.28 | 145.3 | 66,868 | 22.6 | 0.044 | 1,402 |
| replicate_10x | 1,274,000 | 147,018,650 | **balanced-sparse** | 0.106 | 0.082 | 0.28 | 146.9 | 135,596 | 45.8 | 0.022 | 2,804 |
| proportional_1x | 127,400 | 14,632,055 | **silent** | 0.029 | 0.004 | 0.04 | 146.2 | 3,644 | 3.5 | 0.284 | 280 |
| proportional_2x | 254,800 | 29,317,761 | **silent** | 0.029 | 0.005 | 0.04 | 145.2 | 7,388 | 6.0 | 0.166 | 560 |
| proportional_5x | 637,000 | 73,376,558 | **silent** | 0.029 | 0.005 | 0.04 | 145.2 | 18,284 | 19.5 | 0.051 | 1,400 |
| proportional_10x | 1,274,000 | 146,813,109 | **silent** | 0.029 | 0.005 | 0.04 | 146.9 | 37,148 | 45.2 | 0.022 | 2,800 |

### Scaling relationships (measured, honest)

- **Firing regime vs size — set by STRUCTURE, not SIZE.** Within each growth rule the
  per-neuron regime is **invariant** across 1×→5×(→10×): replication stays
  balanced-sparse at 0.104–0.105 Hz with 0.27–0.28 % downstream participation;
  proportional stays silent at 0.029 Hz with ~0.04 %. Scaling the graph did **not**
  create new dynamical behaviour — a concrete anti-"emergence-from-size" observation.
- **Stability.** No runaway, no silence-collapse-with-size, no numerical blow-up at
  any scale. Max per-neuron rate stayed ~170–180 Hz (driven neurons; rfc=0), far below
  and never pinned at the 454 Hz refractory ceiling. Finite and bounded throughout.
- **Replication is exactly stable** because each copy is the real circuit; the 0.1 %
  inter-copy ring is too sparse to perturb the regime (total spikes scale 1 : 2.01 :
  5.07 : 10.28 for k = 1,2,5,10 — linear in `k`; the slight excess at 10× is the
  growing inter-copy ring, not instability).
- **Compute (feasibility) scales ~linearly in edge count.** Wall time 4.4 s (14.7 M
  edges) → 22.6 s (73.5 M, 5.1×) → ~45 s (147 M, 10×); GPU memory ~19 bytes/edge
  (280 MB → 1.40 GB → ~2.8 GB), linear, well inside 48 GB. Real-time factor falls
  inversely (0.227 → 0.044), i.e. larger networks are proportionally slower than real
  time — none of these run in real time (same caveat as FLY04b).

## 3. The proportional failure mode and its MECHANISM

Proportional expansion is **silent**: the driven neurons fire normally (146 Hz,
identical to replication — the drive works), but activity does **not propagate** into
the network (downstream firing fraction 0.04 % vs replication's 0.28 %; the rate
histogram shows only the ~21 driven neurons in the 100–200 Hz bin and almost nothing
downstream). **This is NOT runaway excitation** — despite the 60 % excitatory majority,
activity fails to *ignite*, the opposite failure.

**Mechanism — randomised edge placement destroys convergent recruitment.** The LIF
threshold sits 7 mV above rest; crossing it in one volley needs **~45 coincident
excitatory contacts** (from the FLY04b-calibrated ~0.57 mV peak-v per mV of summed
synaptic `g`). A single-volley convergence probe from the 21 driven neurons (real vs
proportional_1x, measured):

| graph | exc. out-edges from driven | downstream targets reached | max exc. contacts on one target | targets with ≥45 contacts |
|---|---|---|---|---|
| **real** | 1,547 | **286** | **464** | **41** |
| **proportional** | 1,596 | 1,568 | 188 | **8** |

Chung-Lu preserves the **degree distribution and global E/I ratio** — so the *fan-out
count* is essentially identical (1,547 ≈ 1,596 edges) — but it **randomises which
targets those edges hit**. In the real connectome the sugar neurons **converge** onto a
small set of specific second-order targets (286 targets, 41 of them past the ignition
threshold, max 464 contacts on one neuron), so a few driven neurons reliably recruit
downstream pathways. In the random graph the same fan-out is **scattered** across 5.5×
more targets (1,568), so almost none accumulate enough coincident excitation (only 8
past threshold, max 188) and the signal **dissipates instead of propagating**. The
randomly-placed 40 % inhibition further cancels locally, and there are no coherent
excitatory loops — hence silence, not runaway.

**Conclusion:** preserving mean degree, degree-distribution shape, and E/I ratio is
**not sufficient** to preserve dynamics. The connectome's low-rate *propagating* regime
depends on **specific convergent/divergent edge placement**, which the Chung-Lu rule
does not reproduce. We did not scale past this failure; we diagnosed it.

## 4. What this does and does NOT show

**Shows (measured):**
- *Feasibility.* Scaled connectome LIF simulations up to **1.27 M neurons / 147 M
  edges** run finite, bounded, and cheaply (~45 s/trial, ~2.8 GB) on one GPU.
- *Stability.* Both growth rules are dynamically stable across 1×→10×; the firing
  regime is governed by the **growth rule's structure**, not by network **size**.
  No runaway or instability emerged from scale.
- *Functional preservation.* **Replication** preserves the real balanced-sparse regime
  exactly; **proportional (degree+E/I-matched random)** does **not** — it is silent,
  for a diagnosed structural reason.

**Does NOT show / NOT claimed:**
- **No emergence, capability, intelligence, or consciousness.** A scaled graph is not a
  larger animal; a preserved firing regime at 5× is *stability*, not *capability*.
  Whether any scaled network *computes* anything is deferred to NSE03/04.
- **Not biology.** Same caveat as FLY01–04b: this is an execution-backend / dynamics
  result on a synthetic graph, not a statement about a real larger nervous system.
- **Not real-time** (RT ≤ 0.23, falling with size).
- The "silent" vs "balanced" labels are about *this* matched drive and these two
  growth rules; they characterise the constructions, nothing more.

## Reproduce
```bash
# on a CUDA GPU host: graph_expand.py + torch_lif.py present in the staging dir
cd <staging-dir> && .venv/bin/python scaled_sim.py --device cuda \
  --parquet <staging-dir>/shiu/2023_03_23_connectivity_630_final.parquet \
  --fly-bench <staging-dir> --graph-expand-dir <staging-dir> \
  --configs real_1x proportional_1x replicate_2x proportional_2x \
            replicate_5x proportional_5x --n-run 2 --out nse02_results/nse02_cuda.json
# 10x feasibility:
  ... --configs replicate_10x proportional_10x --n-run 2 --out nse02_results/nse02_cuda_10x.json
```
Results archived under `experiments/EXP-NSE02/results/`.
