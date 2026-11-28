# OBRI-RC Human-Neuron Benchmark (EXP-HUM02)

**Task ID:** `OBRI-RC-HUMAN-NEURON-ELEC-001` · **Tier:** T5 (biological) · **PRD:** v2.0
supplement (human-neuron family) · **Status:** validated, local evaluator.

> This benchmark wraps the EXISTING, validated single-human-neuron electrical result
> (`experiments/biological_neuron/exp_n01_n02.py`) as a scored OBRI-RC task. It measures
> **held-out biological prediction** — NOT mechanistic reconstruction.

## 1. What it is (and is not)

A candidate reconstructor is fit on some current-injection sweeps of **one real human
cortical neuron** (DANDI 000023 Patch-seq, Allen Institute) and must **predict the
membrane-voltage trace of held-out sweeps** given only the injected-current waveform.

- The reference is a **biological MEASUREMENT**, not synthetic ground truth. There are no
  hidden "true" parameters, because we do not know this neuron's channel densities,
  morphology, or kinetics.
- Reproducing a held-out voltage trace is **electrical predictive fidelity** under the tested
  conditions — it is **not** recovery of the cell's biophysics (PRD §5.3).

This is the honest counterpart to the synthetic OBRI-RC tasks (T0–T3), where mechanisms are
known and E3 *is* scorable. Here, **E3 is not_evaluable, always.**

## 2. Three-level scoring (kept separate — never collapsed)

| Level | Here | Scored? |
|-------|------|---------|
| **E1 output** | Held-out voltage prediction, **interpolation**: held-out sweeps whose amplitudes lie strictly *inside* the trained amplitude range. | yes |
| **E2 functional** | Functional **generalization** to a genuinely novel condition: the highest-amplitude sweep(s), strictly *above* every training amplitude (extrapolation). | yes (if such a sweep exists; else `not_evaluable`) |
| **E3 mechanistic** | Recovery of the neuron's true biophysical mechanisms. | **`not_evaluable` — always.** Biological, not synthetic; no mechanistic credit. |

E1/E2 metrics per held-out sweep (aggregated by median over sweeps):
voltage **correlation**, **nRMSE**, **subthreshold RMSE** (spikes masked), **Gamma
spike-coincidence**, and **spike-count MAE**. E1 also reports a **resting-potential null**
(flat Vm at Vrest) for context.

## 3. Integrity (no leakage)

- The candidate **never receives the held-out voltage** — only the held-out injected current
  at prediction time.
- The train / E1 / E2 sets are **amplitude-disjoint**: E1 amplitudes are strictly interior to
  the trained range (true interpolation, no same-stimulus repeat); E2 amplitudes are strictly
  above every training amplitude (true extrapolation). `held_out_leakage_check()` verifies no
  held-out current/voltage array appears in the public training data.
- There is no hidden synthetic `_truth`, so the standard `obri_rc.leakage` check trivially
  passes (nothing to leak). The relevant integrity guarantee is the held-out-disjointness
  check above.

## 4. Candidates

Both reuse the validated trace simulators in `projectv/cellular/traces.py`. The passive core
(gL, C, EL) is **measured** from the cell's subthreshold training sweeps; only the spiking
parameters are fit, to the **spike counts** of the suprathreshold training sweeps (the same
objective as EXP-N01/N02).

- **`LIF`** — leaky integrate-and-fire (3 fitted params: vth, vreset, tref). No adaptation.
- **`AdEx`** — adaptive exponential I&F (6 fitted params: vth, vreset, ΔT, a, b, τw).
- **`resting-null`** — predicts a flat line at the resting potential (the E1/E2 floor).

Neither exposes `report_mechanisms()` (returns `None`): the fitted phenomenological parameters
are not the biological cell's true biophysics, so E3 stays `not_evaluable`.

## 5. Result — LIF vs AdEx on the held-out human neuron

Cell **676839274** (*Homo sapiens*, DANDI 000023); 2.0 s long-square steps. 11 training sweeps
(subthreshold + 130/210 pA supra), E1 held-out = 3 sweeps (140, 170, 170 pA; interior to the
trained 130–210 pA range), E2 extrapolation = 2 sweeps (290 pA; above the 210 pA training max).
Held-out leakage check: **passed**. Artifact: `experiments/EXP-HUM02/result_human_neuron.json`.

| Candidate | E1 corr | E1 nRMSE | E1 sub-RMSE | E1 spk-MAE | E2 corr | E2 nRMSE | E2 sub-RMSE | **E2 spk-MAE** | E3 |
|-----------|--------:|---------:|------------:|-----------:|--------:|---------:|------------:|---------------:|----|
| resting-null | 0.00 | 1.10 | 11.7 mV | 7.67 | 0.00 | 1.10 | 13.1 mV | 23.50 | n/a |
| **LIF** | **+0.967** | 0.530 | 5.0 mV | 7.67 | +0.684 | 0.855 | 9.7 mV | **26.50** | not_evaluable |
| **AdEx** | **+0.967** | 0.568 | 5.5 mV | 7.67 | **+0.834** | **0.719** | **7.9 mV** | **3.50** | not_evaluable |

**Reading the result (honestly):**

- **E1 (interpolation):** both LIF and AdEx track the held-out voltage well (corr ≈ 0.97,
  sub-threshold RMSE ≈ 5 mV) and both decisively beat the resting null (nRMSE ≈ 0.53–0.57 vs
  1.10). At interpolated amplitudes the two model families are **indistinguishable on output
  fidelity** — added mechanism buys nothing here.
- **E2 (extrapolation to novel 290 pA drive):** the families **separate**. LIF, lacking spike-
  frequency adaptation, **runs away and massively over-fires** at the untrained high drive
  (spike-count MAE **26.5**), while AdEx's adaptation current holds firing in check
  (spike-count MAE **3.5**) and also wins on waveform (corr 0.83 vs 0.68, sub-RMSE 7.9 vs
  9.7 mV). **This is the functional-generalization signal the benchmark is designed to
  expose:** two models that look equal on in-range output are told apart only by a genuinely
  novel condition.
- **E3:** `not_evaluable` for every candidate. We do not know this neuron's true channels, so
  no model earns mechanistic credit — no matter how well it predicts.
- **Gamma spike-coincidence** stays near 0 for all models (precise millisecond spike timing
  over a 2 s trace is not recovered); the spike-count MAE is the informative spike metric here.

## 6. Scope statement

`OBRI-RC-HUMAN-NEURON-ELEC` measures **held-out biological prediction (electrical)** on a
single real human neuron. Strong E1/E2 scores mean a candidate **predicts** this cell's
voltage under tested and novel current injections — they do **not** mean the candidate
**reconstructed** the cell's mechanisms. E3 is and remains `not_evaluable` for biology whose
ground-truth parameters are unknown. Keep this family separate from the synthetic tasks and
from the fly parameterizations (PRD v2.0).

## 7. Reproduce

```
.venv/bin/python experiments/EXP-HUM02/run_human_neuron.py   # -> result_human_neuron.json
.venv/bin/python -m pytest tests/test_obri_rc_human.py -q
```

Files: `obri_rc/tasks_human.py` (task + candidates), `experiments/EXP-HUM02/run_human_neuron.py`
(runner + artifact), `tests/test_obri_rc_human.py`.
