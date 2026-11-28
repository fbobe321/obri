# EXP-SHDBENCH01 B2 — Short-Term Plasticity (Tsodyks–Markram) vs a Capacity-Matched Control

**Date:** 2026-11-20 · **Status:** COMPLETE · **Verdict: B2 HURTS** (paired CI excludes 0 on the negative side)

> **Scope — engineering utility ONLY.** No biological-fidelity claim; in-silico ≠ biological.
> This is a **relative, paired** mechanism comparison at a **compute-limited operating point**
> (absolute SHD accuracy is capped ≈0.56 on this 4-core CPU — established, and not what we
> measure here). The measured biological TM time-constants (SynPhys / EXP-SYNSNN01) do **not**
> transfer to a trained unit; `(U, τ_rec, τ_fac)` here is a fixed *engineering* regime, not a
> measured biological value. Biological fidelity is deliberately kept **out** of this scorecard.

---

## 1. Question

Does adding **short-term plasticity** (deterministic Tsodyks–Markram `u·x` gating at the
presynaptic interface) **help, hurt, or do nothing** to a recurrent spiking network on SHD,
*relative to a capacity-matched control*, at this compute-limited operating point, **with input
augmentation held constant**?

STP is a *plausible help* on a temporal task: frequency-dependent filtering (depression attenuates
sustained high-rate input; facilitation emphasises bursts) could in principle sharpen the temporal
code SHD rewards. We test it honestly — a positive, negative, or neutral result is all valid.

## 2. Design (two arms, identical except the STP gate)

| | Arm **MECH** (B2 ON) | Arm **CTRL** (B0) |
|---|---|---|
| Mechanism | `ShortTermPlasticity` at the **recurrent** presyn seam (input seam = Identity) | `IdentityMechanism` (no gating) |
| TM regime | **mixed** `U=0.25, τ_rec=0.15 s, τ_fac=0.10 s` (selected on speaker-disjoint val; §3) | — |
| Trainable params | **108,544** | **108,544** (capacity-matched ✓) |
| Hidden | 128 (recurrent LIF) | 128 (recurrent LIF) |
| Augmentation | **light, ON** (jitter ±2, channel-drop 0.10) | **light, ON** (identical) |
| Surrogate scale | 5.0 | 5.0 |
| Binning | binary, T=100, dt=10 ms | binary, T=100, dt=10 ms |

- **Mechanism (deterministic TM).** Each presynaptic (recurrent) unit carries state `u`
  (utilization/facilitation, rest `U`) and `x` (available resources, rest `1`). Per 10 ms step:
  `u ← u·e^(−dt/τ_fac)`, `x ← 1−(1−x)·e^(−dt/τ_rec)`; at a spike, `u_fac = u + U(1−u)`,
  `effective_pre = pre · (u_fac·x)`, then `x ← x − u_fac·x`. This matches EXP-SYNSNN01's
  `tm_simulate` mean-field update, vectorized over units and streamed per step. **No RNG.**
- **Capacity-matched by construction:** the regime is a *fixed* hyperparameter → **zero trainable
  parameters** → `count_params(MECH) == count_params(CTRL) == 108,544` (verified).
- **Deterministic → exact pairing:** STP touches **no** global RNG (pure arithmetic), so train == eval
  and seed *k* gives an identical model init / data order / augmentation across arms; the **only**
  difference is the STP gate → the per-seed difference is **paired**, and CTRL reproduces the B0
  baseline bit-for-bit (§4 cross-check). (A unit test asserts the STP forward consumes no global RNG.)
- **Confound control enforced:** `augmentation_held_constant = true` — light aug ON in **both** arms,
  so B2's effect is its **marginal** contribution over an already-regularized baseline.
- **Seam:** recurrent seam only (`mechanism_rec`); the input seam is Identity. STP matters most at
  recurrent synapses; the input seam was not additionally tested (left for a future variant).

## 3. Regime selection — on the SPEAKER-DISJOINT validation ONLY (no test leakage)

Held-out train speakers {6, 8}; TEST never touched for selection / early-stop / regime choice.

| regime | `(U, τ_rec, τ_fac)` | speaker-disjoint val acc | epochs→best |
|---|---|---|---|
| depressing_fast | (0.5, 0.10 s, 0) | 0.4943 | 28 |
| facilitating | (0.15, 0.05 s, 0.20 s) | 0.4353 | 11 |
| **mixed** | **(0.25, 0.15 s, 0.10 s)** | **0.5227** (selected) | 27 |

The **mixed** regime maximises the speaker-disjoint val and was frozen before any test eval. Note
**every** regime underperforms the B0 control's own val (0.5615) — an early directional signal that
STP is not helping here; selection only picks the *least-bad* regime, as the protocol requires.

## 4. Headline result — paired MECH − CTRL, 5 paired seeds

| seed | MECH (B2) | CTRL (B0) | paired diff (MECH−CTRL) |
|---|---|---|---|
| 0 | 0.4532 | 0.5283 | −0.0751 |
| 1 | 0.4589 | 0.5711 | −0.1122 |
| 2 | 0.5049 | 0.6104 | −0.1056 |
| 3 | 0.4788 | 0.5539 | −0.0751 |
| 4 | 0.4532 | 0.5300 | −0.0769 |
| **mean** | **0.4698** | **0.5587** | **−0.0890** |

- **Paired delta = −0.0890.** All 5 paired seeds are **negative**.
- **Paired t-CI (95%): [−0.1117, −0.0662]** → **excludes 0**.
- **Paired bootstrap CI (95%): [−0.1034, −0.0754]** → **excludes 0**.
- Both CIs exclude 0 **on the negative side** → **B2 HURTS** relative to the capacity-matched
  control at this operating point, with augmentation held constant. (This negative is *larger* than
  B1's −0.0307.)

### Harness sanity cross-check (pairing is exact)
The CTRL arm reproduces the frozen MODIFY2 B0 baseline **bit-for-bit** per seed
(`[0.5283, 0.5711, 0.6104, 0.5539, 0.5300]`; raw values `0.52826855…, 0.57111307…, …`), confirming
the control *is* the established baseline and that the STP gate perturbs nothing outside its own
seam (no RNG drift). This is the determinism guarantee the deliverable required.

### Spike-rate side-effect (mechanistic read)
STP lowers the test spike rate (MECH ≈0.10–0.12 vs CTRL ≈0.15–0.26). The TM `u·x` factor
multiplicatively **attenuates** recurrent transmission (depression dominates at SHD's sustained
rates), starving the recurrent loop of drive — consistent with the accuracy loss. Fewer spikes =
fewer SynOps (logged), but at a real accuracy cost here.

## 5. Learning efficiency (paired, speaker-disjoint-val-monitored, seed 0)

| arm | epochs→best val | val acc |
|---|---|---|
| MECH (mixed) | **27** | 0.5227 |
| CTRL (B0) | **15** | 0.5615 |
| **Δ (MECH−CTRL)** | **+12 epochs** | −0.039 |

B2 also **hurts learning efficiency** here — it needs *more* epochs to reach a *lower* best val.
(n=1, selection-stage; directional.) So STP does not buy efficiency even where it might have.

## 6. Verdict

**B2 short-term plasticity HURTS, relative to the capacity-matched control, at this compute-limited
operating point, with augmentation held constant** (paired delta −0.0890, t-CI [−0.1117, −0.0662],
bootstrap CI [−0.1034, −0.0754]; both exclude 0; all 5 paired seeds negative; and +12
epochs-to-best-val).

**Engineering reading (not a biological claim):** a fixed TM gate multiplicatively attenuates
recurrent transmission (net depression at SHD's sustained firing rates), damping the recurrent
dynamics the baseline relies on and lowering spike drive — a net generalization *loss* at this
budget, cleanly isolated from augmentation and capacity. This is a **valid, preserved negative** — a
real finding, not a failure. It does **not** say short-term plasticity is useless in general (a
*learned* / per-unit TM regime, a weight-coupled resource pool, a facilitation-dominant regime at
lower firing rates, the input seam, longer training, or different capacity could differ); it says
that **as a fixed-regime marginal add-on over this already-regularized recurrent baseline at this
budget, it is net-negative**.

**Cross-mechanism note.** Two biological mechanisms (B1 probabilistic release −0.0307; B2 short-term
plasticity −0.0890) now both land **net-negative** as fixed-hyperparameter add-ons over a strong,
augmented, compute-capped recurrent SHD baseline. The consistent read: bolting a *fixed,
untrained* synaptic nonlinearity onto an already-regularized, under-trained network subtracts usable
signal rather than adding inductive bias. Whether a *learned* or *measured-and-adapted* mechanism
would differ is an open, separate question — and explicitly not claimed here.

## 7. Methodology guarantees (audit)

- TEST touched **only** for the final per-seed eval — never for selection, early-stopping, or regime
  choice (`select_regime` loads no data and sees no test tensors; enforced by unit test).
- Augmentation on TRAIN only; **held constant (ON) in both arms** (the confound control).
- Regime selected on the **speaker-disjoint** val; frozen; refit on **all** train; TEST once/seed.
- **Paired** seeds (same init/data/aug) → paired t **and** bootstrap CI (correct for n=5).
- **Capacity-matched** (identical 108,544 trainable params; zero mechanism params).
- **Deterministic** mechanism (no RNG) → CTRL reproduces the baseline bit-for-bit; train == eval.
- Bounds respected: **14 training runs** (≤16 cap), **29.3 min** total; each early-stopped/capped +
  checkpointed.
- No new dependencies; **data not committed** (`.research_data/` gitignored, md5-verified).

## 8. Artifacts

- Mechanism: `benchmark/mechanisms.py` → `ShortTermPlasticity` (contract-compliant; strict no-op when
  disabled; zero trainable params; documents the fixed TM regime + seam) and `STP_REGIMES`. B2 spec
  promoted to **IMPLEMENTED**.
- Runner: `benchmark/run_mechanism_b2.py`. Result: `benchmark/result_shdbench01_b2.json`.
- Paired-difference helper: `benchmark.metrics.paired_diff_ci` (t + bootstrap).
- Tests: `tests/test_shdbench01_b2.py` (strict no-op / burst-depression / burst-facilitation /
  deterministic train==eval / capacity-match / CTRL-bit-exact / no-global-RNG-perturbation /
  no-test-leakage) — all pass. Full suite green.
- Scaling: 10 records appended (`mechanisms=["B2_short_term_plasticity"]` vs `[]`, matched params);
  `docs/research/SHDBENCH01_SCALING_DASHBOARD.md` refreshed.
