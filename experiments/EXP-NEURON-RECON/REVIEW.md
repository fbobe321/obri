# EXP-NEURON-RECON (B1) — independent design review: **GO** (build harness-validation pilot)

Independent adversarial review of `DESIGN.md` (2026-11-27). Verdict: **GO** to build the pilot.
Distinctness SOUND (genuinely distinct from exhausted M2 feature-match / M3-E2 identifiability;
the Prinz/Marder forward-well-posed-vs-inverse-ill-posed argument is correct). Leakage discipline,
population-template (A1-gated), and metric/MDE/scope all SOUND. All concerns are **pre-registration
specifics**, not design flaws.

## MUST pre-register BEFORE any fit (pilot), per the review:
1. **Frozen per-cell/per-split sweep manifest with explicit sweep IDs**: (a) Split-C test-noise
   seed-DISJOINT from fit-noise (fit Noise1 → predict Noise2; never score a noise seed used in fit);
   (b) Split-A no amplitude overlap (fit ≤+150 pA, test ≥+190 pA — a real gap); (c) list all
   fit-only normalization/reliability constants.
2. **Per-split MDE from the MATCHING protocol's HELD-OUT repeats** (noise-repeats for Split C,
   Long-Square repeats for Split A), each with a **CI on the reliability ceiling** (not a point
   estimate) — NO pooling across protocol classes. Note the Split-A ceiling is a mid-range
   extrapolation (held-out high amplitudes have no repeats).
3. **Correct the stale §4 amplitude labels to the REAL values** before freezing: Noise ≈348/354 pA
   (488) and ≈394/401 pA (531) — NOT "~147/166"; Ramp ≈800 pA, Ramp-to-Rheobase ≈644 pA. (Sweep
   COUNTS in §4 are all verified correct; only these amplitude labels were wrong.)
4. **Confirm the shipped Allen GLIF runs on both held cells** before freezing the baseline; keep the
   all-active ceiling explicitly A1-gated (neither held HUMAN cell ships all-active; mouse cell
   333604946 does — an A1 ceiling candidate).
5. **State explicitly**: the transplant uses identical pipeline / fit-budget / observation model
   (only donor params differ); **suprathreshold Vm-amplitude is NOT a pass/fail channel** (inherits
   the M2 ceiling — primary = spike TIMING Γ; Vm RMSE only on subthreshold/between-spike segments).

## Reserved for the A1-corpus claim stage (NOT promotable from the 2-cell pilot):
Statistically-powered population-median template (held cell excluded), **within-TYPE transplants**
(so the control isolates individual-vs-type, not layer/subtype), cross-cell CIs, and the all-active
ceiling baseline. The 2 held cells are HUMAN with no all-active model → the 2-cell run is
**harness-validation + MDE freeze ONLY**, no individual-specificity result promotable.

**Status:** GO to BUILD the pilot (2 held cells). The individual-vs-population CLAIM is A1-gated
(30-cell mouse all-active corpus, acquisition launched). Script review before promoting any claim.
