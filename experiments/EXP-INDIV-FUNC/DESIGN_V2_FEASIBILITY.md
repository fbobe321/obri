# EXP-INDIV-FUNC · DESIGN_V2_FEASIBILITY (Track D, decisive step, 2026-11-22)

**What this is.** The DECISIVE analytic gate for the individual-neural-FUNCTION mission after
both pre-identified fallbacks hit the same E1 wall (Allen VB 2P = 8 images; Marks & Goard = 12
gratings). Settles two things with **metadata + math/simulation only** (no large download):
**(1)** whether the pre-registered **≥40-condition held-out-STIMULUS** split is genuinely
load-bearing or replaceable, and **(2)** a **POWER analysis** (the R2 gate: MDE ≤ 0.05) for an
8-condition, **held-out-DAY** re-identification on Allen VB 2P. CPU, deterministic (seed
20261122), data gitignored. **No DESIGN control is weakened — the revision is principled.**

**Code/artifacts (regenerable, gitignored):**
`.research_data/indiv_func_power/power_sim.py` → `power_result.json`
(determinism: byte-identical JSON across two full runs, SHA-256 `ff04463535…`).

---

## TL;DR VERDICT — **RUNNABLE-ON-ALLEN (scoped)**, with one sub-claim DATA-BLOCKED

| Question | Finding |
|---|---|
| **(1) Is ≥40 held-out-STIMULUS load-bearing?** | **No — replaceable** for a valid *individual-function persistence* test. The ≥40 threshold was doing TWO jobs; neither actually requires it. (a) The **anti-expression** job is done by **z-scoring (≥2 conditions) + the proxy covariate**, not by held-out-stimulus (the pilot already showed coupling collapses 0.25→0.04 at 8/6 conditions). (b) The **anti-overfit / "genuine, reproducible signature"** job is done *more strictly* by **held-out-DAY** (an independent noise realization) than by held-out-stimulus-within-session (which shares the session's drift/noise). Held-out-stimulus is strictly required ONLY for a **stimulus-GENERALIZATION** claim, which the mission does not need. |
| **(1b) What does dropping held-out-stimulus cost?** | **No per-unit scale and no within-session-noise overfit sneak back** (z-score kills scale; held-out-DAY independence kills noise-overfit). The ONE confound a fixed-8-image × held-out-day scheme additionally carries is a **stimulus-locked, day-stable spatial/anatomical artifact** (retinotopic position, ROI/neuropil). That is excluded by an **explicit position + ROI/baseline covariate**, NOT by held-out-stimulus — a principled *addition*, not a weakening. Residual cost is an **honestly narrowed claim**: "persistent individual selectivity over a fixed standardized 8-image basis," not "stimulus-generalizing functional identity." |
| **(2) POWER / MDE on Allen's ~8 conditions** | **MDE ≤ 0.05 is reached with large headroom.** Simulated held-out-day same-day-panel margin (neural − expression-proxy), animal-cluster bootstrap, 10k resamples, hundreds of units/animal: **MDE ≈ 0.007–0.020** across all scenarios (K∈{4,6} signature dims; across-day reliability ρ∈{0.30,0.40,0.50}; N_animal∈{12,20,40,60}). The R2 power wall (3 animals/batch, MDE≈0.10) is **decisively cleared** — because tens-of-animals × hundreds-of-units shrink the between-animal margin SD to σ_A≈0.03–0.04 (it would have to exceed ~0.09–0.11 to break the gate). |
| **Net** | **RUNNABLE-ON-ALLEN** for the correctly-scoped claim (persistent individual-specific selectivity, confound-controlled, powered). The stricter **stimulus-generalization** variant is genuinely **DATA-BLOCKED** in open data → that, and only that, justifies sponsored acquisition of a chronic ≥40-independent-condition set (the honest answer to owner want #2). |

---

## PART 1 — Is the ≥40-condition held-out-STIMULUS split load-bearing? (rigorous)

The DESIGN (§3a.3) calls held-out-stimulus "the single load-bearing move." Decompose what it was
actually protecting, and test each independently. The claim to kill is: *a surviving match is
genuine individual neural function, not (i) expression/measurement scale, not (ii) a noise/overfit
artifact.*

### (a) The anti-EXPRESSION job does NOT need ≥40 — z-score + proxy already close it
For response `r = a_u · f(stim) + b_u` (per-unit multiplicative gain `a_u`, additive offset `b_u`),
per-(unit,session) z-scoring across stimuli gives `(f − mean f)/sd f` — **`a_u` and `b_u` cancel
exactly, for any ≥2 distinct conditions.** The amplitude is *gone from the vector*, so there is no
residual scale to "generate held-out-stimulus structure" — the DESIGN's stated rationale for
held-out-stimulus is **true but moot**. The pilot confirms this empirically at the 8-condition
scale: corr(signature-sim, proxy-sim) collapses **0.25→0.04 (PN), 0.17→−0.01 (ORN)** — *independent
of condition count* (`PILOT_AND_READINESS.md`). A **nonlinear** expression artifact (saturation,
per-unit nonlinearity) is NOT removed by z-score — but it is **equally not removed by a
held-out-stimulus split** (it acts on held-out stimuli too); its guard is the **expression-proxy
covariate** (ROI-area + baseline-F partialled out, the margin-over-proxy test), again
condition-count-independent. → **Anti-expression is carried by z-score + proxy covariate, not by ≥40.**

### (b) The anti-OVERFIT job is done *more strictly* by held-out-DAY than by held-out-stimulus
"Fit-to-noise" here is not ML overfitting (the signature is just a mean z-scored tuning vector, no
free parameters) — it is: *is the matched signature a reproducible property, or a within-session
noise fluctuation?* The decisive independence axis is an **independent measurement**:
- **Held-out-DAY**: day-B is a *separate imaging session on a separate day* → an independent noise
  realization and independent slow-drift/motion state. A within-session-noise-driven spurious
  signature on day-A **cannot reproduce** on day-B. This is the stronger guard.
- **Held-out-stimulus within one session**: train and held-out stimuli **share the same session's**
  noise, bleaching, motion and slow drift → a within-session artifact can couple train↔held-out.
  It proves stimulus-*generalization*, which is a *different* (and stronger-than-needed) property.

So the job the DESIGN assigned to held-out-stimulus is **better served by held-out-DAY**, which the
mission already requires for persistence. Held-out-stimulus is redundant for anti-overfit.

### (c) The one confound held-out-stimulus implicitly diffused — and its principled replacement
With a **fixed shared 8-image basis across days**, a confound that survives z-score AND held-out-day
is a **stimulus-locked, day-stable, spatially-organized measurement/anatomical artifact**: e.g. a
vessel/neuropil/retinotopic feature that imparts a reproducible stimulus-pattern tied to a unit's
*position*, re-identifying it by anatomy rather than neural function. A discrete held-out-stimulus
split diffuses this only weakly (artifacts recur on held-out images too); the **correct** guard is an
**explicit covariate battery** the neural margin must beat:
**ROI-area + baseline-F (existing proxy) + retinotopic RF-center/position + imaging depth.**
(Note: *genuine* stable receptive-field tuning IS legitimate individual function and is allowed to
re-identify; only *non-neural* stimulus-locked artifacts are covaried out. Neuropil/retinotopic
similarity among *adjacent* units makes neighbors look alike → it is **conservative** for re-id, not
a false-positive driver.)

### (d) What dropping held-out-stimulus genuinely costs — stated honestly
- **Lost:** the claim "the signature generalizes to *novel, untrained* stimuli." Not a mission
  requirement (the mission is individual-identity *persistence*, not tuning extrapolation).
- **Not lost:** expression-scale exclusion (z-score + proxy); noise-overfit exclusion (held-out-day).
- **New obligation (a strengthening):** the fixed-basis scheme requires the **position/anatomy
  covariate** above, and the stimulus set **must be identical across the two days** → restrict to
  **same-image-set** sessions (Allen's *familiar* set A across its multiple imaging days).
- **Narrowed claim:** the signature is **≤6-dimensional** (8 images − mean − scale df; fewer if
  image responses are correlated), so the result is "persistent individual *selectivity* over a
  standardized basis," a legitimate but lower rung than "rich stimulus-generalizing functional
  identity." The low dimension raises the bar on covariate thoroughness (handled in (c)).

**Conclusion (1): held-out-stimulus is NOT strictly load-bearing.** It is replaceable by
**held-out-DAY + fixed shared basis + z-score + expanded (expression+position) covariate**, with an
honestly narrowed claim. ≥40 conditions is genuinely required ONLY for the *stimulus-generalization*
variant — which stays data-blocked (see verdict).

---

## PART 2 — POWER ANALYSIS (the R2 gate): MDE on the held-out-day margin

**Estimator.** Primary margin Δ = (neural same-day-panel re-id balanced accuracy) − (expression-proxy
re-id balanced accuracy), per (unit, held-out-day) trial; point estimate = grand mean over animals of
each animal's mean margin; CI via **animal-cluster bootstrap** (resampling unit = animal), 10k
resamples (DESIGN §4). MDE = smallest true |Δ| whose 95% CI excludes 0 ≈ bootstrap half-width
≈ `1.96 · σ_A / √N_animal`, σ_A = between-animal SD of the per-animal mean margin.

**Simulation (faithful to DESIGN §3–4, held-out-DAY variant; `power_sim.py`).** Each unit carries a
latent z-scored 8-image tuning direction (anisotropic covariance → K≈4–6 effective dims); day-A/day-B
signatures = `normalize(t_u + η·noise)` with η set so across-day z-scored reliability = ρ (ρ folds in
finite-repeat trial noise AND representational drift); proxy = 2 stable scalars (ROI-area, baseline-F)
at reliability 0.85, z-scored as in the pilot; re-id = cosine match of probe day-A signature against
the **same-day day-B panel** (U=200 units/animal), balanced rank accuracy (chance 0.5); animals given
**heterogeneous** reliability (ρ_sd=0.08) so σ_A reflects genuine between-animal variance.

**Result — MDE ≤ 0.05 in every scenario, with 3–7× headroom:**

| scenario (K dims, ρ reliability, N animals) | neural acc | proxy acc | margin Δ [95% CI] | σ_A | **MDE** | ≤0.05 |
|---|---|---|---|---|---|---|
| K6, ρ=0.40, N=20 | 0.570 | 0.875 | −0.305 [−0.318, −0.293] | 0.029 | **0.013** | ✅ |
| K6, ρ=0.40, N=40 | 0.565 | 0.874 | −0.309 [−0.319, −0.300] | 0.032 | **0.010** | ✅ |
| K6, ρ=0.50, N=20 | 0.601 | 0.875 | −0.274 [−0.290, −0.260] | 0.036 | **0.016** | ✅ |
| K4, ρ=0.30, N=20 | 0.552 | 0.874 | −0.322 [−0.334, −0.310] | 0.029 | **0.013** | ✅ |
| K4, ρ=0.40, N=40 | 0.574 | 0.873 | −0.299 [−0.309, −0.289] | 0.032 | **0.010** | ✅ |
| pessimistic: K4, ρ=0.25, N=12 | 0.537 | 0.871 | −0.334 [−0.353, −0.315] | 0.036 | **0.020** | ✅ |

(Full 19-scenario grid in `power_result.json`; MDE range **0.007–0.020**.)

**Why power is adequate (and why this is NOT R2).** With hundreds of units/animal the *within*-animal
mean margin is estimated tightly, so the bootstrap width is governed by *between*-animal σ_A and
N_animal. Simulated σ_A ≈ 0.03–0.04. To BREAK the MDE ≤ 0.05 gate, σ_A would have to exceed **0.088
(N=12) / 0.114 (N=20) / 0.161 (N=40)** — i.e. 3–5× the simulated value; such heterogeneity would
itself be a reportable finding. R2 failed because individuality lived at the *animal* level with 3
animals/batch; here the replication structure is tens-of-animals × hundreds-of-units, so the same MDE
≤ 0.05 target is met with wide margin. **Condition count (8 vs 40) does NOT enter the MDE** — it sets
signature *dimensionality/claim scope* (Part 1), not the re-identification sample size.

**Honest read of the sign.** In the simulation the proxy is a *strong* competitor (ROI-area is a
near-static, individuating per-unit property, per `EXPRESSION_CONTROL.md`), so Δ is **negative** — a
plausible real outcome that would reproduce the BIOREC expression-dominance pattern. That is a VALID,
pre-committed negative. The power claim is **sign-agnostic**: the design can *detect* a true margin of
±0.05 if it exists. Realized N_animal (Allen same-image-set ≥2-day animals) is confirmed ≥ tens by E2
(324/326 containers span ≥3 session-days; 20,387 cells tracked ≥3 days) → feed the realized N into a
final pre-run MDE; even the N=12 pessimistic row clears 0.05.

---

## PRE-REGISTRATION BLOCK — EXP-INDIV-FUNC-V2 (runnable on Allen VB 2P)

- **Dataset / basis.** Allen Visual Behavior 2P (`visual-behavior-ophys`, Allen Terms of Use — flag
  to owner, not CC). **Shared stimulus basis = the 8 FAMILIAR-set natural images**, restricted to
  sessions presenting the **same image set** so the basis is identical across days (novel-set sessions
  excluded from the primary). Processed experiment files only (dF/F, ROI masks, stimulus table);
  **never raw movies**; tens of GB; gitignored `.research_data/`.
- **Unit of individuality.** The chronically-tracked unit (`cell_specimen_id`) within one animal.
- **Signature.** Per-(unit,session) **z-score across the 8 images** → 8-value tuning vector (≤6
  effective dims). No raw amplitude ever used for the signature.
- **Split (identity).** **Held-out-DAY**: fit each unit's signature on day-A session(s); score against
  **day-B signatures of the SAME-DAY panel** (all units imaged on day-B, same animal) — the
  pre-registered single-swap within-batch null (acquisition day held constant across matched and
  competitor). Held-out-stimulus is **replaced** by held-out-day (Part 1); it is NOT used.
- **Controls (ALL applied; none weakened).** (i) z-score (kills affine expression scale); (ii)
  **expression-proxy covariate** ROI-area + baseline-F; (iii) **position/anatomy covariate** RF-center
  / retinotopic position + imaging depth — the principled addition that covers the one confound the
  discrete held-out-stimulus split used to diffuse (§Part 1c). The neural margin must beat the FULL
  covariate signature (max of chance, ROI/baseline proxy, position proxy).
- **Primary metric.** Held-out-day, same-day-panel **re-identification margin**
  Δ = neural balanced rank-accuracy − max(chance, covariate-signature balanced rank-accuracy).
  Report rank/AUC, not R².
- **MDE.** Pre-registered **MDE ≤ 0.05** on Δ, animal-cluster bootstrap (resampling unit = animal),
  10k resamples, two-sided. Confirmed reachable (0.007–0.020 simulated; realized-N re-check before run;
  if realized σ_A/√N would push MDE > 0.05, declare under-powered and DO NOT run — no R2 repeat).
- **GO rule.** (a) neural re-id CI excludes chance; (b) **Δ CI excludes 0** (neural beats both the
  same-day null AND the full expression+position covariate); (c) persistence is across **genuine
  held-out DAYS** (≥2 same-image-set imaging days).
- **Falsifier (pre-committed, reachable).** NEGATIVE if z-scored held-out-day signatures re-identify
  units **no better than** the covariate (expression+position) signature with CI excluding a positive
  Δ — i.e. the surviving individual signal is measurement/anatomy, not neural selectivity. This is the
  *expected* outcome if the BIOREC fly result generalizes; it is reported as the finding.
- **Claim boundary (narrowed, honest).** A positive establishes **persistent individual-specific
  *selectivity* over a fixed standardized 8-image basis**, confound-controlled — NOT stimulus-
  generalizing functional identity, NOT neural-state/weight reconstruction. Function identity ≠
  reconstruction; selectivity persistence ≠ tuning generalization; re-identification ≠ causal checkpoint.

---

## The one thing that IS data-blocked (→ sponsored escalation, owner want #2)

The **stimulus-GENERALIZATION** variant — proving a unit's signature is a tuning function that
transfers to *novel, independent* stimuli (requiring a chronic set with **≥40 independent conditions
presented identically across days**) — is **genuinely DATA-BLOCKED in open data**: the two chronic-2P
sets with same-cell across-day tracking carry 8 (Allen) and 12+1 (Marks & Goard) conditions, and the
≥40-condition sets (Visual Coding 2P: 118 natural scenes; Stringer/Pachitariu: thousands) are **not
chronic same-cell across-day**. This structural gap is exactly what a **sponsored acquisition** must
provide: **a chronic 2P (or equivalent) dataset pairing same-cell across-day tracking with a bank of
≥40 independent discrete stimulus conditions presented identically each session** (plus extractable
ROI-area/baseline-F and retinotopy). That — not the persistence rung — is the honest justification for
escalation. The persistence rung (above) runs now on Allen.

---

### Honest boundaries
- Part 1 is an analytic/confound argument; Part 2 is a simulation under a plausible effect + a
  deliberately strong proxy, not an executed analysis — per-value ROI/dF/F/retinotopy extraction and
  the real re-identification await the gated same-image-set subset download.
- The MDE result is sign-agnostic and robust (σ_A would need 3–5× inflation to break the gate); the
  realized N_animal must be re-confirmed on the same-image-set subset before any freeze.
- Allen VB "behavior" is task performance, not a stable trait; this sits on the **function** axis only.
- Consequential POSITIVES require independent adversarial review before promotion (standing policy).

```
git add experiments/EXP-INDIV-FUNC/DESIGN_V2_FEASIBILITY.md
```
*(Power-sim code/output `.research_data/indiv_func_power/*` stay gitignored; `power_result.json` is
deterministic/regenerable: `.venv/bin/python .research_data/indiv_func_power/power_sim.py`.)*
