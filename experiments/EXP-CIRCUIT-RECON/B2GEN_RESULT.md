# B2-GENERALIZE — RESULT: DOES-NOT-GENERALIZE (preserved negative)

Finalized by supervisor from the committed `b2gen_results.json` (primary complete; executing agent stalled-with-results on the non-claim-bearing secondary arm — per directive, finalized without recompute). Frozen design/manifest/scorer = commit `2b623c4` (review-cleared `b03e3da`); all-active + AdEx-LS models reused verbatim (zero refit); ramp genuinely withheld from BOTH model classes (Allen all-active provenance verified: long-square-only objective).

## Question
Does the CONFIRMED all-active model-class advantage (B1b, frozen-noise spike timing) GENERALIZE out-of-protocol — does the all-active model predict the WITHHELD ramp's dynamic rheobase better than the reduced AdEx-LS, in a way that reflects genuine cross-protocol dynamic accommodation rather than a re-measure of excitability?

## PRIMARY (non-Htr3a excitability-primary subgroup, n=9; cell-bootstrap, seed 20261127)
| metric | mean | 95% CI | CI-sep >0 | n_pos |
|---|---|---|---|---|
| **Δerr** (err[AdEx-LS] − err[all-active], ramp rheobase) | **+38.2 pA** | [+5.9, +82.2] | yes | 6/9 |
| **static-step-rheobase beat (MANDATORY gate)** | **−2.4 pA** | [−13.9, +10.1] | **NO** | 3/9 |

**VERDICT: DOES-NOT-GENERALIZE.** The all-active model does predict ramp rheobase with lower error than AdEx-LS (Δerr CI-separated) — BUT it **fails the mandatory static-step-rheobase gate** (not CI-separated, mean negative), fails the ≥⌈0.7·9⌉=7 positive-count clause (only 6/9), and fails leave-one-out robustness on a dominant-shift cell (both dominant-cell drops leave static-beat non-separated).

## Interpretation (the gate did its job)
The design review (`b03e3da`) flagged that the raw ramp-rheobase Δerr is **largely an absolute-rheobase / excitability re-measure** (B1's lesson), and that the static-step-rheobase CI-separated beat is what converts it into a genuine **dynamic-accommodation generalization** test. That gate **fails**: once you require the all-active model to predict the ramp−step accommodation SHIFT (not just absolute rheobase), the advantage vanishes. So the confirmed model-class reconstruction advantage is **PROTOCOL-SPECIFIC (frozen-noise spike timing)** and does **not** generalize to the ramp dynamic-accommodation regime beyond excitability.

## Honest scope / dual-negative reading (pre-registered)
- A negative here is ambiguous between "advantage is protocol-specific" and "high-signal cells absent": the two Pvalb cells that most carried the confirmed noise result (330080937 +0.599, 333785935 +0.315) are excluded data-only for 0 ramp spikes. Reported as pre-registered.
- Stratified: accommodation-strong cells (|shift|≥20pA, n=4) Δerr +67 CI[+8,+149] but static-beat still not separated ([−1.2,+27.6]); weak cells negative. 2/9 below MDE.
- SECONDARY A (own vs within-type donor all-active) was NOT completed (donor sims partial, scorer returned empty); it is non-claim-bearing (pre-registered expectation own≈donor) and does not affect the primary verdict.

## Bearing on the confirmed positive
This BOUNDS, does not weaken, `CLM-NEURON-ALLACTIVE-RECON-CONFIRMED`: the all-active model-class advantage is real for held-out frozen-noise timing but is **protocol-specific**, not a general cross-protocol reconstruction capability. Consistent with the campaign conclusion: richer biophysics reconstructs TYPE/dynamics in-regime, not individual/generalized structure.
