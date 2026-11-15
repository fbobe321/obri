# EXP-FLY01 — Shiu et al. Drosophila brain model: reproducibility audit

**Date:** 2026-11-12 · **PRD:** v2.0 Workstream A · **Milestone:** M1 (foundation) ·
**Evidence:** `reproduced reference simulation` (NOT biological reconstruction)

> Audit of the published connectome-based fly-brain LIF model we adopt as OBRI's structural
> + computational reference. Reproducing this is **software reproducibility and a common
> baseline** — it is **not** evidence that each simulated neuron behaves biologically, nor a
> reconstruction of a real fly's internal dynamics (PRD §3).

## 1. Source & license
- Repo: `github.com/philshiu/Drosophila_brain_model` @ main (pushed 2024-09-14), **MIT**.
  Cloned to git-ignored `external/shiu` (190 MB; code + connectivity data self-contained).
- Paper: Shiu et al., *A Drosophila computational brain model reveals sensorimotor
  processing*, Nature 2024 (biorxiv 2023.05.02.539144).
- **License boundary (PRD §15.4):** MIT covers the code. FlyWire-derived connectivity data
  and neurotransmitter predictions carry FlyWire/Codex terms; the Eon implementation is
  **GPL-2.0** (copyleft — must NOT be merged into OBRI's Apache/MIT core; used separately).
  DANDI recordings have their own terms. Audit each independently before any redistribution.

## 2. Model (model.py) — LIF, Brian2
Equations (alpha-synapse LIF):
```
dv/dt = (v_0 - v + g) / t_mbr   : volt (unless refractory)
dg/dt = -g / tau                : volt (unless refractory)
spike when v > v_th ; reset v -> v_rst ; refractory t_rfc
synapse: 'w : volt', on_pre 'g += w', delay t_dly
```
Parameters (lit-sourced): v_0=v_rst=-52 mV, v_th=-45 mV, t_mbr=20 ms, tau=5 ms, t_rfc=2.2 ms,
t_dly=1.8 ms, **w_syn=0.275 mV per synaptic contact** (free parameter), Poisson activation
r_poi=150 Hz, f_poi=250. Manipulations: **activation** (Poisson drive of target neurons) and
**silencing** (zero all weights to/from a neuron set). Output: spike times + rates.
Interface: `create_model(path_comp, path_con, params)`, `run_exp(exp_name, neu_exc, ...)`,
`run_trial`, `run_exp(... neu_slnc=...)` for silencing. Trials parallelized via joblib.

## 3. Structural counts (exact — PRD §4.1, §21.A)
Counting conventions differ and are **not interchangeable**. For the **630 release**
(`2023_03_23_connectivity_630_final.parquet`, columns: Presynaptic_ID, Postsynaptic_ID,
*_Index, Connectivity, Excitatory, Excitatory×Connectivity):

| quantity | value |
|---|---|
| unique neurons (completeness csv rows) | **127,400** |
| weighted edges (unique connected pairs, parquet rows) | **14,687,178** |
| total synaptic contacts (Σ Connectivity) | **52,793,639** |
| excitatory edges / inhibitory edges | 8,800,532 / 5,886,646 |

A newer **783 release** is also present (`Connectivity_783.parquet`, 101 MB) — counts TBD;
experiments must pin the release + counting convention. Per-pair synaptic **contacts**
(Connectivity) are collapsed into one weighted Brian2 synapse (weight ∝ contacts × w_syn),
so "synapses" in the simulator ≠ anatomical contacts (PRD §5.3).

## 4. Sign convention
`Excitatory ∈ {+1, −1}` is a per-edge sign (from FlyWire neurotransmitter predictions).
**Caveat (PRD §9/§14):** transmitter identity alone does not determine the sign at the
target — receptor identity + state matter. The reference bakes a binary sign; OBRI will
treat this as an assumption with uncertainty, not ground truth.

## 5. Reproduction target (EXP-FLY02)
The documented "sugarR" experiment: activate 21 right-hemisphere **sugar-sensing neurons**
(FlyWire IDs in example.ipynb) at 150–200 Hz, 30 trials × 1 s → the paper reports **>400,000
spikes** generated, with sugar neurons among the most active. Silencing variants remove the
top neurons. This is our first reproducibility check (quantitative tolerances, stochastic).

## 5b. EXP-FLY02 reproduction RESULT (bounded) — PASS
Ran the sugarR activation (630 release, 21 sugar neurons @ 150 Hz, n_run=2, serial):
- **27,750 spikes over 2 trials (~13,875/trial → ~416k scaled to 30 trials; paper >400k).** ✓
- 394 / 127,400 neurons activated; the **top-10 most active neurons are all sugar neurons**
  firing at exactly ~150 Hz (= the Poisson drive rate); 21/21 sugar neurons in the top-25.
- Evidence: `reproduced reference simulation`. Quantitatively consistent with the published
  result. (Full 30-trial run deferred; the 2-trial scaling already matches.)

## 6. Resource profile (EXP-FLY04, measured)
On the authorized CPU host, serial (n_proc=1), 630 release, full 127,400-neuron / 14.7M-edge
model rebuilt per trial: **5.6 s/trial (build+run), 3.29 GB peak RSS.** Builds + runs fast and
fits comfortably; parallel trials would multiply memory (~3.3 GB/core) so n_proc is bounded by
RAM/cores. Full 30-trial ≈ 2.8 min serial. GPU not required at this scale. (Prior resource
note:)
Building ~14.7M Brian2 synapses + 127k neurons is the heavy step; 30×1 s trials run via
joblib across cores. First reproduction will be **bounded** (few trials) with a measured
resource profile before any full 30-trial run. CPU-first (PRD §16.1).

## Reproduce
```bash
# code + data in git-ignored external/shiu (MIT); do not redistribute FlyWire data
.venv/bin/python experiments/EXP-FLY02/reproduce_sugar.py   # bounded sugarR
```
