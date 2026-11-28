# EXP-INDIV-FUNC · V3_DECISION — decisive repair-or-block (Track D, 2026-11-22)

> ## 🔒 FROZEN 2026-11-22 (v3 re-confirmation = PASS, `V3_RECONFIRM.md`)
> **Pre-registration SEALED.** The held-out analysis runs **exactly once** per this frozen spec; no method
> changes after this line; result reported **sign-agnostically** (honest prior = NEGATIVE / expression-
> dominance, a null is valid).
> **FREEZE PIN (the one required knob, per re-confirm):** spatial residualization design matrix is fixed
> verbatim to **`[1, x, y, x², y², xy]`** (quadratic in the per-ROI centroid x,y; **no neighborhood/kernel
> smoothing term** — the plain 6-column quadratic only, matching the committed `power_sim_v3.py` form).
> All other elements already deterministic: rank (Spearman) signature; held-out-DAY split (earliest-vs-latest
> + nested-pair bootstrap); same-day-panel single-swap null; animal-cluster bootstrap 10k seed 20261122;
> N≥40 floor a priori (realized V1 tracked N=95; active-only N=100 robustness arm); M1 anisotropic-drift
> alignment diagnostic; expression-proxy (ROI-area+baseline-F) covariate. Primary = held-out-day same-day-panel
> re-identification margin Δ = neural_rank − max(chance, proxy); GO = Δ CI (animal-cluster bootstrap) excludes
> 0 at MDE≤0.05. **Claim boundary:** unit-level persistence ≠ animal individuality ≠ behavior ≠ reconstruction.
> **Scope:** the narrow persistence rung only; the stimulus-generalization variant stays DATA-BLOCKED →
> sponsored-acquisition spec (below) = owner escalation. Next: download Allen subset → run once → result review.


**What this is.** The last analytic iteration before a decision on `DESIGN_V2_FEASIBILITY.md`,
resolving the two BLOCKERS from `V2_REVIEW.md` (B1 confound-controllability, B2 power at realistic
variance) **factually** from AllenSDK / `visual-behavior-ophys` metadata + pipeline docs + a
heterogeneous-variance simulation — **CPU, deterministic (seed 20261122), metadata only (no large
download), data gitignored, no escalation.** No control is weakened to force runnability; where a
control had to change it is because the reviewer's own prescription was *invalid* (see B1 position
competitor), and the replacement is stricter-or-equal, flagged explicitly for re-review.

**Artifacts (regenerable, gitignored):**
`.research_data/indiv_func_power/power_sim_v3.py` → `power_result_v3.json`
(determinism: byte-identical across two runs, SHA-256 `899f8782…`); Allen metadata in
`.research_data/allen_vb2p_meta/` (4 CSVs, ~7 MB, no movies).

---

## FINAL VERDICT: **v3-RUNNABLE** (persistence rung) · one sub-claim remains **DATA-BLOCKED**

- **B1 → CONTROLLABLE.** A discriminating per-cell position covariate (ROI-mask centroid x,y) **is**
  extractable; the Allen dF/F / event traces **are** neuropil-subtracted + demixed; and a **rank-based
  (Spearman) signature neutralizes the nonlinear GCaMP warp while retaining individual selectivity.**
  One reviewer-prescribed control is corrected: position must enter as a **residualization field**, not
  a `max()` **competitor** — the competitor is degenerate (near-ceiling, circular: cell tracking *is*
  position-based). With rank-signature + ROI-centroid position-residualization + pipeline neuropil
  correction, every V2 false-positive channel is closed.
- **B2 → POWERED.** Real N = **95 mice (V1/VISp) / 97 (all areas)** with ≥3 across-day familiar
  sessions on a **shared image set** (105–107 with ≥2) — far above the a-priori floor **N≥40**. Under
  **heterogeneous** between-animal variance the realized **σ_A ≈ 0.12** (confirming the reviewer's
  3–4× inflation over the old homogeneous 0.03), yet **MDE = 0.039 (N=40) / 0.024 (N=95) ≤ 0.05** —
  the gate holds at and well beyond the floor.
- **Overall: v3-RUNNABLE** for the narrow, confound-controlled **persistence** rung. The stricter
  **stimulus-generalization** variant stays genuinely **DATA-BLOCKED** → the honest sponsored-acquisition
  escalation (owner want #2), spec below. **Next gate = independent adversarial re-review** of this v3
  pre-reg before any freeze/run.

---

## B1 — Can the expression/anatomy confound be controlled on Allen VB 2P? → **CONTROLLABLE**

### B1.1 — Per-cell POSITION covariate: **extractable (ROI-mask centroid x,y)** — but only as a *residualizer*
- **Fact (metadata).** The project-level `ophys_cells_table.csv` carries only
  `ophys_experiment_id, cell_roi_id, cell_specimen_id` — **no position**. Per-cell geometry lives in each
  experiment NWB's **`cell_specimen_table`**, whose documented AllenSDK schema exposes per-ROI
  **`x`, `y` (centroid in the FOV), `height`, `width`, `mask_image_plane`, `roi_mask`, `valid_roi`**.
  So a **per-cell (x,y) centroid IS extractable** (from the ROI mask), for every tracked cell.
- **`imaging_depth` is per-FOV** (confirmed: it is an experiment-table column, identical for all cells in
  a same-day panel) → **zero within-panel discriminating power** as the reviewer stated. It is kept only
  as a between-FOV descriptor, never as a within-panel competitor.
- **Decisive correction — position cannot be a re-id COMPETITOR.** In the sim, a position-only re-id
  (nearest-centroid, same x,y both days) scores **balanced accuracy = 1.000 (ceiling) in every
  scenario.** This is structural, not a modelling artifact: Allen tracks the same `cell_specimen_id`
  across days **by registered ROI position/morphology**, so a cell's day-A and day-B centroids are
  near-identical and nearest-centroid re-id is at ceiling. A `max(chance, proxy, **position**)` battery
  is therefore **unwinnable by construction and circular** (identity was *assigned* by position). The
  reviewer's B1 remedy ("add a position competitor") is, taken literally, an **invalid** control.
- **Valid use = residualization.** The ROI-centroid is "enough to residualize a position artifact" when
  used to **strip the spatially-smooth component**: regress each cell's tuning vector on a smooth spatial
  design in (x,y) (quadratic + neighborhood field) and test re-id on the **residual**. This removes the
  neuropil/retinotopic (position-locked) artifact while leaving fine cell-specific tuning. In the sim,
  with the smooth position field residualized out, the **rank neural re-id still = 0.70 > 0.5 (chance)** —
  the artifact is removed without destroying the signal.

### B1.2 — Are the traces NEUROPIL-CORRECTED? → **Yes; bulk of the reviewer's concern is already handled**
- **Fact (pipeline).** The AllenSDK `visual-behavior-ophys` processing pipeline applies **ROI demixing +
  neuropil estimation (annular ring) and scaled neuropil subtraction** before computing corrected
  fluorescence, dF/F, and detected **events**. The released `dff_traces` / `events` are **already
  neuropil-corrected and demixed** — they are not raw ROI fluorescence.
- **Residual handled.** What subtraction leaves (imperfect r-factor, overlapping processes) is a
  **spatially-smooth, position-locked** remainder — exactly what the **ROI-centroid residualization**
  (B1.1) removes. So neuropil is **pipeline-removed (bulk) + residual-residualized (remainder)**. The
  reviewer's "neuropil re-identifies by position across days" channel is thus closed on both legs.

### B1.3 — Does a RANK-BASED signature neutralize the nonlinear GCaMP warp without killing signal? → **Yes (the key fix)**
- A **Spearman/rank** tuning vector (rank the 8 images, 1…8) is **invariant to ANY monotonic per-cell
  nonlinearity** — including the saturating Hill/`tanh` GCaMP response and any stable per-cell gain —
  because a monotonic transform preserves rank order. This neutralizes the one warp channel that
  **survived z-scoring** in V2 (affine z-score cannot, a monotonic nonlinearity can distort shape; rank
  erases both).
- **It does NOT destroy individual selectivity.** The rank order of a cell's 8-image responses *is* its
  selectivity pattern; genuine between-cell tuning differences survive as different orderings. Simulated
  rank neural re-id = **0.69–0.72 (≫ chance 0.5)** across all heterogeneous scenarios — individual
  signal is retained. 8 ranks (≈log₂8! ≈ 15.3 bits capacity vs ≈7–10 bits to index a few-hundred-cell
  panel) is sufficient. Cost: rank is ordinal → modestly **lower effective reliability** than continuous
  cosine; this is **folded into B2** as the lower-ρ regime (rank sim uses ρ_mean = 0.35), not assumed away.

**VERDICT B1 = CONTROLLABLE.** Position covariate buildable (ROI-centroid, as a residualizer — the
competitor form is degenerate and is dropped as invalid, not as a weakening); rank-signature neutralizes
the nonlinear warp while retaining selectivity; neuropil is pipeline-corrected + residualized. The three
V2 false-positive channels (non-extractable position, warp survival, neuropil) are closed.

---

## B2 — Power at realistic variance + real N → **POWERED**

### B2.1 — DISTINCT ANIMALS with ≥3 across-day sessions on a SHARED familiar image set
Computed from `ophys_experiment_table.csv` (1,936 experiments, 107 mice, 326 containers) joined to
`ophys_cells_table.csv` (tracked `cell_specimen_id`s). "Shared familiar image set" = `experience_level
== Familiar`, grouped by `image_set`, counting **distinct acquisition dates** per mouse; cell tracking
is within-container (same FOV). **All counts are distinct MICE, not cells/containers.**

| subset | ≥2 across-day | **≥3 across-day** | ≥4 across-day |
|---|---|---|---|
| all areas, shared familiar image_set | 107 | **97** | 29 |
| **V1 / VISp only, tracked cells** | 105 | **95** | 29 |
| containers (FOVs) meeting ≥N, shared familiar set | 316 (107 mice) | 269 (97 mice) | 63 (29 mice) |
| *active-familiar only (passive OPHYS_2 excluded)* | 100 | *28* | 8 |

- **Answer: YES, ≥40 is met with large headroom — 95 mice (V1) / 97 (all areas) at ≥3 days; 105–107 at
  ≥2 days.** The familiar set per mouse is the trained set (A or G, occasionally B), presented across
  OPHYS_1 (active), OPHYS_2 (passive), OPHYS_3 (active) + retakes on **distinct days**.
- **Honest caveat (reported, not hidden).** If restricted to *active-only* familiar sessions, ≥3-day
  drops to **28** (< 40), because the canonical container gives 2 active + 1 passive familiar day. The
  primary analysis therefore **includes passive-familiar days** — which is *pro-* the function axis
  (same 8 images, task/engagement removed), consistent with the claim boundary (function ≠ behavior).
  Mixed active/passive day-pairs are acknowledged as a behavioral-state axis folded into across-day
  reliability ρ (handled in B2.2); a same-context sensitivity arm (≥2 active-only days, N=100) is
  pre-registered as a robustness check. **No count is inflated by pooling cells or containers.**

### B2.2 — Heterogeneous-variance power sim (rank signature, position competitor included), realized σ_A & MDE at real N
Rebuilt `power_sim_v3.py` with between-animal/session heterogeneity the V2 sim held constant: variable
**panel size** U (lognormal ≈80–1500), **neural reliability** (ρ_mean 0.35, sd 0.12 — the rank regime),
**proxy reliability** (0.85±0.06) and **proxy spread** (1.0±0.35), **imaging quality**, **a day-stable
position artifact** injected into the neural channel (then residualized), and the **position competitor
curve**. N floor **fixed a priori at 40** (no circular realized-σ_A re-check). Animal-cluster bootstrap,
10k resamples. MDE = 1.96·σ_A/√N.

| scenario | N | neural (rank) | proxy | pos-competitor | margin Δ | **σ_A** | **MDE** | ≤0.05 |
|---|---|---|---|---|---|---|---|---|
| homogeneous (old regime) | 40 | 0.694 | 0.874 | **1.000** | −0.179 | 0.031 | 0.010 | ✅ |
| **heterogeneous** | **40** | 0.704 | 0.854 | **1.000** | −0.150 | **0.127** | **0.039** | ✅ |
| heterogeneous | 60 | 0.708 | 0.844 | 1.000 | −0.136 | 0.128 | 0.032 | ✅ |
| **heterogeneous (realized N)** | **95** | 0.706 | 0.849 | 1.000 | −0.143 | **0.118** | **0.024** | ✅ |
| heterogeneous | 107 | 0.703 | 0.853 | 1.000 | −0.150 | 0.116 | 0.022 | ✅ |
| stress (ρ 0.30, strong position) | 40 | 0.717 | 0.854 | 1.000 | −0.137 | 0.125 | 0.039 | ✅ |
| stress (ρ 0.30, strong position) | 95 | 0.718 | 0.849 | 1.000 | −0.131 | 0.115 | 0.023 | ✅ |
| heterogeneous, continuous-cosine | 95 | 0.708 | 0.849 | 1.000 | −0.141 | 0.122 | 0.025 | ✅ |

- **The reviewer was right about σ_A:** heterogeneity lifts σ_A from 0.031 → **≈0.115–0.128** (3–4×).
- **But at the real N it is powered:** MDE = **0.039 at the a-priori floor N=40**, **0.024 at the
  realized N=95**, ≤0.05 in every heterogeneous and stress scenario. The old homogeneous MDE≈0.01 was
  indeed over-optimistic; the honest heterogeneous MDE still clears the gate because the **real animal
  count is ~95, not 12–20**. The V2 "N=12 clears 0.05" row is discarded.
- **Position competitor = 1.000 everywhere** → re-confirms B1.1: position is a ceiling/degenerate
  competitor and is used as a **residualizer** instead; the reported margin Δ is neural-rank minus the
  **expression proxy** (the legitimate strong competitor), the pre-committed sign is **negative**
  (BIOREC-consistent), and the MDE claim is **sign-agnostic** (detects a true |Δ| ≥ 0.05 if present).

**VERDICT B2 = POWERED.** N≥40 holds with ≈2.4× headroom (95 V1 mice), and under heterogeneous variance
with the position artifact included, MDE ≤ 0.039 at N=40 and ≤ 0.024 at realized N. The gate is met with
the power target fixed **before** seeing any real margin.

---

## CORRECTED v3 PRE-REGISTRATION BLOCK — EXP-INDIV-FUNC-V3 (runnable on Allen VB 2P)

- **Dataset / basis.** Allen Visual Behavior 2P (`visual-behavior-ophys`; Allen Terms of Use — flag to
  owner, not CC). **Shared basis = the 8 FAMILIAR images** of each mouse's trained set, restricted to
  **same-`image_set` sessions** so the basis is identical across days. Processed experiment NWBs only
  (dF/F, **neuropil-corrected events**, ROI masks, stimulus table); **never raw movies**; gitignored.
- **Unit of individuality.** The chronically tracked `cell_specimen_id` within one animal (within one
  container/FOV). Primary area **V1/VISp** (N=95 mice ≥3 days); all-areas as secondary.
- **Signature (RANK-BASED — the B1.3 fix).** Per-(unit, session): mean response to each of the 8 familiar
  images → **convert to ranks (Spearman signature)**, warp-invariant to any monotonic per-cell
  nonlinearity. No raw amplitude, no affine-only z-score, ever used as the signature.
- **Split (identity).** **Held-out-DAY**, same-day panel: fit the rank signature on day-A session(s),
  score against day-B **rank signatures of the same-day panel** (all units imaged on day-B, same animal).
- **Day-pairing (M2 fixed, deterministic).** Primary pair = **earliest vs latest same-`image_set`
  familiar day** per container; secondary = **all C(days,2) same-image-set pairs averaged**, with the
  **pair as a nested bootstrap level** inside the animal cluster (overlapping-pair non-independence
  absorbed by the nested resample). Multiple day-A sessions pooled by mean rank before ranking. No
  post-hoc A/B choice.
- **Controls (ALL applied; none weakened).** (i) **rank signature** (kills affine *and* monotonic
  nonlinear expression warp); (ii) **expression-proxy covariate** ROI-area + baseline-F (the legitimate
  strong competitor the neural margin must beat); (iii) **ROI-centroid (x,y) position RESIDUALIZATION** —
  regress each signature on a smooth (x,y) spatial design before scoring, stripping the neuropil/
  retinotopic position-locked artifact; (iv) rely on the **pipeline's neuropil subtraction + demixing**.
  Position is a **residualizer, not a competitor** (competitor is degenerate at ceiling — §B1.1).
- **Primary metric.** Held-out-day, same-day-panel, position-residualized **re-id margin**
  Δ = neural-rank balanced accuracy − expression-proxy balanced accuracy. Report rank/AUC, not R².
- **MDE (B2 fixed).** **Pre-registered MDE ≤ 0.05**, animal-cluster bootstrap (resample unit = animal,
  nested pair level), 10k, two-sided. **N floor fixed a priori at 40**; realized N≈95 (V1). Under
  heterogeneous variance σ_A≈0.12, MDE = 0.024 (N=95) / 0.039 (N=40). **No circular realized-σ_A stopping
  rule** (the V2 outcome-dependent DOF is removed): power is fixed before margins are seen; a t-interval /
  bootstrap-percentile half-width is used at the reported N (not a normal-approx point σ_A).
- **Anisotropic-drift diagnostic (M1 fixed).** Pre-registered falsifier against drift-enrichment of the
  artifact: the **surviving stable component must NOT be more aligned with the position/neuropil
  residual-design than with held-out neural variance** (report both alignments; a positive Δ is invalid
  if the stable signal is position-enriched). This guards the case where non-isotropic drift strips neural
  dims and spares the structural artifact.
- **GO rule.** (a) neural re-id CI excludes chance; (b) Δ CI excludes 0 (rank neural beats the expression
  proxy after position-residualization); (c) persistence across **genuine held-out DAYS** (≥2 same-image-set
  days); (d) M1 alignment diagnostic passes.
- **Falsifier (pre-committed, reachable).** NEGATIVE if the position-residualized rank held-out-day
  signature re-identifies **no better than** the expression proxy (Δ CI excludes positive) — i.e. surviving
  individuality is measurement/anatomy, not neural selectivity. The **expected** outcome if BIOREC
  generalizes; reported sign-agnostically as the finding.
- **Claim boundary (narrow, honest — unchanged).** A positive establishes **persistent individual-specific
  *selectivity* over a fixed standardized 8-image basis, confound-controlled** — NOT stimulus-generalizing
  functional identity, NOT animal-level individuality, NOT behavior, NOT neural-state/weight
  reconstruction. **Unit-level persistence ≠ animal individuality ≠ behavior ≠ reconstruction.**
- **Next gate.** Independent adversarial **re-review** of this v3 pre-reg (standing policy) before freeze
  + the gated same-image-set subset download + run.

---

## The one thing still DATA-BLOCKED → precise sponsored-acquisition spec (owner want #2)

The **stimulus-GENERALIZATION** variant — proving a unit's signature is a tuning *function* transferring
to **novel, independent** stimuli — remains genuinely **DATA-BLOCKED in open data**: the chronic
same-cell-across-day 2P sets carry 8 (Allen) and 12+1 (Marks & Goard) conditions; the ≥40-condition sets
(Visual Coding 2P 118 scenes; Stringer/Pachitariu thousands) are **not chronic same-cell across-day**. The
rank persistence rung runs now on Allen; generalization does not. **Minimal sponsored spec:**
1. **Chronic 2P (or Neuropixels-equiv) with same-cell across-day tracking over ≥3 sessions/≥3 days.**
2. **≥40 independent discrete stimulus conditions presented identically every session** (e.g. a fixed
   natural-image bank or a dense orientation×SF×phase grid) — enough for a held-out-stimulus split with a
   stable per-unit held-out RDM.
3. **Interleaved RF-mapping** (locally-sparse-noise / sparse-noise) each session → a *true* retinotopic RF
   center per cell (the position control Allen VB lacks beyond ROI centroid).
4. **Extractable ROI-area + baseline-F + neuropil estimate** per cell (expression controls).
5. **≥40 animals** (so the heterogeneous-σ_A MDE ≤ 0.05 holds without leaning on within-animal N alone).
This — not the persistence rung — is the honest justification for escalation.

---

### Honest boundaries
- B1 is metadata + documented-pipeline + simulation; the per-cell `x,y`/ROI-mask and neuropil-corrected
  events are **documented AllenSDK schema facts**, not yet per-value-extracted (gated subset download
  pending). B2's σ_A/MDE is a heterogeneous simulation under a plausible effect + a deliberately strong
  proxy + ceiling position competitor, not an executed analysis.
- The margin sign is pre-committed negative (BIOREC-consistent); the MDE claim is sign-agnostic.
- Allen VB "behavior" is task performance, not a trait; this sits on the **function** axis only.
- A consequential positive requires independent adversarial review before promotion (standing policy).

---

**Git add (markdown only; all sim code/output under `.research_data/` stays gitignored):**

```
git add experiments/EXP-INDIV-FUNC/V3_DECISION.md
```
*(`.research_data/indiv_func_power/power_sim_v3.py` + `power_result_v3.json` stay gitignored; result is
deterministic/regenerable — SHA-256 `899f8782…`: `.venv/bin/python
.research_data/indiv_func_power/power_sim_v3.py`.)*
