# EXP-SNSR-03 — INDEPENDENT ADVERSARIAL REVIEW — 2026-11-23

**Reviewer:** independent adversarial (CPU, read/analyze only; did not author the design; no build/
freeze/run/commit performed). Target: `EXP-SNSR-03_DESIGN.md` @ 78839f1, cross-checked against the
frozen SNSR-02 code (`snsr02_hopstrat.py`, `snsr01_twin.py`) and the finalized SNSR-02 result cache
(`cache/result_snsr02_real.json`).

## VERDICT: **NO-GO** (do NOT build → freeze → run)

**Build-or-not recommendation: do NOT build SNSR-03.** Record **SNSR-02 + its result cache + the
SNSR-03 _design_** as the closure of the beyond-first-hop question on open DANDI-001075 data, and
route the decisive test to the owner-gated **B1 causal-2-hop acquisition**. The single number that
drives this: **SNSR-02's deep-scramble null retained 96.9% of the twin's deep amp-Spearman
(null_mean 0.13374 vs twin 0.13807; null_max 0.13712), with null_std 0.00161 — the null did NOT
"collapse," and the twin's advantage over an already-grand-mean-retaining null is ALREADY measured at
+0.0043 (vs mean) / +0.00095 (vs max).** The design's headline justification for existing is
therefore contradicted by SNSR-02's own cache, and the "specific interior routing above the marginal"
quantity SNSR-03 promises to newly isolate is substantially in hand already.

A NO-GO here is the valuable outcome: it prevents a build→freeze→independent-review→run cycle whose
best case restates an in-hand conclusion and whose ~40% case (INCONCLUSIVE) adds nothing over SNSR-02.

---

## FINDINGS

### BLOCKER-1 — the design's core novelty premise ("SNSR-02's null collapsed") is factually false per SNSR-02's own cache
Design §0.1 asserts SNSR-02's deep-scramble null "collapsed" and that the twin beats it "only because
those collapse on deep... the twin's deep skill is almost entirely the stimulus-only grand mean," and
builds the entire "non-collapsing null" increment (§0 (b), §2) on that diagnosis. The cache
`deep_scramble_null_ensemble` shows the opposite:
- `null_deep_amp_mean = 0.13374`, `null_deep_amp_max = 0.13712`, `twin_deep_amp = 0.13807`,
  `null_deep_amp_std = 0.00161` → the null **retained 96.9% of the twin's deep skill**. It did not
  lose the grand mean; it is already a near-non-collapsing, grand-mean-retaining null.
- The twin's measured margin over it is **+0.00433 (vs mean), +0.00095 (vs max)** — i.e. the
  "specific interior routing skill above a marginal-retaining null" is **already quantified** by
  SNSR-02 and is trivially small.

Why this is a BLOCKER for the build decision: SNSR-03's chief claimed increment (§0 (b): "a null the
twin beats only because the null loses the grand mean does not isolate polysynaptic wiring" → build a
non-collapsing one) is addressing a confound that the cache shows **did not occur**. The raw
deep-scramble null already retains the marginal (the TRAIN g-refit on scrambled anatomy reproduces the
grand-mean ranking), so beating it already means "specific routing above the marginal." SNSR-03's new
null adds only node-local weight permutation + a 5% hop-budget filter — a marginal strengthening of an
already-grand-mean-retaining null, not the categorical fix the design advertises. The design must be
reconciled with `null_deep_amp_mean = 0.13374` before any novelty claim stands.

### MAJOR-2 — the decisive equivalence branch is borderline-to-likely-INCONCLUSIVE, and anchors on the wrong estimand
The purpose of SNSR-03 is a *definitive* closure (BOUNDED-NEGATIVE-DECISIVE needs the residualized
`Δ_res` 90% cluster upper bound **< δ_equiv = 0.02**). Numbers:
- SNSR-02 raw deep cluster-over-animals: point **+0.0102**, CI **[−0.0014, +0.0234]**, half-width
  ≈ **0.0124**, **upper bound +0.0226 > 0.02** (cache `deep_cluster_over_animals`).
- The design (§1.2, §4) itself anchors δ_equiv feasibility to this +0.0234 raw upper bound and admits
  "BORDERLINE... if the residual upper bound lands in [0.02, 0.025] the outcome is INCONCLUSIVE."

Two problems compound:
1. **Wrong anchor.** `Δ_res` (residualized twin skill; M0 ≡ 0 so `Δ_res` = residual twin amp) is a
   *different estimand* from the raw paired `Δ_DEEP` (+0.0095/+0.0102). SNSR-02 never computed the
   residual-scored twin amp, so its point estimate and cluster half-width are **unknown**; the design
   imports the raw +0.0234 upper bound as if it bounds `Δ_res`. It does not. n is unchanged (so the
   ≈0.012 half-width is a fair guess) but the point estimate is unverified.
2. **Material INCONCLUSIVE probability.** If residual twin amp ≈ 0 (plausible given the +0.0043
   null margin), upper ≈ 0.012 < 0.02 → decisive. If residual twin amp ≈ the raw +0.0095, upper
   ≈ 0.021 > 0.02 → INCONCLUSIVE. The outcome hinges on a single unmeasured point estimate sitting
   right on the δ_equiv boundary; a realistic ~35–50% of the probability mass lands in INCONCLUSIVE,
   whose pre-registered reading ("open-data ceiling binds → B1") is **already the SNSR-02 conclusion**.

Constructive note (does not rescue GO): this is resolvable *before* committing to the build — a
leakage-safe TRAIN-only / synthetic dry estimate of the residual twin amp's point estimate and cluster
half-width would predict which branch the real run hits. If that TRAIN-side estimate is ~0.01+, the
run is predictably INCONCLUSIVE and the build is wasted; if ~0, the closure is already implied by the
+0.0043 cache margin. Either way the build does not earn its keep.

### MAJOR-3 — residualization is genuinely new, but introduces a scale-mixing artifact risk and does not isolate a question SNSR-02 left open
Confirmed new: SNSR-02's `_score_models_stratified` (lines 517–521) scores `amp_spearman(pred, meas)`
on raw |pred| vs |meas| — **no residualization**. So §1.1's `m0(r)` subtraction is a real code change,
not cosmetic. But:
- Subtracting `m0(r)` (a *measured* |ΔF/F| grand mean) from `|pred_M(s,r)|` (a *model-scale* quantity)
  before a rank correlation is **scale-sensitive**: the residual ranking is dominated by whichever of
  `|pred_M|` and `m0` carries larger dynamic range. If the twin's raw predictions are on a different
  scale than `m0`, residualization can erase or inflate the deep signal as an artifact of an arbitrary
  scale choice, not biology. The teeth fixture (first-hop-only generator → residual ≈ 0) tests only
  the *erase* direction; nothing tests that a true deep signal survives the scale mix (the DETECTION
  fixture uses a synthetic generator, which does not bound the real scale mismatch). This is a path to
  a *false equivalence* (MAJOR-2's negative could be manufactured by scale, not established).
- Even granting it is clean, the question it isolates ("twin skill above the per-r marginal") is, per
  BLOCKER-1, **already answered** by the +0.0043 margin over the grand-mean-retaining raw null.

### MINOR-4 — GO is near-precluded (good: not steered to a false positive)
GO clause 5 requires `Δ_res(d≥3) ≥ 0`. Cache `D3PLUS_secondary/twin_vs_stimulus_only/delta_mean =
−0.0084` (CI [−0.0238, +0.0080]). The d≥3 sign flip alone fails clause 5, and clause 2 needs point
≥ 0.018 against a raw deep of +0.0095. So a (false) GO is structurally very unlikely — the harness is
honestly built to make a deep positive hard, consistent with §5. This is a credit, not a defect; it
also means the only live outcomes are DECISIVE-NEGATIVE (restates SNSR-02) or INCONCLUSIVE (→ B1).

### MINOR-5 — leakage/identifiability design is sound (verified)
- `m0` is TRAIN-only: `stimulus_only_predictor(measured, train_ids)` pools `items_for_stims(train_ids)`
  only (snsr01_twin.py:617–625). ✔
- Null reads anatomy only: `deep_scramble` takes `(chem, gap, frozen_idx, rng)`, no `measured`
  (snsr02_hopstrat.py:275–358); SNSR-03's node-local permutation + hop filter are also anatomy-only by
  construction. ✔
- Held enters only via `measured.raw(s, r)` on the final-scoring channel
  (`_score_models_stratified` line 517; null ensemble line 383). ✔
- Frozen twin reuse: `snsr01_twin.py` and `snsr02_hopstrat.py` are **git-clean** at their frozen
  commits (`git status --porcelain` empty). The design's `freeze_bytes → load_bytes` / bit-identity
  fixture is adequate. ✔
- The corrupt-held bit-identity fixture set (§3) is well-specified. No leakage path found. The problem
  with SNSR-03 is not integrity; it is **value**.

### MINOR-6 — novelty vs published work holds; novelty vs SNSR-02 does not (for the null's core purpose)
Vs Creamer-LDS / Randi 2023 / Sale & Richardson (SNSR_PRIOR_ART.md), the residualized + strength-
preserving-null + TOST combination is genuinely unpublished — the §6 statement is defensible against
the *literature*. But per BLOCKER-1 it is **not** genuinely distinct from SNSR-02 on the one axis that
matters (isolating routing above the marginal): SNSR-02's cache already carries a grand-mean-retaining
null and the +0.0043 margin. The intra-OBRI novelty is thinner than §6 claims.

---

## WHY NO-GO RATHER THAN CHANGES-REQUIRED
CHANGES-REQUIRED would be right if a fixable defect stood between a sound design and a decision-
relevant result. Here the issue is structural: **every live outcome of a correctly-built SNSR-03
leads to the same forward action already implied by SNSR-02.**
- DECISIVE-NEGATIVE (best case) restates SNSR-02's conclusion (twin deep advantage not consequential;
  β=0; d≥3 flips; null margin +0.0043) in residual-metric language. No new research direction.
- INCONCLUSIVE (~35–50%) explicitly reads "open-data ceiling binds → B1" — already the SNSR-02
  working conclusion.
- GO is near-precluded by the d≥3 flip.
- The forward path is the owner-gated B1 causal-2-hop dataset **in every branch**.

The honest closure is already assembled: SNSR-02's +0.0095 tie (CI incl. 0), the **+0.0043 margin over
a null the cache proves retains the marginal**, β=0 in both strata, the d≥3 sign flip, and deep Winkler
no better than stim-only. SNSR-03 would spend a build→freeze→review→run cycle to, at best, re-express
this and, at worst, manufacture a scale-artifact equivalence or land INCONCLUSIVE. That is effort the
mission's own "measurement-not-model" conclusion says is better spent on B1.

## IF THE DIRECTOR OVERRIDES TO BUILD ANYWAY (minimum conditions)
1. Reconcile §0.1 with `null_deep_amp_mean = 0.13374` — drop the "collapsed" framing; restate the
   increment honestly as a *marginal* null-strength refinement + a residual re-expression of an
   in-hand result. (BLOCKER-1)
2. Run a leakage-safe TRAIN-only / synthetic estimate of the residual twin amp point + cluster
   half-width first; proceed only if it predicts a decisive branch (upper clearly < 0.02). (MAJOR-2)
3. Add a fixture proving a *true* deep signal survives the `|pred|−m0` scale mix (not only that a
   first-hop-only signal is erased), to close the false-equivalence path. (MAJOR-3)
4. Keep the pre-registered symmetry and the d≥3 co-primary clause (both are genuinely good).

---

*Review/analysis only. No build, freeze, run, or commit performed; the director commits this md. All
numbers cited are from the already-finalized SNSR-02 artifacts (code + result cache), not from any new
or held-out computation.*
