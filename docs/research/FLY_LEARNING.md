# EXP-FLY16 — Associative learning in the fly mushroom body (real connectome structure)

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream E · **Milestone:** M5 ·
**Evidence:** `synthetic_validation` with real connectome structure
(NOT biological-learning validation)

> The milestone: demonstrate biologically-grounded **associative learning** in the fly
> mushroom-body (MB) circuit **extracted from the real connectome**. We identify the MB
> neurons (KC/MBON/DAN/PN) in the FlyWire/Shiu 630 connectome, extract the MB sub-circuit
> wiring, and run a dopamine-gated plasticity model that **acquires, retains, forgets, and
> discriminates** a conditioned odor — read out with a *targeted* MBON probe (the TC06 lesson).

## Honesty / scope (PRD §3, §16)
- The connectome **STRUCTURE is real / measured**: which neurons are Kenyon cells (KC),
  MB output neurons (MBON), dopaminergic neurons (DAN) and antennal-lobe projection neurons
  (PN), and how they wire, come from the FlyWire proofread connectome (Shiu 630 release).
- The learning **DYNAMICS are a biologically-MOTIVATED MODEL** (canonical DAN-gated KC→MBON
  depression; Hige 2015, Cohn 2015, Aso 2014), **not fit to any biological fly-learning
  recording**. There is no measured fly-memory trace reconstructed here.
- Evidence class = `synthetic_validation` on real connectome structure. **E3-as-biological
  stays `not_evaluable`** (no biological learning recording to validate against). We do **not**
  claim to have reconstructed a real fly's memory.

## 1. MB circuit identified in the connectome (real structure)
Neurons identified by FlyWire `cell_class`, restricted to the Shiu 630 neuron set; sub-circuit
contact-count matrices extracted from `2023_03_23_connectivity_630_final.parquet`.

| population | cell_class | count | key pathway | edges (pairs) |
|---|---|---:|---|---:|
| PN (odor input) | `ALPN` | 563 | PN→KC | 19,303 |
| KC (sparse code) | `Kenyon_Cell` | 5,095 | KC→MBON (plastic) | 51,172 |
| MBON (readout) | `MBON` | 83 | DAN→MBON | 1,414 |
| DAN (reinforcement) | `DAN` | 298 | DAN→KC | 41,283 |

The MB sub-circuit is small (~5k KC, 83 MBON, 298 DAN) → simulates in <1 s on CPU; the full
127k-neuron brain is never run. (`projectv/circuits/mushroom_body.py :: extract_circuit`.)

## 2. The plasticity rule (dopamine-gated associative depression)
A vectorised **rate model** on the extracted wiring:
- odor → PN pattern → **sparse KC code** via the real PN→KC matrix + k-winners-take-all
  (models APL-feedback sparseness; ~5% of KCs active, ~255 KCs per odor);
- MBON readout = `KC · (W0_KC→MBON ⊙ g)`, where **`g ∈ [0,1]` is a plastic gain** per KC→MBON
  synapse (1 = naive, 0 = fully depressed) — **`1−g` is the memory trace**;
- **associative depression** (one CS+DAN pairing):
  `Δg_ij = −η · r_KC_i · d_j · g_ij`, with `d_j` = **compartmental dopamine at MBON j** derived
  from the real DAN→MBON wiring → depression happens only where KC activity **and** dopamine
  coincide (the canonical rule);
- **retention / forgetting**: `Δg_ij = (1 − g_ij)/τ_recover` — depressed synapses recover
  toward baseline over a slow timescale.
  Free model params: `η=0.20`, `τ_recover=60`, KC sparsity `0.05`.

## 3. Result — acquisition, retention, specificity
Two odors defined as PN patterns; **CS+** paired with a specific DAN reinforcement channel
(29/298 DANs → targeted MBON compartment of 18/83), **CS−** presented unpaired. KC-code overlap
(Jaccard): CS+/CS− = 0.02 (distinct), CS+/similar = 0.59 (overlapping). Readout = mean MBON
response over the DAN-targeted compartment (targeted learned-pathway probe).

**(a) Acquisition** (20 training trials; % change in targeted MBON readout):

| odor | readout before → after | change | note |
|---|---|---:|---|
| CS+ (paired) | 0.0351 → 0.0225 | **−35.9%** | associative depression |
| CS− (unpaired) | 0.0269 → 0.0266 | −1.2% | control |
| similar odor | — | −29.7% | generalises (overlap-driven) |

→ **associative + specific**: CS+ changes **28.7×** more than the unpaired CS−. Depression
requires DAN coincidence (a CS presented with zero DAN produces *no* weight change — verified
in `test_associative_requires_dan`).

**(b) Retention / forgetting** (CS+ readout recovers toward naive over rest time):

| delay | 0 | 15 | 30 | 60 | 120 | 240 |
|---|---|---|---|---|---|---|
| CS+ readout | 0.0225 | 0.0253 | 0.0275 | 0.0305 | 0.0334 | 0.0348 |
| memory retained | 100% | 78% | 60% | 36% | 13% | 2% |

→ a graded **forgetting curve**: the memory decays back toward the naive readout (0.0351).

**(c) Specificity** — three levels:
- **Odor specificity**: CS+ discriminated from CS− by 28.7× (above).
- **Generalisation**: a *similar* odor (KC overlap 0.59) inherits **83%** of the CS+ change —
  learning generalises in proportion to KC-code overlap, as in the fly.
- **Compartment localisation**: CS+ readout drops in the **DAN-targeted** MBONs
  (0.0351→0.0225) but is nearly unchanged in **untargeted** MBONs (0.0271→0.0264) — the memory
  is written only to the reinforced compartment.

## 4. Three-level framing
- **Output** — the MBON readout for CS+ falls 36% after training and recovers with rest.
- **Functional** — CS+ vs CS− discrimination (28.7×), graded generalisation to a similar odor
  (83%), compartment-localised memory. A *targeted* probe is essential: this is the TC06
  lesson — whole-population activity would blur the odor- and compartment-specific trace.
- **Internal** — the **KC→MBON weight change is the memory**: 9,945 synapses depressed, all on
  **CS+-active KCs** (inactive-KC synapses stay exactly at baseline → perfectly CS+-specific
  trace), concentrated on the DAN-targeted compartment.
- **E3-as-biological** — `not_evaluable`: no biological fly-learning recording; the measured
  part is the connectome structure, the learning dynamics are a model.

## Honest status vs milestone M5
**Achieved (scoped).** On the **real** MB connectome sub-circuit, a biologically-motivated
dopamine-gated depression rule shows all three hallmarks of MB associative learning —
**acquisition** (CS+ vs CS− discrimination), **retention/forgetting**, and **specificity**
(odor + compartment) — read out with a targeted MBON probe. This is `synthetic_validation`
with real connectome structure, **not** a reconstruction of a real fly's memory, and the
timescales are free model parameters, not measured. Next: drive KCs through the full PN→KC
odor transform from real ORN responses; add second-order conditioning / extinction / reversal
protocols; and compare MBON-valence readout against published behavioural-learning summaries.

## Reproduce
```bash
# needs gitignored external/shiu (Shiu 630) + data/raw/flywire annotation TSV
.venv/bin/python experiments/EXP-FLY16/run_mb_learning.py
.venv/bin/python -m pytest tests/test_mushroom_body.py -q
```
Circuit + model: `projectv/circuits/mushroom_body.py` · experiment:
`experiments/EXP-FLY16/run_mb_learning.py` · results JSON:
`experiments/EXP-FLY16/results_mb_learning.json`.
