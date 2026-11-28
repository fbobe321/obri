# SHDBENCH01 — B3 Long-Term / Hebbian Plasticity (detached fast-weights) — RESULTS

**Owner-authorized (adaptive-mechanism campaign). ENGINEERING-UTILITY ONLY; no biological-fidelity claim; in-silico ≠ biological.**
Code: `benchmark/mechanisms.py::HebbianFastWeights` + `benchmark/snn_model.py` (plasticity seam) · `benchmark/run_mechanism_b3.py` · Result: `benchmark/result_shdbench01_b3.json` · Tests: `tests/test_shdbench01_b3.py`.

> **Doc finalized by the director** (the B3 agent produced the full valid 5-seed compute but stalled before committing/writing; compute NOT re-run). **External adversarial review: STANDS-WITH-MODIFICATIONS** — reproduced bit-for-bit; BPTT-safety, determinism, pairing, trainable-param match, no-leakage all verified; NEUTRAL-accuracy is trustworthy & conservative. Two MAJORs APPLIED here: (1) "capacity-matched" → "trainable-parameter-matched"; no Hebbian-*structure* claim until B3-CAP. (2) disclosed the ~2–3× spike-rate/SynOp inflation → verdict reframed **accuracy-neutral but inference-cost-NEGATIVE**. B3-CAP (shuffled-Hebbian, ≥10 seeds) queued.

## Question
B3 is the FIRST **adaptive (learned, online)** mechanism — categorically different from the FIXED presynaptic filters B1 (probabilistic release, −0.031) and B2 (short-term plasticity, −0.089), both trustworthy paired NEGATIVES. Does an online Hebbian **fast-weight** associative memory on the recurrent synapses improve engineering utility vs a capacity-matched control, at the compute-limited operating point, augmentation held constant?

## Mechanism (detached inference-time fast-weights, Ba et al. 2016 style)
Per-sequence per-batch associative matrix `A` (n_hidden×n_hidden) on the recurrent synapses, on top of the BPTT-trained slow weights. A-current `h += bmm(A, pre_rec)`; Hebbian update `A ← λ·A + η·outer(post.detach(), pre.detach())`. **BPTT-safe:** A built only from detached spikes → no second gradient pathway, A never optimized. **Deterministic** (pure arithmetic, no RNG) → paired seeds bit-for-bit. **Zero trainable params** → a B0 control at the same hidden size matches on *trainable parameters*. Strict no-op when disabled → B0/B1/B2 bit-exact.

## Protocol (identical rigor to B1/B2)
Paired MECH-vs-CTRL, **augmentation held CONSTANT (ON) both arms**, **speaker-disjoint val** regime-selection only, **5 paired seeds**, paired t + bootstrap CI. Regimes swept on the speaker-disjoint val: `weak_fast` (η=0.005, λ=0.9), `moderate`, `strong_slow`. Frozen refit on all train; TEST once/arm/seed.

## Result — NEUTRAL
| | per-seed TEST | mean | paired Δ (MECH−CTRL) |
|---|---|---|---|
| **MECH** (B3, weak_fast selected) | 0.5190 / 0.6078 / 0.6188 / 0.5481 / 0.5172 | 0.5622 | — |
| **CTRL** (capacity-matched B0) | 0.5283 / 0.5711 / 0.6104 / 0.5539 / 0.5300 | 0.5587 | — |
| **paired difference** | −0.0093 / +0.0367 / +0.0084 / −0.0058 / −0.0128 | **+0.0034** | **t-CI [−0.022, +0.029]; bootstrap [−0.010, +0.021] — both INCLUDE 0** |

**Verdict: ACCURACY-NEUTRAL, but INFERENCE-COST-NEGATIVE** (revised per external review). The paired *accuracy* CI includes 0 (neither helps nor hurts on accuracy). Per-seed differences are mixed (2 up, 3 down), unlike B1/B2 where all 5 seeds were negative. **CTRL reproduces the MODIFY2 baseline bit-for-bit** (`cross_check_ctrl_vs_modify2`), confirming exact pairing (the fast-weights touch no global RNG). Matched on **trainable parameters** (identical count; A is state, not parameters — see Caveat: this is NOT full capacity-matching). Learning-efficiency: directional only (n=1 selection-stage).

### ⚠ Inference-cost inflation (external-review MAJOR-2, disclosed)
B3 buys the same accuracy at **~2–3× the inference spike cost.** The non-negative outer-product A-current (`A ≥ 0` from binary spikes) is a systematically **excitatory tonic drive** → a higher-firing operating point:
| | test spike rate | hidden SynOps / sample |
|---|---|---|
| **MECH (B3)** | 0.45–0.56 | 744k–922k |
| **CTRL (B0)** | 0.15–0.26 | 238k–426k |
Plus an **uncounted 128×128 dense `bmm` per timestep** (the A-current itself). On a spiking/neuromorphic benchmark, **accuracy-per-SynOp makes B3 engineering-NEGATIVE, not neutral.** Corroborating: the two *stronger* fast-weight regimes did *worse* on val (weak_fast 0.468 > moderate 0.379, strong_slow 0.398) → the weakest regime was selected → extra fast-weight strength is unhelpful/harmful here.

## The FIXED-vs-ADAPTIVE signal (the point of this experiment)
- **FIXED mechanisms (B1, B2): both HURT** (−0.031, −0.089), all seeds negative.
- **First ADAPTIVE mechanism (B3): NEUTRAL** — it does not hurt the way the fixed filters did, but it does not clearly help either at this compute-limited operating point.
This is the beginning of the owner's central contrast (fixed vs adaptive); B4 (homeostasis) is the second data point. Do NOT over-read a single neutral result.

## ⚠ Caveat — the CAPACITY question (the external review's MANDATE)
The mechanism is matched to the control on **trainable parameters** — call it **trainable-parameter-matched**, NOT "capacity-matched" (external-review MAJOR-1: the latter is a category error). The fast-weight `A` is a 128×128 **dynamic, input-dependent associative matrix** = extra **representational/computational capacity** (a fast-weights net is strictly more expressive than its slow-weights-only twin at equal trainable params — Ba et al. 2016). Trainable-param matching does **NOT** control that. Review's reading: the uncontrolled extra capacity biases *toward* helping, so the accuracy-neutral result is **conservative** on the "does not help" side — but **no claim about the Hebbian *structure* is yet supportable.**

**Mandated control — B3-CAP (external review confirms the design):** primary = **shuffled-Hebbian fast-weights** using a **FIXED deterministic permutation** of post (preserves `A`'s magnitude, non-negativity, spike-rate inflation, bmm cost, co-adaptation pathway, and the no-RNG/bit-exact pairing — destroys only the meaningful pre–post association). **B3 − B3-CAP isolates Hebbian STRUCTURE from mere fast-weight CAPACITY.** Secondary: a magnitude-matched random-current arm (structure vs any excitatory drift) and a **compute/SynOp-matched B0** (is this compute better spent on a wider plain net?). Use **≥10 seeds** (n=5 min-detectable paired effect ≈ ±0.025; a small structure effect could hide). **This doc's verdict stays provisional on accuracy=neutral / cost=negative; the structure attribution awaits B3-CAP.**

## Honest scope
Engineering-utility ONLY; in-silico ≠ biological. Result is RELATIVE at a **compute-limited operating point** (~0.56 absolute, 4-core CPU) — valid for the **tested conditions** (this capacity/budget/seam/regime set), NOT a universal statement about Hebbian plasticity in SNNs. Fixed (η,λ) hyperparameters; a learned/meta-learned plasticity rule is untested. No memory/identity/biological-fidelity claim.

## Reproduce
```
.venv/bin/python -m benchmark.run_mechanism_b3 --seeds 0 1 2 3 4
.venv/bin/python -m pytest tests/test_shdbench01_b3.py -q
```
Data read from gitignored `.research_data/shd/`; never committed.
