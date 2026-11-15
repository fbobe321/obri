# EXP-BM-FLY — OBRI-RC-FLY-STRUCT: a scored, reproducible fly benchmark task

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream H · **Milestone:** M8 · extends **AC-15**
(PRD v1.8) to the fly family ·
**Evidence:** `reproduced reference simulation` — software reproducibility, **NOT biological
reconstruction** (PRD §3).

> `OBRI-RC-FLY-STRUCT` turns the validated Shiu *sugarR* reproduction (EXP-FLY02/FLY03) into a
> **scored OBRI-RC task**: it measures whether an independently-run candidate fly model, driven
> by the published activation protocol, **reproduces** the published spike statistics. It is a
> **reproduction / output benchmark**, not a reconstruction of a real fly's dynamics.

---

## 1. Honest scope (read first)

- **STRUCT = software reproducibility of a published simulation.** A pass means "your fly
  model, run under the documented protocol, gives the same spike statistics as the Shiu
  connectome LIF model." It is **not** evidence that the simulated neurons are biologically
  faithful, nor a reconstruction of a real fly's internal dynamics.
- **Three levels are never collapsed** (PRD §4/§6). Only **E1 (output)** is scorable here.
  **E2 (functional)** and **E3 (mechanistic)** are **`not_evaluable`** and are **NOT faked**
  (no numeric score is emitted for them):
  - *E2 not_evaluable* — reproducing a fixed published simulation tests no genuinely novel
    condition / generalization. Predicting **real fly recordings** is the separate **FUNC**
    family, which depends on the registration work and is **out of scope** here.
  - *E3 not_evaluable* — no hidden mechanism is being recovered. The Shiu model's parameters
    are **public literature constants**, and the real fly's biophysics are **unknown** (not
    synthetic ground truth). No mechanistic credit.
- **Fly vs human families are kept separate** (PRD v2.0). This task is fly-only
  (`obri_rc/tasks_fly.py`); the human biological family lives in `obri_rc/tasks_human.py`
  (tier 5). Evidence label for the fly reference is `reproduced reference simulation`, distinct
  from the human family's `biological_recording`.

---

## 2. Task design (`OBRI-RC-FLY-STRUCT-001`)

**Public data = activation protocol + a documented reference summary** (there is no hidden
test — see §4). A candidate (`obri_rc.interface.Reconstructor` subclass, via the
`FlyReconstructor.run_protocol` entry point) runs its **own** fly model under the protocol and
returns spike statistics.

### 2.1 Activation protocol (PUBLIC, pinned)
- **Stimulus:** the documented *sugarR* experiment — activate **21 right-hemisphere
  sugar-sensing FlyWire neurons** with a **150 Hz Poisson** drive (`f_poi=250`), **1 s trials**.
- **Connectome version pin** (PRD §4.1, §21.A): **630 release**
  (`2023_03_23_connectivity_630_final.parquet` + `..._completeness_630_final.csv`),
  **127,400 neurons**, **14,687,178 weighted edges**, **52,793,639 synaptic contacts**.
- **Counting-convention pin:** weighted edges = unique connected pairs (parquet rows);
  per-pair synaptic **contacts** (`Connectivity`) are collapsed into **one** weighted Brian2
  synapse (weight ∝ contacts × `w_syn`), so simulator "synapses" ≠ anatomical contacts
  (FLY_REFERENCE_AUDIT §3). `w_syn = 0.275 mV`.

### 2.2 Reference summary (from COMMITTED EXP-FLY02 / EXP-FLY03 results)
| quantity | reference | tolerance | source |
|---|---|---|---|
| spikes / trial | **~13,875** (range 13,479–14,145) | ±12 % | EXP-FLY02 ~13,875; EXP-FLY03 ~13,839 mean |
| driven (sugar) neuron rate | **~150 Hz** (= Poisson drive) | ±10 % | EXP-FLY02/03 |
| top-active identity | **top-10 are all sugar**; 21/21 sugar in top-25 | hard | EXP-FLY02/03 |
| distinct neurons fired | **~394** (per-trial 362–388) | ±15 % (secondary) | EXP-FLY02/03 |

### 2.3 E1 scoring (agreement with the reference reproduction)
`reproduced = True` iff **all three** gates pass:
1. **total spikes/trial** within ±12 % of ~13,875;
2. **driven-neuron rate** within ±10 % of 150 Hz;
3. **top-active identity**: top-10 most-active neurons are all sugar AND ≥90 % of the 21 sugar
   neurons appear in the top-25.

`n_neurons_fired` is reported as a **secondary** metric (not a gate). Every scorecard also
carries a **null context** (`E1_output.vs_null`) — the null candidate's result on the same
protocol — so a pass is always shown against the floor.

---

## 3. Candidates & scorecard — does it discriminate? **Yes.**

| candidate | what it is | spikes/trial | driven rate | top-10 all sugar | **reproduced** |
|---|---|---|---|---|---|
| **`shiu-baseline`** | the **actual** Shiu Brian2 model (external/shiu, 630, 1 trial, seed 1000) | **13,479** (rel_err 0.029) | **149.3 Hz** | **True** (21/21 sugar fired) | **True** ✓ |
| `null-wrong-stats` | trivial null: returns deliberately wrong statistics | 500 (rel_err 0.96) | 12 Hz | False | **False** ✗ |

**Verdict:** `task_discriminates_baseline_from_null = True`. The baseline run took **6.6 s**
(single serial trial, `runtime_cython`, ~3.3 GB — the one bounded Brian2 run). The baseline's
13,479 spikes/trial matches EXP-FLY03 trial 0 exactly (same seed), confirming the task is
wired to the validated path. E2/E3 are `not_evaluable`; leakage check passes (no hidden
params).

Scorecard artifact: `experiments/EXP-BM-FLY/fly_struct_scorecard.json`.

---

## 4. Integrity of a reproduction task

Unlike the synthetic T0–T4 tasks, a reproduction benchmark has **no hidden synthetic
parameters to leak** — the reference summary is **public by design** (it is the documented
target). Integrity here is different: the candidate must **actually RUN a fly model** under
the protocol and produce its own statistics, **not echo** the published numbers. The baseline
`ShiuFlyReconstructor` runs the real Brian2 model; the `NullFlyReconstructor` returns wrong
statistics to prove the task separates a genuine reproduction from a non-reproduction. The
generic `obri_rc.leakage` check passes trivially (no private `_truth`), and
`task.integrity_check()` documents this explicitly.

---

## 5. Files

- `obri_rc/tasks_fly.py` — `FlyStructReproductionTask`, `FlyReconstructor` (base),
  `ShiuFlyReconstructor` (baseline), `NullFlyReconstructor` (null).
- `experiments/EXP-BM-FLY/run_fly_benchmark.py` — runner (emits the scorecard JSON).
- `experiments/EXP-BM-FLY/fly_struct_scorecard.json` — scorecard artifact.
- `tests/test_obri_rc_fly.py` — scoring/discrimination/honesty tests (stub candidates; no
  Brian2 needed).

## Reproduce
```bash
# bounded: 1 (or 2) serial trials of the real Shiu model (~6 s/trial, ~3.3 GB)
.venv/bin/python experiments/EXP-BM-FLY/run_fly_benchmark.py 1
# logic tests (fast, no external/shiu):
.venv/bin/python -m pytest tests/test_obri_rc_fly.py -q
```
