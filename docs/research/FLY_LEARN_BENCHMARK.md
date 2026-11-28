# OBRI-RC-FLY-LEARN — the fly mushroom-body learning benchmark (EXP-BM-FLY-LEARN)

**Date:** 2026-11-13 · **PRD:** v2.0 Workstream H · **Milestone:** M8 ·
**Task ID:** `OBRI-RC-FLY-LEARN-001` · **Evidence:** `synthetic_validation`
(real connectome STRUCTURE + modeled learning DYNAMICS; **NOT** biological-learning validation)

> Packages the validated EXP-FLY16 fly mushroom-body (MB) associative-learning result as a
> scored OBRI-RC task. The question it scores: **does a candidate's circuit actually LEARN the
> odor–reward association like the FLY16 reference** — acquire a CS+/CS− discrimination,
> retain-and-forget it over rest, and keep it odor- and compartment-specific — **or does it
> merely emit the documented post-training state?** The benchmark exists to tell those two
> apart (the TC06 lesson), which a single "did the readout drop?" number cannot.

Code: `obri_rc/tasks_fly_learn.py` · runner: `experiments/EXP-BM-FLY-LEARN/run_fly_learn_benchmark.py`
· scorecard: `experiments/EXP-BM-FLY-LEARN/fly_learn_scorecard.json` · tests:
`tests/test_obri_rc_fly_learn.py`. Reuses the EXP-FLY16 circuit + model
(`projectv/circuits/mushroom_body.py`) unchanged.

## Honesty / scope (PRD §3, §16) — three levels never collapsed
- **Connectome STRUCTURE is real / measured**: which neurons are KC / MBON / DAN / PN and how
  they wire come from the FlyWire proofread connectome (Shiu 630). The circuit (563 PN,
  5,095 KC, 83 MBON, 298 DAN) is extracted, not invented.
- **Learning DYNAMICS are a biologically-motivated MODEL** (canonical DAN-gated KC→MBON
  associative depression + slow recovery; Hige 2015, Cohn 2015, Aso 2014), **not fit to any
  biological fly-learning recording**. No real fly memory trace is reconstructed.
- Therefore **E3-biological is always `not_evaluable`** — there is no biological learning
  recording to validate a learning *mechanism* against. The internal weight-change trace is
  scored only against the reference MODEL (synthetic ground truth), kept clearly separate from
  biology. Evidence = `synthetic_validation` with real structure. We do **not** claim to have
  reconstructed a real fly's memory.

## What the candidate does
PUBLIC data = the MB circuit (real sub-circuit) + the training protocol (CS+ paired with a DAN
reinforcement channel, CS− unpaired, 20 trials) + the documented EXP-FLY16 reference summary
(CS+ −36%, CS− −1%, 28.7× discrimination, the retention curve, compartment localisation). The
candidate runs its OWN MB learning model and returns, per experiment, the before/after
targeted-MBON readouts and the retention/forgetting curve (`MBLearningReconstructor.run_learning`),
optionally an internal KC→MBON weight-change trace (`report_memory_trace`).

## Scoring — E1 output / E2 functional / E3 mechanistic
- **E1 output** — the candidate's post-training CS+/CS− MBON readouts (the *reference*
  experiment) match the FLY16 reference within tolerance (20%). **An output-predictor that just
  emits the expected post-state passes E1 — that is deliberate; E2 is the discriminator.**
- **E2 functional (the TC06 probe)** — scored BEFORE *and* AFTER learning on a genuinely
  **NOVEL** odor whose answer is **not** in the public reference summary:
  1. **acquisition** — the CS+ readout must CHANGE before→after (≥ half the reference drop)
     while the unpaired CS− does not, giving a discrimination ratio in the reference ballpark;
  2. **retention / forgetting curve** — must correlate (≥ 0.8) with the reference's recovery
     toward naive, and show real dynamics (a flat curve fails);
  3. **specificity** — partial generalisation to a similar odor (gen. fraction in [0.2, 1.3])
     plus CS− rejection.
  A non-plastic predictor that emits a static post-state fails all three (no before→after
  change, flat retention, wrong novel magnitude).
- **E3 mechanistic** — the internal KC→MBON weight-change trace vs the reference MODEL
  (depression concentrated on CS+-active KCs, compartment-localised). `not_evaluable` if the
  candidate exposes no trace. The `biological` sub-key is **always** `not_evaluable`.

## Integrity
Like `OBRI-RC-FLY-STRUCT`, this is reproduction-style: there are no hidden *synthetic* instance
parameters to leak — the model class and its hyperparameters (η, τ_recover, KC sparsity) are
PUBLIC by design (a candidate must be able to build a learner). Integrity = the candidate must
actually RUN a learning model, not echo the published numbers — which the **NOVEL probe
enforces**: the novel odor's reference answer is kept private and never exposed
(`integrity_check` asserts it is absent from the public protocol).

## Baselines and the headline result
Both run in <1.1 s on the real circuit (the MB sub-circuit is small; the 127k-neuron brain is
never simulated).

| candidate | E1 output | E2 functional | E3 internal trace | what it shows |
|---|---|---|---|---|
| **FLY16 reference learner** (`ReferenceMBLearner`) — runs the real DAN-gated KC→MBON depression model | **pass** (reproduces post-state) | **pass** (acq + retention + specificity on the novel odor) | dg-corr 1.00, 9,945 synapses depressed, CS+-specific | genuine learning passes all three |
| **non-plastic output-predictor** (`NonPlasticOutputPredictor`) — echoes the documented post-state | **pass** (emits the documented numbers) | **FAIL** (before==after, flat retention, wrong novel magnitude) | not_evaluable (no weights) | caught *only* by E2 → the task discriminates |

**Verdict: `task_distinguishes_genuine_learning_from_output_prediction = true`.** The
output-predictor passes E1 by construction yet fails E2, so the benchmark separates a circuit
that learns from one that merely reproduces the published answer.

### Why the NOVEL probe works (the measured magnitudes)
On the **real** circuit the reference-odor numbers are public (CS+ −35.9%, discrimination
28.8×, retention 0.0225→0.0348). The **novel** association, run through the same genuine model,
lands on **distinct** magnitudes — CS+ **−45.2%**, discrimination **9.3×**, retention
**0.0172→0.0312**, naive(before) **0.0314**. An output-predictor that emits the documented
post-state (static 0.0225, flat over delays) therefore gets the novel before→after change, the
retention curve, and the magnitude all wrong. Echoing the public answer cannot fake learning a
new one.

## Reproduce
```bash
# needs the gitignored cached MB circuit (results/fly/mb_circuit_630.npz) or the
# FlyWire annotation TSV + Shiu 630 parquet to re-extract it (projectv.circuits.mushroom_body)
.venv/bin/python experiments/EXP-BM-FLY-LEARN/run_fly_learn_benchmark.py
.venv/bin/python -m pytest tests/test_obri_rc_fly_learn.py -q   # synthetic-circuit tests are CI-safe
```
The scorecard JSON (`fly_learn_scorecard.json`) carries the full three-level profile for both
baselines, the integrity result, and the discrimination verdict.

Keep the fly and human families separate (PRD v2.0): this benchmark is fly-only.
