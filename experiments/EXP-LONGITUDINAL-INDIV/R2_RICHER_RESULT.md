# R2 individual-specificity — RICHER-FINGERPRINT result (DANDI:001676)

**VERDICT: NOT-CONFIRMED (reported as PARTIAL — explicitly NOT confirmed).** The richer per-cell fingerprint
(graded amplitude retained + 6 HD-derived multi-features) **substantially lifted** the shape-beyond-PD
individual-identity effect — **4 of 6 cohorts now clear the pre-committed de-novo floor** (vs **0 of 6** for the
shape-only confirmation), including the **largest new-subject cohort (A0670 creg183×40, z=90)** and **2 of 3**
cohorts in **each** subject. **But the frozen CONFIRMED rule specifically requires the pre-designated DISCOVERY
cohort (A0642 creg465×20) to clear the floor, and it does NOT** (its fold stayed 1.39×, unchanged from shape-only).
Per the frozen prereg this is NOT CONFIRMED; it is a PARTIAL pass and is **not stretched** into a confirmed claim.
R2 stays **EXPLORATORY-POSITIVE**. This was the **last fingerprint variant on 001676**.

Frozen richer prereg: `PREREG_RICHER.md` + scorer `confirm_676_richer.py`, committed `5140cb1` **before any score**.
Floor reused UNCHANGED from the confirmation freeze `a071dc1`. Results: `artifacts676/r2_richer_result.json`.
Light-CPU single-threaded, no NEURON. Raw data gitignored. CellReg = scoring label only.

## What changed vs the shape-only confirmation (ONLY these two things)
1. **Fingerprint:** PD-aligned **GRADED** tuning curve (amplitude RETAINED, mean-centered, NOT variance-normalized)
   ⊕ 6 HD-derived session-local scalars {MVL, peak-to-baseline, FWHM, circular skewness, secondary-peak ratio,
   within-session odd/even split-half reliability}, then all 126 dims z-scored across the cohort's present
   cell-sessions (label-free; retains per-cell amplitude relative to population).
2. **Metric:** negative **standardized Euclidean** distance (amplitude-sensitive), vs the confirmation's
   Pearson-on-shape (amplitude-blind).
Everything else — 120 bins, σ=1.5, von Mises-µ alignment, ±45° PD-matched distractor band, reliability floor
MVL≥0.2, cells in ≥5 sessions, all earlier→later pairs, tie-fair top-1, within-band shuffled-identity null,
bootstrap unit = global cell, **gate A (obs > null_mean + 5·null_SD)**, **gate B (boot-CI-lower ≥ 1.5× within-band
chance)** — is byte-identical to `confirm_676.py`. The floor was NOT re-opened.

> Leakage guard: the route-(i) sketch listed "cross-session tuning reliability"; that needs CellReg to link
> sessions (the scoring label) and was **excluded as circular leakage**. Feature 6 uses within-session split-half
> reliability instead.

## Primary result — all 6 cohorts, both subjects (frozen floor, nperm=2000)
| subject / cohort | sess | obs top-1 | within-band chance | fold | z vs null | boot CI95 | floor 1.5×chance | gate A | gate B | PASS |
|---|---|---|---|---|---|---|---|---|---|---|
| A0642 creg409×35 | 35 | 0.258 | 0.119 | 2.17 | 92.0 | [0.227, 0.288] | 0.178 | ✓ | ✓ | **PASS** |
| **A0642 creg465×20 (DISCOVERY)** | 20 | 0.215 | 0.154 | 1.39 | 21.1 | [0.202, 0.272] | 0.231 | ✓ | ✗ | **fail** |
| A0642 creg276×15 | 15 | 0.308 | 0.122 | 2.53 | 47.3 | [0.233, 0.316] | 0.183 | ✓ | ✓ | **PASS** |
| **A0670 creg183×40 (new subject)** | 40 | 0.290 | 0.147 | 1.97 | 89.6 | [0.324, 0.398] | 0.221 | ✓ | ✓ | **PASS** |
| A0670 creg173×19 | 19 | 0.299 | 0.190 | 1.57 | 28.8 | [0.269, 0.385] | 0.285 | ✓ | ✗ | **fail** |
| A0670 creg150×16 | 16 | 0.273 | 0.139 | 1.97 | 37.4 | [0.270, 0.365] | 0.208 | ✓ | ✓ | **PASS** |

- **Gate A passes everywhere (z = 21–92)**, as in the confirmation — the effect's EXISTENCE replicates robustly.
- **Gate B now passes on 4 of 6** (vs 0/6 shape-only): the richer, amplitude-retaining fingerprint carries enough
  extra individual-discriminative information to clear the 1.5×-CI-lower bar on the 4 **larger-candidate-pool**
  cohorts, in **both** subjects.
- **The 2 failures are the 2 cohorts with the highest within-band chance / smallest effective candidate pools**
  (465×20: floor 0.231; 173×19: floor 0.285) — the hardest bar. One of them is the **pre-designated discovery
  cohort**, whose fold (1.39×) did **not** improve over shape-only at all.

## HD-shuffle artifact control (condition 2) — PASSES on all 6 (signal is HD-driven), with one honest caveat
Fingerprint recomputed from `ROI_dFF` binned by circularly time-shifted HD. At the primary reliability floor
(MVL≥0.2) the HD-shuffle **collapses so hard it cannot even be scored** (reliable cell-sessions drop ~5×,
<10 per pair → None) on all 6 cohorts. Clean same-cells comparison at rel-floor 0:

| subject / cohort | normal fold (relfloor0) | HD-shuffle fold (relfloor0) |
|---|---|---|
| A0642 creg409×35 | 2.56× | **1.38×** |
| A0642 creg465×20 | 1.57× | **1.13×** |
| A0642 creg276×15 | 2.73× | **1.29×** |
| A0670 creg183×40 | 2.17× | **1.17×** |
| A0670 creg173×19 | 1.55× | **1.11×** |
| A0670 creg150×16 | 2.08× | **1.08×** |

All HD-shuffle folds (1.08–1.38) are **below** the 1.5× floor → the richer-fingerprint identity **fails the floor
under HD-shuffle on every cohort** → signal is genuinely HD-tuning-driven, **not** a stable non-HD artifact.
**Honest caveat:** the A0642 shuffle residuals (1.13–1.38) are higher than the shape-only control's clean
~1.06–1.12 — because the richer fingerprint **retains graded amplitude**, and per-cell amplitude/baseline is a
partially stable property that does not vanish entirely under HD-shuffle. The collapse is cleanest on the new
subject A0670 (1.08–1.17). So a *minor* part of the lift rides on a more artifact-susceptible amplitude channel;
it still collapses below the floor, so the control passes, but this is disclosed, not corrected post-hoc.

## Verdict rationale (frozen rule, no stretching)
The frozen CONFIRMED rule (PREREG_RICHER §4) requires the floor to pass on the **discovery cohort AND ≥1 further
A0642 cohort AND ≥1 new subject**, plus surviving HD-shuffle. HD-shuffle survives; ≥1 further A0642 cohort passes
(409×35, 276×15); ≥1 new subject passes (183×40, 150×16). **But the discovery cohort (465×20) fails gate B.**
Because the rule names the discovery cohort explicitly, the CONFIRMED condition is **not met** → **NOT-CONFIRMED**,
reported as **PARTIAL** (passes on a specified-but-incomplete set). Per the prereg, a partial pass is a legitimate
outcome and **must not be stretched** into a confirmed claim. **No mandatory-review flag is raised** (that path is
reserved for CONFIRMED).

What this IS (honest, positive): richer fingerprints produce a **large, two-subject-replicated lift** — from 0/6
to 4/6 cohorts over a conservative pre-committed effect-size floor, with the single largest cohort at z=90, all
HD-driven. What it is NOT: a clean pass of the *exact* pre-registered CONFIRMED set, because the two
highest-chance cohorts (incl. the designated discovery cohort) stay sub-threshold.

## Caveats / notes for reviewers
- **Cell-weighted bootstrap nuance (same frozen estimator as the confirmation).** The bootstrap unit = global
  cell, so the CI centers can sit off the pair-weighted point `obs`: for A0642 slightly **below** (as in the
  confirmation), for A0670 slightly **above** (e.g. 183×40 obs 0.290, CI [0.324, 0.398]). This is the identical
  frozen estimator, disclosed not adjusted; it does not change which cohorts pass.
- **The CONFIRMED gate hinges on one named cohort.** Whether "discovery cohort must pass" is the right gate when
  4/6 cohorts (incl. a new subject at z=90) clear the floor is a **governance question** — it is NOT self-
  adjudicated here. The frozen rule is applied as written: NOT-CONFIRMED.
- **Scope:** 1P calcium, ADn HD cells, 2 subjects, up to ~8 weeks. Tuning-fingerprint IDENTITY persistence — a
  necessary condition for individual reconstruction, NOT reconstruction, NOT identity/consciousness. No overclaim.
  Null preserved.

## Recommendation (frozen endpoint)
Keep status **EXPLORATORY-POSITIVE**, now strengthened: the modest effect is **not a fixed ceiling** — a
richer, amplitude-retaining, multi-feature fingerprint lifts **4/6 cohorts over the pre-committed floor across
both subjects**, while the single pre-registered CONFIRMED criterion (discovery-cohort pass) is not met. **This is
the last fingerprint variant on 001676; no further variants are proposed.** The honest endpoint: the individual
tuning-identity signal is real, replicated, HD-driven, and now shown to be *stronger than the shape-only estimate
suggested* — but it is **not confirmable under the exact pre-registered criterion on this substrate**.
