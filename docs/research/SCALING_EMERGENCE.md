# EXP-NSE04 — Emergent connectome dynamics vs matched nulls

**Date:** 2026-11-13 · **PRD:** v2.0 Workstream G (Neural Scaling & Emergence) ·
**Milestone:** emergence measurement (does higher-order wiring buy dynamics beyond
matched nulls?) ·
**Evidence:** `exploratory_scaling` — simulated LIF dynamics on real wiring vs
matched null graphs. **NOT biological validation**, NOT a claim of intelligence,
consciousness, or capability.

> **Framing honesty (PRD §3).** "Emergent" here means, operationally and *only*:
> a dynamical signature of the real connectome that lies **outside the bootstrap
> distribution of matched null graphs** which preserve its first/second-order
> structure (degree, E/I) at the **same size** and under the **same external
> drive**. We MEASURE the real-vs-null gap; we do not assume emergence. The nulls
> are the control; "real vs small" is explicitly *not* the test. Simulated
> dynamics over real wiring are evidence about the *graph*, not about the animal.

## 1. Question

Does scaling a connectome-constrained network produce **emergent** dynamical
signatures **beyond** what matched null graphs of the same size produce?
Emergence = a real gap between the real connectome and the **strongest matched
null** (degree- and E/I-preserving), not real-vs-small.

This refines two prior scaling results, which the design is built not to
contradict:
- **NSE02** — size alone buys nothing for firing *regime*; degree + E/I summary
  statistics are insufficient to predict regime.
- **NSE03** — learning capacity ∝ 1/code-overlap; pure replication = zero gain.

## 2. Design (code: `experiments/EXP-NSE04/`)

- **Sizes.** Snowball (BFS) induced subgraphs of the real 630-release fly
  connectome at N ∈ {2000, 8000, 30000} plus the **full** 127,400-node graph.
  BFS sampling retains *local* higher-order structure (motifs, reciprocity,
  convergent placement) — a uniform node sample would yield a near-empty induced
  subgraph.
- **Matched nulls, rebuilt at EACH size** from that size's real subgraph, in
  increasing stringency (numpy-only, so they run on the GPU host):
  1. `erdos_renyi` — matched directed edge count only;
  2. `config_degree` — directed configuration model, **exact in/out degree**;
  3. `config_degree_ei` — **STRONGEST null**: configuration model run separately
     on E and I edges → preserves each node's excitatory *and* inhibitory in/out
     degree exactly, destroying only higher-order placement;
  4. `chung_lu` — expected-degree model from the real per-node degree sequence.
  The real subgraph keeps its **actual** wiring; the nulls match its degree/E/I
  and scramble everything higher-order.
- **Drive protocols** (identical driven indices across a real graph and its
  nulls, so the direct external input is matched and only the *wiring* differs):
  - `local` — a connected mini-snowball seed cluster (~24 nodes) driven at
    150 Hz (the convergent-recruitment regime of NSE02);
  - `distributed` — 5 % of random nodes driven at 5 Hz (matched broad input,
    minimal focal forcing).
- **Dynamics.** The validated EXP-FLY04b vectorized torch LIF
  (`torch_lif.py` params imported verbatim: V_th −45 mV, τ_m 20 ms, τ_syn 5 ms,
  refractory 2.2 ms, delay 1.8 ms, w_syn 0.275 mV/contact), extended only with
  *recording* buffers (population count per step, group- and neuron-binned
  activity). dt = 0.1 ms, t_run = 1500 ms.
- **Signatures.** mean rate; downstream (non-driven) recruitment fraction & rate;
  spatial concentration of recruitment (Gini, top-1 % share); dimensionality
  (participation ratio of group and neuron-sample activity); assembly
  co-activation (mean |corr|, top-eigenvalue fraction of the group correlation
  matrix); criticality (branching ratio σ and distance |σ−1|); intrinsic
  timescale (integrated ACF of binned population rate); avalanche-size CV / tail.
- **Statistics.** Real distribution (n_real snowball instances × n_drive Poisson
  seeds) vs each null distribution (× n_nullseed regenerations). Bootstrap 95 %
  CI of (real_mean − null_mean), Cohen's d, and a *separated* flag (difference CI
  excludes 0). A signature counts as an emergence signal only if it separates
  real from the **strongest** null (`config_degree_ei` / `chung_lu`) with the CI
  excluding 0.

## 3. Compute actually run

- **Primary run (completed):** an internal CUDA GPU host (48 GB VRAM,
  torch 2.6.0+cu124), `param_source=torch_lif`. Sizes {2000, 8000, 30000,
  127400}; n_real = 4 snowball instances per size (the full graph is unique → 1
  instance), n_nullseed = 2, n_drive = 3, both protocols. **702 runs, 3923 s
  (~65 min) wall.** Result: `experiments/EXP-NSE04/results/nse04_cuda_prior.json`.
- **Confirmatory replication (fresh seeds, completed):** sizes {8000, 30000},
  `--graph-seed-base 70707070` (independent of the primary run), same power.
  **432 runs, 2317 s (~39 min).**
  Result: `experiments/EXP-NSE04/results/nse04_cuda_confirm.json`. (See §6.)
- Local RTX 4060 Ti GPUs were **not** used — both ~88 % VRAM-committed to
  unrelated workloads (PRD §12); the local CPU venv is torch-CPU only. The `.20`
  Quadro was verified free (773 MiB used) before scheduling, per
  `docs/COMPUTE_RESOURCE_INVENTORY.md`.

## 4. Result — a SIZE-THRESHOLD emergence under distributed drive

The headline is a clean, monotone, *conditional* positive. Under the
`distributed` protocol, the **matched nulls stay flat at the floor rate
(~0.26 Hz) at every size**, while the **real connectome ignites** into a
qualitatively different regime once the subgraph is large/dense enough — and this
real-vs-null gap survives against the **strongest** (degree + E/I-preserving)
null.

**Real vs `config_degree_ei` (strongest null), `distributed` drive, per size:**

| N | real mean-deg | real rate (Hz) | null rate (Hz) | mean-rate d | separated? |
|---|---|---|---|---|---|
| 2,000 | 45 | 0.25 | 0.25 | +0.14 | **no** |
| 8,000 | 89 | 0.26 | 0.26 | +0.36 | **no** |
| 30,000 | 124 | **6.43** | 0.26 | **+2.32** | **yes** |
| 127,400 | 115 | **4.02** | 0.26 | +63.6 (n=1) | yes |

The null's mean degree at N=30,000 is **identical** to the real subgraph's (124,
by construction) yet it stays at 0.26 Hz — so the ignition gap is **not** a
degree/density effect. It is attributable to **higher-order placement** (which
hubs converge onto which targets, reciprocity, motifs), the only thing the null
destroys.

**The threshold is on captured recurrent structure, not a sharp node count.** The
primary run's N=8,000 draws (mean-degree ~89) did not ignite, but the confirm
run's fresh-seed N=8,000 draws (mean-degree up to 118) *did* (see §6). Ignition
tracks whether the snowball captures enough of the dense recurrent core; the
real-vs-null gap is robust at N≥30,000 across seeds and appears at N=8,000 for
denser draws. In every case the degree+E/I-matched null of the *same* draw stays
quiescent.

At the two large sizes, a broad battery of signatures separates real from BOTH
strong nulls (`config_degree_ei` and `chung_lu`), CIs excluding 0, all in a
coherent direction — the real connectome's activity is **higher-rate**,
**lower-dimensional / more synchronized**, **more strongly co-active**, **closer
to criticality**, and **slower (longer intrinsic timescale)** than any
degree+E/I-matched null:

**Real vs strongest null at N=30,000 (`distributed`, n_real_runs=12, Cohen's d,
diff CI95):**

| signature | real | null | d | CI95 | direction |
|---|---|---|---|---|---|
| mean_rate_hz | 6.43 | 0.26 | +2.32 | [4.03, 8.02] | real > null (ignition) |
| nd_frac_fired (downstream reached) | 0.114 | 0.008 | +2.23 | [0.07, 0.14] | real > null |
| pr_groups (dimensionality) | 15.4 | 52.9 | −2.36 | [−49.3, −24.9] | real ≪ null (low-dim) |
| mean_abs_corr (assembly co-activation) | 0.465 | 0.046 | +2.14 | [0.26, 0.56] | real > null |
| top_eig_frac | 0.466 | 0.032 | +2.15 | [0.27, 0.58] | real > null |
| branching_ratio σ | 0.657 | −0.011 | +2.45 | [0.45, 0.85] | real > null (toward σ=1) |
| criticality_distance \|σ−1\| | 0.343 | 1.009 | −2.44 | [−0.85, −0.45] | real ≪ null (near-critical) |
| intrinsic_timescale_ms | 28.5 | 0.89 | +1.64 | [14.6, 40.7] | real > null (slow) |

At the **full connectome** the same directions hold with extreme effect sizes
(e.g. mean_rate d=+63.6, branching σ 0.94 vs −0.01, PR 1.6 vs 52.9, intrinsic
timescale 48 ms vs 0.7 ms). The enormous d values there are a small-variance
artifact of a **single** (unique) full-graph instance (n=3 drive points), so the
full-graph row is **corroborative of direction, not independent evidence of
magnitude**. The statistically well-powered positive is **N=30,000** (12 real
runs, clean CIs, d≈2–2.5).

### Avalanche metrics go to NaN at ignition
`aval_size_cv` / `aval_tail_slope` are NaN at the two large distributed sizes:
once the network ignites into continuous population activity there are no discrete
avalanches to size. This is expected and reported, not hidden — it is itself a
signature of the regime change.

### Local (focal) drive does NOT ignite the network
Under the `local` protocol (24-node cluster at 150 Hz) the real **full** graph
stays near-silent (0.029 Hz) and, where anything separates, the nulls are if
anything slightly *more* active (real < null on rate/branching). A focal
high-rate cluster in a 40 %-inhibitory, sparsely-reciprocal network is damped
before it can recruit globally; it is the **broad distributed seeding** that,
combined with real recurrent structure, tips the real graph into ignition. Both
protocols are reported; the emergence gap lives in `distributed`.

## 5. Interpretation — how this refines NSE02 / NSE03

- **Consistent with and sharpening NSE02.** NSE02 found size alone buys nothing
  for regime and that degree+E/I summary stats cannot predict regime. NSE04
  confirms the negative directly: the degree+E/I-matched nulls **never leave the
  floor rate at any size** — size alone, on matched-degree wiring, buys nothing.
  NSE04 adds the *positive complement*: the real connectome's **higher-order
  wiring** does produce a distinct regime (ignition → low-dimensional,
  near-critical, temporally-extended, co-active dynamics), but **only when the
  sampled subgraph captures enough recurrent structure** (robust at N≥30,000
  across seeds; seed-dependent at N=8,000; absent at N=2,000). The effect is an
  **interaction of higher-order wiring × captured recurrent density** — neither
  alone suffices (size alone, on matched-degree wiring, buys nothing). This is
  exactly why degree+E/I summary statistics fail to predict regime: the predictive
  content is in the higher-order placement that those statistics discard.
- **Consistent with NSE03.** The gain comes from genuine higher-order structure,
  not from replication/scale per se — in line with NSE03's "pure replication =
  zero gain."

## 6. Confirmatory replication (fresh seeds)

Independent replication (`nse04_cuda_confirm.json`, sizes {8000, 30000},
`--graph-seed-base 70707070`, 432 runs, 2317 s). It both **confirms** the N=30,000
positive and **sharpens** the picture at N=8,000.

**Confirm — real vs `config_degree_ei` (strongest null), `distributed`
(n_real_runs=12, Cohen's d, diff CI95):**

| signature | N=8,000 real/null (d, CI) | N=30,000 real/null (d, CI) |
|---|---|---|
| mean_rate_hz | 10.36 / 0.26 (+1.35, [4.7, 15.6]) **sep** | 8.85 / 0.26 (+2.12, [5.3, 11.5]) **sep** |
| pr_groups | 28.8 / 52.7 (−1.34, [−36.8, −11.4]) **sep** | 15.1 / 52.9 (−2.40, [−49.2, −25.3]) **sep** |
| mean_abs_corr | 0.28 / 0.05 (+1.21, [0.09, 0.39]) **sep** | 0.51 / 0.05 (+2.07, [0.29, 0.63]) **sep** |
| branching_ratio | 0.39 / 0.00 (+1.30, [0.16, 0.61]) **sep** | 0.71 / −0.01 (+3.03, [0.53, 0.88]) **sep** |
| criticality_distance | 0.61 / 1.00 (−1.30) **sep** | 0.29 / 1.01 (−3.03) **sep** |
| intrinsic_timescale_ms | 19.6 / 0.87 (+0.98, [5.4, 34.4]) **sep** | 34.3 / 0.59 (+1.25, [15.6, 56.2]) **sep** |

Separation count vs the strongest null (`config_degree_ei`, |d|≥0.8, CI excludes
0): **13/14** signatures at both N=30,000 protocols and N=8,000 distributed;
10/14 at N=8,000 local.

**The threshold is region/density-dependent, not a sharp node count.** In the
primary run the N=8,000 snowballs averaged mean-degree 89 and did **not** ignite;
in the confirm run, fresh-seed N=8,000 snowballs reached mean-degree up to 118
and **did** ignite (real 10.4 Hz). Ignition tracks whether the sampled subgraph
captures enough of the dense recurrent core, not the node count per se — but the
degree-matched null of the *same* draw still never ignites, so the gap remains a
higher-order-wiring effect at every draw.

**The rock-solid invariant (both runs, all seeds, all sizes, both protocols):**
**no matched null ever ignites** — the maximum null mean-rate observed anywhere
across both runs is **0.68 Hz**; degree + E/I-preserving nulls sit at the
quiescent floor regardless of size or drive. Only the real connectome's
higher-order wiring ignites, and only when the sample captures enough recurrent
structure.

## 7. Honest evidence level & limits

- **Evidence class:** `exploratory_scaling` — simulated LIF dynamics on real
  wiring. This is **not** biological validation and makes **no** claim about
  intelligence, consciousness, or capability.
- **What is established:** at matched size, matched degree + E/I, and matched
  drive, the real fly connectome's higher-order wiring produces dynamical
  signatures that lie far outside the matched-null bootstrap distribution — a
  genuine, measured emergence gap (10-13/14 signatures separate from the strongest
  null, |d|≥0.8, CIs excluding 0) — **conditional on the sampled subgraph
  capturing enough recurrent structure** (robust at N≥30,000 across seeds; present
  at N=8,000 for denser draws). The invariant underwriting the whole result: **no
  degree+E/I-matched null ever ignites** (max 0.68 Hz anywhere, both runs).
- **What is NOT established:** that these dynamics are biologically realistic, or
  that the full-connectome magnitude (single unique instance → extreme but
  small-variance d values) is independently powered. The ignition threshold is a
  property of captured recurrent density, specific to snowball sampling and this
  LIF parameterization — not a universal node count.
- **Negatives preserved:** the primary-run N=2,000 and N=8,000 draws show **no**
  separation from the strongest nulls on any signature — reported, not hidden
  (the confirm run shows N=8,000 ignites only for denser draws). Under `local`
  focal drive the full 127,400-node graph stays near-silent and signals mildly
  reverse. Avalanche size/tail metrics are NaN at ignition (continuous activity,
  no discrete avalanches).

## Reproduce
```bash
# on a CUDA GPU host (files staged in a working dir), or any CUDA host with
# graph_expand.py + torch_lif.py importable:
python run_emergence.py --parquet shiu/2023_03_23_connectivity_630_final.parquet \
  --device cuda --sizes 2000 8000 30000 --full \
  --n-real 4 --n-nullseed 2 --n-drive 3 --out results/nse04_cuda.json
python summarize.py results/nse04_cuda.json
```
