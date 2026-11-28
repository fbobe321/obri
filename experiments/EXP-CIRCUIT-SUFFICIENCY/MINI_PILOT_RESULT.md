# EXP-CIRCUIT-SUFFICIENCY — MINI-PILOT result (2026-11-26)

**Status:** reduced mini-pilot (cfg=mini: T_score=3000, n_fit_steps=15, T_fit=250; 24 cells = f{0,20,60,100}% × {S0,S1,S4} × {matched,mismatched} × 12 circuits), ran across both .22 GPUs via fleet_runner (24/24 done, 0 failed, ~2 h). This is the pilot-first gate on whether the full 200–400 GPU-h sweep is worth it. **SYNTHETIC — not biological.**

## Gate verdicts
1. **GT-TEST oscillating fraction = 0.92** ✓ — H3 is NOT silence-dominated; the capacity-floor machinery (review fix) works and can be read over oscillating circuits.
2. **Matched A(f):** S0(priors) flat 0.432; S1(random) 0.432→0.428→0.433→0.500; S4(sensitivity) 0.432→0.443→0.465→0.500. Measurement helps **modestly** (A 0.43→0.50). **Smart(S4) > random(S1) by a SMALL margin** (+0.015 @f20, +0.032 @f60, 0 @f0/f100) — a weak but present selection advantage, single-seed, no CI.
3. **H5 (function vs parameter):** matched S1 param_err 0.31→0.00 (f20→f100) while A barely moves — **functional accuracy is far less sensitive to per-connection error than parameter accuracy** (consistent with Fournier/Marder 2025: synaptic perturbations tolerated). The core F2 dissociation is visible.

## Two BLOCKING problems (why the full sweep is NOT yet justified)
1. **Mismatched model fails the capacity floor.** Reduced-FHN A = 0.083 at ALL budgets incl. f=100 (0.000 over oscillating GT circuits). It cannot express CPG function at any measurement budget → **H3 ("does the advantage survive mismatch") is UNINTERPRETABLE** with this pair (the fix-#2 confound: "collapse" vs "inexpressible" are entangled). The mismatch model is **too severe** — it must be able to REACH the floor at f=100 (less-reduced; e.g. a reduced *conductance* model that keeps enough structure to oscillate, not FHN).
2. **Matched f=100 ceiling ≈ 0.50, not ≈ 1.** An exact reconstruction (all edges measured, matched family) should score A≈1; observed 0.50. Either the A-metric saturates or the f=100 path isn't using the measured values exactly. This **compresses the whole A(f) range to [0.43, 0.50]** and makes the absolute f* anchor (A_STAR_ABS=0.80) unreachable → the sufficiency curve can't be read until fixed.

## Compute (measured)
Mini matched cell ~15–20 min (backprop through the stiff 12k-step HH sim dominates); mismatched ~2 min. Full-pilot config (40 steps/T_fit=600/20 circuits) would be **~50 GPU-h** — far above the review's 10–20 h estimate. The full sweep (all archs/strategies/noise) would be multi-day; NOT justified until the two problems above are fixed.

## Verdict + next (routine iteration, not a promotion)
**DO NOT commit the full sweep.** The pilot did its gating job — it caught, for ~4 GPU-h, two issues that would have made a 200–400 GPU-h sweep uninterpretable. **Next: (a) fix the A-metric/f=100 calibration (matched-exact must score ≈1); (b) replace the mismatch model with a less-severe structurally-different one that reaches the capacity floor at f=100; (c) re-run the mini-pilot; only then weigh the full sweep.** No ORKB claim promoted (result is a methodological pilot outcome, inconclusive-for-H3, preserved). The one tentative signal (smart>random by a small margin under matched; function tolerant of per-connection error) is promising for the F2 hypothesis but NOT trustworthy until (a)+(b) are fixed.
