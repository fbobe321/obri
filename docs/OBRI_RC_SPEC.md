# OBRI Reconstruction Challenge (OBRI-RC) — Specification v0.1

**PRD:** v1.8 · **Date:** 2026-11-12 · **Status:** draft spec (local evaluator first; no
hosted leaderboard yet). Working name OBRI-RC.

> A versioned, open benchmark that measures **how much of a neural generating system can be
> reconstructed** from realistic measurements — scored on **three independent levels**, never
> collapsed into one deceptive number. The benchmark exists to **expose the difference
> between apparent success and genuine reconstruction**.

## 1. The three levels (every task scores these separately — PRD §4)
- **E1 Output** — reproduces withheld observations (correlation / nRMSE / spike-distance …).
- **E2 Functional** — behaves like the reference under **genuinely novel** conditions (new
  stimuli, perturbations, learning, retention, forgetting). Train ≠ test; held-out *stimulus*,
  not a repeat (GN07c).
- **E3 Mechanistic** — recovers identifiable hidden mechanisms (connectivity, E/I, time
  constants, plasticity rule, hidden states) — **only where reference mechanisms are known**
  (synthetic ground truth, or independently measured biology). Unsupported ⇒ `not_evaluable`,
  never 0 or 1.

## 2. Submission interface (PRD §9.3)
A candidate implements (conceptually):
```
fit(observations, metadata)      # calibrate to the task's training observations
initialize(context)              # set up internal state for a run
predict(stimulus, state) / step(dt, input)   # generate its OWN activity
checkpoint() / restore(cp)       # separate simulation state from measurement state
```
Any framework (NumPy/PyTorch/JAX/Brian2/NEST/…) is allowed if it satisfies the interface and
resource limits. Participants **never receive private reference parameters** (PRD §5.1, §7.3).

## 3. Tiers (PRD §5.2)
- **T0 sanity** — small linear/IF systems, near-full observation; parameter recovery up to
  symmetry.
- **T1 hidden-state** — small recurrent spiking/rate circuits, STP, intracellular Ca; sparse/
  pooled/noisy observation; score E1/E2/E3.
- **T2 multimodal** — observation ladder (population → fMRI → +structure → +ephys → +calcium);
  marginal value of each modality; **structural constraints must be noisy/incomplete** (real
  dMRI is not exact wiring).
- **T3 learning & memory** — acquisition / retention / forgetting / interference / recovery;
  **score before AND after learning**; a correct-stationary-but-wrong-learning model must be
  distinguishable.
- **T4 cross-architecture** — reconstruct with the **wrong model family**; report which probes
  (activity / novel stimuli / perturbation / learning / modality) detect the mismatch.
- **T5 biological** — recorded neurons/pairs/circuits/human fMRI; **E3 credit only for
  independently measured mechanisms**; fMRI prediction ≠ microscopic reconstruction. Expands
  as datasets allow.

## 4. Scoring (PRD §6)
- Multidimensional **profile** (output/functional/mechanistic/learning/memory/robustness/
  calibration/efficiency). No single global score on the main board; any optional composite
  must publish its weighting, keep submetrics visible, and **never imply "% of a mind"**.
- Each task declares: **null predictor**, **baseline(s)**, metric direction/units, a
  **defensible ceiling** (or raw performance + uncertainty if none).
- **Uncertainty required**: independent held-out references, multiple seeds, multiple
  conditions, bootstrap CIs; effect sizes not just p-values; don't treat correlated repeats as
  independent samples.
- **Identifiability**: account for symmetries/equivalent parameterizations; reward appropriate
  uncertainty + predictions that would disambiguate; never reward unjustified confidence.

## 5. Integrity (PRD §7)
- Three partitions: **train** (public) / **dev-validation** (public) / **private test**
  (hidden references, stimuli, perturbations, learning experiences).
- **No parameter leakage**: no init from truth, no reading hidden params via the evaluator,
  no hyperparameter selection on private test, no test-condition-specific post-hoc tuning.
  (TC03 bug — blind init — is the canonical lesson.) A leakage test ships with the evaluator.
- **Evaluator security**: v0.1 ships a **downloadable local runner** only; a hosted
  leaderboard would require sandboxed execution (resource limits, no internal access,
  controlled network, isolated ground-truth storage) — not built yet. **Do not fake a blind
  leaderboard.**

## 6. Versioning (PRD §8)
Independent versions for dataset / task / evaluator / scoring / release. Task IDs like
`OBRI-RC-T1-001`. Patch (fix, recompute) / minor (add, keep old) / major (semantics change).
Published historical results keep their exact evaluator+dataset versions. **No silent score
rewrites; no moving goalposts.**

## 7. v0.1 scope (this release — PRD §12 ACs)
Package the validated TC03–TC06 synthetic experiments as ≥5 tasks spanning T0/T1/T2/T3/T4,
each with null+baseline, three-level scoring where measurable, machine-readable artifacts,
version manifest, and a leakage test. Local evaluator only; independent of GitHub. Docs state
clearly: **synthetic reconstruction ≠ real biological reconstruction.**

## Human-neuron family (v2.0 supplement)
`OBRI-RC-HUMAN-NEURON` — synthetic human neuron/synapse models vs independent human recordings (DANDI 000023 Patch-seq ephys; Allen aisynphys STP; DANDI 001336 organoid MEA). Score independently: electrical / calcium / synaptic-STP / adaptation / plasticity / held-out generalization. Biological != synthetic ground truth; no mechanistic-reconstruction credit where connections are unknown. Keep fly & human parameterizations separate.
