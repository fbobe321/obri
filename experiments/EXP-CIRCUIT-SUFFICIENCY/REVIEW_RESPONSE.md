# EXP-CIRCUIT-SUFFICIENCY — design review response (2026-11-26)

**Design review verdict: CHANGES-REQUIRED** (design is disciplined; 3 interpretation-confounding gaps would corrupt the H3/f* headline). Recommendation: **run the PILOT ONLY; do NOT commit the 200–400 GPU-h full sweep** until the pilot clears fixes #1–#3 and shows a matched-model smart-vs-random separation. These fixes are **BINDING** on the harness build (gate-2) and the pilot:

| # | Fix (binding) |
|---|---|
| 1 (highest) | **Enforce the selection-leakage firewall in CODE** — a hard API boundary + unit test proving S1/S3/S4/S5/S6 selection inputs are a strict subset of {priors, measured values, TRAIN perturbation responses}; NEVER θ* params or TEST responses. S2/S4-oracle labeled biologically-unavailable ceilings only. Without this, a smart strategy silently touching θ* manufactures the whole result. |
| 2 | **Mismatch-capacity floor (unblocks H3)** — pre-register A_mismatch(f=100%) ≥ T; family-pairs failing it are UNINTERPRETABLE for H3 and reported separately (not pooled). Otherwise "advantage collapses under mismatch" confounds with "mismatched family can't express the function at all." Also report where each pair sits on the mild↔severe mismatch spectrum. |
| 3 | **f\* anchored to ABSOLUTE accuracy** (or the MATCHED f=100 ceiling), not 90% of the same strategy/model's own (possibly depressed) ceiling. Always report absolute A beside f*. |
| 4 | **Name the inverse crime** — MATCHED = inverse-crime UPPER BOUND; MISMATCHED must differ in integrator/timestep/discretization (not only model family); TEST perturbation TYPES (not just seeds) disjoint from TRAIN. |
| 5 | **Equalize the final-reconstruction FIT budget** (same gradient steps, same TRAIN data) across all strategies; only SELECTION differs. S5/S6 must not accrue extra Mode-FIT steps. |
| 6 | **Multiplicity** — pre-register a multiple-comparison correction (2 arch × 2 model × ≤6 endpoints × 10 f × noise = many beyond-CI tests). |
Honesty (§8) + synthetic≠bio caveats: PASS. Compute estimate: order-of-magnitude, Mode-FIT-dominated, unvalidated → pilot measures real convergence.

## Pilot-first plan (binding)
Before any full sweep, the PILOT (ARCH-CPG coarse, ~10–20 GPU-h) must:
(a) **verify the mismatch-capacity gate** (#2) — does the mismatched model reach the floor at f=100%?
(b) **confirm ANY smart-vs-random separation exists under optimistic MATCHED** — if none, the full sweep is pointless (reduced design answers H1–H3);
(c) **measure real Mode-FIT convergence / sim-count** to firm the compute estimate.
Only commit to the full 200–400 GPU-h sweep if the pilot clears #1–#3 AND shows a matched-model advantage. Otherwise a reduced design (drop ARCH-SNN, fewer seeds) answers H1–H3.

## Status
Simulator core (Agent C) building in parallel (reversible scaffolding; no consequential run). Next: on simulators ready → build the measurement-budget harness WITH the #1 firewall + #2 gate + #4/#5 fairness → independent SCRIPT review of the harness → PILOT on the fleet via `fleet_runner` → evaluate → owner decision on the full sweep.
