# EXP-CAUSAL2HOP — Do the SNSR twin and the REAL fitted Creamer LDS ever make genuinely different silencing predictions?

**Date:** 2026-11-22 · **Status:** bounded analysis on EXISTING committed predictions. Resolves the
`CREAMER_LDS_PREDICTIONS.md` **new blocker** ("select motifs on the LDS's OWN connectome") and answers the owner
milestone ("two independently-validated models making genuinely different predictions"). **No new model fitting;
no sweep; no download; no outreach; no commit (director commits this `.md`).**
**Compute:** `/tmp/twin_vs_lds*.py` over the committed `lds_predictions.json` (real LDS `f`) + `predictions.json`
(twin `f`, null `f`). The only read of the external clone is the LDS's own binary mask (`param_props['mask']`,
read-only) to derive the reverse C→B edge for the feedforward-only (M-4) stratum. Reproducible, CPU, ~10 s.

> **Honesty frame (preserved from REVIEW.md M-1/M-2).** PREDICTION, not reconstruction. The twin's `f≈0` on
> selectable motifs is a **structural near-tautology** (dense g-imputed W: a direct A→C term + ~300 alternative
> paths survive removal of one node), so this is a **two-class existence test** — {diffuse/direct, `f≈0`} vs
> {connectome-masked routing, `f` large} — not symmetric three-model support. `[MEASURED]` = Cook topology /
> NeuroPAL identity / stim identity. `[INFERRED]` = the LDS's EM-fit W, H, silencing `f`, and the twin's g-fit.
> calcium ≠ spikes; PREPRINT model. Observing large `f` **falsifies** the twin; observing `f≈0` only **fails to
> falsify** it.

---

## 0. HEADLINE (TL;DR)

- **YES — a clean twin-vs-LDS *discriminating* silencing set EXISTS.** When motifs are selected on the **LDS's
  own connectome** (the review's new blocker), the real fitted Creamer LDS and the SNSR twin make **genuinely
  different** single-node-silencing predictions on a large, stable, well-sampled set. The two functional models
  are **NOT observationally equivalent** under this intervention.
- **The two functional models are essentially UNCORRELATED on the clean set:** `corr(f_twin, f_LDS) = +0.05`
  (bounded-endpoint `corr = +0.07`) over n=3,049 ratio-stable clean motifs. The twin sits at `f≈0` (98.7 % have
  `|f|<0.1`, median +0.001); the real LDS does **not** (median +0.062, 22.5 % with `|f|>0.5`, including genuine
  sign-flip disinhibition the twin structurally cannot produce).
- **669 stable clean motifs (22 %)** have `twin≈0` **and** `|f_LDS|>0.5` — clean twin-vs-LDS discriminators.
  Restricting to **feedforward-only, ≥6 animals** (the M-4 + power-clean cut) leaves **59** ready-to-table
  motifs. Top example: **URXL→RIAL→RMDVR** `f_LDS=+1.02, f_twin=−0.003` (21 animals); **AVHL→ASHR→AVDR**
  `f_LDS=−0.99, f_twin=+0.002` (10 animals, disinhibition).
- **This reverses the apparent "collapse-to-twin" of `CREAMER_LDS_PREDICTIONS.md` — and does so by fixing
  exactly the flaw that doc flagged.** Those 14 priority motifs were ported from Cook/`frozen_twin`; **most were
  missing an edge in the LDS's own mask**, so B was not the LDS's wired relay and `f_LDS→0` (twin-like). Select
  on the LDS's own connectome, where B **is** the LDS's relay, and the LDS departs strongly from the twin. Both
  results are correct for their selection; **the LDS's-own-connectome selection is the right one** for asking
  "can these two models be told apart," and the answer is **yes**.
- **Functional-vs-structural-null core (reframed, honest):** on the LDS's own connectome the LDS sides with the
  **structural null** (the "connectome-masked" class) **against** the twin — it is the **twin** that is the `f≈0`
  outlier, not twin+LDS together. But the LDS is not reducible to the null (`corr(f_LDS, f_null)=+0.15`; in
  308 motifs the LDS predicts strong routing where the structural path-count null is weak). The surviving
  existence test is therefore **twin (`f≈0`) vs {LDS, null} (`f` large)**, and the twin-vs-LDS pair alone
  genuinely diverges.

**Bottom line for the proposal:** the silencing intervention **CAN** discriminate the twin from the real Creamer
LDS — but only when motifs are **selected on the LDS's own connectome**, with a **ratio-robust endpoint**, and
with the honest caveat that the discrimination is a twin-falsification existence test (large `f` ⇒ not-the-twin),
not positive three-model support. No new intervention class is required to discriminate twin-vs-LDS; a
revised, **real-LDS-connectome-based** FAMILY-2 motif list is the deliverable.

---

## 1. Method — clean-set selection and the ratio-robust endpoint

**Selection (on the LDS's OWN connectome, M-4 feedforward where possible).** Starting from the 8,857 motifs with
all of A, B, C in the LDS's 154-neuron set, require:

1. **Both motif edges present in the LDS's own mask** — `A→B` and `B→C` nonzero in `dynamics_weights` mask
   (`edgeAB_lds ∧ edgeBC_lds`). This is the review's new blocker: do not port Cook/`frozen_twin` motifs. Only
   **4,185 / 8,857 (47 %)** survive — the edge-set mismatch the prior doc flagged.
2. **Measurable response** `|R_lds| ≥ 0.05` (the POWER.md MDE₈₀≈0.033 ⇒ R≥~0.05 requirement).
3. **Finite `f` on both models** (twin and real LDS).
   → **CLEAN set n = 3,287.**
4. **Ratio-robust / stability filter (M-2):** exclude ratio-unstable **overshoots** where silencing B changes
   C by *more than C's whole baseline response* (`|f_LDS| = |ΔC/R| > 1.2`) — a clean fractional silencing lives
   in ≈`[−1, 1]`; `|f|≫1` is the small-R blow-up MINOR-2 warned of and is **not** a stable prediction. This
   removes **238 motifs (7 %)**. → **STABLE clean set n = 3,049** (1,075 feedforward-only, no C→B edge).

**Ratio-robust endpoints (two, concordant).**
- Primary divergence `D = |f_twin − f_LDS|` on `f` **winsorized to `[−1, 2]`**, computed only on the stable set
  (so no `|f|≫1` dust drives the ranking).
- Cross-check: a bounded, sign-preserving endpoint `g = ΔC/(|R|+|ΔC|) ∈ (−1,1)` that **cannot** blow up at small
  R, and its `Dg = |g_twin − g_LDS|`. The two agree on every conclusion below.

---

## 2. The clean set — closeness / correlation of the two functional models

| set | n | median f_twin | median f_LDS | **corr(f_twin,f_LDS)** | frac D>0.2 | frac D>0.3 | frac D>0.5 |
|---|--:|--:|--:|--:|--:|--:|--:|
| CLEAN (both LDS edges, \|R\|≥0.05) | 3,287 | +0.001 | +0.074 | **+0.03** | 0.48 | 0.40 | 0.28 |
| **STABLE clean** (adds \|f_LDS\|≤1.2) | **3,049** | +0.001 | +0.062 | **+0.05** | 0.39¹ | 0.26¹ | 0.045¹ |
| STABLE clean, feedforward-only (M-4) | 1,075 | +0.000 | +0.037 | **−0.00** | 0.32¹ | 0.21¹ | 0.033¹ |

¹ fractions for the STABLE rows use the bounded `Dg` (so the stricter filter is not credited to overshoot).
Bounded-endpoint correlations: `corr(g_twin,g_LDS)` = +0.066 (clean), +0.053 (ff-only) — all ≈ 0.

**Reading.** The two functional models are **uncorrelated** across the clean set (every correlation ≈ 0, both
endpoints). The twin is pinned at `f≈0` (98.7 % `|f|<0.1`); the real LDS is spread (IQR of `f_LDS` ≈
`[−0.03, +0.46]`, 22.5 % `|f|>0.5`). They are therefore **not observationally equivalent** — roughly a quarter
to a third of clean motifs already clear `D>0.3` with the conservative bounded endpoint.

---

## 3. Divergence ranking — the clean discriminating set

**Best clean discriminators** (`twin≈0`, `|f_LDS|>0.5`, **feedforward-only**, **≥6 animals**, ratio-stable, both
edges in the LDS mask): **n = 59**. Top rows by animal count then `|f_LDS|`:

| A → B → C | R_lds | **f_LDS (real)** | f_twin | f_null | n_anim | n_trials |
|---|--:|--:|--:|--:|--:|--:|
| **URXL→RIAL→RMDVR** | +0.127 | **+1.022** | −0.003 | +0.940 | 21 | 28 |
| **AWBR→RIAR→RMDVR** | +0.316 | **+0.723** | +0.007 | +0.860 | 17 | 24 |
| **AVDR→FLPR→AVEL** | +0.063 | **−0.665** † | +0.001 | +0.096 | 17 | 21 |
| **AVDR→ADAL→AVEL** | +0.063 | **+0.654** | +0.005 | +0.014 | 17 | 21 |
| **AWBL→RIAL→RMDVL** | +0.184 | **+0.617** | +0.000 | +0.954 | 17 | 25 |
| **AVDR→ADLL→AWBL** | +0.160 | **+0.739** | +0.024 | +1.000 | 15 | 18 |
| **AWBL→ASHL→AVDL** | +0.352 | **+0.549** | +0.024 | +1.000 | 15 | 21 |
| **AWBL→AVHR→AVJR** | +0.119 | **−0.576** † | +0.030 | +0.737 | 14 | 22 |
| **AWBR→RIAR→RMDVL** | +0.200 | **+0.543** | +0.007 | +0.814 | 14 | 19 |
| **URXR→RIAR→RMDVR** | +0.349 | **+1.053** | +0.002 | +0.744 | 12 | 15 |
| **AVEL→RIML→RMDR** | +0.601 | **+0.905** | +0.001 | +0.475 | 11 | 17 |
| **AWAL→ASHL→AVDL** | +0.518 | **+0.883** | +0.011 | +0.700 | 11 | 11 |
| **AVHL→ASHR→AVDR** | −0.112 | **−0.991** † | +0.002 | +0.027 | 10 | 10 |

† negative `f_LDS` = **disinhibition** (silencing B *increases* C's A-evoked response). The dense-W twin
structurally cannot produce a large signed 2-hop effect, so these are among the cleanest discriminators.

Counts at the full clean-set level (STABLE, ≥4 animals): **D>0.2 → 763** motifs (212 feedforward-only);
**D>0.3 → 591** (162 ff); **D>0.5 → 366** (98 ff). The discriminating set is **large and robust**, not a handful
of ratio-dust outliers (the 7 % overshoots were removed before ranking).

---

## 4. Verdict

**A twin-vs-LDS discriminating silencing set EXISTS (YES).** On the LDS's own connectome, with a ratio-robust
endpoint and a feedforward-only, well-sampled cut, the real fitted Creamer LDS and the SNSR twin make genuinely
different single-node-silencing predictions: `corr(f_twin,f_LDS)≈0`, and 59 feedforward-only, ≥6-animal motifs
show `|f_LDS|>0.5` against `f_twin≈0`. The two functional models are **not** observationally equivalent under
single-node silencing — the honest-STOP "observational-equivalence" contingency does **not** trigger.

**Scope / honesty bounds (enforced).**
- The divergence is **asymmetric**: because the twin's `f≈0` is a structural near-tautology on selectable motifs
  (REVIEW M-1), `D ≈ |f_LDS|`. The experiment can **falsify the twin** (observe large `f`); it cannot positively
  confirm the twin against the LDS from an `f≈0` outcome. It is a two-class existence test, as REVIEW scoped it.
- This is **model discrimination on the polysynaptic stratum, not reconstruction**. `f_LDS` is an `[INFERRED]`
  property of a PREPRINT EM-fit state-space model on across-animal calcium.
- Selection matters and is reported both ways: on Cook-ported motifs the LDS collapses toward the twin
  (`CREAMER_LDS_PREDICTIONS.md`), because the LDS's own mask lacks the relay edge; on the LDS's own connectome it
  diverges. The LDS's-own-connectome selection is the methodologically correct one for the discrimination
  question and supersedes the ported-motif framing for any twin-vs-LDS claim.

---

## 5. Functional-vs-structural-null contrast — the surviving existence-test core

On the STABLE clean set (n=3,049):

| model | median f | `|f|<0.1` | `|f|>0.5` |
|---|--:|--:|--:|
| twin | +0.001 | **0.987** | 0.00 |
| real LDS | +0.062 | 0.398 | **0.225** |
| structural null | +0.248 | — | 0.299 |

`corr(f_LDS, f_null) = +0.15`, `corr(f_twin, f_null) = +0.04`.

- **The prior doc's "both twin & LDS ≈0 vs null ≈1" framing does NOT hold here.** That pattern was an artifact of
  Cook-ported motifs with a missing LDS edge. On the **LDS's own connectome** the LDS is **not** `≈0` (only 40 %
  `|f|<0.1`); it joins the **structural null** in the "connectome-masked routing" class, and the **twin** is the
  `f≈0` outlier. The surviving existence test is **twin (`f≈0`) vs {LDS, null} (`f` large)** — twin-falsification
  carried by *both* a functional model (the real LDS) and the exact null, which is **stronger** than the
  null-only support REVIEW M-2 required.
- **The LDS is a genuinely distinct third model, not reducible to the null.** `corr(f_LDS,f_null)` is only +0.15;
  in **308 motifs (10 %)** the LDS predicts strong routing (`|f_LDS|>0.5`) where the structural path-count null
  is weak (`f_null<0.3`), and in **192 (6 %)** the LDS predicts **negative** `f` (disinhibition) the null never
  produces. So a real three-way separation twin-vs-LDS-vs-null **does** exist on this clean set — the opposite of
  the FAMILY-2 collapse seen on the ported motifs. (Only **259 motifs (8.5 %)** show the fully clean three-way
  agree {twin≈0, LDS strong, null strong}; the richer structure is in the twin-vs-LDS and LDS-vs-null splits.)

---

## 6. Recommended next step for the proposal

1. **Adopt the real-LDS-connectome motif list as the revised FAMILY-2 experiment.** The "better intervention
   within silencing" the directive asked for is **not** a new intervention class — it is **correct motif
   selection**: re-derive FAMILY-2 on the **LDS's own mask** (both edges present), with the **ratio-robust
   endpoint** (`|f_LDS|≤1.2` stability gate + report ΔC with R as covariate per MINOR-2), **feedforward-only**
   (M-4), and **≥6 animals**. The §3 table of 59 motifs (full set saved to `/tmp/best_disc.json`) is the
   candidate pre-registration list. This retires `CREAMER_LDS_PREDICTIONS.md`'s "new blocker" and supplies the
   clean LDS-vs-null / twin-vs-LDS discriminators the old proxy-based motif #10 (RMEL→OLLR→RMER) failed to.
2. **Carry the honest reframe.** Present it as a **twin-falsification existence test with a real second model**
   (twin vs real-LDS/null), not "three co-equal models." Keep the M-3 silencing-arm pilot gate and the M-4
   gain/recurrence control; the feedforward-only cut above already addresses the worst B↔C-recurrence confound at
   selection time, but the reciprocal-loop stratification should still be pre-registered.
3. **Stronger-intervention classes are NOT needed to discriminate twin-vs-LDS** (they already diverge under
   silencing). They remain the right escalation for **twin-vs-null** or **LDS-vs-null** sharpening and for the
   asymmetry (an `f≈0` outcome cannot confirm the twin): named candidates, **do not run** — (a) **paired/sequential
   silencing** of two parallel intermediates (tests whether the LDS's distributed routing vs a single-relay
   account), (b) **stimulation of B** (drives the B→C arm directly, sign-resolves disinhibition motifs), (c)
   **graded/partial silencing** (maps the `f` curve vs the LDS's near-linear prediction). Each needs the same
   single-neuron opsin pilot (M-3) before outreach.

---

## 7. Provenance / footprint

- Inputs: committed `lds_predictions.json` (real LDS `f`, edge flags, R) + `predictions.json` (twin/null `f`).
  No model re-fit, no resolvent recompute, no sweep. Only external read = the LDS binary mask (reverse C→B edge
  for the feedforward stratum), read-only from the gitignored `connectome_constrained.pkl`.
- Scripts: `/tmp/twin_vs_lds.py`, `/tmp/twin_vs_lds2.py`, `/tmp/twin_vs_lds3.py`; clean-set + best-discriminator
  rows dumped to `/tmp/clean_div.json`, `/tmp/best_disc.json`. CPU, ≤2 threads, ~10 s. 0 bytes downloaded.
- External code + models remain gitignored and are **NOT** committed. No outreach. No commit (director commits
  this `.md`). prediction ≠ reconstruction; preprint status; review reframe preserved; honest either way.
