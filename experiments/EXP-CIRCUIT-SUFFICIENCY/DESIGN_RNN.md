# EXP-CIRCUIT-SUFFICIENCY — ARCH-RNN design (F2 branch 2, owner GO 2026-11-27)

**SYNTHETIC / NOT BIOLOGICAL.** Constructed test objects with known true weights W=θ*.

## Why this branch exists
The ARCH-CPG branch reached an honest boundary: no structurally-mismatched model could
reconstruct a stiff conductance-CPG's *specific* rhythm (only generic oscillation), and the
functional metric was non-discriminative (a wrong-circuit null scored 0.77–0.91, ABOVE the
reconstruction) — see `BENCHMARK_VALIDATION_2026-11-27.md` (retracted) + `_null_check.py`.
Owner decision: answer H3 on **ARCH-RNN**, where (a) a reduced/linear model can plausibly
reach capacity and (b) the function (categorical **choice**) has a **clean chance null (0.5)**,
so the metric is null-separable *by construction*. This design bakes the null test in from the
start — it is the primary defense against repeating the CPG metric failure.

## The question (H3, unchanged)
Does **intelligent selection** of which synaptic weights to measure improve functional
reconstruction of a circuit **more than random selection**, and does that advantage **survive
model mismatch** (reconstructing with a forward model structurally different from the truth)?
Sub-questions: H2 smart>random (any model); H3 advantage survives mismatch (headline);
H5 function reconstructs before parameters (A high while per-edge weight error still large).

## 1. Ground truth (θ*) — reuse `sim_rnn.py` (already built + validated)
Rate RNN: `τ dx/dt = -x + g·(W r) + W_in u + b`, `r=tanh(x)`, τ=10ms. Validated self-test:
decision regime converges 100% & choice separates 100%; chaotic diverges 87.5%.
- **PRIMARY regime = "decision"** (sub-critical gain 0.85, E-dominant Dale): relaxes to an
  input-dependent stable fixed point; **function = the categorical choice `sign(w_out·tanh(x*))`
  as a function of the input `u`**. Clean, binary, chance=0.5.
- **SECONDARY regime = "chaotic"** (gain 6.0, balanced Dale): function = trajectory statistics
  (traj_var, finite-time divergence rate). Harder, continuous; run only if decision passes, as a
  generality check. Its null is a shuffle null (below).
- Measurable units = the existing edges of W (`mask`). θ*=W magnitudes. Dale **sign is known
  structurally** (connectome+cell-type analogue); **magnitude is the measured/unmeasured quantity.**
- N: pilot **N=50** (cost), design allows N∈{50,100}. B circuits per cell. Sparsity 0.2.

## 2. Priors, measurement, reconstruction (mirror the reviewed CPG harness discipline)
- **Prior** for an unmeasured edge = Dale-sign-consistent **prior magnitude mean** (sign known;
  magnitude = lognormal prior mean). Measured edges reveal θ* magnitude (+ optional SynPhys-like
  multiplicative noise, default none for the capacity/pilot).
- **Mode-FIT:** gradient-descend the UNMEASURED edge magnitudes to a **TRAIN functional target**
  under the chosen forward model. TRAIN = network response to a TRAIN input battery (input
  directions `U_train`, seed SEED_TRAIN). **Measured edges are fixed; only unmeasured free.**
- **Budget parity (FIX #5):** identical FitConfig (n_fit_steps, lr, T_fit, input battery) for
  EVERY strategy. Only the SELECTED subset differs.

## 3. Models
- **MATCHED (inverse-crime UPPER BOUND):** same tanh rate dynamics, same τ, same g. Reveal all
  edges at f=100 → exact θ* → A→1. (Sanity ceiling; not a mismatch claim.)
- **MISMATCHED (meaningful + must be capacity-adequate):** structurally different forward model,
  reconstructing the SAME choice function. Pre-registered candidates, in order of preference:
  1. **Linearized-rate mismatch**: `r=x` (drop the tanh saturation) — dynamics `τ dx/dt =
     -x + g(W x)+W_in u+b`, fixed point `x*=(I-gW)^{-1}W_in u` (closed form), choice
     `sign(w_out·x*)`. A genuine structural mismatch (no saturation, different fixed-point
     geometry) that can still get many inputs' choice right where the true net is near-linear.
  2. **Different-nonlinearity mismatch** (fallback if (1) is too severe OR a trivial inverse):
     `r=tanh(k·x)` with wrong slope k (e.g. 0.5) + different τ. Milder; still structural.
  The mismatch is FIXED before the pilot by the capacity benchmark (§5), not chosen to flatter.
  It is allowed a small number of global nuisance knobs (e.g. an output-gain/offset on w_out),
  equalized across strategies, analogous to the CPG rc knobs — declared up front.

## 4. Metric — **null-separable by construction** (the core fix)
**Primary endpoint (decision regime):** over a **held-out TEST input battery** `U_test`
(K≥16 input directions, disjoint seeds/directions from TRAIN), compute the true choice vector
`c_true∈{±1}^K` and the reconstruction's choice vector `c_rec`. Per circuit:
`A_choice = mean_k[ c_rec==c_true ]` ∈ [0,1], chance = 0.5.
**Report A as null-corrected effect size**, with THREE nulls computed every run (reusing the
`_null_check.py` methodology):
- **wrong-circuit null**: score `c_rec(circuit i)` vs `c_true(circuit j≠i)` (derangement) →
  must be ≈0.5. This is the guard the CPG metric lacked.
- **prior-only null (S0)**: reconstruction from priors with zero measurement.
- **sign-shuffle null**: shuffle which inputs map to which choice.
**Gates use SEPARATION, not an absolute floor:**
- capacity-adequate ⟺ mismatched f=100 `A_choice` **exceeds the wrong-circuit null by a
  pre-registered margin** (≥0.75 with binomial/animal-bootstrap CI excluding 0.5 AND excluding
  the null band). An absolute 0.5-anchored floor is meaningless — separation is the test.
- H3 positive ⟺ smart (S4) `A_choice` exceeds random (S1) at matched budget by a margin whose
  CI excludes 0, **under the mismatched model**, with both above the null.
Balance `U_test` so `c_true` is ~50/50 across circuits (avoid a degenerate all-one-choice that
inflates chance); verify and report the true-choice base rate. Exclude/condition on circuits
whose true choice is input-invariant (no function to reconstruct), analogous to "oscillating-GT
only" but done RIGHT (the invariant set is the trivial set).
**Secondary endpoints:** decision — fixed-point location error (continuous, shuffle-nulled);
chaotic — traj_var / divergence-rate agreement vs shuffle null. Reported separately; not the gate.
**Per-connection parameter error** reported SEPARATELY from A (H5 dissociation), as in CPG.

## 5. Execution gates (bounded; each must pass before the next)
1. **DESIGN REVIEW (independent, now):** adversarial review of THIS doc — capacity plan, mismatch
   genuineness, null-separation validity, budget parity, firewall/leakage, termination.
2. **CAPACITY + NULL BENCHMARK (small, CPU/1-GPU):** verify on ≥3 seeds, decision regime:
   (a) matched f=100 A_choice→1; (b) wrong-circuit null ≈0.5 (metric is discriminative);
   (c) mismatched f=100 A_choice ≥0.75 with CI excluding the null (capacity-adequate). If (c)
   fails for BOTH mismatch candidates → **preserve the negative, CLOSE the ARCH-RNN branch**
   (report: RNN mismatch also can't reconstruct → H3 genuinely hard across architectures).
3. **BENCHMARK REVIEW:** independent check of the benchmark numbers before any pilot.
4. **BOUNDED GPU PILOT (fleetq):** sufficiency curve f∈{0,0.1,0.25,0.5,1.0} × {S0,S1,S4,S2-oracle}
   × {matched,mismatched} × 3 seeds × decision regime, matched budget. ~bounded GPU-h (estimate
   in the pilot spec; NOT the full sweep). Primary readout: null-corrected A_choice(f) curves,
   smart−random margin under mismatch with CIs.
5. **SCALE DECISION = owner-gated.** Do NOT auto-authorize a full sweep; pilot must show a
   scientifically meaningful, null-separated effect first. Chaotic-regime generality arm only if
   decision-regime pilot is positive.

## 6. Leakage protection (reuse `firewall.py`)
Selection routes through `build_context` exactly as the CPG harness: non-oracle strategies
(S0/S1/S3/S4/S5/S6) get priors + TRAIN responses + structure (Dale sign, mask) via accessors;
**θ* W-magnitudes and TEST choices are structurally absent** from a SelectionContext. S2 oracle
uses OracleSelectionContext (θ*), HARD-LABELED biologically_unavailable. Verify with a test
asserting the RNN selection path cannot read θ* (extend `test_firewall.py`). Fits are TRAIN-only;
TEST battery never seen during selection or fit. Determinism via fixed generators (sim_rnn already
uses seed+999/+7/+3; fit uses a fixed generator + deterministic Adam).

## 7. What success / failure each means (pre-registered, honest)
- **Positive:** smart>random under mismatch, null-separated → intelligent measurement selection
  reduces the per-connection measurement burden for functional reconstruction (the mission-level
  payoff). Bounded, synthetic, an existence result — not a biological claim.
- **Negative (capacity fails):** RNN mismatch also can't reconstruct function → H3 is hard across
  BOTH tested architectures → stronger evidence the "reconstruct function from a subset" program
  faces a real model-mismatch wall; CLOSE F2, preserve the negative. **No ORKB promotion** of a
  synthetic result without independent review; label SYNTHETIC/engineering-feasibility throughout.

## REV2 (2026-11-27) — design-review NO-GO addressed with an EMPIRICAL operating-point probe
Independent review (NO-GO) found the §4 metric carried a RELOCATED trivial baseline: in the
sub-critical decision regime the choice is feed-forward dominated, so **prior-only S0 ≈ 0.74–0.90
is the binding null, NOT the wrong-circuit null (0.5)**, and the linearized mismatch (0.56–0.65)
sits BELOW S0 → capacity-inadequate against the correct null. Empirical probes (`_rnn_oppoint_probe.py`,
`_rnn_oppoint_probe2.py`, decision regime, real K=24 multi-direction battery, 64 circuits) confirm
and resolve it:
- **Gate re-anchoring (BINDING):** every gate is now anchored to the **empirically-measured
  prior-only null S0**, never the wrong-circuit null. Capacity-adequate ⟺ matched-f100 AND
  mismatched-f100 **exceed S0 by a CI-separated margin**. H3 ⟺ smart−random margin with CI
  excluding 0 **above S0**, under the mismatch model.
- **Operating point = gain 1.5** (converges ~0.98; widest weight-dependent band while still a
  clean fixed-point choice). Band (1−S0) ≈ 0.19; weight-dependent fraction ≈ 0.14–0.19.
- **Mismatch model = wrong-slope tanh + wrong τ** (pre-registered: r=tanh(0.6·x), τ×1.5), which
  at f=100 reaches **0.92 > S0 0.82** → capacity-adequate against the correct null (the
  linearized r=x variant is RETIRED — it fails capacity). Honest caveat: this mismatch is milder
  (inverse-crime-adjacent); the capacity benchmark must confirm it is not a trivial reparam
  (compare its f=0/prior behavior and require the band to come from measured weights).
- **Sensitive endpoint = the weight-dependent ("hard") input subset:** primary scoring over the
  full balanced battery AND a reported sub-analysis on inputs where S0 errs (there S0=0 by
  construction, giving the full [0,1] range for smart-vs-random). Requires a LARGER battery
  **K≥48** at gain 1.5 to get enough hard inputs for per-circuit CIs.
- **Multi-direction input (BUILD):** `sim_rnn.forward` currently supports only a single scalar
  `W_in` direction (degenerate: ~11 distinct patterns). The harness must drive the net with an
  external per-neuron input battery (implemented in the probes); fold a `I_ext`-accepting forward
  into the harness (small, additive to sim_rnn, does not change θ*).
- **Pre-register readout/input as KNOWN:** w_out and W_in are structural (connectome+cell-type
  prior analogue); the **measured/withheld quantity is the recurrent W magnitudes only**. Dale
  sign + mask known. This is the clean measured/withheld split the firewall enforces.
- **Selection-cost control (added):** report S4's selection-sim count and add a budget-matched
  random-selection comparison so "smart worth it" is not confounded by extra selection compute.
- **Honest narrowness flag (pre-registered):** the viable band is NARROW (~0.10–0.19). If the
  pilot cannot show smart−random CI-excluding-0 above S0 within it, that is a clean NEGATIVE
  (close F2-RNN, preserve it) — AND note the convergent cross-architecture finding that the
  COARSE function is largely robust to per-connection weights (CPG rhythm + RNN choice both), a
  substantive partial answer to the sufficiency question in its own right.

## Scope ledger (termination)
Single ground-truth family (rate RNN, decision primary), ≤2 pre-declared mismatch models, fixed
budget grid, ≤30 null shuffles, 3 seeds, N≤100. No architecture search, no metric tuning after
seeing H3 results, no unbounded sweep. Chaotic arm and N=100 scale-up are the only pre-authorized
extensions, each gated on a positive prior step.
