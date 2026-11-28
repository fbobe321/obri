# EXP-INDIV-FUNC-V2 — Independent Adversarial Review (pre-freeze)

**Reviewer mandate (adversarial).** Try to BREAK `DESIGN_V2_FEASIBILITY.md` before it is frozen +
run: find any route to a FALSE POSITIVE, any way the expression/anatomy confound re-enters, any
triviality, any rigged/optimistic power claim, any residual researcher degree-of-freedom. Read-only.
I re-ran the committed power sim (determinism confirmed: SHA-256 `ff04463535…`, byte-identical) and
ran a scratch σ_A sensitivity sim (in `/tmp`, nothing committed). I did NOT run a real mission eval.

**Scope reviewed:** `DESIGN_V2_FEASIBILITY.md` (main target), `DESIGN.md` (v1),
`PILOT_AND_READINESS.md`, `MARKSGOARD_READINESS.md`, `pilot_pipeline.py`,
`EXP-BIOREC-DESIGN/EXPRESSION_CONTROL.md`, `EXP-FLYIND30/R2_RESULT_REVIEW.md`,
`.research_data/indiv_func_power/power_sim.py` + `power_result.json`.

---

## FINAL VERDICT: **CHANGES-REQUIRED** (NOT freeze-ready). Two BLOCKER items must clear first.

The v2 revision is intellectually honest, its direction (held-out-DAY replacing held-out-stimulus) is
defensible, the determinism is clean, and the negative is genuinely pre-committed. But **it is not
freeze-ready**: the make-or-break expression/anatomy confound is **not closed** (its sole defense — a
position/anatomy covariate — may not be extractable from Allen VB, and two day-stable non-neural
channels are unaddressed), and the **power claim is optimistic by ≈3–4× in σ_A** — under ordinary
between-animal/session heterogeneity the gate FAILS at N≤20 and holds only at N≥40. These are
fixable, so this is CHANGES-REQUIRED rather than BLOCK, but **do not freeze** until B1 and B2 below
are resolved.

What the test *genuinely establishes* (if positive, after fixes): **the stable-across-days component
of a V1 cell's z-scored 8-image selectivity is not fully explained by expression+anatomy proxies** —
a narrow, honestly-scoped rung. What it does NOT establish is restated honestly in the doc and is
correct (not stimulus-generalization, not animal-level individuality, not reconstruction).

---

## BLOCKER findings (must clear before any freeze)

### B1 — The confound defense (position/anatomy covariate) may be NON-EXTRACTABLE from Allen VB, and two day-stable non-neural channels survive z-score + the scalar proxy. The make-or-break is OPEN.
The entire v2 argument for dropping held-out-stimulus is: *the one confound a fixed-8-image × held-out-day
scheme adds (a stimulus-locked, day-stable, spatially-organized measurement/anatomical artifact) is
excluded by an **explicit RF-center/retinotopic-position + imaging-depth covariate**.* The design then
requires the neural margin to beat `max(chance, ROI/baseline proxy, position proxy)`. Three problems:

1. **The position covariate as written is likely not in the data.** Allen Visual Behavior 2P *behavior*
   sessions present only the 8-image change-detection task — there is **no RF-mapping / retinotopy /
   locally-sparse-noise stimulus** in those sessions, so a per-cell **RF-center is not produced** in the
   released processed files. `imaging_depth` *is* available but it is **per-FOV, identical for every cell
   in the same-day panel** → as a within-panel re-id competitor it has **zero discriminating power** (all
   competitors share it). So of the named "position/anatomy covariate," one component is probably absent
   and the other is non-discriminating. The only genuinely extractable per-cell position is the **ROI-mask
   centroid (x,y in the FOV)** — which the design does **not** name. **If the defense covariate cannot be
   built, the §1c artifact is uncontrolled and the held-out-stimulus drop is unsafe.**
   **Remedy:** verify from an actual experiment NWB (not schema) exactly what per-cell spatial fields
   exist; re-specify the covariate as the **ROI-centroid (+ any real retinotopy if present)**; if neither
   discriminates, the design is BLOCKED (held-out-stimulus was doing real work the covariate can't replace).

2. **Nonlinear indicator warping survives z-score AND is only partly collinear with the scalar proxy.**
   z-scoring cancels a per-unit *affine* (gain·f+offset) exactly — correct — but GCaMP is a **nonlinear**
   indicator (saturating Hill response). A high-expressing cell's tuning vector is **shape-distorted**
   (compressed at the top) relative to a low-expressing cell, and expression level is a **stable per-cell
   property** → this distortion is **day-stable, stimulus-locked, and NOT affine**, so z-score does not
   remove it. Whether the 2-scalar ROI/baseline proxy *spans* it is **unestablished**: two cells with
   equal ROI-area/baseline-F but different true tuning sit at different points on the nonlinearity and
   warp differently. If the warp adds cross-day re-id power beyond the scalar proxy, the neural signature
   can win the margin test **with no genuine selectivity** — a false positive. This is exactly the
   BIOREC pattern: a scale explained ≥85% but left an **unattributable residual**; v2 does not show the
   nonlinear residual is attributable.

3. **Neuropil contamination is a cross-day false-positive driver, and the doc mis-characterizes it.**
   §1c argues neuropil/retinotopic similarity "makes neighbors look alike → conservative for re-id." That
   is true only for discriminating a cell from **same-day neighbors**. For **the same cell across days**,
   neuropil is a **shared, position-locked, stimulus-locked, day-stable** additive that makes day-A↔day-B
   of that cell more similar at its fixed position than to neighbors elsewhere — i.e. it **re-identifies by
   position, not selectivity** (a false positive). It varies across stimuli, so the per-unit offset `b_u`
   does not remove it. The doc conflates the two roles; across days neuropil is a driver, not a guard, and
   the *only* thing standing against it is the position covariate of problem (1).

**Why this is a BLOCKER:** the sole justification for dropping the pre-registered load-bearing
held-out-stimulus split is that these artifacts are covaried out. If the covariate is non-extractable or
under-spanning, the drop re-admits precisely the expression/anatomy confound that killed the BIOREC
finding. **Remedy:** (a) pin down an extractable, discriminating position covariate (B1.1); (b)
pre-register the nonlinear-warp and neuropil channels as named falsification targets with an explicit
sensitivity test (e.g. partial out ROI-centroid + a neuropil-contamination estimate; report the neural
margin *after* residualizing on them); (c) if no such covariate exists in Allen VB, state that
held-out-stimulus is not replaceable in this dataset and keep the DATA-BLOCKED verdict.

### B2 — The power claim understates σ_A by ≈3–4×; the MDE ≤ 0.05 gate FAILS at N≤20 under ordinary heterogeneity and holds only at N≥40. "N=12 clears 0.05" is misleading.
The sim's MDE = `1.96·σ_A/√N`, and σ_A is the between-animal SD of each animal's **mean** margin over
U=200 units. In `power_sim.py`, **every animal is identical** except for `rho_sd=0.08` neural-reliability
jitter: the proxy strength (`rho_proxy=0.85`, `proxy_spread=1.0`), the panel size (`U=200`), and the
imaging quality are **fixed constants across animals**. That is why σ_A ≈ 0.03. Real multi-animal,
multi-session 2P cohorts vary in all of these (expression level, segmentation quality, panel size,
drift rate, depth). Adding that heterogeneity (scratch sim, same estimator, N=20):

| scenario | σ_A | MDE (N=20) |
|---|---|---|
| committed-like (only `rho_sd=0.08`) | 0.033 | 0.015 |
| + between-animal proxy reliability/spread + variable panel size | **0.114** | **0.055 ✗** |
| + realistic neural-reliability spread (`rho_sd=0.16`) | **0.133** | **0.063 ✗** |
| + a day-stable position artifact in the neural channel | 0.122 | 0.058 ✗ |

The doc itself states the gate breaks at σ_A > 0.088 (N=12) / **0.114 (N=20)** / 0.161 (N=40) and
dismisses that as needing "3–5× inflation … itself a reportable finding." **But the 3–4× inflation is
produced by nothing exotic — just giving animals different proxy strength, panel size, and imaging
quality, which every real cohort has.** σ_A lands *exactly at* the self-declared N=20 breaking point.
Realized MDE by N under the realistic σ_A≈0.12–0.13: **N=12 → 0.076 (✗), N=20 → 0.055 (✗), N=40 →
0.038 (✓).** So the gate survives **only at N≥40**, and the pessimistic "K4_ρ0.25_N12 clears 0.05" row
clears it **only because the sim holds all non-neural variance constant** — it is not a real
worst-case.

Compounding issues:
- **The sim's covariate set ≠ the real analysis.** The sim's proxy is 2 scalars; the pre-reg bar is
  `max(chance, ROI/baseline proxy, **position proxy**)`. The position competitor (the whole B1 defense)
  is **never simulated**, so the sim does not model the analysis it is powering.
- **σ_A re-check is circular / outcome-dependent.** "Re-confirm realized σ_A/√N before run; if it pushes
  MDE > 0.05, declare under-powered and don't run" — but σ_A is only knowable by **running the analysis**
  (computing per-animal margins). That makes the go/no-go **outcome-dependent** (an optional-stopping-like
  DOF): a large-σ_A/near-zero-margin outcome gets filed "under-powered," a small-σ_A outcome gets
  reported. Power must be fixed *before* seeing the margins.
- **Realized familiar-set N_animal is unverified.** E2 counts containers/cells (324/326 containers ≥3
  days; 20,387 cells), **not distinct animals restricted to the same-image-set ≥2-day primary subset**.
  107 mice total; the familiar-set-only, same-basis-across-days subset could be well under 40. Given the
  gate holds only at N≥40, **this count is now decision-critical and must be established before freeze.**

**Remedy:** (a) rebuild the sim with between-animal/session heterogeneity in proxy strength, panel size,
reliability, and depth, and include the position competitor; (b) fix the power target *a priori* —
require **N_animal ≥ 40** same-image-set ≥2-day animals (where the realistic-σ_A MDE ≤ 0.05), OR
estimate σ_A from a **held-out pilot** subset of animals excluded from the final estimate; (c) report
the **realized familiar-set N_animal** and recompute MDE under realistic σ_A before any freeze; do not
rely on the homogeneous-sim σ_A ≈ 0.03.

---

## MAJOR findings

### M1 — Representational drift is modeled as isotropic ρ-noise, which cannot represent the dangerous case (drift strips neural dims, spares the structural artifact).
The sim folds drift into a single scalar reliability ρ via **isotropic** Gaussian noise
(`normalize(t_u + eta·noise)`). Marks & Goard / the Allen literature show V1 drift is **not isotropic** —
the genuinely-neural tuning drifts while position/anatomy/neuropil structure is fixed. If drift
differentially removes the neural dimensions and spares the structural ones, the **surviving day-stable
signal is enriched for the B1 artifact channel**, biasing the margin toward a confounded positive. So
drift is *not* simply "conservative (less re-identifiable)" as the doc frames it — it can **convert a
real-but-drifting cell's persistence into a position/anatomy artifact**. The isotropic-ρ sim is blind to
this. **Remedy:** model anisotropic drift (noise concentrated in the neural subspace, structural subspace
preserved) and show the margin test still rejects the artifact; pre-register a diagnostic that the
surviving stable component is **not** more aligned with the position/neuropil covariate than with
held-out neural variance.

### M2 — Day-pairing and multi-session aggregation leave researcher degrees of freedom.
Cells span **3–11 days**. The pre-reg says "fit on day-A session(s); score against day-B" but does not
fix: which day is A vs B; how multiple day-A sessions are pooled; whether all `C(days,2)` pairs are used
or one; how per-cell pairs aggregate into the per-animal mean; how non-independence of overlapping pairs
enters the animal-cluster bootstrap. Each is a post-hoc knob that can move Δ. **Remedy:** pre-specify the
exact pairing (e.g. earliest-vs-latest same-image-set day, or a fixed all-pairs average with the pair as
a nested bootstrap level) deterministically.

---

## MINOR findings

### m1 — Triviality / scientific content: honestly scoped, but thin and interpretation-fragile.
"Persistent individual *selectivity* over a fixed 8-image basis, beating a same-day panel + proxy" over a
**≤6 effective-dim** signature is a modest increment over the already-known fact that V1 tuning has a
partially-stable, cell-specific component (that stable fraction is *what enables* cross-day cell tracking
in the drift literature). The novelty reduces to the **confound control** (beating expression+position) —
which is exactly what B1 questions. The doc's claim boundary (unit-level persistence ≠ animal individuality
≠ reconstruction ≠ generalization) is **well maintained and correct**. Risk is interpretation creep from
"a stable low-dim tuning fingerprint not captured by these proxies" to "individual neural function." Keep
the narrow framing explicit in any positive.

### m2 — All 19 sim scenarios share one base seed → not independent robustness replicates.
`run()` is called with the same `seed=SEED` for every grid cell, so scenarios share random draws. Fine for
determinism, but the grid is **not** 19 independent checks; it understates sampling spread across the grid.
Minor; re-seed per scenario if the grid is meant to bound variability.

### m3 — Normal-approx MDE at small N.
`MDE = 1.96·σ_A/√N` uses a z-quantile and a point σ_A; at N=12–20 clusters the animal bootstrap
percentile is coarse and a t-interval is wider. Small relative to B2 but compounds it at the low-N rows
the doc leans on.

---

## What the committed artifacts get RIGHT (credit where due)
- **Determinism:** power sim reproduces `ff04463535…` byte-identically; pilot reproduces its SHA.
- The **affine-cancellation argument is mathematically correct** (z-score kills per-unit gain+offset for
  ≥2 conditions); the pilot empirically shows the signature↔proxy coupling collapsing 0.25→0.04 / 0.17→
  −0.01. The flaw is only that affine ≠ the *whole* artifact (B1.2/B1.3).
- **held-out-DAY is a legitimately stronger anti-overfit axis than held-out-stimulus-within-session** —
  that part of Part 1 is sound.
- The **negative is genuinely pre-committed** (falsifier = neural fails to beat the covariate), matching
  the standing policy and the R2/BIOREC lessons; the sign is reported sign-agnostically.
- The **stimulus-generalization claim is honestly kept DATA-BLOCKED** — not smuggled into the runnable
  rung. This is the right call.

---

## Summary table

| # | Severity | Finding | Core failure | Remedy |
|---|---|---|---|---|
| B1 | **BLOCKER** | Confound defense open | position covariate likely non-extractable; nonlinear-warp + neuropil survive z-score & may beat scalar proxy | extractable discriminating position covariate; pre-register warp/neuropil residualization; else keep DATA-BLOCKED |
| B2 | **BLOCKER** | Power optimistic ≈3–4× | σ_A homogeneous-sim artifact (0.03); realistic 0.11–0.13 → MDE fails at N≤20; sim omits position competitor; σ_A re-check circular; realized N unverified | heterogeneous sim; fix N≥40 a priori; report realized familiar-set N; pre-commit power |
| M1 | MAJOR | Drift isotropic | anisotropic drift can enrich surviving signal for the artifact | model anisotropic drift; pre-register stable-component-vs-covariate diagnostic |
| M2 | MAJOR | Day-pairing DOF | A/B choice & multi-session aggregation unspecified | pin deterministic pairing + nested bootstrap level |
| m1 | MINOR | Thin content | ≤6-dim persistence ≈ known partial stability + proxy control | keep narrow framing |
| m2 | MINOR | Shared seed | 19 scenarios not independent | re-seed per scenario |
| m3 | MINOR | Normal-approx MDE | coarse at N≤20 | t-interval / bootstrap quantile |

**Freeze only after B1 and B2 are resolved and M1–M2 specified.** With those fixed and realized
N_animal ≥ 40 (same-image-set) confirmed, the experiment would be a legitimate, correctly-scoped,
adequately-powered test of the narrow persistence rung — but **as written it is not freeze-ready**, and
a positive run now would risk re-admitting exactly the expression/anatomy confound the mission has twice
been burned by.

---

*Review is read-only; no committed artifact altered; power sim reproduced exactly (seed 20261122, SHA
`ff04463535…`). The σ_A sensitivity sim is a non-pre-registered scratch diagnostic (`/tmp`, not
committed), shown as a plausibility bound on omitted between-animal variance. Do NOT git commit.*

Stage with:

    git add experiments/EXP-INDIV-FUNC/V2_REVIEW.md
