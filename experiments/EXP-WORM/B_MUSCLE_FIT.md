# EXP-WORM B-MUSCLE — add ONE evidence-justified mechanism (muscle-activation dynamics) and re-test the crawl fit

**Campaign:** P0 Digital Worm · Track **B / A-locomotion → milestone M4** (behaviour).
**Date:** 2026-11-23 · **Author:** OBRI GPU engineering agent.
**Compute:** one GPU, `CUDA_VISIBLE_DEVICES=1` (container GPU1, RTX 4060 Ti), deterministic, checkpointed. The sibling **B-NEURAL / M5** job ran concurrently on GPU0 and was left untouched.
**Code (committed):** `gpu/worm_muscle_fit.py`, `gpu/run_muscle_fit.sh`. **Sims/outputs GITIGNORED** (`gpu/outputs/`).
**Reused unchanged:** `gpu/worm_crawl_fit.py` (B-LOCO primitives + the corrected activity-gated score), `closedloop/body.py` (`WormBody`), the measured Cook-2019 connectome + NMJ map + proprioceptive tiling.
**Status:** result in §3. A crawling model is **M4 progress on BEHAVIOUR, not a validated neural reconstruction** (M5 is the separate, locked, sibling-owned eval — never fit here).

---

## 1. Question (exactly, and what it is NOT)

B-LOCO (`B_LOCOMOTION_INFERENCE.md`) fit the D2 "3 P-gaps" (~11 params incl. prop sign/phase) of the A3 closed loop to real-worm locomotion kinematics and found **NO coordinated crawl**: 0 crawlers over **85,600** full-box evals (seed 0) and **75,600** live-regime confirmatory evals (seed 7); max traveling-wave consistency ≈ 0.107 anywhere, with ~zero correlation to any parameter. Per `D2_MISSING_MECHANISMS.md` (B7 / §2.7), the single **evidence-justified** mechanism to add next — the only absent mechanism with a *locomotion-specific* primary citation — is **muscle-activation dynamics** (Boyle, Berri & Cohen 2012 [PR]): a first-order neuromuscular low-pass between neural motor drive and mechanical muscle force.

**Question:** does adding **exactly that one mechanism** (a fitted muscle time constant τ_muscle) — and nothing else — let the A3 closed loop, fit to kinematics, produce a coordinated forward crawl where B-LOCO could not?

- **Objective = D1 real-worm locomotion kinematics** (unchanged from B-LOCO): a **single posterior-propagating traveling wave**, body-waves ≈ 1–1.5, high traveling-wave consistency, dorsoventral **alternation**, net forward translation. The dimensionless shape metrics are primary; Hz / mm·s are a post-hoc global time calibration (the model runs in normalized time).
- **NEVER fit to the locked M5 neural eval.** Behaviour imitation ≠ neural reconstruction.

---

## 2. Method — THE ONE STRUCTURAL CHANGE, everything else REUSED

### 2.1 The single mechanism added (Boyle 2012)
A3's `bridge.py` maps motor-neuron output to muscle activation **instantaneously**: the body bends under `(A_D − A_V)` where `A_D,A_V` are the NMJ-weighted graded activations *this instant*. B-MUSCLE inserts, between that neural drive `a_inf = (A_D,A_V)` and the body's mechanical muscle activation `(M_D,M_V)`, a **first-order activation ODE per muscle row** (Boyle 2012's neuromuscular low-pass):

```
dM/dt = (a_inf(neural_drive) − M) / τ_muscle
```

integrated exactly each step with the same exponential-Euler style as the NS: `M ← a_inf + (M − a_inf)·exp(−dt/τ_muscle)`. The body then bends under the **lagged mechanical activation** `(M_D,M_V)` instead of the raw neural `(A_D,A_V)`. This is the standard low-pass that converts fast / co-contracting neural output into a smoother, phase-shifted mechanical wave.

- `τ_muscle` is a **fitted per-element parameter**, box `(0.005, 10.0)` normalized-time units. The **lower bound is effectively instantaneous** (dt/τ = 2 ⇒ ~86% tracking per step) and **recovers the B-LOCO no-dynamics baseline exactly**, so this experiment **strictly generalises** B-LOCO: if a lag never helps, the fit returns to the no-dynamics limit and the negative is confirmed. The biological 50–100 ms enters only in the post-hoc time-calibration check.
- **No other mechanism was added.** No neuropeptides, no neuromodulation, no plasticity, no per-cell electrophysiology. One change, evidence-gated.

### 2.2 Everything else is IDENTICAL to B-LOCO and REUSED by import
`worm_muscle_fit.py` imports from `worm_crawl_fit.py`: `load_shared` (measured Cook-2019 connectome: chem counts + gap, GABA sign-split, N=302), `ns_exp_step` (exponential-Euler NS with the D2 `gsyn_exc`/`gsyn_inh` split + `ggap`), `proprioceptive_Iext` (DB/VB + DVA tiling, AP phase/sign/gain), `WormBody` (24-seg viscoelastic body, `ks/kb/kappa_gain/drag`, unchanged), and **`_kinematics` — the corrected activity-gated, direction-agnostic score verbatim**. The fitted parameters are the B-LOCO set + `τ_muscle` (12 total incl. prop sign/phase).

**Score integrity (coordinator heads-up addressed):** the score is NOT replicated here — it is the *same* `_kinematics` function the B-LOCO agent fixed, imported directly. It has the live-gate (`act_mean∈(0.02,0.98)`, `sat_frac<0.6`, bounded `curv_rms`) and a `dead_penalty` floor, so a silent/dead network **cannot** win (it floors at score −2.0). Reuse-by-import guarantees zero score drift between B-LOCO and B-MUSCLE.

### 2.3 Validation (run before the search)
| Check | Result | Meaning |
|---|---|---|
| **τ→0 limit** (`--tau-limit`) | `max_abs_diff = 0.0` (CPU & GPU) | at tiny τ the muscle sim **exactly reproduces** `worm_crawl_fit.simulate_batch` (the B-LOCO no-dynamics loop) → strictly generalises B-LOCO; the A3/B-LOCO buckling baseline is the τ→0 corner. |
| **batched == serial, float64** | `continuous max_abs_diff = 1.2e-12`, `body_waves diff = 0` | the muscle ODE + batching are **exact** in exact arithmetic — no logic bug. |
| **batched == serial, float32** | `≈ 5–7e-3` (continuous), `body_waves` integer flips | pure float32 GEMM/accumulation reorder over 800 steps (same character as B-LOCO's ≈1e-3; slightly larger from the added `M` recurrence) — not a batching error (proven by the float64 result). |

### 2.4 Search (bounded, stated termination)
GPU1, deterministic, checkpointed. Two-pronged like B-LOCO, each a fixed **3-stage** budget (Stage A uniform over the box; Stages B/C Gaussian refinement around top-by-score, crawlers preferred), duration 60 normalized-time units, dt 0.01:
- **Full-box** (seed 0): the whole 12-param box.
- **Live-regime** (seed 7): Stage A narrowed to the empirically-live desaturation corner (high `Vth`, low `kw`, nonzero drive/feedback) that B-LOCO found is required for any undulation — **`τ_muscle` kept full range** (whether muscle lag helps is exactly what is being tested, so it is never pre-narrowed).
Per-chunk checkpoints + full per-element metrics for every evaluated set saved to gitignored `outputs/`.

---

## 3. Result — a deeper NEGATIVE: muscle dynamics do not make it crawl

Two bounded 3-stage searches, **131,200 evaluations total**, ~199 evals/s on GPU1 (~328 s each). **Zero coordinated crawls.** Adding the muscle-activation ODE did **not** increase traveling-wave coherence, and `τ_muscle` is **uncorrelated** with coherence — the fit gained nothing from the lag.

### 3.1 Full-box search (seed 0) — 65,600 evals
- **n_crawlers = 0.**
- **max `tw_cons` anywhere = 0.107** (a coordinated wave needs > 0.5) — **identical to B-LOCO's 0.107**: muscle dynamics raised peak wave coherence by nothing.
- **`τ_muscle`↔`tw_cons` correlation = +0.016** (~zero): across the full `(0.005, 10.0)` range, the muscle time constant has **no** relationship with wave coordination. A longer lag does not help.
- 28,702 / 65,600 (43.8%) sets were "live" (real bounded undulation, not dead/saturated) — plenty of activity, **none coordinated**. Every live set still buckles (`body_waves` ≫ 1.5, `tw_cons` ≈ 0). The global-max *score* (−2.0) is a saturated worm flooring at the dead-penalty; live buckling worms score *below* −2 (heavy `|body_waves−1.5|` penalty) — i.e. **nothing achieved positive coordination.**

### 3.2 Live-regime search (seed 7) — 65,600 evals
Stage A narrowed to the desaturated (high `Vth`, low `kw`, nonzero drive/feedback) corner, `τ_muscle` full range.
- **n_crawlers = 0.**
- **max `tw_cons` anywhere = 0.120** (still ≪ 0.5).
- **`τ_muscle`↔`tw_cons` correlation = +0.011** (~zero).
- 7,723 / 65,600 (11.8%) live. Same picture: undulation without coordination.

### 3.3 Verdict — STOP (do not pile on complexity)
The **one evidence-justified mechanism** (Boyle-2012 muscle-activation dynamics) is **insufficient**. The residual failure is identical in character to B-LOCO's: the network desaturates and undulates, but **never forms a coherent posterior-propagating traveling wave** (coherence pinned at ~0.11–0.12 vs the > 0.5 a crawl needs), and **no parameter direction — including the new `τ_muscle` — moves it.** This is exactly what `D2 §B7` predicted: a muscle temporal low-pass cosmetically smooths high-spatial-frequency buckling but **does not create the missing dorsoventral alternation / wave coordination.** The body was already independently verified to crawl under an *imposed* wave (`A3 §5`), so the bottleneck is upstream of the muscle, in the **neural drive's inability to produce a coordinated wave from the measured count-based connectome** — and it is not a muscle-timescale problem.

**This is an important result.** On the existing constraints, the biologically-grounded worm **cannot be made to crawl** from the measured (Cook-2019) connectome + standard neuromechanics (operating-point + cross-inhibition + proprioceptive-phase P-gaps + muscle-activation dynamics). Per the brief's disciplined-STOP rule, we **do not** add further untested mechanisms (neuropeptides, neuromodulation, plasticity, per-cell ephys) — none has locomotion-specific evidence of necessity for this failure (`D2 §2.1–2.6`), and `τ_muscle`'s null correlation shows "add one more low-pass" is not the lever.

**Recommendation to the director (for owner review):** the evidence now points away from "a richer model on existing data" and toward the convergent **binding constraint — better-controlled MEASURED data, specifically per-edge functional / measured synaptic weights (and coarse per-class electrophysiology)**, not raw synapse counts. This is the same conclusion reached independently by the three CAUSAL-TWIN negatives and SNSR-02 (anatomy under-predicts function beyond the first hop; `D2 §3.3`, `EXP-SNSR-02_RESULT.md`, CELEGANS01). The count-based connectome lacks the sign/gain structure needed to self-organise a coordinated wave, and that is a **measurement** gap (D-class → M7 roadmap: functional-weight / voltage-imaging constraints), not a mechanism the current data can fit.

---

## 4. Honesty footer

A crawling parameter set, had one been found, is **M4 progress on BEHAVIOUR only** — a legitimate milestone, but **not** a validated neural reconstruction (M5, locked, sibling-owned; never touched here). Multiple parameter sets reproducing one gait are carried as an **ensemble** (identifiability), never a single point. The connectome is the Cook-2019 **reference**, not an imaged animal; every fitted parameter (now including `τ_muscle`) remains `[INFERRED]`. Fitting behaviour does not make the wiring parameters biologically correct. If the loop still does not crawl, that is a **deeper negative** — the gap is more than muscle dynamics — and the disciplined response is to **STOP** (not pile on untested complexity) and report, for owner review, what the residual failure points to. No data committed; no outreach/purchase. GPU1 only; GPU0 / B-NEURAL untouched.
