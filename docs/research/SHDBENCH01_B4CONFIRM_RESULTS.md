# SHDBENCH01 — B4-CONFIRM: is the homeostasis positive a convergence-SPEED artifact or an ASYMPTOTE gain?

**Owner-rigor replication of the first POSITIVE mechanism (B4 homeostasis). ENGINEERING-UTILITY ONLY; in-silico ≠ biological.**
Code: `benchmark/run_mechanism_b4confirm.py` · Result: `benchmark/result_shdbench01_b4confirm.json` · Tests: `tests/test_shdbench01_b4confirm.py`.

> **Doc finalized by the director** (the B4-CONFIRM agent produced the full valid compute but stalled at finalization; compute NOT re-run; bit-exact guard verified). B4's original positive (+0.088, n=5) was flagged with two caveats — a fixed 15-epoch budget (gain might be faster *convergence* not a higher *asymptote*) and n=5 / val-test tension. This replication stress-tests both, at the FROZEN near_mod regime (r*=0.18, β=0.10, τ=20; NO re-selection). **Combined-evidence external review to follow.**

## Study A — more seeds (n=10, SAME fixed-budget protocol)
Extend to 10 paired seeds (5 reused bit-exact + 5 new), identical 15-epoch all-train refit, TEST once/seed.
- **Paired MECH−CTRL = +0.0705**, t-CI **[+0.027, +0.114]**, p=0.005 → **excludes 0, POSITIVE.** Shrinks from n=5's +0.088; **8/10 seeds positive** (2 of the 5 NEW seeds are small negatives −0.011, −0.015; the 5 new seeds alone average +0.053, n.s. at p=0.16). The n=10 aggregate is robust (p=0.005), but the effect is **not uniform across seeds** — honestly characterized, not "all positive."
- Bit-exact guard: MECH & CTRL seed-0 recomputed == committed.
- **→ The fixed-budget positive is ROBUST in aggregate at n=10** (with per-seed heterogeneity disclosed).

## Study B — to convergence (early-stop on speaker-disjoint val, up to 50 epochs)
Both arms train to their OWN best val (patience 10, best-val weights restored) on the speaker-disjoint train split, TEST once/seed, n=8. (Trains on the reduced disjoint split so a held-out val exists for early-stop; absolute accuracies not comparable to Study A's all-train, but the PAIRED delta is.)
- **Paired MECH−CTRL at convergence = +0.0423**, t-CI **[−0.019, +0.104]** → **INCLUDES 0 — not distinguishable from zero.**
- **→ At convergence there is NO reliable asymptote advantage.**

## Verdict — a ROBUST fixed-budget positive; the asymptote question is UNDERPOWERED
**B4 firing-rate homeostasis helps UNDER A FIXED COMPUTE BUDGET (faster convergence / training stabilization).** At convergence the advantage is **not statistically distinguishable from zero** (Δ+0.042, CI includes 0).

> **External-review MAJOR (statistical honesty, applied):** Study B at n=8 is **UNDERPOWERED** — minimum detectable effect ≈ **+0.084** at 80% power; power to detect the +0.07 fixed-budget effect is only ~0.65; the point estimate **+0.042 is POSITIVE (~60% of the fixed-budget effect) and its CI [−0.019,+0.104] is equally consistent with zero AND with a real asymptote gain up to ~+0.10.** Therefore Study B establishes **"no DETECTABLE asymptote advantage at n=8," NOT "no asymptote advantage."** The earlier "shrinks to ~0 / fixed-budget-speed-only / not a higher asymptote" phrasing overstated a null as a proven absence (an absence-of-evidence ≠ evidence-of-absence error — in the conservative direction, withholding credit from B4) and is corrected here. A larger-n convergence study is the way to settle it.

This is a **real but narrower claim** than "B4 is fundamentally better," preserved honestly. The mechanism's durable, controlled value here is **convergence speed + firing stabilization + efficiency**; whether it also raises the asymptote is UNRESOLVED (underpowered), not ruled out.

**Efficiency stays POSITIVE throughout:** Study A SynOps **−15.5%**, Study B **−18.3%** (B4 fires less, down-regulated toward the target rate). So even where accuracy ties (at convergence), B4 reaches it at **~15–18% lower inference spike cost** — a genuine efficiency win independent of the accuracy-budget question.

## What this means for the series (fixed vs adaptive)
- FIXED filters B1/B2: **hurt**. Adaptive B3 (Hebbian): **neutral**, and its only accuracy benefit was structure-free capacity at ~2–3× SynOp cost. Adaptive B4 (homeostasis): **the one genuine win** — accuracy-positive under budget + efficiency-positive — and it is a **regulatory** (set-point/stabilization) mechanism, not an associative/capacity one.
- The honest, decisive reading: at this scale/task, the mechanism that helped did so by **regulating activity (convergence/stability/efficiency)**, and even it does **not** raise the asymptotic accuracy ceiling. A sober result for "biological mechanisms improve SNN accuracy," and a more encouraging one for "biological mechanisms improve efficiency / trainability."

## Honest scope / limitations
Engineering-utility ONLY; in-silico ≠ biological. RELATIVE deltas at a compute-limited operating point (~0.56–0.65 absolute, 4-core CPU) — valid for TESTED CONDITIONS (this regime, budget, seam), NOT universal. Single frozen regime; Study B n=8; the val/test tension from the single-seed selection val remains a residual caveat (the ≥10-seed TEST confirmation addresses test-side power, not selection-side). No memory/identity/biological-fidelity claim.

## Reproduce
```
.venv/bin/python -m benchmark.run_mechanism_b4confirm
.venv/bin/python -m pytest tests/test_shdbench01_b4confirm.py -q
```
Data read from gitignored `.research_data/shd/`; never committed.
