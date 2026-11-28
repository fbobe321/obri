# B1 Feasibility Study (B1-FEAS) — Independent Adversarial Review

**Date:** 2026-11-25 · **Reviewer role:** INDEPENDENT adversarial (did NOT author B1-FEAS, ON-6,
the B1 initiative, or the receptor-sign run). ·
**Target:** `experiments/EXP-WORM/B1_FEASIBILITY_STUDY.md` (B1-FEAS, 7e4ebcf) + code
`validation/b1_feasibility/{calibrate_noise,realistic_sizing}.py`. ·
**Context read:** `OBRI_DIRECTOR_DECISION_2026-11-25_B1_INITIATIVE.md` (v2),
`B1_DESIGN_VALIDATION.md` + `B1_DESIGN_VALIDATION_REVIEW.md` (ON-6 + its review),
`FUNCTIONAL_MEASUREMENT_INVENTORY.md`, the EXP-SNSR-01 negatives. ·
**Mode:** CPU-only. **Read-only** w.r.t. the frozen receptor-sign run (`.22/.21`,
`gpu/outputs/addprop/` — confirmed present and untouched; my re-runs wrote only gitignored
`validation/b1_feasibility/outputs/`). I re-ran the gitignored synthetic scripts in `venv-eworm`
and re-derived the noise numbers from the DANDI cache read-only. **No biological conclusion of my
own; nothing launched; no outreach; md deliverable only.**

This review also answers the three owner-directed addendum questions (Q1/Q2/Q3) as named sections,
with the binding interpretive caution applied throughout.

---

## VERDICT: **SOUND-WITH-CORRECTIONS**

The **headline survives** and is in fact *reinforced* by my own instrumentation: a measured
**graded per-edge weight** property-addition, scored by **global passive held-out amp-Spearman** on
the project's graded recurrent forward model, is underpowered at any plausible condition count — not
because of readout noise, but because the calibrated biological noise collapses the per-identity
discriminability of weights-vs-shuffle to ≈0.008 (same-animal) / ≈0.001 (across-animal), a value
invariant to N and robust up to a huge (σ=2.5 lognormal) weight departure. The noise calibration
reproduces to the digit.

**But five consequential claims need correction before this informs a funding/collaboration
decision**, and all five push in the same direction: the study **over-generalizes** a result that is
really *endpoint-specific and model-specific* ("graded weights add little to GLOBAL PASSIVE
whole-network prediction, through this one forward model") into a near-universal "graded-weight
acquisition is not worth proposing." The corrected scope is narrower and matches the owner's caution:
**retain graded-weight measurement as a potentially-useful component; do not read the study as proving
graded weights are unimportant or unrecoverable.**

Severity tags below: **BLOCKER** (must fix before funding use), **MAJOR**, **MINOR**.

---

## What I independently reproduced vs could not

**Reproduced exactly (re-ran `calibrate_noise.py` on `EXP-CELEGANS01/cache/trials.npz`, read-only):**
- 97,288 clean trials, 104 animals, 221 stim, 282 resp. ✓
- σ_w = **median 0.0566 / mean 0.0890 ΔF/F** ✓ (doc: 0.057 / 0.089).
- intra-animal single-trial split-half **r = 0.610** ✓.
- across-animal split-half **r = 0.110 (all) / 0.099 (responsive)** ✓ (doc: 0.11 / 0.10).
- signal SD across pairs 0.132, responsive fraction 0.54 ✓.
- The two-level decomposition α=4.55, ν=3.55 is **algebraically forced** by the two reliabilities
  (`(1+α)/(1+α+ν)=0.61`, `1/(1+α+ν)=0.11`) and reproduces both anchors and the k-ceilings exactly. ✓

**Reproduced (re-ran `realistic_sizing.py`, seed 0, 64 stim / 40 seeds):** every Type-1 power cell
(≤0.13, flat in N), Type-3 model gaps (nl−lin ≈0.12±0.03), `corr(|count|,|func|)=0.992`
(doc 0.999 — see MINOR-C below), effect sizes 0.134/0.231/0.306. ✓

**Independently derived beyond the doc (new analyses):** grouping-sensitivity of the across number;
leave-one-animal-out (LOAO) predictive correlation; the post-noise effect-collapse instrumentation;
the reliability-vs-predictability (R² vs correlation) distinction; a pooled-endpoint test.

**Could not do (CPU/scope limits, flagged honestly):** run an *alternative biophysical* forward model
(Q1 — reasoned instead); run a *genuinely-independent* N>64 condition set (the doc's resampling
emulation is the only large-N probe, and I confirmed its direction); test a *perturbation/targeted*
endpoint end-to-end (Q3 — reasoned + bounded).

---

## Claim 1 — Noise calibration from real DANDI:001075

**Finding: the raw measured anchors reproduce, but the two derived headline quantities
("idiosyncrasy = 4.5× signal", "across hard ceiling ≈0.18") are NOT robust — they are sensitive to
one grouping choice and conflate reliability with predictability.** [MAJOR]

**1a — σ_w and intra r=0.61 reproduce; two caveats (MINOR).**
- Only **18.4%** of (stim,resp,animal) groups have ≥2 trials (median trials/group = 1). The intra
  reliability is estimated on that repeated-measures subset only. If experimenters preferentially
  repeated strong/interesting conditions, r=0.61 is **optimistic** for the typical pair — a plausible
  upward bias the doc does not flag. (Direction: makes same-animal look slightly better than typical.)
- Among the ≥2 groups, 79% have exactly 2 trials, 21% have >2, so "split-half ≈ single-trial"
  slightly *over*-splits the 21% and mildly **under**states single-trial r — a small offsetting bias.
  Net: r≈0.61 as a *central* value is fine; treat it as ±, not exact.

**1b — the across-animal number is grouping-sensitive (MAJOR).** I swept `MIN_ANIM_ACROSS`
(the doc fixes it at 6):

| min animals/pair | n pairs | across split-half r |
|---|---|---|
| ≥4 | 6896 | 0.127 |
| **≥6 (doc)** | **3790** | **0.110** |
| ≥10 | 1266 | **0.354** |
| ≥20 | 104 | 0.357 |

Restricting to the **best-sampled pairs (≥10 animals)** — a defensible choice a real experiment that
curates responsive, well-measured pairs would make — **triples the across reliability to ≈0.35**
(ON-6 noise ≈1.35, not 2.2–2.9). The doc's 0.11 is one end of a 0.11–0.35 range, not a robust
constant. The direction-of-conclusion ("across < intra, idiosyncrasy large") is robust; the
**specific numbers that the whole Part-1 narrative leans on ("4.5× signal", "hard ceiling 0.18", "ON-6
noise 2.2–2.9", "SNSR already at the ceiling") are not.**

**1c — "idiosyncrasy = 4.5× signal" is an artifact of labeling a half-cohort-mean correlation as a
single-animal single-trial reliability (MAJOR).** The across split-half correlates two ~3-animal
means (for ≥6-animal pairs), whose only shared component is the population signal. By Spearman-Brown,
a 3-animal-mean correlation of 0.11 implies a **single-animal** variance-ratio of ≈0.04 → α≈14,
"hard ceiling" 1/(1+α)≈0.065 — i.e. taken literally the same data make across-animal look **worse**,
not the stated 0.18. So "4.5×" is neither the single-animal ratio (≈14×) nor robust to the pair
subset (≥10-animal pairs → much smaller ratio). **The honest statement is a range, with the
operationalization made explicit — not a single "4.5× / 0.18".**

*Verdict (Claim 1):* raw anchors **reproduce**; the two-level **decomposition is internally
consistent**; but "animal idiosyncrasy 4.5× the reproducible signal" and the "0.18 hard ceiling" are
**not robust** and are partly a reliability-vs-predictability conflation (see Q2). **MAJOR correction.**

---

## Claim 2 — The headline: graded-weight property-addition underpowered at any plausible scale

**Finding: the headline SURVIVES for the tested endpoint+model, and my instrumentation strengthens
the *mechanism* the doc gives — but the doc mis-states the operative effect size, and the scope must
be narrowed.**

I instrumented `property_addition_power` to expose the internals (seed-averaged, σ=2.5 field, the
*largest* effect):

| regime·k | N | noise-free func−shuf | **post-noise mean(d)** | mean CI-low | frac CI-low>0 |
|---|---|---|---|---|---|
| same·k16 | 64 | 0.322 | **0.0072** | −0.042 | 0.07 |
| same·k16 | 320 | 0.322 | **0.0083** | −0.015 | 0.08 |
| across·k8 | 64 | 0.322 | **0.0017** | −0.047 | 0.07 |
| across·k8 | 320 | 0.322 | **0.0012** | −0.022 | 0.03 |

This is the decisive diagnostic. **The "noise-free effect 0.13–0.31" the doc quotes is NOT the
operative effect** — it is `truth-vs-truth(=1.0) − shuffle-vs-truth`. Once the observation carries the
calibrated noise, `truth-vs-obs − shuffle-vs-obs` collapses ~40× to **≈0.008 (same) / ≈0.001
(across)**, and that collapsed mean is **invariant to N** (resampling adds fresh noise but no new
distinct truth-identities). So:

- **(a) The forward-model concern is partly answered internally, partly not.** The collapse persists
  at σ=2.5 (a *large* lognormal per-edge departure), so *within this model* the result is robust
  across the effect-size bracket. But see **Q1** — the near-tautological `corr(|count|,|func|)=0.99`
  is itself a **saturating-graded-model** property; a more sensitive/biophysical model could give
  weights a larger footprint. The collapse has two components: a model-specific compression (could be
  smaller in another model) and a **structural** noise-swamping (model-independent). The headline's
  robustness rests mostly on the latter.
- **(b) The N>64 emulation does NOT threaten the headline — it makes it *more* robust.** The doc
  flags the large-N columns as "optimistic." I confirm: the resampling bootstrap is anti-conservative
  (duplicated identities narrow the CI relative to genuine N), yet power still never exceeds ~0.13.
  The real reason is mean(d)≈0.008, not an N ceiling. **Caveat the doc under-states:** in principle
  ~**1000 genuinely-independent same-animal conditions** (mean 0.008, per-identity sd ≈0.13 →
  n≈10³ for CI-low>0) *could* detect it. "Underpowered at any plausible scale" is therefore a
  judgment that ~10³ co-registered conditions is implausible — defensible, but it should be stated as
  that judgment, not as a hard impossibility.
- **(c) The per-identity-endpoint concern is real but the pooled endpoint does NOT rescue it.** I
  tested a **global pooled** amp-Spearman (stack all held identity×responder pairs): gap = **+0.003
  (same) / −0.003 (across)** — also collapsed. So the infeasibility is not merely a
  per-identity-variance artifact *for passive whole-network endpoints*. **But this does not
  generalize to targeted/perturbation endpoints — see Q3**, which the study never tested.
- **(d) The effect-size bracket is adequate** (σ 0.6–2.5 spans func-vs-count 0.09→0.27); cranking it
  further still collapses. A defensible change to the bracket does **not** flip the verdict.

*Verdict (Claim 2):* **the "graded-weight passive-prediction property-addition is underpowered"
headline is robust** for this endpoint and this forward model, and the doc's k8≈k16 "not readout
noise" diagnostic is correct (same-k16 still collapses to 0.008). **Required corrections:** (i) stop
quoting "0.13–0.31" as the effect size — the operative post-noise mean is ≈0.008/≈0.001; (ii) narrow
the scope to "**global passive** prediction, **this** forward model"; (iii) state the ~10³-condition
in-principle caveat. With those, **MAJOR-with-corrections, headline stands.**

---

## Claim 3 — The pivot: test-retest first, model-expansion, property-addition only for SIGN/architecture, all SAME-ANIMAL

**Finding: the prioritization (noise-ceiling cheap/first; model-expansion feasible; graded-weight
passive-addition not worth proposing *as framed*) is justified. The strong "across-animal is capped
and NOT rescued by sample size → go same-animal" claim is OVERSTATED.** [MAJOR]

- **Noise-ceiling first:** justified. The across-ceiling is already estimable; the intra-ceiling
  needs a small dedicated test-retest (≈390 responsive pairs for CI±0.10 — reproduced). Sound.
- **Model-expansion feasible (nl−lin ≈0.12±0.03 ≈4σ):** reproduced. But note the "linear" arm is a
  trivial first-hop sign×adjacency (absolute ≈0), so the gap is "nonlinear recurrent beats a
  near-null straw model," not "architecture richness beats a strong reduced model." The ~4σ is real
  but the *contrast* is soft. MINOR.
- **"Across-animal capped by idiosyncrasy and not rescued by sample size" — OVERSTATED (MAJOR).** Two
  distinct levers are conflated: *trial-averaging* (within an animal — correctly cannot remove another
  animal's idiosyncrasy) and *animal count* (more training animals tighten the pooled predictor toward
  the population signal, **raising** achievable held-out correlation). My LOAO (predict a held-out
  animal from the mean of the rest, connectome-free, across pairs):

  | min animals/pair | r (LOAO predictive correlation) |
  |---|---|
  | ≥6 | 0.089 |
  | ≥10 | **0.203** |
  | ≥20 | 0.178 |

  The achievable across-animal predictive correlation rises to **~0.2** on well-sampled pairs — more
  animals/better-sampled pairs **do** help precision, consistent with the owner's caution. The
  same-animal pivot is a **sound preference** (the readout ceiling is much higher there), but
  "across-animal is capped at 0.18 and sample size cannot help" is too strong: sample size cannot
  remove *individual-specific variance*, but it *does* improve the pooled predictor up to a
  correlation ceiling that is **higher than 0.18** (Q2).

*Verdict (Claim 3):* ordering and same-animal preference **justified**; the categorical "across-animal
not rescued by any N" is **overstated** and must be softened to "across-animal is idiosyncrasy-limited
and lower-ceilinged than same-animal; more animals improve precision but cannot remove
individual-specific variance."

---

## Claim 4 — "Vindicates the receptor-sign experiment over graded-weight acquisition"

**Finding: fair in *direction*, mildly motivated in *strength*.** [MINOR→MAJOR framing]

The logic — a large-dynamical-consequence property (sign/architecture, Δ≈0.12 detectable) sits in the
detectable range while a graded per-edge magnitude (post-noise ≈0.008) does not — is **internally
consistent and a legitimate relative ordering**. The `FUNCTIONAL_MEASUREMENT_INVENTORY` independently
supports sign being the cheaper, more-constrained, higher-leverage property (ranks 1–3 vs per-edge
conductance = "genuinely new-measurement"). So "spend the next dollar on sign before graded weights"
is defensible.

**But "vindicates" over-reaches on two counts:** (1) the sign Δ≈0.12 is **not measured in the same
harness as the graded-weight collapse** — it is the nonlinear-vs-first-hop-**linear** model-class gap
(Type 3), a different contrast (model structure, not an added measured property), re-used *by analogy*
as a proxy for "sign would be detectable." That analogy is reasonable but is **not a demonstration**
that a measured sign *property-addition* clears the same noise collapse; it should be stated as a
hypothesis the sign experiment tests, not as established. (2) The receptor-sign property is
**[INFERRED]** (CeNGEN×Fenyves), not **[MEASURED]** per edge (per the director decision), so
"vindicated over a *measured*-graded-weight acquisition" compares unlike things. Fair conclusion:
*the analysis supports prioritizing a large-consequence (sign/architecture) property over a
graded-weight-magnitude acquisition for passive prediction; it does not independently prove the sign
experiment will succeed.*

---

## Claim 5 — Strongest objection a skeptic would raise

> *"You have shown that one endpoint (global passive amp-Spearman) read through one forward model
> (a saturating graded recurrent net) cannot distinguish a simultaneous all-edge lognormal
> weight-perturbation from its shuffle under GCaMP-scale noise. You then relabel that 'graded-weight
> property-addition is infeasible at any plausible scale' and 'do not propose it to a lab.' But the
> collapse is driven by (i) a model whose `corr(|count|,|func|)=0.99` near-tautologically compresses
> weight differences, and (ii) a passive whole-network endpoint that no sane weight-measurement
> experiment would use as its primary — a targeted perturbation-response or within-individual contrast
> on a high-leverage motif is exactly how you make a single measured conductance matter, and you never
> tested it. Meanwhile the 'across-animal ceiling 0.18' that frames the whole same-animal pivot is a
> reliability (R²-type) quantity mis-read as a correlation endpoint, and is 3× larger on the pairs a
> real experiment would actually pick. So the funding-facing conclusion rests on the least favorable
> model+endpoint+grouping triple, presented as if it were the regime the experiment must live in."*

**The defensible claim B1-FEAS actually earns** (and should foreground): *for GLOBAL PASSIVE held-out
prediction through OBRI's current graded recurrent model, an added measured graded per-edge weight
field carries a held-out footprint that the calibrated biological noise swamps — so a graded-weight
property-addition judged by that endpoint should not be the headline acquisition ask.* The noise
calibration (anchors) is sound and transferable; the **scope-narrowed** infeasibility is sound; the
universalized version is not.

---

## Q1 (owner addendum) — Does the graded-weight limitation persist under ALTERNATIVE forward models?

**One-line verdict: PARTLY STRUCTURAL, PARTLY MODEL-SPECIFIC — the noise-swamping component is
model-independent and persists; the near-tautological weight-compression component is specific to the
saturating graded model and could be smaller (weights more informative) in a more sensitive/biophysical
model. NOT established as universal.**

I could not run an alternative biophysical model on CPU within scope, so I reason concretely. The
collapse of weights-vs-shuffle discriminability has two separable causes:
1. **Structural / model-independent:** any forward model's prediction is *read out through the same
   calibrated GCaMP-scale noise* (readout sd ≈0.47×signal at same-k16; idiosyncrasy sd ≈2.1×signal
   across-animal). Noise this large relative to the signal collapses the *difference* between two
   similar predictors toward zero regardless of which model generated them. This component is
   **structural** and would recur in any model.
2. **Model-specific:** the observation that a per-edge weight field barely changes the held-out
   *response ranking* (`corr(|count|,|func|)=0.99`, noise-free func-vs-shuffle only ~0.3 even at
   σ=2.5) is a property of a **saturating, graded, recurrent, settling-to-tail-mean** dynamics, which
   *compresses* weight heterogeneity. A model operating near instabilities/bifurcations, a spiking
   model, or one with high-gain sensitive edges could *amplify* per-edge weight differences into
   larger response divergence — i.e. give measured weights a **larger** held-out footprint. This
   component is **model-specific** and the doc's own honesty record flags it (the forward model is
   "not a validated biophysical ground truth").

**Concrete consequence:** the headline should be scoped to "through OBRI's graded recurrent model,
for passive global prediction." It should **not** be read as "graded weights are structurally
unrecoverable," because a defensibly different (more sensitive, spiking, or near-critical) forward
model could move the noise-free footprint up enough that the structural noise component no longer
fully swamps it — particularly for *targeted* high-leverage edges (Q3). The study tests one point in
model space and should say so.

---

## Q2 (owner addendum) — Is the r≈0.11 → ceiling≈0.18 mathematically appropriate for BOTH tasks?

**One-line verdict: NO — 0.18 is a valid *reliability / R²-type variance ceiling*, but it is
mis-applied as an *amp-Spearman correlation* ceiling and mis-applied across the same-animal task; the
across-animal *predictive-correlation* ceiling is roughly √(variance-ratio) ≈ 0.3–0.4 (optimal pool)
or ~0.2 empirically (LOAO), and larger N improves estimation precision toward it.**

Variance components: a held-out animal's response is `y = s + a + e` — population signal `s`
(var 1, in signal units), animal idiosyncrasy `a` (var α=4.55, fixed within animal, fresh per
animal), readout `e` (var ν/k, trial-averageable).

- **Same-animal task** (predict a held-out *condition in the same prep*): `a` is **shared** (fixed for
  that animal), so it is signal, not noise. Ceiling = (1+α)/(1+α+ν/k) → 0.93 at k=8. The study uses
  this correctly. ✓
- **Across-animal reliability (variance ratio):** split-half of parallel measurements gives
  correlation = shared-var/total-var = `1/(1+α+ν/k)` → 0.11–0.18. This is the fraction of held-out
  variance explainable — an **R²-type reliability**. Valid *as a reliability*. ✓
- **The error:** the study then compares this 0.18 **directly against an amp-Spearman correlation
  endpoint** (SNSR twin 0.1515, "already at the ceiling"). But the correlation an *optimal* predictor
  (the population mean `s`, reached by pooling many animals) achieves against a single held-out animal
  is `corr(s,y) = √(var_s/var_y) = √(reliability)` ≈ **√0.18 ≈ 0.42** (k→∞), or √0.11 ≈ 0.33 (k=1).
  Correlation ≠ reliability: they differ by a square root. So **0.18 is NOT the amp-Spearman ceiling;
  the correlation ceiling is ~0.3–0.4.** Empirically my LOAO (finite real pool) gives **0.09–0.20**,
  i.e. the *achieved* across-animal correlation sits below that theoretical ceiling with real
  headroom. Conclusion: **the twin's 0.1515 is NOT demonstrably "at the ceiling"** — it is ~⅓–½ of a
  ~0.3–0.4 correlation ceiling. The "across-animal is at the reproducibility wall" framing is
  therefore not mathematically established.
- **On "larger N cannot help across-animal":** correct that no number of *trials* removes another
  animal's `a`. But more *animals* tighten the pooled predictor toward `s` (precision), raising
  achieved correlation toward the √-ceiling — exactly the owner's caution. The study conflates
  trial-averaging with animal-count. Both the "0.18 ceiling" and the "N cannot help" claims must be
  corrected: an across-animal correlation of 0.11 does **not** establish a universal predictive
  ceiling of 0.18; it bounds explainable *variance*, and estimation precision still improves with N.

---

## Q3 (owner addendum) — Could a DIFFERENT endpoint or a TARGETED circuit make measured weights informative?

**One-line verdict: YES, PLAUSIBLY — the study tests ONLY the global passive amp-Spearman endpoint
(both per-identity and pooled collapse), but it does NOT test perturbation-response, within-individual
contrast, or high-leverage single-motif endpoints, which are precisely the designs that can make a
specific measured weight informative even when whole-network passive prediction is poor. This is the
most under-covered question in the study.**

Concrete reasoning:
- **The tested endpoints are both passive and global.** I confirmed both the per-identity mean and the
  pooled global amp-Spearman collapse. But B1-FEAS's own perturbation is a **simultaneous all-edge
  lognormal field**, which *averages per-edge leverage out* — the aggregate `corr(|count|,|func|)=0.99`
  says nothing about whether *individual* edges are high-leverage. A design that perturbs/measures
  **one high-leverage edge** and reads the **specific downstream response** is a different (and much
  higher-SNR) test; the study's global null does not bound it.
- **Perturbation-response endpoints exist in-project and are the right instrument.** Track **B1-A**
  (causal-2hop: silence intermediate B while stimulating A, read C over 27 motifs) is exactly a
  targeted perturbation endpoint where a measured connection strength along the A→B→C path has
  concentrated, model-independent consequence — the opposite of a diffuse whole-network average. A
  measured graded weight on a *load-bearing* edge could flip a `|f|≈1` vs `f≈0` verdict even though it
  is invisible in global passive prediction.
- **Within-individual contrasts** (same-animal before/after a manipulation, or A-vs-B-stim difference
  in one prep) cancel the dominant across-animal idiosyncrasy term `a` entirely — turning the
  worst-case regime (Q2) into the best-case one, and letting a small weight effect show as a
  *difference* rather than against a huge between-animal variance.
- **Therefore the honest scope:** the study has shown graded weights are uninformative for *global
  passive whole-network prediction via this model/endpoint* — it has **not** shown they are
  uninformative for a targeted perturbation or within-individual contrast endpoint, which it never
  tested. A follow-up sizing on a **high-leverage-motif / perturbation-response / within-individual**
  endpoint is the missing piece and is the design most likely to rescue graded-weight value.

---

## Binding interpretive caution (owner) — applied

Do **not** read B1-FEAS as proving graded weights are unimportant or universally unrecoverable. The
corrected, defensible reading is: **RETAIN measured graded synaptic weights as a potentially-useful
COMPONENT** of the measurement program. What the study legitimately shows is narrower — a
*graded-weight-magnitude property-addition judged by global passive amp-Spearman on the current
forward model* should not be the **headline** acquisition ask, because its held-out footprint is
swamped by calibrated biological noise *for that endpoint*. It does **not** show graded weights are
"scientifically irrelevant": they may still be informative (Q1 under a more sensitive model, Q2 with
more animals improving precision, Q3 via targeted/perturbation/within-individual endpoints, and as a
*combined* property alongside sign/conductance).

---

## Required corrections (before this informs any funding / collaboration decision)

1. **[MAJOR — Claims 1/Q2]** Replace the single "animal idiosyncrasy = 4.5× signal / across hard
   ceiling 0.18" with a **range + explicit operationalization**: the across split-half is 0.11
   (≥6-animal pairs) but **0.35 on ≥10-animal pairs**, and it is a half-cohort (≈3-animal-mean)
   *reliability*, not a single-animal or correlation quantity.
2. **[MAJOR — Q2]** Stop equating the 0.18 *reliability* with the **amp-Spearman correlation ceiling**.
   State the predictive-correlation ceiling (≈√reliability ≈ 0.3–0.4 optimal pool; ~0.2 empirical
   LOAO) and withdraw "SNSR twin already at the ceiling" — there is real headroom.
3. **[MAJOR — Claim 3/Q2]** Soften "across-animal not rescued by any sample size": trial-averaging
   cannot remove individual-specific variance, but **more animals improve estimation precision** and
   raise achievable prediction toward the correlation ceiling.
4. **[MAJOR — Claim 2]** Relabel the effect size: "0.13–0.31" is `1.0 − shuffle`, not the operative
   effect; the post-noise per-identity mean is ≈0.008 (same) / ≈0.001 (across). Add the in-principle
   ~10³-condition caveat so "any plausible scale" is a stated judgment, not a hard impossibility.
5. **[MAJOR — Claims 2/Q1/Q3]** Scope the headline to "**global passive** prediction through **this**
   graded recurrent forward model," and add the Q1 (model-sensitivity) and Q3 (untested
   targeted/perturbation/within-individual endpoints) limitations explicitly. Change the framing from
   "do not propose graded-weight acquisition" to "**do not propose a graded-weight-magnitude
   property-addition judged by global passive prediction**; retain graded weights as a component and
   size a targeted/perturbation endpoint before discarding."
6. **[MINOR — Claim 1]** Flag the repeated-measures selection bias (intra r=0.61 estimated on the 18%
   of groups with ≥2 trials, likely strong responders → possibly optimistic).
7. **[MINOR — Claim 1]** Fix the internal inconsistency: `calibrate_noise.py` computes **ICC ≈ 0.72**,
   which the doc's Part-1 row claims is "consistent with POWER.md ICC median 0.07 / mean 0.22" — it is
   not (0.72 ≠ 0.07–0.22). Neither is load-bearing (the two-level model is pinned by the two
   reliabilities), but the "consistent with" claim is false as written.
8. **[MINOR — Claim 2]** `corr(|count|,|func|)` reproduces as **0.992** (all-neuron), not 0.999;
   use the reproduced figure.

**Credit where due:** the noise calibration is genuinely from real data, read-only, and reproduces to
the digit; the two-level decomposition is internally consistent and reproduces both anchors; the code
is deterministic and the SYNTHETIC banners are prominent and honest; the N>64-emulation and
forward-model limits are **disclosed** in the honesty record (my corrections sharpen disclosed limits
rather than exposing hidden ones); the k8≈k16 "not readout noise" diagnostic is correct; the frozen
receptor-sign run was not touched; CPU-only; no data committed. The headline's *core* — graded weights
add little to global passive held-out prediction under realistic noise — **is real.**

---

## Summary (≤8 lines)

1. **Verdict: SOUND-WITH-CORRECTIONS.** The noise calibration **reproduces exactly** (σ_w 0.057/0.089,
   intra r=0.610, across r=0.110/0.099); the two-level model is internally consistent. Nothing
   launched; frozen run untouched; CPU-only; read-only.
2. **Graded-weight-infeasible headline: ROBUST but must be SCOPE-NARROWED.** My instrumentation shows
   the operative post-noise effect collapses to ≈0.008 (same) / ≈0.001 (across), invariant to N and
   robust to σ=2.5 — so the result holds **for global passive amp-Spearman on this forward model**;
   it is NOT a universal statement about graded weights.
3. **Same-animal / sign pivot: JUSTIFIED as a preference, OVERSTATED as a cap.** Ordering (ceiling
   first, model-expansion feasible, sign over graded-magnitude) is defensible; "across-animal capped
   at 0.18, not rescued by any N" is too strong.
4. **Most important caveat:** the study tests the **least favorable** model+endpoint+grouping triple
   and universalizes it; retain graded weights as a **component**, and size a targeted/perturbation
   endpoint before discarding them.
5. **Q1 (alternative models):** PARTLY STRUCTURAL / PARTLY MODEL-SPECIFIC — the noise-swamping is
   model-independent; the 0.99 weight-compression is specific to the saturating graded model and could
   be smaller elsewhere; not established as universal.
6. **Q2 (0.11→0.18 ceiling):** NOT appropriate as stated — 0.18 is a valid R²-type *reliability* but
   is mis-read as an amp-Spearman *correlation* ceiling (true ≈0.3–0.4 optimal / ~0.2 empirical), and
   more animals DO improve estimation precision.
7. **Q3 (different endpoint / targeted circuit):** YES, PLAUSIBLY — only the global passive endpoint
   was tested; perturbation-response, within-individual-contrast, and high-leverage-motif endpoints
   are untested and are the designs most likely to make measured weights informative.
8. **Review only — launched nothing, approached no one, drew no biological conclusion.**
