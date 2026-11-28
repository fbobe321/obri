# SHDBENCH01 A3 — Convergence: does B4 raise the asymptote, or just learn faster? (n=16)

**Scope.** Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠
biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating point. B4 =
firing-rate homeostasis (per-unit adaptive threshold), `near_mod` regime (r\*=0.18, β=0.10,
τ=20), **FROZEN** (not re-selected). Early-stop uses the speaker-disjoint val only; TEST touched
once/arm/seed.

## Question
B4's committed win is a **fixed-budget** (15-epoch) result. B4-CONFIRM Study B trained both arms
**to convergence** (early-stop on the speaker-disjoint val, up to 50 ep) but at n=8 was
**underpowered** (paired +0.0423, t-CI [−0.019, +0.104] includes 0; MDE ≈ 0.084) — it could not
settle whether B4 raises the **asymptote** or merely **converges faster**. A3 repeats the
to-convergence comparison at **n=16** paired seeds for the power to detect a ~±0.05 difference.

## Design
Protocol **identical** to B4-CONFIRM Study B (so its 8 committed convergence seeds reuse
bit-exact; seeds 8–15 added → n=16; a live bit-exact guard re-runs seed 0 on both arms and
asserts reproduction before reuse — ✅ 0.582155 / 0.571996). Both arms, paired by seed (same
init/data/aug, only the homeostasis seam):
- train on the **speaker-disjoint train split**; **early-stop on the speaker-disjoint val**
  (patience 10, best-val weights restored), up to 50 epochs; **TEST once**. Each arm trains to its
  own best val. (Trains on the reduced split so a val exists for early-stop → absolute accuracies
  are not comparable to the all-train frozen result; the **paired delta** is the comparable
  quantity.)

## Results (16 paired seeds, to convergence)

| | mean test acc |
|---|---|
| MECH (B4) | **0.6047** |
| CTRL (plain B0) | 0.5423 |

**Paired Δ at convergence = +0.0624**, 95% t-CI **[0.0216, 0.1032]** (bootstrap [0.0269, 0.0991])
— **CI excludes 0**. MDE ≈ **0.041** (n=16) vs ≈ 0.084 (n=8).

Power comparison (same protocol, more seeds):

| n | paired Δ | 95% t-CI | excludes 0 | MDE≈ |
|---|---|---|---|---|
| 8 (committed Study B) | +0.0423 | [−0.019, +0.104] | ❌ | 0.084 |
| **16 (A3)** | **+0.0624** | **[0.022, 0.103]** | ✅ | **0.041** |

Secondary: B4 still **converges faster** (epochs-to-best-val 21.7 vs 24.9, Δ −3.2) **and** uses
**−15.5% SynOps** (efficiency-positive) at convergence.

## Verdict
**B4 shows a SMALL BUT STATISTICALLY ROBUST asymptote gain** (external-review wording — dropped the
bare "STRONG"). At n=16 the paired to-convergence advantage is **+0.0624, CI [0.022, 0.103]
(excludes 0)** — a genuinely higher *final* accuracy, not only faster convergence, **detectable at
n=16 though not at n=8** (the earlier null was a power problem; MDE n=8≈0.084 → n=16≈0.041). The
magnitude is small (CI lower bound +0.022). Robustness (per review): 12/16 seeds positive; survives
dropping the top-3 seeds; the new seeds 8–15 are a predeclared block showing a *larger* effect (not
cherry-picking); p≈0.005 survives a 2-look correction. B4 is better at convergence **and** reaches
best val in fewer epochs **and** spends fewer SynOps. (Mechanism caveat: see A2 — the leading
identified driver is the sparser firing *operating point*, not proven to be dynamic regulation.)

**Scope note.** This establishes that B4's accuracy advantage persists to convergence (a stronger
claim than the fixed-budget win). It is complementary to A2, which finds that *much of* this
benefit is attributable to the lower firing-rate operating point (a static threshold recovers most
of it) rather than uniquely to the dynamic feedback — i.e. B4 delivers a real, robust, compounding
engineering gain, and the lower/sparser firing rate is the leading mechanistic explanation.

## Reproduce
```
.venv/bin/python -m benchmark.run_shdbench01_a3_convergence
.venv/bin/python -m pytest tests/test_shdbench01_a3_convergence.py -q
```
Runner `benchmark/run_shdbench01_a3_convergence.py`; result
`benchmark/result_shdbench01_a3_convergence.json` (runtime 51.4 min, 4 threads; 18 new runs: guard
2 + new seeds 8–15 × 2 arms). Data never committed (`.research_data/` gitignored).
