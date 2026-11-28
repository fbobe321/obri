# EXP-SHDBENCH01 B1 — Probabilistic Synaptic Release vs a Capacity-Matched Control

**Date:** 2026-11-20 · **Status:** COMPLETE · **Verdict: B1 HURTS** (paired CI excludes 0 on the negative side)

> **Scope — engineering utility ONLY.** No biological-fidelity claim; in-silico ≠ biological.
> This is a **relative, paired** mechanism comparison at a **compute-limited operating point**
> (absolute SHD accuracy is capped ≈0.56 on this 4-core CPU — established, and not what we
> measure here). The measured biological release statistics (SynPhys / EXP-SYNSNN01) do **not**
> transfer to a trained unit; `Pr` here is a fixed *engineering* hyperparameter, not a measured
> biological value. Biological fidelity is deliberately kept **out** of this scorecard.

---

## 1. Question

Does adding **probabilistic synaptic release** (Bernoulli release gating at the presynaptic
interface) **help, hurt, or do nothing** to a recurrent spiking network on SHD, *relative to a
capacity-matched control*, at this compute-limited operating point, **with input augmentation held
constant**?

The confound this design controls for: B1 stochastic release is itself a noise/regularizer. The
frozen baseline **already** uses light augmentation (another regularizer). So the only honest
question is B1's **marginal** contribution *over an already-augmented baseline* — not augmentation
it happens to re-introduce.

## 2. Design (two arms, identical except the release gate)

| | Arm **MECH** (B1 ON) | Arm **CTRL** (B0) |
|---|---|---|
| Mechanism | `ProbabilisticRelease` at the **recurrent** presyn seam (input seam = Identity) | `IdentityMechanism` (no gating) |
| Release prob `Pr` | **0.7** (selected on speaker-disjoint val; see §3) | — |
| Trainable params | **108,544** | **108,544** (capacity-matched ✓) |
| Hidden | 128 (recurrent LIF) | 128 (recurrent LIF) |
| Augmentation | **light, ON** (jitter ±2, channel-drop 0.10) | **light, ON** (identical) |
| Surrogate scale | 5.0 | 5.0 |
| Binning | binary, T=100 | binary, T=100 |

- **Capacity-matched by construction:** `Pr` is a fixed hyperparameter → **zero trainable
  parameters** added → `count_params(MECH) == count_params(CTRL) == 108,544` (verified).
- **Confound control enforced:** `augmentation_held_constant = true` — light aug ON in **both**
  arms.
- **Inference convention (both reported):** training is always Bernoulli. At TEST the **headline**
  uses the standard dropout-style **expected release** (scale presyn by `Pr`, deterministic); a
  **stochastic-eval** number (Bernoulli kept at test) is reported as secondary.
- **Pairing:** seed *k* → identical model init, data order, and augmentation across arms; the
  **only** difference is the release gate → the per-seed difference is **paired**.

## 3. `Pr` selection — on the SPEAKER-DISJOINT validation ONLY (no test leakage)

Held-out train speakers {6, 8} (1,236 trials); TEST never touched for selection/early-stop/`Pr`.

| `Pr` | speaker-disjoint val acc | epochs→best |
|---|---|---|
| 0.5 | 0.4442 | 15 |
| **0.7** | **0.5307** (selected) | 25 |
| 0.9 | 0.4709 | 11 |

`Pr = 0.7` maximizes the speaker-disjoint val and was frozen before any test eval.

## 4. Headline result — paired MECH − CTRL (expected-eval), 5 paired seeds

| seed | MECH (B1) | CTRL (B0) | paired diff (MECH−CTRL) |
|---|---|---|---|
| 0 | 0.5093 | 0.5283 | −0.0190 |
| 1 | 0.5203 | 0.5711 | −0.0508 |
| 2 | 0.5605 | 0.6104 | −0.0499 |
| 3 | 0.5283 | 0.5539 | −0.0256 |
| 4 | 0.5221 | 0.5300 | −0.0080 |
| **mean** | **0.5281** | **0.5587** | **−0.0307** |

- **Paired delta = −0.0307.** Every one of the 5 paired seeds is **negative**.
- **Paired t-CI (95%): [−0.0543, −0.0070]** → **excludes 0**.
- **Paired bootstrap CI (95%): [−0.0454, −0.0159]** → **excludes 0**.
- Both CIs exclude 0 **on the negative side** → **B1 HURTS** relative to the capacity-matched
  control at this operating point, with augmentation held constant.

**Secondary (stochastic-eval):** MECH mean 0.5165; paired delta vs CTRL = **−0.0422**, t-CI
[−0.0651, −0.0194] → also excludes 0 (worse than expected-eval, as expected — sampled release
adds test-time variance).

### Harness sanity cross-check
The CTRL arm reproduces the frozen MODIFY2 B0 baseline **bit-for-bit** per seed
(`[0.5283, 0.5711, 0.6104, 0.5539, 0.5300]`), confirming the control is the established baseline
and the pairing is exact (the B0 forward pass is unchanged by the mechanism seam).

## 5. Learning efficiency (paired, speaker-disjoint-val-monitored, seed 0)

| arm | epochs→best val | val acc |
|---|---|---|
| MECH (Pr=0.7) | **25** | 0.5307 |
| CTRL (B0) | **15** | 0.5615 |
| **Δ (MECH−CTRL)** | **+10 epochs** | −0.031 |

B1 also **hurts learning efficiency** here — it needs *more* epochs to reach a *lower* best val.
(n=1, selection-stage; directional.) So B1 does not buy efficiency even where it might have.

## 6. Verdict

**B1 probabilistic synaptic release HURTS, relative to the capacity-matched control, at this
compute-limited operating point, with augmentation held constant** (paired delta −0.0307, t-CI
[−0.0543, −0.0070], bootstrap CI [−0.0454, −0.0159]; both exclude 0; all 5 paired seeds negative;
and +10 epochs-to-best-val).

**Engineering reading (not a biological claim):** stacking an *additional* stochastic regularizer
(release gating) on top of a model that is already (a) light-augmented and (b) under-trained /
compute-capped adds variance and slows convergence without a generalization payoff. This is a
**valid, preserved negative** — a real finding, not a failure. It does **not** say probabilistic
release is useless in general (different capacity, longer training, no augmentation, or the input
seam could differ); it says that **as a marginal add-on over this already-regularized baseline at
this budget, it is net-negative**, and it is cleanly isolated from augmentation and capacity.

## 7. Methodology guarantees (audit)

- TEST touched **only** for the final per-seed eval — never for selection, early-stopping, or `Pr`
  choice (`select_release_prob` loads no data and sees no test tensors; enforced by unit test).
- Augmentation on TRAIN only; **held constant (ON) in both arms** (the confound control).
- `Pr` selected on the **speaker-disjoint** val; frozen; refit on **all** train; TEST once/seed.
- **Paired** seeds (same init/data/aug) → paired t **and** bootstrap CI (correct for n=5).
- **Capacity-matched** (identical 108,544 trainable params; zero mechanism params).
- Bounds respected: **14 training runs** (≤16 cap), 22.8 min total; each early-stopped/capped +
  checkpointed. **hidden=256 was skipped** to stay within the run cap (13–14 runs consumed by the
  primary hidden=128 comparison); the mechanism-vs-control-vs-size dashboard watch is seeded at one
  size for now.
- No new dependencies; **data not committed** (`.research_data/` gitignored, md5-verified).

## 8. Artifacts

- Mechanism: `benchmark/mechanisms.py` → `ProbabilisticRelease` (contract-compliant; strict no-op
  when disabled; `Pr=1` pass-through, `Pr=0` all-gated; documents the inference convention).
- Runner: `benchmark/run_mechanism.py`. Result: `benchmark/result_shdbench01_b1.json`.
- Paired-difference helper: `benchmark.metrics.paired_diff_ci` (t + bootstrap).
- Tests: `tests/test_shdbench01_b1.py` (no-op/pass-through/gating/capacity-match/paired-helper/
  no-test-leakage) — all pass.
- Scaling: 10 records appended (`mechanisms=["B1_probabilistic_release"]` vs `[]`, matched params);
  `docs/research/SHDBENCH01_SCALING_DASHBOARD.md` refreshed (mechanism-vs-control pair now logged).
