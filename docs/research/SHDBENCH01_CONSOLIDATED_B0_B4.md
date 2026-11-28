# SHDBENCH01 — Consolidated B0–B4 Report (biological-mechanism SNN benchmark)

**ENGINEERING-UTILITY benchmark. Biological fidelity and engineering performance are kept on SEPARATE scorecards and never collapsed. In-silico ≠ biological. All results are RELATIVE comparisons at a COMPUTE-LIMITED operating point (~0.56–0.65 absolute TEST, 4-core CPU) — valid for the TESTED CONDITIONS, NOT universal.**

Owner-requested synthesis (2026-11-21). Central question: **do mechanisms that actively LEARN & REGULATE neural activity (B3, B4) produce benefits that FIXED biological modifications (B1, B2) did not?**

---

## 1. The benchmark & method (shared across B1–B4)
Spiking Heidelberg Digits (SHD), pure-torch surrogate-gradient recurrent SNN (hidden=128), light augmentation held CONSTANT in both arms, **speaker-disjoint** validation for all selection, **paired** MECH-vs-capacity-matched-CTRL comparison with paired t + bootstrap CIs, ≥5 seeds (B4: 10). Every control reproduces the frozen B0 baseline **bit-for-bit**. Absolute baseline is compute-capped ~0.56 TEST (established over two baseline-strengthening iterations; the limiter is the 4-core CPU, not protocol). A mechanism "helps/hurts" only if the **paired** CI excludes 0.

## 2. The four dimensions, per mechanism

| mechanism | type | ① Biological fidelity | ② Benchmark performance (paired Δ acc) | ③ Computational cost (spike rate / SynOps) | ④ Statistical confidence |
|---|---|---|---|---|---|
| **B1 probabilistic release** | FIXED | LOW — fixed Pr hyperparameter; measured biological release stats do NOT transfer to a trained unit (adapter caveat). Engineering analogue of stochastic release. | **HURTS −0.031** (all 5 seeds neg) | ~neutral (rate ~0.20 ≈ CTRL 0.21) | n=5; t-CI [−0.054,−0.007] & boot exclude 0. **External review: STANDS** (inference-convention attack defeated) |
| **B2 short-term plasticity** | FIXED | LOW — fixed Tsodyks–Markram regime; engineering hyperparameters, not measured taus. | **HURTS −0.089** (all 5 seeds neg; the worst) | LOWER firing (~0.11 vs 0.21) → cheaper, but a bad trade (big accuracy loss) | n=5; t-CI [−0.112,−0.066] & boot exclude 0. Director self-audit (validated framework) |
| **B3 long-term / Hebbian plasticity** | ADAPTIVE (associative) | LOW — detached fast-weights (Ba 2016 engineering form); SYNSNN rules are form-references only. | **NEUTRAL +0.003** (CI incl 0) — but **decomposes** (see §3) | **HIGHER ~2.3×** (rate ~0.51 vs 0.21; 834k vs 350k SynOps) + uncounted n² bmm/step | n=5 raw; **B3-CAP n=10** decomposition. **External review: STANDS-WITH-MODS** |
| **B4 firing-rate homeostasis** | ADAPTIVE (regulatory) | LOW — config-blind multiplicative set-point (Turrigiano/Zenke-Gerstner form); fixed r*/β/τ. | **HELPS +0.0705 (n=10, fixed budget, p=0.005; 8/10 seeds)** CI [+0.027,+0.114]; asymptote **UNRESOLVED** (to-convergence Δ+0.042, CI incl 0 **but UNDERPOWERED** n=8, MDE≈0.084) → "helps under a compute budget + ~7.6 ep faster convergence; a higher ceiling is **not shown, not ruled out**" | **LOWER −15–18% SynOps** (rate stabilized ~0.18 vs variable 0.21) → **efficiency-positive in BOTH studies, even where accuracy ties** | n=10 (A, excludes 0) + n=8 (B, underpowered). **External review: STANDS-WITH-MODIFICATIONS** (both durable claims stand; "no asymptote" softened to "no *detectable* asymptote, underpowered") |

*(Dimension ① is uniformly LOW by construction: this is an engineering benchmark; the mechanisms use defensible biologically-MOTIVATED hyperparameters, not measured biological parameters, and per-synapse measured mechanisms do not transfer to a trained layer without an adapter. Biological fidelity is a SEPARATE scorecard — a mechanism helping or hurting on SHD says NOTHING about its biological realism.)*

## 3. The B3 structure-vs-capacity decomposition (the methodological centerpiece)
B3's raw NEUTRAL hid two opposing effects, revealed only because trainable-param matching is INSUFFICIENT for a fast-weights mechanism (the owner's capacity mandate — vindicated). The shuffled-Hebbian control (fixed permutation: same capacity/magnitude/cost, meaningless association) gives (n=10):
- **STRUCTURE** (B3 − B3-CAP) = **−0.0434** (CI excl 0) → the meaningful Hebbian *structure* **HURTS**.
- **CAPACITY** (B3-CAP − CTRL) = **+0.0470** (CI excl 0) → structure-free dynamic *capacity* **HELPS** raw accuracy — but at ~2.3× SynOps, so **2.16× LESS accuracy-efficient** (a bad trade).
Net neutral = helpful capacity + harmful structure, cancelling. **The biologically-motivated Hebbian structure was actively harmful; the only accuracy benefit came from undifferentiated capacity.** (Operational "capacity"; a magnitude-matched random-current control is deferred.)

## 4. FIXED vs ADAPTIVE — the answer to the central question
- **FIXED mechanisms (B1, B2): both HURT accuracy** under fair comparison (−0.031, −0.089).
- **ADAPTIVE mechanisms split by KIND:**
  - **Associative (B3 Hebbian): accuracy-neutral and inference-cost-NEGATIVE** (~2.3× SynOps); its structure actively hurt.
  - **Regulatory (B4 homeostasis): the ONE genuine win** — accuracy-positive *under a fixed compute budget* (faster convergence + stabilization) AND **efficiency-positive (−15–18% SynOps) regardless of budget**. Whether it ALSO raises the asymptotic ceiling is **unresolved** (the convergence study was underpowered at n=8 — not shown, not ruled out).

**Answer (honest, scoped):** *Yes, an adaptive mechanism delivered what the fixed ones did not — but only the **regulatory** one (homeostasis). Its accuracy benefit is established under a fixed compute budget (faster convergence); whether it raises the ceiling is unresolved; its most durable, controlled benefit is EFFICIENCY.* The adaptive **associative** mechanism (Hebbian) did not help — its bio-motivated structure hurt. So the distinction that mattered was not merely "fixed vs adaptive" but **"regulatory (activity set-point) vs everything else."**

## 5. Honest limitations (apply to ALL of the above)
- **CPU ceiling:** ~0.56–0.65 absolute, 4-core CPU. Negatives/positives are valid for the TESTED CONDITIONS, NOT universal conclusions about biologically-modified SNNs. A GPU-scale, literature-credible absolute baseline (~0.71) is untested and could shift relative effects.
- **Fixed hyperparameters / single regimes:** each mechanism used one selected regime (speaker-disjoint val), fixed params; no meta-learning. B3/B4 magnitudes are regime- and (B3-CAP) permutation-specific; signs are the robust part.
- **Power & selection:** n=5–10; Study-B (convergence) n=8 may be underpowered to detect a small asymptote effect (the review is checking this — read "no asymptote gain" as "no *detectable* asymptote gain"). Regime selection used a single speaker-disjoint val split (residual val/test-tension caveat for B4).
- **Deferred controls (external-review-flagged):** (a) a **larger-n convergence study** to resolve whether B4 raises the asymptote (Study B was underpowered at n=8, MDE≈0.084); (b) a **B4 set-point control** — a scrambled-target / magnitude-matched random-threshold-perturbation arm (analogous to B3-CAP) to isolate "regulation toward r*" from "any adaptive-threshold dynamics" (B4's "set-point not capacity" attribution is plausible/low-risk — zero trainable params, O(n) — but uncontrolled); (c) compute/SynOp-matched B0; (d) magnitude-matched random-current for B3's "capacity" label; (e) multi-val-split regime-selection robustness (near_mod was picked on one noisy 2-speaker val where CTRL beat all B4 regimes — "B4 helps at near_mod" is solid across 10 test seeds, but "near_mod is the right regime" is untested).
- **B5 (combined): DEFERRED** — B4 is the only beneficial mechanism; combining it with the hurtful (B1/B2) or neutral-costly (B3) mechanisms is very unlikely to beat B4 alone and would dilute its efficiency win. A targeted B4 + second-regulatory or larger-compute study is the sensible next step.
- **Scaling (passive watch):** all runs are single-size (hidden=128) → the scaling dashboard stays WATCH-ONLY; no size-trend claim. Whether B4's budget/efficiency benefit persists or strengthens with size is the natural scaling follow-up IF pursued.

## 6. Two scorecards (never collapsed)
- **Engineering-utility scorecard:** B4 homeostasis is the one mechanism with net positive utility here (budget-accuracy + efficiency); B3 capacity helps accuracy but is efficiency-negative; B1/B2 hurt. **No mechanism raised the asymptotic accuracy ceiling.**
- **Scientific-fidelity scorecard:** uniformly LOW / not-assessed — these are engineering analogues with motivated (not measured) parameters; nothing here is a biological-fidelity claim. Biological reconstruction remains OBRI's PRIMARY mission; this benchmark is the SECONDARY engineering-utility track.

**Commits:** B1 6b703c0/7e31efd · B2 e552b3d/6e27868 · B3 592fb71/44f13e5 · B3-CAP f7c134c/51cdd55 · B4 54ef8cd · B4-CONFIRM 1003e05. Data never committed (`.research_data/` gitignored throughout).
