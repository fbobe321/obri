> **SUPERSEDED (2026-11-27)** by `BENCHMARK_VALIDATION_2026-11-27.md`. The "state-leakage
> bug" and "clean mismatch fails capacity" conclusions in sections below (esp. the two "FINAL
> diagnosis" blocks) were **artifacts of an interrupted 22/24-cell run with too-short scoring**
> (gt_test_osc≈0). A clean, deterministic, 3-seed benchmark shows NO leak (est_in bit-identical)
> and the mismatch model REACHES the floor (A_oscGT 0.64–0.74 ≥ 0.50). Kept for history only.

# EXP-CIRCUIT-SUFFICIENCY — v2 MINI-PILOT result (2026-11-27)

**SYNTHETIC — not biological.** v2 ran after BUG-1 (NaN-corruption calibration) was fixed and the mismatch model was swapped FHN→reduced-conductance CPG. 22/24 cells (2 lost when I stopped a runaway agent that was spawning extra runners). **This result CORRECTS my earlier verdict (backlog b5bf058), which was based on partial data.**

## Matched arm — WORKS, interpretable
BUG-1 fixed: matched f=100 (all edges, exact) → **A=1.000** (was the broken 0.50). The sufficiency curve:
| strat | f0 | f20 | f60 | f100 |
|---|---|---|---|---|
| S0 priors | 0.88 | 0.88 | 0.88 | 0.88 |
| S1 random | 0.88 | 0.886 | 0.889 | 1.000 |
| S4 sensitivity | 0.88 | 0.906 | 0.928 | 1.000 |
- **Priors-only already give A≈0.88**; full measurement reaches 1.0 → in this synthetic CPG **function is largely robust to per-connection synaptic weight** (only ~0.12 of accuracy requires measuring connections) — the Prinz/Marder/Fournier phenomenon.
- **Smart selection beats random: S4−S1 = +0.02 (f20), +0.038 (f60), 0 (f0/f100)** — a small, consistent advantage at intermediate budgets (single-seed, no CI).
- **Caveat (binding):** the matched model is the acknowledged **inverse-crime UPPER BOUND** (intrinsics/connectivity/sign known) — it does NOT establish robustness to model error. The matched curve alone cannot answer the sufficiency question for real reconstruction.

## Mismatched arm — the reduced-conductance fit is UNSTABLE (the real blocker)
The mismatch model is **capacity-ADEQUATE** (it CAN reach the floor: mismatched S4 f=100 A_osc=0.73 ≥ 0.50) — so my earlier "mismatch fails capacity / too severe" conclusion was WRONG. The real problem is that **its Mode-FIT reconstruction is NON-DETERMINISTIC**: identical inputs give wildly different accuracy —
- mismatched **S0 f=0 = 0.08 vs S4 f=0 = 0.66** — both are priors-only, ZERO measurement → must be identical if deterministic;
- mismatched **S1 f=100 = 0.00 vs S4 f=100 = 0.73** — both measure ALL edges → must be identical.
So the mismatched A values are a **convergence lottery, not a measurement/strategy effect** → **H3 ("does the smart-selection advantage survive model mismatch?") is UNINTERPRETABLE** until the mismatched fit is made stable/deterministic (fixed seeding + initialization + convergence).

## Verdict (corrected)
- **DO NOT run the full 200–400 GPU-h sweep yet** — H3 is still uninterpretable, but now for a FIXABLE reason (unstable mismatched fit), not a fundamental one.
- **Matched-arm signal is real + promising** (function robust to synaptic weights; smart>random by a small margin) but is an inverse-crime upper bound — NOT promotable as a sufficiency claim.
- **Pilot-first discipline cost ~12 GPU-h** to establish: BUG-1 fixed, matched curve interpretable, mismatched fit the remaining blocker. No ORKB promotion (methodological; inconclusive-for-H3).

## Next (owner decision — flagship direction)
1. **Stabilize the mismatched fit** (deterministic seed, better init, more steps / multi-restart) so S1≡S4 at f=0 and f=100 → then H3 becomes testable, THEN decide on the sweep. (Recommended — cheap, unblocks the headline.)
2. Or **switch the test circuit to ARCH-RNN**, where a reduced linear model reaches capacity more stably.
3. Or **accept the matched-only sufficiency signal** (bounded, caveated) and pivot off F2.

## Refined diagnosis (supervisor, 2026-11-27)
Not simple RNG non-determinism — the forward sims use FIXED generators (reduced: seed+31; matched: seed+12345), and the MATCHED path is correct (S0=S1=S4 at f=0, all 0.88). The anomaly is specific to the MISMATCHED path: S4 f=0 = 0.66 but S0/S1 f=0 = 0.08, and S4 is consistently ~0.67 across ALL budgets. Since f=0 reveals ZERO edges, S4 cannot be benefiting from measurement — so S4's sensitivity-selection step (which finite-differences the prior circuit *before* reconstruction) is leaving STATE or a hidden dependency that the mismatched Mode-FIT consumes. This is a selection→reconstruction STATE-LEAKAGE bug in the mismatched path (the matched path is clean), and it is subtle — it would take careful debugging to isolate (candidate: the `sel` dict or prior_tmpl mutated by S4's probing, or a fit warm-start dependency). Until fixed, the mismatched A values are not trustworthy and H3 cannot be read. **This is a genuine engineering boundary on the F2 flagship after many cycles → held for owner direction.**

## FINAL diagnosis (supervisor, 2026-11-27) — isolated; stopping F2 iteration
Isolated from n_measured + sel_sims: at f=0, **S0 measures 0 edges / 0 selection-sims → A=0.08; S4 measures 0 edges / 7 selection-sims → A=0.66.** Identical measurement (none), so S4's selection PROBING (7 finite-difference sims of the prior circuit) is leaking oscillation-capable state into the subsequent mismatched Mode-FIT. CONSEQUENCE (correcting the earlier correction): the apparent "mismatched S4 f=100 A_osc=0.73 reaches the floor" is itself a LEAK ARTIFACT. The CLEAN mismatched capacity — S1 f=100 with no probing — is **0.08 → the reduced-conductance mismatch model FAILS the capacity floor when fit cleanly.** So: (a) a real state-leakage bug contaminates every mismatched cell that uses a probing strategy (S4/S5/S6), and (b) the clean signal indicates the mismatch model genuinely cannot express CPG function. Both must be resolved (de-leak the selection→fit path AND build a mismatch model that oscillates when fit cleanly) before H3 is answerable.
**This is a genuine engineering+scientific boundary after many cycles + 3 verdict revisions. I am STOPPING autonomous F2 iteration and holding for owner direction** — further solo debugging of a synthetic-harness bug would be activity, not progress. Matched arm stands as a clean bounded signal (function robust to synaptic weights; inverse-crime upper bound). No ORKB promotion.
