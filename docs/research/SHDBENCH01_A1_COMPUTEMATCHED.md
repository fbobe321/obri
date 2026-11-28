# SHDBENCH01 A1 — Compute-matched B0: does B4's edge survive equal/greater compute?

**Scope.** Engineering-utility benchmark ONLY. No biological-fidelity claim; in-silico ≠
biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating point (absolute SHD
accuracy capped ~0.56–0.64 on this 4-core CPU). B4 = firing-rate homeostasis (per-unit adaptive
threshold), `near_mod` regime (r\*=0.18, β=0.10, τ=20), **FROZEN** (selected on the
speaker-disjoint val in the original B4 run; NOT re-selected here).

## Question
B4's committed positive is a **fixed-budget** win (both arms 15 epochs): MECH 0.647 vs CTRL
0.559, paired +0.0705 at n=10. A natural objection: the win may be *"B4 reaches its best in
fewer epochs"* — a compute-efficiency / convergence effect, not an accuracy advantage at equal
or greater compute. A1 gives the **plain B0 control matched-or-greater computational resources**
and re-tests.

## "Compute" — defined explicitly (reported per arm)
- **Training compute proxy** = `epochs × (n_in·H + H·H)` per example (recurrent fwd+bwd dominant
  term; B4's per-step homeostasis EMA is O(H), negligible vs H²).
- **Inference compute** = SynOps = `spike_rate · H² · T` (measured per arm).

Both compute-matched controls are given **strictly more compute than B4** (B4 is the cheaper arm:
fewer SynOps). The test is therefore conservative — if B4 still wins, its edge is not merely
"plain B0 needs more compute/capacity."

## Design (8 paired seeds 0–7; all refit on FULL train, fixed budget, TEST once/seed; aug constant)
| Arm | Config | Train compute vs B4 | SynOps vs B4 |
|---|---|---|---|
| **MECH** | B4 `near_mod` @ 15 ep (reused bit-exact) | 1.00× | 1.00× |
| CTRL_iso | plain B0 h128 @ 15 ep (equal-iteration anchor = MODIFY2 B0) | 1.00× | 1.12× |
| **CTRL_cm_epochs** (A1a) | plain B0 h128 @ **23 ep** (training-FLOP ≥ B4) | **1.53×** | 1.16× |
| **CTRL_cm_wide** (A1b) | plain B0 **h160** @ 15 ep (wider: more capacity + compute) | **1.30×** | **1.83×** |

No test-tuning: `extra_epochs=23` and `wide_hidden=160` are a-priori compute-overshoot rules;
the epoch/width choices never see test accuracy. A speaker-disjoint-val diagnostic documents
where plain B0 peaks.

**Bit-exact guard:** seed-0 MECH and CTRL re-run reproduce the committed B4 numbers to full
precision (0.661660777385159 / 0.528268551236749) → determinism / no-RNG preserved.

## Results

Headline test accuracy (mean across 8 seeds):

| Arm | mean acc | 95% t-CI |
|---|---|---|
| MECH (B4) | **0.6408** | [0.6124, 0.6692] |
| CTRL_iso (B0 @15) | 0.5640 | [0.5299, 0.5981] |
| CTRL_cm_epochs (B0 @23) | 0.5865 | [0.5668, 0.6061] |
| CTRL_cm_wide (B0 h160) | 0.5661 | [0.5253, 0.6070] |

Paired B4 − control (the comparable quantity):

| Contrast | paired Δ | 95% t-CI | bootstrap CI | excludes 0 |
|---|---|---|---|---|
| anchor: B4 − CTRL_iso | **+0.0769** | [0.0279, 0.1259] | [0.0383, 0.1137] | ✅ |
| **A1a: B4 − CTRL_cm_epochs** (1.53× train FLOPs) | **+0.0544** | [0.0119, 0.0969] | [0.0203, 0.0853] | ✅ |
| **A1b: B4 − CTRL_cm_wide** (h160, 1.83× SynOps) | **+0.0747** | [0.0245, 0.1249] | [0.0329, 0.1106] | ✅ |

**Val diagnostic:** plain B0 (h128) peaks on held-out speakers at **epoch 14** (val 0.5615) over
a 30-epoch budget → plain B0 is **not undertrained at 15 epochs**. Extending to 23 epochs raises
B0 only modestly (0.564 → 0.587) and a wider B0 (h160) does not help at all (0.566), while both
remain well below B4 (0.641).

## Verdict
**B4's accuracy edge SURVIVES compute-matching on BOTH channels.** Given a plain B0 with ~1.5×
B4's training FLOPs (more epochs) **or** ~1.3× training / 1.8× inference compute (a wider net),
B4 still wins with a paired CI that excludes 0 (+0.054 and +0.075 respectively).

Nuance (honest): giving B0 more epochs does close part of the gap (anchor +0.077 → +0.054),
consistent with a **partial** convergence/efficiency component — B0 is slightly helped by extra
epochs. But the gap does **not** vanish: B4 beats equal-or-greater compute. The wider-net channel
shows **no** benefit to B0, so the edge is not an implicit-capacity artifact either. B4 is both
**more accurate and cheaper** (−11 to −16% SynOps) than every compute-matched plain-B0 control at
this operating point.

**Interpretation:** B4's fixed-budget win is **not merely** a compute-efficiency / convergence
effect — it beats a plain B0 handed strictly greater training and inference compute. (A1 concerns
the *fixed-budget* operating point; whether B4 raises the *asymptote* under to-convergence
training is the separate A3 question.)

## Reproduce
```
.venv/bin/python -m benchmark.run_shdbench01_a1_computematched
.venv/bin/python -m pytest tests/test_shdbench01_a1_computematched.py -q
```
Runner `benchmark/run_shdbench01_a1_computematched.py`; result
`benchmark/result_shdbench01_a1_computematched.json` (runtime 40.8 min, 4 threads). Data never
committed (`.research_data/` gitignored).
