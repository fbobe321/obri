# SHDBENCH01 — B4 Firing-Rate Homeostasis (per-unit adaptive threshold) — RESULTS

**Owner-authorized (adaptive-mechanism campaign). ENGINEERING-UTILITY ONLY; no biological-fidelity claim; in-silico ≠ biological.**
Code: `benchmark/mechanisms.py::Homeostasis` + `benchmark/snn_model.py` (homeostasis seam) · `benchmark/run_mechanism_b4.py` · Result: `benchmark/result_shdbench01_b4.json` · Tests: `tests/test_shdbench01_b4.py`.

> ## 🚩 FLAG — FIRST mechanism in the series to HELP accuracy (CI excludes 0, positive)
> **⚠ READ WITH B4-CONFIRM + external review (this n=5 headline was later SCOPED):** the +0.0883 is a **fixed-compute-budget** effect. B4-CONFIRM found it robust at n=10 (+0.0705, p=0.005) but **NOT a demonstrated asymptote gain** (to-convergence Δ+0.042, CI includes 0, though underpowered at n=8). The **efficiency** win is the most durable claim. See `SHDBENCH01_B4CONFIRM_RESULTS.md` + `SHDBENCH01_CONSOLIDATED_B0_B4.md`. The n=5 numbers below stand as reported; the *interpretation* is "helps under a fixed budget + is more efficient," not "higher ceiling."
>
> Paired **MECH − CTRL = +0.0883** (TEST, n=5), **t-CI [+0.024, +0.152]**, **bootstrap-CI [+0.045, +0.125]** — **both exclude 0 and are positive**. **All 5/5 paired seeds improve.** And it does so while **LOWERING** the firing rate (0.184 vs 0.204) → **fewer** SynOps (−9.8%): B4 is accuracy-POSITIVE *and* inference-cost-POSITIVE at this operating point — the opposite trade-off from B3.

## Question
B4 is the **second adaptive** mechanism — after B3 (Hebbian fast-weights, accuracy-NEUTRAL / cost-NEGATIVE) and categorically different from the FIXED presynaptic filters B1 (−0.031) and B2 (−0.089), both trustworthy paired NEGATIVES. Does a **postsynaptic per-unit firing-rate homeostat** (multiplicative adaptive threshold toward a fixed target rate) improve engineering utility vs a capacity-matched control, at the compute-limited operating point, augmentation held constant?

## Mechanism (config-blind multiplicative homeostasis; EXP-SYNSNN05 form)
Each hidden unit carries a multiplicative threshold gain `θ_i` (rest 1) and an online EMA firing-rate estimate `r_est_i` (rest r*). Per step, after the post spike (DETACHED): `r_est ← decay·r_est + (1−decay)·spk` (decay = exp(−1/τ)); `θ ← θ·(1 + β·(r_est − r*))`, clipped. Effective threshold `thresh_eff = base·θ` enters **both** the soft-reset term and `spike_fn(mem − thresh_eff)`. A unit above r* raises its threshold (down-regulates); below r* lowers it (up-regulates) → pushes every unit toward the single fixed target r*. **Postsynaptic threshold seam** (NOT a presyn gate, NOT a weight-matrix current). **BPTT-safe:** θ, r_est built only from detached spikes → θ never differentiated, single BPTT pathway, co-adaptation through the forward spikes only. **Deterministic** (pure arithmetic, no RNG) → paired seeds bit-for-bit. **Zero trainable params; O(n) per step** (a per-unit vector — no n² `bmm`, unlike B3) → capacity-matched by construction, no uncounted dense op. Strict no-op when disabled → B0/B1/B2/B3 bit-exact (full suite stays green).

## Protocol (identical rigor to B1/B2/B3)
Paired MECH-vs-CTRL, **augmentation held CONSTANT (ON) both arms**, **speaker-disjoint val** regime-selection only, **5 paired seeds**, paired t + bootstrap CI. Regimes swept on the speaker-disjoint val: `near_weak` (r*=0.18, β=0.02), `near_mod` (r*=0.18, β=0.10), `low_weak` (r*=0.10, β=0.02), `low_mod` (r*=0.10, β=0.10), all τ=20 steps. Frozen refit on all train (fixed 15-epoch budget, no val monitor, both arms); TEST once/arm/seed.

## Result — HELPS (positive, CI excludes 0)
| | per-seed TEST | mean | paired Δ (MECH−CTRL) |
|---|---|---|---|
| **MECH** (B4, `near_mod` selected) | 0.6617 / 0.7001 / 0.6184 / 0.6555 / 0.5994 | **0.6470** | — |
| **CTRL** (capacity-matched B0) | 0.5283 / 0.5711 / 0.6104 / 0.5539 / 0.5300 | 0.5587 | — |
| **paired difference** | +0.1334 / +0.1290 / +0.0080 / +0.1016 / +0.0693 | **+0.0883** | **t-CI [+0.024, +0.152]; bootstrap [+0.045, +0.125] — both EXCLUDE 0, positive** |

**Verdict: ACCURACY-POSITIVE and INFERENCE-COST-POSITIVE.** Every one of the 5 paired seeds improves (nonparametric 5/5; the smallest, seed 2, is only +0.008 — the one near-tie). **CTRL reproduces the committed MODIFY2/B0 baseline bit-for-bit to full float precision** — accuracy AND spike rate, verified per-seed against the committed B3 CTRL runs (the homeostat touches no global RNG; the `cross_check_ctrl_vs_modify2` field compares against 4-dp-rounded constants, so read it as the full-precision check, which passes). Capacity-matched: both arms **108,544** trainable params.

### Efficiency (the axis B4 directly moves)
| | test spike rate | hidden SynOps / sample |
|---|---|---|
| **MECH (B4)** | 0.184 (per-seed 0.172–0.202) | 301,571 |
| **CTRL (B0)** | 0.204 | 334,472 |
The `near_mod` target (r*=0.18, just below the ~0.20 baseline) **down-regulates** firing → **−9.8% SynOps** with **+0.088 accuracy**. Unlike B3 (same accuracy at ~2–3× the SynOp cost + an uncounted 128×128 `bmm`/step), B4's regulator is O(n) and *reduces* firing: strictly better on accuracy-per-SynOp here. **Learning-efficiency** (selection stage, seed 0, n=1, directional): MECH reaches best val in **12** epochs vs CTRL **15** (−3) → consistent with a training-stabilization / faster-convergence reading.

## The FIXED-vs-ADAPTIVE signal (the point of the series)
- **FIXED mechanisms (B1, B2): both HURT** (−0.031, −0.089), all seeds negative.
- **Adaptive #1 (B3, fast-weights): NEUTRAL on accuracy, NEGATIVE on cost.**
- **Adaptive #2 (B4, homeostasis): POSITIVE on accuracy AND on cost.**
The owner's central contrast (fixed filters vs adaptive regulation) now has its first clear positive. B4 and B3 differ sharply: B3 adds an excitatory associative *drive* (more firing, extra capacity, no accuracy gain); B4 imposes a *regulatory set-point* (less firing, zero extra representational capacity, accuracy gain). The homeostatic **set-point / stabilization**, not added capacity, is the plausible mechanism.

## ⚠ Caveats (first-order; must accompany the flag into external review)
1. **Speaker-disjoint val DISAGREES with TEST at seed 0.** On the 2-speaker val (seed 0, the selection stage), CTRL scored **0.5615** — *higher* than every B4 regime (`near_mod` 0.5316, `near_weak` 0.5259, `low_mod` 0.5162, `low_weak` 0.5081). Yet on TEST, B4 wins by +0.088, and at seed 0 by +0.134. The protocol is clean (val chose *among B4 regimes only*; TEST was used once for the paired comparison; CTRL bit-exact), but the small, single-seed, high-variance 2-speaker val is **not** a reliable predictor of the test-time effect here. The headline rests on the paired TEST comparison, not on val.
2. **Fixed 15-epoch compute-limited budget.** B4 reaches best val faster (12 vs 15 epochs); part of the gain may be *faster convergence / training stabilization within the fixed budget* rather than a higher asymptote. A longer-budget / to-convergence check (both arms) is the first follow-up and could shrink the gap. The result is explicitly RELATIVE **at this operating point**.
3. **Single selected regime, fixed (r*, β, τ).** Only the near-baseline / moderate-β regime was carried to TEST; the lower-target regimes were weaker on val. A learned/meta-learned homeostatic rule and a sweep of τ are untested.
4. **n = 5.** Min detectable paired effect ≈ ±0.025; the observed +0.088 is well clear of it and 5/5 seeds agree, but a confirmatory ≥10-seed replication is warranted before the positive is treated as settled (cheap — B4 is O(n), ~27 min for the full 15-run protocol).

## Honest scope
Engineering-utility ONLY; in-silico ≠ biological. RELATIVE at a **compute-limited operating point** (~0.56 absolute CTRL, 4-core CPU) — valid for the **tested conditions** (this capacity / 15-epoch budget / seam / regime set), NOT a universal statement about homeostasis in SNNs. No memory/identity/biological-fidelity claim; the SYNSNN05 / Turrigiano / Zenke-Gerstner references fix the *form* of the control law only, not its biological values.

## Reproduce
```
.venv/bin/python -m benchmark.run_mechanism_b4 --seeds 0 1 2 3 4
.venv/bin/python -m pytest tests/test_shdbench01_b4.py -q
```
Data read from gitignored `.research_data/shd/`; never committed.
