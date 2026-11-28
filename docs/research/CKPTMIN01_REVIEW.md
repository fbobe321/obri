# EXP-CKPT-MIN01 — Independent Adversarial Review

**Reviewer:** independent adversarial reviewer (did NOT run the experiment). **Date:** 2026-11-19.
**Target commit:** `b266978` ("EXP-CKPT-MIN01: minimum sufficient synapse checkpoint (C0-C4), per plasticity family").
**Files reviewed:** `experiments/EXP-CKPT-MIN01/exp_ckptmin01.py`, `.../result_ckptmin01.json`,
`tests/test_ckptmin01.py`, `docs/research/CKPTMIN01_RESULTS.md`, and the reused machinery in
`experiments/EXP-SYNSNN04/exp_synsnn04.py`.

## TOP-LINE VERDICT: STANDS, with ONE MAJOR scoping gap to fix.

The family-conditional minimum **stands numerically and reproduces exactly**. The variance-blind
("feed the mean") construction is **FAIR** — it is the honest operationalization of "the checkpoint does
not contain release statistics." The headline, however, under-states the SYNSNN04 lesson it depends on:
the C2 requirement is demonstrated at a **single, maximally variance-sensitive calcium regime**
(`theta_p=1.8`, the supralinear tail) and is framed as **family-conditional** when SYNSNN04 itself
established it is **regime-conditional within the calcium family** (near-linear regime → effect vanishes
→ minimum reverts to C1). That caveat is load-bearing and is only covered by a generic "not universal"
disclaimer, never restated where the "C2 for Ca/release rules" claim is made. → **MAJOR-1**, fixable by
one sentence; no numbers change.

No BLOCKERs.

## Verification performed

- **Tests:** `.venv/bin/python -m pytest tests/test_ckptmin01.py -q` → **12 passed** (confirmed; matches
  the "12 passed" claim in commit message and doc).
- **Reproduction:** re-ran `exp_ckptmin01.py`; the regenerated `result_ckptmin01.json` is **byte-identical
  to the committed artifact except `runtime_sec`** (deterministic SEED=0). Every decisive number below is
  from the committed result and was reproduced.

### Decisive numbers — CONFIRMED

| claim | reproduced value | status |
|---|---|---|
| checkpoint byte sizes grow strictly | C0=35 < C1=80 < C2=124 < C3=198 < C4=222 | ✓ |
| functional fingerprint smallest-passing | **C1** (C0 err 2.398 FAIL; C1 err 0.000 PASS) | ✓ |
| release stats give no functional-mean gain | C1 err 0.000, C2 err 0.084 (≤ floor) → flag True | ✓ |
| functional continuation smallest-passing | **C3** (C2 err 2.822 FAIL; C3 err 0.286 PASS) | ✓ |
| calcium adaptive (held-out LTD), GT 0.204 | C0 rec −0.35 [−0.41,−0.32] FAIL; C1 rec 0 FAIL; **C2 rec 1.01 [0.93,1.10] PASS** | ✓ |
| calcium adaptive (train LTP), GT 0.277 | C0 rec 0.49 FAIL; C1 rec 0 FAIL; **C2 rec 1.01 [0.96,1.06] PASS** | ✓ |
| release-dep adaptive (both protocols) | C0=C1 rec 0 FAIL; **C2 rec ~1.0 [0.96,1.03] PASS** | ✓ |
| timing (pair/triplet) adaptive | `state_independent=True`, smallest = **C0** | ✓ |
| mid-learning continuation | C2 err 0.099 = C3 err 0.099 ≫ **C4 err 1.06e-5** → C4_required True | ✓ |
| per-family minimum | timing **C1**, calcium/release **C2** | ✓ |

The C0/C1-fail-vs-C2-pass split is reproduced on **both** held-out LTD **and** train LTP, for **both**
Ca/release families, CI-separated. The adaptive noise floor (~0.0011–0.0016) is ~30× below the C1
variance-blind errors (~0.04), so the failures are structural, not stochastic.

## Adversarial focus items

### (3) Is the variance-blind "feed the MEAN" construction FAIR? — YES, fair; not rigging.
This is the load-bearing mechanism and it survives scrutiny. `rep_release_content` feeds reps `<C2` the
deterministic mean content (`gains`, mean `n·Pr·q·gain`) and reps `≥C2` the correct `Binomial(n,Pr·gain)`
draws. The ground truth itself (`rep_release_content("C4", …)`) carries the real per-trial variance. The
test `test_variance_blind_below_C2_correct_variance_at_C2` confirms the means match within 5% while `<C2`
has **zero** per-trial variance and C2 injects real variance.

This is the *honest* consequence of discarding release statistics, not an artificial handicap: a checkpoint
that does not store `(n, Pr)` genuinely cannot regenerate the per-trial release variance on restore, so the
best it can do is replay the mean. Under a plasticity rule that reads release content through a convex
threshold nonlinearity (Graupner&Brunel Ca; Costa&Froemke release-success), `E[fn(X)] ≠ fn(E[X])`
(Jensen), so the mean-fed restore yields systematically biased learning (calcium: 0.162 vs GT 0.204),
while C2 — which regenerates statistically-matched variance — matches GT (0.206). There is no alternative
reconstruction a variance-blind checkpoint could use to recover the variance; the failure is definitional
of "release stats absent," which is exactly what the experiment is testing. **FAIR.**

One honest caveat for the record (stated in the doc): C2 is scored against a GT built from the *same*
Binomial model and `(n,Pr)`, so C2's near-perfect recovery (~1.0) is an **in-silico sufficiency** of
`(n,Pr)` under the assumed model — not evidence that two-number release stats suffice for a real synapse.
The doc's honesty section says this ("in-silico ≠ biological"; "checkpoint of a MODEL synapse ≠ recovered
biology"). Not violated.

### (4) Is the minimum conditional on the rule's NONLINEAR REGIME (the SYNSNN04 lesson)? — PARTIALLY STATED. **MAJOR-1.**
Every calcium adaptive result in CKPT-MIN01 uses `CA_HP = {theta_p: 1.8, C_pre_unit: 1.0}` — i.e. the
**default supralinear/tail regime**, which SYNSNN04's own hyperparameter sweep identified as the regime of
**maximal** variance-driven divergence. SYNSNN04 explicitly documents (its `calcium_regime_note` and
conclusion) that divergence "grows MONOTONICALLY as theta_p enters the Ca-distribution tail
(near-linear low-theta_p → floor; supralinear high-theta_p → up to ~6× floor)," and scopes its own result
as "CONDITIONAL on the synapse's plasticity being release/Ca-sensitive **and operating in its nonlinear
regime** — not universal."

CKPT-MIN01 inherits this exactly — the C2 requirement is obtained at one point in regime space (the most
favorable one) — but:
- **does not sweep `theta_p`** (tests a single regime), and
- frames the finding as **"family-conditional"** (headline, commit message, doc title), attributing the
  conditionality to the *family* (calcium) rather than to the *regime* (nonlinear variance-sensitivity).
  The honesty bullet reads "C2 for Ca/release-sensitive rules," which, read literally, generalizes to *any*
  calcium synapse — contradicting SYNSNN04's finding that a near-linear calcium regime needs only C1.

The doc is **not flatly wrong**: it says the minimum is "WITHIN the tested models, rule families,
protocols, and the specific ground-truth synapse — NOT universal," and the phrases "Ca/release-**sensitive**"
and "nonlinear (threshold/release-success) learning" gesture at the mechanism. But the specific,
experimentally-established caveat — *the C2 requirement vanishes and the minimum reverts to C1 in a
near-linear / saturating Ca regime* — is never stated where the claim is made, and the "family-conditional"
label points a reader away from it. Given SYNSNN03/04 is the explicit lesson this experiment is meant to
carry, this under-statement is a **MAJOR** scoping/framing gap (not a factual error).

**Recommended fix (one sentence, no re-run):** in the headline and honesty section, add: *"The C2
requirement holds specifically because the calcium/release rule here operates in its nonlinear,
variance-sensitive (supralinear, `theta_p=1.8`) regime; per EXP-SYNSNN04's `theta_p` sweep, a near-linear or
saturating regime of the same family collapses the effect to the floor and the minimum reverts to C1. The
conditioning variable is the rule's nonlinear variance-sensitivity, not family membership per se."*

### (5) Thresholds / floor / held-out — legitimate.
- **PASS_FRAC=0.80, CI_SEP_MIN=0.50, FLOOR_TOL=3.0** are module-level constants, labeled FROZEN/predeclared,
  and echoed into the result's `predeclared_thresholds`. Values are round and not suspiciously tuned; the
  degeneracy guard (span ≈ 0 within 3× floor → state-independent → satisfied at C0) correctly routes the
  amplitude-blind timing families to C0 rather than letting them "fail" a degenerate span.
- **Noise floor:** adaptive floor = SEM of the GT efficacy (`std(gt)/√S`); functional floor = bootstrap MC
  spread of the C4 mean trace. Both are matched-state (same GT, independent seeds). Legitimate.
- **Held-out:** the eval protocols (fingerprint, continuation, held-out LTD, train LTP, mid-learning) are
  distinct from one another and from the burn-in. Caveat: **no parameters are fit anywhere** (GT is fixed
  constants), so "held-out" is used in the weak sense of "a distinct evaluation protocol," not "withheld
  from an estimation set." There is no fit protocol for a held-out set to leak from, so the claim is not
  violated — but the word over-promises relative to what is at stake. (MINOR-1.)

### (6) Honesty boundary — stated, not violated.
All six required honesty statements are present in both the result JSON (`honesty[]`) and the doc, and the
test `test_honesty_labels_required` enforces the key tokens: in-silico ≠ biological; minimum within
tested models/rules/protocols and NOT universal; checkpoint of a MODEL synapse ≠ recovered biology;
negatives preserved — release stats give **no** functional-mean gain (verified: C2 err 0.084 ≥ C1 err
0.000), dynamic STP state gives **no** fresh-adaptive gain (C2=C3 for fresh learning by construction),
timing rules need **no** release info (state-independence, not captured information); and the explicit note
that a timing-rule "pass" reflects update state-INDEPENDENCE, not information capture. Consistent with the
numbers.

## Additional observations (MINOR)

- **MINOR-1 — "held-out" terminology.** See (5): nothing is fit, so protocols are distinct evals rather than
  a withheld estimation set. Harmless but over-promising.
- **MINOR-2 — functional "full = C4" anchor is noisier than C1.** Because C4 draws release variance, its
  finite-seed mean trace carries MC noise (fingerprint err 0.129) while C1 is deterministic (err 0.000).
  Hence functional recovery exceeds 1.0 for C1–C3 and the "full" reference is actually *worse* on the mean
  than the smaller rep. The ≥0.80 pass logic is robust to this, and the doc correctly reports C1→C2 as a
  (tiny) non-gain, but the choice of C4 as the functional-full anchor is slightly inelegant. Does not affect
  conclusions.
- **MINOR-3 — adaptive baseline = C1 makes "C1 FAILS adaptive" near-definitional.** Adaptive recovery is
  anchored at C1 (recovery ≡ 0 for C1), so C1 can only "pass" via the state-independence guard. The
  *substantive* evidence that C1 genuinely fails is `err_vs_gt` (0.042 for calcium) sitting ≫ 3× the floor
  and CI-separated from C2 — which holds. Worth stating plainly that "C1 fails" means "the C1→C4 gap is real
  and CI-separated," not merely a baseline artifact. (The doc's framing is defensible via the "among
  functionally-matched reconstructions" rationale, but the near-tautology is not called out.)
- **Positive note.** Reuse of SYNSNN04 is direct (imported module, not reimplemented), the mechanistic unit
  tests (`test_calcium_reads_content_timing_is_blind`, `test_calcium_integrator_restores_learned_efficacy`)
  pin the causal basis of the split, and the mid-learning C2=C3≫C4 result cleanly isolates the slow learned
  variable from the fast Ca transient — a genuine, honestly-reported C4 requirement.

## Classification summary
- **BLOCKER:** none.
- **MAJOR-1:** family-conditional framing under-states SYNSNN04's regime-conditionality; the C2 requirement
  is shown only at the maximally variance-sensitive calcium regime (`theta_p=1.8`), with no sweep and no
  explicit restatement that a near-linear regime reverts the minimum to C1. Fixable in one sentence; no
  numbers change.
- **MINOR-1/2/3:** "held-out" terminology; C4 functional anchor noisier than C1; C1-adaptive-baseline near-
  tautology. All cosmetic / clarity.

**Disposition:** result and tests reproduce exactly; the family-conditional minimum and the variance-blind
construction are sound and fair; publishable once MAJOR-1's regime caveat is stated explicitly alongside the
headline claim.
