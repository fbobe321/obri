# EXP-SYNPHYS-WEIGHTS — independent reviews + response (2026-11-26)

Two independent agents reviewed in parallel per owner GO. Both findings applied (DESIGN rev2).

## A. Design review → CHANGES-REQUIRED (DB verified read-only); fixes applied
| # | Finding (verified) | Fix in rev2 |
|---|---|---|
| 2 (highest) | **Measurement CEILING not computable** — 1 synapse/pair + empty `pulse_response*` → no repeated measurements; `ic_nrmse` is within-trace fit error, not reliability. B1 inference must not hinge on it. | Reframed to a **floor, not ceiling**; primary = absolute R² + R²-vs-null; parameter-fit uncertainty is a labeled lower-bound only; per-edge-necessity language softened; true ceiling = future MEDIUM/FULL-DB extension. |
| 4 | **Individual cell-pair effect non-identifiable** (1 obs/pair = residual). | Removed the pair variance component; residual = pair-biology + measurement, inseparable; partition reported as ordered increments, not causal shares. |
| 1 | leave-pairs-out leaks cells (281 reused pre-cells); leave-experiments-out is safe (cells never cross experiments). | **Leave-experiments-out = SOLE primary CV**; any pair-level view groups by cell. |
| 3 | target sign/zeros/denormals; selection bias (2094/123506 detected). | `log(|amp|)` per E/I; drop 3 zeros, floor denormals; results = **detectable connections only, a LOWER BOUND on the gap**. |
| 6 | mouse→human on cre_type ill-posed (no human cre labels, N≈277). | transfer on **cell_class/E-I/distance/intrinsic** only; human N flagged. |
| 5 | 36% unknown cre; both-ends-labeled =1040. | run on labeled subset; state power limits. |
| 7 | Honesty PASS; soften B1 "per-edge required" (leaned on ceiling). | done. |
**Do-not-run gate:** fixes 1, 2, 4 were blocking → all applied. Remaining = reporting-discipline caveats, in rev2.

## B. Prior-art / novelty review → PARTIALLY NOVEL, leaning ALREADY-ANSWERED-IN-SPIRIT
- The **qualitative** result (cell type sets the reliability/STP regime but leaves large within-type strength residual) is **already published**: Campagnola et al. 2022 *Science* (SynPhys flagship) — "Cell subclasses divide along the variability axis, while the strength axis accounts for significant heterogeneity within the subclass"; Song 2005 / Barbour 2007 lognormal within-type weights (consensus); a 2022 *Commun Biol* deep-learning model already predicts synaptic properties "approaching intrinsic experimental variability."
- **Do NOT claim the direction as novel.** Defensibly-unpublished pieces only: (1) a formal variance-partition R²/ICC on public SynPhys (verify vs Campagnola supplements), (2) the measurement-floor-relative residual split, (3) held-out-by-preparation transfer, (4) the **reconstruction-budget framing** (bits/connection a checkpoint must store beyond cell-type) — ties to OBRI checkpoint/BWSI.
- **Verdict for OBRI:** run it as **"sharper quantification of a known qualitative result + reconstruction-budget input,"** NOT a discovery; it still gives OBRI a concrete number on whether cell-type priors bridge the per-edge gap. Not a Nature claim (owner concurred).

## Position
DESIGN rev2 frozen with all design-review fixes + honest novelty framing. **Still gated:** write the fit/eval script (leave-experiments-out CV, ordered variance partition, labeled-subset, floor-not-ceiling, cell-class transfer) → independent SCRIPT review → run. Expected result: a modest cell-type/biology R² with a large honest residual (consistent with the literature) → reconstruction-budget number.
