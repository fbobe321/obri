# EXP-WORM B-INFER — GPU-batched parameter inference of the A3 closed loop to real-worm locomotion kinematics

**Campaign:** P0 Digital Worm · Track **B-INFER / A-locomotion → milestone M4** (behaviour).
**Date:** 2026-11-23 · **Author:** OBRI GPU parameter-inference engineer.
**Compute:** one GPU, `CUDA_VISIBLE_DEVICES=1` (RTX 4060 Ti), deterministic, checkpointed. Sibling **B-NEURAL / M5** job (`gpu/worm_infer.py`) ran concurrently on the other GPU and was left untouched.
**Code (committed):** `gpu/worm_crawl_fit.py`. **Sims/outputs GITIGNORED** (`gpu/outputs/`).
**Status:** result below. A crawling model would be **M4 progress on BEHAVIOUR, not a validated neural reconstruction** (M5 is the separate, locked, sibling-owned eval — never fit here).

---

## 1. Question (exactly, and what it is NOT)

Can **GPU-batched parameter search over the D2 "3 P-gaps"** (~10 params) turn the A3 closed loop — which **buckles** under the nominal [INFERRED]/BlindGuess parameters — into a **coordinated forward crawl matching real-worm kinematics**, by FITTING parameters (never hard-coding motion)?

- **Objective = D1 real-worm locomotion kinematics** (`D1_WORM_MODEL_LIT.md §2.1`): a **single posterior-propagating traveling wave**, body-waves ≈ 1–1.5 (wavelength ≈ 0.65 BL), high traveling-wave consistency, dorsoventral **alternation** (not co-contraction), desaturated motor output, net forward translation. (The Hz / mm·s targets — 0.30 Hz, 0.137 mm/s — are a single global time-unit calibration applied *after* fitting; the model runs in normalized time. The discriminating targets are the **dimensionless shape metrics**, which are time-unit-independent.)
- **NEVER fit to the locked M5 neural eval.** Behaviour imitation ≠ neural reconstruction. Fitting the engineering model to behaviour does **not** make the connectome parameters biologically correct.

This is the experiment scoped by `D2_MISSING_MECHANISMS.md §3.1`: the A3 buckling failure is classified there as **overwhelmingly parameter-identifiability (P)** — fixable, if at all, by fitting the operating point, cross-inhibition, and proprioceptive phase from kinematics on existing data, before adding any new biology.

---

## 2. Method — GPU-batched closed loop, REUSING A3

The full A3 closed loop **is torch-batchable** (NS state `V:(B,N)`, body `p:(B,n_node,2)`, bridges all batched), so the **entire closed loop — NS + 24-seg viscoelastic body + NMJ + proprioception — runs on GPU**, one independent worm per batch element, the measured connectome SHARED. (No CPU body pool was needed.)

**Reused unchanged from A3** (`closedloop/`): the measured Cook-2019 connectome (chem counts + gap, GABA sign-split; N=302, 3709 chem / 2196 gap edges, 26 GABAergic), the measured NMJ map (dorsal/ventral × 24 rows), the `WormBody` physics (imported directly; `ks/kb/kappa_gain/C⊥/C∥`), the DB/VB + DVA proprioceptive tiling, the exponential-Euler NS integrator, `Eexc/Einh=±30`, `C=1`.

**The ONLY structural change** is the single D2 modification (`D2 §B2`): the GABAergic inhibitory conductance gain `gsyn_inh` is **split** from the excitatory `gsyn_exc` (A3 used one `gsyn` for both). Everything else is identical dynamics. The committed batched loop was **validated to reproduce the A3 serial buckling baseline** under the A3 default params (body-waves 7.3, saturation 0.99, drive-amplitude 0, traveling-wave consistency 0, no crawl — matching `A3 §5`), and **batched == serial** to float tolerance (continuous-metric max abs diff ≈ 1e-3 over 800 steps; the only larger "diff" is the integer body-wave sign-count flipping on near-zero crossings — a property of the discrete metric, not of batching).

**Fitted parameters (the D2 3 P-gaps, 10 params), per batch element:**

| Gap | Params | D2 cause |
|---|---|---|
| 1 excitability / operating point | `Gl, Vth, kw, gsyn_exc, env_amp` (tonic AVB drive) | B1 — break motor-neuron saturation / co-contraction |
| 2 dorsoventral alternation | `gsyn_inh` (GABAergic DD/VD gain, split) + `ggap` (gsyn/ggap balance) | B2, B3 — cross-inhibition + gap-junction coordination |
| 3 proprioceptive traveling wave | `prop_gain, prop_sign, prop_phase` (AP phase offset) | B4 — convert alternation into a posterior-propagating wave |

Body constants are held at A3 defaults (the A3 body was independently verified to crawl under an *imposed* wave, so it is not the bottleneck; `D2 §2.7`). Deterministic (seeded; one shared initial perturbation broadcast across the batch → a clean parameter sweep). **Bounded budget, stated termination** (fixed-count staged search; no unbounded sweep). Per-chunk checkpoints + full per-element metrics for every evaluated set saved to gitignored `outputs/`.

---

## 3. Result

<!-- FILLED AFTER CONFIRMATORY RUN -->

### 3.1 Full-box search (seed 0): 85,600 evaluations, NO crawl

A 3-stage bounded search (Stage A: 60,000 uniform over the full 10-param box; Stages B/C: refinement) — **85,600 total evaluations, ~448 s on one GPU** — found **zero** coordinated crawls. The census over **all 85,600** saved parameter sets is decisive:

- **Traveling-wave consistency never approached coherence**: max `tw_cons` = **0.107** anywhere (a coordinated wave needs > 0.5). It has **~zero correlation with every one of the 10 parameters** (|corr| < 0.03) — **no parameter direction increases wave coherence.**
- Only **31 / 85,600** sets are "live" (real undulation, not dead/silent, not saturated). Live activity **requires** high `Vth` (≈ 9–20) + low `kw` (≈ 1–4) to desaturate (`Eexc=30`); outside that the net goes **dead** or **saturates into buckling** (median body-waves ≈ 6.9).
- Even among the 31 live worms: min body-waves = **4.9** (never ≈ 1–1.5), median `tw_cons` = 0.013. The large-displacement cases are **drag artifacts of asymmetric buckling** (`tw_cons` ≈ 0.01), not coordinated waves.

(Note: the full-box composite score had a degenerate optimum at a *dead* network; this was fixed — the committed score is now activity-gated and rewards coordination direction-agnostically — and a corrected, denser confirmatory search was run, §3.2. The full-box **census** above is independent of the score bug because it re-classifies the raw saved metrics of all 85,600 sets directly.)

### 3.2 Corrected live-regime confirmatory search (seed 7): 75,600 evaluations, NO crawl

Because the full-box score had the dead-worm bug and the census showed **activity only exists in a narrow desaturated regime** (high `Vth`, low `kw`), a second **independent** search was run with the **fixed, activity-gated, direction-agnostic coordination score** and **Stage-A sampling concentrated in the live regime** (`Vth∈[8,20]`, `kw∈[1,4.5]`, `env_amp∈[1,12]`, `prop_gain∈[1,15]`; other params full-range), at a **longer duration (70 vs 40)** so any slowly-forming wave has several undulation cycles to express. **75,600 evaluations, ~460 s.** Result: **0 coordinated crawls**, and the incoherence is if anything *clearer* at the longer window:

- **max `tw_cons` = 0.0575 anywhere** (even lower than the full-box 0.107 — the longer window removes short-window spurious coherence). Coordination needs > 0.5.
- 123 live worms; **min body-waves among them = 4.1** (never ≈ 1–1.5).
- The **best behaviourally-closest live candidate** of all **161,200** evaluated sets (both searches) still **buckles**:

| metric | best candidate | D1 real-worm target | pass? |
|---|---|---|---|
| body-waves | **4.14** | ≈ 1–1.5 (single wave) | ✗ |
| wavelength | **0.24 BL** | ≈ 0.65 BL (⅔ BL) | ✗ |
| traveling-wave consistency | **0.012** (max anywhere 0.11) | high (> 0.5) | ✗ |
| dorsoventral alternation (drive amp) | **0.026** (weak) | strong anti-phase | ✗ |
| net translation | 0.156 BL (incoherent) | coordinated forward | ✗ |
| undulation freq. | 0.043 cyc / time-unit | → 0.30 Hz after calibration | n/a (no stable wave) |

(The *largest*-displacement live worm moves 13.3 BL but with `tw_cons` = 0.011 — a **drag artifact of asymmetric high-spatial-frequency buckling**, not a coordinated crawl. Because no stable traveling wave forms, the Hz / mm·s time-calibration is moot — there is no coherent gait to calibrate. Params of the best candidate: `Gl=0.029, gsyn_exc=0.45, gsyn_inh=2.15, ggap=0.98, Vth=13.6, kw=1.22, env_amp=10.2, prop_gain=6.2, prop_sign=−1, prop_phase=+2.5`.)

### 3.3 Verdict — **honest NEGATIVE; M4 (behaviour) NOT met**

**No parameter set in the D2 3-P-gap space produces a coordinated forward crawl.** Across **161,200 GPU evaluations** spanning the full 10-parameter box and a dense live-regime resample, the **maximum traveling-wave consistency reached anywhere was ≤ 0.11** (coordination requires > 0.5), and it has **≈ zero correlation with every one of the 10 fitted parameters** — i.e. **no direction in this parameter space increases wave coherence.** The measured connectome, driven through the measured NMJ map by the coarse DB/VB proprioceptive tiling into the overdamped body with an **instantaneous** muscle→curvature map, either goes silent, saturates into dorsoventral co-contraction, or produces **incoherent high-spatial-frequency buckling** — for all settings of excitability, cross-inhibition, gap-junction balance, and proprioceptive gain/sign/phase.

**Interpretation (the valid, important negative).** This is exactly the outcome `D2 §2.7 / §3.2` anticipated as a *possibility*: if the P-class operating-point / inhibition / proprioception fixes leave a **residual high-spatial-frequency artifact**, the failure is **not purely these parameters**, and the next step is the **lowest-cost deferred M-item: muscle-activation dynamics** (a muscle-calcium / length–tension temporal low-pass; **Boyle-2012-warranted**, body-side, ~1 ODE — `D2 §2.7`, `B7`). A temporal low-pass is precisely the mechanism that would **attenuate the high-spatial-frequency buckling** that dominates here and is **absent** from the A3 instantaneous muscle map (`A3`/`D2 §0`). The A3 body was independently verified to crawl under an *imposed* coordinated wave, so the bottleneck is the **drive remaining spatially incoherent**, which muscle low-pass + (possibly) a finer, measured proprioceptive stretch map (`D2 §3.3`, currently index-tiled, not synapse-level) are the warranted next additions.

**What this is NOT.** It is **not** a license for an unbounded parameter search — the search is terminated at its stated bounded budget with a decisive, parameter-uncorrelated negative. It is **not** a claim that the connectome *cannot* crawl in principle (Izquierdo–Beer 2018 evolve a crawl from the motor connectome — but with a **richer muscle/body model and per-class physiology**, i.e. beyond these 10 scalars). And a crawl, had one been found, would have been **M4 behaviour, not M5 neural reconstruction**.

**M4 status: NOT met (behavioural negative, preserved and honest).** The deliverable escalates to the evidence-gated D2 M-item (muscle-activation dynamics), not to more parameter search.

---

## 4. Honesty footer

A crawling parameter set, had one been found, would be **M4 progress on BEHAVIOUR only** — a legitimate milestone, but **not** a validated neural reconstruction (M5, locked, sibling-owned; never touched here). Multiple parameter sets reproducing one gait would be carried as an **ensemble** (identifiability; `D1 §1.2`), never a single point. The connectome here is the Cook-2019 **reference**, not an imaged animal; every fitted parameter remains `[INFERRED]`. Fitting the engineering model to behaviour does not make the wiring parameters biologically correct. No data committed; no outreach/purchase.
