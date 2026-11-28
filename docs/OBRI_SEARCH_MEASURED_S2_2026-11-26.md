# OBRI Data-Expansion S2 — Measured-Constrained Adaptive Search: result (director-finalized)

**Date:** 2026-11-26 · Synthetic≠biological; measured L2 priors ≠ per-edge measured values.
**Status:** the search RAN TO COMPLETION on the fleet; the agent (a638e2b8) then hit a **weekly** usage limit (resets Nov 29, 2am CT) before writing the identifiability/mechanism analysis + this doc. Director-finalized from the completed run's headline output (outputs gitignored in `experiments/search/pilot/outputs/`). The identifiability-map + dominant-mechanism detail is **DEFERRED** (not computed) — the headline no-beat result below is complete and load-bearing.

## Setup
Same validated pipeline + real DANDI:001075 + FROZEN 145/29 across-animal split as the all-assumed pilot — ONLY the mechanism priors changed: M1/M3/M6 now bounded to **MEASURED** biophysics (M3 Gl/Vth/C/cell-class — previously fully "BlindGuess"; M1 reversals; M6 conductance), independently-reviewed CLEAR (commit ab420eb, Einh fix applied). Amplitude-Spearman held-out endpoint, L3 gated-locked, 127 candidates, BO+halving, 5 Class-I GPUs (Ada ×4 + RTX8000 .20), leakage-safe, 71.8 s.

## Result (headline, complete)
- **Best held amp-Spearman under MEASURED priors = 0.0921** · all-assumed pilot = 0.0925 · measured-marginal (stimulus-only) = 0.1291.
- **NO combo beats the measured-marginal** (`any_beats=False`). Nothing flagged for review, nothing promoted.
- **0.0921 ≈ 0.0925:** constraining the mechanisms to MEASURED biological ranges did **not** change the best-achievable result.

## Interpretation (the scientific value — honest)
This **STRENGTHENS** the measurement-limited finding rather than changing it: the earlier negative was **not an artifact of over-wide *assumed* priors**. Even when the mechanism-level parameters are bounded to *measured* C. elegans biophysics — including replacing the fully-guessed M3 neuron-dynamics family with measured conductances, resting potentials, and capacitance — **no inferred-structure combination beats the trivial measured-marginal.** The binding gap (measured per-edge functional synaptic efficacy, M4/L3 — worm-data-blocked) stands; measured L2 bounds do not resolve it. This is exactly the campaign's reframing delivering a sharper negative: diverse measured constraints shrink the plausible space without closing the predictive gap, which localizes the remaining uncertainty to the still-unmeasured per-edge functional weights.

## Identifiability detail (COMPLETED 2026-11-26 — run LLM-free via `analyze.py` on the saved S2 outputs, demonstrating decoupled execution)
- **Params stay NON-IDENTIFIABLE even within MEASURED ranges** — e.g. Vth is "absorbed by the fitted sign threshold (threshold↔offset degeneracy)"; measured V_rest bounds don't pin it. Confirms the expected: measured constraints did NOT create an identifiable predictive direction.
- Search efficiency: TPE best 0.0921 (vs LHS 0.0908, seed 0.0625) — optimization works; best 71.4% of marginal, gap 0.037, no beat.
- **Auto-produced ranked "measure-next" (acceptance-criterion #10):** (1) per-edge MEASURED synaptic efficacy (M4-L3 binding gap, worm-blocked) — separates the weight-transform/gsyn families currently rank-degenerate on count-only structure; (2) within-animal repeated optogenetics (H1) — the across-animal ceiling ρ≈0.11 vs intra 0.61 caps ALL inferred combos; (3) a sign-sensitive readout.
- Honesty invariants preserved (synthetic≠biological; across-animal≠individual; calcium≠spikes; scope = linear-propagation inferred class on count-based structure).

## Verdict
**HOLD at S2 — do NOT scale to S3 (large distributed search).** Measured-constraining confirmed (and strengthened) the measurement-limited finding; scaling an inferred search that doesn't beat the baseline *even within measured biology* would be the forbidden filler. The forward path remains **owner-gated measurement** — specifically measured per-edge functional efficacy (the binding gap the whole campaign re-converges on). Round-2 (fold the Wave-2 individual-variation partition + NMJ/GRAB-DA/AWA constraints) and the identifiability detail resume when the weekly limit resets.
