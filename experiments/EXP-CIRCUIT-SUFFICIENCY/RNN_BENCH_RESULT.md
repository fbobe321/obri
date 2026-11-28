# ARCH-RNN Benchmark — Capacity, Null & H3-Preview Result

**SYNTHETIC / NOT BIOLOGICAL.** Constructed rate-RNN test objects with known true weights
W = θ*. No biological claim. Engineering-feasibility only. **No ORKB promotion** — this is a
synthetic result and needs independent review first.

- Experiment: EXP-CIRCUIT-SUFFICIENCY (F2), ARCH-RNN branch.
- Binding spec: `DESIGN_RNN.md`, especially **REV2 (2026-11-27)**. All gates anchored to the
  **prior-only null S0**, NOT the wrong-circuit null.
- Operating point: **decision regime, gain=1.5, N=100** (as pre-registered in REV2).
- Code: `rnn_bench.py` (self-contained, bounded). Reuses read-only: `sim_rnn` (ground truth),
  `firewall.build_context` (firewall-gated selection), and the fixed-point integrator / choice
  readout approach of `_rnn_oppoint_probe{,2}.py`. Did not modify
  `sim_rnn.py`/`firewall.py`/`reconstruct.py`/`harness.py`.
- Run: B=64 circuits/seed, K_train=32, K_test=48 (disjoint seeds), amp=2.0, FIT_STEPS=150,
  FIT_FP=120, lr=0.05, seeds {0,1,2}. **Total GPU wall-time 5.74 min** (single GPU, cuda:0).

## Setup (what is measured vs known)

- **MEASURED / WITHHELD quantity = recurrent W magnitudes of existing edges only** (θ* = |W| on
  `mask>0`). **Known structurally:** Dale sign, mask, w_out, W_in, b. (W_in is unused: the net is
  driven by an external per-neuron input **battery** `I_ext`, per REV2, since `sim_rnn.forward`
  supports only a single scalar W_in direction.)
- **Dynamics:** `τ dx/dt = -x + (W@r) + I_ext + b`, integrated to a fixed point (400 steps, dt=1).
  **matched** model: `r=tanh(x)`, τ=10 (= truth). **mismatched** model (pre-registered REV2
  capacity-adequate mismatch): `r=tanh(0.6·x)`, τ×1.5. **Review correction (2026-11-27):** τ is
  VACUOUS at the fixed point (it cancels: x*=W·r+I+b; integration is fully converged), verified
  empirically (mismatched f=100 identical to 4dp for τ=10 vs τ=15). So the effective mismatch is
  **slope-only** (k=0.6 within the same tanh family) — even MILDER / more inverse-crime-adjacent
  than "slope+τ" implies. The capacity result stands but is honestly a mild mismatch. The retired
  linearized `r=x` variant is NOT used.
- **Prior** (for S0 / prior-fill): prior magnitude = per-circuit `mean(|W|)` over existing edges;
  prior W = `sign · mask · that mean`.
- **Reconstruction (Mode-FIT, EQUAL budget across strategies):** reveal the selected edges' true
  magnitudes (fixed); gradient-descend the UNMEASURED existing-edge magnitudes (softplus, ≥0,
  Dale sign fixed) to minimize TRAIN fixed-point-activity MSE under the chosen forward model.
  Identical FIT_STEPS / lr / FIT_FP / battery for every strategy — only the measured subset differs.
- **Strategies:** S0 (measure nothing), S1 (random subset of existing edges, seeded), S4
  (functional sensitivity — see note), S2 (oracle ceiling, biologically unavailable). Budget
  fraction f = fraction of existing edges measured.

## Integrity checks (both pass on all 3 seeds)

- **f=0 no-leak assertion** (CPG `_null_check` analog): at f=0, S0 and S4 produce identical
  selection masks (both empty) AND identical Mode-FIT reconstruction inputs → **PASS**.
- **Firewall:** a non-oracle `SelectionContext` raises `FirewallViolation` on `get_theta_star()`,
  and S4's accessed set ⊆ permitted (priors, train_responses, structure, …) → **PASS**. S4 never
  reads θ* or the TEST battery; only S2-oracle reads θ* (and is labeled biologically unavailable).
- Per-seed true-dynamics sanity: convergence = 1.00; TEST true-choice base rate ≈ 0.49–0.52
  (well balanced); n_valid = 64/64 (no input-invariant circuits dropped at this operating point).

## Results (A_choice over valid circuits; mean [95% circuit-bootstrap CI]; pooled 3 seeds)

### Core / S0-anchored endpoints

| Endpoint | A_choice [95% CI] |
|---|---|
| (1) matched f=100 (ceiling) | **1.000 [1.000, 1.000]** |
| (2) mismatched f=100 (CAPACITY) | **0.924 [0.919, 0.930]** |
| (3) S0 prior-fill, matched | 0.824 [0.816, 0.833] |
| (3) S0 prior-fill, mismatched | 0.834 [0.826, 0.841] |
| (3) S0 Mode-FIT f=0, matched | 0.895 [0.888, 0.901] |
| **(3) S0 Mode-FIT f=0, mismatched (BINDING NULL)** | **0.865 [0.858, 0.872]** |
| (4) wrong-circuit derangement null | **0.502 [0.490, 0.513]** |

### H3 preview (MISMATCHED model; margin = S4 − S1, paired per-circuit)

Binding null S0(Mode-FIT, mismatched) = **0.865**.

| f | n_meas | S1 random | S4 smart | S2 oracle | margin S4−S1 [95% CI] | CI excl 0? | S4 > S0? |
|---|---|---|---|---|---|---|---|
| 0.10 | 198 | 0.870 [0.863,0.877] | 0.878 [0.871,0.884] | 0.875 [0.868,0.881] | **+0.008 [0.002, 0.013]** | yes | yes |
| 0.25 | 495 | 0.884 [0.877,0.891] | 0.885 [0.879,0.892] | 0.889 [0.882,0.895] | +0.001 [−0.005, 0.007] | no | yes |
| 0.50 | 989 | 0.899 [0.892,0.905] | 0.900 [0.894,0.906] | 0.903 [0.897,0.909] | +0.001 [−0.005, 0.007] | no | yes |

### H5 — per-connection magnitude error (reported SEPARATELY from A)

| Cell | magnitude rel-error | A_choice |
|---|---|---|
| S0 Mode-FIT f=0 (mismatched) | 0.596 | 0.865 |
| f=0.10 S4 | 0.539 | 0.878 |
| f=0.25 S4 | 0.455 | 0.885 |
| f=0.50 S4 | 0.317 | 0.900 |

Per-connection weight error stays **large (0.32–0.60)** while A_choice is **high (0.87–0.90)** →
clean **H5 dissociation**: the categorical choice function reconstructs well before the individual
connection magnitudes are recovered.

## Verdicts (pre-registered gates, S0-anchored — honest)

**(i) Is the metric discriminative (null ≈ 0.5)? — YES.**
The wrong-circuit derangement null = **0.502 [0.490, 0.513]**, tight on 0.5. The ARCH-RNN choice
metric does **not** repeat the ARCH-CPG failure (where a wrong-circuit null scored 0.77–0.91, above
the reconstruction). Null-separability is achieved by construction, as REV2 intended.

**(ii) Is the mismatch capacity-adequate vs S0? — YES.**
mismatched f=100 = **0.924 [0.919, 0.930]** is CI-separated **above** the binding null
S0(mismatched) = **0.865**. Revealing all true recurrent magnitudes, even under a structurally
wrong forward model (slope-only mismatch, k=0.6; τ is vacuous at the fixed point — see Setup), buys a
real, CI-separated improvement over measuring nothing. The mismatch carries functional information
about the choice. Honest caveat (review): the mismatch is MILD (slope-only), so capacity-adequacy
here is a modest claim, not a severe-mismatch result.

**(iii) H3 preview — does smart selection beat random under mismatch, above S0? — ESSENTIALLY
NULL / at most a marginal, budget-specific effect.**
The ONLY budget where the S4−S1 margin's CI excludes 0 is **f=0.10 (+0.008 [0.002, 0.013])** — a
tiny effect inside the narrow viable band. At **f=0.25 and f=0.50 smart ≈ random** (margins +0.001,
CIs include 0). The S2-oracle ceiling is likewise barely above random (≤ +0.006). An automated
"positive at ≥1 budget" flag fires on that 0.008, but it is **not a robust positive**: it does not
persist across budgets, the magnitude is within sampling-scale of the band, and the smart advantage
vanishes exactly where more edges are measured. **Honest reading: smart selection does not
meaningfully beat random here.** Per the pre-registered spec, a null H3 preview is a **valid and
important** result.

## Interpretation and caveats (no over-claim)

- **The viable band is NARROW** (1 − S0 ≈ **0.14**) and **the mismatch is MILD**
  (inverse-crime-adjacent: same tanh family, only slope/tau perturbed). Both were flagged up front
  in REV2. Conclusions must be read inside that narrow, mild-mismatch regime.
- **The dominant, robust finding is cross-architecture convergence:** the *coarse* function is
  largely **robust to per-connection recurrent weights**. A zero-measurement Mode-FIT to TRAIN
  activity (S0) already reaches A=0.865 under mismatch; measuring 50% of edges only adds ~0.035
  (to 0.900), and *which* edges you measure (smart vs random) is immaterial at f≥0.25. This mirrors
  the ARCH-CPG result (rhythm robust to per-connection weights) — a substantive partial answer to
  the sufficiency question: for these architectures the categorical/coarse function is
  recoverable from functional data + structure largely independent of the detailed weights.
- **This does not close H3 by itself.** It is a bounded capacity+null+preview benchmark, not the
  full pilot. The capacity gate and the null are clean; the smart-vs-random signal is at best
  marginal in this narrow band. A scale decision (larger N, more budgets, a *harder* operating
  point with a wider band, or a more severe mismatch) remains **owner-gated**, and the pilot would
  need a scientifically meaningful, null-separated smart−random effect first.
- **No ORKB promotion** (synthetic; needs independent review). Label SYNTHETIC / engineering
  feasibility throughout.

## Spec ambiguities resolved (and how)

1. **S4 "finite-difference" sensitivity.** A literal per-edge finite difference (~2000 existing
   edges × a fixed-point solve each) is not bounded. I used the **analytic finite-difference
   limit**: one autograd backward of a cheap choice-margin energy summary w.r.t. each edge
   magnitude, **computed on the PRIOR-model circuit** (never θ*). This is the exact local-sensitivity
   that finite difference estimates, is firewall-clean, and keeps runtime bounded. (S2-oracle uses
   the identical computation on the true magnitudes.)
2. **Definition of the binding null S0.** The REV2 anchor (≈0.82) is prior-fill with no fit. The
   strategy comparison (S1/S4) is Mode-FIT, so the apples-to-apples floor is **S0 = f=0 Mode-FIT**
   (fit ALL magnitudes to TRAIN). I report BOTH; I use **S0 = f=0 Mode-FIT mismatched = 0.865** as
   the binding null for the H3 comparison (strictly harder than the 0.834 prior-fill value), and
   report prior-fill alongside. The capacity and H3 verdicts are both evaluated against this harder
   null, so they are conservative.
3. **Fit target.** TRAIN loss = MSE on fixed-point **activity** `tanh(x*)` across the TRAIN battery
   (the spec permits activity or choice-margin); activity is the richer signal.
4. **Edge-flattened firewall representation.** `firewall.build_context` expects a CPG-style
   `extracted/measured` edge layout; I map the RNN's [B,N,N] weight matrix to E=N·N candidate edges
   (exists = mask) so selection routes through the real firewall boundary, then map the selected
   mask back to [B,N,N] for the fit. No change to `firewall.py`.

## Supervisor finalize-audit (2026-11-27): heuristic-robustness of the H3 null

The benchmark's H3 preview used FD-sensitivity (S4) + sensitivity-oracle (S2), both ≈ random.
To test whether the null is an artifact of that one heuristic, I added the most intuitive
alternative — **measure the largest-|W| edges** (an oracle-STRUCTURAL "measure the strong
connections" strategy; biologically-unavailable in the same sense as S2, but a realistic
noisy version = structural magnitude proxies e.g. synapse size) — reusing the benchmark
machinery (`_rnn_audit.py`), mismatched model, f=0.25, seeds 0/1/2:

| seed | random | largest-\|W\| | margin [±95%] |
|---|---|---|---|
| 0 | 0.875 | 0.887 | +0.0120 ±0.0099 |
| 1 | 0.870 | 0.883 | +0.0127 ±0.0089 |
| 2 | 0.872 | 0.893 | +0.0215 ±0.0084 |

**Refined H3 verdict:** NOT a pure null. Intelligent selection by weight MAGNITUDE yields a
**small but consistent benefit (~1–2% choice accuracy, oracle-structural upper bound)** — a bit
more than FD-sensitivity (~0–0.8%). The effect is small because the coarse function is largely
weight-robust (S0 f=0 Mode-FIT already 0.865; measuring 50% adds only ~0.035). **Honest reading:**
in this synthetic RNN, intelligent measurement selection reduces the per-connection measurement
burden *marginally, not substantially*, for coarse function; magnitude-based selection (the kind a
structural size prior could approximate) is the component that helps. Still SYNTHETIC, narrow band,
mild mismatch; needs independent review; no ORKB promotion.
