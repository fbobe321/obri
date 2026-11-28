# RECON-B2-GENERALIZE — INDEPENDENT DESIGN REVIEW (pre-registration, pre-execution)

**Reviewer:** independent design reviewer (OBRI), LLM/analysis-only, no NEURON run
(4 cores saturated by RECON-B1c; audited committed design + feasibility JSON only).
**Date:** 2026-11-28.
**Target (content-verified):** `B2GEN_DESIGN.md`, `b2gen_manifest.json`,
`b2gen_feasibility.{py,json}`, `b2gen_build_manifest.py`, `b2gen_protocol_inventory.json`
(B2 files committed in `8b15032`; see §7 note on the freeze-hash label).
**Background read:** `EXP-NEURON-RECON/allactive/{CONFIRM_RESULT,CONFIRM_REVIEW}.md`,
`EXP-NEURON-RECON/CONTROL_RESULT.md`, `allactive/refit_control.py`, shipped `work_*/fit.json`.

---

## VERDICT: **GO-WITH-QUALIFICATION**

The pre-registration mechanics are sound and honest: the freeze is substantively real
(only the model-free reliability statistic exists; **no ramp model score exists anywhere
in the tree** — verified), fit and test are protocol- and sweep-disjoint, both models are
reused byte-for-byte with **zero refit**, and a positive / null / negative are all
pre-registered with preserved negatives. The feasibility pass is the correct discipline
(it re-measures the exact B1/CONFIRM data-reproducibility ceiling before any fit) and its
two findings — ramp **timing** biologically unreproducible (3/19), ramp **rheobase** highly
reproducible (15/19 cv<0.10) — are well-supported and correctly shape the endpoints.

It is **GO-WITH-QUALIFICATION, not GO**, because of **one load-bearing, unverified
assumption** (§1) plus a set of scoring-spec gaps that must be closed in the frozen record
**before** any ramp NEURON sim is dispatched (§2–§6). None of these require re-doing the
feasibility work; they are additions/clarifications to the frozen manifest.

---

## §1 — SINGLE MOST IMPORTANT REASON (the blocker): is the ramp *actually* withheld from the all-active?

The entire generalization framing rests on **"ramp is a FULLY WITHHELD protocol for BOTH
model classes."** This is **verifiably true for the AdEx-LS** (OBRI fit it themselves on
long-square only; `fit_ls_adex`, Option-A params reused verbatim). It is **asserted but
NOT verified for the all-active.**

The all-active is **Allen's shipped per-cell optimization** (template 491455321). The repo
repeatedly states it was "feature-optimized on long-square" (`refit_control.py`,
`REFIT_CONTROL_RESULT.md`, `CONFIRM_REVIEW.md` qualification 3), but this is an **OBRI
working assumption, not a documented provenance fact** — the shipped `fit.json` carries only
`{passive, fitting, conditions, genome}` (optimized parameters), **no record of which
stimulus classes' features entered the objective.** The published Allen all-active
optimization pipeline is well known to extract target features from **multiple** stimulus
classes (long square, short square, **and in standard configurations the ramp /
ramp-to-rheobase**). If ramp-derived features (ramp rheobase, ramp spike-frequency
accommodation) entered the Allen fit for these cells, then:

> the ramp is withheld **only for the AdEx-LS, not for the all-active** — an asymmetry that
> hands the all-active a non-generalization advantage at the very observable being scored
> (ramp rheobase), and a "GENERALIZES" verdict would be **confounded, not interpretable as
> cross-protocol generalization.**

This is the one way the withheld protocol can have "leaked into fitting," and the design's
own hand-off (§9) does **not** raise it — it asks only about the *long-square* step-rheobase
fairness, which is the lesser issue.

**Required before dispatch (BLOCKER):** verify and **document in the frozen manifest** the
actual stimulus-feature provenance of the Allen all-active optimization for template
491455321 (from the Allen/Gouwens–Nandi pipeline config or feature spec, not the params
file). Two outcomes:
- **(a) ramp features NOT used** (long-square ± short-square only) → ramp is genuinely
  withheld for both; the asymmetry-free primary contrast is fair → proceed.
- **(b) ramp features WERE used** → the all-active-vs-AdEx primary contrast is
  **confounded** and must be re-scoped: either (i) give the AdEx matched access to the same
  ramp feature(s) so both are symmetric, or (ii) **drop the asymmetric model-class contrast
  as primary** and demote the question to the **symmetric** own-vs-donor all-active arm
  (SECONDARY A), which is unaffected because both are same-pipeline all-active fits.

Until this is resolved the all-active-vs-AdEx primary cannot carry a generalization claim.

---

## §2 — Is ramp-rheobase a FAIR generalization test, or a disguised excitability re-measure?

**Answer: it is a fair MODEL-CLASS generalization test ONLY through the static-step-rheobase
gate; the raw Δerr contrast alone is largely an excitability / absolute-rheobase re-measure.**
The design's inclusion of the static-step baseline as a **mandatory CI-separated gate** is
exactly what converts it, and is correct — but the claim scope and the reporting must be
tightened.

Mechanics (verified against the manifest):
- `Δerr = err(AdEx-LS) − err(all-active)` on the **ramp** observable `I*` is a clean
  head-to-head. **But** if neither reduced nor biophysical model truly accommodates, both
  fire near their (shared, fit-target) step rheobase, `err ≈ |shift|` for both, and
  `Δerr ≈ 0`. So the contrast only moves if one class predicts the **ramp−step accommodation
  shift** better — that dynamical shift, not the absolute rheobase, is the generalization
  content. Good.
- The weakness: a model can still win Δerr by having **better absolute rheobase calibration**
  on the new amplitude (a static-excitability property, exactly B1's lesson that individual
  single-neuron signal lives in excitability), without predicting any accommodation. The
  shared static-step baseline does not fully isolate this, because it is **not model-specific.**
- **The accommodation signal is concentrated in ~2 cells.** Per-cell `ramp−step shift` for
  the 9 non-Htr3a: **321707905 +81.3** and **483020137 −62.3** dominate; 354190013 +23.4 and
  386049446 +21.0 are moderate; the rest are small (−7.3, −2.6, −1.9, +0.6, +8.8 pA). The
  "beats static-step CI-separated" gate — the thing that makes this dynamical-generalization
  rather than excitability-re-measure — is therefore **powered almost entirely by two cells.**

So the PRIMARY is legitimately a **model-class dynamic-accommodation generalization** test,
**not** a generic "reconstruction" test and **not** (through the gate) a bare excitability
re-measure — provided §1 holds and the following reporting is pre-registered (§5).

---

## §3 — Power (n=9 cell-bootstrap) and realistic MDE

n=9 is marginal, and marginal in a specific, foreseeable way. To clear `CI_lo>0` on a
9-cell grouped bootstrap you need roughly `mean/SE ≳ 1.8`, i.e. `mean Δerr ≳ 0.6·SD_between`.
Because ~4 of the 9 cells have `|shift| ≲ MDE` (386970660, 476457450, and the near-zero
323834998/422738880/479179020), **those cells contribute Δerr ≈ 0 ± noise** — they add
variance without signal and **dilute** the bootstrap, while the `≥⌈0.7·9⌉ = 7/9 positive`
clause is easy to fail when near-zero cells flip sign on noise. Realistic MDE is therefore
**large**: the design can plausibly land `DOES_NOT_GENERALIZE` or `UNDERPOWERED` even if the
all-active is genuinely slightly better. That is an acceptable (preserved-negative) outcome,
but the design should state plainly that n=9-with-4-null-shift-cells is **low power for the
7/9 clause**, and should add the shift-stratified readout in §5 to recover interpretability.

**Selection caveat (important for a negative):** the B2 non-Htr3a pool (9) is the CONFIRM
non-Htr3a pool (11) **minus the two Pvalb cells that most carried the confirmed noise result**
(330080937 ΔΓ_A +0.599 and 333785935 +0.315), excluded data-only because they emit **0 ramp
spikes**. The pool is thus systematically **depleted of the highest-signal cells.** A B2
negative would then be ambiguous between "advantage is noise-protocol-specific" and "the two
strongest cells are simply absent from the ramp-usable set." This must be pre-registered as
part of the honest reading of a negative (see §6).

---

## §4 — The 3-cell timing arm: keep as exploratory, but off the critical path

The design keeps the timing arm (`timing_reliable` n=3: 321707905, 323834998, 422738880)
as EXPLORATORY with the **mandatory operating-point / spike-count match** carried forward
from `CONTROL_RESULT.md`. The mandatory control is **correct and non-negotiable** — on the
slow ramp spike COUNT varies 88–120 across identical repeats, so raw Γ conflates rate with
timing (exactly the B1 confound); any Γ comparison without count-matching is invalid.

However, this arm is **near-uninformative as a model comparison** for two compounding
reasons: (i) n=3, and (ii) the data's **own** ceiling is only 0.149 / 0.061 / 0.118 for the
three cells — a model cannot exceed the data's self-consistency, so discriminating
all-active vs AdEx inside a [0, ~0.12] band on 3 cells is hopeless. Critically, **the only
defensible timing finding — "cross-protocol fine timing is not reliably testable in this
data" — is already established model-free by the feasibility pass (3/19)**, with no NEURON
sim at all.

**Recommendation:** **drop the 3-cell MODEL timing arm from the critical path.** Keep the
model-free scoped negative (already in hand). Run the count-matched model timing comparison
only as an optional exploratory extra *if* cores are free, and let it bear **no claim, not
even directional.** This also removes ~1/3 of the deferred heavy-sim load while B1c
saturates the 4 cores. If it is retained, §5.(c) specs are mandatory.

---

## §5 — Scoring-spec gaps to close in the frozen record before dispatch

These are under-specified today and would otherwise become post-hoc (garden-of-forking-paths)
choices at scoring time. Fix them now, pre-scoring:

a. **Identical extraction for model and data.** Pre-register that `I*_model` is extracted by
   the **exact same** `ramp_window` + current-at-first-spike function used for `I*_obs`
   (`b2gen_feasibility.py`), and that spike detection (−20 mV, 2 ms refractory) is identical
   across all-active, AdEx-LS, and data. The new ramp-windowed runner must **reuse** that
   function, not re-implement it.
b. **Model non-spiking rule.** Pre-define `err` when a model fails to emit a first spike
   within the ramp window (ramp max ~800 pA; all rheobases 47–371 pA so all *should* spike,
   but the rule must be frozen anyway — e.g. cap `I*_model` at max-ramp-current, or exclude
   with a pre-stated accounting). Do not leave this to scoring time.
c. **Count-match target for the timing arm** (if retained). The B1 recipe matches to "the
   recipient's spike count," but here the **data count itself varies 88–120 across repeats** —
   the match target is ambiguous. Pre-register which count (e.g. per-repeat match then
   average, or match to the median-count repeat) **and** a match-quality gate analogous to
   B1 (`matched iff |Nm−Nd| ≤ max(2, 0.10·Nd)`), with **"no timing statement if unmatched."**
d. **Per-model self-referential diagnostic (cheap, high value).** Report each model's
   *simulated* long-square (STEP) rheobase alongside its simulated RAMP rheobase. This lets
   the scorer decompose Δerr into an **absolute-rheobase-calibration** component vs a genuine
   **ramp−step accommodation** component — i.e. it directly answers §2 (reconstruction vs
   excitability re-measure) rather than leaving it to argument. One extra long-square sim per
   model; small cost relative to the deferred ramp sims.

---

## §6 — Decision-rule soundness and the preserved negative

The rule is well-formed and conservative (conjunction of mean>0, `CI_lo>0`, 7/9 positive,
drop-dominant robustness, **and** CI-separated beat of static-step). Two fixes:

1. **Drop-EITHER-dominant, not just THE dominant.** Because the static-step gate is carried
   by **two** cells of opposite shift sign (321707905 +81, 483020137 −62), "robust to
   dropping the single most dominant cell" is insufficient. Pre-register that GENERALIZES
   must survive **leave-one-out of each of these two cells independently** (and ideally a
   shift-stratified readout: Δerr and the static-step comparison reported separately for
   `|shift|>MDE` vs `≤MDE` cells). Otherwise a positive could rest on one cell.
2. **Honest negative wording.** The `DOES_NOT_GENERALIZE` branch currently scopes a negative
   as "advantage is protocol-specific (noise only)." Add the §3 selection caveat: a negative
   is **also** consistent with "the two highest-signal CONFIRM cells (330080937, 333785935)
   are absent from the ramp-usable pool." Pre-register both as the reading of a negative so
   the scoped negative is not over-attributed to protocol-specificity.

With these, the negative branch **is** scientifically meaningful: it would bound the
confirmed model-class advantage as not (yet) demonstrated to transfer to a slow-ramp
accommodation regime — a genuine, publishable scoping of the CONFIRM claim, consistent with
the "preserve negatives" discipline.

---

## §7 — Pre-registration integrity (audit result)

- **Freeze is substantively clean.** No ramp model score exists anywhere in
  `EXP-CIRCUIT-RECON` (verified by listing); only the model-free reliability statistic was
  computed pre-freeze — exactly the CONFIRM discipline (only the ceiling existed at freeze).
  The model comparison genuinely does not yet exist.
- **Fit/test disjoint.** `fit_long_square` (passive hyperpol + rheobase→moderate steps) vs
  `test_ramp` (identical-slope ramp repeats) are different protocols with disjoint sweep
  numbers; `b2gen_build_manifest.py` reuses CONFIRM `splitA` verbatim for the fit domain.
- **Zero refit.** Both models reused byte-for-byte (`ckpt_ls_control/*_lsfit.json`; shipped
  AA `work_*/fit.json`). The only new code is a ramp-windowed forward runner.
- **Only leakage vector is §1** (Allen-fit ramp features). Everything else is clean.
- **Minor provenance nit:** the B2 files were committed in **`8b15032`**, whose message
  labels the freeze "(f132195)" — but `f132195` is an unrelated prior GPU-pilot commit, and
  the manifest/design carry **no self-recorded freeze hash** (unlike CONFIRM, which cited
  `67fd348` inside the artifact). Record the real freeze commit (`8b15032`) inside
  `b2gen_manifest.json` for provenance parity with CONFIRM.

---

## Go-ahead conditions for dispatching the deferred ramp NEURON sims

Dispatch the all-active + AdEx-LS (+ donor, for SECONDARY A) ramp sims **only after**:

1. **[BLOCKER]** Allen all-active stimulus-feature provenance for template 491455321 is
   verified and documented in the frozen manifest. Proceed with the asymmetric primary
   **only if ramp features were NOT used**; otherwise re-scope per §1(b).
2. The frozen manifest adds the scoring specs of **§5(a)(b)(d)** (identical extraction;
   non-spike rule; per-model step-vs-ramp diagnostic). §5(c) only if the timing arm is kept.
3. The decision rule adds **§6.1** (leave-one-out of **both** dominant-shift cells +
   shift-stratified readout) and **§6.2** (dual honest-negative wording incl. the
   high-signal-cell depletion caveat).
4. The 3-cell model timing arm is **moved off the critical path** per §4 (keep the model-free
   scoped negative; model run optional, claim-free), reducing deferred load.
5. Real freeze commit recorded in the manifest (§7 nit).

Conditions 2–5 are frozen-record edits (minutes, no CPU). Condition 1 is the only
substantive gate and is the pivot on which the whole generalization interpretation turns.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
