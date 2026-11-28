# R2 RICHER-FINGERPRINT — INDEPENDENT ADVERSARIAL REVIEW (governance adjudication)

**Reviewer:** independent adversarial (LLM + light-CPU; NO NEURON, NO heavy CPU — B1c owns the cores).
Mandate = adjudicate the governance question AND try to KILL the claim, WITHOUT lowering the frozen bar.
**Target:** `R2_RICHER_RESULT.md` (commit `873d193`) — richer fingerprint lifts 4/6 cohorts over the
pre-committed floor but fails the frozen CONFIRMED rule because the named DISCOVERY cohort fails.
**Artifacts re-checked:** `artifacts676/r2_richer_result.json`; `confirm_676_richer.py` vs `confirm_676.py`
(floor-logic diff); `PREREG_RICHER.md` (`5140cb1`), `PREREG_CONFIRM.md` (floor `a071dc1`); prior review
`R2_001676_REVIEW.md` (`45c37d5`). No re-extraction (raw gitignored; no NEURON/heavy CPU): recomputed
folds/gates from the committed json and diffed the scorers.

---

## VERDICT (one line)

**NOT-CONFIRMED STANDS.** The frozen rule is unambiguous and principled, the discovery cohort genuinely
fails (point fold 1.39× < 1.5×, not a CI-width artifact), and relaxing the clause post-hoc because 4/6
"feels like" confirmation is exactly the goalpost-move the program forbids. **Status: (a) EXPLORATORY-POSITIVE,
strengthened** — with **(b)** (a FRESH pre-registration on NEW data) as the *only* disciplined route to a
future CONFIRMED claim. **Do NOT promote to CONFIRMED. No mandatory-review flag (reserved for CONFIRMED).**
The agent's refusal to self-adjudicate and its PARTIAL (not CONFIRMED) label were correct.

---

## 1. Governance adjudication — does the frozen rule genuinely require the discovery cohort?

**Yes, explicitly and specifically.** Both freezes state the CONFIRMED condition as a *conjunction* with the
discovery cohort as a required conjunct:

- `PREREG_CONFIRM.md` §FINAL VERDICT RULE (floor `a071dc1`): "de-novo floor (A+B) passed on the **discovery
  cohort-1 re-score** AND on ≥1 additional A0642 cohort AND ≥1 new subject, AND … survives HD-shuffle."
- `PREREG_RICHER.md` §4 (`5140cb1`): "richer fingerprint clears the pre-committed floor (A+B) on the
  **discovery cohort** AND ≥1 further A0642 cohort AND ≥1 new-subject (A0670) cohort, AND survives HD-shuffle."

This is **not** "a set that happens to include it." The discovery cohort (A0642 creg465×20) is named as a
mandatory term. It fails gate B → CONFIRMED is not met → NOT-CONFIRMED. The scorer applied the rule as
written. Correct.

**Is "discovery cohort must pass" principled or arbitrary?** It is **principled**: it is a standard
discovery-vs-confirmation guard. Requiring the cohort where the hypothesis was generated to re-clear the bar
under the newly-frozen fingerprint protects against the fingerprint having been (even implicitly) tuned to
discovery-cohort idiosyncrasies. Because the clause is a *defensible, deliberately-chosen* criterion — not a
typo or a mechanical artifact — honoring it is **mandatory**, and relaxing it is *less* excusable than relaxing
an accidental gate. (Contrast the prior review's g3: that gate was mathematically self-contradictory, i.e.
genuinely mis-specified. This gate is not mis-specified; it is simply strict.)

**The temptation, and why it is refused.** The result's pattern is seductive: 4/6 clear the floor, 2-subject
replicated, the new subject at z=90, all HD-driven, 0/6 → 4/6 over the shape-only baseline. One is tempted to
say "surely 4/6 incl. a fresh subject is confirmation and the single failing discovery cohort is a quibble."
That reasoning **lowers a frozen bar after seeing the scores**, which is the exact trap pre-registration exists
to prevent. The honest default — the frozen rule returned NOT-CONFIRMED, so it stands — holds.

**Is the discovery-cohort clause the *right* gate for this signal? (A real, but separately-filed, argument.)**
There is a genuine scientific case that the clause guards the wrong failure mode *here*: overfitting-to-discovery
predicts the effect is **strongest on the discovery cohort and weaker on held-out data**. The observed pattern
is the **opposite** — the discovery cohort is the *weakest* of all six (see §2), and the effect replicates
*strongly* on a brand-new subject (A0670 183×40, z=90). So the data themselves argue the discovery cohort is
simply this program's weakest/hardest cohort, not the arbiter of overfitting. **But this is a post-hoc
observation and cannot license relaxing the frozen rule.** Its *only* legitimate use is as design input for a
**fresh** pre-registration with a better de-novo rule, frozen before new data — path (b).

**The disciplined path (recommended):** do NOT re-read this result as CONFIRMED. If the program wants a
CONFIRMED individual-specificity claim, pre-register a de-novo rule (e.g. "largest cohort of a NEW, as-yet-
unscored subject clears floor A+B with HD-shuffle collapse", or a majority-of-cohorts rule) and FREEZE IT
BEFORE scoring NEW data (a third 001676 subject, or a second dataset). Critical caveat: you may **not** re-use
these same six cohorts under a freshly-chosen "majority" rule — choosing "majority" *after* seeing 4/6 pass is
itself post-hoc rule-selection. A clean confirmation needs genuinely untouched data. (Note the richer prereg
already declared this "the LAST fingerprint variant on 001676", so a fresh confirmation must also hold the
fingerprint fixed, which it now is.)

## 2. Why does the discovery cohort fail? — genuine weakness, not merely the hardest bar

Recomputed from the json (A0642 creg465×20): obs 0.2148, within-band chance 0.1540, **fold 0.2148/0.1540 =
1.39×**, floor 1.5×chance = 0.2310, boot-CI95 [0.2022, 0.2722], gate A z=21.1 ✓, gate B ✗. Confirmed.

Two distinct facts make this a **genuine signal weakness**, not a pure power/CI artifact:
1. **The point estimate itself fails.** Fold 1.39× is below 1.5× *at the point*, and even obs (0.2148) < floor
   (0.2310). This is **not** a borderline-CI-width failure — it is the weakest fold of all six cohorts, and it
   **did not improve at all** over the shape-only confirmation (1.39× then, 1.39× now). The amplitude-retaining
   fingerprint, which lifted the other five, bought this cohort nothing.
2. **It is weakest even on the artifact-independent relfloor-0 read.** Its relfloor0 normal fold is **1.57×**,
   the lowest of the three A0642 cohorts (vs 2.56× and 2.73×). So the discovery cohort has the weakest underlying
   HD-tuning-identity signal *and* the hardest bar (highest within-band chance 0.154 = smallest effective
   candidate pool, ~6.5 candidates, from only 20 sessions).

**Contrast the *other* failure (A0670 creg173×19), which IS a power artifact:** its point fold is **1.57× (above
1.5×)**, but the CI-lower (0.2694) misses the floor (0.2852) because it is the lowest-power cohort (highest
chance 0.190, fewest pairs 153). Two different failure modes — and distinguishing them matters: the discovery
failure is substantive, the 173×19 failure is width-driven.

**Effect on the governance question:** the discovery cohort being genuinely the weakest *strengthens* the
scientific argument that the discovery-cohort clause is not the ideal gate — but, again, that only justifies a
fresh pre-registration, never relaxing this one. NOT-CONFIRMED stands either way.

## 3. Integrity / leakage / amplitude-artifact

**Floor logic byte-identical (no silent loosening): VERIFIED.** Diff of `score()` in `confirm_676_richer.py` vs
`confirm_676.py`: `gateA = obs > nmean + 5*nsd`, `gateB = ci[0] >= 1.5*chance`, the within-band chance, the
shuffled-identity null, and the cell-unit bootstrap (`rng.integers(0,len(cm),len(cm))`, 2000 resamples) are
**line-for-line identical**; `tiefair_top1` diffs to zero. The **only** scoring changes are (i) the disclosed
`[[RICHER METRIC]]` line — Pearson dot/NB → negative standardized Euclidean distance; and (ii) the primary null
default nperm 1000→2000. Change (ii) is a **tightening toward both preregs' "≥2000 perms"**, not a loosening,
and gate A (the non-binding gate here) passes at z=21–92 regardless. The floor was not re-opened.

**Freeze ordering: VERIFIED.** `a071dc1`(floor) is an ancestor of `5140cb1`(prereg+scorer), which is an
ancestor of `873d193`(result). Fingerprint and floor were committed before any score.

**Leakage guards: VERIFIED.**
- *Predict-later-from-earlier intact:* pairs are `(e,l) with l>e`, query=later rows, ref=earlier cols. ✓
- *CellReg = label only:* fingerprints are built from dFF/HD; CellReg (`creg[g,j]`) supplies only the cross-
  session ground-truth correspondence (the diagonal = true match) and the standardization uses label-free
  population statistics. ✓
- *Cross-session reliability correctly excluded as circular:* feature 6 is **within-session** odd/even split-half
  (`SH` from even/odd timepoints inside one session) — needs no cross-session link, so no label leakage. The
  prereg's exclusion of cross-session reliability is honored in code. ✓
- *HD-shuffle control valid:* large random circular roll per session (`rng.integers(len//4, 3*len//4)`), run at
  rel_floor 0 (same cells both ways) so collapse is demonstrated, not an exclusion artifact. ✓

**Amplitude-artifact scrutiny (the key integrity caveat) — CONFIRMED as disclosed, and it matters for *which*
cohorts to trust.** HD-shuffle folds at relfloor0:

| cohort | normal fold | HD-shuffle fold | HD-shuffle residual above chance |
|---|---|---|---|
| A0642 409×35 | 2.56× | **1.38×** | elevated |
| A0642 465×20 (discovery) | 1.57× | 1.13× | modest |
| A0642 276×15 | 2.73× | **1.29×** | elevated |
| A0670 183×40 (new subj) | 2.17× | **1.17×** | low |
| A0670 173×19 | 1.55× | 1.11× | low |
| A0670 150×16 | 2.08× | **1.08×** | ~clean |

The control **passes as written** — every shuffle fold (1.08–1.38) is below the 1.5× floor, so amplitude/baseline
alone *cannot* manufacture a gate-B pass; a pass requires HD-tuning information on top. **But** the A0642 shuffle
residuals (1.13–1.38) are materially higher than A0670 (1.08–1.17). The richer fingerprint retains graded
amplitude, and per-cell amplitude/baseline is a partially-stable NON-HD property (ROI brightness, baseline F)
that survives HD destruction. So **two of the four passes are on A0642 (409×35, 276×15), where a measurable
non-HD amplitude channel inflates the FULL fold** — their HD-specific increment is real but partly rides an
artifact-susceptible channel.

**Is A0670 trustworthy? YES — it is the cleaner, more trustworthy evidence, and it is the subject that matters
most for replication.** On the new subject the HD-shuffle collapses nearly to chance (1.08–1.17), so the primary
passes (183×40 at fold 1.97×/z=90, 150×16 at 1.97×) are genuinely HD-tuning-driven with minimal amplitude
contamination. Two further robustness points on A0670: (a) its passes clear 1.5× **at the point estimate** (both
1.97×), so they do not depend on the cell-weighted-bootstrap quirk that places A0670 CI-centers above the point
`obs`; (b) the disclosed estimator quirk is the *identical frozen estimator* that produced 0/6 in the shape-only
confirmation, so it is not a newly-favorable choice. The new-subject replication is therefore **real, HD-driven,
and clean** — this is the strongest part of the result and is exactly why the signal deserves "strengthened"
rather than "unchanged."

**Net integrity assessment:** no manipulation, no silent loosening, no leakage; all gate arithmetic reproduces
from the json; the single substantive caveat (amplitude artifact on A0642) is disclosed, bounded, and does not
reach the new-subject passes.

## 4. Honest status recommendation

**(a) EXPLORATORY-POSITIVE, strengthened** — current status — **plus (b)** as the sole route to any CONFIRMED
claim. **(c) CONFIRMED-with-qualification is rejected**: it cannot be defended without lowering the frozen bar,
because the named discovery cohort genuinely fails (point fold 1.39×) under a principled, unambiguous clause.

What is now established, honestly: a richer amplitude-retaining, multi-HD-feature fingerprint produces a **large,
two-subject-replicated lift** (0/6 → 4/6 over a conservative pre-committed floor), the signal is genuinely
HD-tuning-driven (HD-shuffle collapses below floor on all six), and the **new-subject replication is clean**
(A0670 shuffle residual ~1.1×, primary 1.97×/z=90). The individual tuning-identity signal is real, replicated,
HD-driven, and stronger than the shape-only estimate implied — but **not confirmable under the exact frozen
criterion on this substrate.** Scope unchanged: tuning-fingerprint identity persistence, a *necessary condition*
for individual reconstruction — NOT reconstruction, NOT identity/consciousness; 1P calcium, ADn HD cells, 2
subjects. Null preserved.

**Single most important reason NOT-CONFIRMED stands:** the frozen rule names the discovery cohort as a required
conjunct, that cohort fails gate B *at the point estimate* (fold 1.39× < 1.5×, not a CI-width artifact), and the
clause is a principled anti-overfitting guard — so honoring it is mandatory; relaxing it because 4/6 feels like
confirmation is the goalpost-move the program forbids.
