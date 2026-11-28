# ADR: Modular Simulator Architecture (EXP-WORM / OBRI WP-B)

**Status:** Accepted (interface + reproducibility established; no biological-validity claim).
**Date:** 2026-11-24. **Scope:** P0, CPU-only. **Governing PRD:** `docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md` (B0–B7 model hierarchy; "a module must not silently change other mechanisms, capacity, dataset, or eval rules").
**Code:** `experiments/EXP-WORM/modular/`. **Gate:** existing baseline behavior reproducible — PASS (bit-identical).

---

## Context

OBRI already has a **validated, working digital-worm** closed loop in
`experiments/EXP-WORM/closedloop/`:

- `connectome_ns.py` — `ConnectomeNS`: a stateful, graded-potential (non-spiking) single-compartment membrane model on the **measured** Cook-2019 connectome. Conductance-based exponential-Euler step; chemical synapses split by presynaptic sign (GABA→inhibitory), symmetric gap junctions, leak. Seeded, deterministic, checkpointable.
- `body.py` — `WormBody`: minimal planar neuromechanical body (elastic rod + anisotropic drag).
- `bridge.py` — `NMJBridge` (motor read-out via measured NMJ map) and `ProprioceptiveBridge` (curvature → sensory current).
- `run_closed_loop.py` — composes the above into the minimal closed loop.

The GPU forward model (`gpu/worm_infer.py`, `gpu/measured_constraint.py`) and the **frozen receptor-sign experiment** (`gpu/worm_addprop_run.py`, `gpu/outputs/addprop/`) are **read-only** here and were **not run or modified**.

WP-B needs each biological mechanism (gap junctions, receptor sign/kinetics, graded dynamics, functional synaptic physiology, extrasynaptic, adaptive state, body) to be **independently enable/disable-able and testable** — **without rewriting the validated foundation**, and such that **disabling all new modules reproduces the existing baseline bit-identically**.

## Decision

Add a **thin wrapper**, not a rewrite. New package `experiments/EXP-WORM/modular/` **composes** `ConnectomeNS` (reusing its connectome loading, sign split, matrices, params, seeded init verbatim) and replaces **only** the per-step current/conductance assembly with an explicit, additive sum over toggleable modules.

### Core idea: additive conductance/current decomposition

The baseline step (`ConnectomeNS._exp_step`) assembles a total conductance `g` and total input current `I`, then integrates one exponential-Euler step:

```
Veff = I / (g + 1e-9);   V_next = Veff + (V - Veff) * exp(-(g/C) * dt)
```

Every mechanism is a `SignalingModule` that **additively** contributes `(g_k, I_k)`. The integrator is mechanism-agnostic. The accumulation order is fixed by a registry: **leak → chemical → gap → [new modules] → +Iext**, chosen so that the baseline sum reproduces `_exp_step`'s expression **term-for-term, in the same floating-point order** ⇒ bit-identical.

### Contracts (`contracts.py`)

- **`NeuronStateContract`** (Protocol): `V (B,N)`, `N`, `B`, `names`, `name_index`, `activations()`, `index()`. `ConnectomeNS` already satisfies it; `ModularNS` satisfies it by delegation, so either drops into the body bridges unchanged (neural↔body I/O compatibility).
- **`Contribution(g, I)`**: a module's additive conductance/current (each `(B,N)`, a scalar, or `None` = 0), in the sign convention `C dV/dt = I − g·V`.
- **`StepContext`**: read-only per-step view (`core`, `V`, `Iext`, `dt`, `t`, `step_count`) with a shared `activation()` helper so modules cannot drift from the baseline's `sigmoid((V−Vth)/kw)`.
- **`SignalingModule`** (ABC): `name`, `kind`, `enabled`, `baseline_core`; `conductance_current(ctx)`, `post_step(ctx, V_next)`, `reset(core)`, `state_dict()/load_state()`. A **disabled module is never queried**, so disabling it cannot touch any other mechanism.
- **`ModuleConfig`**: the explicit enable/disable control surface. `baseline()` = the only config that must reproduce `ConnectomeNS` (leak+chemical+gap ON, all new OFF). `anatomical_only()` drops gap (B0 vs B1). `with_(**flags)` supports factorial / nested-ablation sweeps.
- **I/O ports**: `MotorReadoutPort` / `SensoryInputPort` protocols + `IOCompatibilityReport`.

### Modules (`modules.py`)

CORE (baseline, must match `_exp_step`): `LeakModule` (`Gl`, `Gl·El`), `ChemicalSynapseModule` (`gsyn·(exc+inh)`, `gsyn·(exc·Eexc+inh·Einh)`; presynaptic **sign** carried here via the pre-split `Wc_exc/Wc_inh`), `GapJunctionModule` (`ggap·deg_g`, `ggap·(V@Wg)`).

NEW (default **OFF**, demonstrate the interface; **[INFERRED] priors, not fit, no biological claim**):
- `ExtrasynapticModule` (F2) — pooled volume-transmission conductance (stateless).
- `AdaptiveStateModule` (F5) — spike-frequency-adaptation-style **stateful** integrator `w` (serialized).

**`receptor_kinetics` is a reserved extension point that is deliberately NOT implemented** and **raises loudly if enabled**: receptor *time-course* belongs to the **frozen** GPU receptor-sign experiment and must not be duplicated here. Receptor *sign* is already handled by the chemical module. Fail-loud, never silent-no-op.

### Wrapper (`modular_ns.py`)

`ModularNS` owns a `ConnectomeNS` (composition), builds the module list from `ModuleConfig`, and implements `step(dt, Iext, method="exp")` as the additive accumulation + the baseline integrator. All neuron-state attributes delegate to the core.

### Serialization (`bio_state.py`)

`BioState` (schema `obri.exp-worm.modular.biostate/1`) = `{config, core(V,t,step,seed,params,names), modules{name: state}}`, saved via `torch.save`. `restore()` is strict by default (schema + connectome-name-order + config must match) and reloads stateful module internals (e.g. adaptive `w`) so a run resumes **bit-identically**. Body state remains `body.state_dict()`, composed separately by the loop.

## Alternatives rejected

1. **Rewrite the NS as a module graph from scratch** — violates "do not rewrite the validated foundation"; risks silently changing baseline behavior. Rejected.
2. **Subclass `ConnectomeNS` and override `_exp_step`** — more coupled, harder to reason about accumulation order for bit-identity, and mixes core-data concerns with module orchestration. Composition chosen instead.
3. **Make gap/chemical "optional extras"** so baseline = leak-only — contradicts the gate (baseline = the *existing* mechanism set). Instead, baseline = leak+chemical+gap; these are toggleable for ablation (B0/B1) but ON in `baseline()`.
4. **Register receptor-kinetics as a silent no-op when disabled-but-unimplemented** — dishonest. Chose a loud `NotImplementedError` on enable.

## Consequences / honesty

- Establishes the **interface + reproducibility only**. No module is claimed to "work biologically." New-module parameters are nominal `[INFERRED]` priors, not fit.
- Bit-identity depends on the fixed accumulation order and the shared `activation()` helper; any future module inserted **before** gap, or any change to core arithmetic, would break the gate and must be caught by `test_baseline_repro`.
- Only `method="exp"` is supported by `ModularNS` (the baseline default and the stable conductance form); explicit euler/heun are not re-exposed through the modular path.

## Verification (CPU, `venv-eworm`, torch 2.15.0+cpu)

Run: `experiments/EXP-WORM/external/venv-eworm/bin/python experiments/EXP-WORM/modular/run_tests.py`
(The sole torch interpreter here has no pytest and no pip; `run_tests.py` is a zero-dependency runner. The test files are ordinary pytest tests and also run under a real pytest where torch is available.)

**Result: 19 passed / 0 failed.** Key gates:
- `test_baseline_bit_identical_to_connectome_ns` — 200 steps, time-varying Iext, `torch.equal` every step, max per-step |ΔV| = 0.0.
- `test_baseline_bit_identical_batched` — B=4, 120 steps, bit-identical.
- `test_closed_loop_behaviour_bit_identical_modules_off` — full NMJ→body→proprioception loop; COM trajectory bit-identical ⇒ **baseline BEHAVIOR reproduced**.
- `test_module_sum_equals_closed_form_gtot_I0` — additive module sum equals the baseline's closed-form `gtot/I0` exactly.
- `test_anatomical_only_differs_from_baseline`, `test_disabling_core_module_changes_trajectory`, `test_new_modules_off_equals_baseline_and_on_changes` — toggles are real (gap off, chemical off, new-on all change the trajectory; new-off matches baseline).
- `test_biostate_roundtrip_*` — baseline and adaptive-state resume bit-identically; strict config mismatch rejected.

**Baseline did not unexpectedly change anywhere.** Modules-off is bit-identical at the membrane level (ΔV = 0 across 200 steps and B=4) and at the behavioral level (closed-loop COM identical).

---

## Addendum (ON-4, 2026-11-24): species-bound, FAIL-CLOSED `SignPolicy`

**Status:** Accepted (modular-layer hardening; interface + enforcement only, no biological-validity claim). **Scope:** P1, CPU-only. **Code:** `experiments/EXP-WORM/modular/sign_policy.py` (+ `contracts.py`, `modular_ns.py`, `tests/test_sign_policy.py`). **Trigger:** WP-E `docs/ri/CROSS_SPECIES_COMPATIBILITY_MATRIX.md` §2.1 / §4.4.

### Context
WP-E found that the worm baseline resolves synaptic sign by **presynaptic NT identity** — the core splits a per-presynaptic-neuron `sign` vector into `Wc_exc`/`Wc_inh` ("GABA→inhibitory, else excitatory"). That is **structurally the fly B0-SHIU assumption** (predicted presynaptic-NT fixed sign). The worm-correct policy is **receptor-grounded** (the POSTsynaptic receptor sets the sign; CeNGEN→Fenyves), which in the live code covers only ~32.3% of edges, with the rest falling back to the presynaptic default — so **the fly-shaped default is the effective default**. WP-E's single highest-value recommendation: make `SignPolicy` a required, species-bound, **fail-closed** interface, and demote the presynaptic-NT rule to an explicitly-labelled, loudly-logged `FlyStyleNTFallback`.

### Decision (modular layer only; FUTURE configs)
- **`SignPolicy` ABC** — no base `resolve`, no cross-species default. Each variant declares `species`, `name`, `provenance`.
  - **`ReceptorGroundedSign`** (`species="worm"`, `[INFERRED-from-measured-expression]`) — postsynaptic receptor-determined, **partial coverage**; uncovered edges left UNRESOLVED (`S=0`). Real path = `from_edges(covered_mask, sign_matrix)`; this no-data pass uses `from_demo_coverage(core, 0.323)`, a deterministic **structural placeholder** (postsynaptic-indexed sign), explicitly not a measured receptor table.
  - **`FlyStyleNTFallback`** (`species="fly"`, tag `[cross-species-assumption]`) — the presynaptic-NT rule, demoted to an **explicit fallback**; reproduces the core's existing split **bit-identically** (it *is* the presynaptic default) and emits a WARNING whenever used on the worm.
- **`resolve_sign_fail_closed(core, policy, uncovered_fallback=None)`** — the enforcement core: (1) `policy is None` → `UnspecifiedSignPolicyError`; (2) full coverage → return; (3) partial + no fallback → `PartialSignCoverageError` (**never silent**); (4) partial + **explicit** fallback → fill uncovered edges, log a WARNING, append the `[cross-species-assumption]` provenance tag, set `fallback_used=True`.
- **Hardened config binding** — `ModuleConfig.worm_model(sign_policy, …)` and `ModuleConfig.require_sign_policy()` **require** an explicit policy (raise otherwise); `WormSignConfig(policy=…)` makes the policy a required field. `ModularNS(…, sign_policy=…)` honours a binding and re-splits `Wc_exc`/`Wc_inh` from the resolved per-edge sign.
- **Baseline preserved:** `sign_policy is None` (the frozen-reproduction `baseline()`) leaves the core's split **untouched** → bit-identical. This `None` path is the acknowledged connectome-only control, **not** a silent inheritance; future worm model configs go through `worm_model(...)` and cannot silently inherit the fly-style default.

### What was NOT touched
The **frozen receptor-sign experiment** (`gpu/worm_infer.py`, `gpu/measured_constraint.py`, `gpu/worm_addprop_run.py`, `gpu/outputs/addprop/`, .22/.21 GPUs) is read-only and unchanged. Its B baseline **deliberately** uses the presynaptic-default sign as its connectome-only control; that is correct and must stay. This hardening is purely the `modular/` package for FUTURE configs and changes no running experiment.

### Verification
`run_tests.py`: **29 passed / 0 failed** (19 prior WP-B tests unchanged + 10 new `test_sign_policy`). New gates: unspecified policy raises; partial coverage (≈32.3%) without fallback raises; explicit fallback is logged + `[cross-species-assumption]`-tagged; `FlyStyleNTFallback` re-split is bit-identical to the core (and a fly-bound `ModularNS` steps bit-identically to baseline over 120 steps); `ReceptorGroundedSign` genuinely changes the inhibitory-edge set and the trajectory. The WP-B **baseline reproduction gate is intact** (modules-off bit-identical, ΔV=0).
