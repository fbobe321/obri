# EXP-WORM-H1 — Within-Animal Held-Out Reconstruction: Design-First Pre-Registration + Decisive-Power Verdict (WP-G)

**Date:** 2026-11-25 · **Work package:** WP-G (B1-readiness campaign) · **Resource:** CPU-only, design + feasibility only.
**Version:** **v2-frozen** (v2 closed the adversarial review `DESIGN_REVIEW.md` @ 557eaeb: 4 MAJOR + 4 MINOR;
v2-frozen additionally applies the **3 pre-freeze NEW-MINOR fixes** from the confirmatory re-review
`DESIGN_REVIEW_v2.md` — see **`## Pre-freeze fixes (NEW-MINOR 1–3)`** at the foot).
v1 was @ c040f8f. The point-by-point closure is in **`## Review response (v2)`** at the foot of this document.
**Status:** **FROZEN PRE-REGISTRATION.** The confirmatory re-review returned **CLEAR-TO-BUILD**; the 3 pre-freeze
NEW-MINOR items are now closed in-text (NEW-MINOR-1 §1; NEW-MINOR-2 §3; NEW-MINOR-3 §5), freezing this document as the
operative pre-registration. **Launches no sweep, no compute job, no data commit.** The first gated BUILD step — the
τ-swept confirmatory power-sim (`power_sim.py`) — runs against this frozen spec and can self-gate to NO-GO-TO-BUILD.
**Mandate:** convert WP-C's H1 (and WP-F's overlapping A1) from a design *sketch* into a **powered, pre-registered,
leakage-safe protocol**, and settle the one open question independent verification left open — **decisive
POWERABILITY (MDE), not coverage** — with an explicit **BUILD / NO-GO-TO-BUILD** verdict.

**What changed in v2 (one line each; full mapping at foot):**
- **MAJOR-1 — paradigm + N1 pinned.** The design is pinned to **held-out-STIMULUS, within-animal**, and is **re-centred
  on the N2 own-vs-mismatched-animal arm** (the review's verified-powered, simulator-free individual-specificity test)
  as the **primary decisive statistic**. N1 is **re-specified** as a held-out-stimulus-coherent **generic/pooled-response
  null** (it can actually predict a fully held-out stimulus and is *not* a relabelled stimulus-only marginal); the
  incoherent Flavell within-animal low-rank trap is **retired here** (it does not apply when nothing of the held stimulus
  is observed at test) and the "same experiment as WP-F A1" claim is **dropped and replaced** with an honest divergence.
- **MAJOR-2 — τ derived, advantage-anchored.** σ_between's heterogeneity term **τ is estimated from data** (leakage-safe
  train-only between-animal SD of the paired advantage), the confirmatory power-sim **sweeps τ and reports MDE(τ)**, the
  GO-to-run gate requires the **upper-τ MDE < δ_equiv**, and the effect anchor is the **own-vs-null ADVANTAGE**, never the
  absolute intra-vs-across skill gap.
- **MAJOR-3 — symmetric gate.** The trainability gate is applied at the **per-animal grain** (inclusion filter, not a
  pooled mean) **and** paired with a **symmetric null-adequacy check**, closing both false-BOUNDED-NEGATIVE (floor
  dilution) and false-GO (under-fit null).
- **MAJOR-4 — negative licensing scoped.** A BOUNDED-NEGATIVE licenses only "**S1 pooling was not the *sole* binding
  constraint**"; it does **NOT** license "structure insufficient → MMB/B1," because the retained **S2 (calcium forward
  model, H3)** is still an unexcluded ceiling. The **GO/NEGATIVE S2 asymmetry** is stated explicitly and carried into §6.

**Builds on (cited, not re-derived):**
`docs/OBRI_BIOFIDELITY_GAP_REPORT_V2.md` (WP-C: H1 = highest-priority ICR; the shared-substrate dependency map) ·
`docs/OBRI_BIOFIDELITY_GAP_V2_VERIFICATION.md` (independent verification: **H1 GO-TO-DESIGN**; coverage counts) ·
`docs/OBRI_INDIVIDUAL_SPECIFIC_ARCHITECTURE.md` (WP-F: the parameter hierarchy + §7 A1 proposal — see §1 for the honest
**divergence**, not a duplication) · `docs/OBRI_CONVERGENT_SYNTHESIS_REVIEW.md` (the scoped claim + the across-animal
ceiling caveat (a)) · `experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md` (the two-level variance model + measured
reliabilities) · `experiments/EXP-INDIV-FUNC/` (the Flavell held-out-**neuron/time** low-rank-trap paradigm — the
precedent whose null does **not** port here, §2) · `experiments/EXP-SNSR/` (first-hop positive +0.0225; SNSR-03
inconclusive→retire discipline) · `experiments/EXP-CELEGANS01/` (the frozen across-animal negative + `trials.npz`
substrate; the 3-scalar twin parameterization reused for the per-animal DOF, §3).

**Evidence vocabulary (held strictly):** `[MEASURED]` = an experimental value · `[INFERRED]` = derived via a
model/rule (expression→sign, counts→weights) · `[MODEL-PREDICTED]` = produced by a simulator or analyst judgement
(all MDE/power numbers below are **design-stage analyst estimates = [MODEL-PREDICTED]**, to be confirmed by the gated
power-simulation that is the *first* BUILD step). **Identified ≠ Reconstructed ≠ Validated.** This document invents no
biological ground truth and passes no simulation self-consistency off as biological fidelity.

---

## 0. One-paragraph statement

All five frozen worm negatives (CELEGANS01, SNSR-01/02, receptor-sign L2, EXP-WORM-L1) share **one** data-generating
substrate and differ **only** on the model/estimator axis (WP-C, confirmed by verification). The single assumption
WP-C rates **HIGHEST** common-cause risk — **S1, across-animal pooling by identity** (measured across-animal ceiling
ρ≈0.11–0.18; animal idiosyncrasy ≈4.55× the reproducible signal) — was **never varied**. H1 varies exactly that one
axis and holds the rest fixed: **predict a held-out stimulated identity's response profile *within one animal*, from
that animal's *other* single-neuron perturbations**, and ask whether an individual's **own** calibrated model (i) does
**worse** on a *foreign* animal (**N2 — the primary decisive arm**, the simulator-free definition of individual-
specificity) and (ii) beats a **generic/pooled-response** null that uses no individual calibration (**N1 — the
mandatory supporting null**). The experiment is **decisive on the central fork** (structure-insufficient vs
across-animal-channel-exhausted) via the **N2 arm**, which independent verification found **well-powered** (95.5% of the
1,165 held-out instances are N2-defined; all 61 animals have ≥10 N2-defined held stims, median 17). Independent
verification cleared **coverage** (61 usable animals, ~1,165 within-animal held-out instances). This document settles
the remaining gate — **powerability** — and returns **BUILD**, conditioned on a pre-registered per-animal trainability
+ null-adequacy gate and a confirmatory, **τ-swept** power-simulation that is the first gated step and a real abort.

---

## 1. How H1's substrate genuinely DIFFERS from the across-animal negatives (WP-C independence lesson — load-bearing)

WP-C's decisive lesson: the five negatives are **"one well-controlled observation replicated across estimators,"**
because a single choice made once in the CELEGANS01 extraction propagates **bit-identically** through `trials.npz`,
the frozen 145/29 identity split, the ΔF/F observation model, and the stimulus-only 0.129 bar. A within-animal test
that silently re-inherited those choices would be **a sixth estimator on the same observation**, not an independent
test. H1 is designed to **break the one axis that is the named common cause (S1 pooling) while holding the rest
constant** — the textbook "vary one factor" design. Explicit accounting:

| Shared substrate of the 5 negatives | H1 — same, or genuinely different? | Why it matters |
|---|---|---|
| **Across-animal pooling by identity (S1)** | **DIFFERENT — this is the whole point.** No pooling across animals; every prediction is scored on the **same animal's own** held-out responses. | This is the one axis the 5 negatives never varied and that WP-C rates HIGHEST common-cause risk. Varying it is what makes H1 a new observation, not a 6th estimator. |
| **Frozen 145/29 across-animal identity split** | **DIFFERENT — discarded.** H1 generates a fresh **within-animal leave-one-stimulated-identity-out** split *per animal*; the across-animal split is never read. | The committed split *is* the across-animal regime; reusing it would re-inherit S1. |
| **Derived cache `trials.npz`** | **SAME FILE, but used at a different grain.** H1 reads the **per-(stim,resp,animal) single-trial rows** (98,340 trials) — the grain *before* identity-pooling — read-only. | The raw per-animal trials are present in the cache; H1 needs no new extraction and no download, yet does **not** consume the pooled derived values the negatives used. |
| **ΔF/F observation model (S2)** | **SAME (deliberately held fixed).** Same baseline 10 s / response 20 s / conf 0.75 / sign-thr 0.1 window. | Holding S2 fixed is *correct* for isolating S1 — but it is an **asymmetric** choice (see the box below): it is clean for a POSITIVE and an **unexcluded confound for a NEGATIVE**. |
| **amp-Spearman metric** | **SAME (held fixed), applied within-animal.** | Same estimand family as SNSR-01/02 so the result is commensurable; the novelty is the regime, not the metric. |
| **Connectome + inferred sign** | **SAME, and still GENERIC** (Cook 2019 substituted by name). | H1 tests the **evaluation regime**, NOT individual *structure*. A GO means "pooling was the limiter," **never** "we reconstructed this animal's wiring." |

> **The S1/S2 asymmetry (new in v2; load-bearing for the negative branch — MAJOR-4).** H1 varies **one** axis (S1) and
> deliberately holds S2 (the ΔF/F calcium observation model) fixed. For a **POSITIVE** this is clean: S2 can only
> *handicap* a positive (it adds noise the own model must overcome), so a GO robustly shows S1 pooling was a limiter. For
> a **NEGATIVE** it is **not** clean: S2 is itself rated HIGH common-cause risk by WP-C (the untested **H3 calcium-forward-
> model ICR**), so a within-animal negative is **confounded** — S2 could produce it just as well as "structure is the
> limit." Therefore **GO is S2-clean; BOUNDED-NEGATIVE is S2-confounded**, and §6 licenses the two branches **asymmetrically**.

**Reconciliation with WP-F §7 A1 — honest divergence, NOT "the same experiment" (MAJOR-1; attribution corrected in the
pre-freeze fix, NEW-MINOR-1).** v1 claimed H1 and WP-F's A1 are "the same experiment … refines not duplicates." **That
claim is withdrawn.** The two share the *parameter-hierarchy rationale* (T0 pooled vs T1/T2 individual), the
*mismatched-animal control* (Q7c), the *conjunction-of-controls* success criterion, **and the held-out unit itself** —
WP-F §7 A1 is explicitly **"leave-one-stimulated-identity-out,"** the *same* stimulus-held-out grain as H1 (the v2 text's
"WP-F A1 holds out a NEURON" **misdescribed** WP-F §7; corrected here). Where they genuinely diverge is the **null**:
WP-F §7 A1 **mis-ported the Flavell/Hydra within-population low-rank trap** onto that stimulus-held-out design, and **H1
corrects exactly that** on the *same held-out unit* — the low-rank null does not port when nothing of the held stimulus
is observed at test. The distinction that matters is therefore *which null is coherent*, not *which unit is held out*:

- **The Flavell / Hydra / ALLEN01 precedent holds out a NEURON (or a within-worm TIME window)** and predicts it from the
  **observed surrounding population at test** (ALLEN01 incomplete-population class, Q7b/Q9). There, a rank-~3 shared code
  has something to lean on at test, so the low-rank/shared-latent null is a *real, mandatory* trap (a held-out neuron is
  predictable from shared geometry by construction). **This is the regime WP-F §7 A1 borrowed its null from — but A1's own
  held-out unit is a *stimulus*, not a neuron, so the borrowed low-rank null does not fit A1's design either.**
- **H1 (and WP-F §7 A1) hold out a whole STIMULATED IDENTITY** and predict its entire responder profile with **nothing of
  that stimulus observed at test** (§3). A pure unsupervised PCA/pPCA of the train response matrix **cannot** predict a
  fully-held-out stimulus row — it has no latent coordinate for it and collapses to a per-responder marginal (≈ the
  stimulus-only bar).

So the Flavell within-animal low-rank null **does not port** to H1 — nor to WP-F §7 A1 as originally written; porting it
verbatim (v1, and A1's own null) would have made Δ_pop either incoherent (PCA can't score the held stimulus) or a
relabelled "connectome beats stimulus-only" (≈ SNSR-01's +0.0225), which does **not** kill the confound it was named to
kill. H1 is therefore the **corrected** form of A1's shared stimulus-held-out design: it keeps A1's rationale and its N2
control, but **re-specifies N1** to a held-out-stimulus-coherent null (§2) and **retires** the mis-ported Flavell low-rank
trap. Where they touch, this document is the operative pre-registration for the **stimulus-held-out** regime; the
genuinely *neuron*-held-out regime (the Flavell/Hydra/ALLEN01 class) remains a **different future experiment**.

---

## 2. Hypothesis, falsifier, and the two mandatory pre-committed nulls (coherently pinned)

**Paradigm (pinned, v2).** **Held-out-STIMULUS, within-animal.** Leave one stimulated identity out at a time; predict
that animal's responders to the held-out stimulated identity from that animal's *other* single-neuron perturbations.
Coverage supports this grain (61 animals, ~1,165 instances); the held-out-NEURON regime is WP-F's separate A1 (§1).

**H1 (falsifiable).** Evaluated within one animal, an **individual-calibrated** connectome+sign model (per-animal DOF
pinned in §3) predicts held-out **[MEASURED]** responses such that:
- **(N2 — PRIMARY) the own-calibrated model does WORSE on a mismatched (foreign) animal** than on its own held-out
  responses (own-animal advantage `Δ_mm > 0`), **and**
- **(N1 — MANDATORY SUPPORTING) the own-calibrated model beats a generic/pooled-response null** that uses no individual
  calibration (own-animal advantage `Δ_pop > 0`),

with animal-clustered CIs excluding 0 at a pre-registered MDE, **after** the own model clears the per-animal trainability
gate **and** the null clears its symmetric null-adequacy check (§3).

**Why N2 is primary (re-centring — MAJOR-1 + MINOR-4).** N2 is the **cleanest resolver of the central fork** and the
review's verified-powered, simulator-free arm: it is a contrast between **two real animals' data** under a transferred
model (no simulator self-reference, no null-specification ambiguity), it is the textbook definition of individual-
specificity (the own-fitted model must do *worse* on a foreign animal), and verification found it **well-covered**
(95.5% of 1,165 instances N2-defined; all 61 animals ≥10 N2-defined held stims, median 17 — v1 under-sold this). The
decisive-power MDE (§4) is therefore computed **primarily on Δ_mm**. N1 is retained as a **mandatory supporting null**
(a GO requires both) but is **not** the primary decisive statistic.

**Falsifier.** The own model does **not** beat the mismatched-animal control (Δ_mm upper bound < δ_equiv) **and/or** does
not beat the generic/pooled null (Δ_pop upper bound < δ_equiv) — *while the own model has cleared its per-animal
trainability gate and the null has cleared its null-adequacy check (§3)* → the convergent negatives are **not merely an
across-animal pooling (S1) artifact** (subject to the S2 caveat, §1/§6).

### The two MANDATORY pre-committed nulls (both required; neither optional; each coherent for held-out-STIMULUS)

**N1 — generic/pooled-response null (the held-out-stimulus-coherent shared-information null).**
*What it kills:* a within-animal "win" that is really **generic structure predicting any stimulus from shared/pooled
information**, with no individual calibration doing work — i.e. the trivial-marginal and generic-anatomy confounds. It is
the *held-out-stimulus-appropriate* replacement for the (inapplicable) Flavell within-animal low-rank trap (§1).
*Construction (pinned to ONE coherent form that can actually predict a fully held-out stimulus):* a **leakage-safe
low-rank regression from a GENERIC-ANATOMY stimulus feature → responder amplitudes**. Input = a feature vector of the
**held-out stimulated identity** computed from the **generic Cook connectome only** (its generic out-edge/sign/degree
profile onto the shared responder set — carrying *no* per-animal calibration). Output = the responder amplitude profile.
Fit on that animal's **TRAIN stimulated identities only** (the held stimulus and its responders never enter the fit),
rank cross-validated over k∈{1,2,3,5,8}, **max-over-k reported as the strongest null**. Because the input is a feature of
the held stimulus, the null **can** predict a fully-held-out stimulus row — it is **not** a relabelled stimulus-only
marginal (which ignores *which* identity was stimulated). `Δ_pop = skill_own − skill_N1`, per animal, animal-clustered.
*Explicit confound controlled:* "own win is generic structure / low-rank anatomy geometry, not this animal." The
stimulus-only grand marginal (0.129) is retained as a **reference bar**, not as N1 (it is a weaker bar than N1).

**N2 — mismatched-animal control (PRIMARY; individual-specificity proper).**
*What it kills:* a "win" that is really **generic structure predicting any animal** (not *this* animal). The definition
of individual-specific is that the own-calibrated model does **worse** on a foreign animal.
*Construction:* for each ordered animal pair (A→B) that **share** the held (stim,resp) identities, score A's
individual-calibrated model on B's held-out responses; `Δ_mm = skill_own − skill_foreign`, animal-clustered, with the
foreign side taken as a **single-swap** contrast (the difference taken *inside* each A→B swap, never own − mean-of-foreign;
the R2 F2 fix imported from the Flavell design). Swaps are a nested resampling level inside the animal cluster.
*Pre-run overlap gate (now known to be slack — MINOR-4):* the contrast is defined only on **shared** (stim,resp)
identities between the pair. Verification at the instance grain shows **95.5%** of the 1,165 held-out instances are
N2-defined and **all 61 animals** have ≥10 N2-defined held stims (median 17), so the abort gate is **unlikely to trigger**.
The gate is kept as SNSR-03 discipline (abort arm c to INCONCLUSIVE if the N2-defined instance count falls below the §4
threshold), but the design no longer treats N2 as the fragile arm — it is the **powered, primary** one.

These two nulls are the ONLY two the task pre-commits as mandatory; the additional conjunction controls (held-out-by-
condition, strongest-anatomical-proxy, no-self-consistency) are carried from WP-F Q7 and listed in §5 as supporting.

---

## 3. Leakage-safe design + the pre-registered SYMMETRIC trainability/null-adequacy gate

**Unit of analysis.** The resampling / CI unit is the **ANIMAL** (61 clusters), **never** the instance or the trial
(the Hydra/fly power trap). All CIs are animal-clustered (cluster bootstrap over the 61 animals; N2 swaps nested inside).

**Per-animal fitted DOF (pinned — MINOR-1).** The own model is the **frozen CELEGANS01 twin parameterization**: a generic
Cook connectome + `[INFERRED]` sign, with exactly **3 per-animal scalars** — `alpha` (global gain), `w_gj` (gap-junction
weight), and the sign-threshold — fit by **grid search on that animal's TRAIN stimulated identities only**. **No per-edge
free parameters** (per-edge fitting would overfit ~10 single-trial train conditions and is excluded by pre-registration).
3 DOF/animal keeps the fit auditable and the overfitting/leakage surface small; the grid and the scalar selection read
TRAIN stims only, with the held stimulus, its responders, and its trials excluded from every selection.

**Leakage-safe split (per animal).** For each usable animal: hold out one stimulated identity at a time
(leave-one-stim-out over its eligible held-out targets); fit every model (own, N1 generic/pooled null, foreign) on that
animal's **remaining** stimulated identities and their responders **only**. The held-out stimulated identity, its
responder set, and its trials are excluded from: the individual calibration, the N1 fit (and its rank CV), and any
hyperparameter choice. No across-animal information enters the own-model fit.

**Coverage (audited, read-only, from `trials.npz`; verification pass, independently reproduced):** 104 animals; 222
distinct stimulated identities; median 12 stim-ids/animal; **eligible held-out targets** (stim-ids with ≥5 distinct
responses) median 12; **61 animals usable** at ≥11 eligible stim-ids (≥10 train + 1 held); **~1,165 within-animal
(animal × held-stim) instances**; **median 57 responders per eligible instance** (corrected in v2 — MINOR-3; v1's "~30"
was conservative); **81.4% of conditions single-trial** (median 1, p90 2; intra single-trial reliability ρ≈0.61).

**THE real powerability risk — and the SYMMETRIC gate that makes BOTH branches honest (MAJOR-3).** Per-animal training is
**thin**: ~11 stimulated identities, **single-trial**. If ~11 single-trial conditions are too few for a model to achieve
skill materially above its own shuffle, that model sits at the floor and any Δ involving it is an artifact of training-set
size, not biology. v1's gate was **pooled and own-model-only**, which leaves two live failure modes; v2 closes both,
symmetrically:

> **GATE A — PER-ANIMAL TRAINABILITY FILTER (closes false-BOUNDED-NEGATIVE / floor dilution).** An animal enters the Δ
> contrasts **only if its own model clears its own within-animal label-shuffle** (per-animal skill > 0 vs a within-animal
> shuffle null, at a pre-registered per-animal threshold). Floored animals (own model ≈ shuffle on ~11 single-trial
> conditions) are **excluded**, not averaged in — otherwise they contribute Δ≈0 and dilute a pooled Δ toward a *false*
> BOUNDED-NEGATIVE that is really "a minority couldn't fit." The decisive Δ is reported **both** on the qualifying subset
> **and** on all 61 animals, and a verdict requires the two to **agree** (sign + significance); divergence →
> INCONCLUSIVE (training-limited), never BOUNDED-NEGATIVE.
>
> **GATE B — SYMMETRIC NULL-ADEQUACY CHECK (closes false-GO / under-fit null).** For each included animal, the **null**
> (N1's generic-anatomy regression; and the foreign model for N2) must **also** clear its own trainability floor — i.e.
> the null must itself achieve skill above *its* within-animal shuffle on TRAIN. A GO cannot ride "own fits, null
> couldn't be fit": if the null is under-fit on an animal, that animal is **INCONCLUSIVE for that contrast**, not GO.
> (max-over-k on N1 partially self-protects, but the explicit check is mandatory and pre-registered.)

**GATE A/B shuffle machinery — PINNED (pre-freeze fix, NEW-MINOR-2).** Both gates are decided by a within-animal
label-shuffle test, numerically frozen here before any real-response scoring:
- **Shuffle construction:** permute the responder-amplitude labels *within* the animal's held-out instances (breaking the
  stimulus→responder mapping while preserving each instance's responder-set size and the animal's amplitude marginal).
  **`n_shuffle = 1000`** permutations per animal per model, seeded deterministically (`seed = 20261125 + animal_index`).
- **Per-animal significance:** one-sided; a model (own, or a null) **clears its floor** for that animal iff its observed
  within-animal skill exceeds the **95th percentile** of its 1,000-shuffle null (nominal per-animal **α = 0.05**),
  equivalently a per-animal shuffle p-value `p_a = (1 + #{shuffle ≥ observed}) / (1 + n_shuffle)`.
- **Multiple-testing across the 61 per-animal tests:** the 61 simultaneous per-animal trainability tests (GATE A) are
  corrected by **Benjamini–Hochberg FDR at q = 0.05**; an animal **enters the Δ contrasts (GATE A) iff its own-model
  BH-adjusted `p_a < 0.05`**. The per-animal null-adequacy tests (GATE B) are BH-corrected **separately within each
  contrast family** (N1 family; N2-foreign family), and an animal is **null-adequate for a contrast iff that null's
  BH-adjusted `p_a < 0.05`** in its family. Floored / under-fit animals route to exclusion (GATE A) or per-contrast
  INCONCLUSIVE (GATE B), never to a Δ.
- **N_c feeds the MDE:** the count of animals passing GATE A is **`N_c`**, which drives the §4 MDE via `sqrt(N_c)`.
  Because GATE A can shrink N_c below 61, the confirmatory power-sim (§4) **reports MDE sensitivity across the plausible
  qualifying-N_c range** (not only the optimistic N_c = 61), and a GO requires `MDE(τ_max) < δ_equiv` at the *realistic*
  N_c, not merely at 61.

**If, after GATE A, the qualifying subset is too small for the §4 MDE**, the verdict is **INCONCLUSIVE (training-limited)**
— the thin per-animal single-trial training, not the biology, bounded the test (SNSR-03 precedent). Power for the Δ
contrasts comes from **pooling the paired per-animal differences across the qualifying animals**, not from any single fit.

---

## 4. DECISIVE-POWER / MDE ANALYSIS — **THE GATE** (design-stage estimate; [MODEL-PREDICTED])

The open question verification left: *can pooling across the qualifying animals power a decisive verdict despite thin
per-animal training?* The answer is a minimum-detectable-effect (MDE) on the **animal-mean paired ADVANTAGE** — anchored,
in v2, to the **own-vs-null advantage** (Δ_mm primary, Δ_pop supporting), **never** to the absolute intra-vs-across gap.

**Estimand.** The decision statistic is the mean over animals of a **paired, within-animal** advantage (`Δ_mm` or
`Δ_pop`), both scored on the **identical** held-out responses per animal (own vs foreign; own vs generic/pooled null).
Because the contrast is paired on the same responses, the dominant per-instance rank-metric noise **cancels**, leaving a
much smaller paired-difference variance — this is the design's source of power. **The quantity the MDE must sit under is
this ADVANTAGE, not the absolute skill a within-animal model reaches** (the null *also* reaches within-animal
predictability — that is its job — so the advantage can be small even when absolute within-animal skill is high; the v1
"recover 10–20% of the 0.61-vs-0.11 gap → Δ≈0.05–0.1" anchor is **withdrawn**, MAJOR-2).

**MDE (two-sided α=0.05, power 0.80, animal-clustered, N_c = qualifying animals ≤ 61):**

```
MDE(τ) ≈ (z_0.975 + z_0.80) · σ_between(τ) / sqrt(N_c)
       = 2.80 · σ_between(τ) / sqrt(N_c)        [= 0.358·σ_between at N_c = 61]
σ_between(τ) = sqrt( τ² + s_a² )
```

where **`τ`** = SD across animals of the per-animal paired **advantage** (genuine between-animal heterogeneity in the
own-vs-null advantage — *this is the dominant, previously-asserted term*), and **`s_a`** = within-animal sampling error
of each per-animal Δ (~11 paired LOO instances, single-trial, median 57 responders).

**τ is now DERIVED, not asserted (MAJOR-2).** τ is estimated **from data, leakage-safe**, in two independent ways that the
confirmatory power-sim must reconcile:
1. **Empirical (train-only) bound.** Compute, on **TRAIN folds only**, each animal's paired advantage (own-train-skill −
   null-train-skill), take the **between-animal SD**, and **subtract the within-animal sampling component** (bias-correct
   for s_a) to isolate τ̂. This uses no held-out responses and leaks nothing into the confirmatory contrast.
2. **Prior sweep.** Treat τ as unknown over a plausible range `τ ∈ [0, τ_max]` with `τ_max` set to the **upper 90% bound**
   of τ̂ from (1), and **report MDE as a function of τ**, not a point.

**GO-to-run power gate (hardened — MAJOR-2).** The confirmatory power-sim must show the **upper-τ MDE** (at `τ_max`, on the
qualifying N_c) is **still below δ_equiv**:

```
GATE:   MDE(τ_max) < δ_equiv   on the PRIMARY arm (Δ_mm)   →   powerability cleared
        otherwise  →  NO-GO-TO-BUILD at this gate (SNSR-03 discipline)
```

**Illustrative design-stage band (to be replaced by the sim; [MODEL-PREDICTED]).** With median 57 responders (not 30),
per-instance paired-difference SD ≈ 0.06–0.10 → averaged over ~11 instances, `s_a` ≈ 0.018–0.030. For a plausibly-large
advantage-heterogeneity `τ` up to ~0.10 (idiosyncrasy is 4.55× signal, but heterogeneity in the *advantage* is a
fraction of that), `σ_between(τ_max=0.10) = sqrt(0.10² + 0.025²) ≈ 0.103` → `MDE ≈ 0.358 × 0.103 ≈ 0.037`, which **exceeds
δ_equiv = 0.0225**. At `τ ≈ 0.05`, `MDE ≈ 0.020 < δ_equiv`. **The gate therefore genuinely binds:** whether H1 is powered
depends on where the *empirically-estimated* τ_max lands, and the confirmatory sim — not this prose — decides it. This is
the correction the review required: the verdict no longer lives inside an assumed-τ band.

**What the confirmatory power-sim must do (first gated BUILD step; now a REAL abort gate):**
1. Generate synthetic per-animal held-out responses calibrated to the **measured two-level noise** (readout σ_w≈0.06–0.09;
   across ρ=0.11; intra ρ=0.61) on the **real coverage** (qualifying animals × real per-animal stim counts, single-trial,
   median 57 responders).
2. **Inject an explicit between-animal advantage-heterogeneity term τ** (absent from v1's response-noise-only sim, which
   could only bound the H0 SD and never the σ_between that contains τ — the review's central MAJOR-2 point) and **sweep τ**
   over `[0, τ_max]` from the empirical estimate above.
3. Target the **own-vs-null ADVANTAGE** effect-size distribution (Δ_mm, Δ_pop), not the absolute skill gap.
4. Report **MDE(τ)** and confirm **MDE(τ_max) < δ_equiv on Δ_mm** (and that Δ_pop reaches its own threshold) **before** any
   real-response scoring. If not, **NO-GO-TO-BUILD**.

**δ_equiv commensurability (MINOR-2).** δ_equiv = +0.0225 is SNSR-01's *across-animal* skill-difference; H1 applies it to
a *within-animal paired advantage*. Both are **amp-Spearman differences on the same metric**, differing only in regime;
the within-animal **paired** contrast has **lower** variance (noise cancels), so porting the across-animal effect size as
the detection floor is **conservative on the detection side**. The power-sim expresses **MDE, τ, and δ_equiv in the same
within-animal paired-advantage units** so they are directly commensurable, and reports whether δ_equiv needs re-expression
in the paired scale before the run-once.

---

## 5. Supporting controls (carried from WP-F Q7; conjunction for a GO, not the two decisive gates)

A GO requires the two mandatory nulls (N2 primary, N1 supporting) **and** these supporting conditions, each killing a
specific paid-for failure mode:

- **(a) Held-out by condition, within animal** — the split itself (§3); predicts [MEASURED] responses never seen, not
  self-consistency.
- **(d) Beats the strongest anatomical/degree proxy, pre-registered** — the Flavell lesson (beating a weak 2-scalar
  proxy is a low bar; `V3_HELDOUT_REVIEW`). The confound to beat is the strongest available degree/participation
  proxy, fixed before the run. (Note: N1's generic-anatomy regression is already a strong anatomy null; (d) is the
  degree/participation proxy on top of it.)
- **(e) NOT scored against its own simulation** — the target is always held-out [MEASURED] ΔF/F; simulation
  self-consistency is excluded from every verdict.
- **Uncertainty propagation** — carry the solution ensemble (passive endpoint → flat likelihood ridge; WP-F Q5), score
  against the reliability ceiling (ρ≈0.61 intra single-trial, not 1.0), animal as resampling unit throughout;
  threshold-crossing uncertainty → INCONCLUSIVE, not a forced verdict.
- **(f) Train-size covariate for Δ_mm — PRE-REGISTERED (pre-freeze fix, NEW-MINOR-3).** Because the primary N2 arm pairs
  an own model (trained on B's stims) against a foreign model (trained on A's stims), a per-swap difference in
  *training-set size* `(own_train_size − foreign_train_size)` is a second-order "better-trained, not individual"
  confound on the now-primary arm. Pre-register a check that Δ_mm is **not** explained by it: compute the **partial
  correlation** of the per-swap advantage with `(own_train_size − foreign_train_size)` (animal-clustered), and **regress
  that difference out as a covariate**; a GO requires the covariate-adjusted Δ_mm to **survive** (remain > δ_equiv at the
  animal-clustered MDE). If the advantage is materially attenuated by the adjustment → **INCONCLUSIVE (train-size-
  confounded)**, not GO. (This is a real-run interpretation guard; it does not change the synthetic power-sim's inputs.)

---

## 6. Decision rule (SNSR-03-disciplined) + honest prior + what each branch means for the central fork

**Pre-registered equivalence margin** `δ_equiv` = the SNSR-01 first-hop increment **+0.0225** (the smallest worm effect
the program has treated as real; commensurability argued in §4 / MINOR-2). A win must clear δ_equiv at the animal-clustered
MDE; a bounded-negative must place a tight upper bound **below** δ_equiv.

| Verdict | Condition | Meaning for the central fork — **with the S2 asymmetry carried in (MAJOR-4)** |
|---|---|---|
| **GO-positive** | Own model clears per-animal trainability (GATE A) **AND** null clears null-adequacy (GATE B) **AND** Δ_mm > δ_equiv (N2, primary) **AND** Δ_pop > 0 (N1, supporting), animal-clustered CIs exclude 0 at MDE, robust across the subset-vs-all-61 report | **The across-animal CEILING/pooling (S1), not structure, was the binding constraint.** Individual calibration carries individual-specific signal in the favourable regime → the convergent negatives were (at least partly) a **pooling artifact**. **S2-CLEAN:** the retained ΔF/F model only handicaps a positive, so a GO survives it. **Reframes — does NOT overturn — the scoped (across-animal) claim.** Does **NOT** license "we reconstructed this animal's wiring" (connectome still generic). Routes the program back to within-animal / individual evaluation. |
| **BOUNDED-NEGATIVE-DECISIVE (scoped)** | Own model clears GATE A **AND** null clears GATE B **AND** tight animal-clustered upper bound **below** δ_equiv on Δ_mm (and Δ_pop) | **S1 across-animal pooling was NOT the SOLE binding constraint** — individual re-splitting did not recover individual-predictive signal in the favourable regime. **S2-CONFOUNDED (asymmetry):** this does **NOT** license "structure (as opposed to the observation model) is the limiter → MMB/B1," because the retained **S2 (calcium forward model, the untested H3 ICR)** is an **unexcluded** ceiling that could equally produce the negative. What it **licenses:** "S1 pooling is excluded as the sole cause; the forward path is to **exclude S2 next (run H3 / WP-F A2 calcium re-scoring)**, after which — and only after which — a persisting negative would license the MMB / measured-weights (B1) case." A clean, decision-relevant *narrowing*, not a hand-off to B1. |
| **INCONCLUSIVE → report + retire** | Own model FAILS GATE A on too many animals (subset too small for §4 MDE), OR null FAILS GATE B, OR confirmatory power-sim shows MDE(τ_max) > δ_equiv, OR subset-vs-all-61 disagree, OR N2 overlap below threshold | Training-limited / underpowered — **do not over-read** (SNSR-03). Report the bound; retire the endpoint; the fork stays open. |

**Honest prior (analyst judgement, [MODEL-PREDICTED]; stated to prevent auto-positive reading):** given (i) the large
*real* idiosyncrasy term (4.55× signal) that *could* be recoverable within-animal, against (ii) genuinely thin per-animal
single-trial training, (iii) SNSR-01's within-regime positive being only +0.0225, and (iv) the hardened upper-τ gate that
can now flip the verdict to NO-GO, my prior is roughly **~35% GO-positive · ~30% BOUNDED-NEGATIVE-DECISIVE (scoped,
S2-residual) · ~35% INCONCLUSIVE (trainability-/power-limited)**. The dominant risk is INCONCLUSIVE from thin training or
an upper-τ MDE above δ_equiv — which is exactly why the symmetric gate (§3) and the τ-swept power argument (§4) are
load-bearing. **Both of the first two branches are decisive for the central fork** (the negative now *scoped*, not
over-licensed); **even the INCONCLUSIVE branch is bounded and honest.** No branch manufactures a positive.

---

## 7. Honest ceilings that bound EVERY branch (no branch reconstructs an individual)

- The connectome is **GENERIC** (Cook 2019 substituted by name). H1 tests the **evaluation regime (pooling)**, **NOT**
  individual *structure*. A GO means "pooling was the limiter," not "we reconstructed this worm's wiring." Individual
  *structure* still needs per-animal paired structure+function data (**data-blocked**).
- **Single-trial** intra reliability (ρ≈0.61; median 1 trial/condition) caps attainable skill; k-averaging to 0.93 is
  **not** available in open data. H1's true estimand sits **below** 0.61 and is unpinned; the power argument assumes only
  that the MDE is below a fraction of the headroom, not that 0.61 is achievable.
- **Calcium ≠ spikes**; sign/weights remain **[INFERRED]**. **S2 (the ΔF/F observation model) is held fixed and is the
  asymmetric caveat of §1/§6:** it only handicaps a GO, but it is an **unexcluded confound on a BOUNDED-NEGATIVE** (the
  H3 ICR). H1 is **method-validation of the regime (S1) claim**, explicitly **not** biological reconstruction.
- **[MEASURED]** (the held-out responses) vs **[INFERRED]** (structure/sign) vs **[MODEL-PREDICTED]** (the forward
  model + all MDE/power/τ numbers) kept distinct throughout.

---

## 8. VERDICT — **BUILD** (conditioned; the power-gate is now a genuine abort, not self-fulfilling)

**BUILD.** Coverage is ample (verification: 61 usable animals, ~1,165 within-animal instances; N2 defined on 95.5% of
instances, all 61 animals ≥10). With the four MAJOR fixes applied, the remaining gate — **decisive powerability** — is
**testable, not pre-decided**: the animal-clustered **MDE(τ)** on the **primary Δ_mm** advantage must clear δ_equiv **at
the empirically-estimated upper τ**, and the design-stage band (§4) shows this genuinely binds (it passes at τ≈0.05, fails
at τ≈0.10), so the confirmatory power-sim is a **real** abort gate. H1 is the **logically-prior ICR test** (an MMB /
measured-weights conclusion is not licensed while the across-animal pooling confound stands — WP-C Part G), it is
**re-centred on the verified-powered, simulator-free N2 arm**, and its negative branch is now **scoped** (S1, not S2).

**BUILD is conditioned on (pre-registered, in order):**
1. **Confirmatory, τ-SWEPT power simulation** (first gated step; NOT a sweep over the real responses): derive τ̂ from
   leakage-safe train-only advantages, inject an explicit advantage-heterogeneity term, target the **own-vs-null
   advantage**, and confirm **MDE(τ_max) < δ_equiv on Δ_mm** (and Δ_pop reaches threshold, and N2 overlap reaches its
   threshold) **before** any real-response run.
2. **Symmetric per-animal gate** wired in: **GATE A** (per-animal trainability inclusion filter + subset-vs-all-61
   robustness) and **GATE B** (null-adequacy), so neither a thin-training floor (false BOUNDED-NEGATIVE) nor an under-fit
   null (false GO) can contaminate a verdict.
3. **The two mandatory nulls coherently pinned** (N2 mismatched-animal primary; N1 generic-anatomy-feature regression
   supporting, max-over-k, not the stimulus-only marginal) and the supporting conjunction (§5) frozen before any
   real-response scoring; animal as the resampling unit throughout; the 3-scalar per-animal DOF (§3) frozen.
4. **Negative-licensing scoped** (§6): a BOUNDED-NEGATIVE excludes S1-as-sole-cause only and routes to **H3/A2 calcium
   re-scoring next**, never directly to B1.

**Path:** BUILD → **confirmatory re-review** (of this v2 pre-registration + the τ-swept power-sim) → freeze → **run-once**
(director-gated). **This document launches nothing.** If the confirmatory power-sim shows **MDE(τ_max) > δ_equiv** on the
real coverage, the verdict flips to **NO-GO-TO-BUILD** at that gate (SNSR-03 discipline) — the analytical BUILD is
explicitly falsifiable by its own first step, and v2 has *hardened* that falsifiability (upper-τ, not point-τ).

---

## 9. Discipline / what was and was NOT done

Design + feasibility only. Read-only throughout: the cited OBRI docs, the Flavell precedent, the B1 feasibility study,
the frozen negatives, and the already-verified `trials.npz` coverage counts (no new load launched in this revision; the
counts are the verification pass's, independently reproduced there). **No sweep launched, no compute job, no real-response
scoring, no data committed, no download.** No frozen fit, `.22`, forge-train, DB listener, or ORKB record modified or
write-queried. No biological ground truth invented; no simulation self-consistency claimed as fidelity; MEASURED /
INFERRED / MODEL-PREDICTED and Identified / Reconstructed kept strictly distinct. Negatives preserved. All MDE/power/τ
figures are **design-stage analyst estimates** to be confirmed by the gated, τ-swept power simulation. This
pre-registration promotes nothing to ORKB; any consequential promotion requires the confirmatory adversarial re-review
named in §8.

*Sources: the cited OBRI docs; the Flavell held-out-neuron/time precedent (`experiments/EXP-INDIV-FUNC/`); DANDI:001075
(Randi/Leifer) via the committed `trials.npz` cache coverage counts (read-only, from the verification pass); ORKB `.20`
prior art read-only as cited in the source docs. Prior art (Cook 2019; Randi/Leifer; Witvliet 2021; Campagnola 2022) as
cited in the source docs.*

---

## Review response (v2) — point-by-point closure of `DESIGN_REVIEW.md` @ 557eaeb

**Disposition: all 4 MAJOR + 4 MINOR closed. Verdict moves CHANGES-REQUIRED → ready for confirmatory re-review → the
τ-swept power-sim (the first gated BUILD step).** The review's two "must-fix-before-the-power-sim" items (MAJOR-1, MAJOR-2)
are closed first; MAJOR-3/4 are closed in the frozen pre-registration as required.

### MAJOR-1 — N1 under-specified / internally inconsistent / ported Flavell trap does not transfer → **CLOSED**
*Fix (quoted from §1–§2):* the paradigm is pinned to **"Held-out-STIMULUS, within-animal"**, and the design is
**"re-centred on the N2 own-vs-mismatched-animal arm … as the primary decisive statistic."** The internal inconsistency
(v1's "pooled" hypothesis bullet vs "within-animal low-rank" construction) is removed: N1 is **one** construction — a
**"leakage-safe low-rank regression from a GENERIC-ANATOMY stimulus feature → responder amplitudes … Because the input is
a feature of the held stimulus, the null can predict a fully-held-out stimulus row — it is not a relabelled stimulus-only
marginal."** The non-transferring Flavell trap is explicitly retired: **"the Flavell within-animal low-rank null does not
port to H1 … H1 holds out a whole STIMULATED IDENTITY … with nothing of that stimulus observed at test."** The false
"same experiment" reconciliation with WP-F A1 is **withdrawn and replaced**: **"That claim is withdrawn … H1 is the
held-out-STIMULUS sibling of A1, not the same experiment … WP-F … owns the neuron-held-out regime (ALLEN01 class), which
is a different future experiment."** Because the review confirmed N2 "is well-specified and adequately covered" and sound,
**H1 is re-centred on N2** with Δ_pop demoted to a mandatory **supporting** null (the task's explicit invited call), and
the central fork is resolved by the simulator-free own-vs-foreign contrast. *This closes the "Δ_pop risks being a
relabelled SNSR-01 (+0.0225)" crux: the decisive statistic is now Δ_mm, and N1 is anatomy-feature-based, not the marginal.*

### MAJOR-2 — σ_between/τ asserted; power-sim can't validate τ; wrong (absolute) effect anchor → **CLOSED**
*Fix (quoted from §4):* τ is **derived**, not asserted — **"τ is estimated from data, leakage-safe"** via (1) a
**"train-only"** between-animal SD of the paired advantage bias-corrected for s_a, and (2) a **"prior sweep … report MDE
as a function of τ."** The power-sim is upgraded to validate τ: **"inject an explicit between-animal advantage-
heterogeneity term τ (absent from v1's response-noise-only sim …) and sweep τ."** The gate is hardened to the upper τ:
**"GATE: MDE(τ_max) < δ_equiv on the PRIMARY arm (Δ_mm) → powerability cleared; otherwise → NO-GO-TO-BUILD."** The wrong
anchor is withdrawn: **"the v1 'recover 10–20% of the 0.61-vs-0.11 gap' anchor is withdrawn"**; the MDE now sits under the
**"own-vs-null ADVANTAGE, not the absolute skill."** The §4 band shows the gate genuinely binds (passes at τ≈0.05, fails
at τ≈0.10), so the verdict **"no longer lives inside an assumed-τ band."**

### MAJOR-3 — pooled, own-model-only gate → floor dilution + no null-adequacy → **CLOSED**
*Fix (quoted from §3):* the gate is now **per-animal and symmetric.** **GATE A** — **"An animal enters the Δ contrasts
only if its own model clears its own within-animal label-shuffle … Floored animals … are excluded, not averaged in …
The decisive Δ is reported both on the qualifying subset and on all 61 animals, and a verdict requires the two to agree
… divergence → INCONCLUSIVE … never BOUNDED-NEGATIVE."** **GATE B** — **"the null … must also clear its own trainability
floor … A GO cannot ride 'own fits, null couldn't be fit': if the null is under-fit on an animal, that animal is
INCONCLUSIVE for that contrast, not GO."** This closes both the false-BOUNDED-NEGATIVE (floor dilution) and false-GO
(under-fit null) paths the review named.

### MAJOR-4 — BOUNDED-NEGATIVE over-licenses under retained S2 → **CLOSED**
*Fix (quoted from §1, §6, §7):* the S2 asymmetry is stated and **carried into the decision table**. §1: **"GO is
S2-clean; BOUNDED-NEGATIVE is S2-confounded."** §6 BOUNDED-NEGATIVE row: **"S1 across-animal pooling was NOT the SOLE
binding constraint … This does NOT license 'structure … is the limiter → MMB/B1' because the retained S2 (calcium forward
model, the untested H3 ICR) is an unexcluded ceiling … the forward path is to exclude S2 next (run H3 / WP-F A2 calcium
re-scoring) … only after which would a persisting negative license the MMB … (B1) case."** The §6/§7 internal
inconsistency (v1 conceded S2 in §7 but licensed past it in §6) is resolved: a bounded-negative now routes to **H3/A2**,
never directly to B1.

### MINOR-1 — per-animal fitted DOF unspecified → **CLOSED**
§3 pins it: **"exactly 3 per-animal scalars — `alpha` (global gain), `w_gj` (gap-junction weight), and the sign-threshold
— fit by grid search on that animal's TRAIN stimulated identities only. No per-edge free parameters."** (The frozen
CELEGANS01 twin parameterization; auditable, small overfitting/leakage surface.)

### MINOR-2 — δ_equiv ported across estimands → **CLOSED**
§4 argues commensurability rather than assuming it: both are **"amp-Spearman differences on the same metric, differing
only in regime; the within-animal paired contrast has lower variance … so porting the across-animal effect size as the
detection floor is conservative"**; the power-sim **"expresses MDE, τ, and δ_equiv in the same within-animal paired-
advantage units … and reports whether δ_equiv needs re-expression."**

### MINOR-3 — ~30→~57 responders slip → **CLOSED**
§3 coverage and §4 corrected: **"median 57 responders per eligible instance (corrected in v2 — MINOR-3; v1's '~30' was
conservative)"**; the per-instance SD and s_a in §4 are recomputed on 57, not 30.

### MINOR-4 — N2 under-sold; it is actually well-powered → **CLOSED**
§0/§2 corrected to credit N2: **"95.5% of the 1,165 held-out instances are N2-defined; all 61 animals have ≥10 N2-defined
held stims, median 17 — v1 under-sold this."** The abort gate is kept as SNSR-03 discipline but reframed as **"unlikely to
trigger"**, and N2 is promoted to the **primary** decisive arm (dovetailing with MAJOR-1).

**Net:** H1 **v2** is genuinely buildable and **ready for a confirmatory re-review → the τ-swept power-sim**. It is **not**
NO-GO-to-build: the fixes are closable, the N2 arm is verified-powered and simulator-free, and the power gate is now a
real abort (upper-τ) rather than a self-fulfilling one — so if the empirical τ_max pushes MDE above δ_equiv, the design
honestly returns NO-GO-TO-BUILD at that first gated step.

---

## Pre-freeze fixes (NEW-MINOR 1–3) — applied to freeze this pre-registration

The confirmatory re-review `DESIGN_REVIEW_v2.md` returned **CLEAR-TO-BUILD** (0 BLOCKER, 0 MAJOR-open, all 4 MAJOR / 4
MINOR genuinely closed) and left **3 NEW-MINOR pre-freeze items**. All three are now closed in-text, freezing v2 →
**v2-frozen**:

- **NEW-MINOR-1 (A1-divergence prose accuracy) — CLOSED in §1.** The v2 text said "WP-F A1 holds out a NEURON"; WP-F §7 A1
  is in fact **"leave-one-stimulated-identity-out"** (a *stimulus*-held-out design, the same unit as H1). §1 now states
  the honest relationship: H1 and WP-F §7 A1 **share the held-out unit**, and **H1 corrects A1's mis-ported Flavell/Hydra
  low-rank null** on that same unit; the genuinely neuron-held-out regime is the Flavell/Hydra/ALLEN01 class (a different
  future experiment). Documentation-only; the N1 re-specification is unaffected.
- **NEW-MINOR-2 (GATE A/B shuffle machinery) — CLOSED in §3.** Pinned: within-animal label-shuffle, **n_shuffle = 1000**,
  per-animal one-sided **α = 0.05** (observed skill > 95th shuffle percentile), **Benjamini–Hochberg FDR q = 0.05** across
  the 61 per-animal trainability tests (GATE A) and separately within each null family (GATE B). N_c = #animals passing
  GATE A drives the §4 MDE via √N_c, and the power-sim reports MDE sensitivity across the realistic N_c range.
- **NEW-MINOR-3 (train-size covariate for Δ_mm) — CLOSED in §5(f).** Pre-registered partial-correlation / covariate
  adjustment of the primary Δ_mm against the per-swap `(own_train_size − foreign_train_size)` difference; a GO requires
  the covariate-adjusted Δ_mm to survive > δ_equiv, else INCONCLUSIVE (train-size-confounded). Guards the now-primary N2
  arm against the second-order "better-trained, not individual" path; does not alter the synthetic power-sim inputs.

With these applied, this document is the **frozen pre-registration** the τ-swept confirmatory power-sim (`power_sim.py`,
the first gated BUILD step) runs against. The power-sim remains a genuine abort: `MDE(τ_max) < δ_equiv` → GO-TO-FREEZE;
otherwise **NO-GO-TO-BUILD**.
