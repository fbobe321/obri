# EXP-WORM — WP-F Scientific Validation Harness

**Work package:** OBRI WP-F (Scientific Validation Infrastructure), governing PRD
`docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md` (§13 required capabilities; §17 Represented /
Constrained / Validated / Necessary / Sufficient discipline).
**Status:** DESIGN / INFRASTRUCTURE ONLY — *no biological experiment is launched by this code.*
**Location:** `experiments/EXP-WORM/validation/` · **Runs on:** `external/venv-eworm/bin/python`
(CPU-only; numpy only — no torch needed for the harness or its tests).

> **What this is.** A *reusable, leakage-safe* library that will later RUN WP-D's mechanism
> candidates (C1–C7) in a provenance-tracked, review-gated way. It **integrates**, and does not
> reinvent, the existing OBRI pieces. **Synthetic fixtures are NOT biological evidence** — every
> self-test run is flagged `synthetic=True` and labelled as such in its record.

---

## 1. What it reuses (integration, not reinvention)

| Concern | Reused from | How |
|---|---|---|
| Comparison + honesty record | WP-C `biofidelity_benchmark.py` (`BenchmarkRecord`/`Comparison`/`NullResult`/`Honesty`) | `schema.ValidationRecord` **wraps** a `BenchmarkRecord` verbatim and adds manifest/nulls/CI/compute/review fields. Extended, not forked. |
| Module on/off control | WP-B `modular/contracts.py` `ModuleConfig` | Each `ModelArm` records `modules_on`/`modules_off`; the module-on/off comparison *is* the baseline-vs-model primitive (`ModuleConfig.baseline()` vs `.with_(mechanism=True)`). |
| Immutable manifest, checksums, exactly-once | frozen-exp `gpu/fleet/fleetq.py` | `manifest.py` content-addresses the sealed manifest with `fleetq.sha256_bytes`/`_canon`; `HeldScorer` applies fleetq's exactly-once acceptance to *held scoring*. |
| Train-only fit + leakage guard | frozen-exp `gpu/worm_addprop_run.py` | "train objective **bit-identical under held-row corruption**" is re-implemented as `ValidationHarness.run_leakage_guard`. |
| Matched attribution nulls + rank-based p | frozen-exp `gpu/measured_constraint.py` | null taxonomy (`flip_matched`/`degree_matched` = matched; `plain` = unmatched) and `p=(#null≥Δ)/(K+1)`. |
| Mechanism registry | WP-A `docs/ri/biofidelity_registry.json` | manifests reference mechanism ids (F1–F8) + arm provenance tags consistent with the registry. |

Run the suite (zero-dep runner, exactly like WP-B):

```
experiments/EXP-WORM/external/venv-eworm/bin/python experiments/EXP-WORM/validation/run_tests.py
# 17 passed, 0 failed
```

---

## 2. The API — an experiment is a manifest + plans

An **experiment** is, by construction:

```
experiment = model arms (modules on/off)         # ModelArm
           + fixed observations (checksummed)     # FixedObservations
           + train / held split (disjoint)        # manifest.train_ids / held_ids
           + matched nulls (≥1 matched REQUIRED)   # NullSpec
           + endpoint (metric + direction)         # Endpoint
           + decision rule (pre-committed GO)       # DecisionRule
           + compute / complexity budget            # ComputeBudget
           + review policy (positive → review)      # review_required_on
```

### 2.1 Build the immutable manifest (`manifest.py`)

`ExperimentManifest.build(...)` **validates every invariant and refuses to seal an unsound
design**, then content-addresses it (`.checksum`). A sealed manifest is a frozen dataclass
(ordinary writes raise `FrozenInstanceError`); `.verify()` recomputes the checksum to catch a
determined `object.__setattr__` bypass. Seal-time refusals (each a `ManifestError`):

- **train/held overlap** → leakage;
- **endpoint `scored_on != "held"`** → that is model selection, not validation;
- **no matched null**, or a **decisive null that is unmatched** (e.g. `plain`) → matched-control absence;
- **unequal free-param counts** between the compared arms → capacity confound;
- an arm exceeding `compute_budget.max_free_params_per_arm`.

### 2.2 Supply the plans and run (`harness.py`)

```python
from harness import ValidationHarness, FixedObservations, ArmPlan, NullPlan

obs = FixedObservations(values, name=...)        # immutable, checksummed
# manifest sealed against obs.checksum (IntegrityError if they disagree)

arms = {
  "baseline": ArmPlan(name, make_targets, fit, held_metric, free_params),
  "model":    ArmPlan(...),
}
nulls = [NullPlan(name="flip_matched", k=50, null_held_metric=...)]

rec = ValidationHarness(manifest, obs, review_hook=...).run(arms, nulls)
```

Caller contracts (the harness supplies the discipline, you supply the mechanism):

- `make_targets(observations, train_ids) -> targets` — **pure function of (obs, train_ids),
  train rows only.** Use `observations.train_view(train_ids)`, which physically hides held rows.
  The leakage guard *proves* compliance (see §3).
- `fit(targets) -> fitted_params` — train-only by construction (targets exclude held).
- `held_metric(fitted_params, held_obs) -> {held_id: scalar}` — the per-source endpoint; scored
  **exactly once** per arm.
- `null_held_metric(seed, held_obs) -> {held_id: scalar}` — one matched-null draw.

`run()` returns a `ValidationRecord`: the wrapped `BenchmarkRecord`, the null ensemble, the
paired-bootstrap CI, `p_decisive_null`, the `ComputeComplexity` ledger, a `provenance` block
(git commit, checksums, versions, timestamp), the `leakage_guard` result, and the GO decision.

---

## 3. The three leakage/bias guards (why they are hard to defeat)

1. **Train/held bleed.** Split disjointness is enforced at manifest-seal (§2.1). At run time the
   **leakage guard** re-builds the train targets with the **held rows corrupted** and refuses the
   run unless the targets are **bit-identical** (`LeakageError`). A `make_targets` that reaches
   past `train_view` into held data changes the targets → caught. (Direct port of
   `worm_addprop_run.py:run_unit`'s `train_objective_bit_identical_under_held_corruption` assert.)
2. **Model-selection / tuning on held.** `HeldScorer` accepts each arm's held endpoint **exactly
   once**, content-addressed over `(fitted_params, metric)`. An identical re-score is idempotent
   (crash/resume); a *different* second score for the same arm raises `ExactlyOnceError`. The
   endpoint itself is fixed in the manifest before the run.
3. **Matched-control absence.** A GO cannot hinge on an unmatched shuffle: the manifest refuses to
   seal unless ≥1 matched null exists and the **decisive null is matched**. The decision is
   `GO ⇔ Δ>0 ∧ CI excludes 0 ∧ p(vs decisive matched null) ≤ α`.

**Consequential-positive handling.** On a GO the harness sets `requires_independent_review=True`,
annotates the decision `GO (PENDING INDEPENDENT ADVERSARIAL REVIEW)`, fires `review_hook(record)`
(default: writes an immutable content-addressed review-request marker under the gitignored
`validation/outputs/`), and **never self-promotes** — mirroring the frozen experiment's language.

---

## 4. Fixtures prove the guards WORK (and are not biology)

`validation/tests/` (all `synthetic=True`, a toy sign-agreement world — **NOT** C. elegans):

- **Planted-signal fixture** (`test_fixtures_signal`) → the harness detects the planted signal:
  held Δ=+0.5, CI excludes 0, p=0.0 vs the matched flip-null → **GO**, review hook fires once.
- **No-signal fixture** → Δ≈0, CI includes 0 → **NO-GO** (a null is a valid outcome; no review).
- **Planted-leak fixture** (`leaky_make_targets` folds held rows into the train objective) →
  leakage guard **refuses** (`LeakageError`).
- **Manifest immutability / tamper / overlap / missing-matched-null / endpoint-on-train /
  capacity-confound** refusals (`test_manifest`).
- **Exactly-once** refusal + **observations-checksum binding** + **bootstrap CI** behaviour
  (`test_harness_guards`).

17 tests, all passing on `venv-eworm`.

---

## 5. Worked example — expressing WP-D candidate **C1** (baseline / inhibition visibility)

C1 (`MECHANISM_VALIDATION_BACKLOG.md`, top rank): *can the measured negative-ΔF/F (inhibitory)
subset be reproduced at all, and only with a non-zero operating point?* It maps cleanly:

| Harness slot | C1 content |
|---|---|
| `FixedObservations` | DANDI:001075 signed ΔF/F already on disk (`EXP-CELEGANS01/cache/f_sub-*.json`), keyed by stim source; sealed + checksummed. **[MEASURED]** |
| `ModelArm` baseline | zero-baseline LIF (Shiu assumption: inhibition onto a silent neuron has no effect) — `modules_on` without a tonic operating point. The **status-quo strong null.** |
| `ModelArm` model | non-zero-baseline graded model (`closedloop/connectome_ns.py`) — identical wiring + identical frozen receptor sign + identical global gain, **equal free-param count** (manifest enforces this — the only difference is the baseline). |
| `train_ids` / `held_ids` | the committed 145 / 29 identity split; disjointness enforced at seal. |
| `Endpoint` | per-held-source **negative-subset AP** for predicting `ΔF/F(A→r) < −0.10`, first-hop stratum; `chance_level` = measured negative prevalence (NOT 0.5); `direction="greater"`. |
| `NullSpec` (decisive, matched) | **`flip_matched`** — permute which inhibitory edges carry the receptor flip, same #flips per presyn (reuse `measured_constraint.MeasuredConstraint.edge_signs(mode="flip_matched", seed=k)`). |
| `make_targets` | build the train inhibitory-subset targets from **train sources only** (guard proves held ΔF/F never enters the fit). |
| `fit` | rank-based (CPU) now, or the frozen ABC-SMC later on `.20`/post-freeze GPUs — **never contend with the frozen `.22/.21` run.** |
| `DecisionRule` | GO ⇔ non-zero-baseline beats zero-baseline on negative-subset AP with held paired CI excluding 0 **and** beats the flip-matched null (p ≤ 0.05), first-hop. |
| Outcome | a GO → `requires_independent_review` → routed, not self-promoted. A NULL (the honest modal prior beyond first hop) is fully valid and recorded. |

C2 (graded-vs-LIF), C3 (gap-junctions isolated, two nulls: `ggap=0` + `degree_matched`
gap-shuffle), and C4 (Sale & Richardson path-predictor vs degree-null) map the same way — swap the
two arms and the matched null family; everything else (split, guard, exactly-once, CI, review) is
unchanged. **Ceiling for all:** calcium ≠ spikes/voltage, across-animal pooling ≠ same individual —
a positive is **L1/first-hop prediction, never reconstruction.**

---

## 6. Honest limits — what the harness still cannot catch automatically

The harness enforces *process* integrity (no train/held bleed, no model selection on held, a
matched decisive null, equal capacity, immutable provenance). It **cannot** adjudicate
**construct validity**: whether the fixed observations and the chosen endpoint actually measure the
mechanism claimed. The single biggest residual risk is a **confound shared by the model arm and
every declared null** — e.g. a nuisance correlate (distance/degree/hubness, or a calcium
observation-model artifact) that the author did not think to build a matched null against. A
clean, leakage-safe GO against the *nulls that were declared* is only as strong as the author's
imagination of what to control for; the harness guarantees the comparison was *run* honestly, not
that the *right* comparison was chosen. That judgement is exactly what the mandatory independent
adversarial review (which a GO triggers) exists to supply.
