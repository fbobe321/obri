# B1 Design-Validation — Full Power/Sizing + H-model Rescue-Fix Evaluation (in-silico)

**Work package ON-6 · P0 · CPU-only · 2026-11-24**
**Status: COMPLETE — carries a CONSEQUENTIAL DESIGN RECOMMENDATION flagged for independent review.**

> ⚠️ **SYNTHETIC DESIGN-VALIDATION ONLY. NOT BIOLOGICAL EVIDENCE.** Every world, observation and
> manifest here is flagged `synthetic=True`. This package launches no biological experiment and
> draws no biological conclusion. It asks a *methodological* question — what size and what added
> arms a B1 experiment needs to recover a known truth — using planted toy circuits whose answer
> we already know. The frozen receptor-sign run and the .22/.21 GPUs were never touched
> (CPU-only, venv-eworm, numpy). No run data is committed (synthetic outputs are gitignored).

---

## Corrections applied (per `B1_DESIGN_VALIDATION_REVIEW.md`, 5dfb226)

This revision applies the independent adversarial review (verdict: **SOUND-WITH-CORRECTIONS**, one
**BLOCKER** on the funding-facing framing, one **MAJOR** on stale sizing tables):

1. **[BLOCKER — Checks 1 & 4] No absolute wet-lab N.** The one-line recommendation and the summary
   no longer quote "N≈30" (or any N) as a wet-lab size. Sizing is reframed as a **conditional,
   qualitative** guide — *order tens of stimulus conditions IF readout reliability is high;
   undecidable once readout noise ≈ half the response sd* — and the **transferable** claims are
   foregrounded over the number: (i) readout reliability dominates sizing; (ii) the mandatory
   design elements (fix a + fix b + asymmetric-MDE pre-registration + maximise readout reliability).
2. **[MAJOR — Check 3] Every Part-1 sizing table regenerated from COMMITTED code.** The previous
   tables were transcribed from a stale gitignored artifact; they are re-transcribed here from a
   fresh deterministic run of the committed `sizing.py` in `venv-eworm`. The fresh numbers match
   the review's regenerated values and are **less favourable in the harder regimes**: effect 0.2
   CI-lower **48 → unreachable (N≤72)**; noise 0.35 CI-lower **48 → 72**; noise 0.5 point
   **72 → unreachable**; amp-0.20 recovery at N=36 **0.975 → 0.90**. The low-noise favourable core
   (effect ≥0.5, noise 0.15 → **12/18**; effect ≥0.75 → **12/12**; effect 0.35 → **12/36**)
   reproduces. The Part-2/Part-3 rescue tables reproduce byte-for-byte and are unchanged.
3. **[MAJOR — Check 2] Fix (b) elevated from optional to required** whenever H-model is a decision
   target — which the owner's binding design principle makes it by default — because fix (a)'s
   merged `gap-open` bucket cannot resolve the model-vs-observation fork that drives opposite next
   investments. Fix (b)'s **circularity caveat** (recovers H-model only because the expansion
   family *is* the planted deficiency; an un-guessed real deficiency reads as false H-observation —
   the least transferable number in the package) is now carried in the recommendation, not only the
   honesty record.
4. **External-validity caveats added** (Check 1): the worlds are **one-hop LINEAR** toys where
   measured weights are near-tautologically sufficient; N is **iid-Gaussian conditions**, not a
   302-neuron nonlinear animal with across-animal pooling; and the real-data **F4 canary**
   (connectome-derived weights held-out *harmful* vs stimulus-only) points to the **unfavourable**
   corner of this grid.
5. **[MINOR — Checks 2 & 3] CI-lower is the quoted bar** (not the point estimate); the fix-(a)
   test-retest ceiling is biased **downward** by state-drift/adaptation/bleaching, which can make
   the β·ceiling bar too easy to reach.

No honest negative was removed and no number was inflated. CPU-only; the frozen receptor-sign run
(`.22`/`.21`, `gpu/outputs/addprop/`) was **not touched**; no run data committed (outputs gitignored).

---

This completes ON-1's identifiability study (`experiments/EXP-WORM/B1_IDENTIFIABILITY_STUDY.md`)
into the concrete design + sizing the owner needs **before funding B1**, and answers the two open
items from ON-2's independent review (`experiments/EXP-CAUSAL2HOP/B1_INITIATIVE_REVIEW.md`): the
missing **H-observation** outcome and the three proposed **H-model rescue fixes**.

**Established by ON-1 (not re-litigated):** the add-property-vs-matched-control factorial recovers
**H-weights vs H-more at 1.00/1.00** but **H-model at ~0.00** — every H-model world is misread as
H-weights, because matched controls certify *"a property adds held-out signal,"* not *"a property
closes the gap."* ON-6 reuses that harness verbatim (`validation/b1_identifiability/worlds.py` +
`study.py`), and the three original worlds are generated **bit-identically** (max |ΔY| = 0 vs git
HEAD, within a process); ON-1's headline reproduces, the only run-to-run wiggle being the κ=0.5
near-degenerate borderline (see Reproducibility).

Code: `validation/b1_identifiability/{worlds.py (extended), study.py (ON-1), sizing.py (new, Part 1),
rescue.py (new, Parts 2–3)}`; tests `validation/tests/test_b1_identifiability.py` (26/26 suite green).
Reproduce:
`external/venv-eworm/bin/python validation/b1_identifiability/sizing.py` and `.../rescue.py`.

---

## Part 1 — Full power / sizing grid for the DECIDABLE CORE (H-weights vs H-more)

**What drives the decision.** The H-weights-vs-H-more call rests on the **synergy run** (does adding
the *real* second property beat a DOF-matched *shuffled* one?). Its power is set by sample size N
(= number of "animals"/conditions; the held partition grows as `max(5, round(0.34·N))`), by the
**effect size** of the second property (`baseline_amp`, = the H-more discriminator), and by
observation noise. `signal` and `κ` do not gate this pair (`κ=0` for both). Grid: 40 seeds/cell,
K=40 matched nulls; N×effect at noise 0.15 (grid A) and N×noise at effect 0.5 (grid B).

*(Tables below are a representative complete 40-seed run; `sizing.py` self-pins `PYTHONHASHSEED` for
reproduction. The qualitative contour is robust; individual borderline cells near the 0.9 bar
wiggle by ≈1 seed (±0.025–0.05) with the seed, which does not move the fundable-N conclusion.)*

**Effect size in interpretable units** — the second property carries a *small* share of held-out
response variance, yet is reliably detectable because the synergy test aggregates over held
sources × neurons:

| `baseline_amp` | 0.20 | 0.35 | 0.50 | 0.75 | 1.00 |
|---|---|---|---|---|---|
| var(B)/var(y) | 0.4% | 1.1% | 2.3% | 5.0% | 8.6% |

**Recovery surface — H-more (joint H-weights∧H-more recovery is identical to within one cell;
H-weights recovery = 1.00 in EVERY cell, N as small as 12):**

| effect (var-frac) | N=12 | N=18 | N=24 | N=36 | N=48 | N=72 |
|---|---|---|---|---|---|---|
| amp 0.20 (0.4%) | 0.70 | 0.575| 0.85 | 0.90 | 0.975 | 0.975 |
| amp 0.35 (1.1%) | 0.925| 0.975| 0.975 | 1.00 | 1.00 | 1.00 |
| amp 0.50 (2.3%) | 0.95 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| amp 0.75 (5.0%) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |
| amp 1.00 (8.6%) | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 | 1.00 |

**Minimum N for reliable (≥0.9) recovery** — point estimate / conservative Wilson-CI-lower≥0.9
(40 seeds; CI-lower≥0.9 requires 40/40):

| effect | min-N (point ≥0.9) | min-N (CI-lower ≥0.9) |
|---|---|---|
| amp 0.20 (0.4% var) | 36 | not reached at N≤72 |
| amp 0.35 (1.1% var) | 12 | 36 |
| amp 0.50 (2.3% var) | 12 | 18 |
| amp ≥0.75 (≥5% var) | 12 | 12 |

**MDE (smallest detectable 2nd-property effect) by N, noise 0.15** — on the **conservative
CI-lower bar** (point estimate in parentheses; quote the CI-lower one, R2): N≈12 → amp 0.75
(~5% var) (point amp 0.35, ~1.1%); N≈18–24 → amp 0.50 (~2.3% var) (point amp 0.35, ~1.1%);
N≈36–72 → amp 0.35 (~1.1% var) (point amp 0.20, ~0.4%). The conservative MDE is materially coarser
than the point estimate — a direct reason to quote CI-lower, not the point, throughout.

**Noise sensitivity (grid B, effect 0.50 ≈ 2.3% variance) — recovery by N × readout noise:**

| N | noise 0.15 | noise 0.35 | noise 0.50 |
|---|---|---|---|
| 12 | 0.95 | 0.75 | 0.625 |
| 18 | 1.00 | 0.65 | 0.375 |
| 24 | 1.00 | 0.90 | 0.625 |
| 36 | 1.00 | 0.975 | 0.725 |
| 48 | 1.00 | 0.975 | 0.85 |
| 72 | 1.00 | 1.00 | 0.85 |

min-N (point / CI-lower≥0.9): noise 0.15 → **12 / 18**; noise 0.35 → **24 / 72**; noise 0.50 →
**not reached / not reached** (even N=72 only reaches point 0.85). **Readout noise is the dominant
sizing driver** — at half-signal noise (0.35) the same 2.3%-variance property needs **N≈72** for a
conservative CI-lower call (point N≈24), and at noise 0.5 the pair is **not reliably decidable at
any N tested** (the point estimate never reaches 0.9). This is a direct argument for maximising
readout reliability (and for fix (a), which *measures* it) — and, because real GCaMP sits firmly in
the moderate-to-high-noise regime, a warning that the real experiment plausibly lands in this
unfavourable corner, not the favourable low-noise one.

**Read-out for funding (conditional / qualitative — SYNTHETIC; see external-validity caveats in the
recommendation).** The decidable core is small in N **in shape** — tens of conditions, not
hundreds — *conditional on* good readout reliability and a non-trivial 2nd-property effect; it is
**not** an absolute size transferable to a wet lab. In the toy, at low noise (0.15) and for a second
measured property carrying ≥~2.3% of held-out response variance, **N ≈ 18** iid-Gaussian conditions
gives reliable (CI-lower ≥0.9) H-weights-vs-H-more recovery; a weak ~1.1%-variance property needs
**N ≈ 36**, and a very weak ~0.4% property is **not reliably decidable at N≤72**. **Readout noise is
the dominant driver**: at moderate noise (0.35) the same 2.3%-variance property needs **N ≈ 72** for
a conservative CI-lower call (point N≈24), and at high noise (0.5) the pair is **not reliably
decidable at any N tested**. Both load-bearing quantities — the 2nd-property held-out variance
fraction and the readout-noise level — are **unknown in advance in the real worm** (the variance
fraction is literally what the experiment is trying to discover; GCaMP noise is high and
signal-dependent, not a knob at 0.15), so these numbers are a **relative/qualitative** guide, never
a wet-lab N. **H-weights is never misclassified at any N, effect or noise** — the risk is entirely
one-directional (power to *detect* the second property: H-more→H-weights at small N / weak effect /
high noise), exactly the asymmetry fix (c) addresses, and the one piece of real-data evidence we
have (the overnight **F4** result: connectome-derived functional weights are held-out *harmful* —
amp-Spearman 0.089 vs 0.129 stimulus-only) points to the *unfavourable* corner of this grid.

---

## Part 2 — H-observation as a 4th ground-truth world, and the 4-way confusion matrix

ON-2's missing outcome: the limit is the **observable**, not the weights/baseline/model-form.
We model a **slow indicator** (e.g. slow calcium) read across an ordered sequence of conditions —
a leaky running integral `o_k = decay·o_{k−1} + (1−decay)·latent_k`, `decay = m/(m+1)` — so each
measurement bleeds in past conditions. The weight-driven signal is **real and reliable**
(test-retest ceiling ≈ 0.97 at every integration level) but its *discriminative* part is integrated
away: one-hop weight-prediction of the observable falls from 0.99 (no bleed) to ~0.50 at m=6.
Crucially **no model of the per-condition weight-latent of `x_k` alone can recover the
cross-condition bleed** — unlike H-model, a model-class expansion cannot close it.

**4-way confusion — OBSERVABLE classifier (12 seeds; H-model over κ∈{0.5,1,2,4}, H-observation over
m∈{2,4,6,10}); the matched-control factorial can never OUTPUT "H-observation":**

| true ↓ / predicted → | H-weights | H-more | H-model | recovery |
|---|---|---|---|---|
| **H-weights** | 12 | 0 | 0 | **1.00** |
| **H-more** | 0 | 12 | 0 | **1.00** |
| **H-model** | 47 | 0 | 1 | **0.02** |
| **H-observation** | 45 | 3 | 0 | **0.00** |

(The lone H-model→H-model is the κ=0.5 near-degenerate seed — the same borderline ON-1 reported as
≈0.00; the result is deterministic under a pinned hash seed, see Reproducibility below.)

**Is H-observation separable? NO — and it is worse than ON-1 feared.** H-observation is *not*
confused with H-model (the "nothing helps" bucket) — because the readout leaves *partial*
weight-correlated signal that beats its shuffle, the factorial reads **"a property helps" → mostly
H-weights** (45/48), occasionally H-more (3/48). So the observable classifier's **"H-weights"
bucket is a garbage bucket** holding true H-weights **and** H-model **and** H-observation; only
H-more is cleanly isolated. A per-property *negative* is not a clean vote for H-model, and a
per-property *positive* does not distinguish "weights close the gap" from "the readout is the
limit." This empirically confirms ON-2's F2 (H-observation is the most-often-realized outcome and
the design is blind to it).

---

## Part 3 — The three proposed H-model rescue fixes: implemented + evaluated

All three were implemented in `rescue.py` and scored on the same 4-way grid (12 seeds).
"Gap closed" = held correlation reaches **β·(ceiling)** with **β = 0.9**.

### Fix (a) — MEASURED absolute-ceiling anchor (intra-"animal" noise ceiling)
Replace ON-1's *assumed* `tau` with a **measured** test-retest reliability ceiling from repeat
measurements of each held condition (`n_repeats≥2`). A property-set closes the gap iff its held
corr ≥ 0.9·(measured ceiling).

| true ↓ | predicted (fix a) | recovery |
|---|---|---|
| H-weights | H-weights ×12 | 1.00 |
| H-more | H-more ×12 | 1.00 |
| H-model | gap-open ×48 | **1.00** |
| H-observation | gap-open ×48 | **1.00** |

**Effect:** rescues **both** H-model and H-observation out of the false "H-weights" verdict — "gap
not closed" is now **measured, not assumed** (every H-model and H-observation world, including the
κ=0.5 near-degenerate cell, reads gap-open under the measured ceiling). **Limit:** H-model and
H-observation land in **one merged `gap-open` bucket**; fix (a) says *"a measurement did not close
the gap"* but not *why* (model vs observable). **Cost:** add ≥2 test-retest repeats on the held
conditions — a modest, standard additional measurement. **Caveat:** the anchor needs a *reliable*
observable — at very low test-retest reliability the β·ceiling bar degenerates (it becomes trivial
to "reach"), so fix (a) presupposes decent readout reliability (the same quantity Part 1 shows
dominates sizing). **A further bias (review S3):** the test-retest ceiling assumes repeats differ
*only* by independent readout noise; real repeats also differ by state drift, adaptation and
bleaching, which **depress** the measured test-retest correlation → **lower** the `β·ceiling` bar →
risk falsely calling a gap "closed." The measured anchor is therefore a *downward-biased* ceiling,
not a clean one.

### Fix (b) — MODEL-CLASS-EXPANSION arm
Add a strictly larger mechanism family (one-hop + a saturating **second-hop** regressor + baseline),
fit train-only. The gap is **model-structural (H-model)** iff a measured property does not close it
**but the richer model does**; it is **observation-limited (H-observation)** iff even the richer
model cannot reach the reliable ceiling.

| true ↓ | predicted (fix a+b) | recovery |
|---|---|---|
| H-weights | H-weights ×12 | 1.00 |
| H-more | H-more ×12 | 1.00 |
| H-model | **H-model ×48** | **1.00** |
| H-observation | **H-observation ×48** | **1.00** |

**Effect:** the **only** fix that restores the **full 4-way** separation — it decides the
mechanism-vs-measurement question directly (expansion closes H-model to ~0.997 ≈ ceiling 0.994;
fails on H-observation at ~0.58, correctly flagging the readout). **Cost:** an **extra arm
spending extra DOF** (this is a separate test, *not* an equal-DOF factorial arm — that is the
price), **and** you must *hypothesize the structural family to expand toward* — you can only
confirm a structural deficiency you can write down. A different, un-guessed structure would be
missed.

### Fix (c) — explicit asymmetric power / MDE pre-registration
Gate the observable classifier's **null ("H-model")** output on a pre-registered **positive
control**: assert the null only if a gap-closing property at the same N/noise *would have been
detected*; otherwise withhold as `inconclusive(underpowered)`.

| regime (positive-control power) | true world | observable | → fix (c) |
|---|---|---|---|
| well-powered N=60, noise 0.15 (detect 1.00 → powered) | H-weights | H-weights ×10 | H-weights ×10 (unchanged) |
| well-powered N=60, noise 0.15 | H-model | H-weights ×10 | **H-weights ×10 (unchanged — confound untouched)** |
| underpowered N=12, noise 3.0, sig 0.3 (detect 0.60 → underpowered) | H-weights | H-weights ×6, **H-model ×4** | H-weights ×6, **inconclusive ×4** |
| underpowered N=12, noise 3.0, sig 0.3 | H-model | H-model ×1, H-weights ×9 | **inconclusive ×1**, H-weights ×9 |

**Effect:** converts **underpowered false-null H-model** verdicts into `inconclusive` — necessary
discipline against accepting an under-powered null (4/10 false H-model nulls on a true H-weights
world withheld). **Limit:** it does **NOT** touch the **high-power structural confound** (true
H-model at N=60 still reads H-weights ×10 under both the observable classifier *and* fix (c)): at
adequate power fix (c) changes nothing, so **by itself it does not restore H-model
identifiability.** **Cost:** free (no extra data) — but insufficient alone.

### Which single fix is most practical?
- **Fix (a) is the minimal practical upgrade** and rescues the **primary** ON-1 confusion
  (H-model/H-observation misread as H-weights): its only cost is test-retest repeats, a standard
  measurement, and it makes "gap closed" measured rather than assumed.
- **Fix (b) is the only fix that answers the headline question** (model-limit vs
  measurement/observation-limit), at the cost of extra DOF + a hypothesized expansion family.
- **Fix (c) is free discipline** to bolt on, but cannot substitute for (a)/(b).
- **Preserved negative:** *no single fix is free and complete.* (a) rescues H-model from H-weights
  but cannot separate it from H-observation; only (b) separates them, at DOF + hypothesis cost;
  (c) alone leaves the structural confound intact.

---

## Recommended B1 design (flagged for INDEPENDENT ADVERSARIAL REVIEW)

> **This is a consequential design recommendation. Per PRD and the harness's GO→review discipline,
> it is flagged for INDEPENDENT ADVERSARIAL REVIEW rather than asserted.**

1. **The decidable core, sized as a CONDITIONAL / QUALITATIVE guide (not an absolute N).** Run the
   add-property + synergy factorial to decide **H-weights vs H-more** (does a second measured
   property add complementary information beyond measured weights?). In shape this is a **small
   design — order tens of co-registered conditions, not hundreds — *if and only if* readout
   reliability is high and the 2nd property carries a non-trivial share of held-out variance**. The
   toy contour (iid-Gaussian conditions, low noise 0.15): reliable CI-lower recovery at **N≈18** for
   a ≥~2.3%-variance property, **N≈36** for a weak ~1.1% property, and **undecidable at N≤72** for a
   very weak ~0.4% property. It becomes **undecidable once readout noise ≈ half the response sd**
   (at noise 0.35 even a 2.3% property needs N≈72; at noise 0.5 no N tested suffices). **Do not quote
   an absolute wet-lab N**: the two load-bearing quantities (the 2nd-property held-out variance
   fraction and the GCaMP noise level) are unknown before the experiment, and the one real-data
   signal we have (F4: connectome-derived weights held-out *harmful* vs stimulus-only) points to the
   unfavourable corner. H-weights is never misclassified; the only sizing risk is one-directional
   (power to *detect* the second property). A positive here is a genuine bridge toward the owner's
   milestone — but the **transferable** lesson is "**readout reliability dominates sizing**," not any
   number.

2. **Mandatory minimal element — fix (a), the measured noise-ceiling anchor** (test-retest repeats
   on held conditions). It is the cheapest additional measurement and converts the H-model verdict
   from *confounded* ("a property helps → H-weights") to a *measured* "gap-not-closed," rescuing
   both H-model and H-observation from the false H-weights bucket. **Require it before any H-model
   claim.** **But it is not sufficient on its own:** it merges H-model and H-observation into a
   single `gap-open` bucket — it says "a measurement did not close the gap" but not *why* — and the
   two imply **opposite next investments** (H-model → change the architecture; H-observation →
   acquire a different/faster readout).

3. **Also mandatory whenever H-model is a decision target — fix (b), a model-class-expansion arm.**
   The owner's binding design principle names **H-model** as a decision target, so distinguishing
   model-limit from observation-limit is **required by default, not an optional "iff you must."**
   Fix (b) is the only tested design that separates them. **Circularity caveat (carry at the point
   of recommending it):** in-silico it restores a clean 1.00 separation *only because the expansion
   family — a saturating second-hop — is exactly the planted H-model deficiency*; the test is
   structurally circular (plant X, expand toward X, recover X). It is the **least transferable**
   number in the package: in the real worm the true structural deficiency is unknown, and an
   **un-guessed** deficiency would be misread as **false H-observation**. So fix (b) delivers "is the
   gap closed by *this guessed* family," not a clean biological model-vs-observation verdict — at the
   cost of extra DOF and a pre-specified family. Pair with **fix (c)** pre-registration (free,
   asymmetric-MDE) so no null is asserted underpowered.

**One-line recommendation (framing-corrected per review BLOCKER — no absolute N):** *Fund the
H-weights-vs-H-more decidable core as a **small design in shape (order tens of stimulus conditions,
not hundreds) — but only IF readout reliability is high; undecidable once readout noise ≈ half the
response sd**, and the required size cannot be pinned in advance because it depends on two quantities
the experiment is meant to discover. The **transferable, fundable claims are the design elements,
not a number**: (i) **readout reliability dominates sizing**; (ii) the **mandatory** elements are
**fix (a)** (a measured noise-ceiling anchor, so "gap closed" is measured not assumed), **fix (b)**
(a model-class-expansion arm — required **whenever H-model is a decision target**, which the owner's
principle makes it by default — carrying its circularity caveat that it can only confirm a structural
deficiency you guess), **asymmetric-MDE pre-registration** (fix c), and **maximising readout
reliability**.* External validity is limited (one-hop linear toy; iid-Gaussian conditions, not a
302-neuron nonlinear animal with across-animal pooling; fix-(b)'s 1.00 is circular; and the real-data
F4 canary points to the unfavourable corner). Without at least fix (a), an H-model outcome from the
factorial is acceptance-of-a-null confounded with a partial/observation-limited positive — the exact
trap ON-1 was built to catch.

---

## Honesty record / boundaries
- **Synthetic throughout.** Toy one-hop circuits; the mapping to real worm/fly biology is
  illustrative of the *method's logic*, not of any biological quantity. No biological claim; no
  biological experiment launched.
- **Scope of the fix results.** H-observation is modelled as a slow-indicator temporal integrator
  (cross-condition bleed). Fix (b) separates it from H-model *because the expansion family is the
  correct structural one for the planted H-model deficiency and the readout transform is outside
  any per-condition model* — the honest caveat is that fix (b) can only confirm a structure you
  think to expand toward. A different un-guessed deficiency would be missed.
- **Reproducibility.** Three ON-1 worlds bit-identical (max |ΔY| = 0 vs git HEAD, same process);
  suite 26/26 green. ON-1's `make_world` seeds its RNG with `hash(hypothesis)`, which Python
  randomises per process; ON-6's new drivers (`sizing.py`, `rescue.py`) pin `PYTHONHASHSEED=0`
  via a one-shot re-exec, so their runs are **byte-identical across invocations** (verified) —
  the lone κ=0.5 borderline is now deterministic rather than a per-process coin-flip (this is also
  why ON-1's prose "0/108" and the harness's 1/108 differ: the same borderline under an unpinned
  seed). All runs go through the frozen leakage-safe `ValidationHarness` (equal-DOF arms for the
  factorial; the fix-(b) expansion is explicitly a separate, extra-DOF test).
- **No data committed.** Only code + this report. The sweep summaries are run artifacts under a
  gitignored `outputs/` directory, not evidence.

## ≤8-line summary
1. **Design-validation only — synthetic, no biological experiment launched, no biological conclusion.**
2. **Sizing of the decidable core (CONDITIONAL / QUALITATIVE — not an absolute N):** small in shape (order tens of iid-Gaussian conditions) *only if* readout reliability is high — toy CI-lower contour: N≈18 (≥~2.3% held-out variance), N≈36 (weak ~1.1%), undecidable at N≤72 (~0.4%); **undecidable once readout noise ≈ half the response sd** (noise 0.35 → N≈72; noise 0.5 → no N tested). **Readout reliability dominates sizing**; **H-weights never misclassified** at any N (one-directional risk). The variance fraction and GCaMP noise are unknown in advance, and real-data F4 (weights held-out harmful) points to the unfavourable corner.
3. **4th world H-observation (readout ceiling) is NOT separable** by the factorial: it reads as **H-weights** (45/48), so the observable "H-weights" bucket conflates H-weights+H-model+H-observation.
4. **Fix (a) measured noise-ceiling:** rescues H-model (1.00) *and* H-observation (1.00) out of H-weights, but merges them into one "gap-open" bucket; cost = test-retest repeats (cheap).
5. **Fix (b) model-expansion arm:** the ONLY fix restoring full 4-way separation (H-model 1.00, H-observation 1.00); cost = extra DOF + a hypothesized structural family. **Circularity caveat (least transferable number):** the 1.00 holds only because the expansion family *is* the planted deficiency; an un-guessed real deficiency would read as false H-observation.
6. **Fix (c) MDE pre-registration:** catches underpowered false-nulls (→ inconclusive) but does NOT fix the high-power structural confound — necessary, not sufficient.
7. **Recommended B1 (framing-corrected):** fund the H-weights-vs-H-more decidable core as a *conditional qualitative* design (order tens of conditions *if* readout reliability is high; no absolute wet-lab N); **mandatory** elements = **fix (a)** noise-ceiling anchor + **fix (b)** model-expansion arm (required whenever H-model is a decision target — with its circularity caveat) + fix (c) asymmetric-MDE pre-registration + maximise readout reliability. Foreground the design elements, not a number.
8. **Consequential design recommendation — flagged for independent adversarial review before B1 funding.**
