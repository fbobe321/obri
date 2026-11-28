# B1 Design-Validation (ON-6) — Independent Adversarial Review

**Date:** 2026-11-24 · **Reviewer role:** INDEPENDENT adversarial (did NOT author ON-1/ON-2/ON-6,
the B1 initiative, or the receptor-sign run). ·
**Target:** `experiments/EXP-WORM/B1_DESIGN_VALIDATION.md` (ON-6) + code
`experiments/EXP-WORM/validation/b1_identifiability/{worlds,sizing,rescue}.py`. ·
**Context read:** `B1_IDENTIFIABILITY_STUDY.md` (ON-1), `EXP-CAUSAL2HOP/B1_INITIATIVE_REVIEW.md`
(ON-2), `docs/OBRI_DIRECTOR_DECISION_2026-11-25_B1_INITIATIVE.md`. ·
**Mode:** CPU-only, read-only. The frozen receptor-sign run (`.22/.21`, `gpu/outputs/addprop/`)
was **not touched** (confirmed — this review ran only the synthetic, gitignored b1_identifiability
scripts in `venv-eworm`). No biological claim, no experiment launched, md deliverable only.

**Not relitigated (per instructions):** ON-1's established finding — the factorial cleanly decides
H-weights-vs-H-more but confounds H-model (and H-observation) into the H-weights bucket. This review
stress-tests ON-6's **new, funding-relevant** claims only.

---

## VERDICT: **SOUND-WITH-CORRECTIONS** — with **one BLOCKER** on the funding-facing framing

ON-6 is a methodologically honest piece of **design validation**, and its code is deterministic
(I re-ran it; the full grid is byte-identical across invocations). The rescue-fix tables reproduce
exactly and the three fixes are logically correct in-silico repairs of the ON-1 confound. **One
reproducibility defect, however: the doc's sizing tables are transcribed from a stale gitignored
artifact and do NOT regenerate from the committed `sizing.py` — a fresh run moves the harder-regime
min-N materially upward (Check 3).**
**But the two funding-relevant conclusions over-transfer a toy result to a wet lab:** (1) the
`N≈30` sizing is quoted as if it were an absolute experiment size, when it is only a
qualitative/relative guide whose preconditions the real worm likely violates; and (2) fix-(a) is
filed as the "minimal sufficient" upgrade and fix-(b) as optional, when the owner's own stated
decision (distinguish H-weights/H-more/**H-model**) makes separating model-limit from
observation-limit mandatory — which fix (a) provably cannot do. The underlying method work should
proceed and inform B1 initiative v2; the **recommendation text** must be corrected before it reaches
a funding decision or a collaborating wet lab.

---

## Check 1 — External validity: does fundable-N≈30 (and the sizing table) transfer to the real worm? **NO — qualitative/relative only.** [BLOCKER + 2 MAJOR]

I confirmed the sizing numbers are exactly as reported (Check 3) and that the effect-size axis
`var(B)/var(y)` reproduces to 2 decimals (0.38 / 1.14 / 2.30 / 5.02 / 8.58 % for amp
0.20/0.35/0.50/0.75/1.00). So the critique below is **not** that ON-6 computed its toy wrong — it
is that the toy's governing quantities do not exist, or are unknowable, in the real experiment.

**[BLOCKER] E1 — the sizing table is indexed by two quantities the wet lab cannot supply in
advance, and the headline strips them.** The table's axes are (i) the **2nd property's held-out
variance fraction** `var(B)/var(y)` and (ii) **readout noise**. The `N≈18–20` headline is the
`effect=0.5 (2.3% var), noise=0.15` cell (verified: point-N 12 / CI-lower-N 18). In the real worm
you do **not** know, before running, what fraction of held-out calcium variance a candidate 2nd
property (gap conductance, receptor-sign, tonic drive) carries — that fraction is literally what the
experiment is trying to discover — and the GCaMP noise level is high and signal-dependent, not a
knob at 0.15. A number quoted to a wet lab as "`N≈30`" with those two conditions dropped (as the
one-line recommendation and summary line 7 do) is precisely the trap this review was commissioned
to catch. **`N≈30` is not a trustworthy absolute; it is a qualitative guide ("order tens, at good
readout reliability").**

**[MAJOR] E2 — the toy's "N" is iid-Gaussian stimulus *conditions*, not worm *animals*; the
generative model is the factorial's own linear family.** Four specific transfer breaks:
- **Sample unit.** `N` = `n_sources` = independent conditions whose stimuli `x` are iid
  `standard_normal(30)` — a full-rank, information-rich design matrix. Real worm "conditions" are
  few, strongly correlated, and **pooled across animals** with identity-alignment noise the toy
  omits entirely. The effective number of independent held observations in biology is far below the
  nominal `N`, so `N=30` toy-sources ≠ 30 worm animals. (The toy even holds the 302→30-neuron scale
  fixed and never varies it.)
- **Linearity / near-tautology.** Worlds are **one-hop linear**: `y = g0·(A⊙W)@x + b + κ·NL + noise`.
  In an H-weights world the discriminating signal *is* a linear function of the measured weights, so
  property A is close to tautologically sufficient. The real worm is recurrent, nonlinear, graded+
  spiking; measured weights feed a dynamical system whose calcium readout is nonlinear and
  history-dependent, so "weights beat shuffle" power is **not** governed by the toy's clean linear
  SNR.
- **Noise model.** iid Gaussian scaled to response sd. Real GCaMP noise is signal-dependent,
  heavy-tailed, with drift/motion/bleaching. ON-6's **own dominant finding** — readout noise
  dominates sizing, and at `noise≈0.5` the pair is **undecidable at any N tested** (verified:
  `effect=0.5,noise=0.5 → point-N 72, CI-lower None`) — combined with real GCaMP sitting firmly in
  the moderate-to-high-noise regime, implies the real experiment plausibly lands in the
  `N≈36–72 / undecidable` corner, **not** the `N≈18–20` corner.
- **Real-data canary.** The overnight F4 result (connectome-derived functional weights are held-out
  **harmful**: amp-Spearman 0.089 vs 0.129 stimulus-only, per ON-2) is a direct signal that, in the
  actual worm model, the measured-weights property does not even beat stimulus-only — i.e. the real
  regime currently looks like the *unfavorable* corner of this grid.

**[MAJOR] E3 — the H-observation ("slow calcium") construction is qualitatively apt but
quantitatively arbitrary.** ON-6 models the readout ceiling as a leaky **cross-condition** integral
over an *ordered condition sequence* (`decay = m/(m+1)`). Real calcium integration is a
**within-trial temporal convolution** (~1.7 s kernel), not bleed across a designed condition order.
The qualitative point transfers (a reliable-but-non-discriminative readout ceiling exists and the
matched-control factorial is blind to it — empirically it reads 45/48 such worlds as H-weights,
reproduced). The severity (`m=6`) and therefore the exact confusion counts do **not** map to any
biological quantity.

**What *does* transfer (stated fairly):**
1. The decidable core is a **small-N** design in shape — tens, not hundreds — *conditional on* good
   readout reliability and a non-trivial 2nd-property effect.
2. **Readout reliability dominates sizing** — an actionable, genuinely transferable lesson, and a
   direct argument for maximising indicator reliability and for fix (a).
3. At poor readout reliability the pair is **not reliably decidable at any N** — a real caution the
   wet lab should hear.
4. **H-weights is never misclassified** → the sizing risk is one-directional (power to *detect* the
   2nd property). This asymmetry is structurally robust and does transfer qualitatively.

**Required correction:** quote the sizing only as a **relative/qualitative** guide ("order tens of
co-registered conditions *if* readout is reliable; undecidable at poor reliability"), never as an
absolute `N`. Every appearance of `N≈30` must carry its two preconditions (2nd-property variance
fraction and readout-noise level) inline, and state that the real regime is currently unknown and
the one available real-data signal (F4) points to the unfavorable corner.

---

## Check 2 — Fix-(a) sufficiency: is "require (a), add (b) iff…" the right call for the owner's decision? **NO — fix (a) alone is insufficient; (b) is effectively required.** [MAJOR + 1 MINOR]

Fix (a) (measured test-retest noise-ceiling anchor) is correctly the **minimal** upgrade that kills
the *primary* ON-1 confound: it moves H-model and H-observation out of the false "H-weights" verdict
and makes "gap closed" **measured, not assumed** (reproduced: fix-a recovery 1.00 for both, all 48
worlds → merged `gap-open`). That much is sound and correctly "minimal."

**[MAJOR] S1 — the merged `gap-open` bucket collapses exactly the fork the initiative exists to
resolve.** The owner's binding design principle (director decision) requires distinguishing
H-weights / H-more / **H-model**; H-model is a named decision target, and ON-2 established
H-observation is the outcome OBRI's negatives most often hit (C2/C3/C4 all died on measurement
walls). H-model and H-observation imply **opposite next investments**: H-model → stop buying
measurements, change the architecture; H-observation → the model may be fine, acquire a different/
faster *readout*. Fix (a) cannot tell them apart ("a measurement did not close the gap," but not
why). So for the owner's actual decision the answer to "must you distinguish model-limit from
observation-limit?" is **YES by default** — which makes fix (b) **effectively required**, not the
optional "iff…" the recommendation files it as. Reframe: *require (a); require (b) whenever H-model
is a live decision target (which the owner's own principle makes it).*

**[MAJOR] S2 — fix (b)'s 1.00 separation is the least transferable number in the package
(circularity), and the recommendation line omits the caveat.** Fix (b) restores full 4-way
separation (reproduced: H-model 1.00, H-observation 1.00) **only because the expansion family — a
saturating second-hop — is exactly the planted H-model deficiency.** The test is structurally
circular: plant structure X, expand toward X, recover X. ON-6 discloses this in its honesty record
("can only confirm a structure you think to expand toward"), but the *recommendation* and summary
line 5 carry the "only fix that restores full 4-way separation / H-model 1.00" without the caveat.
In the real worm the true structural deficiency is unknown; an un-guessed deficiency would be
misread as **H-observation** (false). So even "add (b)" does not deliver a clean model-vs-
observation verdict biologically — it delivers "is the gap closed by *this guessed* family." The
recommendation must carry that limit at the point of recommending (b).

**[MINOR] S3 — the measured ceiling presumes repeats share the same latent.** Fix (a)'s test-retest
ceiling assumes repeats differ **only** by independent readout noise. Real repeats also differ by
state drift, adaptation, and bleaching, which **depresses** the measured test-retest correlation →
lowers the `β·ceiling` bar → risks falsely calling a gap "closed." ON-6 notes the low-reliability
degeneracy but not this bias direction; it should.

---

## Check 3 — Robustness / reproducibility / determinism. **Determinism holds, but the committed sizing tables are STALE and do not regenerate from the committed code.** [MAJOR + 1 MINOR]

I re-ran the synthetic scripts in `venv-eworm` (frozen GPU run untouched):

- **`rescue.py` (full, 12 seeds, K=40): run twice → byte-identical**, and matches the doc exactly —
  observable H-model acc 0.021 (the lone κ=0.5 seed), H-observation 0.00 (45 H-weights / 3 H-more);
  fix-(a) 1.00/1.00 into merged `gap-open`; fix-(b) H-model 1.00 / H-observation 1.00; fix-(c) demo
  (well-powered detect 1.0; underpowered detect 0.6; 4/10 and 1/10 false-null H-model → inconclusive).
  **Rescue is fully reproducible and its tables are sound.**
- **`sizing.py` determinism: confirmed.** I ran the full grid (40 seeds, K=40) twice via the
  committed entry point → **byte-identical** JSON across invocations; `--quick` twice likewise. The
  PYTHONHASHSEED re-exec genuinely pins `hash(hypothesis)`; current code is deterministic. The
  `var(B)/var(y)` calibration also reproduces (0.38–8.58 %).

**[MAJOR] R1 — the committed sizing JSON (which the doc faithfully transcribes) is NOT reproduced by
a fresh run of the committed `sizing.py`, and the fresh numbers are WORSE in the harder regimes.**
The doc's tables match the stale `outputs/b1_sizing_summary.json` artifact to the digit (verified),
but that artifact is from an earlier code/seed state (outputs are gitignored, so it lingered). A
fresh deterministic run of the *committed* code (same venv) gives materially different min-N exactly
where it matters for funding:

| cell | doc / committed | fresh committed-code run |
|---|---|---|
| effect=0.2 (0.4% var), noise=0.15 | CI-lower **48** | CI-lower **unreachable at N≤72** |
| effect=0.5 (2.3%), noise=0.35 (moderate) | CI-lower **48** | CI-lower **72** |
| effect=0.5, noise=0.5 | point **72** | point **unreachable at N≤72** |
| amp 0.20 recovery @ N=36 / N=48 | 0.975 / 1.00 | 0.90 / 0.975 |

The **low-noise favourable core reproduces** (`effect=0.5,noise=0.15 → 12/18`; `effect≥0.75 → 12/12`;
`effect=0.35 → 12/36`), so the "N≈18–20 at low noise, ≥~2% property" headline survives. But the
doc's "**N≈36–48 for a weak property or moderate readout noise**" does **not** survive regeneration —
it becomes **N≈72 or not-decidable-at-N≤72**. This both (i) falsifies the doc's implicit
reproducibility claim (the quoted tables cannot be regenerated from the committed code) and (ii)
pushes the biologically-relevant regime (moderate/high GCaMP noise, weak 2nd property) further toward
"undecidable," compounding Check 1. Required: **regenerate every sizing table from the committed code
and re-transcribe; do not ship numbers from a gitignored stale artifact.**

**[MINOR] R2 — "byte-identical across invocations" is self-consistency of one pinned 40-seed draw,
not seed-robustness.** The honest ±1-seed-wiggle note is present, and the point/CI-lower spread is
itself ~1.5× (e.g. 12 vs 18 at effect 0.5), which is why the conservative CI-lower number should
always be the one quoted — especially after R1 moves several CI-lower values upward.

---

## Check 4 — Overclaim: does the recommendation claim more than synthetic design-validation supports? **Body disciplined; headline over-claims.** [MAJOR]

The body is scrupulous: repeated SYNTHETIC banners, "no biological conclusion," the readout-noise-
dominates and undecidable-at-noise-0.5 caveats, the fix-(a) merged-bucket limit, and the fix-(b)
guessed-family limit are all stated. **[MAJOR] The over-claim is concentrated in the funding-facing
one-liners:** "**Fund H-weights-vs-H-more at N≈30**" (recommendation) and summary line 7 quote an
absolute toy-derived `N` with every load-bearing condition (effect ≥~2% variance, low readout noise,
iid independent conditions) stripped — the one place a busy funder or wet lab will read. A reader of
only the recommendation/summary gets a precise-sounding sizing for a 302-neuron nonlinear experiment
that the body itself does not support. Fix: the headline must either carry the conditions inline or
be replaced by the qualitative statement, and be explicitly labelled a relative guide. (This is the
same correction as Check 1's required fix, surfaced here because it is a *framing/overclaim* issue,
not only an external-validity one.)

No other material overclaim: the fixes are presented as logical repairs, not biological results, and
"H-weights never misclassified" is a true in-silico statement.

---

## Check 5 — Strongest objection to funding B1 on this basis

> *"The entire sizing study is a self-consistency check of a toy whose generative family is the
> factorial's own one-hop-linear model class, plus planted deviations the fixes were purpose-built
> to catch. Every quantity that actually decides the real answer — the 2nd property's held-out
> variance fraction, the GCaMP noise level, the effective independent-sample count after across-
> animal pooling, and whether the true structural deficiency lives in the guessed expansion family —
> is unknown in the real worm and set favorably in the toy. The one piece of real-data evidence you
> have (F4: measured weights are held-out harmful vs stimulus-only) points to the unfavorable corner
> of the very grid you are quoting. So you have shown the factorial *can* recover truth and the
> fixes *can* repair the ON-1 confound in a favorable toy — not that the real B1 experiment sits
> anywhere near that regime. Funding B1 because 'N≈30 is fundable' is funding on a number whose
> preconditions your own data suggest the real system violates."*

**The defensible, fundable claim ON-6 actually earns** (and should foreground instead): OBRI has
shown in-silico that the ON-1 H-model/H-weights confound is real and sharp, and that a **measured
noise-ceiling anchor (fix a)** plus a **model-class-expansion arm (fix b)**, with pre-registered
gap-closed thresholds (fix c), are the logically necessary design elements to repair it. Those
**design requirements transfer**; the **sizing number does not**. B1 is fundable on "here are the
mandatory design elements and the dominant sizing driver (readout reliability)," not on "N≈30."

---

## Required corrections (before this informs any funding / collaboration decision)

1. **[BLOCKER — Checks 1 & 4]** Relabel `N≈30` (and the whole sizing table) as a **qualitative/
   relative** guide. Remove every unconditioned "Fund … at N≈30"; attach the two preconditions
   (2nd-property held-out variance fraction, readout-noise level) and the "undecidable at poor
   readout reliability" caution at every headline occurrence, and note the real regime is unknown
   with F4 pointing to the unfavorable corner.
2. **[MAJOR — Check 2]** Elevate fix (b) from optional ("iff you must distinguish") to **required
   whenever H-model is a decision target** — which the owner's binding principle makes it by
   default — because fix (a)'s merged `gap-open` bucket cannot resolve the model-vs-observation fork
   that drives opposite next investments.
3. **[MAJOR — Check 2]** Carry fix (b)'s **circularity caveat** (recovers H-model only because the
   expansion family equals the planted deficiency; an un-guessed real deficiency would read as false
   H-observation) into the recommendation/summary, not only the honesty record.
4. **[MAJOR — Check 3]** **Regenerate every sizing table from the committed code and re-transcribe.**
   The doc's tables match a stale gitignored artifact, not a fresh run of the committed `sizing.py`;
   regeneration moves the weak-effect / moderate-high-noise min-N upward (effect 0.2 CI-lower
   48→unreachable; noise 0.35 CI-lower 48→72; noise 0.5 point 72→unreachable). The low-noise
   favourable core is unaffected.
5. **[MINOR — Check 2]** State that the fix-(a) test-retest ceiling is biased downward by
   state-drift/adaptation/bleaching, which can make the `β·ceiling` bar too easy to reach.
6. **[MINOR — Check 3]** Distinguish "reproducible (one pinned 40-seed draw)" from "robust across
   seeds"; always quote the conservative CI-lower N.

**Credit where due:** all reported numbers reproduce; determinism bug genuinely fixed; SYNTHETIC
banners prominent; the frozen run untouched; the fix-(a) merged-bucket and fix-(b) guessed-family
limits *are* disclosed in the body; H-weights-never-misclassified and the readout-noise-dominates
lessons are real and transferable; the package correctly reuses the frozen leakage-safe harness.

---

## Summary (≤8 lines)
- **Verdict: SOUND-WITH-CORRECTIONS**, with one **BLOCKER** on the funding-facing framing. Method
  and all reproduced numbers are sound; the transfer/recommendation text is not.
- **Is N≈30 a trustworthy absolute? NO — qualitative/relative only.** It is one toy cell
  (iid-Gaussian conditions, one-hop-linear, low noise, a 2nd-property variance fraction unknowable
  in advance); real GCaMP noise + across-animal pooling push toward the "N≈36–72 / undecidable"
  corner, and the one real-data signal (F4: weights held-out harmful) points there.
- **Does fix (a) alone suffice for the owner's decision? NO.** It kills the false-H-weights confound
  (good, minimal) but merges H-model with H-observation — opposite next investments — so fix (b) is
  effectively **required**, not optional, whenever H-model is a decision target.
- **Determinism/robustness:** current code is deterministic (full grid byte-identical on re-run),
  **but** the doc's sizing tables come from a stale gitignored artifact and do NOT regenerate from
  the committed code — a fresh run makes the weak-effect / moderate-high-noise min-N *worse*
  (e.g. moderate-noise CI-lower 48→72). The low-noise favourable core reproduces. Tables must be
  regenerated before use.
- **Single most important correction:** stop quoting `N≈30` as an absolute wet-lab size — reframe it
  as a conditional qualitative guide and foreground the transferable claim (the mandatory design
  elements — fix a, fix b, pre-registration — and "readout reliability dominates sizing"), not the
  number.
- Review only — nothing launched; frozen receptor-sign run untouched; no biological conclusion.
