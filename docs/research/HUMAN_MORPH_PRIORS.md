# EXP-HUM09 — H01 cell-class-conditioned neuron priors (H01 → DANDI 000023 transfer)

**Date:** 2026-11-13 · **PRD:** v2.0 · **Status after independent verification:**
**DEGENERATE / UNINFORMATIVE — NOT a valid honest negative.** (See §4.) ·
**Evidence:** none usable — the per-cell parameter fit is non-functional, so the class-vs-pooled
comparison is a vacuous identity rather than a test of cell-class structure.

> **Verifier's banner (read first).** The committed WIP result claimed an *honest negative*:
> H01 cell-class conditioning gives **zero** improvement (`class_effect_mean = 0.0`,
> shuffled-null `p_perm = 1.0`), "consistent with HUM06." **Independent verification refutes that
> interpretation.** The exact-`0.0` effect is **not** a measured tie between a class prior and a
> pooled prior; it is a **trivial identity** caused by a bug in the per-cell fit: `least_squares`
> on an integer spike-count objective has a **zero finite-difference Jacobian** and returns the
> **initial guess `x0` unchanged for every cell**. All transferred priors are therefore the *same*
> vector, so "class" and "pooled" are literally identical by construction. The experiment cannot
> test the hypothesis at all. A null from a broken pipeline is not a negative result. **Do not
> integrate this into the scoreboard as a negative.**

## 1. The question (as designed)

EXP-HUM06 found that *measured per-cell morphology* does not beat an AdEx point model for held-out
same-cell voltage. HUM09 asks a **population-level** question instead: does conditioning the
neuron-ladder **parameter prior** on **cell class** (the structural organizing principle H01
establishes — a dominant excitatory/axon-leaning fraction + an interneuron-leaning minority) improve
prediction of a **new, never-fit cell** vs a class-agnostic **pooled** prior — and is any gain *real
structure* (beats a **shuffled-class** null) rather than just a smaller, more flexible prior pool?

**Honest scope (as written in the code/caveats).** H01 (structure) and DANDI 000023 (function) are
**different specimens**, so H01 supplies only **K** (how many classes) and the **proportions**; the
per-cell class label is a **functional E/I proxy** (AP half-width), *not* an H01 structural label.
Leave-one-cell-out CV: a held-out cell's own fit never predicts it — only its measured passive
(`gL, C, EL`) plus a prior from *other* cells. n = 8 usable cells (human icephys).

- `h01_class_structure.py` → `h01_class_structure.json`: extracts K=6 node classes and a coarse
  myelination-based axon-like vs dendrite/soma-like split (~79% / ~21%). This part is fine and is
  used only to motivate K=2 and the ~2/3:1/3 split fraction (HUM09 hardcodes `frac_inhib_like=0.33`).
- `run_hum09.py`: loads 8 cells, assigns K=2 classes by AP half-width (narrowest ⅓ → "inhib-like"),
  fits AdEx(6) + LIF(3) spiking params per cell, then does leave-one-cell-out transfer with a pooled
  prior vs a same-class prior, a bootstrap over cells, and a shuffled-class permutation null.

## 2. What the committed result reported

`result_hum09.json` (n=8; 3 class-0 "inhib-like" / 5 class-1 "excit-like"):

| model | pooled median sub-RMSE | class median sub-RMSE | `class_effect_mean` (sub-RMSE) | shuffled-null `p_perm` |
|-------|------------------------|-----------------------|--------------------------------|------------------------|
| AdEx  | 5.767 mV | 5.767 mV | **0.0** | **1.0** |
| LIF   | 5.592 mV | 5.592 mV | **0.0** (corr −0.0001) | **1.0** |

Every per-cell `pooled` and `class` metric block is identical (bar one ~1e-4 corr wobble on one LIF
cell). The WIP verdict read this as "class conditioning does not help — honest negative."

## 3. Independent verification (re-ran locally)

Re-ran `run_hum09.py` and instrumented the fit on the project `.venv`. Findings:

1. **All per-cell fits are identical and equal the initial guess.** For all 8 cells,
   `adex_rel = [20.0, 0.0, 2.0, 1.0, 40.0, 100.0]` and `lif_rel = [20.0, 0.0, 3.0]` — i.e. exactly
   `x0`. Cross-cell parameter range (max−min) is **0.0** on every parameter.
2. **Therefore every prior is the same vector.** For each held-out cell, the max absolute difference
   between the class prior (mean over same-class donors) and the pooled prior (mean over all other
   donors) is **0.0000**. "class" and "pooled" are the identical `x0` → `class_effect ≡ 0.0`,
   `p_perm ≡ 1.0`. These are **definitional identities, not measurements**.
3. **`x0` is not the optimum — the optimizer never moved.** `least_squares` returns at `nfev = 2`,
   `status = 1` (gtol), with a **finite-difference Jacobian of all zeros**. The spike-count residual
   `len(sim(x)) − nbio` is **piecewise-constant** in the parameters, so the default finite-difference
   step does not change the integer spike count → zero gradient → immediate "convergence" at `x0`.
   A manual threshold scan on cell 685740095 (nbio `[1,1,1,3,7,11]`) shows the spike-count SSE falling
   monotonically from 462,604 (vth=EL+2) to 12,956 (vth=EL+40) — the real optimum is far from `x0`
   (EL+20), confirming the fit failed rather than that `x0` happened to be best.

**Root cause:** gradient-based least-squares cannot optimize an integer spike-count objective. The
per-cell spiking-parameter fit is a no-op; every cell collapses to the same point model. This would
produce `class_effect = 0.0` for *any* number of cells and *any* class scheme — it says nothing
about cell-class structure.

## 4. Verdict and honest evidence level

**VERDICT: REFUTED as an honest negative → DEGENERATE / UNINFORMATIVE.** The experiment does not
test "does cell-class conditioning help," because its fitting step makes every cell's prior
identical. `class_effect = 0.0` and `p_perm = 1.0` are artifacts of a broken optimizer, not evidence
that class structure is absent.

- This is **not** a "no class effect" finding, and it is **not** even an "insufficient cells to
  resolve a class effect" finding (though n=8 with a 3/5 split would indeed be low power). It is a
  **pipeline degeneracy**: the spike-count least-squares fit returns the initial guess for all cells.
- **Evidence level: none.** Do **not** record a HUM09 negative in the scoreboard. It neither
  supports nor contradicts HUM06; it is simply uninformative.

**To make HUM09 a real test** (for a future agent; not done here — fixing the fit and re-running
would be fabricating a result the WIP did not produce): replace the gradient fit with a
derivative-free optimizer over the spike-count objective (e.g. Nelder–Mead / differential evolution /
coordinate grid), or fit a smooth surrogate (f–I-curve or soft spike count), so that per-cell
parameters actually vary; *then* the pooled-vs-class transfer and shuffled-class null become
meaningful. The honesty scaffolding around the comparison (leave-one-cell-out, different-specimen
scope, shuffled-class null, bootstrap CIs) is sound and can be reused unchanged once the fit works.

## 5. Caveats carried from the design (still apply to any fixed version)

- H01 and DANDI 000023 are **different specimens** → population-level class structure (K,
  proportions) only; no same-cell structure↔function (mirrors the fly R-grade problem).
- Per-cell class label is a **functional E/I proxy** (AP half-width), not an H01 structural label.
- Small n (**8 cells**, 3/5 split) → low power even with a working fit; report CIs + permutation null.
- Human params only (no fly transfer).

---

## 6. Corrected re-run — EXP-HUM09b (2026-11-13)

**Status: the fitting bug is FIXED and the test now RUNS.** New verdict: **UNDERPOWERED — no
detectable cell-class-conditioning benefit** (not a clean "no effect", and emphatically not the old
identity-by-construction). Code: `experiments/EXP-HUM09b/run_hum09b.py` (runner, fixed fit),
`experiments/EXP-HUM09b/fetch_extra_cells.py` (bounded extra-cell download),
`experiments/EXP-HUM09b/result_hum09b.json` (full numbers). EXP-HUM09/ is left quarantined, untouched.

### 6.1 The fix
The broken fit ran `least_squares` on an integer spike-count residual (zero Jacobian → returns `x0`).
HUM09b replaces it with a **derivative-free optimizer (Nelder–Mead)** on a **continuous loss** =
spike-count error + `0.3·`subthreshold-Vm RMSE + `2·(1−Γ)` spike-timing coincidence (the N01/N02
voltage+timing philosophy). The smooth terms give the simplex a non-flat landscape so parameters
actually move. For speed the sim runs at 5 kHz on the cropped stimulus window with a capped sweep
set.

**Acceptance gate (the core fix, verified before any class comparison):** per-cell fits now VARY.
AdEx cross-cell parameter spread (max−min) `[vth−EL, vr−EL, ΔT, a, b, τw] = [40.3 mV, 7.3 mV, 1.36,
1.66 nS, 54.2 pA, 87.4 ms]`; cross-cell std `[9.75, 2.26, 0.32, 0.34, 9.47, 16.29]`; LIF spread
`[36.4 mV, 15.0 mV, 1.45]`. All > 0 (the HUM09 bug made every one of these exactly 0). The
class-vs-pooled comparison is therefore a real measurement, not an identity.

### 6.2 Raising n
DANDI 000023 assets are ~20 MB each (not GB), so n was raised from 8 to **20 usable human cells**
(9 local + a bounded 40-asset download; all 49 were human, 47 passed QC; capped at 20 to keep the
permutation null light). Class split by AP half-width (narrowest ~⅓): **7 inhib-like / 13 excit-like**.
Raw NWBs stay under gitignored `data/raw/` and are **not committed**.

### 6.3 Result (leave-one-cell-out CV; +effect = class prior BETTER = lower held-out sub-RMSE)

| model | pooled med sub-RMSE | class med sub-RMSE | class effect (mean ± boot95CI) | shuffled-null p | per-cell SD | MDE@80% |
|-------|---------------------|--------------------|--------------------------------|-----------------|-------------|---------|
| AdEx  | 7.98 mV | 7.96 mV | **−0.049 mV** [−0.389, +0.310] | **0.199** | 0.839 mV | 0.526 mV |
| LIF   | 5.90 mV | 6.52 mV | **−0.263 mV** [−0.718, +0.070] | **0.662** | 0.934 mV | 0.585 mV |

- **Class-conditioning does NOT beat the pooled prior**: both bootstrap CIs include 0, and the point
  estimates are slightly *negative* (restricting donors to one class marginally *hurts* held-out
  sub-RMSE — fewer, noisier donors). Spike-count-MAE effects are also CI-crossing (AdEx +0.54
  [−0.24, +1.23], LIF +0.08 [−0.69, +0.75]).
- **Class-conditioning does NOT beat the shuffled-class null** (AdEx p=0.199, LIF p=0.662). True-class
  labels do slightly better than random same-size partitions (AdEx obs −0.049 vs null mean −0.124)
  but not significantly — consistent with "extra flexibility, not structural information."

### 6.4 Honest power assessment (the headline)
Even at n=20 the study is **underpowered to resolve a class effect of the observed size**. The
per-cell effect SD (~0.84–0.93 mV) dwarfs the class signal: the minimum detectable paired effect at
80% power is ~0.53 mV (AdEx), while the observed effect is 0.05 mV. Detecting an effect that small
would need **~2,300 cells** — infeasible here. So the honest reading is: **any H01 cell-class
conditioning benefit for held-out single-neuron electrical generalization is < ~0.5 mV and swamped by
cell-to-cell variability; n=20 cannot tell a true null from a small real effect.** This is an
*underpowered* finding, not a measured negative — though the direction (≤0, null-indistinguishable)
is consistent with the EXP-HUM06 morphology negative.

### 6.5 What is and isn't established
- **Established:** the HUM09 degeneracy is fixed; fits vary; the CV / shuffled-null / bootstrap
  scaffolding runs correctly on real varying fits; at the achievable n there is **no detectable**
  class-prior advantage over a pooled prior, and none over a shuffled-class null.
- **Caveats carried (all still apply):** H01 and DANDI 000023 are **different specimens** →
  population-level class structure (K, proportions) only, no same-cell structure↔function; the
  per-cell class label is a **functional E/I proxy** (AP half-width), not an H01 structural label;
  leave-one-cell-out CV (a cell's own fit never predicts it); human params only (no fly transfer).
- **Evidence level:** underpowered / inconclusive-leaning-negative. Do not score as a confirmed
  negative; do record that the test now runs and shows no resolvable class benefit at n=20.
</content>
</invoke>
