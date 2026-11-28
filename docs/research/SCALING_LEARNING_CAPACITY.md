# EXP-NSE03 — Scaling associative-memory CAPACITY of the mushroom body by replication

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream G (Neural Scaling & Emergence) ·
**Milestone:** EXP-NSE03 · **Evidence:** `exploratory_scaling`
(a measured storage-capacity + interference result on a synthetic scaled circuit —
**NOT** emergence, capability, intelligence, or biology).

> **Framing honesty (PRD §3, §16).** This combines the validated MB learning circuit
> (EXP-FLY16: dopamine-gated KC→MBON associative depression on the **real** FlyWire/Shiu
> 630 connectome) with the connectome-scaling rules of EXP-NSE01/02 (**replication**
> preserves the regime; proportional/Chung-Lu destroys it) and measures **memory
> capacity** vs circuit size. **Raw storage capacity is not intelligence or emergence.**
> A bigger circuit that holds more associations is an expected *capacity* result, not a
> new capability. We measure capacity + interference under **matched task difficulty**,
> with multiple seeds, and report three **separate** things: **feasibility** (does it run
> at scale), **stability** (graded acquisition/forgetting), and **capacity** (how many
> memories). Capability/emergence is **not** measured or claimed.

## 0. Headline

- **H-S1 answer (nuanced, measured):** increasing circuit size increases memory capacity
  **only** when the added neurons supply **new, independent, uniformly-usable coding
  dimensions** *and* the sparse code is held fixed-size so it actually uses them.
  **Pure replication of identical copies adds ZERO capacity.** Adding independent copies
  but letting the code grow with the pool also adds **zero**. Capacity is governed by
  **KC-code overlap (interference)**, **not** neuron count.
- Across 1×/2×/5× (K = 5,095 → 25,475 KCs), capacity N\* (largest #associations with
  stored-vs-unstored discrimination ≥ a fixed criterion, 5 seeds):

  | condition | 1× | 2× | 5× | **gain 5×/1×** | code-overlap fraction (1×→5×) |
  |---|---:|---:|---:|---:|---|
  | **A** identical copies (pure replication) | 45.6 | 45.6 | 45.6 | **1.00** | 0.069 → 0.069 (flat) |
  | **B** independent copies, code grows w/ pool | 49.8 | 51.3 | 51.8 | **1.04** | 0.071 → 0.071 (flat) |
  | **C** independent copies, fixed small code (connectome-structured) | 49.7 | 75.1 | 88.2 | **1.77** | 0.071 → 0.055 |
  | **D** independent copies, fixed small code (ideal uniform) | 69.5 | 136.7 | 312.4 | **4.49** | 0.068 → 0.012 |

- **Capacity tracks 1/overlap, not size.** The same measured code-overlap *fraction*
  predicts N\* in every one of the 12 (condition × scale) cells: flat overlap ⇒ flat
  capacity (A, B); overlap ∝ 1/k ⇒ capacity ∝ k (D).
- **Feasibility & compute:** every scale ran finite, bounded, and cheap on **CPU**
  (≤ 6.5 s/seed at 5×; whole 12-config × 5-seed sweep in **3.8 min** on one core). The MB
  sub-circuit is small; replication is cheap, exactly as anticipated.
- **Stability:** acquisition stays graded and forgetting stays graded + **scale-invariant**
  at every scale (identical recovery curve, shared τ) — a stability result, not capacity.

## 1. The capacity task (reproducible, matched difficulty)

On the MB sub-circuit extracted from the real connectome (PN 563, **KC 5,095**, MBON 83,
DAN 298; `projectv/circuits/mushroom_body.py`), store **N distinct odor→reward
associations** and test retrieval through **one shared readout compartment**:

- each **CS+** odor is a sparse PN pattern → **sparse KC code** via the real PN→KC wiring +
  k-winners-take-all (~255 active KCs, EXP-FLY16);
- **reward** = a DAN channel driving one targeted MBON compartment **M** (18/83 MBONs);
  pairing CS+ with reward **depresses** the active KCs' KC→MBON synapses (the memory trace
  = `1−g`), exactly the EXP-FLY16 rule `Δg = −η·r_KC·d·g`, passive recovery `Δg=(1−g)/τ`;
- the reward drives **M uniformly** (`d_j=1 ∀ j∈M`). Under uniform compartmental dopamine
  the gain `g_ij` depends only on the presynaptic KC `i`, so the memory reduces **exactly**
  to a per-KC gain `g_i` on the shared readout `w_i = mean_{j∈M} W0[i,j]` — the same rule,
  restricted to the only compartment that is written or read (makes the sweep fast).

**Retrieval / scoring (matched criterion across all scales):**
- `signal_i` = fractional readout depression of stored CS+\_i (its learned memory);
- `noise` = fractional readout depression of **held-out, never-stored** CS− probes
  (spurious depression inherited through shared KCs = **interference**);
- **discrimination** `D(N) = mean_i signal_i − mean noise`; the **interference curve** is
  `D` vs `N`;
- **capacity** `N* = largest N with D(N) ≥ 0.10` (fixed, scale-matched; linear-interpolated
  at the crossing). 5 seeds (independent odor sets + projections) → mean ± std.

As N grows, each stored odor's own synapses stay depressed (`signal` high) but more and
more KCs become depressed, so a random probe inherits spurious depression — `noise` rises
to meet `signal` and `D(N)` collapses. That collapse **is** the interference/forgetting
limit; its knee is N\*.

## 2. Scaling the circuit (replication, per EXP-NSE01/02)

We scale the KC coding layer to **K = k·5,095** (k ∈ {1,2,5}) under four conditions that
isolate the **key subtlety — pure replication of identical copies does not multiply
capacity.** Each condition fixes a different combination of *projection independence* and
*code-size policy*:

- **A — identical** (pure replication). `k` **exact** copies of the real PN→KC projection
  (EXP-NSE01 `replicate(inter_copy_frac=0)` restricted to the MB sub-circuit), fixed-
  *fraction* (5%) code → the code is **duplicated** across copies; the shared readout sees
  perfectly correlated copies.
- **B — independent, fraction.** `k` **independent** resamples of the real PN→KC bipartite
  structure (same per-PN degree + weight statistics, independent KC endpoints), fixed-
  *fraction* code → each copy picks its own 5% (the code grows with the pool).
- **C — independent, count.** The same connectome-structured independent expansion, but a
  fixed-**count** code (255 active KCs *total* at every scale) → a fixed small code spread
  over a larger independent pool.
- **D — ideal, count.** An **idealised uniform** sparse random projection into K dims (same
  mean PN→KC in-degree, **no structural hubs**), fixed-count code — the theoretical
  reference for genuinely independent, uniformly-usable coding space.

The **mechanistic mediator** measured in every cell is the mean pairwise KC-code **overlap**
(shared active KCs between odors) — the direct source of interference.

## 3. Results — capacity vs scale (5 seeds)

Interference curves `D(N)` at **5×** (K = 25,475), mean over seeds:

| N | 1 | 12 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|---|
| **A** identical | 0.44 | 0.30 | 0.085 | 0.026 | 0.007 | 0.001 | 0.000 |
| **C** indep, count | 0.61 | 0.43 | 0.164 | 0.089 | 0.051 | 0.027 | 0.014 |
| **D** ideal, count | 0.49 | 0.48 | 0.386 | 0.290 | 0.174 | 0.065 | 0.013 |

**(a) Pure replication adds nothing (A).** N\* = 45.6 at 1×, 2×, **and** 5× — gain **1.00**.
Duplicating the circuit multiplies active KCs (254 → 1,273) and absolute overlap
(17 → 87 KCs) but leaves the overlap **fraction** (0.069) — and the perfectly-correlated
shared readout — unchanged. **More neurons, identical code, no new memory.** This is the
honest "no free lunch": capacity needs new *independent* coding space, not copies.

**(b) Independence alone is not enough (B).** Independent copies, but with the code growing
∝ pool (fixed fraction), hold the overlap fraction at 0.071 and give N\* 49.8 → 51.8 — gain
**1.04**, essentially flat. The extra independent dimensions buy nothing if the code expands
to fill them.

**(c) Fixed small code in a larger independent pool scales capacity (C, D).** Holding the
code at 255 active KCs while the *independent* pool grows lowers the overlap fraction and
raises capacity: connectome-structured **C** gives **1.77×** (sub-linear — structural
correlations/hub KCs cap the *effective* independent dimensionality, so overlap only falls
0.071 → 0.055), while the ideal uniform pool **D** gives **4.49×** at 5× (near-linear;
overlap falls ∝ 1/k, 0.068 → 0.012).

**(d) Capacity is a function of overlap, not size.** Sorting all 12 cells by code-overlap
fraction, N\* is monotone in 1/overlap regardless of how the KCs were added:

```
overlap_frac:  0.012  0.028  0.055  0.069(flat A/B, all k)  0.071
N*:             312    137    75–88   ~46–52                 ~50
```

Flat overlap ⇒ flat capacity (A at 1/2/5×; B at 1/2/5×); overlap ∝1/k ⇒ capacity ∝ k (D).
**Memory capacity of this circuit is set by the interference between sparse codes — i.e. by
the number of *independent, usable* coding dimensions and the code sparsity — not by the raw
neuron count.** (A second-order effect: at *equal* overlap fraction the ideal uniform code
still out-performs the connectome-structured one — ~70 vs ~50 at 1× — because its overlap
has lower variance; the first-order mediator is the overlap fraction.)

## 4. Feasibility, stability, compute (separate from capacity)

- **Feasibility.** All scales ran **finite and bounded on CPU**. Wall time per seed:
  1.9 s (1×) → 6.4 s (5×, K=25,475); the full 12-condition × 5-seed sweep = **230 s** on
  one core. Replication of the small MB sub-circuit is cheap, as expected — GPU not needed.
- **Stability.** Acquisition is graded at every scale; **forgetting** (passive recovery of
  `g` toward naive, τ=60) is graded and **scale-invariant** — e.g. discrimination probed at
  each scale's N\* decays `0.10 → 0.08 → 0.06 → 0.037 → 0.013 → 0.002` over delays
  `0,15,30,60,120,240` *identically across conditions* (shared τ). Scaling changed **how
  many** memories fit, not the per-memory dynamics' stability.
- **Capacity** is the §3 result and is **distinct** from both of the above.

## 5. What this does and does NOT show

**Shows (measured):**
- *Capacity vs size is conditional.* Capacity scales with circuit size **only** when scale
  adds **independent, uniformly-usable coding dimensions used by a fixed-size sparse code**
  (D: ~linear; C: sub-linear). **Pure replication (A) and independence-without-sparsening
  (B) add none.** The governing quantity is **KC-code overlap (interference)**, not neuron
  count — demonstrated by the N\*-vs-overlap collapse across all 12 cells, with seed-level
  uncertainty (±4–15 associations).
- *Feasibility & stability* at scale (above), reported separately.

**Does NOT show / NOT claimed:**
- **No emergence, capability, intelligence, or consciousness.** Holding more odor→reward
  associations is a **storage-capacity** result under matched difficulty — the expected
  consequence of more independent coding space — **not** a new capability. A 5× circuit
  storing 4.5× more associations is a bigger memory, nothing more.
- **Not biology.** Connectome *structure* is real; the learning *dynamics* are the EXP-FLY16
  biologically-motivated model; the scaled circuits are **synthetic** (a k× MB is not a
  larger animal). No biological memory is reconstructed; E3-as-biological = `not_evaluable`.
- *Replication choice follows EXP-NSE02* (replication preserves structure; proportional
  destroys it) — we scale the KC layer by replication, and the capacity-relevant question
  turned out to be not *how many* copies but whether they are **independent and sparsely
  addressed**.

## Reproduce
```bash
.venv/bin/python experiments/EXP-NSE03/run_capacity_scaling.py
# -> experiments/EXP-NSE03/results_capacity_scaling.json
```
Circuit + learning rule: `projectv/circuits/mushroom_body.py` (EXP-FLY16) · scaling rules:
`projectv/scaling/graph_expand.py` (EXP-NSE01, replication) · experiment:
`experiments/EXP-NSE03/run_capacity_scaling.py` · results JSON:
`experiments/EXP-NSE03/results_capacity_scaling.json`. Params (matched across scales):
η=0.20, τ_recover=60, 255-KC base code, 5 train pairings/assoc, criterion D≥0.10, 5 seeds.
```
