# EXP-INDIV-FUNC-V3 — Final Independent Re-Confirmation (pre-freeze)

**Reviewer mandate (narrow, decisive).** Re-confirm that the two V2 BLOCKERS (B1 expression/anatomy
confound; B2 optimistic power) are **genuinely closed** by `V3_DECISION.md`, and that the v3's own new
moves (position-as-residualizer, rank signature, passive-familiar inclusion) introduce **no new defect**.
Do not re-litigate accepted design. Read-only + re-ran the committed power sim and recomputed the Allen
N counts from the metadata CSVs (no mission eval, no large download).

**What I independently verified (not taken on the doc's word):**
- Re-ran `.research_data/indiv_func_power/power_sim_v3.py` → **byte-identical** to the committed
  `power_result_v3.json`; **SHA-256 `899f87824eee…`** matches the doc's claim. σ_A and MDE in every row
  reproduce exactly (σ_A 0.115–0.128 heterogeneous; MDE **0.039 @ N=40**, **0.024 @ N=95**).
- Recomputed the distinct-**animal** N from `ophys_experiment_table.csv` × `ophys_cells_table.csv`
  (Familiar, grouped by `image_set`, distinct acquisition dates per mouse, VISp + tracked-cell experiments):
  **all-areas 107 / 97 / 29** (≥2/≥3/≥4 days); **V1/VISp tracked 105 / 95 / 29**; **active-only 100 / 28 / 8.**
  Every number in the V3 table reproduces exactly.
- Confirmed from the actual CSV header that `ophys_cells_table.csv` carries **only**
  `ophys_experiment_id, cell_roi_id, cell_specimen_id` — **no position column** (consistent with B1.1's
  claim that per-cell x,y lives in the per-experiment `cell_specimen_table`, not the project table).

---

## FINAL VERDICT: **PASS — freeze-ready**, with ONE one-line pin to apply at freeze (below).

Both blockers are genuinely closed; the v3's new moves are conservative (they bias the margin **toward**
the null, i.e. against a false positive) and honestly bounded by a pre-registered falsifier. The single
remaining item is a micro-DOF in the residualization basis that must be pinned verbatim before freeze —
a tightening, not a redesign. This is **not** grounds for another iteration cycle.

---

## Item 1 — B1 (expression/anatomy confound): **CLOSED**

**(a) Position covariate extractable + the competitor→residualizer reframe is valid — CLOSED.**
- *Extractability:* the per-ROI centroid `x,y` (plus `height,width,mask_image_plane,roi_mask,valid_roi`)
  is documented AllenSDK `cell_specimen_table` schema; the project `ophys_cells_table` genuinely lacks it
  (verified from the CSV header). The doc honestly flags this as a documented-schema fact, per-value
  extraction pending the gated subset download. Credible and correctly scoped.
- *The reframe is correct and is the strongest single move in v3.* Allen assigns `cell_specimen_id`
  across days **by registered ROI position/morphology**, so day-A and day-B centroids of the same cell are
  near-identical → a nearest-centroid position **competitor is at ceiling (=1.000 in every sim scenario,
  reproduced).** A `max(chance, proxy, position)` battery is therefore **circular and unwinnable by
  construction** — the V2 reviewer's literal prescription ("add a position competitor") was invalid, and
  dropping it is a *correction*, not a weakening. This closes the confound honestly.
- *Does residualization remove the artifact without killing selectivity?* Yes, and on the conservative
  side. Stripping the smooth spatial (x,y) field removes the neighborhood-shared neuropil/retinotopic
  component while leaving each cell's fine deviation; the sim shows rank neural re-id survives at **0.70 >
  0.5** after residualization. The one real residual risk — in V1, genuine retinotopic selectivity is
  *partly* position-correlated, so residualization can remove some true signal — **biases Δ toward
  negative (toward the null), i.e. it risks a false NEGATIVE, never a false positive.** Given the honest
  prior is a negative and the blocker is false positives, this is the safe direction. The non-smooth /
  non-monotonic residual-position channel that could survive a polynomial residualizer is caught by the
  **pre-registered M1 alignment diagnostic** (surviving stable component must not be more aligned with the
  position/neuropil design than with held-out neural variance). Guarded.

**(b) Rank (Spearman) signature neutralizes the GCaMP warp + retains selectivity — CLOSED.**
- The invariance claim is analytically correct: a rank vector is invariant to **any monotonic** per-cell
  transform, including the saturating Hill/`tanh` GCaMP nonlinearity and any stable per-cell gain — this is
  exactly the warp channel that survived V2's affine z-score. It does not destroy individuality (the rank
  *order* of the 8 images **is** the selectivity pattern; ~15.3 bits capacity ≫ the few bits needed to index
  a panel). The ordinal cost (lower effective reliability) is **not assumed away** — it is folded into B2 as
  the ρ_mean = 0.35 regime, and the sim's heterogeneous/cosine comparison row confirms the margin is
  essentially unchanged. *Residual:* rank only neutralizes **monotonic** warps; a non-monotonic indicator
  distortion would survive — but GCaMP saturation is monotonic, and the second-order non-monotonic channel
  is caught by the proxy + M1 diagnostic. Acceptable and honestly bounded.

**(c) Neuropil correction sufficient — CLOSED.** The AllenSDK VBO pipeline applies annular-ring neuropil
estimation + scaled subtraction + demixing before dF/F and event detection; the released traces are
neuropil-corrected, not raw ROI fluorescence (documented-pipeline fact, correctly stated). The smooth
position-locked remainder is handled on the second leg by the ROI-centroid residualization. The BIOREC
expression-dominance failure mode is now closed on both legs, and critically the expected *outcome* is still
the BIOREC-consistent negative — the controls close the false-**positive** route without manufacturing a
positive.

---

## Item 2 — B2 (power at realistic variance + real N): **CLOSED**

- **Heterogeneous σ_A reproduces:** σ_A ≈ **0.115–0.128** (vs the old homogeneous 0.031), confirming the
  reviewer's 3–4× inflation; **MDE = 0.039 (N=40) / 0.024 (N=95)**, ≤0.05 in every heterogeneous and stress
  row. Re-ran — byte-identical, SHA `899f8782…`.
- **Is the heterogeneity model realistic / does it still omit something that would push σ_A higher?** It now
  varies panel size (lognormal 80–1500), neural reliability (0.35±0.12), proxy reliability (0.85±0.06), proxy
  spread (1.0±0.35), and injects a day-stable position artifact. This is the reviewer's prescribed set. Two
  honest notes, neither changing the verdict: (i) the sim's day-variable per-cell `gain` makes the warp a
  cross-day **noise** source rather than a stable confound — this *lowers* reliability (conservative), and the
  rank-invariance claim it under-exercises is carried analytically, not by the sim; (ii) real cohorts could
  carry extra between-animal structure (drift-rate, depth) not modelled — but the **stress rows already sit at
  σ_A ≈ 0.125 and still clear 0.05 at N=40**, and the realized N is **95**, giving ~2.4× headroom over the
  floor. There is no plausible omitted term that pushes σ_A past the ~0.16 (N=40) / ~0.23 (N=95) break point.
- **Distinct-animal N verification is sound:** reproduced exactly (95 V1 / 97 all-areas at ≥3 days; all
  **distinct mice**, not cells/containers — no pooling inflation).
- **Passive-familiar inclusion is legitimate, not a confound.** It is what lifts ≥3-day N from 28→95.
  Removing the task changes behavioral state (arousal/gain), which could shift V1 selectivity — but the
  expression **proxy (ROI-area, baseline-F) is state-invariant (anatomical)**, so a mixed active/passive pair
  lowers *neural* re-id while leaving *proxy* re-id intact → **Δ becomes more negative = more conservative
  against a false positive.** It is also *pro*-the-function-axis (same 8 images, engagement removed) and
  consistent with the claim boundary (function ≠ behavior). The same-state robustness arm is **not**
  underpowered: active-only ≥2-day = **100 mice** (≥ the floor), so the clean same-context check stands on its
  own. Honestly flagged, with a pre-registered active-only arm.
- **N≥40 floor is a priori / non-circular.** The 40 comes from the V2 reviewer's own prescription (the N at
  which realistic-σ_A MDE ≤ 0.05), fixed **before** any margin is seen; the circular "re-check realized σ_A,
  declare underpowered" stopping rule from V2 is removed; a bootstrap-percentile half-width (not a normal-approx
  point σ_A) is used at the reported N. The m3 (normal-approx) concern is resolved.

---

## Item 3 — NEW DEFECTS from v3's changes: **one micro-DOF, otherwise none**

- **Residualization basis = a small new researcher-DOF (the one thing to pin).** The pre-reg says "smooth
  (x,y) spatial design (quadratic + neighborhood field)"; the sim uses `[1, x, y, x², y², xy]`. The polynomial
  **order** and any "neighborhood field" **bandwidth** control *how much* structure is stripped — a knob that
  could, in principle, be tuned post-hoc (a low order keeps more position-correlated signal and inflates neural
  re-id). Direction of risk is small (over/under-residualization is mostly conservative, and M1 guards the
  position-enriched case), but it is a genuine residual degree of freedom the v3 added. **PIN before freeze:**
  fix the residualization design verbatim to the committed `power_sim_v3.py` form — intercept + linear +
  quadratic + cross term in (x,y), and state explicitly whether any neighborhood kernel is used and, if so, its
  fixed bandwidth. One line; no redesign.
- **No other new DOF.** Rank is fully specified (Spearman of the 8 familiar images). Passive inclusion is a
  fixed, pre-declared inclusion rule with a fixed sensitivity arm. Day-pairing is deterministic
  (earliest-vs-latest same-`image_set` primary; all-pairs nested-bootstrap secondary).
- **Claim boundary honestly maintained.** "Unit-level persistence ≠ animal individuality ≠ behavior ≠
  reconstruction" is stated and correct; the stimulus-generalization rung is kept DATA-BLOCKED and not smuggled
  into the runnable rung.
- **Non-triviality holds.** The test establishes more than "V1 tuning is partially stable": it asks whether the
  stable component **beats the expression proxy after rank-warp-neutralization and position-residualization** —
  the confound control that BIOREC lacked. (V2's m1 "thin content" note still stands as a scope caveat, not a
  defect; the result is a modest but honest rung.)

---

## Item 4 — Pre-registration completeness: **complete** (pending the one pin)

Fixed with no post-hoc freedom: **metric** (Δ = neural-rank bal-acc − expression-proxy bal-acc, held-out-day,
same-day-panel, position-residualized); **split** (held-out-DAY, same-image-set); **rank signature** (Spearman
of 8 familiar images); **null** (same-day panel); **bootstrap** (animal-cluster, nested pair level, 10k,
two-sided); **MDE gate** (≤0.05, N floor 40 a priori, realized ≈95); **falsifier** (Δ CI excludes positive →
negative/expression-dominance, sign-agnostic detection of |Δ|≥0.05); **day-pairing** (deterministic
earliest-vs-latest + all-pairs nested); **M1 anisotropic-drift alignment diagnostic**; **expression-proxy**
(ROI-area + baseline-F). The **only** unpinned element is the residualization spatial-design order/bandwidth
(Item 3 pin).

---

## Bottom line

**PASS — freeze-ready**, conditional on the single one-line pin of the residualization basis (Item 3). Both
V2 blockers are genuinely closed: B1 by a *correct* competitor→residualizer reframe (the position competitor
is provably circular at ceiling), a rank signature that analytically kills the monotonic GCaMP warp, and the
pipeline's documented neuropil correction; B2 by a reproduced heterogeneous σ_A ≈ 0.12 with MDE ≤ 0.039 at an
a-priori N≥40 floor and a reproduced realized N = 95. The v3's new moves are conservative (they push Δ toward
the null, not toward a false positive) and bounded by a pre-registered falsifier and the M1 diagnostic. Do not
iterate further — further rounds would be the failure mode, not diligence.

The experiment is **cheap CPU** (processed NWBs, seconds-to-minutes of compute, no GPU, no escalation), and the
**honest prior is a NEGATIVE**: the expected and fully valid outcome is that the position-residualized rank
held-out-day signature **fails to beat the expression proxy** (expression/anatomy dominance, BIOREC-consistent).
A null here is the likely and correct result and should be reported sign-agnostically as the finding, not read
as a failed experiment.

---

*Review is read-only; no committed artifact altered. Power sim reproduced byte-identically (seed 20261122,
SHA-256 `899f87824eee…`); all Allen N counts recomputed from the gitignored metadata CSVs and match. Do NOT
git commit.*

Stage with:

    git add experiments/EXP-INDIV-FUNC/V3_RECONFIRM.md
